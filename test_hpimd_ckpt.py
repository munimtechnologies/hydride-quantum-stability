# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Munim, Inc. (MV2). Made with AI agents working in MV2's name.
"""Unit tests of hpimd_ckpt 0.1.0 (draft AMENDMENT-HPIMD-0.5): a run continued from a
checkpoint must be bit-for-bit the run that was never interrupted (same forces), a checkpoint
must be refused when its sha256 or its run differs, and a full 1000 fs checkpoint must stay
under the 2,000,000-byte limit of the publish lane. Forces are a harmonic stand-in, so no model
or torch is needed (numpy and POSIX only). Every temporary folder is removed afterwards."""
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

try:
    import numpy as np
    import hpimd_core as hc
    import hpimd_sim as hs
    import hpimd_ckpt as ck
except ImportError:  # pragma: no cover
    ck = None

OK = ck is not None and os.name == "posix"
FAR = 1e18  # a deadline that never comes


def harmonic(center, k=2.0):
    """force_fn for RingPolymerLangevin: f = -k (q - center), e = k/2 |q - center|^2 per bead."""
    def ff(q):
        d = q - center[None]
        return -k * d, 0.5 * k * np.sum(d * d, axis=(1, 2))
    return ff


def factory_for(name, k=2.0):
    s = hc.SYSTEMS[name]

    def factory(symt, cell):
        _, r0, _ = hc.a2bh6(s["A"], s["B"], s["a"], X_BEST[name], n=2)
        return harmonic(r0, k)
    return factory


X_BEST = {"Li2AuH6": 0.26, "Mg2IrH6": 0.25}
META = {"model": "mattersim-5m", "kind": "ctrl", "run_index": 2,
        "prep": {"Li2AuH6": {"x_best": 0.26}}}


@unittest.skipUnless(OK, "needs numpy and POSIX")
class TestBasics(unittest.TestCase):
    def test_versions(self):
        self.assertEqual(ck.VERSION, "0.1.0")
        self.assertEqual(hs.VERSION, ck.REQUIRED_SIM)
        self.assertEqual(hc.VERSION, ck.REQUIRED_CORE)
        self.assertEqual(ck.TARGET_FS, 1000.0)
        self.assertIn(ck.TARGET_FS, hs.PIMD_CHOICES)

    def test_rng_roundtrip(self):
        rng = np.random.default_rng(20261124)
        rng.standard_normal(7)
        saved = ck.rng_state_json(rng)
        a = rng.standard_normal(50)
        ck.set_rng_state(rng, saved)
        b = rng.standard_normal(50)
        self.assertTrue(np.array_equal(a, b))

    def test_chain_next(self):
        self.assertTrue(ck.chain_next({"stop": "budget", "achieved_fs": 200.0}, 1000.0))
        self.assertTrue(ck.chain_next({"stop": "budget", "achieved_fs": 600.0}, 1000.0))
        self.assertFalse(ck.chain_next({"stop": "complete", "achieved_fs": 1000.0}, 1000.0))
        self.assertFalse(ck.chain_next({"stop": "unphysical contact", "achieved_fs": 50.0}, 1000.0))
        self.assertFalse(ck.chain_next({"stop": "forces", "achieved_fs": 5.0}, 1000.0))

    def test_main_rejects_md_run_before_download(self):
        with tempfile.TemporaryDirectory(prefix="mv2-hpimd-ckpt-test-") as d:
            with self.assertRaises(SystemExit):
                ck.main(["--model", "mattersim-5m", "--kind", "ctrl", "--run", "0", "--out", d])
            with self.assertRaises(SystemExit):
                ck.main(["--model", "mattersim-5m", "--kind", "ctrl", "--run", "2", "--out", d,
                         "--target-fs", "700"])
            with self.assertRaises(SystemExit):   # a checkpoint needs its sha256
                ck.main(["--model", "mattersim-5m", "--kind", "ctrl", "--run", "2", "--out", d,
                         "--ckpt-in", os.path.join(d, "x.npz")])


@unittest.skipUnless(OK, "needs numpy and POSIX")
class TestCoreResume(unittest.TestCase):
    """Integrator level: 17 steps + checkpoint + 23 steps == 40 steps, bit for bit."""

    def _rp(self, seed=7):
        rng = np.random.default_rng(1)
        q0 = rng.uniform(0, 4, size=(5, 3))
        m = np.array([1.008, 1.008, 24.305, 6.94, 192.2])
        return hc.RingPolymerLangevin(q0, m, 4, 80.0, 0.5, 0.01, harmonic(q0), seed), q0

    def test_bitwise(self):
        a, _ = self._rp()
        for _ in range(40):
            a.step()
        b, _ = self._rp()
        for _ in range(17):
            b.step()
        hist = {"frames": [], "times": [], "cents": [], "extra": []}
        with tempfile.TemporaryDirectory(prefix="mv2-hpimd-ckpt-test-") as d:
            path = os.path.join(d, "c.ckpt.npz")
            sha, nb = ck.save_checkpoint(path, b, hist, {"tag": "x"})
            self.assertGreater(nb, 0)
            self.assertFalse(os.path.exists(path + ".tmp"))
            meta, arrays = ck.load_checkpoint(path, sha)
        c, _ = self._rp(seed=999)          # a different seed: everything must come from the file
        h2 = {"frames": [], "times": [], "cents": [], "extra": []}
        ck.restore(c, h2, meta, arrays)
        self.assertEqual(c.nstep, 17)
        for _ in range(23):
            c.step()
        self.assertEqual(c.nstep, a.nstep)
        self.assertTrue(np.array_equal(a.q, c.q))
        self.assertTrue(np.array_equal(a.v, c.v))
        self.assertTrue(np.array_equal(a.f, c.f))
        self.assertTrue(np.array_equal(a.rng.standard_normal(5), c.rng.standard_normal(5)))

    def test_sha_mismatch_and_bad_hash_fatal(self):
        b, _ = self._rp()
        hist = {"frames": [], "times": [], "cents": [], "extra": []}
        with tempfile.TemporaryDirectory(prefix="mv2-hpimd-ckpt-test-") as d:
            path = os.path.join(d, "c.ckpt.npz")
            sha, _ = ck.save_checkpoint(path, b, hist, {"tag": "x"})
            wrong = ("0" if sha[0] != "0" else "1") + sha[1:]
            with self.assertRaises(SystemExit):
                ck.load_checkpoint(path, wrong)
            with self.assertRaises(SystemExit):
                ck.load_checkpoint(path, "")
            with self.assertRaises(SystemExit):
                ck.load_checkpoint(path, sha.upper())

    def test_shape_mismatch_fatal(self):
        b, _ = self._rp()
        hist = {"frames": [], "times": [], "cents": [], "extra": []}
        with tempfile.TemporaryDirectory(prefix="mv2-hpimd-ckpt-test-") as d:
            path = os.path.join(d, "c.ckpt.npz")
            sha, _ = ck.save_checkpoint(path, b, hist, {"tag": "x"})
            meta, arrays = ck.load_checkpoint(path, sha)
        rng = np.random.default_rng(2)
        q0 = rng.uniform(0, 4, size=(6, 3))
        other = hc.RingPolymerLangevin(q0, np.ones(6), 4, 80.0, 0.5, 0.01, harmonic(q0), 3)
        with self.assertRaises(SystemExit):
            ck.restore(other, {"frames": [], "times": [], "cents": [], "extra": []}, meta, arrays)

    def test_periodic_checkpoints(self):
        b, _ = self._rp()
        ticks = {"t": 0.0}

        def clock():
            ticks["t"] += 1.0
            return ticks["t"]
        calls = []
        bad, stop = ck.advance(b, 30, FAR, lambda: {"min_hh": 9.0, "min_heavy": 9.0},
                               lambda: calls.append(b.nstep), 10.0, clock=clock)
        self.assertFalse(bad)
        self.assertEqual(stop, "")
        self.assertEqual(b.nstep, 30)
        self.assertGreaterEqual(len(calls), 2)

    def test_step_limit_is_a_budget_stop(self):
        b, _ = self._rp()
        bad, stop = ck.advance(b, 30, FAR, lambda: {"min_hh": 9.0, "min_heavy": 9.0},
                               lambda: None, 1e9, limit=12)
        self.assertEqual((bad, stop, b.nstep), (False, "budget", 12))


@unittest.skipUnless(OK, "needs numpy and POSIX")
class TestRunPimdSegments(unittest.TestCase):
    """Driver level on the real Li2AuH6 cell (16 beads, harmonic stand-in forces): a 10 fs run
    done as 7 steps + 13 steps from the checkpoint equals the uninterrupted 20 steps."""

    def _run(self, d, **kw):
        return ck.run_pimd("Li2AuH6", 80.0, 10.0, X_BEST["Li2AuH6"], hs.SEED0 + 2, FAR, d,
                           factory_for("Li2AuH6"), meta_extra=META, **kw)

    def test_segments_equal_uninterrupted(self):
        with tempfile.TemporaryDirectory(prefix="mv2-hpimd-ckpt-test-") as d1, \
                tempfile.TemporaryDirectory(prefix="mv2-hpimd-ckpt-test-") as d2:
            full = self._run(d1)
            self.assertEqual(full["stop"], "complete")
            self.assertFalse(full["chain_next"])
            self.assertEqual(full["segments"], 1)
            seg1 = self._run(d2, stop_after_steps=7)
            self.assertEqual(seg1["stop"], "budget")
            self.assertTrue(seg1["chain_next"])
            self.assertAlmostEqual(seg1["achieved_fs"], 3.5)
            path = os.path.join(d2, "pimd-Li2AuH6-80K.ckpt.npz")
            resume = ck.load_checkpoint(path, seg1["ckpt_sha256"])
            seg2 = self._run(d2, resume=resume)
            self.assertEqual(seg2["stop"], "complete")
            self.assertEqual(seg2["segments"], 2)
            self.assertAlmostEqual(seg2["segment_from_fs"], 3.5)
            self.assertTrue(seg2["resumed"])
            self.assertEqual(seg2["class"], full["class"])
            za = np.load(os.path.join(d1, "pimd-Li2AuH6-80K.ckpt.npz"))
            zb = np.load(os.path.join(d2, "pimd-Li2AuH6-80K.ckpt.npz"))
            for k in ("q", "v", "f", "e", "cents"):
                self.assertTrue(np.array_equal(za[k], zb[k]), k)
            ma, mb = json.loads(str(za["meta"])), json.loads(str(zb["meta"]))
            self.assertEqual(ma["nstep"], 20)
            self.assertEqual(ma["times"], mb["times"])
            self.assertEqual(ma["times"], [0.0, 5.0, 10.0])
            self.assertEqual(ma["rng"], mb["rng"])
            self.assertEqual(len(mb["segments"]), 2)
            with open(os.path.join(d1, "pimd-Li2AuH6-80K_frames.csv")) as fa, \
                    open(os.path.join(d2, "pimd-Li2AuH6-80K_frames.csv")) as fb:
                self.assertEqual(fa.read(), fb.read())

    def test_wrong_run_refused(self):
        with tempfile.TemporaryDirectory(prefix="mv2-hpimd-ckpt-test-") as d:
            seg1 = self._run(d, stop_after_steps=3)
            path = os.path.join(d, "pimd-Li2AuH6-80K.ckpt.npz")
            resume = ck.load_checkpoint(path, seg1["ckpt_sha256"])
            with self.assertRaises(SystemExit):   # other seed
                ck.run_pimd("Li2AuH6", 80.0, 10.0, X_BEST["Li2AuH6"], hs.SEED0 + 3, FAR, d,
                            factory_for("Li2AuH6"), meta_extra=META, resume=resume)
            with self.assertRaises(SystemExit):   # other model
                ck.run_pimd("Li2AuH6", 80.0, 10.0, X_BEST["Li2AuH6"], hs.SEED0 + 2, FAR, d,
                            factory_for("Li2AuH6"), resume=resume,
                            meta_extra=dict(META, model="mace-mpa-0"))
            with self.assertRaises(SystemExit):   # other target length
                ck.run_pimd("Li2AuH6", 80.0, 500.0, X_BEST["Li2AuH6"], hs.SEED0 + 2, FAR, d,
                            factory_for("Li2AuH6"), meta_extra=META, resume=resume)

    def test_full_length_checkpoint_fits_publish_limit(self):
        # A 1000 fs run records 201 frames; the checkpoint must stay < 2,000,000 bytes so the
        # publish lane can commit it for the next job. Largest cell of the study (Mg2IrH6).
        name = "Mg2IrH6"
        s = hc.SYSTEMS[name]
        sym, r0, cell = hc.a2bh6(s["A"], s["B"], s["a"], X_BEST[name], n=2)
        m = np.array([hc.MASS[x] for x in sym])
        rp = hc.RingPolymerLangevin(r0, m, hs.P_BEADS, 80.0, hs.DT, hs.GAMMA0, harmonic(r0), 1)
        rng = np.random.default_rng(0)
        fr = {"dimer": 0.0, "wander": 0.0, "host_out": 0.0, "h_disp": 0.1, "host_disp": 0.05,
              "min_hh": 1.9, "min_heavy": 2.5, "clusters": 1.0}
        hist = {"frames": [dict(fr) for _ in range(201)],
                "times": [5.0 * i for i in range(201)],
                "cents": [(r0 + 0.05 * rng.standard_normal(r0.shape)).astype(np.float32)
                          for _ in range(201)],
                "extra": [(-3.02, 80.0, 0.2) for _ in range(201)]}
        with tempfile.TemporaryDirectory(prefix="mv2-hpimd-ckpt-test-") as d:
            path = os.path.join(d, "big.ckpt.npz")
            meta = dict(META, r0=r0.tolist(), tag="pimd-Mg2IrH6-80K")
            _, nb = ck.save_checkpoint(path, rp, hist, meta)
        print("CKPT_SIZE atoms=%d beads=%d frames=201 bytes=%d" % (len(sym), hs.P_BEADS, nb))
        self.assertLess(nb, 2000000)


if __name__ == "__main__":
    unittest.main()
