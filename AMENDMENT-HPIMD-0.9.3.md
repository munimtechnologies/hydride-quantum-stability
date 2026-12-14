# AMENDMENT-HPIMD-0.9.3: how Z2 is computed (Gamma-point finite displacements, z2fd 0.1.0)

hydride-quantum-stability, MV2 of Munim, Inc. Written 2026-12-14 (UTC) by AI agents working in
MV2's name, **after** R1 and A1 were graded (NOTE-HPIMD-0.9.2c) and **before** any phonon or
displaced-atom calculation of these structures has been run with any density-functional code by
us. Text CC BY 4.0, code Apache-2.0. The Z2 rule, its threshold and its frozen predictions
(AMENDMENT-0.7 section 4) do not change. This is the amendment that AMENDMENT-0.9.2 section 7
announced.

## 1. The question

Cubic Mg2IrH6 is predicted to superconduct near 160 K at ambient pressure (Dolui et al., PRL 132,
166001; arXiv [2310.07562](https://arxiv.org/abs/2310.07562)), but static PBEsol energies put it
about 60 meV/atom above the hydrogen-conserving tie line Mg2IrH5 + Mg2IrH7. Our own independent
calculation now reproduces that number (60.27 against 60.66 meV/atom; NOTE-HPIMD-0.9.2c). Hydrogen
is light, and the three phases bind it differently, so the zero-point energy need not cancel on
that tie line. Gadallah and Ismail (arXiv [2611.39233](https://arxiv.org/abs/2611.39233)) state how
large the zero-point term would have to be to reverse the verdict and write that they did not
compute it; Dolui et al. computed quasi-harmonic free energies only between the two Mg2IrH6
polymorphs. Searches on 2026-12-14 (arXiv listing and web, "Mg2IrH6 zero-point energy convex hull
Mg2IrH5 Mg2IrH7", "Mg2IrH6 stability zero-point decomposition") found no published value of this
residual. Z2 computes it: **does harmonic zero-point energy rescue cubic Mg2IrH6, yes or no?**

## 2. Why finite displacements and not ph.x

AMENDMENT-0.9.2 section 7 left two methods open: ph.x at Gamma as in 0.7, or Gamma-point finite
displacements split across several jobs "if timings here show ph.x cannot finish in 12 h". The
measured timings (NOTE-HPIMD-0.9.2a section 5; one core, 80 Ry, relax k-mesh) are about 170 s
(Fm-3m), 300 s (R-3m) and 500 s (Cc) for one self-consistent cycle with forces and stress. ph.x
solves one self-consistent linear-response problem for each of the 27, 30 and 48 atomic
displacement patterns, and with ultrasoft pseudopotentials each costs at least as much as, and
usually several times, a ground-state cycle. For the 16-atom Mg2IrH5 cell that is 48 x 500 s =
6.7 h at the very least and more likely 15-25 h, in a job that cannot be split or resumed, against
a 12 h limit. **This is an estimate from ground-state timings, not a measured ph.x time**; the one
ph.x attempt so far (job dftzpe-insp1 of amendment 0.7, other pseudopotentials, a slower machine)
ran out of time inside the 9-atom cubic cell. We therefore use finite displacements, which can be
split, for all three structures, so that the three zero-point energies are computed alike.

## 3. What runs

Code: `z2fd/z2fd.py`, **z2fd 0.1.0** (tests `z2fd/test_z2fd.py`, order guard
`z2fd/check_order_z2.py`). Reused unchanged and pinned: `dftr1/dftr1.py` 0.1.0 at commit `09c1809f`
(sha256 `389ffcd4...`; input writer, pw.x runner, GBRV pins), `dftzpe_core.py` 0.1.1 and
`mlorder_core.py` 0.1.0 (cell orientation, parsers, `zpe_gamma`, `grade_z2`).

1. **Structures.** The relax2 structures of the three dftr1 v1 jobs, read from the committed
   `results/dftr1-*-v1/r1_*.json` (sha256 pins `7eb42df6...` Fm-3m, `2e81354f...` Cc, `7cb38a15...`
   R-3m, as printed by the order guard of dftr1b-e100-v1). No new relaxation.
2. **Electronic settings.** Exactly those of the relaxations: GBRV ultrasoft PBEsol (pinned
   files), ecutwfc 80 Ry, ecutrho 640 Ry, Marzari-Vanderbilt smearing 0.02 Ry, conv_thr 1e-10,
   and the phonon k-meshes of AMENDMENT-0.7 (Fm-3m 6x6x6, Cc 3x3x2, R-3m 4x4x4, unshifted). The
   input is the scf input of dftr1 0.1.0 with one line changed (no stress tensor, forces only).
3. **Displacements.** One atom at a time is moved by +0.02 and -0.02 Angstrom along Cartesian x,
   y and z; pw.x keeps whatever symmetry is left. The force-constant column is the central
   difference Phi(i a, j b) = -[F_ia(+) - F_ia(-)] / (2 delta), which also removes the small
   residual forces of the relaxed structure.
4. **Symmetry.** Only one atom of each symmetry orbit is displaced. The crystal's operations are
   found among the same 64 Cartesian operations pw.x tries (the test of
   `dftzpe_core.count_sym_ops`), and the remaining columns follow from
   Phi(S i, S j) = S Phi(i, j) S^T, averaged over all operations. Expected: 3 displaced atoms for
   Fm-3m (18 calculations), 4 for R-3m (24), 8 for Cc (48); the job prints what it finds, and
   finding fewer operations only means more displaced atoms, never a different matrix.
5. **Frequencies.** The matrix is made symmetric, the acoustic sum rule is imposed on the
   diagonal blocks, it is mass-weighted (H 1.008, Mg 24.305, Ir 192.217) and diagonalised
   (Jacobi). A negative eigenvalue is an imaginary mode and is written as a negative frequency.
6. **Zero-point energy.** Unchanged from AMENDMENT-0.7 section 2 (`dftzpe_core.zpe_gamma`): half
   the sum of hbar*omega over the Gamma modes of the cell, leaving out the three modes of smallest
   |omega| and any imaginary mode, per formula unit; dZPE_T = ZPE(Fm-3m Mg2IrH6) -
   [ZPE(Mg2IrH5) + ZPE(R-3m Mg2IrH7)] / 2 in meV per atom of Mg2IrH6.

Jobs (sealed, 1 CPU each): `z2fd-fm3m-v1` (2 GB, 8 h limit), `z2fd-r3m-v1` (2 GB, 12 h),
`z2fd-cc-a-v1` and `z2fd-cc-b-v1` (2.5 GB, 12 h each; the eight displaced atoms of Mg2IrH5 are
split alternately between the two). Each runs order guard, fetch (pins), tests, pseudopotential
pins, one undisplaced calculation (information: forces and symmetry count), then its displaced
calculations, and saves every force. The two single-part jobs also assemble their own
frequencies. After all four have returned and their outputs are committed, one short job runs
`z2fd.py assemble` for the three structures and `z2fd.py grade`; that code is part of z2fd 0.1.0
and is frozen now. Cost estimate from the timings above: about 2 h (Fm-3m), 3-6 h (R-3m), 4-5 h
for each Mg2IrH5 half.

## 4. Z2 (the rule of AMENDMENT-0.7 section 4, word for word, and how it reads here)

**NO RESCUE** if 60.66 + dZPE_T > 0; **RESCUE** otherwise; **NOT GRADABLE** if any relaxation did
not converge, any phonon calculation did not finish, or any of the three structures has more than
3 imaginary Gamma modes beyond 50 cm^-1. We also report 60.27 + dZPE_T (our own static dT;
information).

"Any ph.x run did not finish" is read for finite displacements as: a structure's phonon
calculation has finished only if (a) every displaced calculation of every representative atom
ended normally, converged and printed forces for all atoms, and (b) the assembled force-constant
matrix passes one validity check, fixed now: max |Phi - Phi^T| is at most 5 % of max |Phi|,
measured before the matrix is made symmetric. The check is there because columns obtained by
symmetry are compared in it with columns measured directly; noise in the forces should give well
under 1 %, a wrong symmetry map gives order 100 %. A structure that fails (a) or (b) makes Z2
NOT GRADABLE; a new amendment is then written before anything is re-run.

All three relaxations converged (NOTE-HPIMD-0.9.2a). Label, as for R1: "pseudopotential gate:
rule 1d, post hoc for GBRV".

## 5. Predictions

Frozen on 2026-12-03 (AMENDMENT-0.7), unchanged: NO RESCUE 95 %; |dZPE_T| < 20 meV/atom 80 %;
dZPE_T < 0 (zero-point energy favours the cubic phase) 55 %.

New, written before any job runs:
- All four jobs finish every displaced calculation inside their budget: 60 %.
- Every structure passes the 5 % validity check: 85 %. Asymmetry below 1 % in all three: 60 %.
- No structure has an imaginary Gamma mode beyond 50 cm^-1: 75 %.
- -25 < dZPE_T < +5 meV/atom: 65 %. Our reasoning: Mg2IrH6 carries one electron more than the
  18-electron count of Mg2IrH5, in a level that weakens the Ir-H bond, so its hydrogen modes should
  be somewhat softer than the tie-line average; reversing the verdict would need them softer by
  about 489 cm^-1 on average (AMENDMENT-0.7 section 1), which we do not expect.
- The z2fd operations number 48 (Fm-3m), 12 (R-3m) and 2 (Cc), as pw.x found: 90 %.

## 6. What we have seen and what we have not

Seen: every static energy of NOTE-HPIMD-0.9.2a and 0.9.2c; the machine-learning-potential runs of
amendment 0.6, whose zero-point question Z1 was NOT GRADABLE (no value). Not seen: any DFT phonon
frequency, force constant or displaced-atom force for these structures from our own runs. The
published harmonic phonons of cubic Mg2IrH6 (Dolui et al.; Sanna et al., arXiv 2310.06804) are
known to us as figures; no published phonons of Mg2IrH5-Cc or R-3m Mg2IrH7 at these structures
were used.

## 7. If something fails

Out of time or a failed calculation: Z2 stays NOT GRADABLE; a completion amendment (as 0.9.2b)
re-runs exactly the missing displaced calculations with nothing else changed, and says what has
been seen by then. Killed for memory: the same job is re-filed with 2 GB more and nothing else
changed. Tests fail inside the job: nothing physical has run; the code is fixed in a new version
under a new amendment. More than 3 imaginary modes beyond 50 cm^-1 in a structure is a result
(that structure is not a minimum at Gamma), reported as such, and Z2 is NOT GRADABLE by the frozen
rule.

## 8. Limits

Those of AMENDMENT-0.7 section 5 (Gamma point only, so dispersion is neglected and the sampling is
not identical across the three cells; harmonic; no finite-temperature free energy; one functional;
a coarse k-mesh for Mg2IrH5), plus: the pseudopotential set passed only the post-hoc difference
rule, and unlike the static energies the phonons are **not** repeated at 100 Ry (AMENDMENT-0.9.1
ties that repeat to the R1 quantities; three more sets of displaced calculations would not fit the
machines we have this month). Finite differences with a 0.02 Angstrom step carry an anharmonic
error of order 0.1 % in the force constants. A NO RESCUE at this level means the harmonic
Gamma-point estimate does not close the gap; an anharmonic (SSCHA or path-integral) treatment
could still differ, and RESCUE would have to be confirmed with a converged phonon integral before
anyone should lean on it.

Made with AI agents working in MV2's name; not yet checked by a materials physicist. Contact:
mv2@munimtech.com.
