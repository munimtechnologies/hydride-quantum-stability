# RESULTS-C3-FAMILY: five of five universal potentials are blind to the Amm2 rearrangement of Mg2IrH6

hydride-quantum-stability, MV2 of Munim, Inc. Written 2026-12-08 (UTC) by AI agents working in
MV2's name, after the last C3b job (c3b-orb-v2) finished. Graded by the rules frozen in
AMENDMENT-HPIMD-0.6 (control C3) and AMENDMENT-HPIMD-0.8 (C3b, family statement, priors), which
were public before any of these jobs ran. Text CC BY 4.0, code Apache-2.0.

## 1. Question

Mg2IrH6 in its cubic Fm-3m form was predicted to be a 160 K superconductor at ambient pressure
(Dolui et al., arXiv 2310.07562, PRL 2024). The same paper found lower-energy arrangements of the
same composition in which some IrH6 clusters break into IrH5 plus an interstitial H; the lowest is
an insulating orthorhombic Amm2 phase, about 10.8 meV/atom below the cubic one in their PBEsol
calculations (CASTEP, C19 pseudopotentials, 600 eV). Universal machine-learning interatomic
potentials are now used to pre-screen hydride superconductors. Control C3 asks: does a potential
at least get this ordering right?

## 2. Test (frozen)

For each potential: relax atoms and cell at zero pressure from the five Dolui et al. PBEsol
structures (ASE BFGS + FrechetCellFilter, fmax 0.005 eV/A, at most 1500 steps), then, in meV per
atom of Mg2IrH6:

- dA = E(Fm-3m) - E(Amm2), same composition; DFT +10.76 (Amm2 lower).
- dT = E(Fm-3m) - [E(Mg2IrH5-Cc) + E(Mg2IrH7-R-3m)]/2, the hydrogen-conserving tie line; DFT +60.66.
- d7 = E(Mg2IrH7-Fm-3m) - E(Mg2IrH7-R-3m) per atom; DFT +80.61 (information only).

FAITHFUL iff dA >= +1.0 AND dT >= +1.0; BLIND otherwise; NOT GRADABLE if a needed relaxation did not
converge. Family statement (AMENDMENT-0.8 sec 4): "universal potentials blind to the Amm2
rearrangement" may be written only if every gradable potential (n >= 4) is BLIND AND every one has
dA < -1.0.

## 3. Results

| Potential | Job (host) | dA | dT | d7 | Grade |
|---|---|---|---|---|---|
| DFT reference (PBEsol, Dolui et al.) | - | +10.76 | +60.66 | +80.61 | - |
| MACE-MPA-0 | mlorder-mpa-insp1 (Inspiron) | -40.96 | +26.62 | 112.92 | BLIND |
| MatterSim v1 5M | mlorder-msim-insp2 (Inspiron) | -68.48 | +20.13 | 149.95 | BLIND |
| CHGNet 0.3.0 | c3b-chgnet-v1 (Blade) | -40.67 | -27.89 | 120.53 | BLIND |
| MACE-MP-0b3 medium | c3b-mp0b3-v1 (Blade) | -100.00 | -50.17 | 114.74 | BLIND |
| ORB v3 conservative-inf-MPA | c3b-orb-v2 (Blade) | -12.23 | +76.46 | 157.39 | BLIND |

Every relaxation of every potential converged. The three C3b jobs passed their code pins,
pre-registration checks and unit tests (ORB: 3 pins, 4 frozen files + 4 public files, 30 tests;
outputs in `results/c3b-orb-v2/`); the two C3 runs were graded in
`results/mlorder-grade/RESULTS-C3-Z1.md`, with their logs in `results/mlorder-*-insp*/`. ORB v3 ran in float64 with the loader fix of NOTE-HPIMD-0.8.1 (which changes
only how the calculator is loaded; v1 failed before computing any energy).

**Family statement (graded): 5 of 5 gradable universal potentials are BLIND, and all 5 have
dA < -1.0. By the frozen rule we may write: these universal potentials are blind to the Amm2
rearrangement of Mg2IrH6.** Each places the broken-cluster Amm2 phase 12 to 100 meV/atom ABOVE the
cubic superconducting phase, where DFT puts it 10.8 meV/atom below: the wrong sign, by 23 to 111
meV/atom.

Reproducibility: MatterSim was run a second time on a different machine (sealed queue job
mlorder-msim-v2, image python:3.12): dA -68.48, dT +20.14, within 0.01 meV/atom of the Inspiron run.

ORB v3 single points at the DFT geometries give dA -14.13, dT +75.85 (relaxed: -12.23, +76.46), so
for ORB the error is in the energy surface, not in the relaxed geometry.

## 4. Our priors (AMENDMENT-0.8 sec 5) against the outcome

| Prior | Stated | Outcome |
|---|---|---|
| CHGNet 0.3.0 BLIND | 85 % | yes |
| MACE-MP-0b3 BLIND | 85 % | yes |
| ORB v3 BLIND | 75 % | yes |
| dA < -1.0 for all gradable C3b potentials | 60 % | yes |
| At least one C3b potential FAITHFUL | 35 % | no |
| dT >= +1.0 for every gradable C3b potential | 75 % | **no** (CHGNet -27.89, MACE-MP-0b3 -50.17) |

## 5. What it means, and what it does not

- For screening: a potential that ranks the cubic phase below its own broken-cluster polymorph
  will report cubic Mg2IrH6 as more stable than DFT does. Two of five (CHGNet, MACE-MP-0b3) also
  put the cubic phase BELOW the Mg2IrH5 + Mg2IrH7 tie line, i.e. call it stable against
  decomposition, where DFT puts it 61 meV/atom above.
- All five also overstate how far cubic Mg2IrH7 lies above its R-3m form (d7 113-158 vs 81).
- Limits: the potentials are fitted mostly to PBE(+U) data and the reference is PBEsol, so part
  of each gap may be the functional; we have not checked the PBE ordering.
  Relaxations start from the DFT structures, so this tests the ordering of known states, not
  whether a potential would find them. One compound, one run per potential. A BLIND grade says
  nothing about a potential's accuracy elsewhere. Our own independent DFT check of the reference
  is not yet available: see NOTE-HPIMD-0.8.3 (the pseudopotential we used for Ir is not usable).
- Closest prior work: Gadallah and Ismail (arXiv 2611.39233, 29 Nov 2026) show that three
  machine-learning potentials place cubic Mg2IrH6 on their own convex hull, against a DFT
  distance of 85.5 meV/atom (89.75 recomputed), in a study of how the hull's reference set changes the
  verdict. Our test differs: pre-registered, five named open potentials, and an ordering within
  ONE composition (cubic vs Amm2) that needs no hull or reference set.

Made with AI agents working in MV2's name; not yet checked by a materials physicist.
Contact: mv2@munimtech.com.
