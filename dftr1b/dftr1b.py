# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Munim, Inc. (MV2). Made with AI agents working in MV2's name.
"""dftr1b 0.1.0 -- the completion run of AMENDMENT-HPIMD-0.9.2b.

hydride-quantum-stability. The four dftr1 0.1.0 jobs of AMENDMENT-HPIMD-0.9.2 all relaxed and
gave their 80 Ry energies, but the 100 Ry GBRV repeat of the two 16-18 atom cells (Mg2IrH5-Cc,
Mg2IrH6-Amm2) was killed by the 2 GB memory cap (pw.x estimated > 2.16 and > 2.40 GB), so R1 and A1
were graded NOT GRADABLE (NOTE-HPIMD-0.9.2a). This script re-runs exactly those two inputs, byte
for byte as the killed runs wrote them, under a larger memory cap, and then applies the unchanged
grade function of dftr1 0.1.0.

    python dftr1b.py fetch
    python dftr1b.py prep --pseudo-root /work/pseudo --out /out
    python dftr1b.py run --struct Mg2IrH5-Cc --out /out --limit-s 14400
    python dftr1b.py run --struct Mg2IrH6-Amm2 --out /out --limit-s 14400
    python dftr1b.py grade --out /out

What is checked before anything runs (fetch): dftr1.py is the file of commit 09c1809f (sha256 as
printed by the order guard of all four dftr1 jobs); the four r1_*.json on main carry exactly the
energies frozen below; for the two cells, the committed 80 Ry output ends in the frozen energy and
the committed 100 Ry input equals the 80 Ry input with only prefix, ecutwfc and ecutrho changed.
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
import urllib.error
import urllib.request

VERSION = "0.1.0"
AMENDMENT = "AMENDMENT-HPIMD-0.9.2b"
HERE = os.path.dirname(os.path.abspath(__file__))
REPO_RAW = "https://raw.githubusercontent.com/munimtechnologies/hydride-quantum-stability/"
DFTR1_COMMIT = "09c1809f4f144967ae3787905463523809388477"
# sha256 (after CRLF -> LF) of dftr1/dftr1.py, printed as "ORDER OK ... main=" by all four jobs.
DFTR1_SHA256_LF = "389ffcd4ce4ce8d65b3a7f91395eb58b0ae46b98ba30d7af593d6781b49576e6"

STRUCTS = ("Mg2IrH6-Fm-3m", "Mg2IrH6-Amm2", "Mg2IrH5-Cc", "Mg2IrH7-R-3m")
MISSING = ("Mg2IrH5-Cc", "Mg2IrH6-Amm2")          # the two 100 Ry energies this run supplies
JOBDIR = {"Mg2IrH6-Fm-3m": "dftr1-fm3m-v1", "Mg2IrH6-Amm2": "dftr1-amm2-v1",
          "Mg2IrH5-Cc": "dftr1-cc-v1", "Mg2IrH7-R-3m": "dftr1-r3m-v1"}
N_FU = {"Mg2IrH6-Fm-3m": 1, "Mg2IrH6-Amm2": 2, "Mg2IrH5-Cc": 2, "Mg2IrH7-R-3m": 1}
# Total energies (Ry per cell) of the dftr1 v1 jobs, frozen in NOTE-HPIMD-0.9.2a. None = killed.
FROZEN_RY = {
    "Mg2IrH6-Fm-3m": {"gbrv80": -438.99304556, "gbrv100": -438.9938945, "psl100": -999.66285266},
    "Mg2IrH7-R-3m": {"gbrv80": -440.1843185, "gbrv100": -440.18516267, "psl100": -1000.85479335},
    "Mg2IrH5-Cc": {"gbrv80": -875.76302565, "gbrv100": None, "psl100": -1997.10225072},
    "Mg2IrH6-Amm2": {"gbrv80": -877.99859852, "gbrv100": None, "psl100": -1999.33901772},
}
RY_EV = 13.605693122994          # same constant as dftr1.RY_EV
SUBS = (("prefix = 'e_gbrv80'", "prefix = 'e_gbrv100'"),
        ("ecutwfc = 80.0", "ecutwfc = 100.0"),
        ("ecutrho = 640.0", "ecutrho = 800.0"))
PSEUDO_DIR = "/work/pseudo/gbrv"  # the absolute path written in the frozen inputs


# ----------------------------------------------------------------------------- small pure helpers
def lf(data):
    return data.replace(b"\r\n", b"\n")


def sha_lf(data):
    return hashlib.sha256(lf(data)).hexdigest()


def to100(text80):
    """The 100 Ry input that dftr1 0.1.0 writes for the same structure: the 80 Ry input with
    exactly three one-line changes. Raises if any of the three lines is not there exactly once."""
    out = text80
    for a, b in SUBS:
        if out.count(a) != 1:
            raise ValueError("expected exactly one %r, found %d" % (a, out.count(a)))
        out = out.replace(a, b)
    return out


def energy_ry(text):
    m = re.findall(r"^!\s+total energy\s+=\s+(-?\d+\.\d+)\s+Ry", text, re.M)
    return float(m[-1]) if m else None


def scf_ok(text):
    return ("JOB DONE." in text and "convergence NOT achieved" not in text
            and energy_ry(text) is not None)


def pressure_kbar(text):
    m = re.findall(r"P=\s*(-?\d+\.\d+)", text)
    return float(m[-1]) if m else None


def est_ram(text):
    m = re.search(r"Estimated max dynamical RAM per process >\s+([\d.]+)\s+(\w+)", text)
    return ("%s %s" % (m.group(1), m.group(2))) if m else None


def same(a, b):
    """Frozen value against a parsed one (both Ry, 8 decimals printed by pw.x)."""
    if a is None or b is None:
        return a is None and b is None
    return abs(float(a) - float(b)) < 5e-9


def per_fu_ev(name, e_ry):
    return e_ry * RY_EV / N_FU[name]


def orderings_from_ry(table, fam):
    """dT and dA (meV per atom of Mg2IrH6) from a {struct: {fam: Ry per cell}} table; the formulas
    of dftr1.orderings. Used by the tests and for the information lines only."""
    e = {k: per_fu_ev(k, v[fam]) for k, v in table.items() if v.get(fam) is not None}
    out = {}
    if "Mg2IrH6-Fm-3m" in e and "Mg2IrH6-Amm2" in e:
        out["dA"] = 1000.0 * (e["Mg2IrH6-Fm-3m"] - e["Mg2IrH6-Amm2"]) / 9.0
    if all(k in e for k in ("Mg2IrH6-Fm-3m", "Mg2IrH5-Cc", "Mg2IrH7-R-3m")):
        tie = 0.5 * (e["Mg2IrH5-Cc"] + e["Mg2IrH7-R-3m"])
        out["dT"] = 1000.0 * (e["Mg2IrH6-Fm-3m"] - tie) / 9.0
    return out


def merge(docs, completions, ry_ev=RY_EV):
    """Put the completion energies into copies of the frozen r1 documents. Only an ok completion
    with an energy is used; anything else leaves the 100 Ry energy missing (-> NOT GRADABLE)."""
    out = json.loads(json.dumps(docs))
    for name in MISSING:
        b = completions.get(name) or {}
        if b.get("ok") and b.get("energy_ry") is not None and name in out:
            nfu = out[name].get("n_fu", N_FU[name])
            out[name].setdefault("energies", {})["gbrv100"] = {
                "ok": True, "energy_ry": b["energy_ry"],
                "ev_per_fu": b["energy_ry"] * ry_ev / nfu,
                "pressure_kbar": b.get("pressure_kbar"),
                "from": "dftr1b %s (%s)" % (VERSION, AMENDMENT)}
    return out


# ----------------------------------------------------------------------------- fetch
def _get(url, tries=4, ua="mv2-dftr1b/0.1 (open research)"):
    req = urllib.request.Request(url, headers={"User-Agent": ua, "Cache-Control": "no-cache"})
    for k in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=300) as fh:
                return fh.read()
        except urllib.error.HTTPError as exc:
            print("download %s HTTP %s" % (url, exc.code), flush=True)
            if exc.code in (403, 404, 410):
                return None
        except Exception as exc:  # pragma: no cover - network
            print("download attempt %d of %s failed: %r" % (k + 1, url, exc), flush=True)
        time.sleep(15 * (k + 1))
    return None


def check_r1_doc(name, doc):
    """List of problems (empty = the committed r1 document is the frozen one)."""
    bad = []
    if doc.get("struct") != name:
        bad.append("struct is %r" % doc.get("struct"))
    if doc.get("status") != "done":
        bad.append("status is %r" % doc.get("status"))
    if doc.get("relax_converged") is not True:
        bad.append("relax_converged is %r" % doc.get("relax_converged"))
    if doc.get("n_fu") != N_FU[name]:
        bad.append("n_fu is %r" % doc.get("n_fu"))
    for fam, want in sorted(FROZEN_RY[name].items()):
        got = doc.get("energies", {}).get(fam, {}).get("energy_ry")
        if not same(want, got):
            bad.append("%s energy_ry %r, frozen %r" % (fam, got, want))
    return bad


def check_inputs(name, in80, out80, in100):
    """List of problems for one of the two cells (texts, LF line ends)."""
    bad = []
    if not same(FROZEN_RY[name]["gbrv80"], energy_ry(out80)):
        bad.append("80 Ry output ends in %r, frozen %r" % (energy_ry(out80), FROZEN_RY[name]["gbrv80"]))
    if not scf_ok(out80):
        bad.append("80 Ry output is not a finished scf")
    try:
        if to100(in80) != in100:
            bad.append("100 Ry input is not the 80 Ry input with the three cutoff lines changed")
    except ValueError as exc:
        bad.append("80 Ry input: %s" % exc)
    if ("pseudo_dir = '%s'" % PSEUDO_DIR) not in in100:
        bad.append("pseudo_dir is not %s" % PSEUDO_DIR)
    if "calculation = 'scf'" not in in100:
        bad.append("not an scf input")
    return bad


def fetch(get=_get, dest=HERE):
    rc = 0
    stamp = "?t=%d" % int(time.time())
    data = get(REPO_RAW + DFTR1_COMMIT + "/dftr1/dftr1.py")
    if data is None or sha_lf(data) != DFTR1_SHA256_LF:
        print("R1B_FETCH FAIL dftr1.py @ %s sha256_lf=%s" % (
            DFTR1_COMMIT[:8], None if data is None else sha_lf(data)), flush=True)
        return 3
    with open(os.path.join(dest, "dftr1.py"), "wb") as fh:
        fh.write(lf(data))
    print("R1B_FETCH OK dftr1.py @ %s sha256_lf=%s" % (DFTR1_COMMIT[:8], sha_lf(data)), flush=True)
    fro = os.path.join(dest, "frozen")
    os.makedirs(fro, exist_ok=True)
    for name in STRUCTS:
        base = REPO_RAW + "main/results/" + JOBDIR[name] + "/"
        raw = get(base + "r1_%s.json" % name + stamp)
        if raw is None:
            print("R1B_FETCH FAIL r1_%s.json download" % name, flush=True)
            rc = 3
            continue
        try:
            bad = check_r1_doc(name, json.loads(raw.decode("utf-8")))
        except Exception as exc:
            bad = ["unreadable: %r" % exc]
        print("R1B_FETCH %s r1_%s.json sha256_lf=%s %s" % (
            "OK" if not bad else "FAIL", name, sha_lf(raw), "; ".join(bad)), flush=True)
        if bad:
            rc = 3
            continue
        with open(os.path.join(fro, "r1_%s.json" % name), "wb") as fh:
            fh.write(lf(raw))
        if name not in MISSING:
            continue
        q = base + "qe/" + name + "/"
        parts = {}
        for key, rel in (("in80", "e_gbrv80/pw.in"), ("out80", "e_gbrv80/pw.out"),
                         ("in100", "e_gbrv100/pw.in")):
            parts[key] = get(q + rel + stamp)
        if any(v is None for v in parts.values()):
            print("R1B_FETCH FAIL %s inputs download %s" % (
                name, [k for k, v in parts.items() if v is None]), flush=True)
            rc = 3
            continue
        txt = {k: lf(v).decode("utf-8", errors="replace") for k, v in parts.items()}
        bad = check_inputs(name, txt["in80"], txt["out80"], txt["in100"])
        print("R1B_FETCH %s %s in80=%s out80=%s in100=%s %s" % (
            "OK" if not bad else "FAIL", name, sha_lf(parts["in80"]), sha_lf(parts["out80"]),
            sha_lf(parts["in100"]), "; ".join(bad)), flush=True)
        if bad:
            rc = 3
            continue
        os.makedirs(os.path.join(fro, name), exist_ok=True)
        with open(os.path.join(fro, name, "pw.in"), "wb") as fh:
            fh.write(lf(parts["in100"]))
    print("R1B_FETCH_DONE %s" % ("OK" if rc == 0 else "FAIL"), flush=True)
    return rc


def load_dftr1(where=HERE):
    """Import the pinned dftr1 0.1.0 (refuses any other bytes)."""
    with open(os.path.join(where, "dftr1.py"), "rb") as fh:
        data = fh.read()
    if sha_lf(data) != DFTR1_SHA256_LF:
        raise RuntimeError("dftr1.py is not the pinned file")
    if where not in sys.path:
        sys.path.insert(0, where)
    return importlib.import_module("dftr1")


# ----------------------------------------------------------------------------- run
def run(name, out, limit_s, pw="pw.x", where=HERE):
    if name not in MISSING:
        raise SystemExit("dftr1b only runs %s" % (MISSING,))
    src = os.path.join(where, "frozen", name, "pw.in")
    with open(src, "rb") as fh:
        data = fh.read()
    lost = [el for el in ("H", "Mg", "Ir") if not os.path.isfile(os.path.join(PSEUDO_DIR, el + ".upf"))]
    if lost:
        print("R1B_RUN %s FAIL pseudopotentials missing in %s: %s" % (name, PSEUDO_DIR, lost), flush=True)
        return 3
    d = os.path.join(out, "qe", name, "e_gbrv100")
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "pw.in"), "wb") as fh:
        fh.write(data)
    t1 = time.time()
    with open(os.path.join(d, "pw.in")) as fi, open(os.path.join(d, "pw.out"), "w") as fo:
        try:
            rc = subprocess.run([pw], stdin=fi, stdout=fo, stderr=subprocess.STDOUT, cwd=d,
                                timeout=limit_s).returncode
        except subprocess.TimeoutExpired:
            rc = "out of time"
    with open(os.path.join(d, "pw.out"), errors="replace") as fh:
        text = fh.read()
    shutil.rmtree(os.path.join(d, "tmp"), ignore_errors=True)
    e = energy_ry(text)
    ok = rc == 0 and scf_ok(text) and e is not None
    doc = {"dftr1b": VERSION, "amendment": AMENDMENT, "struct": name, "tag": "e_gbrv100",
           "input_sha256_lf": sha_lf(data), "rc": rc, "seconds": round(time.time() - t1, 1),
           "job_done": "JOB DONE." in text, "scf_ok": scf_ok(text), "ok": ok, "energy_ry": e,
           "ev_per_fu": per_fu_ev(name, e) if ok else None, "pressure_kbar": pressure_kbar(text),
           "estimated_ram": est_ram(text),
           "frozen_gbrv80_ry": FROZEN_RY[name]["gbrv80"],
           "shift_80_to_100_meV_per_fu": (1000.0 * (per_fu_ev(name, e) - per_fu_ev(
               name, FROZEN_RY[name]["gbrv80"]))) if ok else None}
    tmp = os.path.join(out, "r1b_%s.json.tmp" % name)
    with open(tmp, "w") as fh:
        json.dump(doc, fh, indent=1, sort_keys=True, default=str)
    os.replace(tmp, os.path.join(out, "r1b_%s.json" % name))
    print("R1B_RUN %s rc=%s s=%.0f ok=%s E=%s Ry P=%s kbar ram=%s shift=%s meV/fu" % (
        name, rc, doc["seconds"], ok, e, doc["pressure_kbar"], doc["estimated_ram"],
        doc["shift_80_to_100_meV_per_fu"]), flush=True)
    return 0


# ----------------------------------------------------------------------------- grade
def grade(out, where=HERE):
    d1 = load_dftr1(where)
    docs, completions = {}, {}
    for name in STRUCTS:
        with open(os.path.join(where, "frozen", "r1_%s.json" % name)) as fh:
            docs[name] = json.load(fh)
    for name in MISSING:
        p = os.path.join(out, "r1b_%s.json" % name)
        if os.path.isfile(p):
            with open(p) as fh:
                completions[name] = json.load(fh)
        else:
            completions[name] = {"ok": False, "why": "no completion file"}
    g = d1.grade(merge(docs, completions, d1.RY_EV))
    g["dftr1b"] = VERSION
    g["amendment"] = AMENDMENT
    g["grade_names"] = {"R1": "R1 (completed, 0.9.2b)", "A1": "A1 (completed, 0.9.2b)"}
    g["first_pass_grades"] = {"R1": "NOT GRADABLE", "A1": "NOT GRADABLE",
                              "why": "energy missing (100 Ry repeat killed by the 2 GB memory cap)"}
    g["completion"] = completions
    g["shift_80_to_100_meV_per_fu"] = {
        "Mg2IrH6-Fm-3m": 1000.0 * (per_fu_ev("Mg2IrH6-Fm-3m", FROZEN_RY["Mg2IrH6-Fm-3m"]["gbrv100"])
                                   - per_fu_ev("Mg2IrH6-Fm-3m", FROZEN_RY["Mg2IrH6-Fm-3m"]["gbrv80"])),
        "Mg2IrH7-R-3m": 1000.0 * (per_fu_ev("Mg2IrH7-R-3m", FROZEN_RY["Mg2IrH7-R-3m"]["gbrv100"])
                                  - per_fu_ev("Mg2IrH7-R-3m", FROZEN_RY["Mg2IrH7-R-3m"]["gbrv80"]))}
    for name in MISSING:
        g["shift_80_to_100_meV_per_fu"][name] = completions[name].get("shift_80_to_100_meV_per_fu")
    with open(os.path.join(out, "grade_r1b.json"), "w") as fh:
        json.dump(g, fh, indent=1, sort_keys=True, default=str)
    for ln in d1.grade_lines(g):
        print(ln, flush=True)
    print("R1B_GRADE R1=%s A1=%s (%s; first pass NOT GRADABLE, energy missing)" % (
        g["R1"], g["A1"], AMENDMENT), flush=True)
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=("fetch", "prep", "run", "grade"))
    ap.add_argument("--out", default="/out")
    ap.add_argument("--pseudo-root", default="/work/pseudo")
    ap.add_argument("--struct")
    ap.add_argument("--limit-s", type=float, default=14400.0)
    ap.add_argument("--pw", default="pw.x")
    a = ap.parse_args(argv)
    if a.mode == "fetch":
        return fetch()
    os.makedirs(a.out, exist_ok=True)
    if a.mode == "prep":
        return load_dftr1().prep(a.pseudo_root, a.out)
    if a.mode == "run":
        return run(a.struct, a.out, a.limit_s, a.pw)
    return grade(a.out)


if __name__ == "__main__":
    sys.exit(main())
