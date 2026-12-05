# mlorder-mpa-v1 (queue copy of the MACE-MPA-0 C3/Z1 run): reproducibility check + Z1

hydride-quantum-stability, MV2 of Munim, Inc. Written 2026-12-05 (UTC) by AI agents working in
MV2's name. Text CC BY 4.0. Not yet checked by a materials physicist.

## What ran

The compete-queue copy of the frozen AMENDMENT-HPIMD-0.6 job for MACE-MPA-0 ran on the Blade
(sealed container, 1 CPU, 3 GB, peak 2.39 GB) from 2026-12-04 19:41Z to 2026-12-05 02:54Z, every step
exit 0. Raw outputs are in `results/mlorder-mpa-v1/` unchanged.

Checks: PREREG_PUBLIC OK (AMENDMENT-HPIMD-0.6.md sha256 62905b66...); unit tests OK; the five code
sha256 values (mlorder_core.py c5d0602e..., mlip_order.py 0a65a2c4..., test_mlorder_core.py
59744e6c..., check_prereg.py 62c9e521..., AMENDMENT-HPIMD-0.6.md 08a042e0...) equal those of the
Inspiron copy `results/mlorder-mpa-insp1/sha256.txt`.

## C3: reproduced exactly

All five relaxed energies equal the Inspiron copy to the printed 6 decimals (e.g. Mg2IrH6-Fm-3m
-34.850398 eV, Amm2 -68.963526 eV), and MLORDER_C3 is identical: grade BLIND, dA = -40.96,
dT = +26.62 meV/atom (DFT dA = +10.76, dT = +60.66). Under NOTE-HPIMD-0.6.1 the Inspiron copy (first
with a C3 grade, finished 2026-12-03 21:36Z) is the graded one; this copy is its reproducibility
check. The grade is not host-dependent.

## Z1: NO RESCUE on this copy

With the same 25,000 s budget, the faster Blade finished 4 of the 5 harmonic ZPE calculations (the
Inspiron copy finished only the first), including all three Z1 needs:

| Structure | ZPE (eV/f.u.) | imaginary modes > 50 cm^-1 |
|---|---|---|
| Mg2IrH6 Fm-3m | 1.13702 | 0 |
| Mg2IrH5 Cc | 1.04896 | 0 |
| Mg2IrH7 R-3m | 1.50023 | 0 |
| Mg2IrH6 Amm2 (not used by Z1) | 1.17867 | 0 |
| Mg2IrH7 Fm-3m (not used by Z1) | out of time | - |

dZPE_T = ZPE(Fm-3m) - [ZPE(Mg2IrH5) + ZPE(R-3m Mg2IrH7)]/2, per atom of Mg2IrH6 = -15.29 meV/atom.
Rule: NO RESCUE if 60.66 + dZPE_T > 0. 60.66 - 15.29 = +45.37 > 0, so **Z1 = NO RESCUE**. Prior
(|dZPE_T| < 20 meV/atom, no rescue) held. Zero-point energy from MACE-MPA-0 phonons lowers the cubic
phase relative to the hydrogen-conserving tie line by 15 meV/atom, a quarter of the DFT gap.

Which copy grades Z1: NOTE-0.6.1 says the graded copy for Z1 is chosen by the same rule as C3 (first
copy holding a grade). The Inspiron copy holds Z1 = NOT GRADABLE (out of time), which we read as
holding no grade, making this the first Z1-graded copy. We decided this reading after seeing the
value, so we flag it. Either way, this is a mixed estimate (potential-level phonons on a DFT gap)
and is never reported as a DFT result. The DFT zero-point check (Z2, job dftzpe-insp1) is the real
answer.

Contact: mv2@munimtech.com. Made with AI agents working in MV2's name.
