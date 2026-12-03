#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Munim, Inc. (MV2). Made with AI agents working in MV2's name.
#
# run-dftzpe.sh 0.1.0 -- NOTE-HPIMD-0.7.2: run the frozen AMENDMENT-HPIMD-0.7 job (R1 static PBEsol
# gap, Z2 Gamma-point zero-point residual; code 0.1.1 of NOTE-HPIMD-0.7.1) on MV2's Ubuntu machine,
# outside the shared queue where its container dftzpe-v2 has waited since 2026-12-03 04:04Z.
# Same blob-pinned code at commit 86e7132e, same steps in the same order, same structures,
# cutoffs, smearing, k-meshes, thresholds and grading rules. Host differences, stated in the note:
# Quantum ESPRESSO comes from conda-forge (qe 7.2 + openmpi, user level, no sudo) instead of
# Debian bookworm's quantum-espresso 7.1, and the wall-clock budget is 100000 s instead of 40800 s
# because this CPU (i5-2430M, 4 threads, shared) is several times slower. The budget only decides
# whether a step finishes; it is not a physics setting.
#
#   systemd-run --user --collect --unit=mv2-dftzpe -p CPUWeight=1 -p MemoryMax=5G \
#       sh ~/mv2-hydride/run-dftzpe.sh
#
# Everything is written under ~/mv2-hydride/dftzpe-insp1/ ; out/done.txt marks the end.
# QE is GPL-2.0; it is installed at run time only and no QE code is copied into this repository.
set -u
PIN=86e7132e08560b119ab5a9f038c0720efa2df5cc
REPO=munimtechnologies/hydride-quantum-stability
FILES="dft_zpe.py dftzpe_core.py test_dftzpe_core.py check_prereg_dftzpe.py pin_mlorder.py AMENDMENT-HPIMD-0.7.md NOTE-HPIMD-0.7.1.md"
BUDGET=100000
WORKERS=3
BASE="${MV2_BASE:-$HOME/mv2-hydride}"
W="$BASE/dftzpe-insp1"
OUT="$W/out"
CODE="$W/code"
MM="$BASE/mamba/bin/micromamba"
MROOT="$BASE/mamba/root"
ENVP="$BASE/qe72"
mkdir -p "$OUT" "$CODE" "$W/tmp"
LOG="$OUT/progress.log"

say() { echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) $*" | tee -a "$LOG"; }
finish() {
  say "END rc=$1 stage=$2"
  echo "rc=$1 stage=$2 at=$(date -u +%Y-%m-%dT%H:%M:%SZ)" > "$OUT/done.txt"
  exit "$1"
}

if [ -f "$OUT/done.txt" ]; then
  echo "already done: $(cat "$OUT/done.txt")"
  exit 0
fi
say "START run-dftzpe 0.1.0 pin=$PIN budget=$BUDGET workers=$WORKERS"
{ date -u; uname -a; nproc; grep -m1 'model name' /proc/cpuinfo; free -m; df -h "$BASE" | tail -1; } \
  > "$OUT/host.txt" 2>&1

# 1. Code, pinned by git blob sha1 and size (commit 86e7132e, NOTE-HPIMD-0.7.1 code 0.1.1).
cd "$CODE" || finish 10 cd
for f in $FILES; do
  curl -fsSL --retry 5 --retry-delay 20 -o "$f" \
    "https://raw.githubusercontent.com/$REPO/$PIN/$f" || finish 11 "download-$f"
done
python3 - > "$OUT/pin_code.txt" 2>&1 <<'EOF'
import hashlib
import sys
want = {
    "dft_zpe.py": ("499d0e6052f7a4655065883211c54f5b577dc92d", 15263),
    "dftzpe_core.py": ("74b49a90b98cf848a74ac88f35f25ddab5d048a4", 16101),
    "test_dftzpe_core.py": ("237247d8864d21435736be299d213d07eb7c1f91", 10979),
    "check_prereg_dftzpe.py": ("6bdfaaa79a699cc8e3a4fc7470523f29b0ee382c", 1960),
    "pin_mlorder.py": ("21f434dcb8759dd3388447c68fe4fa7fcdf25db6", 1816),
    "AMENDMENT-HPIMD-0.7.md": ("2bc0731a875b0dec61746ce4a16c062645586b49", 6096),
    "NOTE-HPIMD-0.7.1.md": ("354726b2f1c9f7977f1f1d6307143d815b362493", 2966),
}
bad = 0
for name, (sha, size) in sorted(want.items()):
    with open(name, "rb") as fh:
        data = fh.read()
    got = hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()
    ok = (got == sha and len(data) == size)
    bad += 0 if ok else 1
    print("PIN_CODE %s %s blob=%s size=%d" % ("OK" if ok else "FAIL", name, got, len(data)))
sys.exit(1 if bad else 0)
EOF
rc=$?
cat "$OUT/pin_code.txt" >> "$LOG"
[ "$rc" -eq 0 ] || finish 12 pin

# 2. Quantum ESPRESSO 7.2 + Open MPI + Python 3.12 from conda-forge, user level (micromamba).
if [ ! -x "$MM" ]; then
  say "installing micromamba (user level) into $BASE/mamba"
  mkdir -p "$BASE/mamba"
  curl -fsSL --retry 5 https://micro.mamba.pm/api/micromamba/linux-64/latest \
    | tar -xj -C "$BASE/mamba" bin/micromamba >> "$LOG" 2>&1 || finish 20 micromamba
fi
if [ ! -x "$ENVP/bin/pw.x" ]; then
  MAMBA_ROOT_PREFIX="$MROOT" "$MM" create -y -q -p "$ENVP" -c conda-forge --override-channels \
    "qe=7.2" openmpi "python=3.12" >> "$LOG" 2>&1 || finish 21 qe-env
fi
MAMBA_ROOT_PREFIX="$MROOT" "$MM" list -p "$ENVP" > "$OUT/freeze.txt" 2>&1
PATH="$ENVP/bin:$PATH"
export PATH
PY="$ENVP/bin/python"
{ command -v pw.x ph.x mpirun "$PY"; grep -E '^ *(qe|openmpi|python|libopenblas|openblas) ' "$OUT/freeze.txt"; } \
  > "$OUT/envcheck.txt" 2>&1
rc=$?; cat "$OUT/envcheck.txt" >> "$LOG"; [ -x "$ENVP/bin/pw.x" ] && [ -x "$ENVP/bin/ph.x" ] || finish 22 qe-missing

# 3. The frozen steps, in the container's order (pin_mlorder, prereg, tests, sha256, run).
cd "$CODE" || finish 10 cd
"$PY" pin_mlorder.py > "$OUT/pin.txt" 2>&1
rc=$?; cat "$OUT/pin.txt" >> "$LOG"; [ "$rc" -eq 0 ] || finish 29 pin-mlorder
"$PY" check_prereg_dftzpe.py > "$OUT/prereg.txt" 2>&1
rc=$?; cat "$OUT/prereg.txt" >> "$LOG"; [ "$rc" -eq 0 ] || finish 30 prereg
"$PY" -m unittest -v test_dftzpe_core > "$OUT/tests.txt" 2>&1
rc=$?; grep -E '^Ran |^OK|FAILED' "$OUT/tests.txt" >> "$LOG"; [ "$rc" -eq 0 ] || finish 31 tests
sha256sum mlorder_core.py $FILES > "$OUT/sha256.txt"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 TMPDIR="$W/tmp"
say "RUN dft_zpe.py --budget-s $BUDGET --workers $WORKERS"
"$PY" dft_zpe.py --out "$OUT" --budget-s "$BUDGET" --workers "$WORKERS" > "$OUT/run.txt" 2>&1
rc=$?
grep -E '^DFTZPE_' "$OUT/run.txt" >> "$LOG"
[ "$rc" -eq 0 ] || tail -n 30 "$OUT/run.txt" >> "$LOG"
finish "$rc" run
