# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Munim, Inc. (MV2). Made with AI agents working in MV2's name.
"""dftr1 0.1.0 -- the R1 re-run of AMENDMENT-HPIMD-0.9.2 (case 3 of AMENDMENT-HPIMD-0.9.1:
GBRV ultrasoft PBEsol at 80 Ry, dual 8, final energies repeated at 100 Ry), plus the new
pre-registered polymorph check A1 (cubic Mg2IrH6 against Amm2) and an information-only
pslibrary PAW cross-check at 100 Ry.

hydride-quantum-stability. One structure per job, so the four structures run on different
machines in parallel. Everything that builds a Quantum ESPRESSO input or reads an output is reused
unchanged from dftzpe_core.py 0.1.1 (commit 86e7132e) and mlorder_core.py 0.1.0 (commit 4fe1ffc7),
fetched and refused unless their git blob sha1 and size match the values the dftzpe-insp1 run
recorded. Only the cutoff (module constants ECUTWFC / ECUTRHO, set for each input and restored),
the pseudopotential files and, for the Amm2 polymorph that 0.7 did not run, a symmetry-friendly
cell orientation are new.

    python dftr1.py fetch
    python dftr1.py prep --pseudo-root /work/pseudo --out /out
    python dftr1.py run --struct Mg2IrH5-Cc --pseudo-root /work/pseudo --out /out --budget-s 41000 \
        [--t0-file /out/t0.txt --job-minutes 720]
    python dftr1.py grade --inputs r1_*.json --out grade.json

Steps of `run` for one structure: vc-relax at 80 Ry from the Dolui et al. PBEsol cell (relax1),
a second vc-relax from its result in a fresh plane-wave basis (relax2; its convergence is the
"converged" of AMENDMENT-0.7), then dense-k scf energies at 80 Ry (primary), 100 Ry (repeat) and,
if time is left, pslibrary PAW at 100 Ry (cross-check, information only).
Standard library only; needs pw.x on PATH for `run`. Pseudopotential files are third-party and are
kept outside /out (never published); only their sha256 values are.
"""
import argparse
import hashlib
import importlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request

VERSION = "0.1.0"
HERE = os.path.dirname(os.path.abspath(__file__))
RAW = "https://raw.githubusercontent.com/munimtechnologies/hydride-quantum-stability/"
# name -> (commit, git blob sha1, size): the values printed as PIN_CODE OK by dftzpe-insp1 and in
# AMENDMENT-HPIMD-0.7 section 2.
PINS = {"dftzpe_core.py": ("86e7132e08560b119ab5a9f038c0720efa2df5cc",
                           "74b49a90b98cf848a74ac88f35f25ddab5d048a4", 16101),
        "mlorder_core.py": ("4fe1ffc76d9beab29a21f0ab8457e202e33e65b7",
                            "17d5c5d67266d0b8d799ff3ab11d56fa710a6d19", 11083)}

# Pseudopotentials, sha256 recorded at first fetch by dftdiag2-v1 (GBRV) and dftdiag3-v1 (pslibrary).
GBRV_BASE = "https://www.physics.rutgers.edu/gbrv/"
GBRV = {"H": ("h_pbesol_v1.4.uspp.F.UPF",
              "1310b70cf1198e74c0cb4c66ba23a337b7a19584090507a758a19ddb2b415f48"),
        "Mg": ("mg_pbesol_v1.4.uspp.F.UPF",
               "09bed4073b6c51cc09a8c19b1b2a5c32b900310386dd3f9173e1ec754b46325d"),
        "Ir": ("ir_pbesol_v1.2.uspp.F.UPF",
               "7da93d6e375c4aa35c7fe3b47b23c1beb9164bb0e81f3f5e3fd9b78275b4c835")}
PSL_BASE = "https://pseudopotentials.quantum-espresso.org/upf_files/"
PSL = {"H": ("H.pbesol-kjpaw_psl.0.1.UPF",
             "661df1285534b12d58f2dc0340361cac2f8e14f67cd4a533da54fa43a30449bb"),
       "Mg": ("Mg.pbesol-spnl-kjpaw_psl.1.0.0.UPF",
              "ecd77be55cbec4cb1ae6af21fb88f65700173a1128a42ad94e74572214e4cd9d"),
       "Ir": ("Ir.pbesol-n-kjpaw_psl.0.2.3.UPF",
              "222391d26b6eceebdd5c55403a10582435ccbc9bb8058bc5fc6f34865beb958b")}

LABEL = "pseudopotential gate: rule 1d, post hoc for GBRV"
STRUCTS = ("Mg2IrH6-Fm-3m", "Mg2IrH6-Amm2", "Mg2IrH5-Cc", "Mg2IrH7-R-3m")
R1_SET = ("Mg2IrH6-Fm-3m", "Mg2IrH5-Cc", "Mg2IrH7-R-3m")
A1_SET = ("Mg2IrH6-Fm-3m", "Mg2IrH6-Amm2")
# k-meshes (unshifted). The three R1 structures keep the AMENDMENT-0.7 meshes (relax = phonon mesh).
K_RELAX = {"Mg2IrH6-Fm-3m": (6, 6, 6), "Mg2IrH5-Cc": (3, 3, 2), "Mg2IrH7-R-3m": (4, 4, 4),
           "Mg2IrH6-Amm2": (3, 4, 4)}
K_E = {"Mg2IrH6-Fm-3m": (10, 10, 10), "Mg2IrH5-Cc": (5, 5, 4), "Mg2IrH7-R-3m": (7, 7, 7),
       "Mg2IrH6-Amm2": (5, 7, 7)}
ECUT = 80.0
ECUT_REPEAT = 100.0
DUAL = 8.0
# Frozen limits.
LIM_REPEAT_MEV = 1.0          # |d(100 Ry) - d(80 Ry)| allowed (AMENDMENT-0.9.1 sec 4)
R1_WINDOW_MEV = 15.0          # AMENDMENT-0.7 sec 3
A1_MARGIN_MEV = 1.0           # same sign margin as C3 (AMENDMENT-0.6)
DOLUI_DT, DOLUI_DA, GI_DT = 60.66, 10.76, 89.75
RY_EV = 13.605693122994


# ----------------------------------------------------------------------------- pins
def git_blob_sha1(data):
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def _get(url, tries=4, ua="mv2-dftr1/0.1 (open research)"):
    req = urllib.request.Request(url, headers={"User-Agent": ua})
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


def fetch(get=_get, dest=HERE):
    rc = 0
    for name, (commit, blob, size) in sorted(PINS.items()):
        data = get(RAW + commit + "/" + name)
        if data is None:
            print("R1_FETCH FAIL %s download" % name, flush=True)
            rc = 3
            continue
        got = git_blob_sha1(data)
        ok = got == blob and len(data) == size
        print("R1_FETCH %s %s @ %s blob=%s size=%d sha256=%s" % (
            "OK" if ok else "FAIL", name, commit[:8], got, len(data),
            hashlib.sha256(data).hexdigest()), flush=True)
        if not ok:
            rc = 3
            continue
        with open(os.path.join(dest, name), "wb") as fh:
            fh.write(data)
    return rc


def load(where=HERE):
    """Import the pinned mlorder_core and dftzpe_core (refuses any other bytes)."""
    for name, (_, blob, size) in PINS.items():
        with open(os.path.join(where, name), "rb") as fh:
            data = fh.read()
        if git_blob_sha1(data) != blob or len(data) != size:
            raise RuntimeError("%s is not the pinned file" % name)
    if where not in sys.path:
        sys.path.insert(0, where)
    mc = importlib.import_module("mlorder_core")
    dz = importlib.import_module("dftzpe_core")
    return mc, dz


# ----------------------------------------------------------------------------- prep
def prep(pseudo_root, out, get=_get):
    """GBRV files are required (rc 3 if any is missing or has other bytes); pslibrary files are
    optional (the cross-check is skipped without them)."""
    info = {"gbrv": {}, "psl": {}}
    rc = 0
    for fam, base, table in (("gbrv", GBRV_BASE, GBRV), ("psl", PSL_BASE, PSL)):
        d = os.path.join(pseudo_root, fam)
        os.makedirs(d, exist_ok=True)
        for el, (fname, pin) in sorted(table.items()):
            data = get(base + fname)
            sha = hashlib.sha256(data).hexdigest() if data is not None else None
            ok = sha == pin
            info[fam][el] = {"file": fname, "sha256": sha, "pinned": pin, "ok": ok,
                             "bytes": None if data is None else len(data)}
            print("R1_UPF %s %s %s sha256=%s %s" % (fam, el, fname, sha, "PIN OK" if ok else "PIN FAIL"),
                  flush=True)
            if ok:
                with open(os.path.join(d, el + ".upf"), "wb") as fh:
                    fh.write(data)
            elif fam == "gbrv":
                rc = 3
    info["psl_ok"] = all(v["ok"] for v in info["psl"].values())
    with open(os.path.join(out, "pseudo_info.json"), "w") as fh:
        json.dump(info, fh, indent=1, sort_keys=True)
    print("R1_PREP %s gbrv=%s psl=%s" % ("OK" if rc == 0 else "FAIL",
                                         all(v["ok"] for v in info["gbrv"].values()), info["psl_ok"]),
          flush=True)
    return rc


# ----------------------------------------------------------------------------- inputs
def amm2_rows(cp):
    """Cell rows for the Amm2 primitive cell (b = c, beta = gamma = 90): a along x, b and c mirror
    images under y <-> z, so QE's fixed-axis finder sees the mirror x -> -x and the plane y = z.
    Same lengths, angles and handedness as the .res cell; crystal coordinates unchanged."""
    a, b, c, al, be, ga = cp
    if abs(b - c) > 1e-6 * b or abs(be - 90.0) > 1e-6 or abs(ga - 90.0) > 1e-6:
        return None
    th = math.radians((90.0 - al) / 2.0)
    p, q = math.cos(th), math.sin(th)
    return ((a, 0.0, 0.0), (0.0, b * p, b * q), (0.0, c * q, c * p))


def cell_rows(mc, dz, name, cp):
    if name == "Mg2IrH6-Amm2":
        rows = amm2_rows(cp)
        return rows if rows is not None else mc.cell_from_par(*cp)
    return dz.qe_cell(name, cp)


def write_input(dz, calc, rows, atoms, kmesh, prefix, pseudo_dir, ecut):
    """dftzpe_core.pw_input with ecutwfc = ecut and ecutrho = DUAL * ecut; the module constants
    are restored afterwards."""
    old = (dz.ECUTWFC, dz.ECUTRHO)
    dz.ECUTWFC, dz.ECUTRHO = float(ecut), DUAL * float(ecut)
    try:
        txt = dz.pw_input(calc, rows, atoms, kmesh, prefix,
                          {el: el + ".upf" for el, _ in dz.SPECIES},
                          outdir="./tmp", pseudo_dir=pseudo_dir)
    finally:
        dz.ECUTWFC, dz.ECUTRHO = old
    if ("ecutwfc = %.1f" % ecut) not in txt or ("ecutrho = %.1f" % (DUAL * ecut)) not in txt:
        raise RuntimeError("cutoff lines not as intended")
    return txt


def xc_of(text):
    m = re.search(r"Exchange-correlation\s*=\s*([^\n]+)", text)
    return " ".join(m.group(1).split()) if m else None


def scf_ok(text):
    return ("JOB DONE." in text and "convergence NOT achieved" not in text
            and re.search(r"^!\s+total energy", text, re.M) is not None)


def n_scf(text):
    return len(re.findall(r"^!\s+total energy", text, re.M))


# ----------------------------------------------------------------------------- run
def run_pw(pw, d, deadline):
    left = deadline - time.time()
    if left < 60:
        return "out of time"
    with open(os.path.join(d, "pw.in")) as fi, open(os.path.join(d, "pw.out"), "w") as fo:
        try:
            return subprocess.run([pw], stdin=fi, stdout=fo, stderr=subprocess.STDOUT, cwd=d,
                                  timeout=left).returncode
        except subprocess.TimeoutExpired:
            return "out of time"


def deadline_from(budget_s, t0_file=None, job_minutes=None, margin_s=1200.0, now=None):
    now = time.time() if now is None else now
    dl = now + budget_s
    if t0_file and job_minutes:
        try:
            with open(t0_file) as fh:
                t0 = float(fh.read().split()[0])
            dl = min(dl, t0 + 60.0 * job_minutes - margin_s)
        except Exception as exc:
            print("R1RUN_T0 unreadable (%r); budget only" % exc, flush=True)
    return dl


def run(name, out, budget_s, pseudo_root, pw="pw.x", t0_file=None, job_minutes=None):
    if name not in STRUCTS:
        raise SystemExit("unknown structure " + name)
    mc, dz = load()
    t_start = time.time()
    deadline = deadline_from(budget_s, t0_file, job_minutes)
    s = mc.structures()[name]
    nat, nfu = len(s["atoms"]), mc.n_fu(s)
    res = {"dftr1": VERSION, "dftzpe_core": dz.VERSION, "mlorder_core": mc.VERSION, "struct": name,
           "nat": nat, "n_fu": nfu, "k_relax": list(K_RELAX[name]), "k_e": list(K_E[name]),
           "ecut_ry": ECUT, "ecut_repeat_ry": ECUT_REPEAT, "dual": DUAL, "label": LABEL,
           "smearing": "mv 0.02 Ry", "steps": {}, "energies": {}, "status": "started"}
    path = os.path.join(out, "r1_%s.json" % name)

    def save():
        tmp = path + ".tmp"
        with open(tmp, "w") as fh:
            json.dump(res, fh, indent=1, sort_keys=True, default=str)
        os.replace(tmp, path)

    gb = os.path.abspath(os.path.join(pseudo_root, "gbrv"))
    ps = os.path.abspath(os.path.join(pseudo_root, "psl"))

    def step(tag, calc, rows, atoms, kmesh, ecut, pdir):
        d = os.path.join(out, "qe", name, tag)
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "pw.in"), "w") as fh:
            fh.write(write_input(dz, calc, rows, atoms, kmesh, tag, pdir, ecut))
        t1 = time.time()
        rc = run_pw(pw, d, deadline)
        p = os.path.join(d, "pw.out")
        text = open(p, errors="replace").read() if os.path.exists(p) else ""
        shutil.rmtree(os.path.join(d, "tmp"), ignore_errors=True)
        e = dz.energy_ry(text)
        info = {"rc": rc, "seconds": round(time.time() - t1, 1), "ecut_ry": ecut,
                "kmesh": list(kmesh), "job_done": dz.job_done(text), "scf_ok": scf_ok(text),
                "n_scf": n_scf(text), "energy_ry": e, "pressure_kbar": dz.pressure_kbar(text),
                "qe_sym_ops": dz.qe_sym_ops(text), "xc": xc_of(text)}
        if calc == "vc-relax":
            info["converged"] = dz.relax_converged(text)
        res["steps"][tag] = info
        save()
        print("R1RUN_STEP %s %s rc=%s s=%.0f done=%s conv=%s E=%s Ry P=%s kbar sym=%s nscf=%d" % (
            name, tag, rc, info["seconds"], info["job_done"], info.get("converged", info["scf_ok"]),
            e, info["pressure_kbar"], info["qe_sym_ops"], info["n_scf"]), flush=True)
        return info, text

    rows0 = cell_rows(mc, dz, name, s["cellpar"])
    res["orientation"] = {"rows_angstrom": [list(r) for r in rows0], "cellpar": dz.cellpar(rows0)}
    try:
        res["orientation"]["pred_sym_ops"] = dz.count_sym_ops(rows0, s["atoms"])
    except Exception as exc:  # diagnostics only
        res["orientation"]["pred_sym_ops"] = "error %r" % exc
    save()

    # 1. vc-relax from the Dolui et al. structure.
    i1, t1 = step("relax1", "vc-relax", rows0, s["atoms"], K_RELAX[name], ECUT, gb)
    if i1["rc"] == "out of time":
        res["status"] = "out of time in relax1"
        save()
        return finish(res)
    try:
        rows1, atoms1 = dz.parse_last_structure(t1, nat)
    except Exception as exc:
        res["status"] = "relax1 gave no structure: %s" % exc
        save()
        return finish(res)

    # 2. vc-relax again from that result, in a fresh plane-wave basis.
    i2, t2 = step("relax2", "vc-relax", rows1, atoms1, K_RELAX[name], ECUT, gb)
    res["relax_converged"] = bool(i2.get("converged"))     # dftzpe_core.relax_converged, as in 0.7
    try:
        rows2, atoms2 = dz.parse_last_structure(t2, nat)
        res["structure_from"] = "relax2"
    except Exception as exc:
        rows2, atoms2 = rows1, atoms1
        res["structure_from"] = "relax1 (relax2 printed no structure: %s)" % exc
    cp = dz.cellpar(rows2)
    res["final"] = {"cellpar": cp, "volume_a3": mc.volume(mc.cell_from_par(*cp)),
                    "volume_dolui_a3": s["volume"],
                    "ir_h_before": mc.ir_h_coordination(s),
                    "ir_h_after": mc.ir_h_coordination({"cellpar": cp, "atoms": atoms2}),
                    "fresh_basis_pressure_kbar": i2["pressure_kbar"],
                    "rows_angstrom": [list(r) for r in rows2],
                    "atoms_crystal": [list(a) for a in atoms2]}
    save()
    print("R1RUN_RELAX %s converged=%s P_fresh=%s kbar V=%.3f (Dolui %.3f) A3 IrH %s -> %s" % (
        name, res["relax_converged"], i2["pressure_kbar"], res["final"]["volume_a3"], s["volume"],
        res["final"]["ir_h_before"], res["final"]["ir_h_after"]), flush=True)
    if i2["rc"] == "out of time":
        res["status"] = "out of time in relax2"
        save()
        return finish(res)

    # 3. dense-k energies: GBRV 80 Ry (primary), GBRV 100 Ry (repeat), pslibrary 100 Ry (cross-check).
    plan = [("gbrv80", ECUT, gb), ("gbrv100", ECUT_REPEAT, gb)]
    if all(os.path.isfile(os.path.join(ps, el + ".upf")) for el in ("H", "Mg", "Ir")):
        plan.append(("psl100", ECUT_REPEAT, ps))
    else:
        res["energies"]["psl100"] = {"skipped": "pslibrary files not prepared"}
    for tag, ecut, pdir in plan:
        if tag == "psl100":
            need = 2.5 * res["steps"].get("e_gbrv100", {}).get("seconds", 0.0) + 120.0
            if deadline - time.time() < need:
                res["energies"][tag] = {"skipped": "time (needs about %.0f s)" % need}
                save()
                continue
        info, _ = step("e_" + tag, "scf", rows2, atoms2, K_E[name], ecut, pdir)
        ok = info["rc"] == 0 and info["scf_ok"] and info["energy_ry"] is not None
        res["energies"][tag] = {"ok": ok, "energy_ry": info["energy_ry"],
                                "ev_per_fu": (info["energy_ry"] * RY_EV / nfu) if ok else None,
                                "pressure_kbar": info["pressure_kbar"]}
        save()
    res["status"] = "done"
    res["total_s"] = round(time.time() - t_start, 1)
    save()
    return finish(res)


def finish(res):
    en = res.get("energies", {})
    print("R1RUN_DONE struct=%s status=%s converged=%s %s" % (
        res["struct"], res["status"], res.get("relax_converged"),
        " ".join("%s=%s" % (k, en.get(k, {}).get("ev_per_fu")) for k in ("gbrv80", "gbrv100", "psl100"))),
        flush=True)
    return 0


# ----------------------------------------------------------------------------- grade
def orderings(e_fu):
    """dA and dT (meV per atom of Mg2IrH6) from energies per formula unit (eV); same formulas as
    mlorder_core.orderings."""
    out = {}
    if "Mg2IrH6-Fm-3m" in e_fu and "Mg2IrH6-Amm2" in e_fu:
        out["dA"] = 1000.0 * (e_fu["Mg2IrH6-Fm-3m"] - e_fu["Mg2IrH6-Amm2"]) / 9.0
    if all(k in e_fu for k in R1_SET):
        tie = 0.5 * (e_fu["Mg2IrH5-Cc"] + e_fu["Mg2IrH7-R-3m"])
        out["dT"] = 1000.0 * (e_fu["Mg2IrH6-Fm-3m"] - tie) / 9.0
    return out


def grade(docs):
    """docs: {struct: r1 json}. Returns the grade dict (rules of AMENDMENT-HPIMD-0.9.2 sec 3-4)."""
    conv = {k: bool(docs.get(k, {}).get("relax_converged")) for k in STRUCTS}
    d = {}
    for fam in ("gbrv80", "gbrv100", "psl100"):
        e = {k: docs[k]["energies"][fam]["ev_per_fu"] for k in STRUCTS
             if docs.get(k, {}).get("energies", {}).get(fam, {}).get("ev_per_fu") is not None}
        d[fam] = orderings(e)
    g = {"dftr1": VERSION, "label": LABEL, "converged": conv, "orderings_meV_per_atom": d}

    def verdict(key, needed):
        if not all(conv[k] for k in needed):
            return "NOT GRADABLE", "relaxation not converged: %s" % [k for k in needed if not conv[k]]
        a, b = d["gbrv80"].get(key), d["gbrv100"].get(key)
        if a is None or b is None:
            return "NOT GRADABLE", "energy missing"
        if abs(b - a) > LIM_REPEAT_MEV:
            return "NOT GRADABLE", "moves %.2f meV/atom from 80 to 100 Ry (limit %.1f)" % (b - a, LIM_REPEAT_MEV)
        return None, "moves %.2f meV/atom from 80 to 100 Ry" % (b - a)

    v, why = verdict("dT", R1_SET)
    if v is None:
        dT = d["gbrv80"]["dT"]
        v = "REPLICATED" if abs(dT - DOLUI_DT) <= R1_WINDOW_MEV else "NOT REPLICATED"
        g["R1_nearer"] = "Dolui 60.66" if abs(dT - DOLUI_DT) <= abs(dT - GI_DT) else "Gadallah-Ismail 89.75"
    g["R1"], g["R1_why"] = v, why
    v, why = verdict("dA", A1_SET)
    if v is None:
        dA = d["gbrv80"]["dA"]
        v = ("CONFIRMED" if dA >= A1_MARGIN_MEV else "CONTRADICTED" if dA <= -A1_MARGIN_MEV
             else "TIE")
    g["A1"], g["A1_why"] = v, why
    for key in ("dT", "dA"):
        a, p = d["gbrv80"].get(key), d["psl100"].get(key)
        g["psl_minus_gbrv80_" + key] = (p - a) if (a is not None and p is not None) else None
    return g


def grade_lines(g):
    r = lambda x: "nan" if x is None else "%.2f" % x
    o = g["orderings_meV_per_atom"]
    return ["R1GRADE R1=%s dT80=%s dT100=%s dTpsl=%s (Dolui %.2f) %s" % (
                g["R1"], r(o["gbrv80"].get("dT")), r(o["gbrv100"].get("dT")), r(o["psl100"].get("dT")),
                DOLUI_DT, g["R1_why"]),
            "R1GRADE A1=%s dA80=%s dA100=%s dApsl=%s (Dolui %.2f) %s" % (
                g["A1"], r(o["gbrv80"].get("dA")), r(o["gbrv100"].get("dA")), r(o["psl100"].get("dA")),
                DOLUI_DA, g["A1_why"]),
            "R1GRADE label=%s" % g["label"]]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=("fetch", "prep", "run", "grade"))
    ap.add_argument("--out", default="/out")
    ap.add_argument("--pseudo-root", default=os.path.join(HERE, "pseudo"))
    ap.add_argument("--struct")
    ap.add_argument("--budget-s", type=float, default=41000.0)
    ap.add_argument("--t0-file")
    ap.add_argument("--job-minutes", type=float)
    ap.add_argument("--pw", default="pw.x")
    ap.add_argument("--inputs", nargs="*", default=[])
    a = ap.parse_args(argv)
    if a.mode == "fetch":
        return fetch()
    if a.mode == "grade":
        docs = {}
        for p in a.inputs:
            with open(p) as fh:
                doc = json.load(fh)
            docs[doc["struct"]] = doc
        g = grade(docs)
        with open(a.out, "w") as fh:
            json.dump(g, fh, indent=1, sort_keys=True)
        for ln in grade_lines(g):
            print(ln)
        return 0
    os.makedirs(a.out, exist_ok=True)
    if a.mode == "prep":
        return prep(a.pseudo_root, a.out)
    return run(a.struct, a.out, a.budget_s, a.pseudo_root, a.pw, a.t0_file, a.job_minutes)


if __name__ == "__main__":
    sys.exit(main())
