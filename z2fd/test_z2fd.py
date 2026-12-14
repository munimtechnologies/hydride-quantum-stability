# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Munim, Inc. (MV2). Made with AI agents working in MV2's name.
"""Tests of z2fd 0.1.0. Run after `python z2fd.py fetch` (the pinned modules must be present):

    python -m unittest -v test_z2fd
"""
import itertools
import json
import math
import os
import tempfile
import unittest

import z2fd

try:
    D1, MC, DZ = z2fd.load_all()
    HAVE = True
except Exception:  # the pinned modules are fetched by the job before the tests run
    D1 = MC = DZ = None
    HAVE = False
NEED = "pinned modules not fetched"

SAMPLE_OUT = """
     Forces acting on atoms (cartesian axes, Ry/au):

     atom    1 type  1   force =     0.00000838    0.00003620    0.00000924
     atom    2 type  1   force =     0.00000838   -0.00003620    0.00000924
     atom    3 type  3   force =    -0.00001003   -0.00008921    0.00000029

     Total force =     0.000187     Total SCF correction =     0.000039
     number of k points=     8  Marzari-Vanderbilt smearing, width (Ry)=  0.0200
"""

KPAIR = {("H", "H"): 0.3, ("H", "Ir"): 1.0, ("H", "Mg"): 0.6, ("Ir", "Mg"): 0.8,
         ("Ir", "Ir"): 0.5, ("Mg", "Mg"): 0.4}


def toy_forces(rows, atoms, rc=3.0):
    """Forces of a smooth pair potential k (rc - r)^4 (r < rc) between all atoms and their
    lattice images. It has exactly the symmetry of the crystal it is given."""
    cart = [DZ._rowmat((a[1], a[2], a[3]), rows) for a in atoms]
    shifts = [DZ._rowmat(n, rows) for n in itertools.product(range(-2, 3), repeat=3)]
    out = [[0.0, 0.0, 0.0] for _ in atoms]
    for i, ai in enumerate(atoms):
        for j, aj in enumerate(atoms):
            k = KPAIR[tuple(sorted((ai[0], aj[0])))]
            for sh in shifts:
                d = [cart[j][c] + sh[c] - cart[i][c] for c in range(3)]
                r = math.sqrt(sum(x * x for x in d))
                if r < 1e-9 or r >= rc:
                    continue
                g = -4.0 * k * (rc - r) ** 3
                for c in range(3):
                    out[i][c] += g * d[c] / r
    return out


def toy_part(rows, atoms, reps, delta=z2fd.DELTA_A):
    part = {"disp": {}}
    for j in reps:
        for axis in range(3):
            for sign in (1, -1):
                f = toy_forces(rows, z2fd.displaced(DZ, rows, atoms, j, axis, sign, delta))
                part["disp"][z2fd.disp_tag(j, axis, sign)] = {"ok": True, "forces": f}
    return part


# A displacement small enough that the toy potential is harmonic to about 1e-8: a three-fold
# rotation mixes x and y, and a finite difference along a rotated direction equals the rotated
# finite differences only up to terms of order delta^2.
TOY_DELTA = 1e-4


def toy_phi(rows, atoms, ops, reps):
    part = toy_part(rows, atoms, reps, TOY_DELTA)
    cols, missing = z2fd.columns(len(atoms), [part], reps, TOY_DELTA)
    assert not missing
    return z2fd.build_phi(len(atoms), ops, cols)


def identity_ops(nat):
    return [(((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)), tuple(range(nat)))]


def max_abs(m):
    return max(abs(x) for row in m for x in row)


def max_diff(a, b):
    return max(abs(x - y) for ra, rb in zip(a, b) for x, y in zip(ra, rb))


PEROVSKITE = (((4.0, 0.0, 0.0), (0.0, 4.0, 0.0), (0.0, 0.0, 4.0)),
              [("Mg", 0.0, 0.0, 0.0), ("Ir", 0.5, 0.5, 0.5), ("H", 0.5, 0.5, 0.0),
               ("H", 0.5, 0.0, 0.5), ("H", 0.0, 0.5, 0.5)])
GLIDE_ATOMS = [("H", 0.24, 0.31, 0.73), ("H", 0.31, 0.24, 0.23),
               ("Mg", 0.98, 0.90, 0.48), ("Mg", 0.90, 0.98, 0.98),
               ("Ir", 0.48, 0.05, 0.23), ("Ir", 0.05, 0.48, 0.73)]
RHOMBO_ATOMS = [("Ir", 0.0, 0.0, 0.0), ("Mg", 0.27, 0.27, 0.27), ("Mg", -0.27, -0.27, -0.27),
                ("H", 0.2, 0.2, 0.6), ("H", 0.6, 0.2, 0.2), ("H", 0.2, 0.6, 0.2),
                ("H", -0.2, -0.2, -0.6), ("H", -0.6, -0.2, -0.2), ("H", -0.2, -0.6, -0.2),
                ("H", 0.5, 0.5, 0.5)]


class TestHelpers(unittest.TestCase):
    def test_tags_and_parts(self):
        self.assertEqual(z2fd.disp_tag(0, 0, 1), "a01xp")
        self.assertEqual(z2fd.disp_tag(14, 2, -1), "a15zm")
        self.assertEqual(z2fd.parse_part("2/2"), (2, 2))
        with self.assertRaises(ValueError):
            z2fd.parse_part("3/2")
        reps = [0, 2, 4, 6, 8, 10, 12, 14]
        a, b = z2fd.reps_for_part(reps, 1, 2), z2fd.reps_for_part(reps, 2, 2)
        self.assertEqual(a, [0, 4, 8, 12])
        self.assertEqual(b, [2, 6, 10, 14])
        self.assertEqual(sorted(a + b), reps)
        self.assertEqual(z2fd.reps_for_part(reps, 1, 1), reps)

    def test_forces_parser(self):
        f = z2fd.forces_ry_bohr(SAMPLE_OUT, 3)
        self.assertEqual(f[0], [0.00000838, 0.00003620, 0.00000924])
        self.assertEqual(f[2], [-0.00001003, -0.00008921, 0.00000029])
        self.assertIsNone(z2fd.forces_ry_bohr(SAMPLE_OUT, 4))
        self.assertIsNone(z2fd.forces_ry_bohr("JOB DONE.", 3))
        self.assertEqual(z2fd.n_kpoints(SAMPLE_OUT), 8)

    def test_last_force_block_is_used(self):
        two = SAMPLE_OUT + SAMPLE_OUT.replace("0.00000838", "0.12345678")
        self.assertEqual(z2fd.forces_ry_bohr(two, 3)[0][0], 0.12345678)

    def test_no_stress(self):
        txt = "&control\n  tprnfor = .true.\n  tstress = .true.\n/\n"
        out = z2fd.no_stress(txt)
        self.assertIn("  tstress = .false.", out)
        self.assertIn("  tprnfor = .true.", out)
        with self.assertRaises(ValueError):
            z2fd.no_stress(out)

    def test_unit_factor(self):
        # 109737.31568 cm^-1 per Ry and 911.444243 Rydberg mass units per amu
        self.assertAlmostEqual(z2fd.FACTOR_CM, 109737.31568160 / math.sqrt(911.44424310), delta=0.01)
        self.assertAlmostEqual(z2fd.FACTOR_CM, 3634.87, delta=0.05)

    def test_jacobi(self):
        ev = z2fd.jacobi_eigenvalues([[2.0, 1.0], [1.0, 2.0]])
        self.assertAlmostEqual(ev[0], 1.0, places=10)
        self.assertAlmostEqual(ev[1], 3.0, places=10)
        want = [-1.0, 0.5, 2.0, 7.0]
        n = 4
        q = [[1.0 if i == j else 0.0 for j in range(n)] for i in range(n)]
        for (p, r, ang) in ((0, 1, 0.7), (1, 2, -1.1), (2, 3, 0.4), (0, 3, 2.0), (1, 3, 0.9)):
            c, s = math.cos(ang), math.sin(ang)
            for k in range(n):
                qp, qr = q[k][p], q[k][r]
                q[k][p], q[k][r] = c * qp - s * qr, s * qp + c * qr
        a = [[sum(q[i][k] * want[k] * q[j][k] for k in range(n)) for j in range(n)] for i in range(n)]
        ev = z2fd.jacobi_eigenvalues(a)
        for x, y in zip(ev, want):
            self.assertAlmostEqual(x, y, places=9)

    def test_two_atom_spring(self):
        k = 0.7386          # Ry/bohr^2, the H2 bond (575 N/m)
        phi = [[0.0] * 6 for _ in range(6)]
        phi[0][0] = phi[3][3] = k
        phi[0][3] = phi[3][0] = -k
        f = z2fd.frequencies_cm(phi, [1.008, 1.008])
        self.assertEqual(len(f), 6)
        self.assertAlmostEqual(f[-1], z2fd.FACTOR_CM * math.sqrt(2.0 * k / 1.008), places=6)
        self.assertTrue(4390.0 < f[-1] < 4412.0)      # H2 harmonic frequency is about 4401 cm^-1
        for x in f[:-1]:
            self.assertAlmostEqual(x, 0.0, delta=1e-3)
        phi[0][0] = -k                                  # an unstable direction comes out negative
        phi[3][3] = -k
        phi[0][3] = phi[3][0] = k
        self.assertLess(z2fd.frequencies_cm(phi, [1.008, 1.008])[0], -4000.0)

    def test_columns_recover_a_known_matrix(self):
        nat = 2
        phi = [[0.0] * 6 for _ in range(6)]
        vals = iter(range(1, 100))
        for p in range(6):
            for q in range(p, 6):
                phi[p][q] = phi[q][p] = 0.01 * next(vals)
        db = z2fd.DELTA_A / z2fd.BOHR_A
        part = {"disp": {}}
        for j in range(nat):
            for axis in range(3):
                for sign in (1, -1):
                    f = [[-phi[3 * i + a][3 * j + axis] * sign * db + 1e-4 * (i + a)
                          for a in range(3)] for i in range(nat)]
                    part["disp"][z2fd.disp_tag(j, axis, sign)] = {"ok": True, "forces": f}
        cols, missing = z2fd.columns(nat, [part], [0, 1])
        self.assertEqual(missing, [])
        got = z2fd.build_phi(nat, identity_ops(nat), cols)
        self.assertLess(max_diff(got, phi), 1e-10)
        del part["disp"]["a02ym"]
        part["disp"]["a01xp"]["ok"] = False
        cols, missing = z2fd.columns(nat, [part], [0, 1])
        self.assertEqual(cols, {})
        self.assertEqual(sorted(missing), ["a01xp", "a02ym"])

    def test_clean_phi(self):
        phi = [[0.0] * 6 for _ in range(6)]
        for a in range(3):
            phi[a][a] = phi[3 + a][3 + a] = 1.0 + 0.1 * a
            phi[a][3 + a] = -(1.0 + 0.1 * a)
            phi[3 + a][a] = -(1.0 + 0.1 * a) + 0.02
        s, asym, asr = z2fd.clean_phi(phi, 2)
        self.assertAlmostEqual(asym, 0.02 / 1.2, places=10)
        for p in range(6):
            for q in range(6):
                self.assertAlmostEqual(s[p][q], s[q][p], places=14)
        for i in range(2):
            for a in range(3):
                for b in range(3):
                    self.assertAlmostEqual(sum(s[3 * i + a][3 * j + b] for j in range(2)), 0.0,
                                           places=12)

    def test_fetch_refuses_other_bytes(self):
        with tempfile.TemporaryDirectory(prefix="mv2-z2fd-test-") as d:
            self.assertEqual(z2fd.fetch(get=lambda url: b"print('x')\n", dest=d), 3)
            self.assertEqual(z2fd.fetch(get=lambda url: None, dest=d), 3)
            self.assertFalse(os.path.exists(os.path.join(d, "dftr1.py")))


@unittest.skipUnless(HAVE, NEED)
class TestSymmetry(unittest.TestCase):
    def check(self, rows, atoms, want_ops=None):
        nat = len(atoms)
        ops = z2fd.sym_ops(DZ, rows, atoms)
        self.assertEqual(len(ops), DZ.count_sym_ops(rows, atoms))
        if want_ops is not None:
            self.assertEqual(len(ops), want_ops)
        self.assertGreater(len(ops), 1)
        orbs = z2fd.orbits(nat, ops)
        self.assertEqual(sorted(a for o in orbs for a in o), list(range(nat)))
        reps = [o[0] for o in orbs]
        self.assertLess(len(reps), nat)
        for o in orbs:                                   # an orbit never mixes elements
            self.assertEqual(len({atoms[a][0] for a in o}), 1)
        full = toy_phi(rows, atoms, identity_ops(nat), list(range(nat)))
        red = toy_phi(rows, atoms, ops, reps)
        scale = max_abs(full)
        self.assertGreater(scale, 0.0)
        self.assertLess(max_diff(full, red), 1e-6 * scale)
        s, asym, asr = z2fd.clean_phi(red, nat)
        self.assertLess(asym, 0.01)
        mass = dict(DZ.SPECIES)
        f = z2fd.frequencies_cm(s, [mass[a[0]] for a in atoms])
        g = z2fd.frequencies_cm(z2fd.clean_phi(full, nat)[0], [mass[a[0]] for a in atoms])
        self.assertEqual(len(f), 3 * nat)
        top = max(abs(x) for x in f)
        self.assertLess(sorted(abs(x) for x in f)[2], 1e-3 * top)     # three acoustic modes at zero
        for x, y in zip(f, g):
            self.assertAlmostEqual(x, y, delta=2e-3 * top)
        return orbs

    def test_cubic_perovskite(self):
        rows, atoms = PEROVSKITE
        orbs = self.check(rows, atoms, 48)
        self.assertEqual(orbs, [[0], [1], [2, 3, 4]])

    def test_glide_plane(self):
        rows = DZ.qe_cell("Mg2IrH5-Cc", (4.75, 4.75, 6.34, 90.0, 90.0, 94.3))
        orbs = self.check(rows, GLIDE_ATOMS, 2)
        self.assertEqual(orbs, [[0, 1], [2, 3], [4, 5]])

    def test_rhombohedral(self):
        rows = DZ.qe_cell("Mg2IrH7-R-3m", (5.0, 5.0, 5.0, 70.0, 70.0, 70.0))
        orbs = self.check(rows, RHOMBO_ATOMS)
        self.assertEqual(orbs, [[0], [1, 2], [3, 4, 5, 6, 7, 8], [9]])

    def test_displaced(self):
        rows, atoms = PEROVSKITE
        out = z2fd.displaced(DZ, rows, atoms, 2, 0, 1)
        self.assertAlmostEqual(out[2][1], 0.5 + z2fd.DELTA_A / 4.0, places=12)
        self.assertEqual(out[2][2:], atoms[2][2:])
        self.assertEqual(out[:2] + out[3:], atoms[:2] + atoms[3:])
        rows = DZ.qe_cell("Mg2IrH7-R-3m", (5.0, 5.0, 5.0, 70.0, 70.0, 70.0))
        for axis in range(3):
            for sign in (1, -1):
                out = z2fd.displaced(DZ, rows, RHOMBO_ATOMS, 4, axis, sign)
                a = DZ._rowmat(out[4][1:], rows)
                b = DZ._rowmat(RHOMBO_ATOMS[4][1:], rows)
                want = [0.0, 0.0, 0.0]
                want[axis] = sign * z2fd.DELTA_A
                for c in range(3):
                    self.assertAlmostEqual(a[c] - b[c], want[c], places=12)

    def test_displacement_lowers_symmetry(self):
        rows, atoms = PEROVSKITE
        moved = z2fd.displaced(DZ, rows, atoms, 2, 2, 1)       # H along its Ir-H axis: C4v
        self.assertEqual(len(z2fd.sym_ops(DZ, rows, moved)), 8)


@unittest.skipUnless(HAVE, NEED)
class TestInputsAndGrade(unittest.TestCase):
    def test_input_is_forces_only_scf(self):
        rows, atoms = PEROVSKITE
        txt = z2fd.no_stress(D1.write_input(DZ, "scf", rows, atoms, (2, 2, 2), "a01xp",
                                            "/work/pseudo/gbrv", z2fd.ECUT))
        for want in ("calculation = 'scf'", "prefix = 'a01xp'", "ecutwfc = 80.0", "ecutrho = 640.0",
                     "tprnfor = .true.", "tstress = .false.", "smearing = 'mv'", "degauss = 0.020",
                     "conv_thr = 1.0d-10", "pseudo_dir = '/work/pseudo/gbrv'", "2 2 2 0 0 0"):
            self.assertIn(want, txt)
        self.assertNotIn("tstress = .true.", txt)

    def test_meshes_are_the_frozen_phonon_meshes(self):
        for name in z2fd.Z2_SET:
            self.assertEqual(tuple(D1.K_RELAX[name]), tuple(DZ.K_PH[name]))
        self.assertEqual(tuple(z2fd.Z2_SET), tuple(DZ.STRUCTS))
        self.assertEqual(z2fd.BOHR_A, DZ.BOHR_A)

    def test_structure_from_doc(self):
        rows, atoms = PEROVSKITE
        doc = {"struct": "Mg2IrH6-Fm-3m", "status": "done", "relax_converged": True,
               "structure_from": "relax2", "nat": 5, "n_fu": 1,
               "final": {"rows_angstrom": [list(r) for r in rows],
                         "atoms_crystal": [list(a) for a in atoms]}}
        st = z2fd.structure_from_doc("Mg2IrH6-Fm-3m", json.loads(json.dumps(doc)))
        self.assertEqual(st["nat"], 5)
        self.assertEqual(st["atoms"][2], ("H", 0.5, 0.5, 0.0))
        self.assertEqual(len(st["structure_sha256"]), 64)
        for key, bad in (("relax_converged", False), ("status", "out of time in relax2"),
                         ("structure_from", "relax1 (relax2 printed no structure)"), ("nat", 6)):
            d2 = dict(doc)
            d2[key] = bad
            with self.assertRaises(RuntimeError):
                z2fd.structure_from_doc("Mg2IrH6-Fm-3m", d2)

    def test_assemble_toy(self):
        rows, atoms = PEROVSKITE
        st = {"rows": rows, "atoms": atoms, "nat": 5, "n_fu": 1, "structure_sha256": "s"}
        ops = z2fd.sym_ops(DZ, rows, atoms)
        reps = [o[0] for o in z2fd.orbits(5, ops)]
        part = toy_part(rows, atoms, reps)
        part.update({"struct": "toy", "structure_sha256": "s", "z2fd": z2fd.VERSION,
                     "delta_angstrom": z2fd.DELTA_A, "part": [1, 1],
                     "eq": {"ok": True, "energy_ry": -1.0, "qe_sym_ops": 48,
                            "forces": toy_forces(rows, atoms)}})
        res = z2fd.assemble_doc(DZ, "toy", st, [part])
        self.assertTrue(res["complete"])
        self.assertTrue(res["valid"])
        self.assertEqual(res["problems"], [])
        self.assertEqual(len(res["freqs_cm"]), 15)
        self.assertLessEqual(res["zpe"]["n_modes_used"] + res["zpe"]["n_imag_over_50cm"], 12)
        self.assertLess(res["eq"][0]["max_force"], 1e-9)
        half = json.loads(json.dumps(part))
        del half["disp"]["a03zm"]
        res = z2fd.assemble_doc(DZ, "toy", st, [half])
        self.assertFalse(res["complete"])
        self.assertFalse(res["valid"])
        self.assertEqual(res["missing"], ["a03zm"])
        other = json.loads(json.dumps(part))
        other["structure_sha256"] = "t"
        self.assertFalse(z2fd.assemble_doc(DZ, "toy", st, [other])["complete"])

    def grade(self, zpe, imag=0, conv=True, drop=None, bad=None):
        z2docs, r1docs = {}, {}
        for name in z2fd.Z2_SET:
            r1docs[name] = {"relax_converged": conv,
                            "energies": {"gbrv80": {"ev_per_fu": {"Mg2IrH6-Fm-3m": -10.0,
                                                                  "Mg2IrH5-Cc": -9.0,
                                                                  "Mg2IrH7-R-3m": -12.0}[name]}}}
            if name == drop:
                continue
            z2docs[name] = {"complete": True, "valid": name != bad,
                            "zpe": {"zpe_fu_ev": zpe[name], "n_imag_over_50cm": imag}}
        return z2fd.grade_doc(D1, MC, DZ, z2docs, r1docs)

    def test_grade(self):
        same = {"Mg2IrH6-Fm-3m": 1.0, "Mg2IrH5-Cc": 0.9, "Mg2IrH7-R-3m": 1.1}
        g = self.grade(same)
        self.assertEqual(g["Z2"], "NO RESCUE")
        self.assertAlmostEqual(g["dZPE_T_meV_per_atom"], 0.0, places=9)
        self.assertAlmostEqual(g["dT_reference"], 60.66, delta=0.05)
        self.assertAlmostEqual(g["dT_qe_gbrv80"], 1000.0 * 0.5 / 9.0, places=9)
        self.assertEqual(g["left_out"], [])
        low = {"Mg2IrH6-Fm-3m": 0.0, "Mg2IrH5-Cc": 1.0, "Mg2IrH7-R-3m": 1.0}
        g = self.grade(low)
        self.assertEqual(g["Z2"], "RESCUE")
        self.assertAlmostEqual(g["dZPE_T_meV_per_atom"], -1000.0 / 9.0, places=9)
        self.assertFalse(g["predictions"]["NO RESCUE (95 %)"])
        self.assertEqual(self.grade(same, imag=4)["Z2"], "NOT GRADABLE")
        self.assertEqual(self.grade(same, imag=3)["Z2"], "NO RESCUE")
        self.assertEqual(self.grade(same, conv=False)["Z2"], "NOT GRADABLE")
        g = self.grade(same, drop="Mg2IrH5-Cc")
        self.assertEqual(g["Z2"], "NOT GRADABLE")
        self.assertEqual(g["left_out"], ["Mg2IrH5-Cc"])
        g = self.grade(same, bad="Mg2IrH7-R-3m")
        self.assertEqual(g["Z2"], "NOT GRADABLE")
        self.assertEqual(g["left_out"], ["Mg2IrH7-R-3m"])


if __name__ == "__main__":
    unittest.main()
