# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Munim, Inc. (MV2). Made with AI agents working in MV2's name.
"""Unit tests for dftdiag2 0.1.0 (standard library only; needs the pinned dftdiag.py fetched by
`python dftdiag2.py fetch`; no pw.x needed)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dftdiag2 as d2  # noqa: E402

dd = d2.load_dd()


def fake_results(shift_mev=0.2, ir_shift=0.3, pfd_gap=5.0, ir_a0=3.83, mg_a0=3.20,
                 xc="PBESOL ( 1 4 10 8 0 0 0)", p_ref=10.0):
    """Synthetic converged runs that satisfy every rule at 40 Ry unless told otherwise."""
    res = {}
    ry = 1.0 / (dd.EV_PER_RY * 1000.0)                 # 1 meV in Ry
    for c in d2.A_ECUTS:
        de = 0.0 if c >= 100 else shift_mev * 9.0 * ry * (80.0 / c)
        res["A_v1.00_e%d" % c] = {"converged": True, "energy_ry": -100.0 + de,
                                  "pressure_kbar": p_ref + (0.0 if c >= 100 else 1.0), "xc": xc}
    for c in d2.C_CONV_ECUTS:
        de = 0.0 if c >= 100 else ir_shift * ry
        res["C_a3.80_e%d" % c] = {"converged": True, "energy_ry": -50.0 + de + (3.80 - ir_a0) ** 2,
                                  "xc": xc}
    v0 = dd.volume(dd.mg2irh6(1.0)[0])
    for c in d2.CANDIDATES:
        # E = -P V / const so that P_fd = p_ref + 1 + pfd_gap
        p_target = p_ref + 1.0 + pfd_gap
        k = p_target / dd.RY_BOHR3_TO_KBAR / (dd.BOHR_A ** 3)
        for s in (0.94, 1.06):
            res["B_v%.2f_e%d" % (s, c)] = {"converged": True, "energy_ry": -k * s * v0, "xc": xc}
        for a in (3.70, 3.90):
            res["C_a%.2f_e%d" % (a, c)] = {"converged": True, "energy_ry": -50.0 + (a - ir_a0) ** 2,
                                           "xc": xc}
        res["C_a3.80_e%d" % c]["energy_ry"] = -50.0 + (3.80 - ir_a0) ** 2 + ir_shift * ry
        for a in (3.10, 3.19, 3.28):
            res["D_a%.2f_e%d" % (a, c)] = {"converged": True, "energy_ry": -20.0 + (a - mg_a0) ** 2,
                                           "xc": xc}
    return res


class Basics(unittest.TestCase):
    def test_pinned_import(self):
        self.assertEqual(dd.VERSION, "0.1.0")

    def test_plan(self):
        p = d2.plan()
        tags = [t for t, _, _, _ in p]
        self.assertEqual(len(tags), len(set(tags)))
        self.assertEqual(tags[0], "A_v1.00_e40")
        self.assertEqual(len(p), 5 + 5 + 6 + 6 + 9)

    def test_input_dual(self):
        cell, pos = dd.mg2irh6(1.0)
        txt = d2.make_input(dd, cell, pos, 60, (4, 4, 4), "/p")
        self.assertIn("ecutwfc = 60.0", txt)
        self.assertIn("ecutrho = 480.0", txt)
        self.assertNotIn("ecutrho = 240.0", txt)

    def test_xc(self):
        qe7 = "     Exchange-correlation= PBESOL\n                           (   1   4  10   8   0   0   0)\n"
        self.assertTrue(d2.is_pbesol(d2.xc_of(qe7)))
        qe6 = "     Exchange-correlation      =  SLA  PW   PSX  PSC ( 1  4 10  8 0 0 0)\n"
        self.assertTrue(d2.is_pbesol(d2.xc_of(qe6)))
        pbe = "     Exchange-correlation= PBE\n                           (   1   4   3   4   0   0   0)\n"
        self.assertFalse(d2.is_pbesol(d2.xc_of(pbe)))
        self.assertIsNone(d2.xc_of("nothing"))


class Rules(unittest.TestCase):
    def test_usable(self):
        s = d2.evaluate(fake_results(), dd)
        self.assertEqual(s["ref_ecut"], 120)
        self.assertEqual(s["rule1_cutoff"], 40)
        self.assertEqual(s["verdict"], "USABLE", s["fails"])
        self.assertAlmostEqual(s["C_Ir_a0"][40], 3.83, places=3)

    def test_rule1_moves_up(self):
        # 40 Ry is 1.6 meV/atom off (80/40 * 0.8), 60 Ry is 1.07, 80 Ry is 0.8 -> 80
        s = d2.evaluate(fake_results(shift_mev=0.8), dd)
        self.assertEqual(s["rule1_cutoff"], 80)

    def test_not_usable(self):
        s = d2.evaluate(fake_results(shift_mev=5.0), dd)
        self.assertIsNone(s["rule1_cutoff"])
        self.assertEqual(s["verdict"], "NOT USABLE")

    def test_suspect_cases(self):
        self.assertEqual(d2.evaluate(fake_results(ir_shift=3.0), dd)["verdict"], "SUSPECT")
        self.assertEqual(d2.evaluate(fake_results(pfd_gap=30.0), dd)["verdict"], "SUSPECT")
        self.assertEqual(d2.evaluate(fake_results(ir_a0=3.95), dd)["verdict"], "SUSPECT")
        self.assertEqual(d2.evaluate(fake_results(mg_a0=3.30), dd)["verdict"], "SUSPECT")
        self.assertEqual(d2.evaluate(fake_results(xc="PBE ( 1 4 3 4 0 0 0)"), dd)["verdict"],
                         "SUSPECT")

    def test_reference_falls_back(self):
        res = fake_results()
        res["A_v1.00_e120"]["converged"] = False
        self.assertEqual(d2.evaluate(res, dd)["ref_ecut"], 100)

    def test_lines(self):
        lines = d2.summary_lines(d2.evaluate(fake_results(), dd))
        self.assertTrue(lines[-1].startswith("DIAG2_VERDICT USABLE cutoff=40"))


if __name__ == "__main__":
    unittest.main()
