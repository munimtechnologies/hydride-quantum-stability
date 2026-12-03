# AMENDMENT-HPIMD-0.6: can our potentials see the way Mg2IrH6 falls apart?

hydride-quantum-stability, MV2 of Munim, Inc. Written 2026-12-03 (UTC) by AI agents working in
MV2's name, BEFORE any job of this amendment has run and before any PIMD chain segment of
amendment 0.5 has returned. Licence: text CC BY 4.0, code Apache-2.0.

Nothing in PREREG-v0.1 or amendments 0.2-0.5 changes: no threshold, prediction, metric or run.
This amendment adds two controls (C1, C3), one information-only run (C2), one graded side
question (Z1) and a limits statement. Every number below is frozen as written.

## 1. Why

Our verdict on Mg2IrH6 comes from path-integral MD (PIMD) driven by two universal
machine-learning potentials, MatterSim v1 5M ("msim") and MACE-MPA-0 ("mpa"). The frozen gate
checks SENSITIVITY only: the same pipeline must reproduce the published quantum instability of
Li2AuH6 / Li2AgH6 (arXiv 2604.12367). Three things since then show that this is not enough.

1. **Universal potentials over-stabilise this compound.** Gadallah and Ismail
   (arXiv [2611.39233](https://arxiv.org/abs/2611.39233), 29 Nov 2026) rebuilt the Mg-Ir-H hull
   from 1342 entries and put cubic Mg2IrH6 about 85.5 meV/atom above it (89.75 on recomputing
   the decisive phases). The lowest decomposition is the hydrogen-conserving facet
   Mg2IrH5 + Mg2IrH7, not Mg2IrH5 + 1/2 H2. They report that three machine-learning potentials
   each place cubic Mg2IrH6 exactly on their own hull. A potential that does not see the
   lower-energy states cannot show the lattice moving toward them, so an INTACT PIMD verdict
   from such a potential is weak evidence.
2. **DFT knows a lower-energy local rearrangement.** Dolui et al. (PRL 132, 166001 (2024),
   arXiv [2310.07562](https://arxiv.org/abs/2310.07562)) found configurations below cubic
   Mg2IrH6 in which some IrH6 units break into IrH5 plus interstitial H; the lowest is an
   insulating Amm2 phase. Their supplement gives the PBEsol structures and enthalpies
   (Section XI, .res blocks), which we use as the reference below.
3. **The lab-made Rh sister lost hydrogen on release.** Wu et al. (arXiv 2608.15745, JACS 148,
   36854 (2026)) made Mg2RhH6 only above about 30 GPa; the sample recovered at 0.66 GPa
   refined as cubic Mg2RhH5. Picosecond PIMD cannot see slow hydrogen loss.

How the two published stability verdicts were made (read 2026-12-03): both are STATIC
PBEsol enthalpies with no zero-point energy in the hull. Dolui (CASTEP, PBE and PBEsol,
structure searches incl. Mg2IrH7) calls Mg2IrH6 metastable at 0 GPa. Sanna et al. (npj Comput.
Mater. 10, 44 (2024), arXiv 2310.06804; VASP PBEsol, Alexandria + prototype search + minima
hopping limited to at most 6 H per cell) put it on the hull; their search could not generate
Mg2IrH7. SSCHA was used in both papers only for phonons / Tc. Gadallah and Ismail note that
the zero-point term cancels for the H-conserving facet only in the hydrogen reference and
write that the residual was not computed.

## 2. Frozen DFT reference (Dolui et al. SM, PBEsol, residual pressures -0.08 to +0.08 GPa)

Enthalpy per formula unit Mg2IrHx from the TITL lines (eV): Fm-3m Mg2IrH6 -15487.9328;
Amm2 Mg2IrH6 -30976.0593 / 2; Cc Mg2IrH5 -30945.6212 / 2; R-3m Mg2IrH7 -15504.1469;
Fm-3m Mg2IrH7 -15503.3408. Per atom of Mg2IrH6 (9 atoms):

- dA = H(Fm-3m Mg2IrH6) - H(Amm2 Mg2IrH6) = **+10.76 meV/atom** (broken-cluster phase lower)
- dT = H(Fm-3m Mg2IrH6) - [H(Mg2IrH5) + H(R-3m Mg2IrH7)] / 2 = **+60.66 meV/atom**
  (cubic phase above the H-conserving tie line)

Because the residual pressures are not zero, treat these as +-5 meV/atom.

## 3. C3: energy-ordering control (filed now; jobs mlorder-msim-v1, mlorder-mpa-v1)

For each potential, separately, with the SAME model files as the PIMD runs (MatterSim
"MatterSim-v1.0.0-5M.pth"; MACE "mace-mpa-0-medium.model", evaluated in float64 here):
relax all five structures above (atoms and cell, scalar pressure 0, ASE BFGS on a
FrechetCellFilter, fmax 0.005 eV/A, at most 1500 steps), starting from the DFT coordinates.
Compute dA and dT from the relaxed energies exactly as in section 2.

Grading, per potential (frozen):
- **FAITHFUL**: dA >= +1.0 AND dT >= +1.0 meV/atom (both orderings right, beyond noise).
- **BLIND**: either is below +1.0 meV/atom.
- **NOT GRADABLE**: a relaxation of one of the four needed structures did not converge, or the
  job failed.

Consequence (frozen): for a BLIND potential, an INTACT Mg2IrH6 PIMD verdict from that
potential is reported as "intact under a potential that does not see the lower-energy states"
and does NOT count as evidence that Mg2IrH6 survives quantum nuclear motion. An UNSTABLE
verdict stays gradable (subject to C1). If BOTH potentials are BLIND, any Lane F article must
say so in the title or dek.

Predictions (frozen, our priors): at least one of the two potentials is BLIND on dT: 60 %.
dA wrong sign for at least one potential: 50 %. We report every relaxed energy, single-point
energies at the DFT geometries, and the Ir-H coordination of every Ir before and after
relaxation (H within 1.95 A).

## 4. Z1: does zero-point energy rescue cubic Mg2IrH6? (same jobs, graded)

Harmonic zero-point energy (ZPE) per formula unit from finite displacements (+-0.01 A) in a
2x2x2 supercell of each relaxed structure (equivalent to a 2x2x2 q-mesh), with the same
potential. dZPE_T = ZPE(Fm-3m Mg2IrH6) - [ZPE(Mg2IrH5) + ZPE(R-3m Mg2IrH7)] / 2, per atom.
Imaginary modes are counted and left out of the sum.

Prediction (frozen): |dZPE_T| < 20 meV/atom for both potentials, so dT_DFT + dZPE_T stays
above 0: zero-point energy does NOT rescue cubic Mg2IrH6 against the H-conserving facet.
Graded per potential: NO RESCUE if 60.66 + dZPE_T > 0; RESCUE otherwise; NOT GRADABLE if
any of the three structures has more than 3 imaginary modes beyond 50 cm^-1 or the step did
not finish. This uses potential-level phonons on a DFT energy gap, a mixed estimate; it is
reported as an estimate of the residual Gadallah and Ismail left open, never as a DFT result.

## 5. C1 and C2 (specified now, filed later as checkpointed chains per amendment 0.5)

C1 (specificity, graded): Fm-3m Mg2RhH6 (Mg2IrH6 template with Rh for Ir), cell relaxed with
the same potential at 40 GPa, then the same 16-bead PIMD protocol and intactness metric.
Prediction: INTACT over >= 500 fs. If C1 breaks apart, every "unstable" Mg2IrH6 verdict from
that potential becomes NOT GRADABLE. C2 (information only): the same cell relaxed at 0 GPa.

## 6. Limits (to appear in the README and in any article from this repository)

Path-integral dynamics over about a picosecond tests whether the lattice falls apart under
quantum zero-point motion. It cannot see slow hydrogen loss or reach phases that need
hydrogen to travel far. The Rh sister Mg2RhH6 was recovered as Mg2RhH5 after decompression
(Wu et al. 2026), and DFT puts cubic Mg2IrH6 tens of meV/atom above a hydrogen-conserving
tie line. An INTACT verdict for Mg2IrH6 is therefore necessary, not sufficient, for it to
survive at ambient pressure, and it means little from a potential that C3 grades BLIND.

Made with AI agents working in MV2's name; not yet checked by a materials physicist.
Contact: mv2@munimtech.com.
