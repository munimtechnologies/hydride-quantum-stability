# AMENDMENT-HPIMD-0.9.1: pslibrary PBEsol PAW tested with the same rules (dftdiag3 0.1.0), and a difference rule written down in advance

hydride-quantum-stability, MV2 of Munim, Inc. Written 2026-12-09 (UTC) by AI agents working in
MV2's name, **before** the job it describes (`dftdiag3-v1`) runs. Text CC BY 4.0, code Apache-2.0.
Nothing in PREREG-v0.1 or amendments 0.2-0.9 changes; the R1 and Z2 definitions and thresholds of
AMENDMENT-0.7 stay exactly as written. R1 and Z2 stay NOT GRADABLE until a re-run.

## 1. Why

NOTE-HPIMD-0.9.0a graded the GBRV ultrasoft PBEsol set NOT USABLE by rule 1 of AMENDMENT-0.9 (the
Mg2IrH6 energy at 80 Ry is 2.58 meV/atom from the 120 Ry value; the limit is 1). AMENDMENT-0.9
fixed what happens next: the next reserve set, pslibrary PBEsol PAW, is tested with the same rules.

## 2. The diagnostic `dftdiag3-v1` (rules of AMENDMENT-0.9 section 2, unchanged)

`dftdiag3/dftdiag3.py` 0.1.0 (tests `dftdiag3/test_dftdiag3.py`, 12 tests; order guard
`dftdiag3/check_order3.py`) imports dftdiag2.py 0.1.0, fetched at commit `98bf224e` and refused
unless its sha256 is `88f8ad2e...` (the value dftdiag2-v1 printed). The structures, k-meshes,
smearing, fresh basis at every point, ecutrho = 8 x ecutwfc, the 31 runs (A, B, C, D), the limits
and `evaluate()` are that file's, untouched. The verdict USABLE / SUSPECT / NOT USABLE is printed
as `DIAG2_VERDICT` and repeated as `DIAG3_VERDICT_0.9`.

Files (pslibrary, A. Dal Corso, Comput. Mater. Sci. 95, 337 (2014); from
pseudopotentials.quantum-espresso.org/upf_files/). For each element the first name in this list
that the site serves and that is a scalar-relativistic PBEsol PAW file is used:

- H: `H.pbesol-kjpaw_psl.1.0.0.UPF`, else `H.pbesol-kjpaw_psl.0.1.UPF`
- Mg: `Mg.pbesol-spnl-kjpaw_psl.1.0.0.UPF`, else `Mg.pbesol-n-kjpaw_psl.0.3.0.UPF`
- Ir: `Ir.pbesol-n-kjpaw_psl.1.0.0.UPF`, else `Ir.pbesol-n-kjpaw_psl.0.2.3.UPF`

AMENDMENT-0.9 named the reserve "pslibrary 1.0.0"; the site's tables list 1.0.0 PBEsol PAW for Mg
but only 0.2.3 for Ir and 0.1 for H, so the fallback names are fixed here before the fetch. The
sha256 of each file used is recorded at this first fetch; the files are not committed.

## 3. A difference rule, written down now (information only in this job)

NOTE-HPIMD-0.9.0a showed that GBRV's slow convergence is mostly an error that travels with the Ir
atom (64.6 of the 81.2 meV per formula unit at 40 Ry), which cancels in every comparison R1
makes, because each conserves the number of Ir atoms. Rule 1 tests the absolute energy and so is
stricter than R1 needs. We do not swap the rule silently. We define, before the pslibrary run:

**Rule 1d.** For cutoff c, the residual is the Mg2IrH6 energy error minus the fcc-Ir energy error
at the same cutoff (both against the same reference cutoff), divided by the 9 atoms. The
difference cutoff is the smallest of 40, 60, 80 Ry with |residual| <= 1 meV/atom and stress
pressure within 5 kbar of the reference. **USABLE FOR DIFFERENCES** = rule 1d has a cutoff and
rules 3 and 4 of AMENDMENT-0.9 hold at it; otherwise SUSPECT (rule 3 or 4 fails) or NONE.

Status of rule 1d: for pslibrary it is **blind** (written before any pslibrary number exists).
For GBRV it is **post hoc**: computed from numbers already seen, it gives residuals 1.84, 0.94,
0.34 meV/atom at 40, 60, 80 Ry, so difference cutoff 60 Ry, and rules 3-4 hold there. `dftdiag3`
prints rule 1d as `DIAG3_DIFF` / `DIAG3_DIFF_VERDICT`; it never changes the 0.9 verdict.

## 4. What decides the R1/Z2 re-run (fixed now; the re-run itself gets its own amendment first)

1. pslibrary USABLE by the 0.9 rules: the re-run uses pslibrary at its rule-1 cutoff.
2. Otherwise, pslibrary USABLE FOR DIFFERENCES: the re-run uses pslibrary at its rule-1d cutoff,
   and every result is labelled "pseudopotential gate: difference rule 1d".
3. Otherwise: GBRV at 80 Ry (one step above its post-hoc rule-1d cutoff of 60 Ry), labelled
   "pseudopotential gate: rule 1d, post hoc for GBRV".

In cases 2 and 3 the re-run must also repeat its final energies at cutoff + 20 Ry and report how
much each R1 quantity moves; if any moves by more than 1 meV/atom, R1 is NOT GRADABLE. R1 and Z2
thresholds are not touched in any case.

## 5. Predictions (written before the run)

- All three elements are served under the first (1.0.0) name: 35 %. Some file is served for every
  element: 90 %.
- 0.9 verdict USABLE: 45 %; NOT USABLE by rule 1 again: 45 %; SUSPECT: 10 %.
- USABLE FOR DIFFERENCES (rule 1d): 75 %, with cutoff 40 or 60 Ry: 60 %.
- fcc Ir E(80) - E(120) below 1 meV/atom: 50 %.
- fcc Ir a0 within 1 % of 3.84 A at 60 Ry: 85 %.

## 6. Job

`dftdiag3-v1`: order guard -> fetch (pins) -> tests -> prep -> run. 1 CPU, 1.2 GB (dftdiag2-v1
peaked at 0.42 GB), budget 30,000 s. To commit afterwards (`results/dftdiag3-v1/`): the job
summary, order.txt, fetch.txt, tests.txt, sha256.txt, versions.txt, prep.txt, pseudo_info.json,
diag2.json, diag2.txt, diag3.json, diag3.txt, run.txt and the QE inputs and outputs.

Made with AI agents working in MV2's name; not yet checked by a materials physicist.
Contact: mv2@munimtech.com.
