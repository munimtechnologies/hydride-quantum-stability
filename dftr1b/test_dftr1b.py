# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Munim, Inc. (MV2). Made with AI agents working in MV2's name.
"""Tests for dftr1b 0.1.0 (standard library; no network, no pw.x). The grade tests need the
pinned dftr1.py next to it (run `python dftr1b.py fetch` first) and are skipped without it:
python -m unittest -v test_dftr1b"""
import json
import os
import tempfile
import unittest

import dftr1b as b

IN80 = """&control
  calculation = 'scf'
  prefix = 'e_gbrv80'
  outdir = './tmp'
  pseudo_dir = '/work/pseudo/gbrv'
/
&system
  ibrav = 0
  nat = 16
  ecutwfc = 80.0
  ecutrho = 640.0
/
K_POINTS automatic
5 5 4 0 0 0
"""
OUT_OK = """
     total energy              =    -874.61528197 Ry
!    total energy              =    -875.76302565 Ry
     estimated scf accuracy    <          7.1E-11 Ry
     Estimated max dynamical RAM per process >       2.16 GB
          total   stress  (Ry/bohr**3)                   (kbar)     P=       -0.28
   JOB DONE.
"""


def have_dftr1():
    try:
        b.load_dftr1()
        return True
    except Exception:
        return False


def frozen_docs():
    """r1-like documents carrying the frozen energies (the two 100 Ry energies missing)."""
    out = {}
    for name in b.STRUCTS:
        en = {}
        for fam, ry in b.FROZEN_RY[name].items():
            en[fam] = {"ok": ry is not None, "energy_ry": ry,
                       "ev_per_fu": None if ry is None else b.per_fu_ev(name, ry)}
        out[name] = {"struct": name, "status": "done", "relax_converged": True,
                     "n_fu": b.N_FU[name], "energies": en}
    return out


def completion(shift_mev_per_fu):
    """Completion documents whose 100 Ry energy is the 80 Ry one plus a shift (meV per f.u.)."""
    out = {}
    for name in b.MISSING:
        e = b.FROZEN_RY[name]["gbrv80"] + b.N_FU[name] * shift_mev_per_fu[name] / 1000.0 / b.RY_EV
        out[name] = {"ok": True, "energy_ry": e, "pressure_kbar": 0.5}
    return out


class TestHelpers(unittest.TestCase):
    def test_to100(self):
        t = b.to100(IN80)
        self.assertIn("prefix = 'e_gbrv100'", t)
        self.assertIn("ecutwfc = 100.0", t)
        self.assertIn("ecutrho = 800.0", t)
        self.assertNotIn("ecutwfc = 80.0", t)
        self.assertEqual(len(t.splitlines()), len(IN80.splitlines()))
        changed = [i for i, (x, y) in enumerate(zip(IN80.splitlines(), t.splitlines())) if x != y]
        self.assertEqual(len(changed), 3)

    def test_to100_refuses(self):
        with self.assertRaises(ValueError):
            b.to100(IN80.replace("ecutrho = 640.0", "ecutrho = 800.0"))
        with self.assertRaises(ValueError):
            b.to100(IN80 + "  ecutwfc = 80.0\n")

    def test_parsers(self):
        self.assertEqual(b.energy_ry(OUT_OK), -875.76302565)
        self.assertTrue(b.scf_ok(OUT_OK))
        self.assertEqual(b.pressure_kbar(OUT_OK), -0.28)
        self.assertEqual(b.est_ram(OUT_OK), "2.16 GB")
        killed = OUT_OK.replace("!    total", "     total").replace("   JOB DONE.\n", "")
        self.assertIsNone(b.energy_ry(killed))
        self.assertFalse(b.scf_ok(killed))
        self.assertFalse(b.scf_ok(OUT_OK + "     convergence NOT achieved after 100 iterations\n"))

    def test_same(self):
        self.assertTrue(b.same(None, None))
        self.assertFalse(b.same(None, -1.0))
        self.assertFalse(b.same(-1.0, None))
        self.assertTrue(b.same(-875.76302565, -875.76302565))
        self.assertFalse(b.same(-875.76302565, -875.76302566))

    def test_lf(self):
        self.assertEqual(b.sha_lf(b"a\r\nb\r\n"), b.sha_lf(b"a\nb\n"))


class TestFrozen(unittest.TestCase):
    def test_tables(self):
        self.assertEqual(sorted(b.FROZEN_RY), sorted(b.STRUCTS))
        self.assertEqual(sorted(b.JOBDIR), sorted(b.STRUCTS))
        for name in b.STRUCTS:
            self.assertEqual(b.FROZEN_RY[name]["gbrv100"] is None, name in b.MISSING)
            self.assertIsNotNone(b.FROZEN_RY[name]["gbrv80"])

    def test_note_numbers(self):
        """The information values written in NOTE-HPIMD-0.9.2a follow from the frozen energies."""
        o80 = b.orderings_from_ry(b.FROZEN_RY, "gbrv80")
        self.assertAlmostEqual(o80["dT"], 60.27, delta=0.02)
        self.assertAlmostEqual(o80["dA"], 9.45, delta=0.02)
        psl = b.orderings_from_ry(b.FROZEN_RY, "psl100")
        self.assertAlmostEqual(psl["dT"], 60.63, delta=0.02)
        self.assertAlmostEqual(psl["dA"], 10.06, delta=0.02)
        self.assertEqual(b.orderings_from_ry(b.FROZEN_RY, "gbrv100"), {})

    def test_check_r1_doc(self):
        docs = frozen_docs()
        for name in b.STRUCTS:
            self.assertEqual(b.check_r1_doc(name, docs[name]), [])
        bad = frozen_docs()["Mg2IrH5-Cc"]
        bad["energies"]["gbrv80"]["energy_ry"] = -875.76302566
        self.assertEqual(len(b.check_r1_doc("Mg2IrH5-Cc", bad)), 1)
        bad = frozen_docs()["Mg2IrH5-Cc"]
        bad["relax_converged"] = False
        self.assertEqual(len(b.check_r1_doc("Mg2IrH5-Cc", bad)), 1)
        self.assertTrue(b.check_r1_doc("Mg2IrH6-Amm2", frozen_docs()["Mg2IrH5-Cc"]))

    def test_check_inputs(self):
        self.assertEqual(b.check_inputs("Mg2IrH5-Cc", IN80, OUT_OK, b.to100(IN80)), [])
        self.assertTrue(b.check_inputs("Mg2IrH5-Cc", IN80, OUT_OK, b.to100(IN80) + "x\n"))
        self.assertTrue(b.check_inputs("Mg2IrH6-Amm2", IN80, OUT_OK, b.to100(IN80)))
        moved = b.to100(IN80).replace("/work/pseudo/gbrv", "/tmp/other")
        self.assertTrue(b.check_inputs("Mg2IrH5-Cc", IN80, OUT_OK, moved))

    def test_fetch_refuses_other_bytes(self):
        with tempfile.TemporaryDirectory(prefix="mv2-dftr1b-test-") as dest:
            self.assertEqual(b.fetch(get=lambda url: b"not the file", dest=dest), 3)
            self.assertEqual(os.listdir(dest), [])
            self.assertEqual(b.fetch(get=lambda url: None, dest=dest), 3)


class TestMerge(unittest.TestCase):
    def test_merge_only_ok(self):
        docs = frozen_docs()
        comp = completion({"Mg2IrH5-Cc": -11.5, "Mg2IrH6-Amm2": -11.5})
        comp["Mg2IrH6-Amm2"]["ok"] = False
        m = b.merge(docs, comp)
        self.assertIsNotNone(m["Mg2IrH5-Cc"]["energies"]["gbrv100"]["ev_per_fu"])
        self.assertIsNone(m["Mg2IrH6-Amm2"]["energies"]["gbrv100"]["ev_per_fu"])
        self.assertIsNone(docs["Mg2IrH5-Cc"]["energies"]["gbrv100"]["ev_per_fu"])   # input untouched
        self.assertEqual(json.dumps(m["Mg2IrH6-Fm-3m"], sort_keys=True),
                         json.dumps(docs["Mg2IrH6-Fm-3m"], sort_keys=True))
        shift = 1000.0 * (m["Mg2IrH5-Cc"]["energies"]["gbrv100"]["ev_per_fu"]
                          - docs["Mg2IrH5-Cc"]["energies"]["gbrv80"]["ev_per_fu"])
        self.assertAlmostEqual(shift, -11.5, places=6)


@unittest.skipUnless(have_dftr1(), "pinned dftr1.py not fetched")
class TestGrade(unittest.TestCase):
    def setUp(self):
        self.d1 = b.load_dftr1()

    def test_constants_agree(self):
        self.assertEqual(self.d1.VERSION, "0.1.0")
        self.assertEqual(self.d1.RY_EV, b.RY_EV)
        self.assertEqual(tuple(self.d1.STRUCTS), b.STRUCTS)
        self.assertEqual(self.d1.LIM_REPEAT_MEV, 1.0)

    def test_first_pass_not_gradable(self):
        g = self.d1.grade(b.merge(frozen_docs(), {}))
        self.assertEqual(g["R1"], "NOT GRADABLE")
        self.assertEqual(g["A1"], "NOT GRADABLE")
        self.assertEqual(g["R1_why"], "energy missing")

    def test_completed_small_shift(self):
        comp = completion({"Mg2IrH5-Cc": -11.5, "Mg2IrH6-Amm2": -11.5})
        g = self.d1.grade(b.merge(frozen_docs(), comp))
        self.assertEqual(g["R1"], "REPLICATED")
        self.assertEqual(g["A1"], "CONFIRMED")
        self.assertEqual(g["R1_nearer"], "Dolui 60.66")
        o = g["orderings_meV_per_atom"]
        self.assertAlmostEqual(o["gbrv80"]["dT"], 60.27, delta=0.02)
        self.assertLess(abs(o["gbrv100"]["dT"] - o["gbrv80"]["dT"]), 0.05)
        self.assertLess(abs(o["gbrv100"]["dA"] - o["gbrv80"]["dA"]), 0.05)

    def test_completed_large_shift_not_gradable(self):
        comp = completion({"Mg2IrH5-Cc": 20.0, "Mg2IrH6-Amm2": 20.0})
        g = self.d1.grade(b.merge(frozen_docs(), comp))
        self.assertEqual(g["R1"], "NOT GRADABLE")
        self.assertEqual(g["A1"], "NOT GRADABLE")
        self.assertIn("moves", g["R1_why"])

    def test_one_missing(self):
        comp = completion({"Mg2IrH5-Cc": -11.5, "Mg2IrH6-Amm2": -11.5})
        del comp["Mg2IrH6-Amm2"]
        g = self.d1.grade(b.merge(frozen_docs(), comp))
        self.assertEqual(g["R1"], "REPLICATED")
        self.assertEqual(g["A1"], "NOT GRADABLE")


if __name__ == "__main__":
    unittest.main()
