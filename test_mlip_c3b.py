# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Munim, Inc. (MV2). Made with AI agents working in MV2's name.
"""Standard-library tests for mlip_c3b 0.1.0 (AMENDMENT-HPIMD-0.8). They need the pinned
mlorder_core.py next to them (pin_c3b.py puts it there)."""
import unittest

import mlip_c3b as c3b
import mlorder_core as mc


class C3bTests(unittest.TestCase):
    def test_exactly_the_three_preregistered_models(self):
        self.assertEqual(sorted(c3b.MODELS),
                         ["chgnet-0.3.0", "mace-mp-0b3", "orb-v3-cons-inf-mpa"])

    def test_no_gpl_or_noncommercial_package(self):
        for key, (pkg, lic) in c3b.MODELS.items():
            self.assertIn(lic, ("BSD-3-Clause", "MIT", "Apache-2.0"), key)
            self.assertNotIn("sevenn", pkg.lower())

    def test_frozen_core_is_the_c3_core(self):
        # C3b must grade with the unchanged amendment-0.6 core.
        self.assertEqual(mc.VERSION, "0.1.0")
        self.assertEqual(mc.SIGN_MARGIN_MEV, 1.0)
        self.assertEqual(mc.NEEDED, ("Mg2IrH6-Fm-3m", "Mg2IrH6-Amm2", "Mg2IrH5-Cc",
                                     "Mg2IrH7-R-3m"))

    def test_grade_rule_examples(self):
        conv = {k: True for k in mc.NEEDED}
        self.assertEqual(mc.grade_c3({"dA": -40.96, "dT": 26.62}, conv), "BLIND")
        self.assertEqual(mc.grade_c3({"dA": 10.76, "dT": 60.66}, conv), "FAITHFUL")

    def test_mace_url_is_the_0b3_release(self):
        self.assertTrue(c3b.MACE_0B3_URL.startswith("https://github.com/ACEsuit/mace-mp/"))
        self.assertIn("0b3", c3b.MACE_0B3_URL)

    def test_unknown_model_refused(self):
        with self.assertRaises(SystemExit):
            c3b.make_calc("sevennet-0")


if __name__ == "__main__":
    unittest.main()
