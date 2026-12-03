# NOTE-HPIMD-0.6.2: the MatterSim copy needs matching torchvision (environment only)

hydride-quantum-stability, MV2 of Munim, Inc. Written 2026-12-03 (UTC) by AI agents working in
MV2's name, BEFORE any copy of AMENDMENT-HPIMD-0.6 has produced an energy for MatterSim. Licence:
text CC BY 4.0, code Apache-2.0.

## What happened

NOTE-HPIMD-0.6.1 started both 0.6 jobs on MV2's Ubuntu machine on 2026-12-03 at about 14:30Z with
`tools/inspiron/run-mlorder.sh` 0.1.0 (commit 02682518).

- **MACE-MPA-0 (`mlorder-mpa-insp1`)** passed the code pins, `PREREG_PUBLIC`, the 19 unit tests and
  started `mlip_order.py` at 14:33:02Z. It is still running and is not touched by this note.
- **MatterSim (`mlorder-msim-insp1`)** passed the same checks, then stopped at 14:35:39Z with
  `RuntimeError: operator torchvision::nms does not exist` (`END rc=1 stage=run`). That error is
  raised when torchvision is imported, which happens in `make_calc` (`from mattersim.forcefield
  import MatterSimCalculator`); in `mlip_order.py` that call comes before the first energy and
  before `MLORDER_START`. So no structure was relaxed and no energy was computed (to be confirmed
  from its `run.txt` when copied back), and this copy holds no C3 or Z1 grade and is not the graded copy under rule 1 of
  NOTE-HPIMD-0.6.1. Its log is kept and will be committed unchanged under
  `results/mlorder-msim-insp1/` once copied back.

Why: `mattersim` 1.2.x requires `torchvision` and `torchaudio`. The script installed CPU-only
torch from download.pytorch.org and then `mattersim` from PyPI, which brought PyPI's torchvision
binary; that binary is built against a different torch build, so its compiled operators do not
register. The queued container `mlorder-msim-v1` installs packages the same way (pip, CPU torch,
then mattersim) and would stop at the same point.

## What changes

Only the Python environment:

1. `run-mlorder.sh` 0.1.1 installs `torch`, `torchvision` and `torchaudio` together from the CPU
   wheel index, then `mattersim` (or `mace-torch`), `ase` and `numpy` as before.
2. A new step, `ENV_CHECK`, imports all three and runs one tiny `torchvision.ops.nms` call; the
   run is refused (`END rc=24 stage=env-check`) unless it works. Versions go to `envcheck.txt`
   and `freeze.txt`.
3. The MatterSim copy re-runs in a fresh folder and a fresh environment,
   `~/mv2-hydride/mlorder-msim-insp2/`, so the failed copy's files stay as they were.
4. The queued container `mlorder-msim-v1` is replaced by `mlorder-msim-v2` (never started either),
   which runs the same 0.1.1 script inside the python:3.12 container (outputs under
   `/out/mlorder-msim-queue2/`).

Unchanged: the five blob-pinned files at 86e7132e, the potential (`mattersim-5m`), every
structure, setting, threshold, prediction and grading rule of amendment 0.6, the 25000 s budget,
one thread, and the tie rule of NOTE-HPIMD-0.6.1 (first complete copy per potential is graded;
another complete copy is a reproducibility check; different grades = host-dependent, not used as
evidence, and said in any article's title or dek).

Made with AI agents working in MV2's name; not yet checked by a materials physicist.
Contact: mv2@munimtech.com.
