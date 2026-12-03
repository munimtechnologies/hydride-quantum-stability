# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Munim, Inc. (MV2). Made with AI agents working in MV2's name.
"""dftzpe_core 0.1.1 -- standard-library part of R1 and Z2 (AMENDMENT-HPIMD-0.7).

Builds Quantum ESPRESSO (pw.x / ph.x) inputs for the three Mg-Ir-H structures that define the
hydrogen-conserving facet (cubic Mg2IrH6 against Mg2IrH5 + Mg2IrH7), parses their outputs, turns
Gamma-point phonon frequencies into zero-point energies and applies the frozen grading rules.
The structures and the frozen DFT reference come from mlorder_core (pinned by git blob sha1 in
pin_mlorder.py). No numpy, so the tests run anywhere.

0.1.1 (NOTE-HPIMD-0.7.1): the cells are written in an orientation in which Quantum ESPRESSO's
symmetry finder (which, for ibrav = 0, only tries rotations about fixed Cartesian axes) can see
each crystal's point group. Same lengths, angles, handedness, crystal coordinates and k-meshes as
0.1.0; only the Cartesian orientation differs, so no frozen setting or physical quantity changes.
"""
import itertools
import math
import re

import mlorder_core as mc

VERSION = "0.1.1"

BOHR_A = 0.529177210903          # Angstrom per bohr
RY_EV = 13.605693122994          # eV per Rydberg
CM_PER_MEV = 8.065543937         # cm^-1 per meV

STRUCTS = ("Mg2IrH6-Fm-3m", "Mg2IrH5-Cc", "Mg2IrH7-R-3m")
SPECIES = (("H", 1.008), ("Mg", 24.305), ("Ir", 192.217))

# Frozen numerical settings (AMENDMENT-HPIMD-0.7 section 3).
ECUTWFC = 88.0
ECUTRHO = 352.0
DEGAUSS = 0.02                   # Ry, Marzari-Vanderbilt, used for every structure
K_PH = {"Mg2IrH6-Fm-3m": (6, 6, 6), "Mg2IrH5-Cc": (3, 3, 2), "Mg2IrH7-R-3m": (4, 4, 4)}
K_E = {"Mg2IrH6-Fm-3m": (10, 10, 10), "Mg2IrH5-Cc": (5, 5, 4), "Mg2IrH7-R-3m": (7, 7, 7)}
FORC_CONV = "1.0d-4"
ETOT_CONV = "1.0d-6"
PRESS_CONV = 0.2                 # kbar
TR2_PH = "1.0d-14"

# Frozen grading constants.
R1_WINDOW_MEV = 15.0             # |dT_QE - dT_Dolui| allowed for REPLICATED
IMAG_CM = 50.0                   # same as mlorder_core.ZPE_IMAG_CM
MAX_IMAG = 3                     # same as mlorder_core.ZPE_MAX_IMAG

# Expected point-group orders (crystal symmetry, as QE should find it with qe_cell).
POINT_GROUP_ORDER = {"Mg2IrH6-Fm-3m": 48, "Mg2IrH5-Cc": 2, "Mg2IrH7-R-3m": 12}


def _f(x):
    return "%.10f" % x


# ---------------------------------------------------------------------------------------------
# Cell orientation (0.1.1)

def _close(x, y, tol=1e-6):
    return abs(x - y) <= tol * max(1.0, abs(x), abs(y))


def qe_cell(name, cp):
    """Cell rows (Angstrom) with exactly the metric (a, b, c, alpha, beta, gamma) and handedness of
    cp, oriented so that QE's fixed-axis symmetry search sees the point group:
      Fm-3m (fcc primitive, 60 degree angles): a1 = (0,h,h), a2 = (h,0,h), a3 = (h,h,0), cube axes
        along x, y, z;
      R-3m (rhombohedral, a = b = c, equal angles): QE's ibrav = 5 form, three-fold axis along z;
      Cc (a = b, alpha = beta; the glide plane swaps a and b): a1 and a2 mirror images under
        y -> -y, c in the xz plane, so the glide's mirror is the plane y = 0.
    Any cell that does not fit its pattern falls back to mlorder_core.cell_from_par."""
    a, b, c, al, be, ga = cp
    if name == "Mg2IrH6-Fm-3m" and _close(a, b) and _close(b, c) and all(
            _close(x, 60.0) for x in (al, be, ga)):
        h = a / math.sqrt(2.0)
        return ((0.0, h, h), (h, 0.0, h), (h, h, 0.0))
    if name == "Mg2IrH7-R-3m" and _close(a, b) and _close(b, c) and _close(al, be) and _close(
            be, ga):
        cs = math.cos(math.radians(al))
        tx = math.sqrt((1.0 - cs) / 2.0)
        ty = math.sqrt((1.0 - cs) / 6.0)
        tz = math.sqrt((1.0 + 2.0 * cs) / 3.0)
        return ((a * tx, -a * ty, a * tz), (0.0, 2.0 * a * ty, a * tz), (-a * tx, -a * ty, a * tz))
    if name == "Mg2IrH5-Cc" and _close(a, b) and _close(al, be):
        g2 = math.radians(ga) / 2.0
        p, q = a * math.cos(g2), a * math.sin(g2)
        cx = c * math.cos(math.radians(be)) / math.cos(g2)
        cz = math.sqrt(max(c * c - cx * cx, 0.0))
        return ((p, -q, 0.0), (p, q, 0.0), (cx, 0.0, cz))
    return mc.cell_from_par(*cp)


def det3(m):
    (a, b, c), (d, e, f), (g, h, i) = m
    return a * (e * i - f * h) - b * (d * i - f * g) + c * (d * h - e * g)


def inv3(m):
    (a, b, c), (d, e, f), (g, h, i) = m
    dt = det3(m)
    return ((( e * i - f * h) / dt, -(b * i - c * h) / dt, ( b * f - c * e) / dt),
            (-(d * i - f * g) / dt, ( a * i - c * g) / dt, -(a * f - c * d) / dt),
            (( d * h - e * g) / dt, -(a * h - b * g) / dt, ( a * e - b * d) / dt))


def _matvec(m, v):
    return tuple(sum(m[r][k] * v[k] for k in range(3)) for r in range(3))


def _rowmat(v, m):
    """Row vector v times matrix m."""
    return tuple(sum(v[k] * m[k][col] for k in range(3)) for col in range(3))


def qe_trial_ops():
    """The 64 Cartesian point operations QE tries for ibrav = 0 (its 32 rotations, i.e. the 24
    proper rotations of the cube plus the extra hexagonal ones about z, each with and without
    inversion), as 3x3 matrices."""
    ops = []
    seen = set()

    def add(m):
        key = tuple(round(x, 9) + 0.0 for row in m for x in row)
        if key not in seen:
            seen.add(key)
            ops.append(m)
    for perm in itertools.permutations(range(3)):
        for signs in itertools.product((1.0, -1.0), repeat=3):
            m = [[0.0] * 3 for _ in range(3)]
            for r in range(3):
                m[r][perm[r]] = signs[r]
            add(tuple(tuple(row) for row in m))
    for k in range(6):                       # rotations about z by k * 60 degrees
        t = math.radians(60.0 * k)
        rot = ((math.cos(t), -math.sin(t), 0.0), (math.sin(t), math.cos(t), 0.0), (0.0, 0.0, 1.0))
        add(rot)
        add(tuple(tuple(-x for x in row) for row in rot))
    for k in range(6):                       # two-fold axes in the xy plane every 30 degrees
        t = math.radians(30.0 * k)
        c2, s2 = math.cos(2 * t), math.sin(2 * t)
        rot = ((c2, s2, 0.0), (s2, -c2, 0.0), (0.0, 0.0, -1.0))
        add(rot)
        add(tuple(tuple(-x for x in row) for row in rot))
    return ops


def count_sym_ops(rows, atoms, tol=1e-5):
    """How many of qe_trial_ops() map the crystal (cell rows, atoms in crystal coordinates) onto
    itself, allowing a fractional translation: the number QE's finder should report, before any
    operation is dropped for an FFT grid that does not fit its fractional translation."""
    A = tuple(tuple(r) for r in rows)
    Ainv = inv3(A)
    frac = [(x[0], (x[1], x[2], x[3])) for x in atoms]
    n = 0
    for S in qe_trial_ops():
        ok = True
        for r in A:                              # the lattice must map onto itself
            coef = _rowmat(_matvec(S, r), Ainv)
            if any(abs(x - round(x)) > tol for x in coef):
                ok = False
                break
        if not ok:
            continue

        def image(f):
            return _rowmat(_matvec(S, _rowmat(f, A)), Ainv)
        sym0, f0 = frac[0]
        g0 = image(f0)
        found = False
        for sym1, f1 in frac:
            if sym1 != sym0:
                continue
            t = tuple(f1[k] - g0[k] for k in range(3))
            good = True
            for sa, fa in frac:
                g = image(fa)
                g = tuple(g[k] + t[k] for k in range(3))
                if not any(sb == sa and all(abs(((g[k] - fb[k]) + 0.5) % 1.0 - 0.5) <= tol
                                            for k in range(3)) for sb, fb in frac):
                    good = False
                    break
            if good:
                found = True
                break
        if found:
            n += 1
    return n


def qe_sym_ops(text):
    """Number of symmetry operations a pw.x output reports, or None if it says nothing."""
    m = re.search(r"(\d+)\s+Sym\.\s*Ops\.", text)
    if m:
        return int(m.group(1))
    if "No symmetry found" in text:
        return 1
    return None


# ---------------------------------------------------------------------------------------------
# Inputs

def pw_input(calc, cell_rows, atoms, kmesh, prefix, pseudo_files,
             outdir="./tmp", pseudo_dir="./pseudo"):
    """pw.x input text. calc is 'vc-relax' or 'scf'; cell rows in Angstrom; atoms as
    (symbol, fx, fy, fz) in crystal coordinates; pseudo_files maps symbol -> file name."""
    if calc not in ("vc-relax", "scf"):
        raise ValueError("calc must be vc-relax or scf")
    out = ["&control",
           "  calculation = '%s'" % calc,
           "  prefix = '%s'" % prefix,
           "  outdir = '%s'" % outdir,
           "  pseudo_dir = '%s'" % pseudo_dir,
           "  tprnfor = .true.",
           "  tstress = .true."]
    if calc == "vc-relax":
        out += ["  forc_conv_thr = %s" % FORC_CONV,
                "  etot_conv_thr = %s" % ETOT_CONV,
                "  nstep = 150"]
    out += ["/",
            "&system",
            "  ibrav = 0",
            "  nat = %d" % len(atoms),
            "  ntyp = %d" % len(SPECIES),
            "  ecutwfc = %.1f" % ECUTWFC,
            "  ecutrho = %.1f" % ECUTRHO,
            "  occupations = 'smearing'",
            "  smearing = 'mv'",
            "  degauss = %.3f" % DEGAUSS,
            "/",
            "&electrons",
            "  conv_thr = %s" % ("1.0d-10" if calc == "scf" else "1.0d-9"),
            "  mixing_beta = 0.4",
            "/"]
    if calc == "vc-relax":
        out += ["&ions", "  ion_dynamics = 'bfgs'", "/",
                "&cell", "  cell_dynamics = 'bfgs'", "  press = 0.0",
                "  press_conv_thr = %.1f" % PRESS_CONV, "/"]
    out.append("ATOMIC_SPECIES")
    for sym, mass in SPECIES:
        out.append("%s %.4f %s" % (sym, mass, pseudo_files[sym]))
    out.append("CELL_PARAMETERS angstrom")
    for row in cell_rows:
        out.append("  %s %s %s" % tuple(_f(x) for x in row))
    out.append("ATOMIC_POSITIONS crystal")
    for a in atoms:
        out.append("%s %s %s %s" % (a[0], _f(a[1]), _f(a[2]), _f(a[3])))
    out.append("K_POINTS automatic")
    out.append("%d %d %d 0 0 0" % tuple(kmesh))
    return "\n".join(out) + "\n"


def ph_input(prefix, outdir="./tmp", fildyn="dyn.G"):
    """ph.x input for the Gamma point only (no dielectric response: smearing everywhere)."""
    return ("phonons at Gamma\n"
            "&inputph\n"
            "  prefix = '%s'\n"
            "  outdir = '%s'\n"
            "  fildyn = '%s'\n"
            "  tr2_ph = %s\n"
            "/\n"
            "0.0 0.0 0.0\n") % (prefix, outdir, fildyn, TR2_PH)


def smoke_input(pseudo_file_h):
    """A two-second H2-in-a-box scf, used once to find out how pw.x must be launched."""
    return ("&control\n  calculation = 'scf'\n  prefix = 'smoke'\n  outdir = './tmp'\n"
            "  pseudo_dir = './pseudo'\n/\n&system\n  ibrav = 1\n  celldm(1) = 10.0\n"
            "  nat = 2\n  ntyp = 1\n  ecutwfc = 25.0\n/\n&electrons\n/\n"
            "ATOMIC_SPECIES\nH 1.008 %s\nATOMIC_POSITIONS angstrom\n"
            "H 0.0 0.0 0.0\nH 0.0 0.0 0.74\nK_POINTS gamma\n") % pseudo_file_h


# ---------------------------------------------------------------------------------------------
# Output parsing

def parse_last_structure(text, nat):
    """Last CELL_PARAMETERS (rows in Angstrom) and ATOMIC_POSITIONS (crystal) in a pw.x output."""
    lines = text.splitlines()
    ci = [i for i, ln in enumerate(lines) if ln.strip().startswith("CELL_PARAMETERS")]
    pi = [i for i, ln in enumerate(lines) if ln.strip().startswith("ATOMIC_POSITIONS")]
    if not ci or not pi:
        raise ValueError("no CELL_PARAMETERS / ATOMIC_POSITIONS block")
    head = lines[ci[-1]].lower()
    if "alat" in head:
        m = re.search(r"alat\s*=\s*([-+0-9.eEdD]+)", head)
        if not m:
            raise ValueError("alat value missing: " + head)
        scale = float(m.group(1).replace("d", "e").replace("D", "e")) * BOHR_A
    elif "bohr" in head:
        scale = BOHR_A
    elif "angstrom" in head:
        scale = 1.0
    else:
        raise ValueError("unknown cell unit: " + head)
    rows = []
    for ln in lines[ci[-1] + 1: ci[-1] + 4]:
        p = ln.split()
        rows.append(tuple(float(x) * scale for x in p[:3]))
    if len(rows) != 3:
        raise ValueError("short cell block")
    phead = lines[pi[-1]].lower()
    if "crystal" not in phead:
        raise ValueError("positions not in crystal units: " + phead)
    atoms = []
    for ln in lines[pi[-1] + 1:]:
        if len(atoms) == nat:
            break
        p = ln.split()
        if len(p) < 4 or not p[0][0].isalpha():
            break
        atoms.append((p[0], float(p[1]), float(p[2]), float(p[3])))
    if len(atoms) != nat:
        raise ValueError("expected %d atoms, read %d" % (nat, len(atoms)))
    return tuple(rows), atoms


def cellpar(rows):
    """(a, b, c, alpha, beta, gamma) of three cell rows."""
    def dot(u, v):
        return sum(x * y for x, y in zip(u, v))
    a, b, c = (math.sqrt(dot(r, r)) for r in rows)

    def ang(u, v, lu, lv):
        x = max(-1.0, min(1.0, dot(u, v) / (lu * lv)))
        return math.degrees(math.acos(x))
    return [a, b, c, ang(rows[1], rows[2], b, c), ang(rows[0], rows[2], a, c),
            ang(rows[0], rows[1], a, b)]


def energy_ry(text):
    """Last '!' total energy (Ry) of a pw.x output, or None."""
    vals = re.findall(r"^!\s+total energy\s*=\s*(-?\d+\.\d+)\s*Ry", text, re.M)
    return float(vals[-1]) if vals else None


def pressure_kbar(text):
    vals = re.findall(r"P=\s*(-?\d+\.\d+)", text)
    return float(vals[-1]) if vals else None


def relax_converged(text):
    return ("bfgs converged" in text) and ("End final coordinates" in text)


def job_done(text):
    return "JOB DONE." in text


_FREQ = re.compile(r"freq\s*\(\s*\d+\s*\)\s*=\s*(-?\d+\.\d+)\s*\[THz\]\s*=\s*(-?\d+\.\d+)\s*\[cm-1\]")


def gamma_freqs_cm(dyn_text):
    """Frequencies (cm^-1) of the first diagonalised dynamical matrix in a ph.x fildyn file."""
    return [float(m.group(2)) for m in _FREQ.finditer(dyn_text)]


def zpe_gamma(freqs_cm, nat, n_fu):
    """Gamma-point harmonic ZPE per formula unit (eV). The three modes of smallest |freq| are
    the acoustic modes and are dropped; imaginary (negative) modes are counted and left out."""
    if len(freqs_cm) != 3 * nat:
        raise ValueError("expected %d frequencies, got %d" % (3 * nat, len(freqs_cm)))
    order = sorted(range(len(freqs_cm)), key=lambda i: abs(freqs_cm[i]))
    acoustic = set(order[:3])
    rest = [freqs_cm[i] for i in range(len(freqs_cm)) if i not in acoustic]
    real = [x for x in rest if x > 0]
    imag = [-x for x in rest if x < 0]
    zpe_mev = 0.5 * sum(real) / CM_PER_MEV
    return {"zpe_fu_ev": zpe_mev / 1000.0 / n_fu,
            "n_modes_used": len(real),
            "acoustic_cm": sorted(freqs_cm[i] for i in acoustic),
            "n_imag_over_50cm": sum(1 for x in imag if x > IMAG_CM),
            "max_imag_cm": max(imag) if imag else 0.0,
            "max_cm": max(freqs_cm),
            "mean_real_cm": (sum(real) / len(real)) if real else 0.0}


# ---------------------------------------------------------------------------------------------
# Grading (frozen)

def grade_r1(dT_qe, converged):
    """REPLICATED / NOT REPLICATED / NOT GRADABLE for our static dT against Dolui's 60.66."""
    if dT_qe is None or not all(converged.get(k, False) for k in STRUCTS):
        return "NOT GRADABLE"
    if math.isnan(dT_qe):
        return "NOT GRADABLE"
    ref = mc.dft_reference()["dT"]
    return "REPLICATED" if abs(dT_qe - ref) <= R1_WINDOW_MEV else "NOT REPLICATED"


def grade_z2(zpe_fu, n_imag, converged):
    """NO RESCUE / RESCUE / NOT GRADABLE (section 4), reusing the frozen Z1 rule of 0.6 with the
    DFT reference dT = 60.66 meV/atom. Returns (grade, dZPE_T in meV per atom or None)."""
    if not all(converged.get(k, False) for k in STRUCTS):
        dz = mc.zpe_delta(zpe_fu) if all(k in zpe_fu for k in STRUCTS) else None
        return "NOT GRADABLE", dz
    return mc.grade_z1(zpe_fu, n_imag, mc.dft_reference()["dT"])
