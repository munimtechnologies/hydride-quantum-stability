# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Munim, Inc. (MV2). Made with AI agents working in MV2's name.
"""getcode 0.1.0 -- fetch the frozen z2fd 0.1.0 files for a completion job and refuse anything else.

AMENDMENT-HPIMD-0.9.3a re-runs two displaced atoms of Mg2IrH5-Cc with the code of z2fd 0.1.0
unchanged. This script (1) waits until AMENDMENT-HPIMD-0.9.3a.md, naming the two jobs, is public on
main of munimtechnologies/hydride-quantum-stability (up to about 2 h, because the job and the commit
are made in the same run), then (2) downloads z2fd.py, test_z2fd.py and check_order_z2.py from the
FIXED commit that the first four jobs shipped, and writes each one only if its sha256 (after
CRLF -> LF) is the one those jobs printed. Exit 0 = all three written; 3 = a download or a pin
failed; 9 = the amendment never appeared. Standard library only.
"""
import hashlib
import sys
import time
import urllib.request

REPO = "https://raw.githubusercontent.com/munimtechnologies/hydride-quantum-stability/"
COMMIT = "02c5a802517d7f27dad1fc89348e497927baba90"
AMENDMENT = "AMENDMENT-HPIMD-0.9.3a.md"
MARKERS = (b"z2fd-cc-c-v1", b"z2fd-cc-d-v1")
# (path in the repo, local name, sha256 after CRLF -> LF) as printed by z2fd-cc-b-v1 (out/sha256.txt)
PINS = (
    ("z2fd/z2fd.py", "z2fd.py",
     "897dee3996df354a083e143cbc6c41ad06a299bd911b9ec397bd78908d2f8a45"),
    ("z2fd/test_z2fd.py", "test_z2fd.py",
     "e6eed3582d9b19d0ccf9327ae911c76f5752fb28b8417e7461cb80a9f8f52334"),
    ("z2fd/check_order_z2.py", "check_order_z2.py",
     "d2f41d69bda993742f2f72fa09a8149aaf9e18dc644d150c15379d91dfee461c"),
)


def lf(data):
    return data.replace(b"\r\n", b"\n")


def get(url, tries=4):
    for k in range(tries):
        try:
            req = urllib.request.Request(
                url, headers={"User-Agent": "mv2-getcode/0.1", "Cache-Control": "no-cache"})
            with urllib.request.urlopen(req, timeout=120) as fh:
                return fh.read()
        except Exception as exc:
            print("GETCODE download attempt %d of %s failed: %r" % (k + 1, url, exc), flush=True)
            if k < tries - 1:
                time.sleep(15 * (k + 1))
    return None


def amendment_public():
    data = get(REPO + "main/" + AMENDMENT + "?t=%d" % int(time.time()), tries=1)
    return data is not None and all(m in data for m in MARKERS)


def main():
    for k in range(13):
        if amendment_public():
            print("GETCODE OK %s is on main and names both jobs" % AMENDMENT, flush=True)
            break
        print("GETCODE WAIT %s not on main yet (try %d of 13)" % (AMENDMENT, k + 1), flush=True)
        if k < 12:
            time.sleep(600)
    else:
        print("GETCODE REFUSED the amendment never appeared", flush=True)
        return 9
    rc = 0
    for path, name, want in PINS:
        data = get(REPO + COMMIT + "/" + path)
        got = None if data is None else hashlib.sha256(lf(data)).hexdigest()
        if got != want:
            print("GETCODE FAIL %s @ %s sha256_lf=%s want=%s" % (path, COMMIT[:8], got, want),
                  flush=True)
            rc = 3
            continue
        with open(name, "wb") as fh:
            fh.write(lf(data))
        print("GETCODE OK %s @ %s sha256_lf=%s" % (name, COMMIT[:8], got), flush=True)
    print("GETCODE_DONE %s" % ("OK" if rc == 0 else "FAIL"), flush=True)
    return rc


if __name__ == "__main__":
    sys.exit(main())
