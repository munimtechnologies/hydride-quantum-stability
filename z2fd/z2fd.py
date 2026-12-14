# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Munim, Inc. (MV2). Made with AI agents working in MV2's name.
"""z2fd 0.1.0 -- Z2 of AMENDMENT-HPIMD-0.7 by Gamma-point finite displacements
(AMENDMENT-HPIMD-0.9.3).

hydride-quantum-stability. Z2 asks whether harmonic zero-point energy closes the gap between cubic
Mg2IrH6 and the Mg2IrH5 + Mg2IrH7 tie line. This script computes the Gamma-point force constants of
the three relaxed structures of the dftr1 v1 jobs (GBRV PBEsol, 80 Ry, the relax k-mesh) by central
finite differences of pw.x forces, one displaced atom at a time, and turns them into frequencies
and zero-point energies. Only one atom of each symmetry orbit is displaced; the other columns of
the force-constant matrix follow from the crystal's own symmetry operations.

    python z2fd.py fetch
    python z2fd.py prep --pseudo-root /work/pseudo --out /out
    python z2fd.py run --struct Mg2IrH5-Cc --part 1/2 --pseudo-root /work/pseudo --out /out \
        --budget-s 41000 [--t0-file /out/t0.txt --job-minutes 720]
    python z2fd.py assemble --struct Mg2IrH5-Cc --parts a.json b.json --out /out
    python z2fd.py grade --z2 z2_*.json --out /out
    python z2fd.py getparts --paths results/x/a.json ... --dest parts

Reused unchanged and pinned: dftr1.py 0.1.0 (commit 09c1809f; input writer, pw.x runner, GBRV pins),
dftzpe_core.py 0.1.1 and mlorder_core.py 0.1.0 (cell orientation, parsers, zpe_gamma, grade_z2).
Standard library only; needs pw.x on PATH for `run`.
"""
import argparse
import hashlib
import importlib
import json
import math
import os
import re
import shutil
import sys
import time
import urllib.error
import urllib.request

VERSION = "0.1.0"
AMENDMENT = "AMENDMENT-HPIMD-0.9.3"
HERE = os.path.dirname(os.path.abspath(__file__))
REPO_RAW = "https://raw.githubusercontent.com/munimtechnologies/hydride-quantum-stability/"
DFTR1_COMMIT = "09c1809f4f144967ae3787905463523809388477"
DFTR1_SHA256_LF = "389ffcd4ce4ce8d65b3a7f91395eb58b0ae46b98ba30d7af593d6781b49576e6"

Z2_SET = ("Mg2IrH6-Fm-3m", "Mg2IrH5-Cc", "Mg2IrH7-R-3m")
JOBDIR = {"Mg2IrH6-Fm-3m": "dftr1-fm3m-v1", "Mg2IrH5-Cc": "dftr1-cc-v1",
          "Mg2IrH7-R-3m": "dftr1-r3m-v1"}
# sha256 (after CRLF -> LF) of the committed r1 documents, as printed by the order guard of
# dftr1b-e100-v1 (results/dftr1b-e100-v1/order.txt).
R1_SHA256_LF = {
    "Mg2IrH6-Fm-3m": "7eb42df61b76bd2cbd894ddac744f6e49f9508b7621e97532f2015deb3941e69",
    "Mg2IrH7-R-3m": "7cb38a15ce825adb12fc14c00c5806bf1d936b3b795f43913fee37e52686c80d",
    "Mg2IrH5-Cc": "2e81354f65076222bd3849dfa86c0759f92395a2b8a93b47b0ad341bcf7813f1"}

# Frozen settings (AMENDMENT-HPIMD-0.9.3 section 3).
DELTA_A = 0.02                   # Angstrom, Cartesian displacement of one atom, + and -
ECUT = 80.0                      # Ry (ecutrho = 8 x), GBRV, as the relaxations
ASYM_LIMIT = 0.05                # max |Phi - Phi^T| / max |Phi| allowed for a valid matrix
SYM_TOL = 1e-5                   # crystal-coordinate tolerance, as dftzpe_core.count_sym_ops
AXES = "xyz"

BOHR_A = 0.529177210903          # Angstrom per bohr (same as dftzpe_core.BOHR_A)
RY_J = 2.1798723611035e-18       # J per Rydberg
AMU_KG = 1.66053906660e-27       # kg per atomic mass unit
C_CM_S = 2.99792458e10           # cm / s
# cm^-1 for a dynamical-matrix eigenvalue of 1 Ry / (bohr^2 amu): about 3634.87
FACTOR_CM = math.sqrt(RY_J / ((BOHR_A * 1e-10) ** 2 * AMU_KG)) / (2.0 * math.pi * C_CM_S)


# ----------------------------------------------------------------------------- small pure helpers
def lf(data):
    return data.replace(b"\r\n", b"\n")


def sha_lf(data):
    return hashlib.sha256(lf(data)).hexdigest()


def disp_tag(j, axis, sign):
    """Name of one displaced calculation: atom index (1-based), axis, p(lus) or m(inus)."""
    return "a%02d%s%s" % (j + 1, AXES[axis], "p" if sign > 0 else "m")


def parse_part(text):
    k, n = text.split("/")
    k, n = int(k), int(n)
    if not 1 <= k <= n:
        raise ValueError("part must be k/n with 1 <= k <= n")
    return k, n


def reps_for_part(reps, k, n):
    """The representative atoms that part k of n displaces (every n-th one, in index order)."""
    return [r for idx, r in enumerate(reps) if idx % n == k - 1]


_FORCE = re.compile(r"^\s*atom\s+(\d+)\s+type\s+\d+\s+force\s*=\s*(-?\d+\.\d+)\s+(-?\d+\.\d+)"
                    r"\s+(-?\d+\.\d+)", re.M)


def forces_ry_bohr(text, nat):
    """Total forces (Ry/bohr, Cartesian) of the last force block of a pw.x output, or None."""
    i = text.rfind("Forces acting on atoms")
    if i < 0:
        return None
    seg = text[i:]
    j = seg.find("Total force")
    if j >= 0:
        seg = seg[:j]
    got = {}
    for m in _FORCE.finditer(seg):
        k = int(m.group(1))
        if k not in got:
            got[k] = [float(m.group(2)), float(m.group(3)), float(m.group(4))]
    if sorted(got) != list(range(1, nat + 1)):
        return None
    return [got[k] for k in range(1, nat + 1)]


def n_kpoints(text):
    m = re.search(r"number of k points=\s*(\d+)", text)
    return int(m.group(1)) if m else None


def no_stress(txt):
    """The scf input without the stress tensor (forces only). Exactly one line changes."""
    a = "  tstress = .true."
    if txt.count(a) != 1:
        raise ValueError("expected exactly one tstress line, found %d" % txt.count(a))
    return txt.replace(a, "  tstress = .false.")


# ----------------------------------------------------------------------------- symmetry
def sym_ops(dz, rows, atoms, tol=SYM_TOL):
    """Symmetry operations of the crystal among the 64 Cartesian point operations pw.x tries
    (dftzpe_core.qe_trial_ops), each as (S, perm): S acts on Cartesian column vectors and, with
    some fractional translation t, S r_a + t = r_perm[a] modulo the lattice. Same test as
    dftzpe_core.count_sym_ops, but the operations and atom maps are returned."""
    A = tuple(tuple(float(x) for x in r) for r in rows)
    Ainv = dz.inv3(A)
    frac = [(a[0], (float(a[1]), float(a[2]), float(a[3]))) for a in atoms]
    n = len(frac)
    out, seen = [], set()
    for si, S in enumerate(dz.qe_trial_ops()):
        if any(abs(x - round(x)) > tol for r in A for x in dz._rowmat(dz._matvec(S, r), Ainv)):
            continue                              # the lattice does not map onto itself

        def image(f, S=S):
            return dz._rowmat(dz._matvec(S, dz._rowmat(f, A)), Ainv)
        sym0, f0 = frac[0]
        g0 = image(f0)
        for sym1, f1 in frac:
            if sym1 != sym0:
                continue
            t = tuple(f1[k] - g0[k] for k in range(3))
            perm = []
            for sa, fa in frac:
                g = image(fa)
                g = tuple(g[k] + t[k] for k in range(3))
                hit = [b for b, (sb, fb) in enumerate(frac) if sb == sa and all(
                    abs(((g[k] - fb[k]) + 0.5) % 1.0 - 0.5) <= tol for k in range(3))]
                if len(hit) != 1:
                    perm = None
                    break
                perm.append(hit[0])
            if perm is None or sorted(perm) != list(range(n)):
                continue
            key = (si, tuple(perm))
            if key not in seen:
                seen.add(key)
                out.append((S, tuple(perm)))
    return out


def orbits(nat, ops):
    """Atoms grouped into symmetry orbits (sorted lists). Raises if the operations do not
    partition the atoms consistently (they would not form a group)."""
    def orb(a):
        return sorted({perm[a] for _, perm in ops})
    seen, out = set(), []
    for a in range(nat):
        if a in seen:
            continue
        o = orb(a)
        if a not in o or any(orb(b) != o for b in o):
            raise RuntimeError("symmetry operations do not form consistent orbits at atom %d" % a)
        out.append(o)
        seen.update(o)
    return out


def displaced(dz, rows, atoms, j, axis, sign, delta_a=DELTA_A):
    """Atoms (crystal coordinates) with atom j moved by sign * delta_a Angstrom along a Cartesian
    axis. Cartesian r = f . A (cell rows), so df = dr . A^-1."""
    A = tuple(tuple(float(x) for x in r) for r in rows)
    e = [0.0, 0.0, 0.0]
    e[axis] = float(sign) * delta_a
    df = dz._rowmat(tuple(e), dz.inv3(A))
    out = [tuple(a) for a in atoms]
    s, x, y, z = out[j]
    out[j] = (s, x + df[0], y + df[1], z + df[2])
    return out


# ----------------------------------------------------------------------------- force constants
def columns(nat, part_docs, reps, delta_a=DELTA_A):
    """({rep: 3N x 3 block}, missing tags). block[3 i + a][b] = Phi(i a, rep b) in Ry/bohr^2
    = -(F+ - F-) / (2 delta), from the ok displaced calculations of the part documents."""
    disp = {}
    for d in part_docs:
        for tag, info in sorted(d.get("disp", {}).items()):
            if info.get("ok") and info.get("forces"):
                disp[tag] = info
    delta_bohr = delta_a / BOHR_A
    cols, missing = {}, []
    for j in reps:
        col = [[0.0] * 3 for _ in range(3 * nat)]
        good = True
        for axis in range(3):
            tp, tm = disp_tag(j, axis, 1), disp_tag(j, axis, -1)
            if tp not in disp or tm not in disp:
                missing += [t for t in (tp, tm) if t not in disp]
                good = False
                continue
            fp, fm = disp[tp]["forces"], disp[tm]["forces"]
            for i in range(nat):
                for a in range(3):
                    col[3 * i + a][axis] = -(fp[i][a] - fm[i][a]) / (2.0 * delta_bohr)
        if good:
            cols[j] = col
    return cols, missing


def build_phi(nat, ops, cols):
    """Full 3N x 3N force-constant matrix from the columns of the representative atoms:
    Phi(perm[i], perm[j]) = S Phi(i, j) S^T for every operation (S, perm), averaged over all
    operations that reach a column. Raises if a column is never reached."""
    n3 = 3 * nat
    phi = [[0.0] * n3 for _ in range(n3)]
    cnt = [0] * nat
    for S, perm in ops:
        for j, col in sorted(cols.items()):
            jp = perm[j]
            cnt[jp] += 1
            for i in range(nat):
                ip = perm[i]
                sb = [[sum(S[a][k] * col[3 * i + k][b] for k in range(3)) for b in range(3)]
                      for a in range(3)]
                for a in range(3):
                    for b in range(3):
                        phi[3 * ip + a][3 * jp + b] += sum(sb[a][k] * S[b][k] for k in range(3))
    if any(c == 0 for c in cnt):
        raise RuntimeError("columns never reached: atoms %s" % [i for i, c in enumerate(cnt) if c == 0])
    for p in range(n3):
        for jp in range(nat):
            for b in range(3):
                phi[p][3 * jp + b] /= cnt[jp]
    return phi


def clean_phi(phi, nat):
    """(matrix made symmetric and obeying the acoustic sum rule, asym_rel, asr_rel).
    asym_rel = max |Phi - Phi^T| / max |Phi| and asr_rel = max |sum_j Phi(i a, j b)| / max |Phi|,
    both measured before anything is corrected."""
    n3 = 3 * nat
    amax = max(abs(x) for row in phi for x in row)
    if amax <= 0.0:
        raise ValueError("force-constant matrix is zero")
    asym = max([abs(phi[p][q] - phi[q][p]) for p in range(n3) for q in range(p)] or [0.0])
    s = [[0.5 * (phi[p][q] + phi[q][p]) for q in range(n3)] for p in range(n3)]
    asr = 0.0
    for i in range(nat):
        for a in range(3):
            for b in range(3):
                tot = sum(s[3 * i + a][3 * j + b] for j in range(nat))
                asr = max(asr, abs(tot))
                s[3 * i + a][3 * i + b] -= tot
    s = [[0.5 * (s[p][q] + s[q][p]) for q in range(n3)] for p in range(n3)]
    return s, asym / amax, asr / amax


def jacobi_eigenvalues(m, tol=1e-12, max_sweeps=200):
    """Eigenvalues (ascending) of a real symmetric matrix by cyclic Jacobi rotations."""
    n = len(m)
    a = [list(map(float, row)) for row in m]
    for _ in range(max_sweeps):
        off = sum(a[p][q] ** 2 for p in range(n) for q in range(p + 1, n))
        tot = sum(a[p][p] ** 2 for p in range(n)) + 2.0 * off
        if off <= (tol ** 2) * tot or tot == 0.0:
            return sorted(a[i][i] for i in range(n))
        for p in range(n - 1):
            for q in range(p + 1, n):
                apq = a[p][q]
                if apq == 0.0:
                    continue
                theta = (a[q][q] - a[p][p]) / (2.0 * apq)
                t = (1.0 if theta >= 0.0 else -1.0) / (abs(theta) + math.sqrt(theta * theta + 1.0))
                c = 1.0 / math.sqrt(t * t + 1.0)
                s = t * c
                for k in range(n):
                    akp, akq = a[k][p], a[k][q]
                    a[k][p] = c * akp - s * akq
                    a[k][q] = s * akp + c * akq
                for k in range(n):
                    apk, aqk = a[p][k], a[q][k]
                    a[p][k] = c * apk - s * aqk
                    a[q][k] = s * apk + c * aqk
    raise RuntimeError("Jacobi diagonalisation did not converge")


def frequencies_cm(phi, masses):
    """Gamma frequencies (cm^-1, ascending; imaginary modes as negative numbers) from a symmetric
    force-constant matrix in Ry/bohr^2 and one mass (amu) per atom."""
    n3 = len(phi)
    d = [[phi[p][q] / math.sqrt(masses[p // 3] * masses[q // 3]) for q in range(n3)]
         for p in range(n3)]
    return [math.copysign(FACTOR_CM * math.sqrt(abs(x)), x) for x in jacobi_eigenvalues(d)]


# ----------------------------------------------------------------------------- fetch / load
def _get(url, tries=4, ua="mv2-z2fd/0.1 (open research)"):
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


def load_dftr1(where=HERE):
    """Import the pinned dftr1 0.1.0 (refuses any other bytes)."""
    with open(os.path.join(where, "dftr1.py"), "rb") as fh:
        data = fh.read()
    if sha_lf(data) != DFTR1_SHA256_LF:
        raise RuntimeError("dftr1.py is not the pinned file")
    if where not in sys.path:
        sys.path.insert(0, where)
    return importlib.import_module("dftr1")


def load_all(where=HERE):
    """(dftr1, mlorder_core, dftzpe_core), every one checked against its pin."""
    d1 = load_dftr1(where)
    mc, dz = d1.load(where)
    return d1, mc, dz


def fetch(get=_get, dest=HERE):
    data = get(REPO_RAW + DFTR1_COMMIT + "/dftr1/dftr1.py")
    if data is None or sha_lf(data) != DFTR1_SHA256_LF:
        print("Z2FD_FETCH FAIL dftr1.py @ %s sha256_lf=%s" % (
            DFTR1_COMMIT[:8], None if data is None else sha_lf(data)), flush=True)
        return 3
    with open(os.path.join(dest, "dftr1.py"), "wb") as fh:
        fh.write(lf(data))
    print("Z2FD_FETCH OK dftr1.py @ %s sha256_lf=%s" % (DFTR1_COMMIT[:8], sha_lf(data)), flush=True)
    rc = load_dftr1(dest).fetch(get=get, dest=dest)      # dftzpe_core.py, mlorder_core.py (blob pins)
    fro = os.path.join(dest, "frozen")
    os.makedirs(fro, exist_ok=True)
    stamp = "?t=%d" % int(time.time())
    for name in Z2_SET:
        raw = get(REPO_RAW + "main/results/" + JOBDIR[name] + "/r1_%s.json" % name + stamp)
        ok = raw is not None and sha_lf(raw) == R1_SHA256_LF[name]
        print("Z2FD_FETCH %s r1_%s.json sha256_lf=%s" % (
            "OK" if ok else "FAIL", name, None if raw is None else sha_lf(raw)), flush=True)
        if not ok:
            rc = 3
            continue
        with open(os.path.join(fro, "r1_%s.json" % name), "wb") as fh:
            fh.write(lf(raw))
    print("Z2FD_FETCH_DONE %s" % ("OK" if rc == 0 else "FAIL"), flush=True)
    return rc


def structure_from_doc(name, doc):
    """The relax2 structure of a committed r1 document, or raise."""
    if doc.get("struct") != name or doc.get("status") != "done":
        raise RuntimeError("r1 document of %s is not a finished run of that structure" % name)
    if doc.get("relax_converged") is not True or doc.get("structure_from") != "relax2":
        raise RuntimeError("r1 document of %s has no converged relax2 structure" % name)
    fin = doc["final"]
    rows = tuple(tuple(float(x) for x in r) for r in fin["rows_angstrom"])
    atoms = [(str(a[0]), float(a[1]), float(a[2]), float(a[3])) for a in fin["atoms_crystal"]]
    if len(rows) != 3 or len(atoms) != doc["nat"]:
        raise RuntimeError("r1 document of %s has a malformed structure" % name)
    sha = hashlib.sha256(json.dumps([rows, atoms], sort_keys=True).encode("utf-8")).hexdigest()
    return {"rows": rows, "atoms": atoms, "nat": int(doc["nat"]), "n_fu": int(doc["n_fu"]),
            "structure_sha256": sha}


def structure(name, where=HERE):
    with open(os.path.join(where, "frozen", "r1_%s.json" % name)) as fh:
        return structure_from_doc(name, json.load(fh))


# ----------------------------------------------------------------------------- run
def run(name, part, out, budget_s, pseudo_root, pw="pw.x", t0_file=None, job_minutes=None,
        where=HERE):
    if name not in Z2_SET:
        raise SystemExit("unknown structure " + name)
    d1, mc, dz = load_all(where)
    st = structure(name, where)
    rows, atoms, nat = st["rows"], st["atoms"], st["nat"]
    ops = sym_ops(dz, rows, atoms)
    orbs = orbits(nat, ops)
    reps = [o[0] for o in orbs]
    k, n = part
    mine = reps_for_part(reps, k, n)
    deadline = d1.deadline_from(budget_s, t0_file, job_minutes)
    gb = os.path.abspath(os.path.join(pseudo_root, "gbrv"))
    kmesh = d1.K_RELAX[name]
    doc = {"z2fd": VERSION, "amendment": AMENDMENT, "dftr1": d1.VERSION, "dftzpe_core": dz.VERSION,
           "struct": name, "part": [k, n], "nat": nat, "n_fu": st["n_fu"],
           "structure_sha256": st["structure_sha256"], "delta_angstrom": DELTA_A, "ecut_ry": ECUT,
           "kmesh": list(kmesh), "n_sym_ops": len(ops),
           "expected_sym_ops": dz.POINT_GROUP_ORDER.get(name), "orbits": orbs, "reps": reps,
           "reps_this_part": mine, "label": d1.LABEL, "eq": None, "disp": {}, "status": "started"}
    path = os.path.join(out, "z2part_%s_%dof%d.json" % (name, k, n))

    def save():
        tmp = path + ".tmp"
        with open(tmp, "w") as fh:
            json.dump(doc, fh, indent=1, sort_keys=True, default=str)
        os.replace(tmp, path)

    def scf(tag, atoms_x):
        d = os.path.join(out, "qe", name, tag)
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "pw.in"), "w") as fh:
            fh.write(no_stress(d1.write_input(dz, "scf", rows, atoms_x, kmesh, tag, gb, ECUT)))
        t1 = time.time()
        rc = d1.run_pw(pw, d, deadline)
        p = os.path.join(d, "pw.out")
        text = open(p, errors="replace").read() if os.path.exists(p) else ""
        shutil.rmtree(os.path.join(d, "tmp"), ignore_errors=True)
        f = forces_ry_bohr(text, nat)
        info = {"rc": rc, "seconds": round(time.time() - t1, 1), "energy_ry": dz.energy_ry(text),
                "qe_sym_ops": dz.qe_sym_ops(text), "n_k": n_kpoints(text), "forces": f,
                "ok": bool(rc == 0 and d1.scf_ok(text) and f is not None)}
        fmax = max(abs(x) for row in f for x in row) if f else None
        print("Z2FD_SCF %s %s rc=%s s=%.0f ok=%s E=%s Ry sym=%s nk=%s maxF=%s" % (
            name, tag, rc, info["seconds"], info["ok"], info["energy_ry"], info["qe_sym_ops"],
            info["n_k"], fmax), flush=True)
        return info

    print("Z2FD_PLAN %s part %d/%d nat=%d ops=%d (expected %s) orbits=%s reps=%s this_part=%s" % (
        name, k, n, nat, len(ops), doc["expected_sym_ops"], orbs, reps, mine), flush=True)
    save()
    doc["eq"] = scf("eq", atoms)
    save()
    longest = doc["eq"]["seconds"]
    stop = None
    for j in mine:
        for axis in range(3):
            for sign in (1, -1):
                tag = disp_tag(j, axis, sign)
                if stop is None and deadline - time.time() < 1.25 * longest + 60.0:
                    stop = "out of time"
                if stop is not None:
                    doc["disp"][tag] = {"atom": j, "axis": axis, "sign": sign, "ok": False,
                                        "rc": "not started (%s)" % stop, "forces": None}
                    continue
                info = scf(tag, displaced(dz, rows, atoms, j, axis, sign))
                info.update({"atom": j, "axis": axis, "sign": sign})
                doc["disp"][tag] = info
                save()
                longest = max(longest, info["seconds"])
                if info["rc"] == "out of time":
                    stop = "out of time"
    n_ok = sum(1 for v in doc["disp"].values() if v.get("ok"))
    doc["status"] = ("done" if n_ok == 6 * len(mine) else stop or "failed displacements")
    save()
    print("Z2FD_RUN_DONE %s part %d/%d status=%s ok=%d of %d" % (
        name, k, n, doc["status"], n_ok, 6 * len(mine)), flush=True)
    return 0


# ----------------------------------------------------------------------------- assemble / grade
def assemble_doc(dz, name, st, part_docs):
    """The z2 document of one structure from its part documents (pure; no files)."""
    rows, atoms, nat = st["rows"], st["atoms"], st["nat"]
    ops = sym_ops(dz, rows, atoms)
    orbs = orbits(nat, ops)
    reps = [o[0] for o in orbs]
    res = {"z2fd": VERSION, "amendment": AMENDMENT, "struct": name, "nat": nat, "n_fu": st["n_fu"],
           "structure_sha256": st["structure_sha256"], "n_sym_ops": len(ops), "orbits": orbs,
           "reps": reps, "delta_angstrom": DELTA_A, "asym_limit": ASYM_LIMIT, "complete": False,
           "valid": False, "problems": []}
    for d in part_docs:
        if d.get("struct") != name or d.get("structure_sha256") != st["structure_sha256"]:
            res["problems"].append("a part document is for another structure")
        if d.get("z2fd") != VERSION or d.get("delta_angstrom") != DELTA_A:
            res["problems"].append("a part document has another version or displacement")
        if d.get("reps") not in (None, reps):
            res["problems"].append("a part document was planned with other representative atoms")
    res["eq"] = [{"part": d.get("part"), "ok": (d.get("eq") or {}).get("ok"),
                  "energy_ry": (d.get("eq") or {}).get("energy_ry"),
                  "qe_sym_ops": (d.get("eq") or {}).get("qe_sym_ops"),
                  "max_force": (max(abs(x) for row in d["eq"]["forces"] for x in row)
                                if (d.get("eq") or {}).get("forces") else None)}
                 for d in part_docs]
    if res["problems"]:
        return res
    cols, missing = columns(nat, part_docs, reps)
    res["missing"] = missing
    if missing:
        res["problems"].append("%d displaced calculations missing or failed" % len(missing))
        return res
    res["complete"] = True
    phi = build_phi(nat, ops, cols)
    sphi, asym, asr = clean_phi(phi, nat)
    res["asym_rel"], res["asr_rel"] = asym, asr
    res["phi_max_ry_bohr2"] = max(abs(x) for row in phi for x in row)
    mass = dict(dz.SPECIES)
    freqs = frequencies_cm(sphi, [mass[a[0]] for a in atoms])
    res["freqs_cm"] = freqs
    res["zpe"] = dz.zpe_gamma(freqs, nat, st["n_fu"])
    res["valid"] = bool(asym <= ASYM_LIMIT)
    if not res["valid"]:
        res["problems"].append("asymmetry %.4f above the limit %.2f" % (asym, ASYM_LIMIT))
    return res


def assemble(name, part_files, out, where=HERE):
    d1, mc, dz = load_all(where)
    st = structure(name, where)
    parts = []
    for p in part_files:
        with open(p) as fh:
            parts.append(json.load(fh))
    res = assemble_doc(dz, name, st, parts)
    with open(os.path.join(out, "z2_%s.json" % name), "w") as fh:
        json.dump(res, fh, indent=1, sort_keys=True, default=str)
    z = res.get("zpe") or {}
    print("Z2FD_ASSEMBLE %s complete=%s valid=%s asym=%s asr=%s zpe_fu_eV=%s n_imag50=%s "
          "acoustic_cm=%s max_cm=%s mean_real_cm=%s problems=%s" % (
              name, res["complete"], res["valid"], res.get("asym_rel"), res.get("asr_rel"),
              z.get("zpe_fu_ev"), z.get("n_imag_over_50cm"), z.get("acoustic_cm"), z.get("max_cm"),
              z.get("mean_real_cm"), res["problems"]), flush=True)
    return 0


def grade_doc(d1, mc, dz, z2docs, r1docs):
    """Z2 by the frozen rule (dftzpe_core.grade_z2 -> mlorder_core.grade_z1 with dT = 60.66).
    A structure whose force-constant matrix is incomplete or not valid counts as a phonon
    calculation that did not finish: it is left out, which makes the grade NOT GRADABLE."""
    zpe_fu, n_imag, conv = {}, {}, {}
    for name in Z2_SET:
        conv[name] = bool(r1docs.get(name, {}).get("relax_converged"))
        z = z2docs.get(name) or {}
        if z.get("complete") and z.get("valid") and z.get("zpe"):
            zpe_fu[name] = z["zpe"]["zpe_fu_ev"]
            n_imag[name] = z["zpe"]["n_imag_over_50cm"]
    verdict, dzpe = dz.grade_z2(zpe_fu, n_imag, conv)
    ref = mc.dft_reference()["dT"]
    e = {k: r1docs[k]["energies"]["gbrv80"]["ev_per_fu"] for k in Z2_SET
         if r1docs.get(k, {}).get("energies", {}).get("gbrv80", {}).get("ev_per_fu") is not None}
    dt_qe = d1.orderings(e).get("dT")
    g = {"z2fd": VERSION, "amendment": AMENDMENT, "label": d1.LABEL, "Z2": verdict,
         "dZPE_T_meV_per_atom": dzpe, "dT_reference": ref, "dT_qe_gbrv80": dt_qe,
         "dT_reference_plus_dZPE": (ref + dzpe) if dzpe is not None else None,
         "dT_qe_plus_dZPE": (dt_qe + dzpe) if (dzpe is not None and dt_qe is not None) else None,
         "zpe_fu_ev": zpe_fu, "n_imag_over_50cm": n_imag, "relax_converged": conv,
         "left_out": [k for k in Z2_SET if k not in zpe_fu]}
    if dzpe is not None:
        g["predictions"] = {"NO RESCUE (95 %)": verdict == "NO RESCUE",
                            "|dZPE_T| < 20 meV/atom (80 %)": abs(dzpe) < 20.0,
                            "dZPE_T < 0 (55 %)": dzpe < 0.0,
                            "-25 < dZPE_T < +5 meV/atom (65 %)": -25.0 < dzpe < 5.0}
    return g


def grade(z2_files, out, where=HERE):
    d1, mc, dz = load_all(where)
    z2docs, r1docs = {}, {}
    for p in z2_files:
        with open(p) as fh:
            doc = json.load(fh)
        z2docs[doc["struct"]] = doc
    for name in Z2_SET:
        with open(os.path.join(where, "frozen", "r1_%s.json" % name)) as fh:
            r1docs[name] = json.load(fh)
    g = grade_doc(d1, mc, dz, z2docs, r1docs)
    with open(os.path.join(out, "grade_z2.json"), "w") as fh:
        json.dump(g, fh, indent=1, sort_keys=True, default=str)
    r = lambda x: "nan" if x is None else "%.2f" % x
    print("Z2GRADE Z2=%s dZPE_T=%s meV/atom reference dT=%s sum=%s own dT=%s sum=%s left_out=%s" % (
        g["Z2"], r(g["dZPE_T_meV_per_atom"]), r(g["dT_reference"]), r(g["dT_reference_plus_dZPE"]),
        r(g["dT_qe_gbrv80"]), r(g["dT_qe_plus_dZPE"]), g["left_out"]), flush=True)
    print("Z2GRADE label=%s" % g["label"], flush=True)
    return 0


def getparts(paths, dest, get=_get):
    """Download committed result files from main (for the assemble job) and print their sha256."""
    os.makedirs(dest, exist_ok=True)
    rc = 0
    stamp = "?t=%d" % int(time.time())
    for p in paths:
        raw = get(REPO_RAW + "main/" + p + stamp)
        print("Z2FD_GETPART %s %s sha256_lf=%s" % (
            "OK" if raw is not None else "FAIL", p, None if raw is None else sha_lf(raw)), flush=True)
        if raw is None:
            rc = 3
            continue
        with open(os.path.join(dest, os.path.basename(p)), "wb") as fh:
            fh.write(lf(raw))
    return rc


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=("fetch", "prep", "run", "assemble", "grade", "getparts"))
    ap.add_argument("--out", default="/out")
    ap.add_argument("--pseudo-root", default="/work/pseudo")
    ap.add_argument("--struct")
    ap.add_argument("--part", default="1/1")
    ap.add_argument("--budget-s", type=float, default=41000.0)
    ap.add_argument("--t0-file")
    ap.add_argument("--job-minutes", type=float)
    ap.add_argument("--pw", default="pw.x")
    ap.add_argument("--parts", nargs="*", default=[])
    ap.add_argument("--z2", nargs="*", default=[])
    ap.add_argument("--paths", nargs="*", default=[])
    ap.add_argument("--dest", default="parts")
    a = ap.parse_args(argv)
    if a.mode == "fetch":
        return fetch()
    if a.mode == "getparts":
        return getparts(a.paths, a.dest)
    os.makedirs(a.out, exist_ok=True)
    if a.mode == "prep":
        return load_dftr1().prep(a.pseudo_root, a.out)
    if a.mode == "run":
        return run(a.struct, parse_part(a.part), a.out, a.budget_s, a.pseudo_root, a.pw,
                   a.t0_file, a.job_minutes)
    if a.mode == "assemble":
        return assemble(a.struct, a.parts, a.out)
    return grade(a.z2, a.out)


if __name__ == "__main__":
    sys.exit(main())
