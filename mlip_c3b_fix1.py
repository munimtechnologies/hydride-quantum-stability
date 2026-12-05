# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Munim, Inc. (MV2). Made with AI agents working in MV2's name.
"""mlip_c3b_fix1 0.1.1 -- NOTE-HPIMD-0.8.1: the ORB v3 loader fix for control C3b.

    python mlip_c3b_fix1.py --model orb-v3-cons-inf-mpa --out /out

c3b-orb-v1 failed before computing any energy: orb-models 0.7.0 moved ORBCalculator from
orb_models.forcefield.calculator to orb_models.forcefield.inference.calculator, and its pretrained
loaders now return (model, atoms_adapter). AMENDMENT-HPIMD-0.8 section 4 allows one re-filing whose
fix changes only how the calculator is loaded. This file does exactly that: it imports the frozen
mlip_c3b 0.1.0 unchanged, replaces its make_calc for the ORB key only, and runs mlip_c3b.main.
Every other step (structures, single points, relaxations, orderings, grade_c3) is the 0.1.0 code.
"""
import sys

import mlip_c3b as base

VERSION = "0.1.1"
ORB_KEY = "orb-v3-cons-inf-mpa"
_orig_make_calc = base.make_calc


def _orb_calculator_class():
    """Return (ORBCalculator, module path) for old and new orb-models layouts."""
    try:
        from orb_models.forcefield.inference.calculator import ORBCalculator
        return ORBCalculator, "orb_models.forcefield.inference.calculator"
    except ImportError:
        from orb_models.forcefield.calculator import ORBCalculator
        return ORBCalculator, "orb_models.forcefield.calculator"


def _load_orb(loader):
    """Call the pretrained loader: float64 if the package accepts it (amendment 0.8 table), else its
    default; torch.compile off when the loader has that switch (it does not change the numbers)."""
    tries = [({"device": "cpu", "precision": "float64", "compile": False}, "float64"),
             ({"device": "cpu", "precision": "float64"}, "float64"),
             ({"device": "cpu", "compile": False}, "package default"),
             ({"device": "cpu"}, "package default")]
    last = None
    for kwargs, prec in tries:
        try:
            return loader(**kwargs), prec, sorted(kwargs)
        except TypeError as exc:   # keyword not accepted by this version
            last = exc
            continue
        except ValueError as exc:  # precision string not accepted by this version
            if "precision" in kwargs:
                last = exc
                continue
            raise
    raise SystemExit("FATAL orb loader refused every call: %s" % last)


def make_calc_orb():
    from orb_models.forcefield import pretrained
    loader = getattr(pretrained, "orb_v3_conservative_inf_mpa")
    got, prec, keys = _load_orb(loader)
    cls, where = _orb_calculator_class()
    if isinstance(got, tuple):
        orbff, adapter = got
        calc = cls(orbff, atoms_adapter=adapter, device="cpu")
        api = "tuple(model, atoms_adapter)"
    else:
        calc = cls(got, device="cpu")
        api = "model"
    note = "orb_v3_conservative_inf_mpa precision=%s loader_args=%s returns=%s calculator=%s (fix1 %s)" % (
        prec, ",".join(keys), api, where, VERSION)
    return calc, note


def make_calc(model):
    if model == ORB_KEY:
        return make_calc_orb()
    return _orig_make_calc(model)


def main(argv=None):
    if base.VERSION != "0.1.0":
        raise SystemExit("FATAL mlip_c3b version %s, need the frozen 0.1.0" % base.VERSION)
    base.make_calc = make_calc
    print("MLC3B_FIX1 version=%s replaces the ORB loader only" % VERSION, flush=True)
    return base.main(argv)


if __name__ == "__main__":
    sys.exit(main())
