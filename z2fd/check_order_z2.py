# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Munim, Inc. (MV2). Made with AI agents working in MV2's name.
"""check_order_z2 0.1.0 -- refuse to run z2fd unless its rules and its inputs are public first.

Exit 0 only if, on main of munimtechnologies/hydride-quantum-stability: AMENDMENT-HPIMD-0.9.3.md
(naming "z2fd 0.1.0") and NOTE-HPIMD-0.9.2c.md (the completed R1 / A1 grade) exist; the shipped
z2fd.py / test_z2fd.py / check_order_z2.py equal the copies on main (sha256 after CRLF -> LF); and
the three r1 documents whose relaxed structures z2fd displaces are there. Retries for up to ~2 h
because the job and the commit are made in the same run.
"""
import hashlib
import os
import sys
import time
import urllib.request

RAW = "https://raw.githubusercontent.com/munimtechnologies/hydride-quantum-stability/main/"
HERE = os.path.dirname(os.path.abspath(__file__))
# repo path -> ("local", shipped file name) or ("marker", bytes that must be in the file on main)
FILES = [
    ("AMENDMENT-HPIMD-0.9.3.md", ("marker", b"z2fd 0.1.0")),
    ("NOTE-HPIMD-0.9.2c.md", ("marker", b"REPLICATED")),
    ("z2fd/z2fd.py", ("local", "z2fd.py")),
    ("z2fd/test_z2fd.py", ("local", "test_z2fd.py")),
    ("z2fd/check_order_z2.py", ("local", "check_order_z2.py")),
    ("results/dftr1-fm3m-v1/r1_Mg2IrH6-Fm-3m.json", ("marker", b'"status": "done"')),
    ("results/dftr1-r3m-v1/r1_Mg2IrH7-R-3m.json", ("marker", b'"status": "done"')),
    ("results/dftr1-cc-v1/r1_Mg2IrH5-Cc.json", ("marker", b'"status": "done"')),
]


def norm_sha(b):
    return hashlib.sha256(b.replace(b"\r\n", b"\n")).hexdigest()


def get(path):
    req = urllib.request.Request(RAW + path + "?t=%d" % int(time.time()),
                                 headers={"User-Agent": "mv2-check-order/0.1", "Cache-Control": "no-cache"})
    with urllib.request.urlopen(req, timeout=120) as fh:
        return fh.read()


def judge(kind, arg, remote, here=HERE):
    """(ok, text) for one file given its bytes on main."""
    if kind == "marker":
        good = arg in remote
        return good, "%s on main sha256=%s" % ("OK" if good else "BAD", norm_sha(remote))
    with open(os.path.join(here, arg), "rb") as fh:
        mine = fh.read()
    good = norm_sha(mine) == norm_sha(remote)
    return good, "%s shipped=%s main=%s" % ("OK" if good else "DIFF", norm_sha(mine), norm_sha(remote))


def once():
    ok = True
    for repo_path, (kind, arg) in FILES:
        try:
            remote = get(repo_path)
        except Exception as exc:
            print("ORDER WAIT %s not on main yet (%r)" % (repo_path, exc), flush=True)
            ok = False
            continue
        good, text = judge(kind, arg, remote)
        print("ORDER %s %s" % (repo_path, text), flush=True)
        ok = ok and good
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
