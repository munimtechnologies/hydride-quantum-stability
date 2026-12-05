# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Munim, Inc. (MV2). Made with AI agents working in MV2's name.
"""Standard-library tests for mlip_c3b_fix1 0.1.1 (NOTE-HPIMD-0.8.1). They use fake orb_models
modules, so they run without orb-models installed. Need mlip_c3b.py (0.1.0) and the pinned
mlorder_core.py next to them."""
import sys
import types
import unittest

import mlip_c3b as base
import mlip_c3b_fix1 as fix


class FakeCalc:
    def __init__(self, model, atoms_adapter=None, device=None):
        self.model, self.adapter, self.device = model, atoms_adapter, device


def install_fake(new_layout, returns_tuple, accepts=("device", "precision", "compile")):
    calls = []

    def loader(**kw):
        calls.append(dict(kw))
        for k in kw:
            if k not in accepts:
                raise TypeError("unexpected keyword %s" % k)
        return ("MODEL", "ADAPTER") if returns_tuple else "MODEL"

    pkg = types.ModuleType("orb_models")
    ff = types.ModuleType("orb_models.forcefield")
    pre = types.ModuleType("orb_models.forcefield.pretrained")
    pre.orb_v3_conservative_inf_mpa = loader
    ff.pretrained = pre
    mods = {"orb_models": pkg, "orb_models.forcefield": ff, "orb_models.forcefield.pretrained": pre}
    calc_mod = types.ModuleType("calc")
    calc_mod.ORBCalculator = FakeCalc
    if new_layout:
        inf = types.ModuleType("orb_models.forcefield.inference")
        mods["orb_models.forcefield.inference"] = inf
        mods["orb_models.forcefield.inference.calculator"] = calc_mod
    else:
        mods["orb_models.forcefield.calculator"] = calc_mod
    for name in [m for m in sys.modules if m.startswith("orb_models")]:
        del sys.modules[name]
    sys.modules.update(mods)
    return calls


class Fix1Tests(unittest.TestCase):
    def tearDown(self):
        for name in [m for m in sys.modules if m.startswith("orb_models")]:
            del sys.modules[name]

    def test_base_is_frozen(self):
        self.assertEqual(base.VERSION, "0.1.0")
        self.assertEqual(sorted(base.MODELS), ["chgnet-0.3.0", "mace-mp-0b3", "orb-v3-cons-inf-mpa"])

    def test_new_layout_tuple(self):
        calls = install_fake(True, True)
        calc, note = fix.make_calc("orb-v3-cons-inf-mpa")
        self.assertEqual((calc.model, calc.adapter, calc.device), ("MODEL", "ADAPTER", "cpu"))
        self.assertEqual(calls[0], {"device": "cpu", "precision": "float64", "compile": False})
        self.assertIn("precision=float64", note)
        self.assertIn("inference.calculator", note)

    def test_old_layout_single_model(self):
        install_fake(False, False)
        calc, note = fix.make_calc("orb-v3-cons-inf-mpa")
        self.assertEqual((calc.model, calc.adapter), ("MODEL", None))
        self.assertIn("forcefield.calculator", note)

    def test_precision_fallback_when_keyword_refused(self):
        calls = install_fake(True, True, accepts=("device",))
        calc, note = fix.make_calc("orb-v3-cons-inf-mpa")
        self.assertIn("precision=package default", note)
        self.assertEqual(calls[-1], {"device": "cpu"})

    def test_other_models_untouched(self):
        self.assertIs(fix._orig_make_calc, base.make_calc)  # main() not called in tests
        with self.assertRaises(SystemExit):
            fix.make_calc("sevennet-0")


if __name__ == "__main__":
    unittest.main()
