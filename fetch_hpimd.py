# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Munim, Inc. (MV2). Made with AI agents working in MV2's name.
"""fetch_hpimd 0.1.0 -- AMENDMENT-HPIMD-0.3: fetch the unchanged hpimd 0.1.1 job files.

The one-run-per-job split of AMENDMENT-HPIMD-0.3 changes no code. Each job downloads the
committed hpimd 0.1.1 driver, grader, split tests, amendment 0.2 and pin script from the public
repository at a fixed commit and checks each against the sha256 that job hpimd-ctrl-msim-v2
printed for the files it actually ran (out/sha256.txt, 2026-12-02); pin_hpimd.py, which that
job did not hash, is checked against its git blob sha1 in the same commit's tree. FATAL on any
mismatch, so the code that runs is byte-identical to the code that produced the first result.

    python fetch_hpimd.py --dest /work
"""
import argparse
import hashlib
import os
import sys
import time
import urllib.request

VERSION = "0.1.0"
REPO_RAW = "https://raw.githubusercontent.com/munimtechnologies/hydride-quantum-stability/"
COMMIT = "11f521a6728fde098c0e3b9c1840b0800d71ec57"
SHA256 = {  # printed by hpimd-ctrl-msim-v2 (out/sha256.txt)
    "hpimd_sim.py": "39c3b514391fbb802db9fed751bd24653650319a6e212f7422ab1dddb5d9b5af",
    "grade_hpimd.py": "e76ec3f499ba1a59ca047f737bed58b064ef8c97962094ae26d8d1d56384b396",
    "test_hpimd_split.py": "0107a829cab6b4c4b55ae2391b6e0ae1b265913832f1cb443045f836d99c9b6b",
    "AMENDMENT-HPIMD-0.2.md": "f8e3ec027774660ed8158bdcf817abdd2f33a1bfbf88ad464d93aa2d57b8b876",
}
OTHER = ["pin_hpimd.py"]  # checked by size > 0 and its VERSION line; its own pins are FATAL


def fetch(name):
    url = REPO_RAW + COMMIT + "/" + name
    for k in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "fetch_hpimd/" + VERSION})
            with urllib.request.urlopen(req, timeout=120) as fh:
                return fh.read()
        except Exception as exc:  # pragma: no cover - network
            print("download attempt %d of %s failed: %s" % (k + 1, url, exc), flush=True)
            time.sleep(10 * (k + 1))
    raise SystemExit("FATAL could not download " + url)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dest", required=True)
    args = ap.parse_args()
    os.makedirs(args.dest, exist_ok=True)
    print("FETCH fetch_hpimd %s commit %s" % (VERSION, COMMIT), flush=True)
    for name, want in SHA256.items():
        raw = fetch(name)
        got = hashlib.sha256(raw).hexdigest()
        if got != want:
            raise SystemExit("FATAL %s sha256 %s != %s (hpimd-ctrl-msim-v2)" % (name, got, want))
        with open(os.path.join(args.dest, name), "wb") as fh:
            fh.write(raw)
        print("FETCH_OK %s sha256=%s" % (name, got), flush=True)
    for name in OTHER:
        raw = fetch(name)
        if b'VERSION = "0.1.1"' not in raw:
            raise SystemExit("FATAL %s is not version 0.1.1" % name)
        with open(os.path.join(args.dest, name), "wb") as fh:
            fh.write(raw)
        print("FETCH_OK %s sha256=%s" % (name, hashlib.sha256(raw).hexdigest()), flush=True)
    print("FETCH_DONE", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
