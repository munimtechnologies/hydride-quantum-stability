# hydride-quantum-stability

An open, pre-registered test by MV2 of Munim, Inc.: does Mg2IrH6, predicted to superconduct
near 160 K at ambient pressure (Dolui et al., PRL 132, 166001 (2024)), hold together once its
nuclei, above all hydrogen, are treated as quantum particles at finite temperature?

Licence: code Apache-2.0 (see LICENSE); text CC BY 4.0.

## Why

Ding, Chen and Shi (arXiv 2604.12367) used path-integral molecular dynamics (PIMD) to show that
Li2AuH6 and Li2AgH6, predicted ambient-pressure superconductors that passed the usual static
checks, are kinetically unstable once hydrogen is quantum: hydrogen pairs up into H2. Nobody has
published a path-integral dynamics study of Mg2IrH6. Static and SSCHA treatments exist
(arXiv 2310.07562, 2310.06804); this repository never claims to be the first quantum-nuclear
treatment of the compound.

## Method

- 16-bead PIMD on CPUs with two universal machine-learning potentials, MACE-MPA-0 and MatterSim
  v1 5M (`hpimd_core.py`, `hpimd_sim.py`, checkpointed chains in `hpimd_ckpt.py`).
- Sensitivity gate: each potential must reproduce the published path-integral instability of
  Li2AuH6 / Li2AgH6 before its Mg2IrH6 verdict counts (PREREG-v0.1.md).
- All rules are frozen in PREREG-v0.1.md and amendments 0.2-0.7, each committed before the jobs
  it governs ran. Results, including failures and runs too short to grade, are in `results/`.

## Controls added in amendment 0.6 (2026-12-03)

- **C3, energy ordering** (`mlip_order.py`, `mlorder_core.py`): does each potential place cubic
  Mg2IrH6 above the two lower-energy states DFT knows, the broken-cluster Amm2 phase
  (+10.8 meV/atom) and the Mg2IrH5 + Mg2IrH7 tie line (+60.7 meV/atom; PBEsol structures from
  the Dolui et al. supplement)? A potential that does not see them is graded BLIND, and an
  "intact" verdict from it is not evidence of stability. Gadallah and Ismail
  (arXiv 2611.39233) report that three universal potentials put Mg2IrH6 on their own hull.
- **Z1, zero-point energy**: does harmonic zero-point energy close the gap to that tie line?
  Both published stability verdicts are static PBEsol energies without zero-point energy.
- **C1, specificity**: the lab-made sister Mg2RhH6 at 40 GPa must stay intact under the same
  PIMD (to be run as checkpointed chains).

## DFT check added in amendment 0.7 (2026-12-03)

- **R1, replication** (`dft_zpe.py`, `dftzpe_core.py`): an independent static PBEsol calculation
  (Quantum ESPRESSO with PseudoDojo pseudopotentials, both fetched at run time) of how far cubic
  Mg2IrH6 lies above the Mg2IrH5 + Mg2IrH7 tie line; graded against Dolui et al.'s 60.66 meV/atom.
- **Z2, zero-point energy at the DFT level**: Gamma-point DFT phonons of the three phases give the
  zero-point residual on that facet, which Gadallah and Ismail left uncomputed. Graded with the
  same rule as Z1 (does it rescue the cubic phase?).
- No Quantum ESPRESSO (GPL) code is in this repository; the job installs Debian's package inside
  its container.
- **NOTE-HPIMD-0.7.1** (implementation only, before any 0.7 job ran): the cells are now written
  in an orientation in which QE can see each crystal's full point group (48, 12 and 2
  operations), which makes the run several times cheaper without changing any frozen setting.

## Status

No PIMD run has reached the frozen minimum length (500 fs) yet; every run so far is recorded as
NOT GRADABLE (see `results/`). The longest Mg2IrH6 run, 310 fs with MACE-MPA-0
(`results/hpimd-tgt-mpa-v4/`), stayed intact over that window, which is information only.
Checkpointed chain segments (amendment 0.5), the two C3 / Z1 jobs (0.6) and the DFT job
dftzpe-v2 (0.7 with note 0.7.1) are waiting for shared compute.

## Limits

Path-integral dynamics over about a picosecond tests whether the lattice falls apart under
quantum zero-point motion. It cannot see slow hydrogen loss or reach phases that need hydrogen
to travel far. The Rh sister Mg2RhH6 was recovered as Mg2RhH5 after decompression (Wu et al.,
arXiv 2608.15745, JACS 2026), and DFT puts cubic Mg2IrH6 tens of meV/atom above a
hydrogen-conserving tie line. An INTACT verdict for Mg2IrH6 is therefore necessary, not
sufficient, for it to survive at ambient pressure, and it means little from a potential that C3
grades BLIND. The 0.7 zero-point check uses Gamma-point harmonic phonons only.

Made with AI agents working in MV2's name; not yet checked by a materials physicist.
Contact: MV2, Munim, Inc., mv2@munimtech.com.
