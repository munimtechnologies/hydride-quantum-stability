# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Munim, Inc. (MV2). Made with AI agents working in MV2's name.
"""Tests for dftdiag3 0.1.0 (standard library; no network, no pw.x):
python -m unittest -v test_dftdiag3"""
import json
import os
import tempfile
import unittest

import dftdiag3 as d3

# The summary numbers dftdiag2-v1 printed for the GBRV set (results/dftdiag2-v1/diag2.txt).
GBRV = {"ref_ecut": 120, "C_ref_ecut": 120, "verdict": "NOT USABLE", "rule1_cutoff": None,
        "A_dE_meV_per_atom": {"40": 9.0177, "60": 4.5431, "80": 2.5838, "100": 1.2941, "120": 0.0},
        "C_Ir_dE_meV_per_atom": {"40": 64.6302, "60": 32.4349, "80": 20.2227, "100": 9.6931, "120": 0.0},
        "A_dP_kbar": {"40": -0.17, "60": 0.45, "80": 1.3, "100": 1.79, "120": 0.0},
        "A_P_kbar": {"40": -3.99, "60": -3.37, "80": -2.52, "100": -2.03, "120": -3.82},
        "B_P_fd_kbar": {"40": 2.1242, "60": 2.0138, "80": 1.9781},
        "C_Ir_a0": {"40": 3.8319, "60": 3.8322, "80": 3.8321},
        "D_Mg_a0": {"40": 3.1816, "60": 3.1813, "80": 3.1812},
        "rule4_all_pbesol": True}

PAW = (b'<UPF version="2.0.1">\n<PP_INFO>\nGenerated using "atomic" code\n'
       b'Pseudopotential type: PAW\nFunctional:  SLA  PW   PSX  PSC\n</PP_INFO>\n'
       b'<PP_HEADER element="Ir" pseudo_type="PAW" functional="PBESOL"/>\n</UPF>\n')
USPP = (b'<UPF version="2.0.1">\n<PP_HEADER element="Ir" pseudo_type="USPP" is_paw="F" '
        b'functional="PBESOL"/>\n</UPF>\n')


class FakeD2:
    @staticmethod
    def load_dd():
        return None

    @staticmethod
    def upf_info(text, dd):
        return {"len": len(text)}


class TestDiff(unittest.TestCase):
    def test_gbrv_numbers(self):
        d = d3.diff_info(GBRV)
        r = d["residual_meV_per_atom"]
        self.assertAlmostEqual(r[40], 1.8366, places=3)
        self.assertAlmostEqual(r[60], 0.9392, places=3)
        self.assertAlmostEqual(r[80], 0.3368, places=3)
        self.assertAlmostEqual(r[120], 0.0, places=9)
        self.assertEqual(d["cutoff"], 60)
        self.assertEqual(d["verdict"], "USABLE FOR DIFFERENCES")
        self.assertEqual(d["fails"], [])

    def test_int_keys_work_too(self):
        s = dict(GBRV)
        for k in ("A_dE_meV_per_atom", "C_Ir_dE_meV_per_atom", "A_dP_kbar", "A_P_kbar", "B_P_fd_kbar",
                  "C_Ir_a0", "D_Mg_a0"):
            s[k] = {int(c): v for c, v in GBRV[k].items()}
        self.assertEqual(d3.diff_info(s)["cutoff"], 60)

    def test_pressure_limit_blocks_cutoff(self):
        s = dict(GBRV)
        s["A_dP_kbar"] = {"40": -0.17, "60": 6.0, "80": 1.3, "100": 1.79, "120": 0.0}
        self.assertEqual(d3.diff_info(s)["cutoff"], 80)

    def test_no_cutoff(self):
        s = dict(GBRV)
        s["C_Ir_dE_meV_per_atom"] = {"40": 0.0, "60": 0.0, "80": 0.0, "100": 0.0, "120": 0.0}
        d = d3.diff_info(s)
        self.assertIsNone(d["cutoff"])
        self.assertEqual(d["verdict"], "NONE")
        self.assertEqual(len(d["fails"]), 1)

    def test_different_references(self):
        s = dict(GBRV)
        s["C_ref_ecut"] = 100
        d = d3.diff_info(s)
        self.assertFalse(d["same_ref"])
        self.assertEqual(d["verdict"], "NONE")

    def test_rule3_and_rule4_make_it_suspect(self):
        s = dict(GBRV)
        s["C_Ir_a0"] = {"40": 3.8319, "60": 3.99, "80": 3.8321}
        s["rule4_all_pbesol"] = False
        d = d3.diff_info(s)
        self.assertEqual(d["cutoff"], 60)
        self.assertEqual(d["verdict"], "SUSPECT")
        self.assertEqual(len(d["fails"]), 2)

    def test_lines(self):
        d = d3.diff_info(GBRV)
        lines = d3.diff_lines(GBRV, d)
        self.assertEqual(len(lines), 3)
        self.assertTrue(lines[0].startswith("DIAG3_VERDICT_0.9 NOT USABLE"))
        self.assertIn("USABLE FOR DIFFERENCES cutoff=60", lines[2])


class TestPrep(unittest.TestCase):
    def test_file_check(self):
        self.assertTrue(d3.looks_like_pbesol_paw(PAW))
        self.assertFalse(d3.looks_like_pbesol_paw(USPP))
        self.assertFalse(d3.looks_like_pbesol_paw(b"<html>404 not found</html>"))

    def test_candidate_order(self):
        for el in ("H", "Mg", "Ir"):
            self.assertEqual(len(d3.PSL_CANDIDATES[el]), 2)
            self.assertTrue(all(el + ".pbesol-" in f and "kjpaw_psl" in f and ".rel-" not in f
                                for f in d3.PSL_CANDIDATES[el]))
            self.assertIn("1.0.0", d3.PSL_CANDIDATES[el][0])

    def test_first_served_file_wins(self):
        served = {"H.pbesol-kjpaw_psl.0.1.UPF": PAW, "Mg.pbesol-spnl-kjpaw_psl.1.0.0.UPF": PAW,
                  "Mg.pbesol-n-kjpaw_psl.0.3.0.UPF": PAW, "Ir.pbesol-n-kjpaw_psl.1.0.0.UPF": USPP,
                  "Ir.pbesol-n-kjpaw_psl.0.2.3.UPF": PAW}
        with tempfile.TemporaryDirectory(prefix="mv2-dftdiag3-test-") as out:
            rc = d3.prep(out, get=served.get, d2=FakeD2, dd=None)
            self.assertEqual(rc, 0)
            with open(os.path.join(out, "pseudo_info.json")) as fh:
                info = json.load(fh)
            self.assertEqual(info["H"]["file"], "H.pbesol-kjpaw_psl.0.1.UPF")
            self.assertEqual(info["H"]["choice_index"], 1)
            self.assertEqual(info["Mg"]["file"], "Mg.pbesol-spnl-kjpaw_psl.1.0.0.UPF")
            self.assertEqual(info["Ir"]["file"], "Ir.pbesol-n-kjpaw_psl.0.2.3.UPF")
            for el in ("H", "Mg", "Ir"):
                self.assertTrue(os.path.isfile(os.path.join(out, "pseudo", el + ".upf")))
                self.assertEqual(len(info[el]["sha256"]), 64)

    def test_missing_element_fails(self):
        with tempfile.TemporaryDirectory(prefix="mv2-dftdiag3-test-") as out:
            self.assertEqual(d3.prep(out, get=lambda f: None, d2=FakeD2, dd=None), 3)

    def test_pin_constants(self):
        self.assertEqual(len(d3.D2_SHA256), 64)
        self.assertIn("98bf224ed0d79d7fdb00fabdc2bc62c3b30a76b2/dftdiag2/dftdiag2.py", d3.D2_URL)
        self.assertEqual((d3.LIM_E_MEV, d3.LIM_P_KBAR, d3.LIM_PFD_KBAR, d3.LIM_A0_FRAC),
                         (1.0, 5.0, 20.0, 0.02))


if __name__ == "__main__":
    unittest.main()
