# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Munim, Inc. (MV2). Made with AI agents working in MV2's name.
"""For the C3b ORB re-filing of NOTE-HPIMD-0.8.1.

Step A (fetch): download the frozen C3b 0.1.0 files of AMENDMENT-HPIMD-0.8 from main and refuse
unless each one's content hash (line endings normalised, as check_prereg_c3b.py does) equals the
value that c3b-orb-v1 printed in its PREREG_PUBLIC lines on 2026-12-05; write them next to this
script (the job then runs pin_c3b.py for the frozen 0.6 core).
Step B (public): refuse unless NOTE-HPIMD-0.8.1.md and the fix files on main equal the copies
shipped with this job. Retries for up to an hour in case the job starts before the commit lands.
"""
import hashlib
import json
import os
import sys
import time
import urllib.request

REPO = "munimtechnologies/hydride-quantum-stability"
FROZEN = {  # normalised sha256 printed by c3b-orb-v1 (results: compete c3b-orb-v1 out/prereg.txt)
    "AMENDMENT-HPIMD-0.8.md": "1dd7c3ef845cfe9697b147beafb818e2f506d2e8f3126c526b65ad36163ad23a",
    "mlip_c3b.py": "406a1ac4ed1584bd6bf5fff0e527c24cbc7a65d1d31d1c05f53592bdd6ac560a",
    "pin_c3b.py": "8c29cd6387e032e677c8f95407b2646645c6b08df5986caabcb92dd53c1034dc",
    "test_mlip_c3b.py": "4b26ca16edffae3d367a26f1afcc16057463048a53902860e78c7046463daf2c",
}
NEW = ("NOTE-HPIMD-0.8.1.md", "mlip_c3b_fix1.py", "test_mlip_c3b_fix1.py", "check_prereg_c3b1.py")
UA = {"User-Agent": "c3b-prereg1/0.1 (open research)"}
TRIES = 7
WAIT_S = 600


def norm(data):
    return data.replace(b"\r\n", b"\n").rstrip(b"\n")


def get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()


def raw(path):
    return get("https://raw.githubusercontent.com/%s/main/%s" % (REPO, path))


def fetch_frozen(here):
    bad = 0
    for path, want in sorted(FROZEN.items()):
        data = None
        for k in range(5):
            try:
                data = raw(path)
                break
            except Exception as exc:  # pragma: no cover - network
                print("FROZEN fetch %s attempt %d failed: %s" % (path, k + 1, exc), flush=True)
                time.sleep(20)
        if data is None:
            print("FROZEN FAIL %s not fetchable" % path, flush=True)
            bad += 1
            continue
        got = hashlib.sha256(norm(data)).hexdigest()
        ok = got == want
        print("FROZEN %s %s sha256=%s" % ("OK" if ok else "FAIL", path, got), flush=True)
        if ok:
            with open(os.path.join(here, path), "wb") as fh:
                fh.write(data)
        else:
            bad += 1
    return bad == 0


def check_once(here):
    ok, lines = True, []
    for path in NEW:
        with open(os.path.join(here, path), "rb") as fh:
            local = norm(fh.read())
        try:
            remote = norm(raw(path))
        except Exception as exc:
            ok = False
            lines.append("PREREG_PUBLIC WAIT %s not fetchable: %s" % (path, exc))
            continue
        a, b = hashlib.sha256(local).hexdigest(), hashlib.sha256(remote).hexdigest()
        if a != b:
            ok = False
            lines.append("PREREG_PUBLIC WAIT %s local %s != main %s" % (path, a, b))
        else:
            lines.append("PREREG_PUBLIC FILE_OK %s sha256=%s" % (path, a))
    return ok, lines


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    if not fetch_frozen(here):
        print("FROZEN_RESULT FAIL", flush=True)
        return 3
    print("FROZEN_RESULT OK", flush=True)
    for k in range(TRIES):
        ok, lines = check_once(here)
        for ln in lines:
            print(ln, flush=True)
        if ok:
            break
        if k + 1 < TRIES:
            time.sleep(WAIT_S)
    else:
        print("PREREG_PUBLIC FAIL files not public on main after %d tries" % TRIES, flush=True)
        return 3
    when = "unknown"
    try:
        commits = json.loads(get("https://api.github.com/repos/%s/commits?path=%s&per_page=1"
                                 % (REPO, NEW[0])))
        if commits:
            when = "%s %s" % (commits[0]["sha"], commits[0]["commit"]["committer"]["date"])
    except Exception as exc:  # information only
        when = "unavailable (%s)" % exc
    print("PREREG_PUBLIC OK note latest_commit_touching_it=%s" % when, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
