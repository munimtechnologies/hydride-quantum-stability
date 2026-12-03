# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Munim, Inc. (MV2). Made with AI agents working in MV2's name.
"""Refuse to run control C3 unless AMENDMENT-HPIMD-0.6.md is public in the repository and
identical (line endings aside) to the copy shipped with this job. Prints the commit date."""
import hashlib
import json
import sys
import urllib.request

REPO = "munimtechnologies/hydride-quantum-stability"
PATH = "AMENDMENT-HPIMD-0.6.md"
UA = {"User-Agent": "mlorder-prereg/0.1 (open research)"}


def norm(data):
    return data.replace(b"\r\n", b"\n").rstrip(b"\n")


def get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()


def main():
    with open(PATH, "rb") as fh:
        local = norm(fh.read())
    try:
        remote = norm(get("https://raw.githubusercontent.com/%s/main/%s" % (REPO, PATH)))
    except Exception as exc:
        print("PREREG_PUBLIC FAIL could not fetch %s: %s" % (PATH, exc), flush=True)
        return 3
    a, b = hashlib.sha256(local).hexdigest(), hashlib.sha256(remote).hexdigest()
    if a != b:
        print("PREREG_PUBLIC FAIL local %s != repo %s" % (a, b), flush=True)
        return 3
    when = "unknown"
    try:
        commits = json.loads(get("https://api.github.com/repos/%s/commits?path=%s&per_page=1"
                                 % (REPO, PATH)))
        if commits:
            when = "%s %s" % (commits[0]["sha"], commits[0]["commit"]["committer"]["date"])
    except Exception as exc:  # the date is information only
        when = "unavailable (%s)" % exc
    print("PREREG_PUBLIC OK sha256=%s latest_commit_touching_it=%s" % (a, when), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
