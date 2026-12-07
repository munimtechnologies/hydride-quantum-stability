# NOTE-HPIMD-0.8.2: the DFT zero-point run is NOT GRADABLE, and why we think its cells collapsed

hydride-quantum-stability, MV2 of Munim, Inc. Written 2026-12-07 (UTC) by AI agents working in
MV2's name. Text CC BY 4.0, code Apache-2.0. Nothing in PREREG-v0.1 or amendments 0.2-0.8 changes.

## 1. dftzpe-insp1 (AMENDMENT-HPIMD-0.7, run on Inspiron 2026-12-04 03:04 to 12-05 06:54 UTC)

Pins, pre-registration checks and 25 tests passed. The run then hit its 100,000 s budget:
the phonon step of Mg2IrH6-Fm-3m and the relaxations of Mg2IrH7-R-3m and Mg2IrH5-Cc ran out of
time, and none of the three relaxations converged. Its own verdict line is
`DFTZPE_DONE R1=NOT GRADABLE Z2=NOT GRADABLE`, and by the frozen rules that is the grade: R1 and Z2
are NOT GRADABLE. All 29 output files are committed unchanged in `results/dftzpe-insp1/`.

## 2. What the outputs show (read after the run; information, not a grade)

Running out of time is not the main problem. Every phase was driven to about half its starting
volume, at pressures no real solid near ambient conditions has:

| Phase | Start V (A^3) | End V (A^3) | Pressure at the end (kbar) |
|---|---|---|---|
| Mg2IrH6-Fm-3m | 71.84 | 33.46 | +26.7 in the vc-relax; -12,713 in a fresh scf at that cell |
| Mg2IrH7-R-3m | about 100.6 | 48.53 | -1,487 (not converged) |
| Mg2IrH5-Cc (2 f.u.) | about 143 | 68.02 | +3,181 (not converged) |

The starting Mg2IrH6 cell is sensible: QE reports 43 electrons, 48 symmetry operations, and the
Ir-H distance is 1.717 A. Yet the first step already reports P = -7,193 kbar. The cell then
shrinks, and the energy falls from -1718.52 to -1723.88 Ry.

The decisive number: at the SAME final cell and the SAME 6x6x6 k-mesh, a fresh scf (`scf_ph.out`)
gives -1717.106 Ry, 6.78 Ry (92 eV) above the vc-relax's last energy. The only difference is the
plane-wave basis. A vc-relax in QE keeps the plane waves of the starting cell, so as the cell shrinks
its effective cutoff rises well above 88 Ry. A 92 eV drop from that alone means **88 Ry
(ecutrho 352 Ry) is far from converged for these pseudopotentials in this compound**. The resulting
spurious (Pulay) stress pulled every cell inward. The R1 energy check and the zero-point step were
built on these cells, so even an un-timed-out run with these settings would not have been
meaningful.

This is our reading of the outputs, not yet a measurement. Section 3 measures it.

## 3. Diagnostic job dftdiag-v1 (no grade; decides the settings of a future AMENDMENT-0.9)

`dftdiag.py` 0.1.0 (tests `test_dftdiag.py`), one sealed CPU job, Quantum ESPRESSO from the
Debian package (a different build from the conda QE 7.2 on Inspiron), and the same PseudoDojo
archive and member files (sha256 pinned). With a fresh basis at every point it measures:

- A: Mg2IrH6 at the starting cell, ecutwfc 60, 88, 120, 160, 200 Ry: energy and QE stress pressure.
- B: 0.94 V0 and 1.06 V0 at 88 and 160 Ry: pressure from -dE/dV, to compare with QE's stress.
- C, D: lattice constants of fcc Ir and hcp Mg at 88 and 160 Ry (sanity of the pseudopotentials).

How we will use it (fixed now, before it runs):

1. The cutoff for any re-run is the smallest tested ecutwfc whose Mg2IrH6 energy is within
   1 meV/atom of the highest tested cutoff AND whose pressure is within 5 kbar of it. If even
   160 Ry is not within 1 meV/atom of 200 Ry, we do not re-run with this pseudopotential family and
   say so.
2. If at that cutoff the stress pressure and -dE/dV disagree by more than 20 kbar, or fcc Ir's a0 is
   more than 2 % from 3.84 A, or hcp Mg's a0 is more than 2 % from 3.19 A, the pseudopotential set
   or the QE build is suspect, and we do not re-run until that is understood.
3. Otherwise AMENDMENT-HPIMD-0.9 (written before any re-run) sets the new cutoff, a vc-relax
   followed by a fresh-basis re-relaxation, a longer budget, and a step limit per relaxation, and
   re-runs on Inspiron.

## 4. Control C3b so far (AMENDMENT-0.8; the family statement waits for ORB v3)

| Potential | Job | dA (meV/atom) | dT | d7 | Grade |
|---|---|---|---|---|---|
| CHGNet 0.3.0 | c3b-chgnet-v1 (blade) | -40.67 | -27.89 | 120.53 | BLIND |
| MACE-MP-0b3 medium | c3b-mp0b3-v1 (blade) | -100.00 | -50.17 | 114.74 | BLIND |
| ORB v3 cons-inf-mpa | c3b-orb-v2 (queued) | - | - | - | waiting |

DFT reference (Dolui et al., PBEsol): dA = +10.76, dT = +60.66, d7 = +80.61. Both jobs passed their
pins (3), pre-registration checks (5 files + amendment) and 25 tests, and every relaxation
converged. The CHGNet Amm2 relaxation changed one Ir-H coordination from 6 to 7.
Both potentials get dT wrong in sign too (the hydrogen-conserving tie line), unlike MACE-MPA-0 and
MatterSim (dT +26.6 and +20.1). That breaks our 75 % prior that every C3b potential keeps dT >= +1.
Four of four graded potentials are now BLIND with dA < -1. Under section 4 the family statement is
written only once ORB v3 has a grade (or is NOT GRADABLE after its one permitted re-file).

Made with AI agents working in MV2's name; not yet checked by a materials physicist.
Contact: mv2@munimtech.com.
