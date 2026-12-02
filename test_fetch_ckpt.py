# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Munim, Inc. (MV2). Made with AI agents working in MV2's name.
"""Tests for fetch_ckpt 0.1.0 (no network: a fake fetcher serves bytes by URL).

Run:  python -m unittest -v test_fetch_ckpt
"""
import hashlib
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fetch_ckpt as fc  # noqa: E402


class BlobSha1Tests(unittest.TestCase):
    def test_git_blob_sha1_of_known_contents(self):
        # `git hash-object` of an empty file and of "hello\n" (well-known values).
        self.assertEqual(fc.blob_sha1(b""), "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391")
        self.assertEqual(fc.blob_sha1(b"hello\n"), "ce013625030ba8dba906f756967f9e9ca394464a")

    def test_pins_are_well_formed(self):
        self.assertRegex(fc.CODE_COMMIT, r"^[0-9a-f]{40}$")
        self.assertEqual(sorted(fc.BLOB_SHA1), sorted(fc.CODE_FILES))
        for name, sha in fc.BLOB_SHA1.items():
            self.assertRegex(sha, r"^[0-9a-f]{40}$", name)


class CheckWriteTests(unittest.TestCase):
    def test_writes_when_both_pins_match(self):
        data = b"abc\n"
        with tempfile.TemporaryDirectory(prefix="mv2-fetch-ckpt-test-") as d:
            blob, s256 = fc.check_write(d, "f.txt", data, blob_sha1_want=fc.blob_sha1(data),
                                        sha256_want=hashlib.sha256(data).hexdigest())
            self.assertEqual(blob, fc.blob_sha1(data))
            self.assertEqual(s256, hashlib.sha256(data).hexdigest())
            with open(os.path.join(d, "f.txt"), "rb") as fh:
                self.assertEqual(fh.read(), data)

    def test_blob_mismatch_is_fatal_and_writes_nothing(self):
        with tempfile.TemporaryDirectory(prefix="mv2-fetch-ckpt-test-") as d:
            with self.assertRaises(SystemExit) as cm:
                fc.check_write(d, "f.txt", b"abc\n", blob_sha1_want="0" * 40)
            self.assertIn("FATAL", str(cm.exception))
            self.assertFalse(os.path.exists(os.path.join(d, "f.txt")))

    def test_sha256_mismatch_is_fatal_and_writes_nothing(self):
        with tempfile.TemporaryDirectory(prefix="mv2-fetch-ckpt-test-") as d:
            with self.assertRaises(SystemExit) as cm:
                fc.check_write(d, "f.npz", b"zzz", sha256_want="0" * 64)
            self.assertIn("FATAL", str(cm.exception))
            self.assertFalse(os.path.exists(os.path.join(d, "f.npz")))

    def test_a_pin_is_required(self):
        with tempfile.TemporaryDirectory(prefix="mv2-fetch-ckpt-test-") as d:
            with self.assertRaises(SystemExit):
                fc.check_write(d, "f.txt", b"abc\n")


class MainFlowTests(unittest.TestCase):
    """main() with a fake fetcher and the code pins replaced by pins of fake contents."""

    def setUp(self):
        self.saved = dict(fc.BLOB_SHA1)

        def restore_pins():
            fc.BLOB_SHA1.clear()
            fc.BLOB_SHA1.update(self.saved)

        self.addCleanup(restore_pins)
        self.code = {name: ("# fake %s\n" % name).encode() for name in fc.CODE_FILES}
        fc.BLOB_SHA1.clear()
        fc.BLOB_SHA1.update({n: fc.blob_sha1(b) for n, b in self.code.items()})
        self.ckpt = b"PK-not-really-a-checkpoint-" + b"x" * 100
        self.ckpt_sha = hashlib.sha256(self.ckpt).hexdigest()
        self.commit = "a" * 40
        self.path = "results/hpimd-tgt-mpa-v5/pimd-Mg2IrH6-80K.ckpt.npz"
        self.urls = {fc.REPO_RAW + fc.CODE_COMMIT + "/" + n: b for n, b in self.code.items()}
        self.urls[fc.REPO_RAW + self.commit + "/" + self.path] = self.ckpt
        self.asked = []

    def fake(self, url):
        self.asked.append(url)
        if url not in self.urls:
            raise SystemExit("FATAL fake fetcher has no " + url)
        return self.urls[url]

    def test_code_only_first_segment(self):
        with tempfile.TemporaryDirectory(prefix="mv2-fetch-ckpt-test-") as d:
            rc = fc.main(["--dest", d, "--no-ckpt"], fetcher=self.fake)
            self.assertEqual(rc, 0)
            for name, body in self.code.items():
                with open(os.path.join(d, name), "rb") as fh:
                    self.assertEqual(fh.read(), body)
            self.assertFalse(os.path.exists(os.path.join(d, "pimd-Mg2IrH6-80K.ckpt.npz")))
            self.assertEqual(len(self.asked), len(self.code))

    def test_code_and_checkpoint(self):
        with tempfile.TemporaryDirectory(prefix="mv2-fetch-ckpt-test-") as d:
            rc = fc.main(["--dest", d, "--ckpt", self.path, "--ckpt-commit", self.commit,
                          "--ckpt-sha256", self.ckpt_sha], fetcher=self.fake)
            self.assertEqual(rc, 0)
            with open(os.path.join(d, "pimd-Mg2IrH6-80K.ckpt.npz"), "rb") as fh:
                self.assertEqual(fh.read(), self.ckpt)
            self.assertIn(fc.REPO_RAW + self.commit + "/" + self.path, self.asked)

    def test_wrong_checkpoint_sha256_is_fatal(self):
        with tempfile.TemporaryDirectory(prefix="mv2-fetch-ckpt-test-") as d:
            with self.assertRaises(SystemExit):
                fc.main(["--dest", d, "--ckpt", self.path, "--ckpt-commit", self.commit,
                         "--ckpt-sha256", "f" * 64], fetcher=self.fake)
            self.assertFalse(os.path.exists(os.path.join(d, "pimd-Mg2IrH6-80K.ckpt.npz")))

    def test_tampered_code_is_fatal(self):
        self.urls[fc.REPO_RAW + fc.CODE_COMMIT + "/hpimd_ckpt.py"] = b"# changed\n"
        with tempfile.TemporaryDirectory(prefix="mv2-fetch-ckpt-test-") as d:
            with self.assertRaises(SystemExit):
                fc.main(["--dest", d, "--no-ckpt"], fetcher=self.fake)

    def test_argument_checks(self):
        with tempfile.TemporaryDirectory(prefix="mv2-fetch-ckpt-test-") as d:
            bad = [
                ["--dest", d],  # neither --no-ckpt nor a checkpoint
                ["--dest", d, "--ckpt", self.path, "--ckpt-commit", "abc",
                 "--ckpt-sha256", self.ckpt_sha],  # short commit
                ["--dest", d, "--ckpt", self.path, "--ckpt-commit", self.commit,
                 "--ckpt-sha256", "abc"],  # short sha256
                ["--dest", d, "--ckpt", "pimd-Mg2IrH6-80K.ckpt.npz", "--ckpt-commit",
                 self.commit, "--ckpt-sha256", self.ckpt_sha],  # not under results/
                ["--dest", d, "--no-ckpt", "--ckpt-sha256", self.ckpt_sha],  # mixed
            ]
            for argv in bad:
                with self.assertRaises(SystemExit, msg=str(argv)):
                    fc.main(argv, fetcher=self.fake)
            self.assertEqual(self.asked, [])


if __name__ == "__main__":
    unittest.main()
