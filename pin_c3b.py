# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Munim, Inc. (MV2). Made with AI agents working in MV2's name.
"""Fetch the frozen C3 code of AMENDMENT-HPIMD-0.6 at its pinned commit, check each file's git
blob sha1 and size, and write it next to this script. Any mismatch aborts (exit 3)."""
import hashlib
import os
import sys
import time
import urllib.request

REPO = "munimtechnologies/hydride-quantum-stability"
PIN = "86e7132e08560b119ab5a9f038c0720efa2df5cc"
WANT = {
    "mlorder_core.py": ("17d5c5d67266d0b8d799ff3ab11d56fa710a6d19", 11083),
    "mlip_order.py": ("e82114fa1bb07addb254429663e2ba4df97983e8", 10533),
    "test_mlorder_core.py": ("d2fd895928f7fbb122bd28fcc61c469f0b81da95", 4601),
}
UA = {"User-Agent": "c3b-pin/0.1 (open research)"}


def blob_sha1(data):
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def fetch(path):
    url = "https://raw.githubusercontent.com/%s/%s/%s" % (REPO, PIN, path)
    for k in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
                return r.read()
        except Exception as exc:  # pragma: no cover - network
            print("fetch %s attempt %d failed: %s" % (path, k + 1, exc), flush=True)
            time.sleep(20)
    raise SystemExit("PIN_CODE FAIL could not fetch " + path)


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    bad = 0
    for name in sorted(WANT):
        sha, size = WANT[name]
        data = fetch(name)
        got = blob_sha1(data)
        ok = got == sha and len(data) == size
        print("PIN_CODE %s %s blob=%s size=%d" % ("OK" if ok else "FAIL", name, got, len(data)),
              flush=True)
        if not ok:
            bad += 1
            continue
        with open(os.path.join(here, name), "wb") as fh:
            fh.write(data)
    return 3 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
