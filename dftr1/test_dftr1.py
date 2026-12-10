# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Munim, Inc. (MV2). Made with AI agents working in MV2's name.
"""Tests for dftr1 0.1.0 (standard library; no network, no pw.x). Needs the pinned
dftzpe_core.py and mlorder_core.py next to it (run `python dftr1.py fetch` first):
python -m unittest -v test_dftr1"""
import os
import tempfile
import time
import unittest

import dftr1 as d

MC, DZ = d.load()
FAMS = ("gbrv80", "gbrv100", "psl100")


def dolui_fu():
    s = MC.structures()
    return {k: s[k]["enthalpy_ev"] / MC.n_fu(s[k]) for k in d.STRUCTS}


def docs(shift=None, conv=None):
    """Per-structure docs with Dolui's enthalpies per f.u.; shift = {(fam, struct): eV per f.u.}."""
    e = dolui_fu()
    shift = shift or {}
    conv = conv or {}
    out = {}
    for k in d.STRUCTS:
        out[k] = {"struct": k, "relax_converged": conv.get(k, True),
                  "energies": {f: {"ev_per_fu": e[k] + shift.get((f, k), 0.0)} for f in FAMS}}
    return out


class TestPins(unittest.TestCase):
    def test_blob_sha1(self):
        self.assertEqual(d.git_blob_sha1(b""), "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391")
        self.assertEqual(d.git_blob_sha1(b"hello\n"), "ce013625030ba8dba906f756967f9e9ca394464a")

    def test_pinned_versions(self):
        self.assertEqual(DZ.VERSION, "0.1.1")
        self.assertEqual(MC.VERSION, "0.1.0")

    def test_fetch_refuses_other_bytes(self):
        with tempfile.TemporaryDirectory(prefix="mv2-dftr1-test-") as dest:
            self.assertEqual(d.fetch(get=lambda url: b"not the file", dest=dest), 3)
            self.assertEqual(os.listdir(dest), [])

    def test_pseudo_pins(self):
        for table in (d.GBRV, d.PSL):
            self.assertEqual(sorted(table), ["H", "Ir", "Mg"])
            for fname, sha in table.values():
                self.assertEqual(len(sha), 64)
                self.assertTrue(fname.upper().endswith(".UPF"))

    def test_prep_requires_gbrv(self):
        with tempfile.TemporaryDirectory(prefix="mv2-dftr1-test-") as root:
            self.assertEqual(d.prep(os.path.join(root, "p"), root, get=lambda url: b"x"), 3)
            self.assertTrue(os.path.isfile(os.path.join(root, "pseudo_info.json")))


class TestSettings(unittest.TestCase):
    def test_meshes_match_amendment_07(self):
        for k in d.R1_SET:
            self.assertEqual(tuple(d.K_RELAX[k]), tuple(DZ.K_PH[k]))
            self.assertEqual(tuple(d.K_E[k]), tuple(DZ.K_E[k]))
        self.assertEqual(d.K_RELAX["Mg2IrH6-Amm2"][1], d.K_RELAX["Mg2IrH6-Amm2"][2])
        self.assertEqual(d.K_E["Mg2IrH6-Amm2"][1], d.K_E["Mg2IrH6-Amm2"][2])

    def test_frozen_numbers(self):
        self.assertEqual((d.ECUT, d.ECUT_REPEAT, d.DUAL), (80.0, 100.0, 8.0))
        self.assertEqual((d.LIM_REPEAT_MEV, d.R1_WINDOW_MEV, d.A1_MARGIN_MEV), (1.0, 15.0, 1.0))
        self.assertEqual(d.R1_WINDOW_MEV, DZ.R1_WINDOW_MEV)


class TestCells(unittest.TestCase):
    def test_amm2_orientation(self):
        s = MC.structures()["Mg2IrH6-Amm2"]
        rows = d.amm2_rows(s["cellpar"])
        self.assertIsNotNone(rows)
        for got, want in zip(DZ.cellpar(rows), s["cellpar"]):
            self.assertAlmostEqual(got, want, places=6)
        self.assertGreater(DZ.det3(rows), 0.0)
        self.assertAlmostEqual(MC.volume(rows), MC.volume(MC.cell_from_par(*s["cellpar"])), places=6)
        self.assertGreaterEqual(DZ.count_sym_ops(rows, s["atoms"]), 4)

    def test_other_cells_are_qe_cell(self):
        s = MC.structures()
        for k in d.R1_SET:
            self.assertEqual(d.cell_rows(MC, DZ, k, s[k]["cellpar"]), DZ.qe_cell(k, s[k]["cellpar"]))

    def test_amm2_rows_refuses_other_shapes(self):
        self.assertIsNone(d.amm2_rows([6.5, 4.6, 4.7, 88.0, 90.0, 90.0]))


class TestInput(unittest.TestCase):
    def setUp(self):
        s = MC.structures()["Mg2IrH6-Fm-3m"]
        self.rows = DZ.qe_cell("Mg2IrH6-Fm-3m", s["cellpar"])
        self.atoms = s["atoms"]

    def test_cutoffs_and_restore(self):
        t = d.write_input(DZ, "scf", self.rows, self.atoms, (2, 2, 2), "t", "/p", 80.0)
        self.assertIn("ecutwfc = 80.0", t)
        self.assertIn("ecutrho = 640.0", t)
        self.assertIn("pseudo_dir = '/p'", t)
        self.assertEqual((DZ.ECUTWFC, DZ.ECUTRHO), (88.0, 352.0))
        t = d.write_input(DZ, "vc-relax", self.rows, self.atoms, (2, 2, 2), "t", "/p", 100.0)
        self.assertIn("ecutrho = 800.0", t)
        self.assertIn("nstep = 150", t)
        self.assertEqual((DZ.ECUTWFC, DZ.ECUTRHO), (88.0, 352.0))

    def test_output_helpers(self):
        txt = ("     Exchange-correlation= PBESOL\n                           (   1   4  10   8   0   0   0)\n"
               "!    total energy              =    -438.99658152 Ry\n     JOB DONE.\n")
        self.assertTrue(d.scf_ok(txt))
        self.assertEqual(d.n_scf(txt), 1)
        self.assertEqual(d.xc_of(txt), "PBESOL")
        self.assertFalse(d.scf_ok(txt + "     convergence NOT achieved after 100 iterations\n"))

    def test_deadline(self):
        with tempfile.TemporaryDirectory(prefix="mv2-dftr1-test-") as root:
            p = os.path.join(root, "t0.txt")
            now = time.time()
            with open(p, "w") as fh:
                fh.write("%d\n" % int(now - 1000))
            dl = d.deadline_from(50000.0, p, 720, margin_s=1200.0, now=now)
            self.assertAlmostEqual(dl, int(now - 1000) + 43200 - 1200, places=3)
            self.assertAlmostEqual(d.deadline_from(100.0, p, 720, now=now), now + 100.0, places=6)


class TestGrade(unittest.TestCase):
    def test_dolui_numbers_replicate(self):
        g = d.grade(docs())
        o = g["orderings_meV_per_atom"]["gbrv80"]
        ref = MC.orderings(dolui_fu())
        self.assertAlmostEqual(o["dT"], ref["dT"], places=9)
        self.assertAlmostEqual(o["dA"], ref["dA"], places=9)
        self.assertLess(abs(o["dT"] - d.DOLUI_DT), 0.01)
        self.assertLess(abs(o["dA"] - d.DOLUI_DA), 0.01)
        self.assertEqual(g["R1"], "REPLICATED")
        self.assertEqual(g["R1_nearer"], "Dolui 60.66")
        self.assertEqual(g["A1"], "CONFIRMED")
        self.assertAlmostEqual(g["psl_minus_gbrv80_dT"], 0.0, places=9)
        self.assertEqual(len(d.grade_lines(g)), 3)

    def test_repeat_moves_too_much(self):
        g = d.grade(docs({("gbrv100", "Mg2IrH6-Fm-3m"): 0.02}))      # 2.22 meV/atom
        self.assertEqual(g["R1"], "NOT GRADABLE")
        self.assertEqual(g["A1"], "NOT GRADABLE")
        g = d.grade(docs({("gbrv100", "Mg2IrH6-Fm-3m"): 0.008}))     # 0.89 meV/atom
        self.assertEqual(g["R1"], "REPLICATED")

    def test_unconverged(self):
        g = d.grade(docs(conv={"Mg2IrH5-Cc": False}))
        self.assertEqual(g["R1"], "NOT GRADABLE")
        self.assertEqual(g["A1"], "CONFIRMED")
        g = d.grade(docs(conv={"Mg2IrH6-Amm2": False}))
        self.assertEqual(g["R1"], "REPLICATED")
        self.assertEqual(g["A1"], "NOT GRADABLE")

    def test_not_replicated_and_contradicted(self):
        up = {(f, "Mg2IrH6-Fm-3m"): 0.2 for f in FAMS}                 # +22.2 meV/atom
        g = d.grade(docs(up))
        self.assertEqual(g["R1"], "NOT REPLICATED")
        self.assertEqual(g["A1"], "CONFIRMED")
        down = {(f, "Mg2IrH6-Fm-3m"): -0.2 for f in FAMS}
        g = d.grade(docs(down))
        self.assertEqual(g["R1"], "NOT REPLICATED")
        self.assertEqual(g["A1"], "CONTRADICTED")
        tie = {(f, "Mg2IrH6-Fm-3m"): -0.0968 for f in FAMS}            # dA about 0.00
        self.assertEqual(d.grade(docs(tie))["A1"], "TIE")

    def test_missing_psl_is_fine(self):
        x = docs()
        for k in d.STRUCTS:
            x[k]["energies"]["psl100"] = {"skipped": "time"}
        g = d.grade(x)
        self.assertEqual(g["R1"], "REPLICATED")
        self.assertIsNone(g["psl_minus_gbrv80_dT"])


if __name__ == "__main__":
    unittest.main()
