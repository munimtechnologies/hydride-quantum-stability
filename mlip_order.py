# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Munim, Inc. (MV2). Made with AI agents working in MV2's name.
"""mlip_order 0.1.0 -- control C3 and question Z1 of AMENDMENT-HPIMD-0.6.

    python mlip_order.py --model mattersim-5m --out /out --budget-s 25000
    python mlip_order.py --model mace-mpa-0 --out /out --budget-s 25000

For one universal potential (the same model file the PIMD runs use):
1. single-point energies of the five Dolui et al. PBEsol structures (information);
2. full relaxation (atoms + cell, scalar pressure 0) of each, from the DFT coordinates;
3. dA, dT, d7 from relaxed energies, graded FAITHFUL / BLIND / NOT GRADABLE (frozen rules in
   mlorder_core);
4. harmonic zero-point energy per formula unit from +-DELTA finite displacements in a 2x2x2
   supercell of each relaxed structure (needed set first), graded NO RESCUE / RESCUE.
Writes /out/mlorder.json and prints MLORDER_* lines.
"""
import argparse
import hashlib
import json
import os
import sys
import tempfile
import time
import urllib.request

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import numpy as np  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mlorder_core as mc  # noqa: E402

VERSION = "0.1.0"
MACE_URL = "https://github.com/ACEsuit/mace-mp/releases/download/mace_mpa_0/mace-mpa-0-medium.model"
MODELS = ("mattersim-5m", "mace-mpa-0")
FMAX = 0.005
MAX_STEPS = 1500
DELTA = 0.01
REP = (2, 2, 2)
HBAR_SQRT = 0.0646541   # hbar * sqrt(eV / (A^2 amu)) in eV
EV_PER_CM = 1.239842e-4
GPA_PER_EV_A3 = 160.21766


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def make_calc(model):
    if model == "mattersim-5m":
        from mattersim.forcefield import MatterSimCalculator
        return MatterSimCalculator(load_path="MatterSim-v1.0.0-5M.pth", device="cpu")
    if model == "mace-mpa-0":
        path = os.path.join(tempfile.gettempdir(), "mlorder-models", os.path.basename(MACE_URL))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        for k in range(6):
            try:
                urllib.request.urlretrieve(MACE_URL, path)
                break
            except Exception as exc:  # pragma: no cover - network
                print("model download attempt %d failed: %s" % (k + 1, exc), flush=True)
                time.sleep(30)
        else:
            raise SystemExit("FATAL could not download " + MACE_URL)
        print("MLORDER_MODEL %s bytes=%d sha256=%s" % (os.path.basename(path),
                                                      os.path.getsize(path), sha256_file(path)),
              flush=True)
        from mace.calculators import mace_mp
        return mace_mp(model=path, default_dtype="float64", device="cpu")
    raise SystemExit("FATAL unknown model " + model)


def versions():
    from importlib import metadata
    out = {"python": sys.version.split()[0], "numpy": np.__version__}
    for pkg in ("torch", "ase", "mace-torch", "e3nn", "mattersim", "torch_geometric"):
        try:
            out[pkg] = metadata.version(pkg)
        except Exception:
            pass
    return out


def to_atoms(s):
    from ase import Atoms
    cell = np.array(mc.cell_from_par(*s["cellpar"]))
    return Atoms(symbols=[a[0] for a in s["atoms"]],
                 scaled_positions=np.array([a[1:] for a in s["atoms"]]), cell=cell, pbc=True)


def as_struct(at, template):
    """mlorder_core structure dict of a relaxed Atoms object (for coordination counts)."""
    cp = [float(x) for x in at.cell.cellpar()]
    frac = at.get_scaled_positions(wrap=True)
    return {"name": template["name"], "cellpar": cp,
            "atoms": [(sym,) + tuple(float(x) for x in f)
                      for sym, f in zip(at.get_chemical_symbols(), frac)]}


def relax(at, calc):
    from ase.filters import FrechetCellFilter
    from ase.optimize import BFGS
    at = at.copy()
    at.calc = calc
    filt = FrechetCellFilter(at, scalar_pressure=0.0)
    opt = BFGS(filt, logfile=None, maxstep=0.1)
    opt.run(fmax=FMAX, steps=MAX_STEPS)
    gf = np.asarray(filt.get_forces(), float)
    gmax = float(np.sqrt((gf ** 2).sum(axis=1)).max())
    f = np.asarray(at.get_forces(), float)
    stress = np.asarray(at.get_stress(voigt=True), float) * GPA_PER_EV_A3
    info = {"steps": int(opt.nsteps), "filter_fmax": gmax,
            "atom_fmax": float(np.sqrt((f ** 2).sum(axis=1)).max()),
            "stress_max_gpa": float(np.abs(stress).max()),
            "converged": bool(gmax <= FMAX + 1e-9),
            "energy_ev": float(at.get_potential_energy()),
            "volume": float(at.get_volume()), "cellpar": [float(x) for x in at.cell.cellpar()]}
    return at, info


def zpe(at, calc, n_fu, deadline):
    """Harmonic ZPE per formula unit (eV) from a 2x2x2 supercell; None if out of time."""
    sc = at.repeat(REP)
    sc.calc = calc
    n = len(sc)
    pos0 = sc.get_positions().copy()
    phi = np.zeros((3 * n, 3 * n))
    for i in range(n):
        if time.time() > deadline:
            return None
        for k in range(3):
            p = pos0.copy()
            p[i, k] += DELTA
            sc.set_positions(p)
            fp = np.asarray(sc.get_forces(), float).copy()
            p[i, k] -= 2 * DELTA
            sc.set_positions(p)
            fm = np.asarray(sc.get_forces(), float).copy()
            phi[3 * i + k, :] = -(fp - fm).ravel() / (2 * DELTA)
    sc.set_positions(pos0)
    phi = 0.5 * (phi + phi.T)
    m3 = np.repeat(sc.get_masses(), 3)
    w2 = np.linalg.eigvalsh(phi / np.sqrt(np.outer(m3, m3)))
    hw = HBAR_SQRT * np.sign(w2) * np.sqrt(np.abs(w2))
    order = np.argsort(np.abs(hw))
    keep = np.ones(len(hw), bool)
    keep[order[:3]] = False                      # three acoustic modes at Gamma
    real = hw[keep & (hw > 0)]
    imag_cm = -hw[keep & (hw < 0)] / EV_PER_CM
    ncell = REP[0] * REP[1] * REP[2]
    return {"zpe_fu_ev": float(0.5 * real.sum() / (n_fu * ncell)),
            "n_modes": int(keep.sum()),
            "n_imag_over_50cm": int((imag_cm > mc.ZPE_IMAG_CM).sum()),
            "max_imag_cm": float(imag_cm.max()) if imag_cm.size else 0.0,
            "max_cm": float(hw.max() / EV_PER_CM),
            "mean_real_cm": float(real.mean() / EV_PER_CM) if real.size else 0.0}


def write(result, out):
    tmp = os.path.join(out, "mlorder.json.tmp")
    with open(tmp, "w") as fh:
        json.dump(result, fh, indent=1, sort_keys=True)
    os.replace(tmp, os.path.join(out, "mlorder.json"))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True, choices=MODELS)
    ap.add_argument("--out", required=True)
    ap.add_argument("--budget-s", type=float, default=25000.0)
    args = ap.parse_args(argv)
    t0 = time.time()
    deadline = t0 + args.budget_s
    os.makedirs(args.out, exist_ok=True)
    import torch
    torch.set_num_threads(1)
    structs = mc.structures()
    ref = mc.dft_reference()
    calc = make_calc(args.model)
    vers = versions()
    print("MLORDER_START mlip_order %s mlorder_core %s model %s versions %s" % (
        VERSION, mc.VERSION, args.model, json.dumps(vers, sort_keys=True)), flush=True)
    res = {"mlip_order": VERSION, "mlorder_core": mc.VERSION, "model": args.model,
           "versions": vers, "dft_reference_mev_per_atom": ref,
           "settings": {"fmax": FMAX, "max_steps": MAX_STEPS, "delta": DELTA, "rep": REP,
                        "mace_dtype": "float64"},
           "single_point": {}, "relaxed": {}, "zpe": {}}

    sp = {}
    for k in mc.ORDER:
        at = to_atoms(structs[k])
        at.calc = calc
        sp[k] = float(at.get_potential_energy())
        res["single_point"][k] = {"energy_ev": sp[k]}
    res["single_point_orderings"] = mc.orderings(mc.per_fu(sp, structs))
    print("MLORDER_SP " + json.dumps(res["single_point_orderings"], sort_keys=True), flush=True)
    write(res, args.out)

    relaxed_atoms, e_rel, conv = {}, {}, {}
    for k in mc.ORDER:
        at, info = relax(to_atoms(structs[k]), calc)
        info["ir_h_before"] = mc.ir_h_coordination(structs[k])
        info["ir_h_after"] = mc.ir_h_coordination(as_struct(at, structs[k]))
        relaxed_atoms[k], e_rel[k], conv[k] = at, info["energy_ev"], info["converged"]
        res["relaxed"][k] = info
        print("MLORDER_RELAX %s E=%.6f eV steps=%d fmax=%.4f stress=%.3f GPa conv=%s IrH %s -> %s" % (
            k, info["energy_ev"], info["steps"], info["filter_fmax"], info["stress_max_gpa"],
            info["converged"], info["ir_h_before"], info["ir_h_after"]), flush=True)
        write(res, args.out)
    d = mc.orderings(mc.per_fu(e_rel, structs))
    c3 = mc.grade_c3(d, conv)
    res["relaxed_orderings"] = d
    res["C3"] = c3
    print("MLORDER_C3 model=%s grade=%s dA=%.2f dT=%.2f d7=%.2f (DFT dA=%.2f dT=%.2f d7=%.2f)" % (
        args.model, c3, d.get("dA", float("nan")), d.get("dT", float("nan")),
        d.get("d7", float("nan")), ref["dA"], ref["dT"], ref["d7"]), flush=True)
    write(res, args.out)

    zfu, nim = {}, {}
    for k in mc.ZPE_SET + ("Mg2IrH6-Amm2", "Mg2IrH7-Fm-3m"):
        z = zpe(relaxed_atoms[k], calc, mc.n_fu(structs[k]), deadline)
        if z is None:
            res["zpe"][k] = {"status": "out of time"}
            print("MLORDER_ZPE %s out of time" % k, flush=True)
            write(res, args.out)
            continue
        res["zpe"][k] = z
        zfu[k], nim[k] = z["zpe_fu_ev"], z["n_imag_over_50cm"]
        print("MLORDER_ZPE %s zpe_fu=%.5f eV imag>50=%d max_imag=%.1f cm-1 max=%.1f cm-1" % (
            k, z["zpe_fu_ev"], z["n_imag_over_50cm"], z["max_imag_cm"], z["max_cm"]), flush=True)
        write(res, args.out)
    z1, dz = mc.grade_z1(zfu, nim, ref["dT"])
    res["Z1"] = z1
    res["dZPE_T_mev_per_atom"] = dz
    if "Mg2IrH6-Amm2" in zfu and "Mg2IrH6-Fm-3m" in zfu:
        res["dZPE_A_mev_per_atom"] = 1000.0 * (
            zfu["Mg2IrH6-Fm-3m"] - zfu["Mg2IrH6-Amm2"]) / mc.ATOMS_PER_FU_H6
    print("MLORDER_Z1 model=%s grade=%s dZPE_T=%s meV/atom" % (
        args.model, z1, "nan" if dz is None else "%.2f" % dz), flush=True)
    res["total_s"] = time.time() - t0
    write(res, args.out)
    print("MLORDER_DONE model=%s C3=%s Z1=%s total_s=%.0f" % (args.model, c3, z1, res["total_s"]),
          flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
