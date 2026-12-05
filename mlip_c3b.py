# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Munim, Inc. (MV2). Made with AI agents working in MV2's name.
"""mlip_c3b 0.1.0 -- control C3b of AMENDMENT-HPIMD-0.8.

    python mlip_c3b.py --model chgnet-0.3.0 --out /out
    python mlip_c3b.py --model mace-mp-0b3 --out /out
    python mlip_c3b.py --model orb-v3-cons-inf-mpa --out /out

The identical C3 test of AMENDMENT-HPIMD-0.6 for three more universal potentials. Every step
reuses the frozen mlip_order 0.1.0 / mlorder_core 0.1.0 functions (structures, single points,
relaxation settings, Ir-H coordination, orderings, grade_c3); only the calculator loaders are
new. No zero-point step. Writes <out>/c3b.json and prints MLC3B_* lines.
"""
import argparse
import json
import os
import sys
import tempfile
import time
import urllib.request

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

VERSION = "0.1.0"
MACE_0B3_URL = ("https://github.com/ACEsuit/mace-mp/releases/download/mace_mp_0b3/"
                "mace-mp-0b3-medium.model")
# key -> (pip package holding the potential, licence of that package)
MODELS = {
    "chgnet-0.3.0": ("chgnet", "BSD-3-Clause"),
    "mace-mp-0b3": ("mace-torch", "MIT"),
    "orb-v3-cons-inf-mpa": ("orb-models", "Apache-2.0"),
}
VERSION_PKGS = ("torch", "torchvision", "torchaudio", "ase", "numpy", "chgnet", "pymatgen",
                "mace-torch", "e3nn", "orb-models")


def download(url, dest_dir):
    path = os.path.join(dest_dir, os.path.basename(url))
    os.makedirs(dest_dir, exist_ok=True)
    for k in range(6):
        try:
            urllib.request.urlretrieve(url, path)
            return path
        except Exception as exc:  # pragma: no cover - network
            print("model download attempt %d failed: %s" % (k + 1, exc), flush=True)
            time.sleep(30)
    raise SystemExit("FATAL could not download " + url)


def make_calc(model):
    """Return (ASE calculator, note) for one key of MODELS."""
    if model == "chgnet-0.3.0":
        from chgnet.model import CHGNet
        from chgnet.model.dynamics import CHGNetCalculator
        try:
            net = CHGNet.load(model_name="0.3.0", use_device="cpu")
        except TypeError:
            net = CHGNet.load(model_name="0.3.0")
        return CHGNetCalculator(model=net, use_device="cpu"), "CHGNet.load(model_name='0.3.0')"
    if model == "mace-mp-0b3":
        import mlip_order as mo
        path = download(MACE_0B3_URL, os.path.join(tempfile.gettempdir(), "c3b-models"))
        print("MLC3B_MODEL %s bytes=%d sha256=%s" % (os.path.basename(path), os.path.getsize(path),
                                                    mo.sha256_file(path)), flush=True)
        from mace.calculators import mace_mp
        return (mace_mp(model=path, default_dtype="float64", device="cpu"),
                "mace_mp(%s, float64)" % os.path.basename(path))
    if model == "orb-v3-cons-inf-mpa":
        from orb_models.forcefield import pretrained
        from orb_models.forcefield.calculator import ORBCalculator
        loader = getattr(pretrained, "orb_v3_conservative_inf_mpa")
        try:
            orbff = loader(device="cpu", precision="float64")
            prec = "float64"
        except TypeError:
            orbff = loader(device="cpu")
            prec = "package default"
        return ORBCalculator(orbff, device="cpu"), "orb_v3_conservative_inf_mpa precision=" + prec
    raise SystemExit("FATAL unknown model " + model)


def versions():
    from importlib import metadata
    out = {"python": sys.version.split()[0]}
    for pkg in VERSION_PKGS:
        try:
            out[pkg] = metadata.version(pkg)
        except Exception:
            pass
    return out


def write(result, out):
    tmp = os.path.join(out, "c3b.json.tmp")
    with open(tmp, "w") as fh:
        json.dump(result, fh, indent=1, sort_keys=True)
    os.replace(tmp, os.path.join(out, "c3b.json"))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True, choices=sorted(MODELS))
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)
    t0 = time.time()
    os.makedirs(args.out, exist_ok=True)
    import torch
    torch.set_num_threads(1)
    import mlorder_core as mc
    import mlip_order as mo
    structs = mc.structures()
    ref = mc.dft_reference()
    calc, note = make_calc(args.model)
    vers = versions()
    print("MLC3B_START mlip_c3b %s mlip_order %s mlorder_core %s model %s calc %s versions %s" % (
        VERSION, mo.VERSION, mc.VERSION, args.model, note, json.dumps(vers, sort_keys=True)),
        flush=True)
    res = {"mlip_c3b": VERSION, "mlip_order": mo.VERSION, "mlorder_core": mc.VERSION,
           "model": args.model, "calculator": note, "package": MODELS[args.model][0],
           "package_licence": MODELS[args.model][1], "versions": vers,
           "dft_reference_mev_per_atom": ref,
           "settings": {"fmax": mo.FMAX, "max_steps": mo.MAX_STEPS, "zpe": "not part of C3b"},
           "single_point": {}, "relaxed": {}}

    sp = {}
    for k in mc.ORDER:
        at = mo.to_atoms(structs[k])
        at.calc = calc
        sp[k] = float(at.get_potential_energy())
        res["single_point"][k] = {"energy_ev": sp[k]}
    res["single_point_orderings"] = mc.orderings(mc.per_fu(sp, structs))
    print("MLC3B_SP " + json.dumps(res["single_point_orderings"], sort_keys=True), flush=True)
    write(res, args.out)

    e_rel, conv = {}, {}
    for k in mc.ORDER:
        at, info = mo.relax(mo.to_atoms(structs[k]), calc)
        info["ir_h_before"] = mc.ir_h_coordination(structs[k])
        info["ir_h_after"] = mc.ir_h_coordination(mo.as_struct(at, structs[k]))
        e_rel[k], conv[k] = info["energy_ev"], info["converged"]
        res["relaxed"][k] = info
        print("MLC3B_RELAX %s E=%.6f eV steps=%d fmax=%.4f stress=%.3f GPa conv=%s IrH %s -> %s" % (
            k, info["energy_ev"], info["steps"], info["filter_fmax"], info["stress_max_gpa"],
            info["converged"], info["ir_h_before"], info["ir_h_after"]), flush=True)
        write(res, args.out)
    d = mc.orderings(mc.per_fu(e_rel, structs))
    c3 = mc.grade_c3(d, conv)
    res["relaxed_orderings"] = d
    res["C3"] = c3
    res["total_s"] = time.time() - t0
    write(res, args.out)
    print("MLC3B_C3 model=%s grade=%s dA=%.2f dT=%.2f d7=%.2f (DFT dA=%.2f dT=%.2f d7=%.2f)" % (
        args.model, c3, d.get("dA", float("nan")), d.get("dT", float("nan")),
        d.get("d7", float("nan")), ref["dA"], ref["dT"], ref["d7"]), flush=True)
    print("MLC3B_DONE model=%s C3=%s total_s=%.0f" % (args.model, c3, res["total_s"]), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
