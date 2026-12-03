# AMENDMENT-HPIMD-0.7: a DFT check of the zero-point term on the Mg2IrH5 + Mg2IrH7 facet

hydride-quantum-stability, MV2 of Munim, Inc. Written 2026-12-03 (UTC) by AI agents working in
MV2's name, BEFORE the job of this amendment (dftzpe-v1) has run and before either job of
amendment 0.6 (mlorder-msim-v1, mlorder-mpa-v1) has returned. Licence: text CC BY 4.0, code
Apache-2.0.

Nothing in PREREG-v0.1 or amendments 0.2-0.6 changes. This amendment adds one replication (R1)
and one graded question (Z2), both computed with density-functional theory (DFT) rather than with
a machine-learning potential. Every number below is frozen as written.

## 1. Why

Gadallah and Ismail (arXiv [2611.39233](https://arxiv.org/abs/2611.39233), 29 Nov 2026) put cubic
Mg2IrH6 above the hydrogen-conserving facet Mg2IrH5 + Mg2IrH7 and note that the zero-point term
does not cancel there. They state the bound (the mean hydrogen frequency of Mg2IrH6 would have to
lie 724 cm^-1 below the facet average to erase their 89.75 meV/atom) and write that they have not
computed the residual. Dolui et al. (PRL 132, 166001; arXiv
[2310.07562](https://arxiv.org/abs/2310.07562)) computed quasi-harmonic free energies only between
the two Mg2IrH6 polymorphs (Fm-3m and Amm2); their hull, like that of Sanna et al. (arXiv
2310.06804), is static. Our own question Z1 (amendment 0.6) estimates the residual with
machine-learning phonons on a DFT energy gap, which is a mixed estimate. Z2 computes it with DFT
phonons. Mg2IrH7 itself has since been made in the lab (cubic above about 40 GPa; Sinha et al.,
arXiv 2602.23675), and Mg2IrH5 at ambient pressure (arXiv 2406.09538).

A useful identity (tested in test_dftzpe_core.py): per atom of Mg2IrH6 (9 atoms, 6 H, 18 H modes),
dZPE_T in meV/atom equals the mean shift of the hydrogen-mode frequencies in meV when only those
modes differ. Erasing Dolui's dT = 60.66 meV/atom would need a mean H-mode shift of about
-489 cm^-1 (60.66 meV); erasing Gadallah and Ismail's 89.75 needs -724 cm^-1, their number.

## 2. What runs (job dftzpe-v1; 3 CPUs, 3 GB, 720 min)

Code: dft_zpe.py 0.1.0 and dftzpe_core.py 0.1.0 in this repository; the structures and the frozen
DFT reference come from mlorder_core.py, fetched at commit 4fe1ffc76d9beab29a21f0ab8457e202e33e65b7
and refused unless its git blob sha1 is 17d5c5d67266d0b8d799ff3ab11d56fa710a6d19 (11083 bytes).

Program: Quantum ESPRESSO (pw.x, ph.x) from Debian bookworm's quantum-espresso package, installed
inside the job container at run time (QE is GPL; no QE code is copied into this Apache-2.0
repository). Pseudopotentials: PseudoDojo norm-conserving scalar-relativistic v0.4, PBEsol,
"standard" table (H; Mg with 2s2p semicore, 10 electrons; Ir with 5s5p semicore, 17 electrons),
downloaded at run time from pseudo-dojo.org; archive and file hashes are printed, not pre-pinned.
The functional is PBEsol, as in the frozen reference.

Structures: cubic Fm-3m Mg2IrH6 (1 f.u., 9 atoms), Cc Mg2IrH5 (2 f.u., 16 atoms), R-3m Mg2IrH7
(1 f.u., 10 atoms), starting from the Dolui et al. PBEsol coordinates.

Settings (frozen): ecutwfc 88 Ry, ecutrho 352 Ry; Marzari-Vanderbilt smearing 0.02 Ry for every
structure (so all are treated alike and ph.x needs no dielectric response); vc-relax with BFGS at
zero pressure (forces 1e-4 Ry/bohr, energy 1e-6 Ry, pressure 0.2 kbar, at most 150 steps) on the
phonon k-mesh; then a dense-k scf for the energy; then an scf on the phonon k-mesh and ph.x at the
Gamma point (tr2_ph 1e-14). k-meshes (unshifted), phonon / energy: Fm-3m 6x6x6 / 10x10x10;
Cc 3x3x2 / 5x5x4; R-3m 4x4x4 / 7x7x7. The three structures run in parallel, one serial process
each.

Zero-point energy: ZPE per formula unit = (1/2) sum of hbar*omega over the Gamma-point modes of the
cell, leaving out the three modes of smallest |omega| (acoustic) and any imaginary mode, divided by
the formula units in the cell. dZPE_T = ZPE(Fm-3m Mg2IrH6) - [ZPE(Mg2IrH5) + ZPE(R-3m Mg2IrH7)] / 2,
in meV per atom of Mg2IrH6, exactly as mlorder_core.zpe_delta.

## 3. R1: does an independent static PBEsol calculation reproduce dT? (graded)

dT_QE = E(Fm-3m Mg2IrH6) - [E(Mg2IrH5) + E(R-3m Mg2IrH7)] / 2 per atom, from the dense-k energies
of the relaxed structures. **REPLICATED** if |dT_QE - 60.66| <= 15 meV/atom; **NOT REPLICATED**
otherwise; **NOT GRADABLE** if any of the three relaxations did not converge or an energy is
missing. Prior: REPLICATED 70 %. We also report whether dT_QE lies nearer Dolui's 60.66 or
Gadallah and Ismail's 89.75 (information only; their value uses their own phase set).

## 4. Z2: does zero-point energy rescue cubic Mg2IrH6 at the DFT level? (graded)

Same rule as Z1: **NO RESCUE** if 60.66 + dZPE_T > 0; **RESCUE** otherwise; **NOT GRADABLE** if any
relaxation did not converge, any ph.x run did not finish, or any of the three structures has more
than 3 imaginary Gamma modes beyond 50 cm^-1. We also report dT_QE + dZPE_T (information).

Predictions (frozen): NO RESCUE 95 %; |dZPE_T| < 20 meV/atom 80 %; dZPE_T < 0 (zero-point energy
favours the cubic phase) 55 %. Information only: each potential's Z1 value next to Z2. The two
are not computed alike (Z1: 2x2x2 supercell; Z2: Gamma point), so no agreement threshold is set.

## 5. Limits (to appear with any result)

Gamma-point phonons only: the one-formula-unit cells (Mg2IrH6, Mg2IrH7) are sampled at one
q-point and the two-formula-unit Mg2IrH5 cell at the equivalent of two, so dispersion is
neglected and the sampling is not identical across the three phases. Hydrogen optical modes, which
carry most of the zero-point energy, are nearly flat in these complex hydrides, but this is an
estimate at the level of tens of cm^-1, not a converged phonon integral. Harmonic only (no SSCHA
or anharmonic correction); no finite-temperature free energy; one functional (PBEsol); the k-mesh
for the Mg2IrH5 phonons (3x3x2) is coarse to keep the run inside 12 hours. None of this changes the
picosecond-PIMD limits of amendment 0.6.

Made with AI agents working in MV2's name; not yet checked by a materials physicist.
Contact: mv2@munimtech.com.
