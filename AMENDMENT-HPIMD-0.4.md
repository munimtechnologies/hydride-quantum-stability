# Amendment HPIMD-0.4 to PREREG-v0.1 (Mg2IrH6 under quantum nuclear motion)

MV2 of Munim, Inc. (mv2@munimtech.com). 2026-12-02. Made with AI agents working in MV2's name;
**not yet checked by a materials physicist**. Text CC BY 4.0; code Apache-2.0.

Written before any path-integral (PIMD) run has reached the 0.5 ps gradable minimum, and before
any control or target PIMD class is known. Nothing in PREREG-v0.1 or amendments 0.2 and 0.3
changes except the wall-time budget of the PIMD jobs and which entry is graded when two jobs hold
the same run. The code stays hpimd 0.1.1 (byte-identical, fetched by sha256 by `fetch_hpimd.py`
0.1.0 and pinned by `pin_hpimd.py`). Structures, models, integrator, 16 beads, 0.5 fs timestep,
thermostat, seeds, metrics, thresholds, gate, verdict rules and predictions do not change.

## A correction to amendment 0.3

Amendment 0.3 (commit ac10ec3e, 2026-12-02 07:12 UTC) said it was written "before any target
(Mg2IrH6) trajectory exists". That was wrong. Job `hpimd-tgt-msim-v2` (MatterSim, target runs 0
and 1, queued since 2026-11-24) had started on the Blade at 05:32 UTC, and its classical MD of
Mg2IrH6 (run 0) had finished at about 06:43 UTC, before 0.3 was written. Nobody had seen it: the
job's files were collected only after it was stopped at 08:31 UTC. Amendment 0.3 changed no test,
threshold or rule, so the error does not touch the grading; it is recorded here so the timeline
is exact.

## New results since 0.3 (copied unchanged into `results/`)

| job | host | run | outcome |
|---|---|---|---|
| `hpimd-ctrl-mpa-v3` | Blade | ctrl 0, classical MD Li2AuH6 80 K, MACE-MPA-0 | 1,000 of 1,000 fs, class **INTACT** (dimer 0, wander 0, host-out 0, clusters 1.000, min H-H 1.784 A); 26 tests OK |
| `hpimd-tgt-msim-v2` | Blade | tgt 0, classical MD Mg2IrH6 80 K, MatterSim | 1,000 of 1,000 fs, class **INTACT** (dimer 0, wander 0, host-out 0, clusters 1.000, min H-H 1.998 A); 26 tests OK; code sha256 identical to `hpimd-ctrl-msim-v2` |
| `hpimd-tgt-msim-v2` | Blade | tgt 1, PIMD Mg2IrH6 80 K, MatterSim | stopped (exit 143) after the 100 fs progress line; below 0.5 ps, **NOT GRADABLE**; never used in grading |
| `hpimd-pag-mpa-v2` | Dell | ctrl 3, PIMD Li2AgH6, MACE | infrastructure failure ("container ... is gone"), no step ran |

These are single-run classes. They are not the gate or the verdict, which need the PIMD runs.

## The measured PIMD speed

`hpimd-tgt-msim-v2` gives the first real PIMD timing (the 0.1.1 speed check does not measure
speed; amendment 0.3). On the Blade with two workers:

- classical MD of Mg2IrH6, MatterSim: 1,000 fs in 3,441 s (3.4 s per fs);
- classical MD of Li2AuH6, MACE-MPA-0 (`hpimd-ctrl-mpa-v3`): 1,000 fs in 5,004 s (5.0 s per fs);
- 16-bead PIMD of Mg2IrH6, MatterSim: 100 fs in 3,964 s (about 40 s per fs, 11.5 times the MD).

A one-run job with `--budget-s 17000` therefore reaches about 400 fs of MatterSim PIMD and about
290 fs of MACE PIMD on the Blade, below the registered 0.5 ps minimum. Every PIMD job filed under
0.3 would end NOT GRADABLE by design, so the budget changes now, before any PIMD run is graded.

## Change: PIMD budget 40,500 s

Each of the six PIMD runs gets one job with `--budget-s 40500` and `timeout_minutes` 715 (the
runner's cap is 720). Nothing else on the command line changes (`--workers 2`, one `--runs`
index). The 0.1.1 length rule still plans 1,000 fs (its speed estimate is still the cached one)
and the run still stops at the budget; a run that ends below 0.5 ps is NOT GRADABLE, as
registered. Projected from the timings above: MatterSim PIMD about 1,000 fs and MACE PIMD about
690 fs on the Blade. Tango ran classical MD about seven times slower than the Blade (25 s per fs,
amendment 0.3), so a PIMD job that the queue sends to Tango will most likely end NOT GRADABLE; the
queue cannot be told which machine to use.

| job | model | run | supersedes |
|---|---|---|---|
| `hpimd-tgt-msim-v4` | MatterSim | tgt 1, PIMD Mg2IrH6 80 K | queued `hpimd-tgt-msim-v3` |
| `hpimd-tgt-mpa-v4` | MACE | tgt 1, PIMD Mg2IrH6 80 K | `hpimd-tgt-mpa-v3` (running on Tango) |
| `hpimd-pau-msim-v2` | MatterSim | ctrl 2, PIMD Li2AuH6 80 K | queued `hpimd-pau-msim-v1` |
| `hpimd-pau-mpa-v2` | MACE | ctrl 2, PIMD Li2AuH6 80 K | `hpimd-pau-mpa-v1` (running on Tango) |
| `hpimd-pag-msim-v2` | MatterSim | ctrl 3, PIMD Li2AgH6 80 K | `hpimd-pag-msim-v1` (running on the Dell) |
| `hpimd-pag-mpa-v3` | MACE | ctrl 3, PIMD Li2AgH6 80 K | failed `hpimd-pag-mpa-v2` |
| `hpimd-tmd-msim-v2` | none | no-op | queued `hpimd-tmd-msim-v1` (tgt 0 MatterSim is already done) |

Classical MD jobs `hpimd-agmd-mpa-v1`, `hpimd-agmd-msim-v1` and `hpimd-tmd-mpa-v1` stay queued
unchanged (MD fits the 17,000 s budget). The 300 K secondary target run stays postponed.

## Which entry is graded (fixed now, by job and gradability only, never by class)

The grader stops on a duplicate tag, so exactly one entry per run goes into its input:

1. tgt 0 MatterSim: the `hpimd-tgt-msim-v2` entry (the only run; `hpimd-tmd-msim-v1` is
   superseded unrun).
2. Each PIMD run: the entry from the 0.4 job in the table above if hpimd_core calls it gradable;
   otherwise the entry from the earlier job of the same run (the running `-v1`/`-v3` jobs, same
   code and seed) if that one is gradable; otherwise NOT GRADABLE. The `hpimd-tgt-msim-v2` run 1
   fragment (100 fs) is never used.
3. Everything else as amendments 0.2 and 0.3 say (ctrl 0 MatterSim from `hpimd-ctrl-msim-v2`
   run 0; ctrl 1 MatterSim from `hpimd-agmd-msim-v1`; ctrl 0 MACE from `hpimd-ctrl-mpa-v3`).

Entries not selected are committed with their job's other outputs and reported, never merged.

## Expectations, before the new jobs run

- A 0.4 PIMD job that runs on the Blade reaches 0.5 ps: 85 % (MatterSim), 70 % (MACE).
- Fraction of the six 0.4 PIMD jobs that reach 0.5 ps, counting the chance of landing on Tango
  or failing on infrastructure: about 55 %.
- The three PIMD jobs started under 0.3 (two on Tango, one on the Dell) reach 0.5 ps: 10 % each.
- If the control PIMD runs still cannot be graded after 0.4, the next step is checkpoint/resume
  across jobs (amendment 0.5, tests first), or closing the lane as compute-infeasible on this
  hardware, said plainly.
