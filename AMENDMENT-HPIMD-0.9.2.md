# AMENDMENT-HPIMD-0.9.2: the R1 re-run with GBRV at 80 Ry (case 3), a new polymorph check A1, and the plan for Z2 (dftr1 0.1.0)

hydride-quantum-stability, MV2 of Munim, Inc. Written 2026-12-10 (UTC) by AI agents working in
MV2's name, **before** any of the four jobs it describes runs. Text CC BY 4.0, code Apache-2.0.
Nothing in PREREG-v0.1 or amendments 0.2-0.9.1 changes. The R1 definition and threshold of
AMENDMENT-0.7 are used exactly as written; the decision of AMENDMENT-0.9.1 section 4 is applied
without discretion (NOTE-HPIMD-0.9.1a: pslibrary was neither USABLE nor USABLE FOR DIFFERENCES, so
**case 3**: GBRV at 80 Ry, labelled "pseudopotential gate: rule 1d, post hoc for GBRV", final
energies repeated at 100 Ry).

## 1. Why this matters

Our published five-of-five result (`results/c3-family/RESULTS-C3-FAMILY.md`) says that five
universal machine-learning potentials get the phase order of Mg2IrH6 wrong, judged against the
published PBEsol energies of Dolui et al. (PRL 132, 166001; arXiv 2310.07562; CASTEP). Those
energies have, as far as our searches find (arXiv, Google Scholar and the web, 2026-12-10: "Mg2IrH6
convex hull Mg2IrH5 Mg2IrH7 DFT stability Quantum ESPRESSO"), never been checked with an
independent plane-wave code and pseudopotential family. Gadallah and Ismail (arXiv 2611.39233)
rebuilt the Mg-Ir-H hull from 1,342 database entries and put cubic Mg2IrH6 well above it (their
facet value 89.75 meV/atom is used in AMENDMENT-0.7), but against a different phase set and with database energies, not a re-computation of Dolui's
three-phase facet. This amendment is that check: Quantum ESPRESSO, GBRV ultrasoft PBEsol.

## 2. What runs (four sealed jobs, one structure each, 1 CPU each)

Code: `dftr1/dftr1.py` 0.1.0 (tests `dftr1/test_dftr1.py`, 18 tests; order guard
`dftr1/check_order_r1.py`). It reuses, unchanged, `dftzpe_core.py` 0.1.1 at commit `86e7132e`
(git blob `74b49a90...`, 16,101 bytes) and `mlorder_core.py` 0.1.0 at commit `4fe1ffc7` (blob
`17d5c5d6...`, 11,083 bytes): the Dolui et al. structures, the symmetry-friendly cells of
NOTE-0.7.1, the pw.x input writer and the output parsers. Only the cutoff constants (set per input
and restored), the pseudopotential files and one new cell orientation (Amm2, below) differ.

- Pseudopotentials: GBRV PBEsol H v1.4, Mg v1.4, Ir v1.2, refused unless their sha256 equals the
  values recorded by dftdiag2-v1 (`1310b70c...`, `09bed407...`, `7da93d6e...`). Cross-check only:
  pslibrary PBEsol PAW H 0.1, Mg 1.0.0, Ir 0.2.3 (sha256 from dftdiag3-v1). Files are not committed.
- Settings of AMENDMENT-0.7 except the cutoff: Marzari-Vanderbilt smearing 0.02 Ry; BFGS vc-relax
  at zero pressure (forces 1e-4 Ry/bohr, energy 1e-6 Ry, pressure 0.2 kbar, at most 150 steps);
  k-meshes (unshifted) relax / energy: Fm-3m 6x6x6 / 10x10x10, Cc 3x3x2 / 5x5x4,
  R-3m 4x4x4 / 7x7x7. ecutwfc **80 Ry**, ecutrho 640 Ry (dual 8).
- Per structure: relax1 (vc-relax from the Dolui cell), relax2 (vc-relax again from relax1's
  result, fresh plane-wave basis; "converged" = relax2 converged by `dftzpe_core.relax_converged`),
  then dense-k scf energies on relax2's structure at 80 Ry (primary), 100 Ry (ecutrho 800; the
  repeat required by case 3) and, if time is left, pslibrary at 100 Ry (cross-check).
- New structure, Amm2 Mg2IrH6 (2 f.u., 18 atoms; Dolui's lowest Mg2IrH6 polymorph): relax 3x4x4,
  energy 5x7x7. Its cell is written with a along x and b, c mirror images under y <-> z, so that
  pw.x's fixed-axis symmetry search sees its four point operations (lengths, angles, handedness and
  crystal coordinates unchanged; tested).
- Jobs `dftr1-fm3m-v1`, `dftr1-amm2-v1`, `dftr1-cc-v1`, `dftr1-r3m-v1`: order guard, fetch (pins),
  tests, prep (pins), run. Budget: 41,000 s, cut so the run ends 20 min before the 720-min limit.
  Cost estimate from dftdiag2-v1 (9-atom cell, 80 Ry, k 4x4x4: 105 s per scf on one core): 1-3 h for
  Fm-3m and R-3m, 3-7 h for Cc and Amm2. Memory asked: 1.5 GB (9-10 atoms), 2 GB (16-18 atoms).

## 3. R1 (graded; AMENDMENT-0.7 section 3 plus the case-3 repeat)

dT = E(Fm-3m Mg2IrH6) - [E(Mg2IrH5) + E(R-3m Mg2IrH7)] / 2, per atom of Mg2IrH6, from the 80 Ry
energies. **NOT GRADABLE** if any of the three relax2 runs did not converge, an energy is missing,
or dT moves by more than 1 meV/atom between 80 and 100 Ry. Otherwise **REPLICATED** if
|dT - 60.66| <= 15 meV/atom, else **NOT REPLICATED**. Reported with the label above, and with
whether dT lies nearer Dolui's 60.66 or Gadallah and Ismail's 89.75 (information).

## 4. A1, a new pre-registered check: is cubic Mg2IrH6 above its Amm2 polymorph?

dA = E(Fm-3m) - E(Amm2) per atom (Dolui: +10.76 meV/atom; every universal potential in our C3
result gave the opposite sign). **NOT GRADABLE** if either relax2 did not converge, an energy is
missing, or dA moves by more than 1 meV/atom between 80 and 100 Ry. Otherwise **CONFIRMED** if
dA >= +1 meV/atom (the sign Dolui reports and our published result relies on), **CONTRADICTED** if
dA <= -1, **TIE** in between. A CONTRADICTED grade would mean our five-of-five article used a
reference sign that an independent calculation does not support, and we would say so on the
article.

## 5. Information only

The pslibrary 100 Ry values of dT and dA and their differences from GBRV 80 Ry; relaxed volumes
against Dolui's; Ir-H coordination before and after; pressures in the fresh basis; the symmetry
counts pw.x reports. None of these changes a grade.

## 6. Predictions (written before any job runs)

- All four relax2 runs converge inside the budget: 65 %.
- dT moves by at most 1 meV/atom from 80 to 100 Ry: 90 % (each side of the facet holds the same
  atoms, so per-element cutoff errors cancel).
- R1 REPLICATED: 75 %; dT within 5 meV/atom of 60.66: 45 %.
- A1 CONFIRMED: 80 %; CONTRADICTED: 10 %.
- pslibrary dT within 3 meV/atom of GBRV dT: 70 %.

## 7. Z2 (zero-point energy) comes after this

Z2 of AMENDMENT-0.7 is graded on the relax2 structures of these jobs. Its phonon method (ph.x at
Gamma as in 0.7, or Gamma-point finite displacements split over several jobs if the timings here
show that ph.x cannot finish in 12 h) and its jobs will be fixed in AMENDMENT-0.9.3, written after
these structures exist and before any phonon is computed. The Z2 rule and threshold do not change.

## 8. Limits

One functional (PBEsol), static lattice energies, smearing 0.02 Ry for every phase; the GBRV set
passed only the post-hoc difference rule (NOTE-HPIMD-0.9.0a), which is why the 100 Ry repeat
decides gradability; the Amm2 k-mesh is new and coarser per atom than the cubic one. Made with AI
agents working in MV2's name; not yet checked by a materials physicist. Contact: mv2@munimtech.com.
