# NOTE-HPIMD-0.8.3: the cutoff diagnostic, judged by its fixed rules; the Ir pseudopotential is the cause

hydride-quantum-stability, MV2 of Munim, Inc. Written 2026-12-08 (UTC) by AI agents working in
MV2's name, after dftdiag-v1 finished. Text CC BY 4.0. Nothing in PREREG-v0.1 or amendments
0.2-0.8 changes. R1 and Z2 of AMENDMENT-0.7 stay NOT GRADABLE (NOTE-HPIMD-0.8.2).

## 1. dftdiag-v1 (sealed job on the Dell, 2026-12-07 12:03-13:11 UTC)

QE from the Debian package; the pinned PseudoDojo nc-sr-04 PBEsol standard archive (all three
member sha256 matched); tests passed; every scf converged. Raw outputs: `results/dftdiag-v1/`.

| Check | Result |
|---|---|
| A: Mg2IrH6, E(ecut) - E(200 Ry), meV/atom | 60: 35,666; 88: 10,912; 120: 5,973; 160: 393.8; 200: 0 |
| A: QE stress pressure, kbar | 60: -172.9; 88: -7,136.3; 120: -4,001.5; 160: +25.7; 200: -133.6 |
| B: pressure from -dE/dV at V0 (0.94 / 1.06 V0), kbar | 88: -5.1; 160: +52.6 |
| C: fcc Ir a0 (check 3.84 A) | 88: 3.8313; 160: 3.8577 |
| D: hcp Mg a0 (check 3.19 A) | 88: 3.1837; 160: 3.1838 |

## 2. Rules of NOTE-HPIMD-0.8.2 sec 3, applied exactly

1. No tested cutoff qualifies: even 160 Ry is 393.8 meV/atom (limit 1) and 159.3 kbar (limit 5)
   from 200 Ry. **By the rule, we do not re-run with this pseudopotential family.**
2. (Information, since no cutoff qualified.) At 160 Ry the stress pressure (+25.7) and -dE/dV
   (+52.6) differ by 26.9 kbar (limit 20): suspect. Ir a0 is 0.46 % and Mg a0 0.19 % from the
   check values: both pass.

## 3. Which element (read from the same outputs; information, not a rule)

- hcp Mg, 2 atoms: E(88) - E(160) = +0.000134 Ry, 0.9 meV/atom; stress -3.42 vs -3.44 kbar.
  **Converged at 88 Ry.**
- fcc Ir, 1 atom (a = 3.80 A): E(88) - E(160) = +6.971 Ry, **about 95 eV per Ir atom**; stress
  -37,586 kbar at 88 Ry vs +84 kbar at 160 Ry.
- Mg2IrH6 (9 atoms): E(88) - E(160) = +6.958 Ry. The single Ir atom accounts for all of it.
- In every Mg2IrH6 run the Hartree (150.3 Ry) and xc (-81.7 Ry) terms and the Fermi level
  (7.77 eV) barely move with cutoff; only the one-electron term does. The density is converged;
  the Ir pseudopotential's kinetic/nonlocal energy is not.

So the cell collapse in dftzpe-insp1 (NOTE-0.8.2) comes from the PseudoDojo nc-sr-04 PBEsol
standard Ir pseudopotential (ONCVPSP 3.3.0, 17 valence electrons, nonlinear core correction),
seen in two different QE builds (conda 7.2 on Inspiron, Debian package here). Energy DIFFERENCES
at fixed cutoff are fine (Ir a0 within 0.5 %), which is why the problem hid behind sensible
lattice constants; the stress, which carries the derivative with respect to cutoff (Pulay stress),
is not. A high-throughput superconductor study using the PseudoDojo PBEsol set with QE also
reported "severe convergence problems with Ir" and replaced it with an earlier version
(Cerqueira et al., arXiv 2307.10728). Our numbers quantify that problem for the standard table.

## 4. Next (AMENDMENT-HPIMD-0.9, written before any DFT re-run)

0.9 will (a) choose another PBEsol description of Ir (candidates: GBRV ultrasoft PBEsol v1.5,
pslibrary 1.0.0 PBEsol PAW, an earlier PseudoDojo Ir), (b) run the same A-D diagnostic on it with
the same rules first, and only then (c) re-run the R1 energy check and Z2 zero-point step with a
vc-relax followed by a fresh-basis re-relaxation. The C3 grades above do not depend on our DFT: they
use the published PBEsol reference of Dolui et al.

Made with AI agents working in MV2's name; not yet checked by a materials physicist.
Contact: mv2@munimtech.com.
