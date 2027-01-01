# SPDX-License-Identifier: Apache-2.0
# Copyright 2027 Munim, Inc. (MV2). Made with AI agents working in MV2's name.
"""verify_parts 0.1.0 -- refuse the Z2 grade unless the two local Mg2IrH5-Cc part files are faithful.

z2fd-grade-v2 (NOTE-HPIMD-0.9.3b) carries the outputs of z2fd-cc-c-v1 (part 6/8) and z2fd-cc-d-v1
(part 8/8) in its own work folder instead of reading them from main, because the commit that was
to put them on main was not made. The copies were written by hand from the job outputs, so this
checks them against evidence that does not depend on the copying:

  1. metadata: struct, z2fd version, displacement, nat, n_fu, reps, orbits and structure_sha256
     equal those of the committed part file 1/2 (z2fd-cc-a-v1, read from main by getparts);
  2. exactly the six expected tags per file, each with the right atom / axis / sign, ok, rc 0,
     and a 16 x 3 force array;
  3. every energy and every largest |force component| equals what the original job printed in
     its run.txt (EXPECTED below, copied from results of z2fd-cc-c-v1 / -d-v1), to 5e-9;
  4. Quantum ESPRESSO removes the net force, so for every force array the sum over atoms of each
     component must vanish: |sum| <= 1e-6 Ry/bohr (the originals give <= ~3e-8). Any copying
     error larger than ~1e-6 in any single component breaks this;
  5. the undisplaced 'eq' runs of the two files (separate runs, identical in the originals) agree
     exactly with each other;
  6. a11xp and a11xm agree with the same runs in the committed part file 2/2 (z2fd-cc-b-v1):
     |dE| < 1e-6 Ry and max |dF| < 1e-5 Ry/bohr (AMENDMENT-HPIMD-0.9.3a section 2; found equal
     to all printed digits on 2027-01-01).

Exit 0 = all checks pass; 7 = a check failed (nothing may be assembled); 3 = a file is missing.
Standard library only.

    python verify_parts.py --local parts/z2part_Mg2IrH5-Cc_6of8.json parts/z2part_Mg2IrH5-Cc_8of8.json \
        --ref parts/z2part_Mg2IrH5-Cc_1of2.json --ccb parts/z2part_Mg2IrH5-Cc_2of2.json
"""
import argparse
import hashlib
import json
import sys

AXES = "xyz"
NAT = 16
# tag -> (energy_ry, largest |force component|) as printed in run.txt by the original jobs
EXPECTED = {
    "z2part_Mg2IrH5-Cc_6of8.json": {
        "atom": 10,
        "eq": (-875.76075117, 8.506e-05),
        "a11xp": (-875.76069288, 0.00307481),
        "a11xm": (-875.76069348, 0.00306243),
        "a11yp": (-875.76069825, 0.00280253),
        "a11ym": (-875.76069814, 0.00280536),
        "a11zp": (-875.76067596, 0.00397983),
        "a11zm": (-875.76067595, 0.00398042),
    },
    "z2part_Mg2IrH5-Cc_8of8.json": {
        "atom": 14,
        "eq": (-875.76075117, 8.506e-05),
        "a15xp": (-875.76028988, 0.02441345),
        "a15xm": (-875.76029064, 0.02439354),
        "a15yp": (-875.76045829, 0.01573304),
        "a15ym": (-875.76046259, 0.01505204),
        "a15zp": (-875.76027163, 0.02539083),
        "a15zm": (-875.76027159, 0.02539065),
    },
}
META = ("struct", "z2fd", "delta_angstrom", "nat", "n_fu", "reps", "orbits", "structure_sha256",
        "amendment")
TOL_PRINT = 5e-9
TOL_SUM = 1e-6


def tag(atom, axis, sign):
    return "a%02d%s%s" % (atom + 1, AXES[axis], "p" if sign > 0 else "m")


def maxabs(forces):
    return max(abs(x) for row in forces for x in row)


def shape_ok(forces):
    return (isinstance(forces, list) and len(forces) == NAT
            and all(isinstance(r, list) and len(r) == 3 for r in forces))


def check_file(name, doc, ref, problems):
    exp = EXPECTED[name]
    for k in META:
        if doc.get(k) != ref.get(k):
            problems.append("%s: %s=%r differs from part 1/2 (%r)" % (name, k, doc.get(k), ref.get(k)))
    if doc.get("status") != "done":
        problems.append("%s: status is not done" % name)
    disp = doc.get("disp") or {}
    want = sorted(tag(exp["atom"], a, s) for a in range(3) for s in (1, -1))
    if sorted(disp) != want:
        problems.append("%s: tags %s, expected %s" % (name, sorted(disp), want))
    runs = [("eq", doc.get("eq") or {})] + [(t, disp.get(t) or {}) for t in want]
    for t, info in runs:
        forces = info.get("forces")
        if not shape_ok(forces):
            problems.append("%s %s: force array is not 16 x 3" % (name, t))
            continue
        if info.get("ok") is not True or info.get("rc") != 0:
            problems.append("%s %s: not ok or rc != 0" % (name, t))
        if t != "eq":
            a, s = info.get("atom"), info.get("sign")
            ax = info.get("axis")
            if a != exp["atom"] or ax not in (0, 1, 2) or s not in (1, -1) or tag(a, ax, s) != t:
                problems.append("%s %s: atom/axis/sign fields do not match the tag" % (name, t))
        e_want, f_want = exp[t]
        e = info.get("energy_ry")
        if not isinstance(e, (int, float)) or abs(e - e_want) > TOL_PRINT:
            problems.append("%s %s: energy %r, run.txt printed %r" % (name, t, e, e_want))
        fm = maxabs(forces)
        if abs(fm - f_want) > TOL_PRINT:
            problems.append("%s %s: max|F| %r, run.txt printed %r" % (name, t, fm, f_want))
        sums = [sum(row[c] for row in forces) for c in range(3)]
        worst = max(abs(x) for x in sums)
        print("VERIFY %s %s E=%.8f maxF=%.8f net_force=%s" % (
            name, t, e if isinstance(e, (int, float)) else float("nan"), fm,
            " ".join("%.1e" % x for x in sums)), flush=True)
        if worst > TOL_SUM:
            problems.append("%s %s: net force %.2e above %.0e (a copying error)" % (name, t, worst,
                                                                                  TOL_SUM))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", nargs=2, required=True)
    ap.add_argument("--ref", required=True)
    ap.add_argument("--ccb", required=True)
    a = ap.parse_args(argv)
    docs = {}
    try:
        for p in list(a.local) + [a.ref, a.ccb]:
            with open(p, "rb") as fh:
                raw = fh.read()
            print("VERIFY file %s sha256_lf=%s" % (
                p, hashlib.sha256(raw.replace(b"\r\n", b"\n")).hexdigest()), flush=True)
            docs[p] = json.loads(raw.decode("utf-8"))
    except OSError as exc:
        print("VERIFY missing file: %r" % exc)
        return 3
    problems = []
    names = []
    for p in a.local:
        name = p.replace("\\", "/").split("/")[-1]
        if name not in EXPECTED:
            problems.append("unexpected local file %s" % name)
            continue
        names.append(name)
        check_file(name, docs[p], docs[a.ref], problems)
    eqs = [(docs[p].get("eq") or {}) for p in a.local]
    if len(eqs) == 2:
        if eqs[0].get("forces") != eqs[1].get("forces") or eqs[0].get("energy_ry") != eqs[1].get("energy_ry"):
            problems.append("the eq runs of the two local files differ")
        else:
            print("VERIFY eq runs of both local files identical", flush=True)
    ccb = (docs[a.ccb].get("disp") or {})
    loc6 = None
    for p in a.local:
        if p.replace("\\", "/").endswith("_6of8.json"):
            loc6 = docs[p].get("disp") or {}
    for t in ("a11xp", "a11xm"):
        if loc6 is None or t not in ccb or t not in loc6:
            problems.append("%s missing for the reproduction check" % t)
            continue
        de = loc6[t]["energy_ry"] - ccb[t]["energy_ry"]
        df = max(abs(x - y) for u, v in zip(loc6[t]["forces"], ccb[t]["forces"]) for x, y in zip(u, v))
        print("VERIFY repro %s vs part 2/2 dE=%.2e max_dF=%.2e" % (t, de, df), flush=True)
        if abs(de) >= 1e-6 or df >= 1e-5:
            problems.append("%s does not reproduce part 2/2" % t)
    for q in problems:
        print("VERIFY PROBLEM %s" % q, flush=True)
    print("VERIFY_DONE %s (%d problems)" % ("OK" if not problems else "FAIL", len(problems)),
          flush=True)
    return 0 if not problems else 7


if __name__ == "__main__":
    sys.exit(main())
