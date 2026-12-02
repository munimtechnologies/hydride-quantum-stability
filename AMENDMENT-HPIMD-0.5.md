# AMENDMENT-HPIMD-0.5: checkpointed PIMD runs

Hydride quantum-stability test (PREREG-v0.1), MV2 of Munim, Inc. (mv2@munimtech.com).
Committed 2026-12-02, before any job has run `hpimd_ckpt.py` and before any PIMD run of the
study has reached the 500 fs gradable minimum. Written with AI agents working in MV2's name; not
yet checked by a materials physicist. Text CC BY 4.0, code Apache-2.0.

## Why

Amendment 0.4 gave each of the six 16-bead PIMD runs one 40,500 s job. It said itself that a
PIMD job landing on Tango would probably not be gradable, because the shared queue cannot be
told which machine to use. Two measurements now confirm it:

| job (code) | run | machine | reached | seconds | cost |
|---|---|---|---|---|---|
| `hpimd-pau-mpa-v1` (0.3) | Li2AuH6 PIMD, MACE-MPA-0 | Tango | 92.5 of 1000 fs | 18,526 | ~200 s/fs |
| `hpimd-tgt-mpa-v3` (0.3) | Mg2IrH6 PIMD, MACE-MPA-0 | Tango | 53.5 of 1000 fs | 18,617 | ~348 s/fs |

The Blade runs the same PIMD at about 40 s/fs. A 40,500 s job on Tango therefore reaches about
100-200 fs, well short of 500 fs, and its 11-hour slot adds nothing toward a gradable result.
(`hpimd-tgt-mpa-v3` also shows the 0.1.1 speed check is still wrong: it planned 14.8 s for the
whole run, because repeated identical force calls are answered from the calculator's cache.
Amendment 0.4 already stopped relying on that estimate; this amendment removes it from PIMD jobs.)

Every PIMD run is one Markov chain from a fixed seed, so the fix is to let a later job continue
a run from exactly where an earlier one stopped.

## What changes

1. **New code, physics unchanged.** `hpimd_ckpt.py` 0.1.0 imports `hpimd_core` 0.1.0 and
   `hpimd_sim` 0.1.1 unchanged: integrator (PILE-L), structures (72-atom cells), models,
   16 beads, 0.5 fs step, gamma0 = 0.01/fs, seeds (20261122 + run index), metrics, thresholds
   and classes.
   - Every 1,800 s and at the end of each job it writes the full integrator state to
     `<tag>.ckpt.npz`: bead positions, velocities, forces, energies, step count, the PCG64
     generator state and the recorded history.
   - A later job continues from that file after two FATAL checks: the sha256 must match the
     pinned value, and the run (tag, seed, beads, model, kind, target length, H position) must
     be the same.
2. **Tests run inside every job, before any simulation.** The unit tests in
   `test_hpimd_ckpt.py` (12 tests; among them: a run continued from a checkpoint is bit for bit
   the uninterrupted run, a wrong sha256 or a different run is refused, a full-length
   checkpoint stays under 2,000,000 bytes) run together with the existing 26 tests of
   `test_hpimd_core` and `test_hpimd_split`. The simulation step starts only if all of them
   pass with none skipped (`CKPT_GATE OK`). A job whose gate fails simulates nothing and is
   reported as a code failure, never as a result. Each job prints the sha256 of every file it
   ran; `hpimd_ckpt.py` and `test_hpimd_ckpt.py` must equal the files committed with this
   amendment, or the job's output is void.
3. **Target length fixed at 1,000 fs**, the pre-registration's first choice. It no longer
   depends on a speed estimate, and there is no "cannot fit" stop. The gradable minimum stays
   500 fs.
4. **Chains.** A job whose run stops on its budget short of 1,000 fs prints
   `HPIMD_CHAIN next=yes`. Its checkpoint is committed to `results/<job>/`, and the next job
   (`-v<n+1>`) fetches it at that commit, pinned by the sha256 in the job's final
   `HPIMD_CKPT ... final=True` line. Any other stop ends the chain: complete, forces, or
   unphysical contact.
5. **Which entry is graded.** For a chained run, the graded entry is the last job of the
   chain, whose summary covers the whole trajectory from step 0. Earlier segments are
   committed and reported but never merged, so the grader never sees two entries for one tag.
   - If a chain ends on a budget stop at 500 fs or more, it is graded at that length, under
     the 0.1.1 rule.
   - A chain is closed after 8 segments. If it has not reached 500 fs by then, the run is
     NOT GRADABLE, and the lane is reported as compute-limited.
   - A 0.4 job that has already reached 500 fs is graded as amendment 0.4 says, and its run
     gets no chain.
6. **Jobs.** The five queued 0.4 PIMD jobs are superseded, each by a checkpointed job with the
   same budget (40,500 s; 715 min; 2 CPUs; 4 GB), starting from step 0:

   | superseded (queued, 0.4) | new (0.5) | model | run |
   |---|---|---|---|
   | `hpimd-tgt-msim-v4` | `hpimd-tgt-msim-v5` | MatterSim-v1.0.0-5M | tgt 1: Mg2IrH6, 80 K |
   | `hpimd-pau-msim-v2` | `hpimd-pau-msim-v3` | MatterSim-v1.0.0-5M | ctrl 2: Li2AuH6, 80 K |
   | `hpimd-pau-mpa-v2` | `hpimd-pau-mpa-v3` | MACE-MPA-0 | ctrl 2: Li2AuH6, 80 K |
   | `hpimd-pag-msim-v2` | `hpimd-pag-msim-v3` | MatterSim-v1.0.0-5M | ctrl 3: Li2AgH6, 80 K |
   | `hpimd-pag-mpa-v3` | `hpimd-pag-mpa-v4` | MACE-MPA-0 | ctrl 3: Li2AgH6, 80 K |

   `hpimd-tgt-mpa-v4` (0.4 code) is already running on Tango and cannot be stopped. On the
   measured Tango speed it will end near 100 fs, NOT GRADABLE, with no checkpoint. Its run
   (MACE-MPA-0, tgt 1) is therefore started now from step 0 as chain `hpimd-tgt-mpa-v5`. If,
   against expectation, `hpimd-tgt-mpa-v4` reaches 500 fs, it is the graded entry under 0.4 and
   chain `v5` is reported but not graded.

## What does not change

Pre-registration, predictions, thresholds, the gate rule (the control PIMD must reproduce the
Li2AuH6/Li2AgH6 instability of arXiv:2604.12367 before any Mg2IrH6 verdict is given), the
classical MD results already graded, and the postponed 300 K run.

## Limits

When a chain moves between machines, each machine evaluates forces in its own floating-point
arithmetic. The continued trajectory is then the same Markov chain, but not bit-identical to a
run on one machine. Every segment records its machine's library versions.
