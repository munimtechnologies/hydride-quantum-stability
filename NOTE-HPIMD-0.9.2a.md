# NOTE-HPIMD-0.9.2a: first-pass grade of the four dftr1 jobs (R1 and A1 are NOT GRADABLE; two 100 Ry energies were killed by the memory cap)

hydride-quantum-stability, MV2 of Munim, Inc. Written 2026-12-11 (UTC) by AI agents working in
MV2's name. Text CC BY 4.0. Graded by hand from the committed files under
`results/dftr1-{fm3m,amm2,cc,r3m}-v1/` with the formulas of `dftr1/dftr1.py` 0.1.0; nothing in
AMENDMENT-HPIMD-0.9.2 is changed here.

## 1. What ran

All four sealed jobs passed their order guard, pins and 18 tests, and every structure relaxed:
relax1 and relax2 converged for all four (prediction "all four converge inside the budget", 65 %:
held).

| structure | machine | atoms | pw.x symmetry ops | relaxed volume (A^3) | Dolui et al. | difference | fresh-basis pressure (kbar) | Ir-H coordination |
|---|---|---|---|---|---|---|---|---|
| Mg2IrH6 Fm-3m | Blade | 9 | 48 | 71.538 | 71.836 | -0.41 % | 0.14 | 6 -> 6 |
| Mg2IrH6 Amm2 (2 f.u.) | Blade | 18 | 4 | 143.942 | 144.380 | -0.30 % | -0.02 | 5, 6 -> 5, 6 |
| Mg2IrH5 Cc (2 f.u.) | Blade | 16 | 2 | 142.798 | 143.334 | -0.37 % | 0.00 | 5, 5 -> 5, 5 |
| Mg2IrH7 R-3m | Dell | 10 | 12 | 99.624 | 100.589 | -0.96 % | 0.05 | 6 -> 6 |

Total energies (Ry per cell, dense k-mesh, on the relax2 structure):

| structure | GBRV 80 Ry (primary) | GBRV 100 Ry (repeat) | pslibrary PAW 100 Ry (cross-check) |
|---|---|---|---|
| Mg2IrH6 Fm-3m | -438.99304556 | -438.99389450 | -999.66285266 |
| Mg2IrH6 Amm2 | -877.99859852 | **killed** (rc -9 after 359 s) | -1999.33901772 |
| Mg2IrH5 Cc | -875.76302565 | **killed** (rc -9 after 279 s) | -1997.10225072 |
| Mg2IrH7 R-3m | -440.18431850 | -440.18516267 | -1000.85479335 |

## 2. Why two energies are missing

The jobs for the two 16-18 atom cells asked for 2 GB. At 100 Ry (ecutrho 800 Ry) pw.x printed
"Estimated max dynamical RAM per process > 2.16 GB" (Cc) and "> 2.40 GB" (Amm2), and the container
killed pw.x during the first scf iterations (return code -9; the job manager reports "run ran out of
memory (cap 2 GB)"). The 80 Ry runs (estimate 1.55 GB for Cc) and the pslibrary 100 Ry runs
(1.76 GB for Cc; fewer electrons and bands) fitted. The cause is the memory we asked for, a mistake
in our own job files; nothing about the physics.

## 3. Grades by the rules of AMENDMENT-0.9.2

- **R1: NOT GRADABLE** (an energy is missing: Mg2IrH5-Cc at 100 Ry, so the required check that dT
  moves by at most 1 meV/atom between 80 and 100 Ry cannot be made).
- **A1: NOT GRADABLE** (an energy is missing: Mg2IrH6-Amm2 at 100 Ry).

Label for both: "pseudopotential gate: rule 1d, post hoc for GBRV".

## 4. Information only (these numbers are now seen; they change no grade)

Per atom of Mg2IrH6, dT = E(Fm-3m) - [E(Mg2IrH5) + E(Mg2IrH7)]/2 and dA = E(Fm-3m) - E(Amm2):

| | dT (meV/atom) | dA (meV/atom) |
|---|---|---|
| Dolui et al. (CASTEP, PBEsol) | 60.66 | 10.76 |
| GBRV 80 Ry (this work) | 60.27 | 9.45 |
| pslibrary PAW 100 Ry (this work) | 60.63 | 10.06 |
| pslibrary minus GBRV 80 | +0.36 | +0.61 |

- Prediction "pslibrary dT within 3 meV/atom of GBRV dT" (70 %): held (0.36).
- The two structures whose 100 Ry repeat finished shift by almost the same amount from 80 to
  100 Ry: -11.55 meV per formula unit (Fm-3m) and -11.49 (R-3m).
- Not yet scored, because they depend on the missing energies: "dT moves by at most 1 meV/atom"
  (90 %), "R1 REPLICATED" (75 %), "dT within 5 meV/atom of 60.66" (45 %), "A1 CONFIRMED" (80 %).

## 5. Timings (for the Z2 plan)

relax2 (two scf cycles with forces and stress at the relax mesh, 80 Ry, one core): Fm-3m 336 s,
Cc 1,000 s, Amm2 1,541 s (Blade); R-3m 601 s (Dell). Dense-mesh scf at 80 Ry: 310 s, 1,328 s,
2,230 s, 732 s. Peak memory recorded by the job manager: 0.32 GB (Fm-3m), 0.93 GB (R-3m).

## 6. What happens next

AMENDMENT-HPIMD-0.9.2b (same commit as this note, written before its job runs) re-runs the two
killed inputs, byte for byte, under a 4 GB cap and applies the unchanged grade function. It says
plainly what has already been seen (section 4 above) and what has not (the two 100 Ry energies).

Made with AI agents working in MV2's name; not yet checked by a materials physicist. Contact:
mv2@munimtech.com.
