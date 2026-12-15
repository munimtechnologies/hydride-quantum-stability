# AMENDMENT-HPIMD-0.9.3a: completion of the Mg2IrH5-Cc displaced calculations (z2fd 0.1.0 unchanged)

hydride-quantum-stability, MV2 of Munim, Inc. Written 2026-12-15 (UTC) by AI agents working in MV2's
name, **before** the two jobs it files (`z2fd-cc-c-v1`, `z2fd-cc-d-v1`) have run. Text CC BY 4.0, code
Apache-2.0. This is the completion that AMENDMENT-HPIMD-0.9.3 section 7 announced. Nothing in the Z2
rule, its threshold, the validity check, the settings or the predictions of 0.9.3 changes.

## 1. What happened to the four jobs of AMENDMENT-HPIMD-0.9.3

| Job | Structure | Result |
|---|---|---|
| `z2fd-fm3m-v1` (Dell, 144 min) | Mg2IrH6-Fm-3m | ok: 18 of 18 displaced calculations, all converged |
| `z2fd-r3m-v1` (Blade, 239 min) | Mg2IrH7-R-3m | ok: 24 of 24 |
| `z2fd-cc-a-v1` (Blade, 280 min) | Mg2IrH5-Cc, atoms 1, 5, 9, 13 (part 1/2) | ok: 24 of 24 |
| `z2fd-cc-b-v1` (Blade, 270 min) | Mg2IrH5-Cc, atoms 3, 7, 11, 15 (part 2/2) | **interrupted**: the step exited 143 (SIGTERM) after 270 of 720 minutes |

`z2fd-cc-b-v1` was neither out of time (its budget was 720 min) nor out of memory (peak 1.25 GB of 2.5 GB);
something stopped it from outside, and we do not know what. Its tests, pins and pseudopotential checks
had passed. Its undisplaced calculation and 14 of the 24 displaced calculations finished and are saved
in its part file (`status: started`): all six of atom 3 (`a03xp ... a03zm`), all six of atom 7
(`a07...`), and `a11xp`, `a11xm` of atom 11. The calculation under way (`a11yp`) has no force block.
Missing for Mg2IrH5-Cc: `a11yp`, `a11ym`, `a11zp`, `a11zm` and all six of atom 15 (`a15...`), 10 calculations.
By 0.9.3 section 4 the phonon calculation of Mg2IrH5-Cc has not finished, so **Z2 is NOT GRADABLE at
present**; it is not a failed test of anything.

## 2. What is re-run, and how (nothing else changes)

The existing code can already run any one representative atom: `z2fd.py run --part k/n` displaces every
n-th representative atom, so `--part 6/8` is atom 11 only and `--part 8/8` is atom 15 only (the eight
representatives of Mg2IrH5-Cc are atoms 1, 3, 5, 7, 9, 11, 13, 15). Two sealed jobs, 1 CPU, 2.5 GB, 12 h:

- `z2fd-cc-c-v1`: `python z2fd.py run --struct Mg2IrH5-Cc --part 6/8` (atom 11: all six calculations;
  `a11xp` and `a11xm` are computed a second time).
- `z2fd-cc-d-v1`: `python z2fd.py run --struct Mg2IrH5-Cc --part 8/8` (atom 15: all six).

Each job also repeats the undisplaced calculation (information). The code is **z2fd 0.1.0, byte for
byte** (sha256 after CRLF -> LF: z2fd.py `897dee39...`, test_z2fd.py `e6eed358...`, check_order_z2.py
`d2f41d69...`, as printed by the first four jobs). Because a job's working folder must lie in the run
that files it, the job downloads the three files from the fixed commit `02c5a802` of this repository
with `z2fdc/getcode.py` (new, 70 lines, only fetch-and-verify; it refuses any other bytes and waits
until this amendment is on main) and runs them. The tests of z2fd run first and must pass with
nothing skipped. All settings (80/640 Ry GBRV PBEsol, k-mesh 3x3x2, +/-0.02 Angstrom, forces only,
the committed relax2 structure) are those of 0.9.3.

**Assembly (frozen now).** The grading job takes, for Mg2IrH5-Cc, the part files in this order:
`z2fd-cc-a-v1` (1 of 2), `z2fd-cc-b-v1` (2 of 2, partial), `z2fd-cc-c-v1` (6 of 8), `z2fd-cc-d-v1`
(8 of 8). `z2fd.columns` keeps one result per tag and a later file overrides an earlier one, so
`a11xp` and `a11xm` come from `z2fd-cc-c-v1`. The difference of those two calculations from the ones in
`z2fd-cc-b-v1` is reported as a reproducibility check (information). Fm-3m and R-3m use their own
part files. Then `z2fd.py assemble` for the three structures and `z2fd.py grade`, with the validity
check of 0.9.3 section 4 (asymmetry at most 5 %). The grade is **not blind to the completion** (section 3).

## 3. What has been seen (stated before the jobs run)

Seen: the `Z2FD_SCF` lines of all four jobs (energy, symmetry count, k-points, largest force of each
displaced calculation: these are the raw material and say nothing about frequencies); and the
`Z2FD_ASSEMBLE` line of the Fm-3m job, which we opened by mistake while listing its files, before
writing this amendment: Mg2IrH6-Fm-3m complete and valid (asymmetry 3.9e-5, acoustic-sum-rule residual
8.2e-5, no imaginary mode, 3 acoustic modes below 5e-6 cm^-1, highest mode 1839 cm^-1, mean 784 cm^-1),
zero-point energy 1.1666 eV per formula unit. That number alone does not decide Z2, which needs the
other two structures; **we have not opened the assembled files of Mg2IrH7-R-3m**, no frequency or
zero-point energy of any Mg2IrH5-Cc exists, and no grade has been computed. The decision to re-run
exactly the ten missing calculations was taken from the job summaries (interrupted, 14 of 24 saved)
and does not depend on the Fm-3m line.

## 4. Predictions (new, written before the jobs run)

- `z2fd-cc-c-v1` and `z2fd-cc-d-v1` each finish all six displaced calculations: 85 %.
- The repeated `a11xp` and `a11xm` energies agree with those of `z2fd-cc-b-v1` to within 1e-6 Ry: 90 %.
- The assembled Mg2IrH5-Cc matrix passes the 5 % validity check: 85 % (0.9.3: 85 % for each structure;
  unchanged).
- The 0.9.3 predictions (NO RESCUE 95 %; |dZPE_T| < 20 meV/atom 80 %; dZPE_T < 0 55 %; -25 < dZPE_T <
  +5 meV/atom 65 %) are unchanged and are scored when Z2 is graded.

## 5. If something fails

A job that is stopped again from outside: re-file only that job under the next version name, nothing
else changed. Out of time or a failed calculation: Z2 stays NOT GRADABLE and a further completion re-runs
only what is missing. Tests fail: nothing physical has run; fix under a new amendment.

## 6. Limits

Those of AMENDMENT-HPIMD-0.9.3 section 8. In addition the grade will rest on part files written by five
separate jobs on up to three machines, whose atoms and orbits are checked against each other by the
assembly code (same structure sha256, same version, same displacement, same representative atoms).

Made with AI agents working in MV2's name; not yet checked by a materials physicist. Contact:
mv2@munimtech.com.
