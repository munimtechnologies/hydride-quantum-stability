# AMENDMENT-HPIMD-0.9.2b: completing R1 and A1 after a memory failure (dftr1b 0.1.0)

hydride-quantum-stability, MV2 of Munim, Inc. Written 2026-12-11 (UTC) by AI agents working in
MV2's name, **after** the four dftr1 jobs of AMENDMENT-HPIMD-0.9.2 returned and **before** the job
described here runs. Text CC BY 4.0, code Apache-2.0. No rule, threshold, structure, input or
setting of AMENDMENT-0.9.2 changes.

## 1. Where things stand

NOTE-HPIMD-0.9.2a grades the first pass: **R1 NOT GRADABLE, A1 NOT GRADABLE**, because the 100 Ry
GBRV repeat of the two 16-18 atom cells (Mg2IrH5-Cc, Mg2IrH6-Amm2) was killed by the 2 GB memory
cap of our own job files (pw.x estimated > 2.16 GB and > 2.40 GB). Everything else finished: all
four relaxations converged, all four 80 Ry energies and all four pslibrary cross-check energies
exist, and the 100 Ry repeat exists for Fm-3m and R-3m. Those first-pass grades stand as written.

## 2. What we have already seen, and what we have not

Seen (NOTE-0.9.2a section 4): dT = 60.27 and dA = 9.45 meV/atom at 80 Ry (Dolui et al.: 60.66 and
10.76); 60.63 and 10.06 with pslibrary PAW at 100 Ry. So if the completed check is gradable, the
words REPLICATED and CONFIRMED follow from numbers we already know. **This completion is therefore
not a blind grade of dT and dA.** Not seen: the 100 Ry GBRV energies of the two cells, and so
whether dT and dA move by more than 1 meV/atom between 80 and 100 Ry, which is the one condition
of AMENDMENT-0.9.2 still undecided.

## 3. What runs (one sealed job, `dftr1b-e100-v1`, 1 CPU, 4 GB)

Code: `dftr1b/dftr1b.py` 0.1.0 (tests `dftr1b/test_dftr1b.py`; order guard
`dftr1b/check_order_r1b.py`).

1. Order guard: this amendment, NOTE-0.9.2a, the shipped code and the first-pass result files must
   be on main first.
2. Fetch and refuse unless: `dftr1/dftr1.py` is the file of commit `09c1809f` (sha256
   `389ffcd4...`, as printed by the order guard of all four first-pass jobs); the four
   `r1_*.json` on main carry exactly the energies of NOTE-0.9.2a; for each of the two cells the
   committed 80 Ry output ends in the frozen energy and the committed 100 Ry input (the one the
   killed run wrote) equals the committed 80 Ry input with only `prefix`, `ecutwfc` (80 -> 100) and
   `ecutrho` (640 -> 800) changed.
3. GBRV pseudopotentials with the sha256 pins of dftr1 0.1.0 (its own `prep`).
4. Run pw.x on the two killed 100 Ry inputs, **byte for byte** (same relax2 structure, 5x5x4 and
   5x7x7 k-meshes, smearing, thresholds), each with a 4 h limit. Only the container's memory cap
   differs (4 GB instead of 2 GB).
5. Grade with the unchanged `dftr1.grade` of 0.1.0 on the four first-pass documents, with the two
   missing 100 Ry energies filled in from step 4. Output `grade_r1b.json`.

## 4. Grades

The rules are sections 3 and 4 of AMENDMENT-0.9.2, word for word: NOT GRADABLE if an energy is
still missing or dT (dA) moves by more than 1 meV/atom between 80 and 100 Ry; otherwise R1 is
REPLICATED if |dT - 60.66| <= 15 meV/atom at 80 Ry, else NOT REPLICATED; A1 is CONFIRMED if
dA >= +1 meV/atom at 80 Ry, CONTRADICTED if dA <= -1, TIE in between. The results are reported as
"R1 (completed, 0.9.2b)" and "A1 (completed, 0.9.2b)", always next to the first-pass NOT GRADABLE
and with the label "pseudopotential gate: rule 1d, post hoc for GBRV".

## 5. Predictions (written before the job runs)

- Both 100 Ry runs finish and converge under 4 GB: 85 %.
- If they do, dT and dA each move by at most 1 meV/atom: 97 % (the two finished structures shift by
  -11.55 and -11.49 meV per formula unit from 80 to 100 Ry; the shift comes from the Mg and Ir
  pseudopotentials, which every phase holds in the same number per formula unit; we expect the two
  cells to shift by -11.3 to -11.8 meV per formula unit and dT, dA to move by less than 0.1).

## 6. If it fails again

Killed for memory again: stays NOT GRADABLE; the same job is re-filed with 6 GB and nothing else
changed. Not converged or out of time: stays NOT GRADABLE, and a new amendment is written before
any further run. A move of more than 1 meV/atom is a result, not a failure: R1 or A1 is then
NOT GRADABLE for good under the GBRV 80 Ry rule, and we say so.

## 7. Limits

As in AMENDMENT-0.9.2 section 8, plus: the completion is made knowing the 80 Ry and pslibrary
values. Made with AI agents working in MV2's name; not yet checked by a materials physicist.
Contact: mv2@munimtech.com.
