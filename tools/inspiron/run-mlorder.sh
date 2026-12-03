#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Munim, Inc. (MV2). Made with AI agents working in MV2's name.
#
# run-mlorder.sh 0.1.0 -- NOTE-HPIMD-0.6.1: run the frozen AMENDMENT-HPIMD-0.6 jobs (control C3,
# question Z1) on MV2's Ubuntu machine with the same blob-pinned code, the same packages, the
# same steps and the same budget as the queued containers mlorder-msim-v1 / mlorder-mpa-v1.
# Host only; no rule, setting or threshold changes.
#
#   systemd-run --user --collect --unit=mv2-mlorder-msim -p CPUWeight=1 -p MemoryMax=4G \
#       sh ~/mv2-hydride/run-mlorder.sh msim
#   (and the same with mpa)
#
# Everything is written under ~/mv2-hydride/mlorder-<tag>-insp1/ ; out/done.txt marks the end.
set -u
TAG="${1:-}"
case "$TAG" in
  msim) MODEL=mattersim-5m; EXTRA=mattersim ;;
  mpa)  MODEL=mace-mpa-0;   EXTRA=mace-torch ;;
  *) echo "usage: run-mlorder.sh msim|mpa" >&2; exit 2 ;;
esac
PIN=86e7132e08560b119ab5a9f038c0720efa2df5cc
REPO=munimtechnologies/hydride-quantum-stability
FILES="mlorder_core.py mlip_order.py test_mlorder_core.py check_prereg.py AMENDMENT-HPIMD-0.6.md"
BASE="$HOME/mv2-hydride"
W="$BASE/mlorder-$TAG-insp1"
OUT="$W/out"
CODE="$W/code"
VENV="$BASE/venv-$TAG"
mkdir -p "$OUT" "$CODE"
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
say "START run-mlorder 0.1.0 tag=$TAG model=$MODEL pin=$PIN"
{ date -u; uname -a; nproc; grep -m1 'model name' /proc/cpuinfo; free -m; df -h "$HOME" | tail -1; } \
  > "$OUT/host.txt" 2>&1

# 1. Code, pinned by git blob sha1 and size.
cd "$CODE" || finish 10 cd
for f in $FILES; do
  curl -fsSL --retry 5 --retry-delay 20 -o "$f" \
    "https://raw.githubusercontent.com/$REPO/$PIN/$f" || finish 11 "download-$f"
done
python3 - > "$OUT/pin_code.txt" 2>&1 <<'EOF'
import hashlib
import sys
want = {
    "mlorder_core.py": ("17d5c5d67266d0b8d799ff3ab11d56fa710a6d19", 11083),
    "mlip_order.py": ("e82114fa1bb07addb254429663e2ba4df97983e8", 10533),
    "test_mlorder_core.py": ("d2fd895928f7fbb122bd28fcc61c469f0b81da95", 4601),
    "check_prereg.py": ("39f356b6605374d366926fc47c8b1556a426f03f", 1764),
    "AMENDMENT-HPIMD-0.6.md": ("7f2b69ca364306be94d578336d865eb8f7dacda5", 7233),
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

# 2. Python 3.12 environment with the same packages as the containers (user level, no sudo).
UV=""
for c in uv "$HOME/.local/bin/uv" "$HOME/.cargo/bin/uv" "$BASE/uvbin/uv"; do
  if command -v "$c" >/dev/null 2>&1; then UV="$c"; break; fi
done
if [ -z "$UV" ]; then
  say "installing uv (user level) into $BASE/uvbin"
  curl -LsSf https://astral.sh/uv/install.sh \
    | env UV_INSTALL_DIR="$BASE/uvbin" UV_NO_MODIFY_PATH=1 sh >> "$LOG" 2>&1 || finish 20 uv-install
  UV="$BASE/uvbin/uv"
fi
say "uv: $("$UV" --version 2>&1)"
if [ ! -x "$VENV/bin/python" ]; then
  "$UV" venv --python 3.12 "$VENV" >> "$LOG" 2>&1 || finish 21 venv
fi
PY="$VENV/bin/python"
"$UV" pip install --python "$PY" -q --index-url https://download.pytorch.org/whl/cpu torch \
  >> "$LOG" 2>&1 || finish 22 torch
"$UV" pip install --python "$PY" -q $EXTRA ase numpy >> "$LOG" 2>&1 || finish 23 packages
"$UV" pip freeze --python "$PY" > "$OUT/freeze.txt" 2>&1

# 3. The frozen steps, in the containers' order.
cd "$CODE" || finish 10 cd
"$PY" check_prereg.py > "$OUT/prereg.txt" 2>&1
rc=$?; cat "$OUT/prereg.txt" >> "$LOG"; [ "$rc" -eq 0 ] || finish 30 prereg
"$PY" -m unittest -v test_mlorder_core > "$OUT/tests.txt" 2>&1
rc=$?; grep -E '^Ran |^OK|FAILED' "$OUT/tests.txt" >> "$LOG"; [ "$rc" -eq 0 ] || finish 31 tests
sha256sum $FILES > "$OUT/sha256.txt"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
say "RUN mlip_order.py --model $MODEL --budget-s 25000"
"$PY" mlip_order.py --model "$MODEL" --out "$OUT" --budget-s 25000 > "$OUT/run.txt" 2>&1
rc=$?
grep -E '^MLORDER_' "$OUT/run.txt" >> "$LOG"
[ "$rc" -eq 0 ] || tail -n 30 "$OUT/run.txt" >> "$LOG"
finish "$rc" run
