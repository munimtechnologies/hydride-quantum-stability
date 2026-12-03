# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Munim, Inc. (MV2). Made with AI agents working in MV2's name.
"""dft_zpe 0.1.1 -- replication R1 and question Z2 of AMENDMENT-HPIMD-0.7.

    python dft_zpe.py --out /out --budget-s 40800

Needs Quantum ESPRESSO (pw.x, ph.x) on PATH; in the job it comes from Debian's quantum-espresso
package, installed at run time inside the container (QE is GPL; none of its code is in this
repository). Downloads the PseudoDojo NC SR v0.4 PBEsol "standard" UPF table and uses H, Mg and Ir
from it (hashes printed). For each of cubic Mg2IrH6, Mg2IrH5 (Cc) and Mg2IrH7 (R-3m), in parallel
(one serial lane each): vc-relax from the Dolui et al. PBEsol structure, a dense-k scf for the
energy, an scf + ph.x at Gamma for the zero-point energy. Writes /out/dftzpe.json and prints
DFTZPE_* lines.

0.1.1 (NOTE-HPIMD-0.7.1): cells are written with dftzpe_core.qe_cell, an orientation in which QE
finds each crystal's full point group (predicted and reported counts are printed as DFTZPE_SYM).
Nothing else changes.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mlorder_core as mc  # noqa: E402
import dftzpe_core as dz  # noqa: E402

VERSION = "0.1.1"
PSEUDO_URL = "https://www.pseudo-dojo.org/pseudos/nc-sr-04_pbesol_standard_upf.tgz"
UA = {"User-Agent": "dftzpe/0.1 (open research)"}
NAMES = {"H": ("h.upf", "h-sp.upf"), "Mg": ("mg.upf", "mg-sp.upf"), "Ir": ("ir.upf", "ir-sp.upf")}
ENV = dict(os.environ, OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1",
           OMPI_ALLOW_RUN_AS_ROOT="1", OMPI_ALLOW_RUN_AS_ROOT_CONFIRM="1",
           OMPI_MCA_btl_vader_single_copy_mechanism="none",
           OMPI_MCA_rmaps_base_oversubscribe="1")

LOCK = threading.Lock()
LAUNCH = {"prefix": []}


def sha256(b):
    return hashlib.sha256(b).hexdigest()


def fetch_pseudos(pseudo_dir):
    data = None
    for k in range(6):
        try:
            req = urllib.request.Request(PSEUDO_URL, headers=UA)
            with urllib.request.urlopen(req, timeout=300) as r:
                data = r.read()
            break
        except Exception as exc:  # pragma: no cover - network
            print("pseudo download attempt %d failed: %s" % (k + 1, exc), flush=True)
            time.sleep(30)
    if data is None:
        raise SystemExit("FATAL could not download " + PSEUDO_URL)
    info = {"url": PSEUDO_URL, "bytes": len(data), "sha256": sha256(data), "files": {}}
    tgz = os.path.join(pseudo_dir, "table.tgz")
    with open(tgz, "wb") as fh:
        fh.write(data)
    with tarfile.open(tgz, "r:gz") as tf:
        members = [m for m in tf.getmembers() if m.isfile()]
        for el, wanted in NAMES.items():
            pick = None
            for w in wanted:
                pick = next((m for m in members if os.path.basename(m.name).lower() == w), None)
                if pick is not None:
                    break
            if pick is None:
                print("archive members (first 120):", flush=True)
                for m in members[:120]:
                    print("  " + m.name, flush=True)
                raise SystemExit("FATAL no UPF for %s in the archive" % el)
            b = tf.extractfile(pick).read()     # read only; nothing is extracted to disk by path
            with open(os.path.join(pseudo_dir, el + ".upf"), "wb") as fh:
                fh.write(b)
            zv = re.search(r'z_valence\s*=\s*"\s*([-+0-9.eE]+)', b.decode("latin-1"))
            info["files"][el] = {"member": pick.name, "bytes": len(b), "sha256": sha256(b),
                                 "z_valence": float(zv.group(1)) if zv else None}
    os.remove(tgz)
    return info


def run_qe(exe, inp, out, cwd, deadline):
    """Run one QE program with stdin from inp; returns exit code or 'out of time'."""
    left = deadline - time.time()
    if left < 60:
        return "out of time"
    with open(os.path.join(cwd, inp)) as fi, open(os.path.join(cwd, out), "w") as fo:
        p = subprocess.Popen(LAUNCH["prefix"] + [exe], cwd=cwd, stdin=fi, stdout=fo,
                             stderr=subprocess.STDOUT, env=ENV)
        try:
            return p.wait(timeout=left)
        except subprocess.TimeoutExpired:
            p.kill()
            p.wait()
            return "out of time"


def smoke(root, deadline):
    """Find a launch mode in which pw.x runs (direct, then mpirun -np 1)."""
    tried = []
    for prefix in ([], ["mpirun", "-np", "1", "--allow-run-as-root", "--oversubscribe"]):
        d = tempfile.mkdtemp(prefix="smoke-", dir=root)
        os.symlink(os.path.join(root, "pseudo"), os.path.join(d, "pseudo"))
        with open(os.path.join(d, "smoke.in"), "w") as fh:
            fh.write(dz.smoke_input("H.upf"))
        LAUNCH["prefix"] = prefix
        try:
            rc = run_qe("pw.x", "smoke.in", "smoke.out", d, min(deadline, time.time() + 600))
        except OSError as exc:
            rc = "oserror %s" % exc
        txt = open(os.path.join(d, "smoke.out")).read() if os.path.exists(
            os.path.join(d, "smoke.out")) else ""
        tried.append({"prefix": prefix, "rc": rc, "done": dz.job_done(txt), "tail": txt[-1500:]})
        if rc == 0 and dz.job_done(txt):
            return prefix, tried
    return None, tried


def save(res, out_dir):
    """Write dftzpe.json atomically. Other lanes may add keys while we serialise, so retry."""
    with LOCK:
        text = None
        for _ in range(20):
            try:
                text = json.dumps(res, indent=1, sort_keys=True)
                break
            except RuntimeError:          # dict changed size during iteration
                time.sleep(0.2)
        if text is None:
            return
        tmp = os.path.join(out_dir, "dftzpe.json.tmp")
        with open(tmp, "w") as fh:
            fh.write(text)
        os.replace(tmp, os.path.join(out_dir, "dftzpe.json"))


def keep(d, name, out_dir, files):
    dest = os.path.join(out_dir, "qe", name)
    os.makedirs(dest, exist_ok=True)
    for f in files:
        p = os.path.join(d, f)
        if os.path.exists(p):
            shutil.copy(p, os.path.join(dest, f))


def lane(name, root, out_dir, res, deadline):
    s = mc.structures()[name]
    nat, n_fu = len(s["atoms"]), mc.n_fu(s)
    r = res["lanes"][name] = {"nat": nat, "n_fu": n_fu, "k_ph": dz.K_PH[name], "k_e": dz.K_E[name],
                              "status": "started"}
    d = os.path.join(root, name)
    os.makedirs(d)
    os.symlink(os.path.join(root, "pseudo"), os.path.join(d, "pseudo"))
    pf = {el: el + ".upf" for el, _ in dz.SPECIES}

    def step(tag, exe, text):
        with open(os.path.join(d, tag + ".in"), "w") as fh:
            fh.write(text)
        t0 = time.time()
        rc = run_qe(exe, tag + ".in", tag + ".out", d, deadline)
        out = open(os.path.join(d, tag + ".out")).read() if os.path.exists(
            os.path.join(d, tag + ".out")) else ""
        keep(d, name, out_dir, [tag + ".in", tag + ".out"])
        print("DFTZPE_STEP %s %s rc=%s done=%s %.0f s" % (name, tag, rc, dz.job_done(out),
                                                          time.time() - t0), flush=True)
        return rc, out

    # 0. Orientation (0.1.1): same metric and crystal coordinates, symmetry-friendly axes.
    cell0 = dz.qe_cell(name, s["cellpar"])
    r["orientation"] = {"rows_angstrom": [list(x) for x in cell0],
                        "cellpar_check": dz.cellpar(cell0),
                        "point_group_order": dz.POINT_GROUP_ORDER[name]}
    try:                                   # diagnostics only; never stop the lane for them
        r["orientation"]["pred_sym_ops"] = dz.count_sym_ops(cell0, s["atoms"])
        r["orientation"]["pred_sym_ops_ase_orientation"] = dz.count_sym_ops(
            mc.cell_from_par(*s["cellpar"]), s["atoms"])
    except Exception as exc:
        r["orientation"]["pred_error"] = str(exc)
        r["orientation"]["pred_sym_ops"] = r["orientation"]["pred_sym_ops_ase_orientation"] = None

    # 1. vc-relax at the phonon k-mesh, from the DFT coordinates.
    rc, out = step("relax", "pw.x", dz.pw_input("vc-relax", cell0, s["atoms"], dz.K_PH[name],
                                                 "rx", pf))
    r["orientation"]["qe_sym_ops_relax"] = dz.qe_sym_ops(out)
    print("DFTZPE_SYM %s predicted=%s (ASE orientation %s, point group %s) qe_reported=%s" % (
        name, r["orientation"]["pred_sym_ops"], r["orientation"]["pred_sym_ops_ase_orientation"],
        dz.POINT_GROUP_ORDER[name], r["orientation"]["qe_sym_ops_relax"]), flush=True)
    r["relax"] = {"rc": rc, "converged": dz.relax_converged(out), "job_done": dz.job_done(out),
                  "final_pressure_kbar": dz.pressure_kbar(out)}
    try:
        cell, atoms = dz.parse_last_structure(out, nat)
    except Exception as exc:
        r["relax"]["parse_error"] = str(exc)
        r["status"] = "relax failed"
        save(res, out_dir)
        return
    cp = dz.cellpar(cell)
    r["relax"]["cellpar"] = cp
    r["relax"]["volume_a3"] = mc.volume(mc.cell_from_par(*cp))
    r["relax"]["ir_h_before"] = mc.ir_h_coordination(s)
    r["relax"]["ir_h_after"] = mc.ir_h_coordination({"cellpar": cp, "atoms": atoms})
    save(res, out_dir)
    print("DFTZPE_RELAX %s converged=%s P=%s kbar V=%.3f A3 IrH %s -> %s" % (
        name, r["relax"]["converged"], r["relax"]["final_pressure_kbar"], r["relax"]["volume_a3"],
        r["relax"]["ir_h_before"], r["relax"]["ir_h_after"]), flush=True)

    # 2. dense-k scf for the static energy (R1).
    rc, out = step("scf_e", "pw.x", dz.pw_input("scf", cell, atoms, dz.K_E[name], "en", pf))
    e = dz.energy_ry(out)
    r["energy"] = {"rc": rc, "job_done": dz.job_done(out), "energy_ry": e,
                   "energy_ev": None if e is None else e * dz.RY_EV,
                   "pressure_kbar": dz.pressure_kbar(out), "qe_sym_ops": dz.qe_sym_ops(out)}
    shutil.rmtree(os.path.join(d, "tmp", "en.save"), ignore_errors=True)
    save(res, out_dir)

    # 3. scf + ph.x at Gamma for the zero-point energy (Z2).
    rc, out = step("scf_ph", "pw.x", dz.pw_input("scf", cell, atoms, dz.K_PH[name], "ph", pf))
    r["scf_ph"] = {"rc": rc, "job_done": dz.job_done(out), "energy_ry": dz.energy_ry(out),
                   "qe_sym_ops": dz.qe_sym_ops(out)}
    if rc != 0 or not dz.job_done(out):
        r["status"] = "scf_ph failed"
        save(res, out_dir)
        return
    rc, out = step("ph", "ph.x", dz.ph_input("ph"))
    keep(d, name, out_dir, ["dyn.G"])
    dyn = os.path.join(d, "dyn.G")
    r["ph"] = {"rc": rc, "job_done": dz.job_done(out)}
    if rc == 0 and os.path.exists(dyn):
        try:
            f = dz.gamma_freqs_cm(open(dyn).read())
            r["ph"]["freqs_cm"] = f
            r["zpe"] = dz.zpe_gamma(f, nat, n_fu)
            print("DFTZPE_ZPE %s zpe_fu=%.5f eV imag>50=%d max_imag=%.1f max=%.1f mean=%.1f cm-1" % (
                name, r["zpe"]["zpe_fu_ev"], r["zpe"]["n_imag_over_50cm"], r["zpe"]["max_imag_cm"],
                r["zpe"]["max_cm"], r["zpe"]["mean_real_cm"]), flush=True)
        except Exception as exc:
            r["ph"]["parse_error"] = str(exc)
    r["status"] = "done" if "zpe" in r else ("out of time" if rc == "out of time" else "ph failed")
    save(res, out_dir)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--budget-s", type=float, default=40500.0)
    ap.add_argument("--workers", type=int, default=3)
    args = ap.parse_args(argv)
    t0 = time.time()
    deadline = t0 + args.budget_s
    os.makedirs(args.out, exist_ok=True)
    ref = mc.dft_reference()
    res = {"dft_zpe": VERSION, "dftzpe_core": dz.VERSION, "mlorder_core": mc.VERSION,
           "dft_reference_mev_per_atom": ref,
           "settings": {"ecutwfc_ry": dz.ECUTWFC, "ecutrho_ry": dz.ECUTRHO,
                        "smearing": "mv", "degauss_ry": dz.DEGAUSS, "k_ph": dz.K_PH, "k_e": dz.K_E,
                        "forc_conv_thr": dz.FORC_CONV, "press_conv_thr_kbar": dz.PRESS_CONV,
                        "tr2_ph": dz.TR2_PH, "functional": "PBEsol (from the pseudopotentials)",
                        "cell_orientation": "dftzpe_core.qe_cell (NOTE-HPIMD-0.7.1)"},
           "lanes": {}}
    with tempfile.TemporaryDirectory(prefix="dftzpe-") as root:
        pdir = os.path.join(root, "pseudo")
        os.makedirs(pdir)
        res["pseudo"] = fetch_pseudos(pdir)
        print("DFTZPE_PSEUDO " + json.dumps(res["pseudo"], sort_keys=True), flush=True)
        try:
            ver = subprocess.run(["dpkg-query", "-W", "quantum-espresso"], capture_output=True,
                                 text=True, timeout=60).stdout.strip()
        except Exception as exc:
            ver = "unknown (%s)" % exc
        res["qe_package"] = ver
        prefix, tried = smoke(root, deadline)
        res["launch"] = {"prefix": prefix, "tried": tried}
        save(res, args.out)
        print("DFTZPE_START dft_zpe %s qe %s launch %s" % (VERSION, ver, prefix), flush=True)
        if prefix is None:
            for t in tried:
                print("smoke %s rc=%s\n%s" % (t["prefix"], t["rc"], t["tail"]), flush=True)
            raise SystemExit("FATAL pw.x does not run in this container")
        LAUNCH["prefix"] = prefix
        with ThreadPoolExecutor(max_workers=args.workers) as ex:
            futs = {k: ex.submit(lane, k, root, args.out, res, deadline) for k in dz.STRUCTS}
            for k, fu in futs.items():
                try:
                    fu.result()
                except Exception as exc:
                    res["lanes"].setdefault(k, {})["status"] = "crashed: %s" % exc
                    print("DFTZPE_CRASH %s %s" % (k, exc), flush=True)

    lanes = res["lanes"]
    conv = {k: bool(lanes.get(k, {}).get("relax", {}).get("converged")) for k in dz.STRUCTS}
    e = {k: lanes[k]["energy"]["energy_ev"] for k in dz.STRUCTS
         if lanes.get(k, {}).get("energy", {}).get("energy_ev") is not None}
    d = mc.orderings(mc.per_fu(e, mc.structures())) if len(e) == 3 else {}
    dT = d.get("dT")
    res["dT_qe_mev_per_atom"] = dT
    res["R1"] = dz.grade_r1(dT, conv)
    zfu = {k: lanes[k]["zpe"]["zpe_fu_ev"] for k in dz.STRUCTS if "zpe" in lanes.get(k, {})}
    nim = {k: lanes[k]["zpe"]["n_imag_over_50cm"] for k in dz.STRUCTS if "zpe" in lanes.get(k, {})}
    z2, dzpe = dz.grade_z2(zfu, nim, conv)
    res["Z2"] = z2
    res["dZPE_T_mev_per_atom"] = dzpe
    if dzpe is not None and dT is not None:
        res["dT_qe_plus_dZPE_T"] = dT + dzpe
    res["total_s"] = time.time() - t0
    save(res, args.out)
    print("DFTZPE_R1 grade=%s dT_qe=%s meV/atom (Dolui PBEsol %.2f)" % (
        res["R1"], "nan" if dT is None else "%.2f" % dT, ref["dT"]), flush=True)
    print("DFTZPE_Z2 grade=%s dZPE_T=%s meV/atom" % (
        z2, "nan" if dzpe is None else "%.2f" % dzpe), flush=True)
    print("DFTZPE_DONE R1=%s Z2=%s total_s=%.0f" % (res["R1"], z2, res["total_s"]), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
