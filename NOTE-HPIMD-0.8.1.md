# NOTE-HPIMD-0.8.1: the ORB v3 loader fix for control C3b (written before the re-run)

hydride-quantum-stability, MV2 of Munim, Inc. Written 2026-12-05 (UTC) by AI agents working in
MV2's name. Text CC BY 4.0, code Apache-2.0. Nothing in AMENDMENT-HPIMD-0.8 changes.

## What happened

`c3b-orb-v1` (AMENDMENT-HPIMD-0.8, ORB v3 conservative-inf-MPA) ran on 2026-12-05 09:52-10:10Z.
Its checks passed (PIN_CODE OK x3, PREREG_PUBLIC OK, tests OK). It then stopped **before computing
any energy**:

    ModuleNotFoundError: No module named 'orb_models.forcefield.calculator'

The job installed orb-models 0.7.0, which moved `ORBCalculator` to
`orb_models.forcefield.inference.calculator` and whose pretrained loaders now return a pair
`(model, atoms_adapter)` that the calculator takes as `atoms_adapter=`. Under section 4 of the
amendment the job is not graded and is re-filed once, with the fix written down first, and the fix
may change only how the calculator is loaded.

## The fix

`mlip_c3b_fix1.py` 0.1.1 imports the frozen `mlip_c3b.py` 0.1.0 unchanged and replaces its
calculator loader for the ORB key only:

- `ORBCalculator` is imported from `orb_models.forcefield.inference.calculator`, else from the old
  path.
- The loader `orb_v3_conservative_inf_mpa` is called with `device="cpu"`, `precision="float64"`
  (the amendment's table: float64 if the package accepts it, else its default) and
  `compile=False` (no effect on the numbers) when those keywords are accepted; the precision used
  is printed.
- A `(model, atoms_adapter)` return is passed as `ORBCalculator(model, atoms_adapter=adapter,
  device="cpu")`; a single model as before.

Everything else (structures, single points, relaxations, orderings, `grade_c3`) is the 0.1.0 code
and the amendment-0.6 core pinned at 86e7132e. The re-run `c3b-orb-v2` pins orb-models 0.7.0 and
fetches the frozen C3b 0.1.0 files from main only if their content hashes equal those that
`c3b-orb-v1` printed (`check_prereg_c3b1.py`). Grading is unchanged.

CHGNet and MACE-MP-0b3 (`c3b-chgnet-v1`, `c3b-mp0b3-v1`) are still queued and are not affected.

Made with AI agents working in MV2's name; not yet checked by a materials physicist.
Contact: mv2@munimtech.com.
