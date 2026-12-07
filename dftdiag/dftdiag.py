# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Munim, Inc. (MV2). Made with AI agents working in MV2's name.
"""dftdiag 0.1.0 -- why did dftzpe-insp1 collapse every cell to about half its volume?

hydride-quantum-stability, NOTE-HPIMD-0.8.2. A diagnostic, not a graded test. It uses the SAME
pseudopotential archive as dftzpe-insp1 (PseudoDojo nc-sr-04 PBEsol standard, archive sha256 and
the three member sha256 pinned below) and the same QE settings (ecutrho = 4 ecutwfc, mv smearing
0.02 Ry), and measures with a fresh plane-wave basis at every point:

  A  Mg2IrH6 Fm-3m at the Dolui et al. input cell (V0 = 71.84 A^3 per formula unit): total energy
     and QE stress pressure at ecutwfc 60, 88, 120, 160, 200 Ry (k 4x4x4).
  B  the same at 0.94 V0 and 1.06 V0 (ecutwfc 88 and 160): finite-difference pressure
     P_fd = -dE/dV, compared with QE's stress pressure at V0.
  C  fcc Ir (a = 3.70, 3.80, 3.90 A; k 12x12x12; ecutwfc 88 and 160): parabola minimum a0.
  D  hcp Mg (a = 3.10, 3.19, 3.28 A, c/a = 1.624; k 10x10x6; ecutwfc 88 and 160): minimum a0.

Runs go in that priority order under a wall-time budget; anything not reached is reported as
skipped. Outputs: /out/diag.json, /out/diag.txt (DIAG_* lines), every QE input and output.
Standard library only; needs pw.x on PATH.

    python dftdiag.py prep --out /out          (download + pin the pseudopotentials)
    python dftdiag.py run --out /out --budget-s 30000
"""
import argparse
import hashlib
import io
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tarfile
import time
import urllib.request

VERSION = "0.1.0"
PSEUDO_URL = "https://www.pseudo-dojo.org/pseudos/nc-sr-04_pbesol_standard_upf.tgz"
PSEUDO_SHA256 = "6e6af9f7ba82d95f8381760780c056b07bdedf7d4c33c1857c97613399ae3c55"
MEMBERS = {"H": "f3465000fc1a7b4c3125850d055e4d064ebdc23dda38fc09262774f77bc3ca69",
           "Mg": "c2fe6c132ae3b2cdbe2732958666644b6e0c69c094c7e5d5dac1910d64b1eabf",
           "Ir": "38ea35897c42af2605103ceefc94aec8b3c32c4c0a5548c78056d00d5ffcec40"}
MASS = {"H": 1.008, "Mg": 24.305, "Ir": 192.217}
RY_BOHR3_TO_KBAR = 147105.08
BOHR_A = 0.529177210903
EV_PER_RY = 13.605693122994

# dftzpe-insp1 input cell of Mg2IrH6 Fm-3m (qe/Mg2IrH6-Fm-3m/relax.in): primitive fcc rows
# a_p * (0,1,1), (1,0,1), (1,1,0) with a_p = 3.2994168096 A, H at u = 0.2398024273.
MGIRH6_AP = 3.2994168096
MGIRH6_U = 0.2398024273


# ----------------------------------------------------------------------------- structures
def mg2irh6(scale_v=1.0):
    s = scale_v ** (1.0 / 3.0)
    ap = MGIRH6_AP * s
    cell = [[0.0, ap, ap], [ap, 0.0, ap], [ap, ap, 0.0]]
    u, w = MGIRH6_U, 1.0 - MGIRH6_U
    pos = [("H", (u, u, w)), ("H", (u, w, w)), ("H", (w, u, w)), ("H", (w, w, u)),
           ("H", (w, u, u)), ("H", (u, w, u)), ("Mg", (0.75, 0.75, 0.75)),
           ("Mg", (0.25, 0.25, 0.25)), ("Ir", (0.5, 0.5, 0.5))]
    return cell, pos


def fcc(a):
    h = a / 2.0
    return [[0.0, h, h], [h, 0.0, h], [h, h, 0.0]], [("Ir", (0.0, 0.0, 0.0))]


def hcp(a, c_over_a=1.624):
    c = a * c_over_a
    cell = [[a, 0.0, 0.0], [-a / 2.0, a * math.sqrt(3.0) / 2.0, 0.0], [0.0, 0.0, c]]
    return cell, [("Mg", (1.0 / 3.0, 2.0 / 3.0, 0.25)), ("Mg", (2.0 / 3.0, 1.0 / 3.0, 0.75))]


def volume(cell):
    (a1, a2, a3), (b1, b2, b3), (c1, c2, c3) = cell
    return abs(a1 * (b2 * c3 - b3 * c2) - a2 * (b1 * c3 - b3 * c1) + a3 * (b1 * c2 - b2 * c1))


def pw_input(cell, pos, ecut, kpts, pseudo_dir, prefix="d"):
    species = []
    for el, _ in pos:
        if el not in species:
            species.append(el)
    lines = ["&control", "  calculation = 'scf'", "  prefix = '%s'" % prefix,
             "  outdir = './tmp'", "  pseudo_dir = '%s'" % pseudo_dir, "  tprnfor = .true.",
             "  tstress = .true.", "/", "&system", "  ibrav = 0", "  nat = %d" % len(pos),
             "  ntyp = %d" % len(species), "  ecutwfc = %.1f" % ecut,
             "  ecutrho = %.1f" % (4.0 * ecut), "  occupations = 'smearing'",
             "  smearing = 'mv'", "  degauss = 0.020", "/", "&electrons",
             "  conv_thr = 1.0d-9", "  mixing_beta = 0.4", "/", "ATOMIC_SPECIES"]
    for el in species:
        lines.append("%s %.4f %s.upf" % (el, MASS[el], el))
    lines.append("CELL_PARAMETERS angstrom")
    for row in cell:
        lines.append("  %.10f %.10f %.10f" % tuple(row))
    lines.append("ATOMIC_POSITIONS crystal")
    for el, (x, y, z) in pos:
        lines.append("%s %.10f %.10f %.10f" % (el, x, y, z))
    lines.append("K_POINTS automatic")
    lines.append("%d %d %d 0 0 0" % tuple(kpts))
    return "\n".join(lines) + "\n"


# ----------------------------------------------------------------------------- parsing
def parse_pw(text):
    """QE pw.x output -> dict (energy_ry of the LAST '!' line, pressure_kbar of the last 'P=',
    converged, job_done, n_pw, fermi_ev)."""
    out = {"energy_ry": None, "pressure_kbar": None, "converged": False, "job_done": False,
           "n_pw": None, "fermi_ev": None}
    for m in re.finditer(r"^!\s+total energy\s+=\s+(-?\d+\.\d+)\s+Ry", text, re.M):
        out["energy_ry"] = float(m.group(1))
    for m in re.finditer(r"P=\s*(-?\d+\.\d+)", text):
        out["pressure_kbar"] = float(m.group(1))
    out["converged"] = "convergence has been achieved" in text
    out["job_done"] = "JOB DONE" in text
    m = re.search(r"Sum\s+\d+\s+\d+\s+\d+\s+\d+\s+\d+\s+(\d+)", text)
    if m:
        out["n_pw"] = int(m.group(1))
    m = re.search(r"the Fermi energy is\s+(-?\d+\.\d+)\s+ev", text)
    if m:
        out["fermi_ev"] = float(m.group(1))
    return out


def parabola_min(xs, ys):
    """Exact parabola through three points -> (x_min, curvature) or (None, None)."""
    if len(xs) != 3 or any(y is None for y in ys):
        return None, None
    (x0, x1, x2), (y0, y1, y2) = xs, ys
    d = (x0 - x1) * (x0 - x2) * (x1 - x2)
    if d == 0:
        return None, None
    a = (x2 * (y1 - y0) + x1 * (y0 - y2) + x0 * (y2 - y1)) / d
    b = (x2 * x2 * (y0 - y1) + x1 * x1 * (y2 - y0) + x0 * x0 * (y1 - y2)) / d
    if a <= 0:
        return None, a
    return -b / (2.0 * a), a


def p_fd_kbar(e_lo, e_hi, v_lo_a3, v_hi_a3):
    """-dE/dV by central difference; E in Ry, V in A^3 -> kbar."""
    if e_lo is None or e_hi is None:
        return None
    dv_bohr3 = (v_hi_a3 - v_lo_a3) / BOHR_A ** 3
    return -(e_hi - e_lo) / dv_bohr3 * RY_BOHR3_TO_KBAR


def upf_header(text):
    """A few attributes of a UPF v2 PP_HEADER (or v1 header lines)."""
    keys = ("element", "pseudo_type", "relativistic", "functional", "z_valence",
            "core_correction", "number_of_proj", "mesh_size", "l_max")
    out = {}
    m = re.search(r"<PP_HEADER(.*?)/?>", text, re.S)
    if m:
        for k in keys:
            mm = re.search(r'\b%s\s*=\s*"([^"]*)"' % k, m.group(1))
            if mm:
                out[k] = mm.group(1).strip()
    for hint in ("hint", "cutoff"):
        mm = re.search(r"(?im)^.*%s.*$" % hint, text[:20000])
        if mm and "info_line" not in out:
            out["info_line"] = mm.group(0).strip()[:200]
    return out


# ----------------------------------------------------------------------------- prep
def prep(out):
    pdir = os.path.join(out, "pseudo")
    os.makedirs(pdir, exist_ok=True)
    req = urllib.request.Request(PSEUDO_URL, headers={"User-Agent": "mv2-dftdiag/0.1"})
    data = None
    for k in range(4):
        try:
            with urllib.request.urlopen(req, timeout=300) as fh:
                data = fh.read()
            break
        except Exception as exc:  # pragma: no cover - network
            print("download attempt %d failed: %r" % (k + 1, exc), flush=True)
            time.sleep(20 * (k + 1))
    if data is None:
        print("DIAG_PREP FAIL download")
        return 3
    sha = hashlib.sha256(data).hexdigest()
    print("DIAG_PSEUDO archive sha256=%s bytes=%d pinned=%s" % (sha, len(data), sha == PSEUDO_SHA256))
    if sha != PSEUDO_SHA256:
        print("DIAG_PREP FAIL archive sha256 differs from dftzpe-insp1")
        return 3
    info = {}
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tf:
        names = {os.path.basename(m.name): m for m in tf.getmembers() if m.isfile()}
        for el, want in MEMBERS.items():
            m = names.get("%s.upf" % el)
            if m is None:
                print("DIAG_PREP FAIL member %s.upf missing" % el)
                return 3
            blob = tf.extractfile(m).read()
            got = hashlib.sha256(blob).hexdigest()
            hdr = upf_header(blob.decode("utf-8", "replace"))
            info[el] = {"member": m.name, "sha256": got, "pinned": got == want, "header": hdr}
            print("DIAG_UPF %s member=%s sha256_ok=%s header=%s" % (
                el, m.name, got == want, json.dumps(hdr, sort_keys=True)), flush=True)
            if got != want:
                print("DIAG_PREP FAIL member %s sha256 differs" % el)
                return 3
            with open(os.path.join(pdir, "%s.upf" % el), "wb") as fh:
                fh.write(blob)
    with open(os.path.join(out, "pseudo_info.json"), "w") as fh:
        json.dump(info, fh, indent=1, sort_keys=True)
    print("DIAG_PREP OK")
    return 0


# ----------------------------------------------------------------------------- plan
def plan():
    """(tag, structure fn args, ecut, kpts), in priority order."""
    runs = []
    for e in (88, 160):
        runs.append(("A_v1.00_e%d" % e, ("mg2irh6", 1.00), e, (4, 4, 4)))
    for e in (88, 160):
        for s in (0.94, 1.06):
            runs.append(("B_v%.2f_e%d" % (s, e), ("mg2irh6", s), e, (4, 4, 4)))
    for e in (60, 120, 200):
        runs.append(("A_v1.00_e%d" % e, ("mg2irh6", 1.00), e, (4, 4, 4)))
    for e in (88, 160):
        for a in (3.70, 3.80, 3.90):
            runs.append(("C_a%.2f_e%d" % (a, e), ("fcc", a), e, (12, 12, 12)))
    for e in (88, 160):
        for a in (3.10, 3.19, 3.28):
            runs.append(("D_a%.2f_e%d" % (a, e), ("hcp", a), e, (10, 10, 6)))
    return runs


def build(spec):
    kind, x = spec
    if kind == "mg2irh6":
        return mg2irh6(x)
    if kind == "fcc":
        return fcc(x)
    return hcp(x)


def summarize(res):
    """DIAG_* summary from the per-run results dict {tag: parsed + meta}."""
    lines, summ = [], {}
    nat_a = 9.0

    def e(tag):
        r = res.get(tag) or {}
        return r.get("energy_ry") if r.get("converged") else None

    ecuts = [60, 88, 120, 160, 200]
    ea = {c: e("A_v1.00_e%d" % c) for c in ecuts}
    ref = ea.get(200) if ea.get(200) is not None else ea.get(160)
    conv = {}
    for c in ecuts:
        if ea[c] is not None and ref is not None:
            conv[c] = (ea[c] - ref) * EV_PER_RY * 1000.0 / nat_a
    summ["A_energy_vs_ref_meV_per_atom"] = conv
    summ["A_ref_ecut"] = 200 if ea.get(200) is not None else (160 if ea.get(160) is not None else None)
    summ["A_pressure_kbar"] = {c: (res.get("A_v1.00_e%d" % c) or {}).get("pressure_kbar") for c in ecuts}
    lines.append("DIAG_A ref_ecut=%s dE_meV_per_atom=%s P_kbar=%s" % (
        summ["A_ref_ecut"], json.dumps({str(k): round(v, 2) for k, v in conv.items()}),
        json.dumps({str(k): v for k, v in summ["A_pressure_kbar"].items()})))
    v0 = volume(mg2irh6(1.0)[0])
    pfd = {}
    for c in (88, 160):
        pfd[c] = p_fd_kbar(e("B_v0.94_e%d" % c), e("B_v1.06_e%d" % c), 0.94 * v0, 1.06 * v0)
    summ["B_p_fd_kbar"] = pfd
    lines.append("DIAG_B V0=%.3f A3 P_fd_kbar=%s P_stress_kbar_at_V0=%s" % (
        v0, json.dumps({str(k): (None if v is None else round(v, 1)) for k, v in pfd.items()}),
        json.dumps({"88": summ["A_pressure_kbar"].get(88), "160": summ["A_pressure_kbar"].get(160)})))
    for key, kind, xs, lit in (("C", "fcc Ir", (3.70, 3.80, 3.90), 3.84),
                               ("D", "hcp Mg", (3.10, 3.19, 3.28), 3.19)):
        for c in (88, 160):
            ys = [e("%s_a%.2f_e%d" % (key, x, c)) for x in xs]
            a0, curv = parabola_min(list(xs), ys)
            summ["%s_a0_e%d" % (key, c)] = a0
            lines.append("DIAG_%s %s ecut=%d a0=%s (reference value used for the check: %.2f A)" % (
                key, kind, c, None if a0 is None else round(a0, 4), lit))
    return summ, lines


def run(out, budget_s, pw="pw.x"):
    t0 = time.time()
    pdir = os.path.abspath(os.path.join(out, "pseudo"))
    res = {}
    for tag, spec, ecut, kpts in plan():
        left = budget_s - (time.time() - t0)
        if left < 120:
            res[tag] = {"skipped": "budget"}
            print("DIAG_RUN %s skipped=budget" % tag, flush=True)
            continue
        wd = os.path.join(out, "qe", tag)
        os.makedirs(wd, exist_ok=True)
        cell, pos = build(spec)
        inp = pw_input(cell, pos, ecut, kpts, pdir)
        with open(os.path.join(wd, "scf.in"), "w") as fh:
            fh.write(inp)
        t1 = time.time()
        try:
            with open(os.path.join(wd, "scf.in")) as fi, open(os.path.join(wd, "scf.out"), "w") as fo:
                rc = subprocess.run([pw], stdin=fi, stdout=fo, stderr=subprocess.STDOUT, cwd=wd,
                                    timeout=max(60, int(left))).returncode
        except subprocess.TimeoutExpired:
            rc = "timeout"
        with open(os.path.join(wd, "scf.out"), errors="replace") as fh:
            r = parse_pw(fh.read())
        shutil.rmtree(os.path.join(wd, "tmp"), ignore_errors=True)
        r.update({"rc": rc, "seconds": round(time.time() - t1, 1), "ecut": ecut,
                  "kpts": list(kpts), "volume_a3": volume(cell), "nat": len(pos)})
        res[tag] = r
        print("DIAG_RUN %s rc=%s conv=%s E=%s Ry P=%s kbar V=%.3f s=%.0f npw=%s" % (
            tag, rc, r["converged"], r["energy_ry"], r["pressure_kbar"], r["volume_a3"],
            r["seconds"], r["n_pw"]), flush=True)
    summ, lines = summarize(res)
    doc = {"dftdiag": VERSION, "runs": res, "summary": summ, "seconds": round(time.time() - t0, 1)}
    with open(os.path.join(out, "diag.json"), "w") as fh:
        json.dump(doc, fh, indent=1, sort_keys=True)
    with open(os.path.join(out, "diag.txt"), "w") as fh:
        fh.write("\n".join(lines) + "\n")
    for ln in lines:
        print(ln, flush=True)
    print("DIAG_DONE s=%.0f" % (time.time() - t0), flush=True)
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=("prep", "run"))
    ap.add_argument("--out", required=True)
    ap.add_argument("--budget-s", type=float, default=30000.0)
    ap.add_argument("--pw", default="pw.x")
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    if a.mode == "prep":
        return prep(a.out)
    return run(a.out, a.budget_s, a.pw)


if __name__ == "__main__":
    sys.exit(main())
