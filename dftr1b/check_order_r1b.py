# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Munim, Inc. (MV2). Made with AI agents working in MV2's name.
"""check_order_r1b 0.1.0 -- refuse to run dftr1b unless its rules and its inputs are public first.

Exit 0 only if, on main of munimtechnologies/hydride-quantum-stability: AMENDMENT-HPIMD-0.9.2b.md
(naming "dftr1b 0.1.0") and NOTE-HPIMD-0.9.2a.md (the first-pass grade) exist; the shipped
dftr1b.py / test_dftr1b.py / check_order_r1b.py equal the copies on main (sha256 after CRLF -> LF);
and the result files of the four dftr1 v1 jobs that dftr1b reads are there. Retries for up to ~2 h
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
    ("AMENDMENT-HPIMD-0.9.2b.md", ("marker", b"dftr1b 0.1.0")),
    ("NOTE-HPIMD-0.9.2a.md", ("marker", b"NOT GRADABLE")),
    ("dftr1b/dftr1b.py", ("local", "dftr1b.py")),
    ("dftr1b/test_dftr1b.py", ("local", "test_dftr1b.py")),
    ("dftr1b/check_order_r1b.py", ("local", "check_order_r1b.py")),
    ("results/dftr1-fm3m-v1/r1_Mg2IrH6-Fm-3m.json", ("marker", b'"status": "done"')),
    ("results/dftr1-r3m-v1/r1_Mg2IrH7-R-3m.json", ("marker", b'"status": "done"')),
    ("results/dftr1-cc-v1/r1_Mg2IrH5-Cc.json", ("marker", b'"status": "done"')),
    ("results/dftr1-amm2-v1/r1_Mg2IrH6-Amm2.json", ("marker", b'"status": "done"')),
    ("results/dftr1-cc-v1/qe/Mg2IrH5-Cc/e_gbrv80/pw.in", ("marker", b"ecutwfc = 80.0")),
    ("results/dftr1-cc-v1/qe/Mg2IrH5-Cc/e_gbrv80/pw.out", ("marker", b"JOB DONE.")),
    ("results/dftr1-cc-v1/qe/Mg2IrH5-Cc/e_gbrv100/pw.in", ("marker", b"ecutwfc = 100.0")),
    ("results/dftr1-amm2-v1/qe/Mg2IrH6-Amm2/e_gbrv80/pw.in", ("marker", b"ecutwfc = 80.0")),
    ("results/dftr1-amm2-v1/qe/Mg2IrH6-Amm2/e_gbrv80/pw.out", ("marker", b"JOB DONE.")),
    ("results/dftr1-amm2-v1/qe/Mg2IrH6-Amm2/e_gbrv100/pw.in", ("marker", b"ecutwfc = 100.0")),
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
