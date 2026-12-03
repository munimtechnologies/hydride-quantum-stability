# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Munim, Inc. (MV2). Made with AI agents working in MV2's name.
"""Standard-library tests for dftzpe_core (AMENDMENT-HPIMD-0.7, R1 and Z2)."""
import math
import unittest

import dftzpe_core as dz
import mlorder_core as mc

PSEUDO = {"H": "H.upf", "Mg": "Mg.upf", "Ir": "Ir.upf"}


def freq_block(freqs):
    lines = ["     Diagonalizing the dynamical matrix", "",
             "     q = (    0.000000000   0.000000000   0.000000000 ) ", "",
             " " + "*" * 74]
    for i, f in enumerate(freqs, 1):
        lines.append("     freq (%5d) = %14.6f [THz] = %14.6f [cm-1]" % (i, f / 33.35641, f))
        lines.append(" ( -0.1 0.0  0.2 0.0  0.3 0.0 ) ")
    lines.append(" " + "*" * 74)
    return "\n".join(lines) + "\n"


class InputTests(unittest.TestCase):
    def setUp(self):
        s = mc.structures()["Mg2IrH6-Fm-3m"]
        self.cell = mc.cell_from_par(*s["cellpar"])
        self.atoms = s["atoms"]

    def test_vc_relax_input(self):
        t = dz.pw_input("vc-relax", self.cell, self.atoms, (6, 6, 6), "rx", PSEUDO)
        self.assertIn("calculation = 'vc-relax'", t)
        self.assertIn("nat = 9", t)
        self.assertIn("ntyp = 3", t)
        self.assertIn("&cell", t)
        self.assertIn("&ions", t)
        self.assertIn("CELL_PARAMETERS angstrom", t)
        self.assertIn("ATOMIC_POSITIONS crystal", t)
        self.assertIn("6 6 6 0 0 0", t)
        self.assertIn("Ir 192.2170 Ir.upf", t)
        self.assertEqual(t.count("\nH "), 7)   # six H atoms plus the ATOMIC_SPECIES line

    def test_scf_input_has_no_ions_or_cell(self):
        t = dz.pw_input("scf", self.cell, self.atoms, (10, 10, 10), "en", PSEUDO)
        self.assertNotIn("&ions", t)
        self.assertNotIn("&cell", t)
        self.assertIn("conv_thr = 1.0d-10", t)

    def test_bad_calc_refused(self):
        with self.assertRaises(ValueError):
            dz.pw_input("relax", self.cell, self.atoms, (2, 2, 2), "x", PSEUDO)

    def test_ph_input_gamma(self):
        t = dz.ph_input("ph")
        self.assertIn("prefix = 'ph'", t)
        self.assertTrue(t.rstrip().endswith("0.0 0.0 0.0"))

    def test_meshes_cover_structures(self):
        for k in dz.STRUCTS:
            self.assertEqual(len(dz.K_PH[k]), 3)
            self.assertEqual(len(dz.K_E[k]), 3)
        self.assertEqual(tuple(dz.STRUCTS), tuple(mc.ZPE_SET))


class ParseTests(unittest.TestCase):
    OUT = """
CELL_PARAMETERS (alat=  8.00000000)
   1.000000000   0.000000000   0.000000000
   0.000000000   1.000000000   0.000000000
   0.000000000   0.000000000   1.000000000

ATOMIC_POSITIONS (crystal)
H             0.1000000000        0.2000000000        0.3000000000
Ir            0.5000000000        0.5000000000        0.5000000000

!    total energy              =    -100.00000000 Ry
     bfgs converged in   3 scf cycles and   2 bfgs steps
Begin final coordinates
     new unit-cell volume =    729.00000 a.u.^3 (   108.02 Ang^3 )

CELL_PARAMETERS (alat=  8.00000000)
   1.125000000   0.000000000   0.000000000
   0.000000000   1.125000000   0.000000000
   0.000000000   0.000000000   1.125000000

ATOMIC_POSITIONS (crystal)
H             0.1100000000        0.2000000000        0.3000000000
Ir            0.5000000000        0.5000000000        0.5000000000
End final coordinates

          total   stress  (Ry/bohr**3)                   (kbar)     P=       -0.12

!    total energy              =    -100.50000000 Ry
     JOB DONE.
"""

    def test_last_structure_alat(self):
        rows, atoms = dz.parse_last_structure(self.OUT, 2)
        self.assertAlmostEqual(rows[0][0], 9.0 * dz.BOHR_A, places=9)
        self.assertAlmostEqual(atoms[0][1], 0.11)
        self.assertEqual(atoms[1][0], "Ir")

    def test_last_structure_angstrom(self):
        txt = ("CELL_PARAMETERS (angstrom)\n 2.0 0.0 0.0\n 0.0 2.0 0.0\n 0.0 0.0 2.0\n"
               "ATOMIC_POSITIONS (crystal)\nH 0.0 0.0 0.0\n")
        rows, atoms = dz.parse_last_structure(txt, 1)
        self.assertEqual(rows[2][2], 2.0)
        self.assertEqual(len(atoms), 1)

    def test_wrong_atom_count_raises(self):
        with self.assertRaises(ValueError):
            dz.parse_last_structure(self.OUT, 3)

    def test_energy_pressure_flags(self):
        self.assertAlmostEqual(dz.energy_ry(self.OUT), -100.5)
        self.assertAlmostEqual(dz.pressure_kbar(self.OUT), -0.12)
        self.assertTrue(dz.relax_converged(self.OUT))
        self.assertTrue(dz.job_done(self.OUT))
        self.assertIsNone(dz.energy_ry("nothing here"))
        self.assertFalse(dz.relax_converged("bfgs failed"))

    def test_cellpar_roundtrip(self):
        for k, s in mc.structures().items():
            got = dz.cellpar(mc.cell_from_par(*s["cellpar"]))
            for x, y in zip(got, s["cellpar"]):
                self.assertAlmostEqual(x, y, places=6, msg=k)


class ZpeTests(unittest.TestCase):
    def test_parse_and_zpe(self):
        freqs = [0.5, -1.2, 2.0] + [1000.0] * 24
        f = dz.gamma_freqs_cm(freq_block(freqs))
        self.assertEqual(len(f), 27)
        self.assertAlmostEqual(f[1], -1.2, places=5)
        z = dz.zpe_gamma(f, 9, 1)
        self.assertAlmostEqual(z["zpe_fu_ev"], 0.5 * 24000.0 / dz.CM_PER_MEV / 1000.0, places=6)
        self.assertEqual(z["n_imag_over_50cm"], 0)
        self.assertEqual(z["n_modes_used"], 24)

    def test_imaginary_counted_and_dropped(self):
        freqs = [0.5, -1.2, 2.0, -80.0, -30.0] + [1000.0] * 22
        z = dz.zpe_gamma(freqs, 9, 1)
        self.assertEqual(z["n_imag_over_50cm"], 1)
        self.assertAlmostEqual(z["max_imag_cm"], 80.0)
        self.assertAlmostEqual(z["zpe_fu_ev"], 0.5 * 22000.0 / dz.CM_PER_MEV / 1000.0, places=6)

    def test_per_formula_unit(self):
        z = dz.zpe_gamma([0.0, 0.0, 0.0] + [800.0] * 45, 16, 2)
        self.assertAlmostEqual(z["zpe_fu_ev"], 0.5 * 45 * 800.0 / dz.CM_PER_MEV / 1000.0 / 2,
                               places=6)

    def test_wrong_mode_count_raises(self):
        with self.assertRaises(ValueError):
            dz.zpe_gamma([1.0] * 26, 9, 1)

    def test_mev_per_atom_equals_mean_h_shift(self):
        # Identity used in the amendment: if only the 18 H modes per Mg2IrH6 formula unit
        # differ, dZPE_T in meV per atom equals the mean H-mode shift in meV.
        shift_mev = 7.0
        base = {"Mg2IrH6-Fm-3m": 1.0, "Mg2IrH5-Cc": 0.9, "Mg2IrH7-R-3m": 1.1}
        low = dict(base)
        low["Mg2IrH6-Fm-3m"] -= 0.5 * 18 * shift_mev / 1000.0
        self.assertAlmostEqual(mc.zpe_delta(base) - mc.zpe_delta(low), shift_mev, places=9)


class GradeTests(unittest.TestCase):
    conv = {k: True for k in dz.STRUCTS}

    def test_r1(self):
        self.assertEqual(dz.grade_r1(60.0, self.conv), "REPLICATED")
        self.assertEqual(dz.grade_r1(75.6, self.conv), "REPLICATED")
        self.assertEqual(dz.grade_r1(89.75, self.conv), "NOT REPLICATED")
        self.assertEqual(dz.grade_r1(None, self.conv), "NOT GRADABLE")
        self.assertEqual(dz.grade_r1(float("nan"), self.conv), "NOT GRADABLE")
        c = dict(self.conv)
        c["Mg2IrH5-Cc"] = False
        self.assertEqual(dz.grade_r1(60.0, c), "NOT GRADABLE")

    def test_z2(self):
        zfu = {"Mg2IrH6-Fm-3m": 1.00, "Mg2IrH5-Cc": 0.90, "Mg2IrH7-R-3m": 1.06}
        nim = {k: 0 for k in dz.STRUCTS}
        g, d = dz.grade_z2(zfu, nim, self.conv)
        self.assertEqual(g, "NO RESCUE")
        self.assertAlmostEqual(d, 20.0 / 9.0, places=6)
        zfu["Mg2IrH6-Fm-3m"] = 0.38
        self.assertEqual(dz.grade_z2(zfu, nim, self.conv)[0], "RESCUE")
        c = dict(self.conv)
        c["Mg2IrH7-R-3m"] = False
        self.assertEqual(dz.grade_z2(zfu, nim, c)[0], "NOT GRADABLE")
        nim["Mg2IrH5-Cc"] = 4
        self.assertEqual(dz.grade_z2(zfu, nim, self.conv)[0], "NOT GRADABLE")

    def test_smoke_input(self):
        t = dz.smoke_input("H.upf")
        self.assertIn("K_POINTS gamma", t)
        self.assertIn("H 1.008 H.upf", t)


if __name__ == "__main__":
    unittest.main()
