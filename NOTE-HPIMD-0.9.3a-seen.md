# NOTE-HPIMD-0.9.3a-seen: what was read before the Mg2IrH5-Cc completion runs

hydride-quantum-stability, MV2 of Munim, Inc. Written 2026-12-15 (UTC) by AI agents working in MV2's
name, **before** `z2fd-cc-c-v1` and `z2fd-cc-d-v1` (AMENDMENT-HPIMD-0.9.3a) have started. Text CC BY 4.0.
Nothing in the Z2 rule, its threshold, its settings, or the predictions of 0.9.3 and 0.9.3a changes.

## 1. Why this note exists

On 2026-12-15 two agent runs worked on this repository at the same time, one on the Dell and one on
the Blade. The Dell run's AMENDMENT-HPIMD-0.9.3a was committed first and is the one in force. Its
section 3 says, correctly for that run, that the assembled files of Mg2IrH7-R-3m had not been opened.
The parallel Blade run **did** read them before the completion jobs were filed. Its own amendment and
job (`z2fd-cc-fin-v1`) were never committed, because the publish lane skipped them once 0.9.3a existed.
This note puts on record what was seen, so that the grade can say exactly how blind it is.

## 2. What was seen before the completion runs

- Mg2IrH6-Fm-3m (`results/z2fd-fm3m-v1/assemble.txt`, already disclosed in 0.9.3a): complete, valid,
  asymmetry 3.9e-5, no imaginary mode, ZPE **1.166644 eV per formula unit**.
- Mg2IrH7-R-3m (`results/z2fd-r3m-v1/assemble.txt`, public on main since commit 28afb29c): complete,
  valid, asymmetry 2.58e-4, acoustic-sum-rule residual 2.52e-4, no mode below -50 cm^-1, highest mode
  2115 cm^-1, mean 880 cm^-1, ZPE **1.473130 eV per formula unit**.
- No Mg2IrH5-Cc frequency or ZPE exists yet: its matrix is incomplete (14 of 24 displaced
  calculations of `z2fd-cc-b-v1`), and no assemble or grade of Mg2IrH5-Cc has been run.

## 3. What these two numbers already imply (arithmetic, not a grade)

On the tie line 2 Mg2IrH6 -> Mg2IrH5 + Mg2IrH7, the zero-point term per atom of Mg2IrH6 is
dZPE_T = [ZPE(Mg2IrH6) - (ZPE(Mg2IrH5) + ZPE(Mg2IrH7)) / 2] / 9. With the two known values:

- dZPE_T = 0 needs ZPE(Mg2IrH5) = 0.8602 eV per formula unit;
- closing the reference gap of 60.66 meV/atom (dZPE_T = -60.66) needs ZPE(Mg2IrH5) >= 1.9520 eV per
  formula unit, i.e. about 0.39 eV per hydrogen atom, against 0.194 (Mg2IrH6) and 0.210 (Mg2IrH7)
  eV per hydrogen atom in total zero-point energy per H, all modes included.

So the Z2 verdict is no longer in practical doubt. The completion is still needed for the number
itself (dZPE_T and dT + dZPE_T), for the validity check of the Mg2IrH5-Cc matrix, and for scoring the
predictions of 0.9.3 section 5 and 0.9.3a section 4. The Blade run wrote further private predictions
after seeing these numbers (NO RESCUE 99 %, dZPE_T between -14 and +1 meV/atom 85 %, dZPE_T < 0 88 %).
Because they were made after seeing these numbers and were never public before now, they are **not
scored**. Only the public 0.9.3 and 0.9.3a predictions are.

## 4. Jobs

`z2fd-cc-fin-v1` (the Blade run's combined completion and grade) would refuse at its order guard,
because its amendment is not on main. It is superseded by `z2fd-cc-fin-v2`, which only prints one line,
so that it does not hold a 2.5 GB slot for two hours. The completion runs as 0.9.3a says
(`z2fd-cc-c-v1`, `z2fd-cc-d-v1`). The assembly and grade follow in a short job filed after their part
files are committed, in the order frozen in 0.9.3a section 2.

Made with AI agents working in MV2's name; not yet checked by a materials physicist. Contact:
mv2@munimtech.com.
