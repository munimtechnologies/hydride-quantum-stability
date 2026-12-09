# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Munim, Inc. (MV2). Made with AI agents working in MV2's name.
"""dftdiag3 0.1.0 -- the dftdiag2 cutoff diagnostic, repeated with pslibrary PBEsol PAW files
(AMENDMENT-HPIMD-0.9.1).

hydride-quantum-stability. dftdiag2-v1 graded the GBRV ultrasoft PBEsol set NOT USABLE by rule 1
of AMENDMENT-HPIMD-0.9 (no cutoff of 40/60/80 Ry within 1 meV/atom of the 120 Ry energy). As that
amendment requires, the next reserve set is tested with the SAME rules: pslibrary PBEsol PAW
(A. Dal Corso, Comput. Mater. Sci. 95, 337 (2014)), files from
https://pseudopotentials.quantum-espresso.org/upf_files/ .

Everything that computes is dftdiag2.py 0.1.0, fetched at commit 98bf224e and refused unless its
sha256 (after CRLF -> LF) is the value dftdiag2-v1 printed (88f8ad2e...): the same structures,
k-meshes, smearing, fresh basis at every point, ecutrho = 8 x ecutwfc, the same plan of 31 runs and
the same evaluate() with the same limits. Only the pseudopotential files differ.

New here:
  * prep: per element, the first file of PSL_CANDIDATES that the site serves and that is a PBEsol
    PAW UPF is used; its sha256 is RECORDED at this first fetch.
  * information only (never changes the 0.9 verdict): the "difference" numbers of
    AMENDMENT-HPIMD-0.9.1 sec 3 -- the Mg2IrH6 energy error with the fcc-Ir error at the same
    cutoff subtracted, per atom -- printed as DIAG3_DIFF / DIAG3_DIFF_VERDICT.

    python dftdiag3.py fetch
    python dftdiag3.py prep --out /out
    python dftdiag3.py run --out /out --budget-s 30000
Standard library only; needs pw.x on PATH for `run`.
"""
import argparse
import hashlib
import importlib
import json
import os
import sys
import time
import urllib.error
import urllib.request

VERSION = "0.1.0"
HERE = os.path.dirname(os.path.abspath(__file__))
D2_URL = ("https://raw.githubusercontent.com/munimtechnologies/hydride-quantum-stability/"
          "98bf224ed0d79d7fdb00fabdc2bc62c3b30a76b2/dftdiag2/dftdiag2.py")
D2_SHA256 = "88f8ad2e929f7a65b9ba79f0c7b5fdd56b5d724a2125a1b9abc4e9a9b04e7b18"
PSL_BASE = "https://pseudopotentials.quantum-espresso.org/upf_files/"
PSL_CANDIDATES = {"H": ["H.pbesol-kjpaw_psl.1.0.0.UPF", "H.pbesol-kjpaw_psl.0.1.UPF"],
                  "Mg": ["Mg.pbesol-spnl-kjpaw_psl.1.0.0.UPF", "Mg.pbesol-n-kjpaw_psl.0.3.0.UPF"],
                  "Ir": ["Ir.pbesol-n-kjpaw_psl.1.0.0.UPF", "Ir.pbesol-n-kjpaw_psl.0.2.3.UPF"]}
CANDIDATES = (40, 60, 80)
LIM_E_MEV, LIM_P_KBAR, LIM_PFD_KBAR, LIM_A0_FRAC = 1.0, 5.0, 20.0, 0.02
IR_A0_CHECK, MG_A0_CHECK = 3.84, 3.19
NAT = 9.0


def norm_sha(b):
    return hashlib.sha256(b.replace(b"\r\n", b"\n")).hexdigest()


def fetch():
    req = urllib.request.Request(D2_URL, headers={"User-Agent": "mv2-dftdiag3/0.1"})
    data = None
    for k in range(4):
        try:
            with urllib.request.urlopen(req, timeout=300) as fh:
                data = fh.read()
            break
        except Exception as exc:  # pragma: no cover - network
            print("download attempt %d failed: %r" % (k + 1, exc), flush=True)
            time.sleep(15 * (k + 1))
    if data is None:
        print("DIAG3_FETCH FAIL download")
        return 3
    sha = norm_sha(data)
    raw = hashlib.sha256(data).hexdigest()
    ok = D2_SHA256 in (sha, raw)
    print("DIAG3_FETCH dftdiag2.py sha256=%s raw_sha256=%s bytes=%d pinned=%s" % (sha, raw, len(data), ok))
    if not ok:
        return 3
    with open(os.path.join(HERE, "dftdiag2.py"), "wb") as fh:
        fh.write(data)
    rc = load_d2().fetch()
    print("DIAG3_FETCH %s" % ("OK" if rc == 0 else "FAIL dftdiag.py"))
    return rc


def load_d2():
    """Import the pinned dftdiag2 0.1.0 (refuses any other bytes)."""
    with open(os.path.join(HERE, "dftdiag2.py"), "rb") as fh:
        data = fh.read()
    if D2_SHA256 not in (norm_sha(data), hashlib.sha256(data).hexdigest()):
        raise RuntimeError("dftdiag2.py is not the pinned 0.1.0")
    if HERE not in sys.path:
        sys.path.insert(0, HERE)
    return importlib.import_module("dftdiag2")


def get_upf(fname):
    """File bytes, or None if the site does not serve it (a 403/404/410 is not retried)."""
    req = urllib.request.Request(PSL_BASE + fname, headers={"User-Agent": "mv2-dftdiag3/0.1"})
    for k in range(3):
        try:
            with urllib.request.urlopen(req, timeout=300) as fh:
                return fh.read()
        except urllib.error.HTTPError as exc:
            print("DIAG3_UPF_TRY %s HTTP %s" % (fname, exc.code), flush=True)
            if exc.code in (403, 404, 410):
                return None
        except Exception as exc:  # pragma: no cover - network
            print("DIAG3_UPF_TRY %s attempt %d failed: %r" % (fname, k + 1, exc), flush=True)
        time.sleep(20 * (k + 1))
    return None


def looks_like_pbesol_paw(data):
    u = data[:80000].decode("utf-8", "replace").upper()
    is_upf = "<UPF" in u or "<PP_HEADER" in u
    is_paw = 'PSEUDO_TYPE="PAW"' in u.replace(" ", "") or "PROJECTOR AUGMENTED" in u or "KJPAW" in u \
        or 'IS_PAW="T"' in u.replace(" ", "") or 'IS_PAW=".TRUE."' in u.replace(" ", "")
    is_pbesol = "PBESOL" in u or "PSX" in u
    return is_upf and is_paw and is_pbesol


def prep(out, get=get_upf, d2=None, dd=None):
    if d2 is None:
        d2 = load_d2()
    if dd is None:
        dd = d2.load_dd()
    pdir = os.path.join(out, "pseudo")
    os.makedirs(pdir, exist_ok=True)
    info = {}
    for el in ("H", "Mg", "Ir"):
        chosen = None
        for fname in PSL_CANDIDATES[el]:
            data = get(fname)
            if data is None:
                print("DIAG3_UPF_TRY %s %s not served" % (el, fname), flush=True)
                continue
            if not looks_like_pbesol_paw(data):
                print("DIAG3_UPF_TRY %s %s rejected: not a PBEsol PAW UPF (%d bytes)" % (
                    el, fname, len(data)), flush=True)
                continue
            chosen = (fname, data)
            break
        if chosen is None:
            print("DIAG3_PREP FAIL no usable file for %s" % el)
            return 3
        fname, data = chosen
        try:
            hdr = d2.upf_info(data.decode("utf-8", "replace"), dd)
        except Exception as exc:
            hdr = {"header_error": repr(exc)}
        sha = hashlib.sha256(data).hexdigest()
        info[el] = {"file": fname, "url": PSL_BASE + fname, "sha256": sha, "bytes": len(data),
                    "header": hdr, "choice_index": PSL_CANDIDATES[el].index(fname)}
        print("DIAG3_UPF %s file=%s sha256=%s bytes=%d (PIN RECORDED at first fetch) header=%s" % (
            el, fname, sha, len(data), json.dumps(hdr, sort_keys=True, default=str)[:300]), flush=True)
        with open(os.path.join(pdir, "%s.upf" % el), "wb") as fh:
            fh.write(data)
    with open(os.path.join(out, "pseudo_info.json"), "w") as fh:
        json.dump(info, fh, indent=1, sort_keys=True, default=str)
    print("DIAG3_PREP OK")
    return 0


def _g(d, c):
    if d is None:
        return None
    v = d.get(c)
    return d.get(str(c)) if v is None else v


def diff_info(s):
    """Information-only difference numbers from a dftdiag2 summary dict (int or str keys)."""
    out = {"version": VERSION, "same_ref": False, "residual_meV_per_atom": {}, "cutoff": None,
           "verdict": "NONE", "fails": []}
    ra, rc = s.get("ref_ecut"), s.get("C_ref_ecut")
    out["same_ref"] = ra is not None and ra == rc
    if not out["same_ref"]:
        out["fails"].append("no common reference cutoff for Mg2IrH6 and fcc Ir")
        return out
    dA, dIr, dP = s.get("A_dE_meV_per_atom") or {}, s.get("C_Ir_dE_meV_per_atom") or {}, s.get("A_dP_kbar") or {}
    for c in sorted({int(k) for k in dA}):
        a, i = _g(dA, c), _g(dIr, c)
        if a is not None and i is not None:
            out["residual_meV_per_atom"][c] = (NAT * a - i) / NAT
    for c in CANDIDATES:
        r, p = out["residual_meV_per_atom"].get(c), _g(dP, c)
        if r is not None and p is not None and abs(r) <= LIM_E_MEV and abs(p) <= LIM_P_KBAR:
            out["cutoff"] = c
            break
    c = out["cutoff"]
    if c is None:
        out["fails"].append("no candidate cutoff with |residual| <= %g meV/atom and |dP| <= %g kbar"
                            % (LIM_E_MEV, LIM_P_KBAR))
        return out
    pfd, ps = _g(s.get("B_P_fd_kbar"), c), _g(s.get("A_P_kbar"), c)
    air, amg = _g(s.get("C_Ir_a0"), c), _g(s.get("D_Mg_a0"), c)
    if pfd is None or ps is None or abs(pfd - ps) > LIM_PFD_KBAR:
        out["fails"].append("rule3a: P_fd %s vs stress %s kbar at %d Ry" % (pfd, ps, c))
    if air is None or abs(air / IR_A0_CHECK - 1.0) > LIM_A0_FRAC:
        out["fails"].append("rule3b: fcc Ir a0 %s A" % air)
    if amg is None or abs(amg / MG_A0_CHECK - 1.0) > LIM_A0_FRAC:
        out["fails"].append("rule3c: hcp Mg a0 %s A" % amg)
    if not s.get("rule4_all_pbesol"):
        out["fails"].append("rule4: not every converged run used PBEsol")
    out["verdict"] = "USABLE FOR DIFFERENCES" if not out["fails"] else "SUSPECT"
    return out


def diff_lines(s, d):
    res = {str(k): round(v, 4) for k, v in d["residual_meV_per_atom"].items()}
    return ["DIAG3_VERDICT_0.9 %s cutoff=%s (rules of AMENDMENT-HPIMD-0.9, unchanged)" % (
                s.get("verdict"), s.get("rule1_cutoff")),
            "DIAG3_DIFF residual_meV_per_atom=%s (Mg2IrH6 error minus fcc-Ir error, per atom of 9)"
            % json.dumps(res, sort_keys=True),
            "DIAG3_DIFF_VERDICT %s cutoff=%s fails=%s (information only)" % (
                d["verdict"], d["cutoff"], json.dumps(d["fails"]))]


def run(out, budget_s, pw="pw.x"):
    d2 = load_d2()
    rc = d2.run(out, budget_s, pw)
    with open(os.path.join(out, "diag2.json")) as fh:
        doc = json.load(fh)
    s = doc["summary"]
    d = diff_info(s)
    lines = diff_lines(s, d)
    with open(os.path.join(out, "diag3.json"), "w") as fh:
        json.dump({"dftdiag3": VERSION, "dftdiag2": doc.get("dftdiag2"), "verdict_0.9": s.get("verdict"),
                   "rule1_cutoff": s.get("rule1_cutoff"), "fails_0.9": s.get("fails"), "diff": d},
                  fh, indent=1, sort_keys=True, default=str)
    with open(os.path.join(out, "diag3.txt"), "w") as fh:
        fh.write("\n".join(lines) + "\n")
    for ln in lines:
        print(ln, flush=True)
    print("DIAG3_DONE rc=%s" % rc, flush=True)
    return rc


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
