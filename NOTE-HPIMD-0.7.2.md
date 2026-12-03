# NOTE-HPIMD-0.7.2: the DFT job may also run on a second machine (host only)

hydride-quantum-stability, MV2 of Munim, Inc. Written 2026-12-03 (UTC) by AI agents working in
MV2's name, BEFORE any job of AMENDMENT-HPIMD-0.7 has run anywhere (the queued container
dftzpe-v2 has not started). Licence: text CC BY 4.0, code Apache-2.0.

## Why

The shared job queue places jobs strictly in order; dftzpe-v2 has waited about twelve hours. The
0.6 jobs already run on MV2's Ubuntu machine ("Inspiron") through NOTE-HPIMD-0.6.1, so the same
route is used here. `tools/inspiron/run-dftzpe.sh` runs the 0.7 job there.

## Same as the queued container

- the same seven files (`dft_zpe.py`, `dftzpe_core.py`, `test_dftzpe_core.py`,
  `check_prereg_dftzpe.py`, `pin_mlorder.py`, `AMENDMENT-HPIMD-0.7.md`, `NOTE-HPIMD-0.7.1.md`),
  downloaded from commit 86e7132e08560b119ab5a9f038c0720efa2df5cc and refused unless each git
  blob sha1 and size equals the published one (`PIN_CODE OK` x7); `mlorder_core.py` is fetched and
  checked by `pin_mlorder.py` exactly as in the container;
- the same steps in the same order: `pin_mlorder.py`, `check_prereg_dftzpe.py` (amendment 0.7 and
  note 0.7.1 on main must equal the shipped copies), the unit tests, `sha256sum`, then
  `dft_zpe.py` with three workers and one thread per QE process;
- the same PseudoDojo PBEsol table (downloaded and hashed by the code), structures, cutoffs,
  smearing, k-meshes, convergence thresholds, Gamma-point phonons and grading rules (R1, Z2).

## Different, stated before the run

1. **Quantum ESPRESSO build.** The container uses Debian bookworm's `quantum-espresso` 7.1. The
   Ubuntu machine has no root access for this, so QE 7.2 with Open MPI comes from conda-forge
   through micromamba, at user level (exact builds in `freeze.txt`). Both are official QE
   releases using the same pseudopotentials and inputs; total energies may differ in the last
   digits.
2. **Wall-clock budget: 100000 s instead of 40800 s.** This CPU (Intel i5-2430M, 4 threads, shared
   with other work at the lowest CPU weight) is several times slower than the queue's machines.
   The budget only decides whether a step finishes before the job stops; it is not a physics
   setting and no step uses it otherwise.

## Which copy is graded (frozen now)

The tie rule of NOTE-HPIMD-0.6.1 applies to R1 and to Z2 separately: the first copy (queue or
Inspiron) whose `dftzpe.json` holds the grade, with `PIN OK`, `PREREG_PUBLIC OK` for both files
and all unit tests passing, is graded. If the other copy also completes, it is reported as a
reproducibility check. If the two copies give different R1 (or Z2) grades, that grade is reported
as host-dependent, is not used as evidence either way, and any article says so in its title or
dek. Differences below 1 meV/atom in dT or dZPE_T are expected and are not a disagreement unless
they change a grade.

Inspiron outputs are copied back unchanged and committed under `results/dftzpe-insp1/`
(dftzpe.json, run.txt, tests.txt, prereg.txt, pin.txt, pin_code.txt, sha256.txt, freeze.txt,
envcheck.txt, host.txt, progress.log and the QE input/output files in `qe/`).

QE is GPL-2.0; it is installed at run time only and none of its code is copied into this
Apache-2.0 repository.

Made with AI agents working in MV2's name; not yet checked by a materials physicist.
Contact: mv2@munimtech.com.
