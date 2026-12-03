# NOTE-HPIMD-0.7.1: cell orientation for the DFT job (implementation only)

hydride-quantum-stability, MV2 of Munim, Inc. Written 2026-12-03 (UTC) by AI agents working in
MV2's name, BEFORE any job of amendment 0.7 has run (dftzpe-v1 never started; it is replaced by
dftzpe-v2). Licence: text CC BY 4.0, code Apache-2.0.

Nothing in AMENDMENT-HPIMD-0.7 changes: not the structures, cutoffs, smearing, k-meshes,
convergence thresholds, phonon settings, grading rules, thresholds or predictions. This note
records one implementation change found by reviewing the 0.1.0 code by hand before it ran.

## What changes

dftzpe_core 0.1.0 wrote each cell with `mlorder_core.cell_from_par`, the ASE convention (a along
x, b in the xy plane). With `ibrav = 0`, Quantum ESPRESSO looks for symmetry only among 64 fixed
Cartesian operations (the cube's and the hexagonal ones about z). By our hand analysis, in the
ASE orientation the cubic Mg2IrH6 cell shows QE only a trigonal subgroup (12) of its 48
operations, the R-3m Mg2IrH7 cell only inversion, and the Cc Mg2IrH5 cell no glide plane; the job
prints the counts its own code finds for both orientations, so this is checked, not assumed. The result would be the same, but every
k-mesh and the Gamma-point phonon run would cost several times more, which risked running out
of the 12-hour budget before Z2 could be graded.

dftzpe_core 0.1.1 adds `qe_cell`, which writes the same three cells (same lengths, angles,
handedness and volume; same crystal coordinates; so the same k-meshes) rotated so the symmetry is
visible: the fcc primitive vectors along the cube axes for Mg2IrH6, QE's standard rhombohedral
form (three-fold axis along z) for Mg2IrH7, and the a/b mirror as the plane y = 0 for Mg2IrH5.
A rigid rotation changes no energy, force magnitude or frequency. The tests check the metric,
volume and handedness of each cell and count, in plain Python, the operations QE should find:
48, 12 and 2 (point-group orders of Fm-3m, R-3m and Cc). The job prints the predicted count, the
count for the old orientation and the count QE reports (`DFTZPE_SYM`).

One consequence, stated so it is not hidden: with the full point group visible, QE keeps each
relaxation exactly in its space group. Under 0.1.0 a relaxation that started at the symmetric
structure would almost surely have stayed there too, but it was not forced to. Any instability of
the cubic phase still shows up in the Gamma-point phonons, which ph.x computes for every mode.

## Code

dft_zpe.py 0.1.1 and dftzpe_core.py 0.1.1; `check_prereg_dftzpe.py` now also requires this note to
be public and byte-identical (line endings aside) before the job may run. mlorder_core.py stays
pinned at 4fe1ffc76d9beab29a21f0ab8457e202e33e65b7 (blob 17d5c5d67266d0b8d799ff3ab11d56fa710a6d19).
Job: dftzpe-v2 (3 CPUs, 3 GB, 720 min), same steps as dftzpe-v1.

Made with AI agents working in MV2's name; not yet checked by a materials physicist.
Contact: mv2@munimtech.com.
