# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Munim, Inc. (MV2). Made with AI agents working in MV2's name.
"""Unit tests for dftdiag 0.1.0 (standard library only; no pw.x needed)."""
import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dftdiag as dd  # noqa: E402

SAMPLE = """
     Sum        1891    1891    535                54097    54097    8099
     the Fermi energy is    21.6515 ev
!    total energy              =   -1718.52347723 Ry
     convergence has been achieved in  12 iterations
          total   stress  (Ry/bohr**3)                   (kbar)     P=    -7193.28
!    total energy              =   -1720.35785332 Ry
          total   stress  (Ry/bohr**3)                   (kbar)     P=    -1788.98
   JOB DONE.
"""


class Structures(unittest.TestCase):
    def test_mg2irh6_volume_and_ir_h(self):
        cell, pos = dd.mg2irh6(1.0)
        self.assertAlmostEqual(dd.volume(cell), 484.7727 * dd.BOHR_A ** 3, places=2)
        self.assertEqual(len(pos), 9)
        # Ir-H distance from the dftzpe-insp1 input: 1.717 A
        ir = [sum(pos[8][1][i] * cell[i][j] for i in range(3)) for j in range(3)]
        h = [sum(pos[0][1][i] * cell[i][j] for i in range(3)) for j in range(3)]
        self.assertAlmostEqual(math.dist(ir, h), 1.7170, places=3)
        self.assertAlmostEqual(dd.volume(dd.mg2irh6(1.06)[0]) / dd.volume(cell), 1.06, places=9)

    def test_fcc_hcp(self):
        self.assertAlmostEqual(dd.volume(dd.fcc(3.84)[0]), 3.84 ** 3 / 4.0, places=9)
        a = 3.19
        self.assertAlmostEqual(dd.volume(dd.hcp(a)[0]), math.sqrt(3) / 2 * a * a * 1.624 * a,
                               places=9)

    def test_input(self):
        cell, pos = dd.mg2irh6(1.0)
        txt = dd.pw_input(cell, pos, 88, (4, 4, 4), "/p")
        self.assertIn("ecutwfc = 88.0", txt)
        self.assertIn("ecutrho = 352.0", txt)
        self.assertIn("nat = 9", txt)
        self.assertIn("ntyp = 3", txt)
        self.assertIn("4 4 4 0 0 0", txt)
        self.assertEqual(txt.count("upf"), 3)


class Parsing(unittest.TestCase):
    def test_parse(self):
        r = dd.parse_pw(SAMPLE)
        self.assertEqual(r["energy_ry"], -1720.35785332)     # the last '!' line
        self.assertEqual(r["pressure_kbar"], -1788.98)       # the last P=
        self.assertTrue(r["converged"] and r["job_done"])
        self.assertEqual(r["n_pw"], 8099)
        self.assertEqual(r["fermi_ev"], 21.6515)
        self.assertFalse(dd.parse_pw("nothing")["converged"])

    def test_upf_header(self):
        h = dd.upf_header('<PP_HEADER\n element="Ir"\n pseudo_type="NC"\n z_valence="1.70E+01"\n/>')
        self.assertEqual(h["element"], "Ir")
        self.assertEqual(h["pseudo_type"], "NC")


class Numbers(unittest.TestCase):
    def test_parabola(self):
        xs = [3.7, 3.8, 3.9]
        ys = [(x - 3.83) ** 2 + 1.0 for x in xs]
        a0, c = dd.parabola_min(xs, ys)
        self.assertAlmostEqual(a0, 3.83, places=9)
        self.assertGreater(c, 0)
        self.assertEqual(dd.parabola_min(xs, [1.0, None, 2.0]), (None, None))
        self.assertIsNone(dd.parabola_min(xs, [-y for y in ys])[0])

    def test_p_fd(self):
        # E = -P0 * V (linear) -> P = P0. Use P0 = 1 Ry/bohr^3 -> 147105.08 kbar.
        v1, v2 = 60.0, 70.0
        e1, e2 = -v1 / dd.BOHR_A ** 3, -v2 / dd.BOHR_A ** 3
        self.assertAlmostEqual(dd.p_fd_kbar(e1, e2, v1, v2), dd.RY_BOHR3_TO_KBAR, places=3)
        self.assertIsNone(dd.p_fd_kbar(None, 1.0, v1, v2))

    def test_plan_order_and_summary(self):
        p = dd.plan()
        self.assertEqual(p[0][0], "A_v1.00_e88")
        self.assertEqual(p[1][0], "A_v1.00_e160")
        self.assertEqual(len(p), 2 + 4 + 3 + 6 + 6)
        self.assertEqual(len({t for t, _, _, _ in p}), len(p))
        res = {"A_v1.00_e88": {"energy_ry": -10.0, "converged": True, "pressure_kbar": -5.0},
               "A_v1.00_e160": {"energy_ry": -10.01, "converged": True, "pressure_kbar": 1.0}}
        summ, lines = dd.summarize(res)
        self.assertEqual(summ["A_ref_ecut"], 160)
        self.assertAlmostEqual(summ["A_energy_vs_ref_meV_per_atom"][88],
                               0.01 * dd.EV_PER_RY * 1000.0 / 9.0, places=6)
        self.assertTrue(lines[0].startswith("DIAG_A "))


if __name__ == "__main__":
    unittest.main()
