# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Munim, Inc. (MV2). Made with AI agents working in MV2's name.
"""Refuse to run R1 / Z2 unless AMENDMENT-HPIMD-0.7.md and NOTE-HPIMD-0.7.1.md are public in the
repository and identical (line endings aside) to the copies shipped with this job. Prints the
commit that last touched each."""
import hashlib
import json
import sys
import urllib.request

REPO = "munimtechnologies/hydride-quantum-stability"
PATHS = ("AMENDMENT-HPIMD-0.7.md", "NOTE-HPIMD-0.7.1.md")
UA = {"User-Agent": "dftzpe-prereg/0.1 (open research)"}


def norm(data):
    return data.replace(b"\r\n", b"\n").rstrip(b"\n")


def get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()


def check(path):
    with open(path, "rb") as fh:
        local = norm(fh.read())
    try:
        remote = norm(get("https://raw.githubusercontent.com/%s/main/%s" % (REPO, path)))
    except Exception as exc:
        print("PREREG_PUBLIC FAIL %s could not be fetched: %s" % (path, exc), flush=True)
        return False
    a, b = hashlib.sha256(local).hexdigest(), hashlib.sha256(remote).hexdigest()
    if a != b:
        print("PREREG_PUBLIC FAIL %s local %s != repo %s" % (path, a, b), flush=True)
        return False
    when = "unknown"
    try:
        commits = json.loads(get("https://api.github.com/repos/%s/commits?path=%s&per_page=1"
                                 % (REPO, path)))
        if commits:
            when = "%s %s" % (commits[0]["sha"], commits[0]["commit"]["committer"]["date"])
    except Exception as exc:  # the date is information only
        when = "unavailable (%s)" % exc
    print("PREREG_PUBLIC OK %s sha256=%s latest_commit_touching_it=%s" % (path, a, when),
          flush=True)
    return True


def main():
    ok = [check(p) for p in PATHS]
    return 0 if all(ok) else 3


if __name__ == "__main__":
    sys.exit(main())
