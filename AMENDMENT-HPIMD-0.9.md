# AMENDMENT-HPIMD-0.9: a new PBEsol description of Ir, tested before any DFT re-run (dftdiag2 0.1.0)

hydride-quantum-stability, MV2 of Munim, Inc. Written 2026-12-08 (UTC) by AI agents working in
MV2's name, **before** the job it describes (`dftdiag2-v1`) runs. Text CC BY 4.0, code Apache-2.0.
Nothing in PREREG-v0.1 or amendments 0.2-0.8 changes; the R1 and Z2 definitions and thresholds of
AMENDMENT-0.7 stay exactly as written. R1 and Z2 of `dftzpe-insp1` stay NOT GRADABLE.

## 1. Why, and what we choose

NOTE-HPIMD-0.8.3 found that the PseudoDojo nc-sr-04 PBEsol standard Ir pseudopotential is about
95 eV per Ir atom from convergence at 88 Ry (fcc Ir E(88) - E(160) = 6.97 Ry), which made every
cell in `dftzpe-insp1` collapse. By rule 1 of NOTE-0.8.2 we do not use that family again.

We now test the **GBRV ultrasoft PBEsol set** (Garrity, Bennett, Rabe and Vanderbilt, Comput.
Mater. Sci. 81, 446 (2014); files from www.physics.rutgers.edu/gbrv): `h_pbesol_v1.4.uspp.F.UPF`,
`mg_pbesol_v1.4.uspp.F.UPF`, `ir_pbesol_v1.2.uspp.F.UPF`. GBRV was designed to converge at low
cutoffs, and all three elements come from one consistent family. The GBRV page says its PBEsol
versions "have not been tested specifically", which is one more reason to measure before use. Held
in reserve, in this order: pslibrary 1.0.0 PBEsol PAW, then an earlier PseudoDojo Ir.

Pins: the three files are downloaded by `dftdiag2.py prep`, and their sha256 values are printed
and recorded at this first fetch (`DIAG2_UPF ... PIN RECORDED`). Every later job refuses any other
bytes. The files are not committed (their licence is GBRV's); their sha256 values are.

## 2. The diagnostic `dftdiag2-v1` and its rules (frozen now)

`dftdiag2/dftdiag2.py` 0.1.0 (tests `dftdiag2/test_dftdiag2.py`, 10 tests; order guard
`dftdiag2/check_order.py`) reuses the structure builders, QE input writer and parsers of
`dftdiag.py` 0.1.0 unchanged, fetched at commit `a6a3eb8a` and refused unless its sha256 is
`2680c92f...` (the value `dftdiag-v1` printed). Same structures, k-meshes, smearing (m-v 0.02 Ry)
and fresh basis at every point as dftdiag-v1; ultrasoft, so **ecutrho = 8 x ecutwfc**.

- A: Mg2IrH6 Fm-3m at the Dolui et al. input cell, ecutwfc 40, 60, 80, 100, 120 Ry. Reference:
  120 Ry (100 Ry if 120 did not converge).
- C (convergence): fcc Ir, a = 3.80 A, the same five cutoffs. C (lattice): a = 3.70 / 3.90 A at
  40, 60, 80 Ry.
- B: Mg2IrH6 at 0.94 V0 and 1.06 V0 at 40, 60, 80 Ry: P_fd = -dE/dV.
- D: hcp Mg, a = 3.10 / 3.19 / 3.28 A at 40, 60, 80 Ry.

Rules (coded in `evaluate()`, printed as `DIAG2_VERDICT`):

1. **Cutoff**: the smallest of 40, 60, 80 Ry whose Mg2IrH6 energy is within 1 meV/atom of the
   reference AND whose stress pressure is within 5 kbar of it. If none qualifies: **NOT USABLE**,
   and the GBRV set is not used.
2. **Element check (new, from the 0.8.3 lesson)**: at that cutoff, fcc Ir (1 atom) is within
   1 meV/atom of its own reference. Otherwise SUSPECT.
3. At that cutoff: stress pressure and P_fd agree within 20 kbar; fcc Ir a0 within 2 % of 3.84 A;
   hcp Mg a0 within 2 % of 3.19 A. Otherwise SUSPECT.
4. Every converged run reports a PBEsol exchange-correlation in QE's output. Otherwise SUSPECT.

**USABLE** = rules 1-4 all pass. Only then will AMENDMENT-HPIMD-0.9.1 (written before that run)
re-run the R1 energy check and the Z2 zero-point step of AMENDMENT-0.7 with these files, the rule-1
cutoff, dual 8, a vc-relax followed by a fresh-basis re-relaxation, a step limit per relaxation and
a budget sized from this job's timings. R1 and Z2 are graded exactly as AMENDMENT-0.7 defines them.
If the verdict is SUSPECT or NOT USABLE, we say so, change nothing else, and 0.9.1 tests the next
reserve set with these same rules.

## 3. Predictions (written before the run)

- USABLE: 70 %.
- Rule-1 cutoff 40 or 60 Ry: 65 %; 80 Ry: 15 %; none: 20 %.
- fcc Ir a0 within 1 % of 3.84 A at the rule-1 cutoff: 80 %.
- fcc Ir E(80) - E(120) below 1 meV/atom: 85 % (it was about 95 eV/atom between 88 and 160 Ry with
  the PseudoDojo file).

## 4. Why this matters

Our published five-of-five result (`results/c3-family/RESULTS-C3-FAMILY.md`) uses the published
PBEsol energies of Dolui et al. (arXiv 2310.07562) as the reference. An independent plane-wave check
of those energies, with a pseudopotential that passes these rules, is the next step; the Mg2IrH6
Amm2-versus-cubic ordering and the zero-point question depend on it.

Made with AI agents working in MV2's name; not yet checked by a materials physicist.
Contact: mv2@munimtech.com.
