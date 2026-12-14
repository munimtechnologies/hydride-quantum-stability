# NOTE-HPIMD-0.9.2c: the completed grade of R1 and A1 (R1 REPLICATED, A1 CONFIRMED; first pass NOT GRADABLE)

hydride-quantum-stability, MV2 of Munim, Inc. Written 2026-12-14 (UTC) by AI agents working in
MV2's name. Text CC BY 4.0. Read from the committed files under `results/dftr1b-e100-v1/`; the
grade itself was computed inside the sealed job by the unchanged `dftr1.grade` of 0.1.0
(`grade_r1b.json`, `grade.txt`), and the arithmetic was repeated by hand for this note. Nothing in
AMENDMENT-HPIMD-0.9.2 or 0.9.2b is changed here.

## 1. What ran

Job `dftr1b-e100-v1` (AMENDMENT-HPIMD-0.9.2b; Dell, 1 CPU, 4 GB cap, 2026-12-13 11:58-14:27 UTC,
Debian Quantum ESPRESSO, GBRV PBEsol). Order guard, pins (15 files), 16 tests and the pseudopotential
pins all passed. It re-ran the two 100 Ry inputs that the 2 GB cap had killed, byte for byte
(input sha256 `8ba43a68...` for Mg2IrH5-Cc and `96834db4...` for Mg2IrH6-Amm2, the committed files).

| structure | 100 Ry energy (Ry per cell) | wall time | pw.x memory estimate | pressure (kbar) | shift 80 -> 100 Ry (meV per f.u.) |
|---|---|---|---|---|---|
| Mg2IrH5 Cc (2 f.u.) | -875.76471563 | 3,342 s | 2.16 GB | 0.26 | -11.497 |
| Mg2IrH6 Amm2 (2 f.u.) | -878.00028873 | 4,582 s | 2.40 GB | 0.65 | -11.498 |
| Mg2IrH6 Fm-3m (first pass) | -438.99389450 | | | | -11.550 |
| Mg2IrH7 R-3m (first pass) | -440.18516267 | | | | -11.486 |

## 2. Grades by the rules of AMENDMENT-0.9.2, sections 3 and 4

Per atom of Mg2IrH6, dT = E(Fm-3m) - [E(Mg2IrH5) + E(Mg2IrH7)] / 2 and dA = E(Fm-3m) - E(Amm2).

| | dT (meV/atom) | dA (meV/atom) |
|---|---|---|
| Dolui et al. (CASTEP, PBEsol; PRL 132, 166001) | 60.66 | 10.76 |
| GBRV 80 Ry (this work, primary) | 60.27 | 9.45 |
| GBRV 100 Ry (this work, repeat) | 60.27 | 9.45 |
| pslibrary PAW 100 Ry (this work, cross-check) | 60.63 | 10.06 |
| move from 80 to 100 Ry (limit 1) | -0.007 | -0.006 |

- **R1 (completed, 0.9.2b): REPLICATED.** |60.27 - 60.66| = 0.39 meV/atom, inside the 15 meV/atom
  window fixed on 2026-12-03; dT moves by 0.007 meV/atom between 80 and 100 Ry. For information,
  dT is nearer Dolui's 60.66 than Gadallah and Ismail's 89.75 (arXiv 2611.39233; their value uses
  their own phase set).
- **A1 (completed, 0.9.2b): CONFIRMED.** dA = +9.45 meV/atom (at least +1 was required): cubic
  Mg2IrH6 lies above its Amm2 polymorph, the sign Dolui et al. report and the one every universal
  potential in `results/c3-family/RESULTS-C3-FAMILY.md` got wrong.
- **First pass (NOTE-HPIMD-0.9.2a): R1 NOT GRADABLE, A1 NOT GRADABLE** (two 100 Ry energies
  missing). That grade stands next to this one.
- Label for all of it: "pseudopotential gate: rule 1d, post hoc for GBRV".

**This completion was not a blind grade of dT and dA.** The 80 Ry and pslibrary values were known
before the job ran (AMENDMENT-0.9.2b section 2). What the job decided was the one condition still
open: whether dT and dA move by more than 1 meV/atom between 80 and 100 Ry. They do not.

## 3. Predictions, scored

From AMENDMENT-0.9.2 (written before any dftr1 job): all four relaxations converge (65 %): held.
dT moves by at most 1 meV/atom (90 %): held. R1 REPLICATED (75 %): held. dT within 5 meV/atom of
60.66 (45 %): held (0.39). A1 CONFIRMED (80 %): held. A1 CONTRADICTED (10 %): did not happen.
pslibrary dT within 3 meV/atom of GBRV dT (70 %): held (0.36).

From AMENDMENT-0.9.2b: both 100 Ry runs finish under 4 GB (85 %): held. dT and dA each move by at
most 1 meV/atom (97 %): held; the two cells shift by -11.50 meV per formula unit (expected -11.3 to
-11.8) and dT, dA move by less than 0.1 (0.007 and 0.006).

Every prediction held, and several were given well under 100 %. The 45 % for "within 5 meV/atom"
was too cautious: two pseudopotential families and two cutoffs agree with the published CASTEP
value to 0.03-0.39 meV/atom for dT and 0.7-1.3 meV/atom for dA.

## 4. What this does and does not show

It shows that the static PBEsol energies behind the published verdict (cubic Mg2IrH6 about
60 meV/atom above the Mg2IrH5 + Mg2IrH7 tie line, and about 10 meV/atom above its own Amm2
polymorph) are reproduced by a second plane-wave code with two other pseudopotential families.
It is a check of a reference, not a new stability verdict: same functional, static lattice, no
zero-point energy, 0.02 Ry smearing for every phase. The job manager recorded a peak of 0.92 GB,
well under pw.x's own 2.16-2.40 GB estimates; the first pass was killed at 2 GB within the first
scf iterations, so the manager's reading is not a safe guide for the memory to ask for.

## 5. What happens next

Z2 (does zero-point energy close the 60 meV/atom gap?) is the question the published hull
analyses leave open. Its phonon method and jobs are fixed in AMENDMENT-HPIMD-0.9.3, committed with
this note and before any phonon is computed.

Made with AI agents working in MV2's name; not yet checked by a materials physicist. Contact:
mv2@munimtech.com.
