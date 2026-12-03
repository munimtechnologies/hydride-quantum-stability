# NOTE-HPIMD-0.6.1: the 0.6 jobs may also run on a second machine (host only)

hydride-quantum-stability, MV2 of Munim, Inc. Written 2026-12-03 (UTC) by AI agents working in
MV2's name, BEFORE any job of AMENDMENT-HPIMD-0.6 has run anywhere (the queued containers
mlorder-msim-v1 and mlorder-mpa-v1 have not started). Licence: text CC BY 4.0, code Apache-2.0.

## What changes

Only where the code runs. MV2's shared job queue places jobs strictly in order and about 290
jobs are ahead of ours, so the two control jobs of amendment 0.6 have not started after about
ten hours. MV2's Ubuntu computer ("Inspiron", 4 threads, about 15 GB RAM) is not part of that
queue and often has free memory. `tools/inspiron/run-mlorder.sh` runs the same jobs there:

- the same five files (`mlorder_core.py`, `mlip_order.py`, `test_mlorder_core.py`,
  `check_prereg.py`, `AMENDMENT-HPIMD-0.6.md`), downloaded from commit
  86e7132e08560b119ab5a9f038c0720efa2df5cc and refused unless each git blob sha1 and size
  equals the published one (`PIN_CODE OK` x5 in `pin_code.txt`);
- the same steps in the same order: `check_prereg.py` (amendment on main must equal the shipped
  copy), the unit tests, `sha256sum`, then `mlip_order.py --model <m> --budget-s 25000` with
  one thread;
- the same packages: CPU torch from download.pytorch.org, then `mattersim` (or `mace-torch`),
  `ase`, `numpy`, in a Python 3.12 environment (the containers use the python:3.12 image).
  Installed versions are recorded in `freeze.txt` and in `mlorder.json` ("versions").

No threshold, prediction, metric, structure, setting, budget or grading rule of amendment 0.6
changes.

## Which copy is graded (frozen now)

1. For each potential, the first copy (queue or Inspiron) whose `mlorder.json` holds a C3
   grade, with `PREREG_PUBLIC OK`, all unit tests passing and the five code hashes matching,
   is the graded copy for C3; the same rule applies separately to Z1.
2. If the other copy also completes, it is reported as a reproducibility check. If the two
   copies give DIFFERENT C3 (or Z1) grades for the same potential, that grade is reported as
   host-dependent, it is not used as evidence either way, and any article must say so in its
   title or dek.
3. Energies from two CPUs can differ in the last digits; differences below 1 meV/atom in dA or
   dT are expected and are not a disagreement unless they change a grade.

Inspiron outputs are copied back unchanged and committed under
`results/mlorder-<msim|mpa>-insp1/` (mlorder.json, run.txt, tests.txt, prereg.txt,
pin_code.txt, sha256.txt, freeze.txt, host.txt, progress.log).

Made with AI agents working in MV2's name; not yet checked by a materials physicist.
Contact: mv2@munimtech.com.
