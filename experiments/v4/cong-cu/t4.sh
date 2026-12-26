#!/bin/bash
# t4.sh [box|py] [thư mục harness]   Kiểm thử ngoại tuyến của V4, các nhóm chạy song song: phần Python trên máy, phần helper trong image nền của BTC (không mạng).
root="$(cd "$(dirname "$0")/.." && pwd)"; what=${1:-all}; h="${2:-$root/runs/v4/harness}"; cd "$h" || exit 2
export PYTHONUTF8=1 PYTHONDONTWRITEBYTECODE=1 MSYS_NO_PATHCONV=1; P="$root/runs/kit/.venv/Scripts/python.exe"; o=$(mktemp -d)
if [ "$what" != box ]; then
  for t in $(grep -oE '^class \w+Test\b' tests/test_*.py | sed -E 's#tests/(\w+)\.py:class (\w+)#tests.\1.\2#'); do
    while [ "$(jobs -rp | wc -l)" -ge ${JOBS:-8} ]; do sleep 0.2; done
    timeout 200 "$P" -W ignore -m unittest $t > "$o/$t" 2>&1 &
  done
fi
if [ "$what" != py ]; then
  img="$(grep track2-env-base@ "$root/data/extracted/kit/IMAGES.txt" | tr -d '\r')"
  for t in $(grep -ohE '^class \w+Test' tests/box_test*.py | sed 's/class //' | sort -u); do
    while [ "$(jobs -rp | wc -l)" -ge ${JOBS:-6} ]; do sleep 0.2; done
    timeout 300 docker run --rm --network none -v "$(cygpath -m "$h"):/h:ro" "$img" bash /h/tests/box_test.sh $t > "$o/box_$t" 2>&1 &
  done
fi
wait; bad=0; for f in "$o"/*; do echo "$(basename "$f"): $(grep -E '^(Ran|OK|FAILED)' "$f" | tr '\n' ' ')"; grep -q '^OK' "$f" || { bad=1; grep -vE '^\s*$' "$f" | tail -n ${LINES_:-45}; }; done; exit $bad
