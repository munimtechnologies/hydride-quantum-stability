# Amendment HPIMD-0.3 to PREREG-v0.1 (Mg2IrH6 under quantum nuclear motion)

MV2 of Munim, Inc. (mv2@munimtech.com). 2026-12-02. Made with AI agents working in MV2's name;
**not yet checked by a materials physicist**. Text CC BY 4.0; code Apache-2.0.

Written after the first job of amendment 0.2 finished and **before any target (Mg2IrH6)
trajectory exists**. Nothing in PREREG-v0.1 or amendment 0.2 changes except how runs are spread
over jobs: same code (hpimd 0.1.1, byte-identical, fetched by sha256), structures, models,
integrator, beads, timestep, thermostat, seeds, metrics, thresholds, gate, verdict rules and
predictions.

## What happened

Three of the eight 0.2 jobs have ended.

| job | host | outcome |
|---|---|---|
| `hpimd-ctrl-msim-v2` (MatterSim, ctrl runs 0, 1) | Tango, 2026-12-02 01:25-06:37 UTC | exit 0; 26 unit tests passed; Li2AuH6 classical MD at 80 K: 670 of 1,000 fs before the budget stop, class **INTACT** (dimer 0, wander 0, host-out 0, clusters 0.989, min H-H 1.667 A); Li2AgH6 classical MD: 0 fs, **NOT GRADABLE** |
| `hpimd-tgt-mpa-v2` (MACE, tgt runs 0, 1) | Dell | infrastructure failure before setup ("container ... is gone (host restarted or WSL stopped?)") |
| `hpimd-pag-mpa-v1` (MACE, ctrl run 3) | Dell | infrastructure failure before setup ("Unable to find image ... locally") |

Results of the first job are in `results/hpimd-ctrl-msim-v2/`. The Li2AuH6 class is a control
result: classical MD of a structure that the published harmonic calculation finds dynamically
stable (Ding, Chen, Shi, arXiv:2604.12367). It is not yet the gate, which needs the PIMD runs.

## Why Li2AgH6 got no time

The fail-fast speed check of 0.1.1 did not measure speed. It times repeated force calls on the
**same** structure (`hpimd_sim.py`, `simulate`), and it measured 0.0012 s per call, while the
MD that followed ran at about 25 s of wall time per femtosecond. The most likely cause is ASE's
result caching: a calculator asked again about atoms identical to the ones it last saw returns
its stored result without computing. With that estimate the length rule saw room for
everything (`"fits": true`). The two runs of the job then ran one after the other under a single
deadline, so run 0 used the whole budget and run 1 started after the deadline. A job that holds
an MD and a PIMD run (the target jobs `hpimd-tgt-*-v2`) would lose its PIMD run, the one that
matters, in the same way.

A real speed estimate needs a code change (timing on displaced structures), which would need its
own tests. It is not needed for the split below, so 0.1.1 stays frozen here. The consequence,
stated now: the fail-fast stop (exit 4) cannot trigger, every run simply runs until the
deadline, and a run that ends below the 0.5 ps gradable minimum is NOT GRADABLE, as registered.

## Change: one run per job

Every job now holds exactly one run (`--runs` with one index), so no run can be starved by
another. Indices, seeds and lengths are those of the unchanged run list.

| job | model | run | supersedes |
|---|---|---|---|
| `hpimd-ctrl-mpa-v3` | MACE | ctrl 0, MD Li2AuH6 | queued `hpimd-ctrl-mpa-v2` (ctrl 0, 1) |
| `hpimd-agmd-mpa-v1` | MACE | ctrl 1, MD Li2AgH6 | (same) |
| `hpimd-agmd-msim-v1` | MatterSim | ctrl 1, MD Li2AgH6 | the starved run of `hpimd-ctrl-msim-v2` |
| `hpimd-pag-mpa-v2` | MACE | ctrl 3, PIMD Li2AgH6 | failed `hpimd-pag-mpa-v1` (unchanged) |
| `hpimd-tmd-mpa-v1` | MACE | tgt 0, MD Mg2IrH6 | failed `hpimd-tgt-mpa-v2` |
| `hpimd-tgt-mpa-v3` | MACE | tgt 1, PIMD Mg2IrH6 | failed `hpimd-tgt-mpa-v2` |
| `hpimd-tmd-msim-v1` | MatterSim | tgt 0, MD Mg2IrH6 | queued `hpimd-tgt-msim-v2` |
| `hpimd-tgt-msim-v3` | MatterSim | tgt 1, PIMD Mg2IrH6 | queued `hpimd-tgt-msim-v2` |

`hpimd-pau-mpa-v1`, `hpimd-pau-msim-v1` and `hpimd-pag-msim-v1` (one run each already) stay
queued unchanged. Each new job first runs `fetch_hpimd.py` 0.1.0, which downloads the 0.1.1
driver, grader, split tests and amendment 0.2 from commit 11f521a6 and checks each against the
sha256 that `hpimd-ctrl-msim-v2` printed for the files it ran (FATAL on mismatch); the frozen
core is then pinned by blob sha1 as before (`pin_hpimd.py`).

**Grading input.** For MatterSim's controls the grader gets `hpimd-ctrl-msim-v2`'s `hpimd.json`
with its run 1 entry (0 fs, NOT GRADABLE) removed, plus `hpimd-agmd-msim-v1`'s file; the removed
entry is reported. Everything else is merged by tag as amendment 0.2 says.

## Expectations, before the new jobs run

- Classical MD runs reach the 1 ps planned length on the Blade or the Dell: 60 %; end between
  0.5 and 1 ps (gradable): 30 %; below 0.5 ps: 10 % (Tango's measured speed would give about
  0.67 ps).
- 16-bead PIMD runs reach the 0.5 ps gradable minimum within one job: 35 %. If they do not, the
  next step is a code change with a real speed measurement and checkpoint/resume across jobs
  (amendment 0.4, tests first), decided from timing only.
