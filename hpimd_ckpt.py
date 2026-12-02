# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Munim, Inc. (MV2). Made with AI agents working in MV2's name.
"""hpimd_ckpt 0.1.0 -- checkpoint / resume for the pre-registered 16-bead PIMD runs.

    python hpimd_ckpt.py --model mattersim-5m --kind tgt --run 1 --out /out --budget-s 40500
    python hpimd_ckpt.py --model mattersim-5m --kind tgt --run 1 --out /out --budget-s 40500 \
        --ckpt-in /work/pimd-Mg2IrH6-80K.ckpt.npz --ckpt-sha256 <64 hex>

Why (draft AMENDMENT-HPIMD-0.5): a 16-bead PIMD run costs about 40 s per fs on the Blade and
about 200 s per fs on Tango (hpimd-pau-mpa-v1: 92.5 fs in 18,526 s). The queue cannot be told
which machine to use and caps a job at 720 minutes, so a run that lands on a slow machine ends
NOT GRADABLE and its compute is lost. With a checkpoint, a run that stops on its budget can be
continued by the next job from exactly where it stopped, on any machine.

What it changes: nothing in the physics. hpimd_core 0.1.0 (integrator, structures, metrics,
thresholds) and hpimd_sim 0.1.1 (model loading, force evaluation, H-position preparation, seeds,
outputs) are imported unchanged. The trajectory loop is the one of hpimd_sim.run_one, plus:
- the full integrator state (bead positions q, velocities v, forces f, energies e, step count and
  the PCG64 random-generator state) and the recorded history are written to <tag>.ckpt.npz every
  --ckpt-every-s seconds and when the segment ends, atomically (temporary file + rename);
- --ckpt-in continues from such a file after checking its sha256 (FATAL on mismatch) and that its
  run (tag, seed, beads, model, kind, target length, H position) is the one asked for (FATAL);
- the target length is fixed at --target-fs (default 1000 fs, the pre-registration's first
  choice) instead of being chosen from a speed estimate, and there is no 'cannot fit' stop: a
  segment that runs out of budget is continued by the next job (HPIMD_CHAIN next=yes).
Continuing from a checkpoint reproduces an uninterrupted run bit for bit when the forces are
evaluated on the same machine (tested); on another machine the continuation is the same Markov
chain with that machine's floating-point forces.
The class, metrics and grading rules of each segment's summary are those of hpimd 0.1.1.
"""
import argparse
import hashlib
import io
import json
import multiprocessing as mp
import os
import re
import sys
import time
from concurrent.futures import ProcessPoolExecutor

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import numpy as np  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import hpimd_core as hc  # noqa: E402
import hpimd_sim as hs  # noqa: E402

VERSION = "0.1.0"
REQUIRED_SIM = "0.1.1"
REQUIRED_CORE = "0.1.0"
TARGET_FS = 1000.0
CKPT_EVERY_S = 1800.0
MATCH_KEYS = ("tag", "P", "seed", "length_fs", "x_best", "model", "kind", "run_index")


def _js(o):
    """JSON fallback for numpy values in metric dicts."""
    if hasattr(o, "tolist"):
        return o.tolist()
    return float(o)


def rng_state_json(rng):
    return json.dumps(rng.bit_generator.state)


def set_rng_state(rng, text):
    rng.bit_generator.state = json.loads(text)


def chain_next(summ, length_fs):
    """True when a later job should continue this run: it stopped on its budget short of the
    target length. Any other stop (complete, forces, unphysical contact) ends the run."""
    return summ.get("stop") == "budget" and float(summ.get("achieved_fs", 0.0)) < float(length_fs)


def save_checkpoint(path, rp, hist, meta):
    """Write the integrator state and history; return (sha256, bytes) of the file."""
    meta = dict(meta)
    meta.update({
        "ckpt_version": VERSION, "hpimd_sim": hs.VERSION, "hpimd_core": hc.VERSION,
        "nstep": int(rp.nstep), "rng": rng_state_json(rp.rng),
        "frames": hist["frames"],
        "times": [float(t) for t in hist["times"]],
        "extra": [[float(x) for x in e] for e in hist["extra"]],
    })
    cents = (np.stack(hist["cents"]).astype(np.float32) if hist["cents"]
             else np.zeros((0,) + rp.q.shape[1:], np.float32))
    buf = io.BytesIO()
    np.savez_compressed(buf, meta=np.array(json.dumps(meta, default=_js)),
                        q=np.asarray(rp.q, float), v=np.asarray(rp.v, float),
                        f=np.asarray(rp.f, float), e=np.asarray(rp.e, float), cents=cents)
    data = buf.getvalue()
    tmp = path + ".tmp"
    with open(tmp, "wb") as fh:
        fh.write(data)
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(tmp, path)
    return hashlib.sha256(data).hexdigest(), len(data)


def load_checkpoint(path, want_sha256):
    """(meta, arrays) of a checkpoint whose sha256 must equal want_sha256 (FATAL otherwise)."""
    if not re.fullmatch(r"[0-9a-f]{64}", str(want_sha256 or "")):
        raise SystemExit("FATAL --ckpt-sha256 must be 64 lowercase hex characters")
    with open(path, "rb") as fh:
        data = fh.read()
    got = hashlib.sha256(data).hexdigest()
    if got != want_sha256:
        raise SystemExit("FATAL checkpoint %s sha256 %s != pinned %s" % (path, got, want_sha256))
    z = np.load(io.BytesIO(data), allow_pickle=False)
    meta = json.loads(str(z["meta"]))
    arrays = {k: np.array(z[k]) for k in ("q", "v", "f", "e", "cents")}
    if meta.get("ckpt_version") != VERSION:
        raise SystemExit("FATAL checkpoint version %r != %s" % (meta.get("ckpt_version"), VERSION))
    print("HPIMD_RESUME file=%s sha256=%s bytes=%d tag=%s nstep=%d fs=%.1f" % (
        os.path.basename(path), got, len(data), meta.get("tag"), int(meta["nstep"]),
        int(meta["nstep"]) * hs.DT), flush=True)
    return meta, arrays


def restore(rp, hist, meta, arrays):
    """Put a checkpoint's state into a freshly built integrator and history."""
    for k in ("q", "v", "f"):
        if arrays[k].shape != rp.q.shape:
            raise SystemExit("FATAL checkpoint %s shape %s != %s" % (k, arrays[k].shape, rp.q.shape))
    if arrays["e"].shape != (rp.P,):
        raise SystemExit("FATAL checkpoint e shape %s != (%d,)" % (arrays["e"].shape, rp.P))
    n = len(meta["times"])
    if not (len(meta["frames"]) == len(meta["extra"]) == arrays["cents"].shape[0] == n):
        raise SystemExit("FATAL checkpoint history lengths disagree")
    rp.q = arrays["q"].astype(float).copy()
    rp.v = arrays["v"].astype(float).copy()
    rp.f = arrays["f"].astype(float).copy()
    rp.e = arrays["e"].astype(float).copy()
    rp.nstep = int(meta["nstep"])
    set_rng_state(rp.rng, meta["rng"])
    hist["frames"] = [dict(fr) for fr in meta["frames"]]
    hist["times"] = [float(t) for t in meta["times"]]
    hist["extra"] = [tuple(float(x) for x in e) for e in meta["extra"]]
    hist["cents"] = [arrays["cents"][i] for i in range(n)]


def advance(rp, nsteps, deadline, record, on_ckpt, ckpt_every, limit=None, clock=time.time,
            progress=None):
    """The hpimd_sim.run_one loop, plus periodic checkpoints and an optional step limit for
    this segment (a stop at the limit counts as a budget stop). Returns (forces_bad, stop)."""
    bad = not rp.forces_ok()
    stop = "forces" if bad else ""
    last = clock()
    while not bad and rp.nstep < nsteps:
        if clock() > deadline or (limit is not None and rp.nstep >= limit):
            stop = "budget"
            break
        rp.step()
        if not rp.forces_ok():
            bad, stop = True, "forces"
            break
        if rp.nstep % hs.STRIDE == 0:
            fm = record()
            if fm["min_hh"] < hc.MIN_HH or fm["min_heavy"] < hc.MIN_HEAVY:
                stop = "unphysical contact"
                break
        if progress is not None and rp.nstep % 200 == 0:
            progress()
        if clock() - last >= ckpt_every:
            on_ckpt()
            last = clock()
    return bad, stop


def run_pimd(name, T, length_fs, x_best, seed, deadline, outdir, force_factory, resume=None,
             ckpt_every=CKPT_EVERY_S, stop_after_steps=None, meta_extra=None, clock=time.time):
    """One segment of a pre-registered PIMD run (16 beads, as hpimd_sim.run_one)."""
    s = hc.SYSTEMS[name]
    sym, r0, cell = hc.a2bh6(s["A"], s["B"], s["a"], x_best, n=2)
    m = np.array([hc.MASS[x] for x in sym])
    isH = np.array([x == "H" for x in sym])
    P = hs.P_BEADS
    tag = "pimd-%s-%dK" % (name, int(T))
    meta = {"tag": tag, "system": name, "T": float(T), "P": P, "seed": int(seed),
            "length_fs": float(length_fs), "x_best": float(x_best)}
    meta.update(meta_extra or {})
    t_start = clock()
    rp = hc.RingPolymerLangevin(r0, m, P, T, hs.DT, hs.GAMMA0, force_factory(tuple(sym), cell), seed)
    hist = {"frames": [], "times": [], "cents": [], "extra": []}
    segments, seconds_before, resumed_from = [], 0.0, None

    def record():
        c = rp.centroid()
        fm = hc.frame_metrics(c, r0, sym, m, cell)
        rg = float(np.sqrt(np.mean(np.sum((rp.q[:, isH] - c[None, isH]) ** 2, axis=2))))
        hist["frames"].append(fm)
        hist["times"].append(rp.nstep * hs.DT)
        hist["cents"].append(c.astype(np.float32))
        hist["extra"].append((float(np.mean(rp.e)) / len(sym), rp.kinetic_T(), rg))
        return fm

    if resume is not None:
        rmeta, arrays = resume
        for k in MATCH_KEYS:
            if rmeta.get(k) != meta.get(k):
                raise SystemExit("FATAL checkpoint %s=%r but this job has %r" % (
                    k, rmeta.get(k), meta.get(k)))
        if not np.allclose(np.asarray(rmeta.get("r0"), float), r0, rtol=0, atol=1e-9):
            raise SystemExit("FATAL checkpoint r0 differs from the structure rebuilt here")
        restore(rp, hist, rmeta, arrays)
        segments = list(rmeta.get("segments", []))
        seconds_before = float(rmeta.get("seconds_total", 0.0))
        resumed_from = rmeta.get("self_sha256_hint")
    else:
        record()
    step0 = rp.nstep
    nsteps = int(round(length_fs / hs.DT))
    limit = None if stop_after_steps is None else step0 + int(stop_after_steps)
    ckpt_path = os.path.join(outdir, tag + ".ckpt.npz")
    last_ckpt = {"sha256": None, "bytes": 0}

    def write_ckpt(final=False):
        seg = {"from_step": step0, "to_step": int(rp.nstep), "seconds": clock() - t_start,
               "final": bool(final)}
        cm = dict(meta)
        cm.update({"r0": r0.tolist(), "segments": segments + [seg],
                   "seconds_total": seconds_before + (clock() - t_start)})
        sha, nb = save_checkpoint(ckpt_path, rp, hist, cm)
        last_ckpt.update({"sha256": sha, "bytes": nb})
        print("HPIMD_CKPT %s nstep=%d fs=%.1f bytes=%d sha256=%s final=%s" % (
            tag, rp.nstep, rp.nstep * hs.DT, nb, sha, final), flush=True)

    def progress():
        fm = hist["frames"][-1]
        e = hist["extra"][-1]
        print("  %s t=%.0f fs  T_kin=%.1f K  epot/atom=%.4f eV  D=%.3f W=%.3f F=%.3f "
              "clusters=%.3f min_hh=%.3f h_rg=%.3f  %.0f s" % (
                  tag, rp.nstep * hs.DT, e[1], e[0], fm["dimer"], fm["wander"], fm["host_out"],
                  fm["clusters"], fm["min_hh"], e[2], clock() - t_start), flush=True)

    bad, stop = advance(rp, nsteps, deadline, record, write_ckpt, ckpt_every, limit=limit,
                        clock=clock, progress=progress)
    write_ckpt(final=True)
    seg_seconds = clock() - t_start
    achieved = rp.nstep * hs.DT
    summ = hc.summarize(hist["frames"], hist["times"], achieved, min_len_fs=hs.MIN_FS,
                        forces_bad=bad)
    ex_ = np.array(hist["extra"])
    times = np.array(hist["times"])
    half = times >= 0.5 * achieved
    summ.update({"tag": tag, "mode": "pimd", "system": name, "T": T, "P": P,
                 "planned_fs": length_fs, "achieved_fs": achieved,
                 "stop": stop or "complete", "seed": seed,
                 "seconds": seconds_before + seg_seconds, "segment_seconds": seg_seconds,
                 "segment_from_fs": step0 * hs.DT, "segments": len(segments) + 1,
                 "resumed": resume is not None, "resumed_from_sha256": resumed_from,
                 "ckpt_sha256": last_ckpt["sha256"], "ckpt_bytes": last_ckpt["bytes"],
                 "T_kin_window": float(ex_[half, 1].mean()) if half.any() else float("nan"),
                 "h_rg_window": float(ex_[half, 2].mean()) if half.any() else float("nan"),
                 "epot_first": float(ex_[0, 0]), "epot_last": float(ex_[-1, 0])})
    summ["chain_next"] = chain_next(summ, length_fs)
    np.savez_compressed(os.path.join(outdir, tag + ".npz"), centroids=np.stack(hist["cents"]),
                        times=times, r0=r0, cell=cell, symbols=np.array(sym))
    with open(os.path.join(outdir, tag + "_frames.csv"), "w") as fh:
        fh.write("t_fs,dimer,wander,host_out,h_disp,host_disp,min_hh,min_heavy,clusters,"
                 "epot_per_atom,T_kin,h_rg\n")
        for t, fm, e in zip(hist["times"], hist["frames"], hist["extra"]):
            fh.write("%.1f,%.5f,%.5f,%.5f,%.5f,%.5f,%.5f,%.5f,%.5f,%.6f,%.2f,%.5f\n" % (
                t, fm["dimer"], fm["wander"], fm["host_out"], fm["h_disp"], fm["host_disp"],
                fm["min_hh"], fm["min_heavy"], fm["clusters"], e[0], e[1], e[2]))
    print("HPIMD_RUN %s P=%d planned_fs=%.0f achieved_fs=%.1f stop=%s class=%s D=%s W=%s F=%s "
          "clusters=%s min_hh=%.3f min_heavy=%.3f T_kin=%.1f h_rg=%.3f secs=%.0f segment=%d "
          "from_fs=%.1f" % (
              tag, P, length_fs, achieved, summ["stop"], summ["class"],
              hs._f(summ.get("dimer")), hs._f(summ.get("wander")), hs._f(summ.get("host_out")),
              hs._f(summ.get("clusters")), min(fr["min_hh"] for fr in hist["frames"]),
              min(fr["min_heavy"] for fr in hist["frames"]), summ["T_kin_window"],
              summ["h_rg_window"], summ["seconds"], summ["segments"], step0 * hs.DT), flush=True)
    print("HPIMD_CHAIN %s next=%s achieved_fs=%.1f target_fs=%.0f" % (
        tag, "yes" if summ["chain_next"] else "no", achieved, length_fs), flush=True)
    return summ


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True, choices=hs.MODELS)
    ap.add_argument("--kind", required=True, choices=sorted(hs.RUNS))
    ap.add_argument("--run", type=int, required=True, help="index of one PIMD run in RUNS[kind]")
    ap.add_argument("--out", required=True)
    ap.add_argument("--budget-s", type=float, default=40500.0)
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--target-fs", type=float, default=TARGET_FS)
    ap.add_argument("--ckpt-in", default="")
    ap.add_argument("--ckpt-sha256", default="")
    ap.add_argument("--ckpt-every-s", type=float, default=CKPT_EVERY_S)
    args = ap.parse_args(argv)
    if hs.VERSION != REQUIRED_SIM or hc.VERSION != REQUIRED_CORE:
        raise SystemExit("FATAL needs hpimd_sim %s and hpimd_core %s, found %s and %s" % (
            REQUIRED_SIM, REQUIRED_CORE, hs.VERSION, hc.VERSION))
    (idx, (mode, name, T, primary)), = hs.select_runs(args.kind, str(args.run))
    if mode != "pimd":
        raise SystemExit("FATAL hpimd_ckpt continues PIMD runs only; run %d is %s" % (idx, mode))
    if args.target_fs not in hs.PIMD_CHOICES:
        raise SystemExit("FATAL --target-fs must be one of %s" % (hs.PIMD_CHOICES,))
    resume = load_checkpoint(args.ckpt_in, args.ckpt_sha256) if args.ckpt_in else None
    if resume is not None:
        resume[0]["self_sha256_hint"] = args.ckpt_sha256
    t0 = time.time()
    deadline = t0 + args.budget_s
    os.makedirs(args.out, exist_ok=True)
    print("hpimd_ckpt %s, hpimd_sim %s, hpimd_core %s, model %s, kind %s, run %d, workers %d, "
          "budget %.0f s, target %.0f fs, resume %s" % (
              VERSION, hs.VERSION, hc.VERSION, args.model, args.kind, idx, args.workers,
              args.budget_s, args.target_fs, "yes" if resume else "no"), flush=True)
    model_path = hs.fetch_model(args.model)
    ctx = mp.get_context("spawn")
    with ProcessPoolExecutor(1, mp_context=ctx, initializer=hs._init,
                             initargs=(args.model, model_path)) as warm:
        hs.pmap(warm, hs._eval, [(("H", "H"), 10.0 * np.eye(3),
                                  np.array([[0, 0, 0], [0.74, 0, 0]]))])
    vers = hs.versions()
    print("HPIMD_VERSIONS " + json.dumps(vers, sort_keys=True), flush=True)
    result = {"hpimd_ckpt": VERSION, "hpimd_sim": hs.VERSION, "hpimd_core": hc.VERSION,
              "model": args.model, "kind": args.kind, "versions": vers, "runs": [],
              "selected": [idx], "target_fs": args.target_fs}
    rc = 0
    try:
        with ProcessPoolExecutor(args.workers, mp_context=ctx, initializer=hs._init,
                                 initargs=(args.model, model_path)) as ex:
            if resume is not None:
                prep = resume[0]["prep"]
                result["prep_from_checkpoint"] = True
            else:
                prep = {name: hs.prep_system(ex, name)}
            result["prep"] = prep

            def factory(symt, cell):
                def ff(q):
                    res = hs.pmap(ex, hs._eval, [(symt, cell, q[j]) for j in range(q.shape[0])])
                    return np.stack([r[1] for r in res]), np.array([r[0] for r in res])
                return ff

            print("HPIMD_PLAN " + json.dumps({"mode": "checkpointed", "target_fs": args.target_fs,
                                              "budget_s": args.budget_s,
                                              "ckpt_every_s": args.ckpt_every_s},
                                             sort_keys=True), flush=True)
            summ = run_pimd(name, T, args.target_fs, prep[name]["x_best"], hs.SEED0 + idx,
                            deadline, args.out, factory, resume=resume,
                            ckpt_every=args.ckpt_every_s,
                            meta_extra={"model": args.model, "kind": args.kind,
                                        "run_index": idx, "prep": prep})
            summ["primary"] = primary
            summ["run_index"] = idx
            result["runs"].append(summ)
            hs.write_json(result, args.out)
    except hs.WorkerDied as exc:
        result["error"] = "worker died: %s" % exc
        print("HPIMD_ERROR a worker process died (likely killed for memory): %s" % exc,
              flush=True)
        rc = 3
    classes = {r["tag"]: r["class"] for r in result["runs"]}
    print("HPIMD_CLASSES model=%s kind=%s %s" % (args.model, args.kind,
                                                 json.dumps(classes, sort_keys=True)), flush=True)
    result["total_s"] = time.time() - t0
    result["exit"] = rc
    hs.write_json(result, args.out)
    print("HPIMD_DONE total_s=%.0f exit=%d" % (result["total_s"], rc), flush=True)
    return rc


if __name__ == "__main__":
    sys.exit(main())
