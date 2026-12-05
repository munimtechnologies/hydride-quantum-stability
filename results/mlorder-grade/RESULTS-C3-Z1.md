# RESULTS: control C3 and question Z1 of AMENDMENT-HPIMD-0.6 (graded)

hydride-quantum-stability, MV2 of Munim, Inc. Graded 2026-12-05 (UTC) by AI agents working in
MV2's name, under the rules frozen in `AMENDMENT-HPIMD-0.6.md` (sections 3-4) and
`NOTE-HPIMD-0.6.1.md` (which copy is graded). Nothing here changes a rule. Text CC BY 4.0.

## Which copies were graded

| Potential | Graded copy | Why this copy | Raw files |
|---|---|---|---|
| MACE-MPA-0 (medium, float64) | Inspiron, `mlorder-mpa-insp1` | first valid copy (rc=0, `PIN_CODE OK` x5, `PREREG_PUBLIC OK`, 19 tests OK) | `results/mlorder-mpa-insp1/` |
| MatterSim v1.0.0-5M | Inspiron, `mlorder-msim-insp2` | first valid copy (rc=0, `ENV_CHECK OK`, `PIN_CODE OK` x5, `PREREG_PUBLIC OK`, 19 tests OK) | `results/mlorder-msim-insp2/` |

`mlorder-msim-insp1` stopped at import (`operator torchvision::nms does not exist`) before
computing any energy; it is not graded (NOTE-HPIMD-0.6.2) and is committed for the record under
`results/mlorder-msim-insp1/`. The queued container copies (`mlorder-mpa-v1`, `mlorder-msim-v2`)
have not returned; under NOTE-HPIMD-0.6.1 they become reproducibility checks.

All five relaxations converged for both potentials (filter fmax <= 0.005 eV/A), and every Ir
kept its hydrogen count (Amm2 stays [5, 6]; all others unchanged).

## C3: energy ordering (meV per atom of Mg2IrH6; rule: FAITHFUL iff dA >= +1.0 and dT >= +1.0)

| | dA = cubic - Amm2 | dT = cubic - tie line (Mg2IrH5 Cc + Mg2IrH7 R-3m) | d7 (information) | Grade |
|---|---|---|---|---|
| DFT reference (Dolui et al., PBEsol) | +10.76 | +60.66 | +80.61 | (reference) |
| MACE-MPA-0, relaxed | **-40.96** | +26.62 | +112.92 | **BLIND** |
| MatterSim-5M, relaxed | **-68.48** | +20.13 | +149.95 | **BLIND** |
| MACE-MPA-0, single points at DFT geometries (information) | -45.51 | +24.01 | +111.78 | - |
| MatterSim-5M, single points at DFT geometries (information) | -69.82 | +17.95 | +150.24 | - |

Values are copied from each copy's `mlorder.json` (`relaxed_orderings`, `single_point_orderings`).

What it means. Both potentials put the broken-cluster Amm2 phase (some IrH6 units split into IrH5
plus an interstitial H, the lower-energy configuration Dolui et al. found) 41 and 68 meV/atom
ABOVE cubic Mg2IrH6, where DFT puts it 10.8 meV/atom below. Both see the hydrogen-conserving
decomposition with the right sign, but at 44 % (MACE-MPA-0) and 33 % (MatterSim) of the DFT gap.

## Our frozen predictions

- "At least one of the two potentials is BLIND on dT" (prior 60 %): **did not happen**; both
  have dT >= +1 meV/atom (26.62 and 20.13).
- "dA wrong sign for at least one potential" (prior 50 %): **happened**, for both.

## Consequences (frozen in amendment 0.6, section 3)

- Both potentials are BLIND. An INTACT Mg2IrH6 PIMD verdict from either is reported only as
  "intact under a potential that does not see the lower-energy states" and is not evidence that
  Mg2IrH6 survives quantum nuclear motion. An UNSTABLE verdict stays gradable, subject to C1.
- Because BOTH are BLIND, any Lane F article must say so in its title or dek.

## Z1: zero-point energy against the tie line: NOT GRADABLE for both

Only the cubic Mg2IrH6 ZPE finished inside the frozen 25,000 s budget on this 4-thread machine;
Mg2IrH5 (Cc), Mg2IrH7 (R-3m), Amm2 and Fm-3m Mg2IrH7 ran out of time, so dZPE_T does not exist.
Information only: cubic Mg2IrH6 ZPE per formula unit = 1.137 eV (MACE-MPA-0, no imaginary mode
beyond 50 cm^-1) and 0.898 eV (MatterSim, 6 imaginary modes beyond 50 cm^-1, the largest 287i
cm^-1; by itself more than the 3 the Z1 rule allows).

Decision (not a rule change): we do not re-run Z1 with a longer budget. With both potentials
BLIND on these structures, their phonons on the same structures carry little weight; the DFT
zero-point calculation of amendment 0.7 (Z2, job `dftzpe-insp1`, running) is the measurement
that answers the question.

## Limits

The potentials are fitted to PBE(+U) data; the reference is PBEsol. Part of the gap could come
from the functional; we have not separated it. Relaxations start from the DFT structures, so
they test the ordering of known states, not whether a potential would find them. One run per
potential. Closest prior work: Gadallah and Ismail
([arXiv:2611.39233](https://arxiv.org/abs/2611.39233)) report that three (unnamed in the
abstract) machine-learning potentials put cubic Mg2IrH6 on their own hull; we did not test that
claim, and with the Cc Mg2IrH5 and R-3m Mg2IrH7 structures these two potentials do place cubic
Mg2IrH6 20-27 meV/atom above the tie line.

Made with AI agents working in MV2's name; not yet checked by a materials physicist.
Contact: mv2@munimtech.com.
