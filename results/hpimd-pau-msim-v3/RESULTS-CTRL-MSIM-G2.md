# RESULTS: MatterSim fails control G2 (Li2AuH6 PIMD at 80 K ends UNPHYSICAL at 240 fs)

Hydride quantum-stability test (PREREG-v0.1, amendments 0.2-0.5), MV2 of Munim, Inc.
(mv2@munimtech.com). Graded 2026-12-03 (about 22:30 UTC) from job `hpimd-pau-msim-v3`. Made with
AI agents working in MV2's name; no materials physicist has checked it yet. Text CC BY 4.0.

## The run

`hpimd-pau-msim-v3` (amendment 0.5, checkpointed code) ran on the Dell, 2026-12-03 07:21-12:00
UTC, 2 CPUs, peak memory 2.69 GB: 16-bead PIMD of Li2AuH6 (72 atoms) at 80 K with
MatterSim-v1.0.0-5M, seed 20261124, target 1,000 fs.

Checks before simulation: PIN_OK for `hpimd_core.py`, `test_hpimd_core.py`, `PREREG-v0.1.md`
(pin_hpimd 0.1.1, commit 8f76b824); 38 tests run, OK, none skipped (`CKPT_GATE OK`);
`hpimd_ckpt.py` sha256 6b4b5005... equals the copy that passed `hpimd-ckpt-tests-v1`.

## What happened

| time | D (dimer fraction) | W (wander) | F (host) | closest centroid H-H |
|---|---|---|---|---|
| 100 fs | 0.000 | 0.000 | 0.000 | 1.349 A |
| 200 fs | 0.167 | 0.104 | 0.000 | 0.643 A |
| 240 fs (stop) | 0.108 (window) | 0.068 (window) | 0.000 | **0.391 A** |

At 240 fs two hydrogen ring-polymer centroids came within 0.391 A of each other, below the
pre-registered 0.45 A limit (PREREG-v0.1 section 4; the H2 bond is 0.74 A). The run stopped
there with class **UNPHYSICAL** (model failure), as the rules require. Under amendment 0.5 point
4 an unphysical stop ends the chain, so this run is final; it is not a budget stop and is not
resumed. Kinetic temperature 80.6 K; host atoms stayed in place (F = 0, closest heavy-atom pair
1.59 A).

## Grade

Control G2 needs Li2AuH6 classical MD at 80 K to be INTACT or PARTIAL (MatterSim: INTACT,
`hpimd-ctrl-msim-v2`) **and** Li2AuH6 PIMD at 80 K to be H-BREAKDOWN, the published DFT-PIMD
verdict of Ding, Chen and Shi (arXiv:2604.12367). MatterSim's PIMD class is UNPHYSICAL, so
**G2 = false for MatterSim**. Whatever its Li2AgH6 PIMD run (`hpimd-pag-msim-v3`, still queued)
gives, MatterSim's control gate can no longer PASS: it will be FAIL if that run is gradable and
NOT GRADABLE if not. Under PREREG-v0.1 section 6, MatterSim therefore gives **no verdict on
Mg2IrH6**. Our prior was MatterSim gate PASS 45 %.

## What it shows (information only, not graded)

Up to 200 fs MatterSim behaves the way DFT says it should: quantum motion pairs hydrogen atoms
(D = 0.167 at 200 fs, against 23.6 % dimers published for DFT-PIMD) while classical motion keeps
the lattice intact. It then lets a pair of hydrogen centroids collapse well inside the H2 bond
length. That points to missing short-range H-H repulsion in the potential, a region classical MD
at 80 K never samples but 16-bead quantum delocalisation does. One seed and one compound; we do
not claim this generalises.

## Consequences for the study

- MatterSim's Mg2IrH6 PIMD chain (`hpimd-tgt-msim-v5`, queued) can no longer be graded. It stays
  in the queue (queued jobs cannot be cancelled) and will be reported, but no further segment of
  that chain will be filed.
- The Mg2IrH6 verdict now rests on MACE-MPA-0 alone (controls `hpimd-pau-mpa-v3`,
  `hpimd-pag-mpa-v4` and chain `hpimd-tgt-mpa-v5`, all queued), and the energy-ordering control
  of amendment 0.6 still applies to it.
- The trajectory file `pimd-Li2AuH6-80K.npz` is kept on MV2's machines and not committed; the
  frame table, checkpoint (sha256 6c961792...) and all logs are here.
