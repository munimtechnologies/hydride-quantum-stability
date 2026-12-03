# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Munim, Inc. (MV2). Made with AI agents working in MV2's name.
"""Standard-library tests for mlorder_core (AMENDMENT-HPIMD-0.6, control C3 and question Z1)."""
import math
import unittest

import mlorder_core as mc


class StructureTests(unittest.TestCase):
    def setUp(self):
        self.s = mc.structures()

    def test_all_five_present(self):
        self.assertEqual(sorted(self.s), sorted(mc.ORDER))

    def test_atom_count_matches_title(self):
        for k, s in self.s.items():
            self.assertEqual(len(s["atoms"]), s["natoms"], k)

    def test_volume_matches_title(self):
        # The CELL line must reproduce the volume printed in TITL: catches a mistyped
        # lattice parameter or angle.
        for k, s in self.s.items():
            v = mc.volume(mc.cell_from_par(*s["cellpar"]))
            self.assertAlmostEqual(v, s["volume"], delta=0.01, msg=k)

    def test_compositions(self):
        want_h = {"Mg2IrH6-Fm-3m": 6, "Mg2IrH6-Amm2": 6, "Mg2IrH5-Cc": 5,
                  "Mg2IrH7-R-3m": 7, "Mg2IrH7-Fm-3m": 7}
        for k, s in self.s.items():
            c = mc.composition(s)
            n = mc.n_fu(s)
            self.assertGreaterEqual(n, 1)
            self.assertEqual(c["Mg"], 2 * n, k)
            self.assertEqual(c["H"], want_h[k] * n, k)

    def test_no_overlapping_atoms(self):
        # A mistyped coordinate usually puts two atoms on top of each other.
        for k, s in self.s.items():
            self.assertGreater(mc.min_distance(s), 0.9, k)

    def test_cubic_cells_hold_intact_irh6(self):
        self.assertEqual(mc.ir_h_coordination(self.s["Mg2IrH6-Fm-3m"]), [6])
        self.assertEqual(mc.ir_h_coordination(self.s["Mg2IrH7-Fm-3m"]), [6])

    def test_amm2_has_one_broken_cluster(self):
        # Dolui et al.: the lower-energy Amm2 phase has IrH5 units plus interstitial H.
        self.assertEqual(mc.ir_h_coordination(self.s["Mg2IrH6-Amm2"]), [5, 6])

    def test_pressures_near_zero(self):
        for k, s in self.s.items():
            self.assertLess(abs(s["pressure_gpa"]), 0.1, k)


class ReferenceTests(unittest.TestCase):
    def test_frozen_dft_numbers(self):
        d = mc.dft_reference()
        self.assertAlmostEqual(d["dA"], 10.761, delta=0.005)
        self.assertAlmostEqual(d["dT"], 60.661, delta=0.005)
        self.assertAlmostEqual(d["d7"], 80.61, delta=0.005)

    def test_per_fu_divides_by_ir(self):
        s = mc.structures()
        e = mc.per_fu({"Mg2IrH6-Amm2": -2.0, "Mg2IrH6-Fm-3m": -1.0}, s)
        self.assertAlmostEqual(e["Mg2IrH6-Amm2"], -1.0)
        self.assertAlmostEqual(e["Mg2IrH6-Fm-3m"], -1.0)


class GradeTests(unittest.TestCase):
    conv = {k: True for k in mc.NEEDED}

    def test_dft_values_are_faithful(self):
        self.assertEqual(mc.grade_c3(mc.dft_reference(), self.conv), "FAITHFUL")

    def test_wrong_tie_line_sign_is_blind(self):
        self.assertEqual(mc.grade_c3({"dA": 12.0, "dT": -5.0}, self.conv), "BLIND")

    def test_within_margin_is_blind(self):
        self.assertEqual(mc.grade_c3({"dA": 0.5, "dT": 40.0}, self.conv), "BLIND")

    def test_unconverged_is_not_gradable(self):
        conv = dict(self.conv)
        conv["Mg2IrH5-Cc"] = False
        self.assertEqual(mc.grade_c3({"dA": 12.0, "dT": 40.0}, conv), "NOT GRADABLE")

    def test_nan_is_not_gradable(self):
        self.assertEqual(mc.grade_c3({"dA": float("nan"), "dT": 40.0}, self.conv),
                         "NOT GRADABLE")

    def test_zpe_no_rescue(self):
        g, dz = mc.grade_z1({"Mg2IrH6-Fm-3m": 1.00, "Mg2IrH5-Cc": 0.90, "Mg2IrH7-R-3m": 1.06},
                            {k: 0 for k in mc.ZPE_SET}, 60.661)
        self.assertEqual(g, "NO RESCUE")
        self.assertAlmostEqual(dz, 20.0 / 9.0, places=6)

    def test_zpe_rescue(self):
        g, dz = mc.grade_z1({"Mg2IrH6-Fm-3m": 0.38, "Mg2IrH5-Cc": 0.90, "Mg2IrH7-R-3m": 1.06},
                            {k: 0 for k in mc.ZPE_SET}, 60.661)
        self.assertEqual(g, "RESCUE")
        self.assertTrue(dz < -60.661)

    def test_zpe_too_many_imaginary_modes(self):
        n_imag = {k: 0 for k in mc.ZPE_SET}
        n_imag["Mg2IrH7-R-3m"] = 4
        g, _ = mc.grade_z1({"Mg2IrH6-Fm-3m": 1.0, "Mg2IrH5-Cc": 0.9, "Mg2IrH7-R-3m": 1.06},
                           n_imag, 60.661)
        self.assertEqual(g, "NOT GRADABLE")

    def test_zpe_missing_is_not_gradable(self):
        g, dz = mc.grade_z1({"Mg2IrH6-Fm-3m": 1.0}, {}, 60.661)
        self.assertEqual(g, "NOT GRADABLE")
        self.assertIsNone(dz)


if __name__ == "__main__":
    unittest.main()
