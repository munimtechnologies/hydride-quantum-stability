# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Munim, Inc. (MV2). Made with AI agents working in MV2's name.
"""fetch_ckpt 0.1.0 -- AMENDMENT-HPIMD-0.5 chains: fetch the 0.5 job files and a committed checkpoint.

A chained 16-bead PIMD job (-v<n+1>) continues its run from the checkpoint that its predecessor
committed to results/<job>/<tag>.ckpt.npz. This script bootstraps such a job from the public
repository alone, so every segment of a chain runs byte-identical code:

- the 0.5 job files (fetch_hpimd.py, hpimd_ckpt.py, test_hpimd_ckpt.py, AMENDMENT-HPIMD-0.5.md)
  are downloaded at CODE_COMMIT, the commit that put amendment 0.5 in force, and each is checked
  against its git blob sha1 in that commit's tree (FATAL on mismatch; nothing is written);
- the checkpoint is downloaded at --ckpt-commit (the commit that holds the predecessor's
  results/<job>/ folder) and checked against --ckpt-sha256, the value printed in the
  predecessor's final 'HPIMD_CKPT ... final=True' line (FATAL on mismatch; nothing is written).
  hpimd_ckpt.py checks the same sha256 again before it resumes.

    python fetch_ckpt.py --dest /work --no-ckpt                       # a chain's first segment
    python fetch_ckpt.py --dest /work \\
        --ckpt results/hpimd-tgt-mpa-v5/pimd-Mg2IrH6-80K.ckpt.npz \\
        --ckpt-commit <40 hex> --ckpt-sha256 <64 hex>                 # a later segment

The git blob sha1 of bytes B is sha1(b"blob <len(B)>\\0" + B), the id GitHub's tree API lists.
"""
import argparse
import hashlib
import os
import re
import sys
import time
import urllib.request

VERSION = "0.1.0"
REPO_RAW = "https://raw.githubusercontent.com/munimtechnologies/hydride-quantum-stability/"
# AMENDMENT-HPIMD-0.5 commit (2026-12-02T14:20:04Z).
CODE_COMMIT = "fe37ec8ce4989ac4b4f24987163d6d2041f8c160"
CODE_FILES = ("fetch_hpimd.py", "hpimd_ckpt.py", "test_hpimd_ckpt.py", "AMENDMENT-HPIMD-0.5.md")
# git blob sha1 of each file in the tree of CODE_COMMIT (GitHub git/trees API, 2026-12-02).
BLOB_SHA1 = {
    "fetch_hpimd.py": "6fa2055220d23144e15348ed32ea23f6aa9d95b3",
    "hpimd_ckpt.py": "5aad67b97ff6a06a2ca4f2c86747a69e472964d5",
    "test_hpimd_ckpt.py": "67635fb9aa15f75aa0f7b082b820f17421c4db87",
    "AMENDMENT-HPIMD-0.5.md": "3b27209b04f465fa0a98d5f8d0efecad26be41fa",
}


def blob_sha1(data):
    """git's object id for a blob with these bytes."""
    h = hashlib.sha1()
    h.update(b"blob %d\0" % len(data))
    h.update(data)
    return h.hexdigest()


def download(url):
    """Bytes at url, four attempts; FATAL when all fail."""
    for k in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "fetch_ckpt/" + VERSION})
            with urllib.request.urlopen(req, timeout=180) as fh:
                return fh.read()
        except Exception as exc:  # pragma: no cover - network
            print("download attempt %d of %s failed: %s" % (k + 1, url, exc), flush=True)
            time.sleep(10 * (k + 1))
    raise SystemExit("FATAL could not download " + url)


def check_write(dest, name, data, blob_sha1_want=None, sha256_want=None):
    """Write data to dest/name only if every given pin matches; return (blob sha1, sha256).
    At least one pin is required. FATAL (and no file) on any mismatch."""
    if blob_sha1_want is None and sha256_want is None:
        raise SystemExit("FATAL %s: no pin given" % name)
    blob = blob_sha1(data)
    s256 = hashlib.sha256(data).hexdigest()
    if blob_sha1_want is not None and blob != blob_sha1_want:
        raise SystemExit("FATAL %s blob sha1 %s != pinned %s" % (name, blob, blob_sha1_want))
    if sha256_want is not None and s256 != sha256_want:
        raise SystemExit("FATAL %s sha256 %s != pinned %s" % (name, s256, sha256_want))
    path = os.path.join(dest, name)
    tmp = path + ".tmp"
    with open(tmp, "wb") as fh:
        fh.write(data)
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(tmp, path)
    return blob, s256


def main(argv=None, fetcher=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dest", required=True)
    ap.add_argument("--ckpt", default="",
                    help="repo path of the checkpoint: results/<job>/<tag>.ckpt.npz")
    ap.add_argument("--ckpt-commit", default="", help="full 40-hex commit that holds --ckpt")
    ap.add_argument("--ckpt-sha256", default="",
                    help="sha256 from the predecessor's final 'HPIMD_CKPT ... final=True' line")
    ap.add_argument("--no-ckpt", action="store_true", help="code only: a chain's first segment")
    args = ap.parse_args(argv)
    fetcher = fetcher or download
    if args.no_ckpt:
        if args.ckpt or args.ckpt_commit or args.ckpt_sha256:
            raise SystemExit("FATAL --no-ckpt takes no checkpoint arguments")
    else:
        if not re.fullmatch(r"[0-9a-f]{40}", args.ckpt_commit):
            raise SystemExit("FATAL --ckpt-commit must be the full 40-hex commit")
        if not re.fullmatch(r"[0-9a-f]{64}", args.ckpt_sha256):
            raise SystemExit("FATAL --ckpt-sha256 must be 64 lowercase hex characters")
        if not (args.ckpt.startswith("results/") and args.ckpt.endswith(".ckpt.npz")
                and args.ckpt.count("/") == 2 and ".." not in args.ckpt):
            raise SystemExit("FATAL --ckpt must be results/<job>/<tag>.ckpt.npz")
    os.makedirs(args.dest, exist_ok=True)
    with open(os.path.abspath(__file__), "rb") as fh:
        self_sha = hashlib.sha256(fh.read()).hexdigest()
    print("FETCH_CKPT fetch_ckpt %s self_sha256=%s code_commit=%s" % (
        VERSION, self_sha, CODE_COMMIT), flush=True)
    for name in CODE_FILES:
        data = fetcher(REPO_RAW + CODE_COMMIT + "/" + name)
        blob, s256 = check_write(args.dest, name, data, blob_sha1_want=BLOB_SHA1[name])
        print("FETCH_CKPT_CODE_OK %s blob=%s sha256=%s bytes=%d" % (name, blob, s256, len(data)),
              flush=True)
    if args.no_ckpt:
        print("FETCH_CKPT_NOCKPT first segment, starts from step 0", flush=True)
    else:
        data = fetcher(REPO_RAW + args.ckpt_commit + "/" + args.ckpt)
        base = os.path.basename(args.ckpt)
        _, s256 = check_write(args.dest, base, data, sha256_want=args.ckpt_sha256)
        print("FETCH_CKPT_OK %s sha256=%s bytes=%d commit=%s" % (
            base, s256, len(data), args.ckpt_commit), flush=True)
    print("FETCH_CKPT_DONE", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
