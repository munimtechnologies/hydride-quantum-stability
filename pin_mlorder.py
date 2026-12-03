# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Munim, Inc. (MV2). Made with AI agents working in MV2's name.
"""Fetch mlorder_core.py (structures + frozen DFT reference of AMENDMENT-HPIMD-0.6) at commit
4fe1ffc76d9beab29a21f0ab8457e202e33e65b7 and refuse to continue unless its size and git blob
sha1 match the values recorded in AMENDMENT-HPIMD-0.7."""
import hashlib
import sys
import time
import urllib.request

REPO = "munimtechnologies/hydride-quantum-stability"
COMMIT = "4fe1ffc76d9beab29a21f0ab8457e202e33e65b7"
PATH = "mlorder_core.py"
BLOB = "17d5c5d67266d0b8d799ff3ab11d56fa710a6d19"
SIZE = 11083
UA = {"User-Agent": "dftzpe-pin/0.1 (open research)"}


def git_blob_sha1(data):
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def main():
    url = "https://raw.githubusercontent.com/%s/%s/%s" % (REPO, COMMIT, PATH)
    data = None
    for k in range(5):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=120) as r:
                data = r.read()
            break
        except Exception as exc:  # pragma: no cover - network
            print("attempt %d failed: %s" % (k + 1, exc), flush=True)
            time.sleep(20)
    if data is None:
        print("PIN FAIL could not fetch " + url, flush=True)
        return 3
    got = git_blob_sha1(data)
    if len(data) != SIZE or got != BLOB:
        print("PIN FAIL %s size %d blob %s (want %d %s)" % (PATH, len(data), got, SIZE, BLOB),
              flush=True)
        return 3
    with open(PATH, "wb") as fh:
        fh.write(data)
    print("PIN OK %s @ %s blob %s size %d sha256 %s" % (
        PATH, COMMIT[:12], got, len(data), hashlib.sha256(data).hexdigest()), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
