# AMENDMENT-HPIMD-0.8: control C3 for three more universal potentials (C3b)

hydride-quantum-stability, MV2 of Munim, Inc. Written 2026-12-05 (UTC) by AI agents working in
MV2's name, AFTER control C3 of amendment 0.6 was graded for MACE-MPA-0 and MatterSim (both
BLIND, `results/mlorder-grade/RESULTS-C3-Z1.md`) and BEFORE any job of this amendment exists.
Licence: text CC BY 4.0, code Apache-2.0.

Nothing in PREREG-v0.1 or amendments 0.2-0.7 changes.

## 1. Question

Is the blindness found in C3 a property of two potentials, or of the universal potentials
people use to screen hydride superconductors? Both MACE-MPA-0 and MatterSim put the
broken-cluster Amm2 phase of Mg2IrH6 (Dolui et al., arXiv 2310.07562) 41-68 meV/atom above the
cubic phase, where PBEsol DFT puts it 10.76 meV/atom below. C3b runs the identical C3 test on
three more widely used, openly licensed universal potentials from other groups and
architectures.

## 2. Potentials (exact choices, frozen)

| Key | Model | Package (licence) | Precision |
|---|---|---|---|
| `chgnet-0.3.0` | CHGNet 0.3.0 (MPtrj) | `chgnet` (BSD-3) | package default (float32) |
| `mace-mp-0b3` | MACE-MP-0b3 medium (MPtrj) | `mace-torch` (MIT); model from the ACEsuit `mace_mp_0b3` release | float64, as MACE in 0.6 |
| `orb-v3-cons-inf-mpa` | ORB v3, conservative, infinite neighbours, MPtrj + Alexandria | `orb-models` (Apache-2.0) | float64 if the package accepts it, else its default; the one used is printed |

Not used: potentials under GPL or non-commercial / custom licences (e.g. SevenNet, MACE-OMAT,
UMA/eSEN), by this repository's standing rule.

## 3. Method (identical to C3; code reused, not rewritten)

`mlip_c3b.py` 0.1.0 imports the frozen `mlip_order.py` 0.1.0 and `mlorder_core.py` 0.1.0 from
commit 86e7132e08560b119ab5a9f038c0720efa2df5cc (each checked by git blob sha1 and size before
use, `pin_c3b.py`) and uses their functions unchanged: the five Dolui et al. PBEsol structures,
single points at the DFT geometries (information), full relaxation of atoms and cell at zero
pressure (ASE BFGS on a FrechetCellFilter, fmax 0.005 eV/A, at most 1500 steps, maxstep 0.1),
Ir-H coordination before and after, dA / dT / d7 from relaxed energies, and `grade_c3`.
The ONLY new code loads the three calculators. There is NO zero-point step (Z1 is not part of
C3b). One sealed CPU job per potential, one thread.

## 4. Grading (frozen; the same rule as C3)

Per potential: **FAITHFUL** iff dA >= +1.0 AND dT >= +1.0 meV/atom; **BLIND** if either is below
+1.0; **NOT GRADABLE** if a needed relaxation did not converge or the job failed. A job that
fails before computing any energy (install, import, download, API) is not graded; it is re-filed
once under a new version with the fix written down first, and the fix may change only how the
calculator is loaded.

Family statement (graded once all three have a grade): with the two C3 potentials, report k of
n gradable universal potentials BLIND. "Universal potentials blind to the Amm2 rearrangement"
may be written only if every gradable potential (n >= 4) is BLIND AND every BLIND one has dA <
-1.0 (the wrong sign, not just inside the margin).

## 5. Our priors (frozen)

- CHGNet 0.3.0 BLIND: 85 %. MACE-MP-0b3 BLIND: 85 %. ORB v3 BLIND: 75 %.
- dA wrong sign (< -1.0) for all gradable C3b potentials: 60 %.
- At least one C3b potential FAITHFUL: 35 %.
- dT >= +1.0 for every gradable C3b potential: 75 %.

## 6. Where it runs

The shared sealed CPU queue (jobs `c3b-chgnet-v1`, `c3b-mp0b3-v1`, `c3b-orb-v1`; image
python:3.12; torch, torchvision and torchaudio together from the CPU wheel index). Each job
first refuses to run unless this amendment and the new files (`mlip_c3b.py`,
`check_prereg_c3b.py`, `pin_c3b.py`, `test_mlip_c3b.py`) on `main` equal the shipped copies.

## 7. Limits (for any write-up)

The potentials are fitted to PBE(+U) data and the reference is PBEsol; part of any gap may come
from the functional. Relaxations start from the DFT structures, so this tests the ordering of
known states, not whether a potential would find them. One run per potential. A BLIND grade says
a potential cannot be trusted on this compound's decomposition; it says nothing about its
accuracy elsewhere.

Made with AI agents working in MV2's name; not yet checked by a materials physicist.
Contact: mv2@munimtech.com.
