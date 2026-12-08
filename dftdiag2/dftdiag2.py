# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Munim, Inc. (MV2). Made with AI agents working in MV2's name.
"""dftdiag2 0.1.0 -- the dftdiag-v1 cutoff diagnostic, repeated with GBRV ultrasoft PBEsol
pseudopotentials (AMENDMENT-HPIMD-0.9, part 1).

hydride-quantum-stability. dftdiag-v1 (NOTE-HPIMD-0.8.3) showed that the PseudoDojo nc-sr-04
PBEsol standard Ir pseudopotential is about 95 eV/atom from convergence at 88 Ry. Before any DFT
re-run, this job measures the GBRV PBEsol set (H v1.4, Mg v1.4, Ir v1.2; Garrity, Bennett, Rabe,
Vanderbilt, Comput. Mater. Sci. 81, 446 (2014); www.physics.rutgers.edu/gbrv) with the SAME
structures, smearing and k-meshes as dftdiag 0.1.0, a fresh plane-wave basis at every point and
ecutrho = 8 x ecutwfc (ultrasoft), then applies the rules frozen in AMENDMENT-HPIMD-0.9 sec 2:

  A  Mg2IrH6 Fm-3m at the Dolui et al. input cell: E and QE stress pressure at ecutwfc
     40, 60, 80, 100, 120 Ry (k 4x4x4). Reference = 120 Ry (100 Ry if 120 did not converge).
  C  fcc Ir at a = 3.80 A for 40, 60, 80, 100, 120 Ry (element convergence), and at 3.70 / 3.90 A
     for 40, 60, 80 (parabola a0; k 12x12x12).
  B  Mg2IrH6 at 0.94 V0 and 1.06 V0 for 40, 60, 80 Ry: P_fd = -dE/dV vs QE's stress pressure.
  D  hcp Mg a = 3.10, 3.19, 3.28 A (c/a 1.624; k 10x10x6) for 40, 60, 80 Ry.

The structure builders, QE input writer, output parser and finite-difference helpers are reused
unchanged from dftdiag.py 0.1.0, fetched at commit a6a3eb8a and refused unless its sha256 is the
one dftdiag-v1 printed (2680c92f...).

    python dftdiag2.py fetch                    (dftdiag.py 0.1.0, pinned)
    python dftdiag2.py prep --out /out          (GBRV files; sha256 RECORDED at first fetch)
    python dftdiag2.py run --out /out --budget-s 30000
Standard library only; needs pw.x on PATH for `run`.
"""
import argparse
import hashlib
import importlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.request

VERSION = "0.1.0"
HERE = os.path.dirname(os.path.abspath(__file__))
DD_URL = ("https://raw.githubusercontent.com/munimtechnologies/hydride-quantum-stability/"
          "a6a3eb8a9e54b2c495cb9fda3f23d0e1c914437a/dftdiag/dftdiag.py")
DD_SHA256 = "2680c92faf4fea0dd6cdd6f6a164c0838575887b78f021e84a29ea262d4e85f6"
GBRV_BASE = "https://www.physics.rutgers.edu/gbrv/"
GBRV_FILES = {"H": "h_pbesol_v1.4.uspp.F.UPF",
              "Mg": "mg_pbesol_v1.4.uspp.F.UPF",
              "Ir": "ir_pbesol_v1.2.uspp.F.UPF"}
DUAL = 8.0
CANDIDATES = (40, 60, 80)          # cutoffs a re-run may use (rule 1)
REFS = (120, 100)                  # reference cutoff, first converged one wins
A_ECUTS = (40, 60, 80, 100, 120)
C_CONV_ECUTS = (40, 60, 80, 100, 120)
# frozen limits (AMENDMENT-HPIMD-0.9 sec 2; rules 1-2 as NOTE-HPIMD-0.8.2 sec 3)
LIM_E_MEV = 1.0
LIM_P_KBAR = 5.0
LIM_PFD_KBAR = 20.0
LIM_A0_FRAC = 0.02
IR_A0_CHECK, MG_A0_CHECK = 3.84, 3.19
LIM_IR_E_MEV = 1.0


def _get(url, tries=4, ua="mv2-dftdiag2/0.1"):
    req = urllib.request.Request(url, headers={"User-Agent": ua})
    for k in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=300) as fh:
                return fh.read()
        except Exception as exc:  # pragma: no cover - network
            print("download attempt %d of %s failed: %r" % (k + 1, url, exc), flush=True)
            time.sleep(15 * (k + 1))
    return None


def fetch():
    data = _get(DD_URL)
    if data is None:
        print("DIAG2_FETCH FAIL download")
        return 3
    sha = hashlib.sha256(data).hexdigest()
    ok = sha == DD_SHA256
    print("DIAG2_FETCH dftdiag.py sha256=%s bytes=%d pinned=%s" % (sha, len(data), ok))
    if not ok:
        return 3
    with open(os.path.join(HERE, "dftdiag.py"), "wb") as fh:
        fh.write(data)
    print("DIAG2_FETCH OK")
    return 0


def load_dd():
    """Import the pinned dftdiag 0.1.0 (refuses any other bytes)."""
    path = os.path.join(HERE, "dftdiag.py")
    with open(path, "rb") as fh:
        if hashlib.sha256(fh.read()).hexdigest() != DD_SHA256:
            raise RuntimeError("dftdiag.py is not the pinned 0.1.0")
    if HERE not in sys.path:
        sys.path.insert(0, HERE)
    return importlib.import_module("dftdiag")


def xc_of(text):
    """QE's exchange-correlation line, e.g. 'PBESOL ( 1 4 10 8 0 0 0)'."""
    m = re.search(r"Exchange-correlation\s*=\s*([^\n]+)(?:\n\s*(\([\d\s]+\)))?", text)
    if not m:
        return None
    return " ".join(x.strip() for x in m.groups() if x)


def is_pbesol(xc):
    if not xc:
        return False
    u = xc.upper()
    return ("PBESOL" in u or "SLA PW PSX PSC" in " ".join(u.split())
            or re.search(r"\(\s*1\s+4\s+10\s+8\b", u) is not None)


def upf_info(text, dd):
    info = dict(dd.upf_header(text))
    for ln in text[:20000].splitlines():
        if re.search(r"(?i)exchange-correlation|functional\s*=", ln):
            info["xc_line"] = ln.strip()[:200]
            break
    return info


# ----------------------------------------------------------------------------- prep
def prep(out):
    dd = load_dd()
    pdir = os.path.join(out, "pseudo")
    os.makedirs(pdir, exist_ok=True)
    info = {}
    for el, fname in GBRV_FILES.items():
        data = _get(GBRV_BASE + fname)
        if data is None:
            print("DIAG2_PREP FAIL download %s" % fname)
            return 3
        sha = hashlib.sha256(data).hexdigest()
        hdr = upf_info(data.decode("utf-8", "replace"), dd)
        info[el] = {"file": fname, "url": GBRV_BASE + fname, "sha256": sha, "bytes": len(data),
                    "header": hdr}
        print("DIAG2_UPF %s file=%s sha256=%s bytes=%d (PIN RECORDED at first fetch) header=%s" % (
            el, fname, sha, len(data), json.dumps(hdr, sort_keys=True)), flush=True)
        with open(os.path.join(pdir, "%s.upf" % el), "wb") as fh:
            fh.write(data)
    with open(os.path.join(out, "pseudo_info.json"), "w") as fh:
        json.dump(info, fh, indent=1, sort_keys=True)
    print("DIAG2_PREP OK")
    return 0


# ----------------------------------------------------------------------------- plan
def plan():
    """(tag, (kind, x), ecutwfc, kpts) in priority order."""
    runs = []
    for e in (40, 60, 80, 120, 100):
        runs.append(("A_v1.00_e%d" % e, ("mg2irh6", 1.00), e, (4, 4, 4)))
    for e in C_CONV_ECUTS:
        runs.append(("C_a3.80_e%d" % e, ("fcc", 3.80), e, (12, 12, 12)))
    for e in CANDIDATES:
        for s in (0.94, 1.06):
            runs.append(("B_v%.2f_e%d" % (s, e), ("mg2irh6", s), e, (4, 4, 4)))
    for e in CANDIDATES:
        for a in (3.70, 3.90):
            runs.append(("C_a%.2f_e%d" % (a, e), ("fcc", a), e, (12, 12, 12)))
    for e in CANDIDATES:
        for a in (3.10, 3.19, 3.28):
            runs.append(("D_a%.2f_e%d" % (a, e), ("hcp", a), e, (10, 10, 6)))
    return runs


def build(dd, spec):
    kind, x = spec
    if kind == "mg2irh6":
        return dd.mg2irh6(x)
    if kind == "fcc":
        return dd.fcc(x)
    return dd.hcp(x)


def make_input(dd, cell, pos, ecut, kpts, pseudo_dir):
    txt = dd.pw_input(cell, pos, ecut, kpts, pseudo_dir)
    new, n = re.subn(r"ecutrho = [0-9.]+", "ecutrho = %.1f" % (DUAL * ecut), txt)
    if n != 1:
        raise RuntimeError("ecutrho line not found exactly once")
    return new


# ----------------------------------------------------------------------------- rules
def evaluate(res, dd):
    """Apply the frozen rules of AMENDMENT-HPIMD-0.9 sec 2 to {tag: parsed run}."""
    def e(tag):
        r = res.get(tag) or {}
        return r.get("energy_ry") if r.get("converged") else None

    def p(tag):
        r = res.get(tag) or {}
        return r.get("pressure_kbar") if r.get("converged") else None

    s = {"version": VERSION}
    ref = next((c for c in REFS if e("A_v1.00_e%d" % c) is not None), None)
    s["ref_ecut"] = ref
    dA, dP = {}, {}
    if ref is not None:
        for c in A_ECUTS:
            if e("A_v1.00_e%d" % c) is not None:
                dA[c] = (e("A_v1.00_e%d" % c) - e("A_v1.00_e%d" % ref)) * dd.EV_PER_RY * 1000.0 / 9.0
                if p("A_v1.00_e%d" % c) is not None and p("A_v1.00_e%d" % ref) is not None:
                    dP[c] = p("A_v1.00_e%d" % c) - p("A_v1.00_e%d" % ref)
    s["A_dE_meV_per_atom"] = dA
    s["A_dP_kbar"] = dP
    s["A_P_kbar"] = {c: p("A_v1.00_e%d" % c) for c in A_ECUTS}
    chosen = None
    for c in CANDIDATES:
        if c in dA and c in dP and abs(dA[c]) <= LIM_E_MEV and abs(dP[c]) <= LIM_P_KBAR:
            chosen = c
            break
    s["rule1_cutoff"] = chosen
    # element convergence of Ir (fcc, a = 3.80, 1 atom)
    cref = next((c for c in REFS if e("C_a3.80_e%d" % c) is not None), None)
    dIr = {}
    if cref is not None:
        for c in C_CONV_ECUTS:
            if e("C_a3.80_e%d" % c) is not None:
                dIr[c] = (e("C_a3.80_e%d" % c) - e("C_a3.80_e%d" % cref)) * dd.EV_PER_RY * 1000.0
    s["C_ref_ecut"] = cref
    s["C_Ir_dE_meV_per_atom"] = dIr
    v0 = dd.volume(dd.mg2irh6(1.0)[0])
    pfd, a0ir, a0mg = {}, {}, {}
    for c in CANDIDATES:
        pfd[c] = dd.p_fd_kbar(e("B_v0.94_e%d" % c), e("B_v1.06_e%d" % c), 0.94 * v0, 1.06 * v0)
        a0ir[c] = dd.parabola_min([3.70, 3.80, 3.90],
                                  [e("C_a%.2f_e%d" % (a, c)) for a in (3.70, 3.80, 3.90)])[0]
        a0mg[c] = dd.parabola_min([3.10, 3.19, 3.28],
                                  [e("D_a%.2f_e%d" % (a, c)) for a in (3.10, 3.19, 3.28)])[0]
    s["B_P_fd_kbar"], s["C_Ir_a0"], s["D_Mg_a0"] = pfd, a0ir, a0mg
    xcs = {t: r.get("xc") for t, r in res.items() if r.get("converged")}
    s["xc_values"] = sorted({str(v) for v in xcs.values()})
    s["rule4_all_pbesol"] = bool(xcs) and all(is_pbesol(v) for v in xcs.values())
    fails = []
    if chosen is None:
        verdict = "NOT USABLE"
        fails.append("rule1: no candidate cutoff within %.0f meV/atom and %.0f kbar of the reference"
                     % (LIM_E_MEV, LIM_P_KBAR))
    else:
        c = chosen
        if dIr.get(c) is None or abs(dIr[c]) > LIM_IR_E_MEV:
            fails.append("rule2: fcc Ir at %d Ry is %s meV/atom from its reference" % (c, dIr.get(c)))
        ps = p("A_v1.00_e%d" % c)
        if pfd[c] is None or ps is None or abs(pfd[c] - ps) > LIM_PFD_KBAR:
            fails.append("rule3a: P_fd %s vs stress %s kbar at %d Ry" % (pfd[c], ps, c))
        if a0ir[c] is None or abs(a0ir[c] / IR_A0_CHECK - 1.0) > LIM_A0_FRAC:
            fails.append("rule3b: fcc Ir a0 %s A" % a0ir[c])
        if a0mg[c] is None or abs(a0mg[c] / MG_A0_CHECK - 1.0) > LIM_A0_FRAC:
            fails.append("rule3c: hcp Mg a0 %s A" % a0mg[c])
        if not s["rule4_all_pbesol"]:
            fails.append("rule4: not every converged run used PBEsol: %s" % s["xc_values"])
        verdict = "USABLE" if not fails else "SUSPECT"
    s["verdict"], s["fails"] = verdict, fails
    return s


def summary_lines(s):
    r = lambda d: json.dumps({str(k): (None if v is None else round(v, 4)) for k, v in d.items()})
    return ["DIAG2_A ref=%s dE_meV_per_atom=%s dP_kbar=%s P_kbar=%s" % (
                s["ref_ecut"], r(s["A_dE_meV_per_atom"]), r(s["A_dP_kbar"]), r(s["A_P_kbar"])),
            "DIAG2_C_CONV ref=%s Ir_dE_meV_per_atom=%s" % (s["C_ref_ecut"], r(s["C_Ir_dE_meV_per_atom"])),
            "DIAG2_B P_fd_kbar=%s" % r(s["B_P_fd_kbar"]),
            "DIAG2_C Ir_a0=%s (check %.2f A)" % (r(s["C_Ir_a0"]), IR_A0_CHECK),
            "DIAG2_D Mg_a0=%s (check %.2f A)" % (r(s["D_Mg_a0"]), MG_A0_CHECK),
            "DIAG2_XC all_pbesol=%s values=%s" % (s["rule4_all_pbesol"], s["xc_values"]),
            "DIAG2_VERDICT %s cutoff=%s dual=%g fails=%s" % (
                s["verdict"], s["rule1_cutoff"], DUAL, json.dumps(s["fails"]))]


# ----------------------------------------------------------------------------- run
def run(out, budget_s, pw="pw.x"):
    dd = load_dd()
    t0 = time.time()
    pdir = os.path.abspath(os.path.join(out, "pseudo"))
    res = {}
    for tag, spec, ecut, kpts in plan():
        left = budget_s - (time.time() - t0)
        if left < 120:
            res[tag] = {"skipped": "budget"}
            print("DIAG2_RUN %s skipped=budget" % tag, flush=True)
            continue
        wd = os.path.join(out, "qe", tag)
        os.makedirs(wd, exist_ok=True)
        cell, pos = build(dd, spec)
        with open(os.path.join(wd, "scf.in"), "w") as fh:
            fh.write(make_input(dd, cell, pos, ecut, kpts, pdir))
        t1 = time.time()
        try:
            with open(os.path.join(wd, "scf.in")) as fi, open(os.path.join(wd, "scf.out"), "w") as fo:
                rc = subprocess.run([pw], stdin=fi, stdout=fo, stderr=subprocess.STDOUT, cwd=wd,
                                    timeout=max(60, int(left))).returncode
        except subprocess.TimeoutExpired:
            rc = "timeout"
        with open(os.path.join(wd, "scf.out"), errors="replace") as fh:
            text = fh.read()
        r = dd.parse_pw(text)
        shutil.rmtree(os.path.join(wd, "tmp"), ignore_errors=True)
        r.update({"rc": rc, "seconds": round(time.time() - t1, 1), "ecut": ecut,
                  "ecutrho": DUAL * ecut, "kpts": list(kpts), "volume_a3": dd.volume(cell),
                  "nat": len(pos), "xc": xc_of(text)})
        res[tag] = r
        print("DIAG2_RUN %s rc=%s conv=%s E=%s Ry P=%s kbar V=%.3f s=%.0f xc=%s" % (
            tag, rc, r["converged"], r["energy_ry"], r["pressure_kbar"], r["volume_a3"],
            r["seconds"], r["xc"]), flush=True)
    s = evaluate(res, dd)
    lines = summary_lines(s)
    doc = {"dftdiag2": VERSION, "runs": res, "summary": s, "seconds": round(time.time() - t0, 1)}
    with open(os.path.join(out, "diag2.json"), "w") as fh:
        json.dump(doc, fh, indent=1, sort_keys=True, default=str)
    with open(os.path.join(out, "diag2.txt"), "w") as fh:
        fh.write("\n".join(lines) + "\n")
    for ln in lines:
        print(ln, flush=True)
    print("DIAG2_DONE s=%.0f" % (time.time() - t0), flush=True)
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=("fetch", "prep", "run"))
    ap.add_argument("--out", default="/out")
    ap.add_argument("--budget-s", type=float, default=30000.0)
    ap.add_argument("--pw", default="pw.x")
    a = ap.parse_args(argv)
    if a.mode == "fetch":
        return fetch()
    os.makedirs(a.out, exist_ok=True)
    if a.mode == "prep":
        return prep(a.out)
    return run(a.out, a.budget_s, a.pw)


if __name__ == "__main__":
    sys.exit(main())
