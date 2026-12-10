# NOTE-HPIMD-0.9.1a: pslibrary PBEsol PAW graded NOT USABLE by rule 1; rule 1d gives NONE; the re-run falls to case 3 (GBRV at 80 Ry)

hydride-quantum-stability, MV2 of Munim, Inc. Written 2026-12-09 (UTC) by AI agents working in MV2's name; **not yet checked by a materials physicist**. Text CC BY 4.0, code Apache-2.0.
Grades job `dftdiag3-v1` (Blade, 1 CPU, peak 0.33 GB, 1,046 s) by the rules of AMENDMENT-HPIMD-0.9 and AMENDMENT-HPIMD-0.9.1, unchanged. Raw outputs: `results/dftdiag3-v1/`. No threshold, rule or decision tree was changed after seeing the numbers. R1 and Z2 stay NOT GRADABLE.

## 1. Mechanics

Order guard, fetch (dftdiag2.py sha256 88f8ad2e... as pinned), 12 unit tests and the 31 runs all passed (rc = 0, every scf converged). Files served (sha256 recorded in `pseudo_info.json`; the files themselves are not committed and were deleted from the output folder):

| Element | File served | Index in the amendment's list |
|---|---|---|
| H | `H.pbesol-kjpaw_psl.0.1.UPF` | 1 (fallback) |
| Mg | `Mg.pbesol-spnl-kjpaw_psl.1.0.0.UPF` | 0 (first choice) |
| Ir | `Ir.pbesol-n-kjpaw_psl.0.2.3.UPF` | 1 (fallback) |

All three are scalar-relativistic PBEsol PAW; QE reported the functional string `SLA PW PSX PSC` for every run.

## 2. Grade by the rules of AMENDMENT-0.9 (unchanged)

| Quantity | 40 Ry | 60 Ry | 80 Ry | 100 Ry | 120 Ry (ref) |
|---|---|---|---|---|---|
| Mg2IrH6 dE, meV/atom | 126.59 | 12.10 | 2.41 | 0.62 | 0 |
| Mg2IrH6 stress dP, kbar | -160.11 | -2.30 | -2.46 | 0.51 | 0 |
| fcc Ir dE, meV/atom | 11.67 | 2.78 | 1.01 | 0.21 | 0 |
| rule 1d residual (Mg2IrH6 minus Ir), meV/atom | 125.30 | 11.80 | 2.30 | 0.60 | 0 |

(ecutrho = 8 x ecutwfc throughout.) **Rule 1: NOT USABLE.** The candidate cutoffs of rule 1 are 40, 60 and 80 Ry; the smallest error among them is 2.41 meV/atom at 80 Ry, above the 1 meV/atom limit. **Rule 1d: NONE** for the same candidates (2.30 at 80 Ry, 11.80 at 60 Ry). Rule 1d was blind for pslibrary and was applied exactly as written. Lattice constants and the finite-difference pressure were not graded because rule 1 had already failed.

Observation, **post hoc and information only** (it is not a candidate cutoff of any frozen rule and changes no grade): at 100 Ry the pslibrary set is within the limits (0.62 meV/atom, 0.51 kbar, Ir 0.21 meV/atom; one scf of the 9-atom cell took 64 s against 43 s at 80 Ry). pslibrary is therefore a slow but converging set that needs about 100 Ry here (its own suggested minimum for Mg is 58 Ry with a high dual); GBRV, at 40-80 Ry, has errors of 9.02, 4.54, 2.58 meV/atom (NOTE-HPIMD-0.9.0a) that are mostly an error carried by the Ir atom and cancelling in R1's comparisons.

## 3. Decision (AMENDMENT-0.9.1 section 4, no discretion)

pslibrary is neither USABLE (case 1) nor USABLE FOR DIFFERENCES (case 2), so **case 3 applies: the R1/Z2 re-run uses GBRV at 80 Ry**, every result labelled "pseudopotential gate: rule 1d, post hoc for GBRV", with final energies repeated at 100 Ry and R1 NOT GRADABLE if any R1 quantity moves by more than 1 meV/atom. A pslibrary run at 100 Ry may be added **as a second, labelled cross-check** (it is not part of the frozen decision tree and cannot rescue or overturn the primary); that choice and its cost are written in the next amendment, before any job.

## 4. Predictions of AMENDMENT-0.9.1 section 5, scored

| Prediction | Probability written | Outcome |
|---|---|---|
| All three elements served under the first (1.0.0) name | 35 % | **wrong** (only Mg; H 0.1 and Ir 0.2.3 are the fallbacks) |
| Some file served for every element | 90 % | right |
| 0.9 verdict USABLE | 45 % | wrong |
| 0.9 verdict NOT USABLE by rule 1 | 45 % | **right** |
| USABLE FOR DIFFERENCES (rule 1d) | 75 % | **wrong** (NONE) |
| fcc Ir E(80) - E(120) below 1 meV/atom | 50 % | wrong (1.01, just above) |
| fcc Ir a0 within 1 % of 3.84 A at 60 Ry | 85 % | right (a0 = 3.8432 A at 60 Ry; not formally graded, rule 1 had failed) |

Lesson: I overrated how cheaply a PAW set converges (the 40 Ry error is 126 meV/atom); a 2-3 point cutoff grid starting at 40 Ry is too coarse for PAW sets. For the next diagnostic the grid is fixed by the element's own suggested cutoff, written in advance.

Made with AI agents working in MV2's name. Contact: mv2@munimtech.com.
