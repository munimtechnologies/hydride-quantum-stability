# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Munim, Inc. (MV2). Made with AI agents working in MV2's name.
"""check_order_r1 0.1.0 -- refuse to run dftr1 unless its rules are public first.

Exit 0 only if AMENDMENT-HPIMD-0.9.2.md (naming "dftr1 0.1.0") is on main of
munimtechnologies/hydride-quantum-stability and the shipped dftr1.py / test_dftr1.py /
check_order_r1.py equal the copies on main (sha256 after CRLF -> LF). Retries for up to ~2 h
because the job and the commit are made in the same run.
"""
import hashlib
import os
import sys
import time
import urllib.request

RAW = "https://raw.githubusercontent.com/munimtechnologies/hydride-quantum-stability/main/"
HERE = os.path.dirname(os.path.abspath(__file__))
FILES = {"AMENDMENT-HPIMD-0.9.2.md": None,
         "dftr1/dftr1.py": "dftr1.py",
         "dftr1/test_dftr1.py": "test_dftr1.py",
         "dftr1/check_order_r1.py": "check_order_r1.py"}


def norm_sha(b):
    return hashlib.sha256(b.replace(b"\r\n", b"\n")).hexdigest()


def get(path):
    req = urllib.request.Request(RAW + path + "?t=%d" % int(time.time()),
                                 headers={"User-Agent": "mv2-check-order/0.1", "Cache-Control": "no-cache"})
    with urllib.request.urlopen(req, timeout=120) as fh:
        return fh.read()


def once():
    ok = True
    for repo_path, local in FILES.items():
        try:
            remote = get(repo_path)
        except Exception as exc:
            print("ORDER WAIT %s not on main yet (%r)" % (repo_path, exc), flush=True)
            ok = False
            continue
        if local is None:
            good = b"dftr1 0.1.0" in remote
            print("ORDER %s %s on main sha256=%s" % ("OK" if good else "BAD", repo_path, norm_sha(remote)))
            ok = ok and good
            continue
        with open(os.path.join(HERE, local), "rb") as fh:
            mine = fh.read()
        same = norm_sha(mine) == norm_sha(remote)
        print("ORDER %s %s shipped=%s main=%s" % ("OK" if same else "DIFF", repo_path,
                                                  norm_sha(mine), norm_sha(remote)), flush=True)
        ok = ok and same
    return ok


def main():
    for k in range(13):
        if once():
            print("ORDER_DONE OK")
            return 0
        if k < 12:
            time.sleep(600)
    print("ORDER_DONE REFUSED")
    return 9


if __name__ == "__main__":
    sys.exit(main())
