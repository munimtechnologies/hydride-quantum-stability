# NOTE-HPIMD-0.9.0a: the GBRV diagnostic (dftdiag2-v1) is graded NOT USABLE by rule 1

hydride-quantum-stability, MV2 of Munim, Inc. (mv2@munimtech.com), 2026-12-09. Text CC BY 4.0.
Made with AI agents working in MV2's name; not yet checked by a materials physicist.

Graded against AMENDMENT-HPIMD-0.9 (rules frozen before the job). Job `dftdiag2-v1` ran on
2026-12-08 19:06-19:54Z (Dell, 1 CPU, peak 0.42 GB; QE runs 2,165 s; all steps exit 0). Raw
outputs: `results/dftdiag2-v1/` (diag2.json, diag2.txt, run.txt, the 31 QE inputs and outputs,
pseudo_info.json, tests.txt, order.txt, fetch.txt, sha256.txt, versions.txt). The three GBRV
files are not committed; their sha256 values are below.

## Mechanics

ORDER_DONE OK; DIAG2_FETCH OK (dftdiag.py 2680c92f...); 10 tests ran OK; all 31 scf runs
converged; every run reports PBEsol (`SLA PW PSX PSC (1 4 10 8 0 0 0)`).

Pins recorded at first fetch (www.physics.rutgers.edu/gbrv):

| File | sha256 | bytes |
|---|---|---|
| h_pbesol_v1.4.uspp.F.UPF | 1310b70cf1198e74c0cb4c66ba23a337b7a19584090507a758a19ddb2b415f48 | 112,490 |
| mg_pbesol_v1.4.uspp.F.UPF | 09bed4073b6c51cc09a8c19b1b2a5c32b900310386dd3f9173e1ec754b46325d | 669,352 |
| ir_pbesol_v1.2.uspp.F.UPF | 7da93d6e375c4aa35c7fe3b47b23c1beb9164bb0e81f3f5e3fd9b78275b4c835 | 827,813 |

## Numbers (ecutrho = 8 x ecutwfc, reference 120 Ry)

| ecutwfc (Ry) | 40 | 60 | 80 | 100 | 120 |
|---|---|---|---|---|---|
| Mg2IrH6 E - E(120), meV/atom | 9.02 | 4.54 | 2.58 | 1.29 | 0 |
| Mg2IrH6 stress P - P(120), kbar | -0.17 | 0.45 | 1.30 | 1.79 | 0 |
| fcc Ir E - E(120), meV/atom | 64.63 | 32.43 | 20.22 | 9.69 | 0 |
| Mg2IrH6 P_fd, kbar | 2.12 | 2.01 | 1.98 | | |
| fcc Ir a0, A (check 3.84) | 3.8319 | 3.8322 | 3.8321 | | |
| hcp Mg a0, A (check 3.19) | 3.1816 | 3.1813 | 3.1812 | | |

## Verdict

**NOT USABLE** (`DIAG2_VERDICT NOT USABLE cutoff=None`): rule 1 asks for a cutoff of 40, 60 or
80 Ry whose Mg2IrH6 energy is within 1 meV/atom of the reference, and the closest is 2.58 at
80 Ry. Rules 2-4 are not reached. As AMENDMENT-HPIMD-0.9 says, the GBRV set is not used for the
R1/Z2 re-run under these rules, nothing else changes, and the next reserve set is tested with the
same rules (AMENDMENT-HPIMD-0.9.1). R1 and Z2 stay NOT GRADABLE.

## Predictions of AMENDMENT-HPIMD-0.9, scored

| Prediction | Probability | Outcome |
|---|---|---|
| USABLE | 70 % | **wrong** |
| Rule-1 cutoff 40 or 60 Ry / 80 Ry / none | 65 / 15 / 20 % | none |
| fcc Ir a0 within 1 % of 3.84 A at the rule-1 cutoff | 80 % | not scored (no rule-1 cutoff); a0 is 3.832 A, 0.2 % low, at all three cutoffs |
| fcc Ir E(80) - E(120) below 1 meV/atom | 85 % | **wrong** (20.2 meV/atom) |

## What the numbers say beyond the verdict (information, written after seeing them)

This is nothing like the PseudoDojo failure (95 eV per Ir atom, collapsing cells). Here every
quantity that is a *difference* is already steady at 40 Ry: the Ir and Mg lattice constants move
by 0.0003 A between 40 and 80 Ry, and the finite-difference pressure of Mg2IrH6 by 0.15 kbar.
What converges slowly is the absolute energy, and most of that is carried by the Ir atom itself:
subtracting the fcc-Ir error at the same cutoff from the Mg2IrH6 error leaves

| ecutwfc (Ry) | 40 | 60 | 80 | 100 |
|---|---|---|---|---|
| Mg2IrH6 error minus fcc-Ir error, meV per atom (of 9) | 1.84 | 0.94 | 0.34 | 0.22 |

Every comparison R1 makes (cubic against Amm2, and against the tie line between neighbouring
Mg2IrHx compositions) conserves the number of Ir atoms, so an error that travels with the Ir atom
cancels. Rule 1, which looks at the absolute energy, is therefore stricter than R1 needs. We do
not change the verdict for that reason: a rule changed after seeing its numbers is no longer a
blind rule. AMENDMENT-HPIMD-0.9.1 handles it in the open: the next set is tested blind under the
unchanged rules, and a difference version of rule 1 is written down, labelled as post hoc for
GBRV and blind for the new set.

One oddity to keep in mind: the fcc Ir stress pressure at a = 3.80 A is not smooth in the cutoff
(78.8, 82.9, 88.2, 91.2, 80.8 kbar at 40-120 Ry), a spread of about 12 kbar, while the lattice
constant from energies is steady. Stress from this ultrasoft file should not be trusted to better
than about 10 kbar for Ir-rich cells; relaxations should end with an energy-based check.
