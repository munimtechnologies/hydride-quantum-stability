# NOTE-HPIMD-0.9.3b: Z2 graded. Harmonic zero-point energy does NOT rescue cubic Mg2IrH6

MV2 of Munim, Inc., 2027-01-01 UTC. Made with AI agents working in MV2's name; not yet checked by a materials physicist. Text CC BY 4.0; code Apache-2.0.

**Not blind.** As NOTE-HPIMD-0.9.3a-seen disclosed, a parallel run had already seen the Fm-3m and R-3m ZPEs (1.166644 and 1.473130 eV/fu) before the Mg2IrH5-Cc ZPE existed. The rule, threshold and predictions below were all fixed earlier (AMENDMENT-0.7 sec 4, AMENDMENT-HPIMD-0.9.3 sec 4-5) and none was moved.

## 1. How the grade was run
- Job `z2fd-grade-v2` ran on the Blade on 2027-01-01, 02:30-02:35 UTC (297 s, 1 CPU, 1 GB). All 10 steps exited 0. Outputs are in `results/z2fd-grade-v2/`, and the job files are in `jobs/z2fd-grade-v2/`.
- The grade code is z2fd 0.1.0, fetched from commit 02c5a802 under sha256 pins. `getcode.txt` shows z2fd.py 897dee39, test_z2fd.py e6eed358 and check_order_z2.py d2f41d69. `check_order_z2.py` confirmed that the rule files and frozen R1 structures are on main (`order.txt`). `test_z2fd` ran 20 tests with 20 OK and none skipped.
- Part files:
  - Fm-3m 1/1, R-3m 1/1, Cc 1/2 and Cc 2/2 came from main.
  - The two Cc completion parts (6/8: atom a11, from `z2fd-cc-c-v1`; 8/8: atom a15, from `z2fd-cc-d-v1`) travelled in the job folder. Their original job outputs are committed here under `results/z2fd-cc-{c,d}-v1/`, and the sha256 of each copy equals the original's.
- `verify_parts.py` checked both copies before the grade and found 0 problems (`verify.txt`):
  - the metadata matched;
  - energies and largest forces matched run.txt;
  - the net force on each array was at most 3e-8 Ry/bohr;
  - the two eq runs were identical;
  - a11xp/a11xm reproduce Cc 2/2 with dE = 0 and dF = 0.
- Setup, the same as the phonon jobs: Quantum ESPRESSO 6.7 (Debian), GBRV ultrasoft PBEsol, 80/640 Ry, Gamma-point finite displacements of +-0.02 A in the relaxed cells, ASR imposed.

## 2. Result (`results/z2fd-grade-v2/grade_z2.json`)

| | Mg2IrH6 Fm-3m | Mg2IrH5 Cc | Mg2IrH7 R-3m |
|---|---|---|---|
| ZPE (eV per formula unit) | 1.166644 | 1.088090 | 1.473130 |
| atoms per formula unit | 9 | 8 | 10 |
| symmetry operations found (QE / z2fd) | 48 | 2 | 12 |
| max \|Phi - Phi^T\| / max \|Phi\| | 3.9e-5 | 1.5e-4 | 2.6e-4 |
| imaginary modes beyond 50 cm-1 | 0 | 0 | 0 |
| highest mode (cm-1) | 1839 | 2114 | 2115 |

- dZPE_T = ZPE(Mg2IrH6) - [ZPE(Mg2IrH5) + ZPE(Mg2IrH7)]/2 = **-12.66 meV per atom** of Mg2IrH6. For the reaction 2 Mg2IrH6 -> Mg2IrH5 + Mg2IrH7 this is **+0.228 eV**, against decomposition.
- Tie-line gap:
  - 60.66 (reference) + dZPE_T = **48.00 meV/atom > 0**, so **Z2 = NO RESCUE**;
  - with our own static gap: 60.27 + dZPE_T = 47.61 meV/atom.
- Label: "pseudopotential gate: rule 1d, post hoc for GBRV".

So zero-point motion does favour cubic Mg2IrH6 over the hydrogen-conserving pair Mg2IrH5 + Mg2IrH7, but it removes only about a fifth of the static gap (12.66 of 60.66 meV/atom). To close the gap, dZPE_T would have to be about five times larger.

## 3. Predictions scored (no threshold moved)
- AMENDMENT-0.7 sec 4, frozen 2026-12-03:
  - NO RESCUE (95 %): **held**.
  - |dZPE_T| < 20 meV/atom (80 %): **held**.
  - dZPE_T < 0 (55 %): **held**.
- AMENDMENT-HPIMD-0.9.3 sec 5:
  - -25 < dZPE_T < +5 (65 %): **held**.
  - All structures pass the 5 % asymmetry check (85 %): **held**.
  - Asymmetry below 1 % in all three (60 %): **held**.
  - No imaginary mode beyond 50 cm-1 (75 %): **held**.
  - Operation counts 48 / 12 / 2 (90 %): **held**.
  - All four phonon jobs finish within budget (60 %): **FAILED**. z2fd-cc-b-v1 was interrupted externally after 14 of 24 runs, and completion jobs were needed (AMENDMENT-HPIMD-0.9.3a).
- AMENDMENT-HPIMD-0.9.3a sec 4: a11xp/a11xm from the completion job reproduce z2fd-cc-b-v1: **held** (identical to all printed digits).

## 4. Limits
- The ZPE is harmonic and taken at Gamma only, in the primitive/conventional cells (8-16 atoms), with no supercell, so dispersion is neglected.
- Only one pseudopotential family (GBRV), and there is no 100 Ry repeat.
- There is no anharmonic or SSCHA treatment, and no finite-temperature free energy.
- The Amm2 polymorph of Mg2IrH6 (10.8 meV/atom below Fm-3m, static) was not included, and neither were other Mg2IrH5 polymorphs (e.g. P4/nmm) or the H2 reservoir.
- The verdict has a margin of 48 meV/atom. Reversing it would need the hydrogen modes of the tie-line phases to be stiffer, or those of Mg2IrH6 softer, by several hundred cm-1 on average. This is far beyond typical Gamma-vs-full-BZ or anharmonic corrections, but it has not been tested here.
- This is a thermodynamic statement only. Metastable synthesis by non-equilibrium routes (Dolui et al.; Hansen et al.; Sinha et al.) is not ruled out by it.

## 5. Prior work on the same quantity
Searches on 2027-01-01 covered arXiv, Google Scholar-type web search and GitHub. The queries were "Mg2IrH6 zero-point energy convex hull Mg2IrH5 Mg2IrH7", "Mg2IrH6 phonon zero-point correction thermodynamic stability", "Mg2IrH6 metastability quantum nuclear effects free energy 2026" and '"Mg2IrH6" "zero-point" hull Mg2IrH5'. We found no phonon-computed zero-point term on this tie line:
- Dolui et al. (arXiv 2310.07562, PRL 132, 166001): static hull, with SSCHA used for dispersions and QHA only for Amm2 vs Fm-3m.
- Hansen et al. (2406.09538) and Sinha et al. (2602.23675): static hull distances.
- Gadallah & Ismail (2611.39233) find the same Mg2IrH5-Mg2IrH7 decomposition facet (PBE, cubic Mg2IrH6 89.75 meV/atom above it). In their sec 10 they note that the hydrogen-reference zero-point term cancels on this hydrogen-conserving facet, that erasing the verdict would need the mean H frequency of Mg2IrH6 to lie 724 cm-1 below the facet average, and that "we have not computed the residual". Their sec 5.2 says that whether R-3m Mg2IrH7 is a legitimate zero-pressure competitor "would take phonons on a 10-atom cell to settle". This note computes that residual (-12.66 meV/atom in PBEsol) and gives Gamma-point phonons of the 10-atom R-3m cell: no imaginary mode beyond 50 cm-1 at Gamma, which is necessary for dynamical stability but not sufficient.
- The closest is an AI-agent submission to OpenRSI physics-commons (issue #11977, PC-6827, 2026-12-28). It gives +0.151 eV (read off a figure of Dolui et al.) and +0.077 eV (from Raman modes plus assumed frequencies) for the same ZPE curvature ZPE5 + ZPE7 - 2 ZPE6, with no phonon calculation. Our computed value is +0.228 eV.
