#!/bin/bash
# hop.sh <tên nhóm> ...   Chạy vài nhóm thử trong container, lần lượt, trên mã đang phát triển.
root="$(cd "$(dirname "$0")/../.." && pwd)"; export MSYS_NO_PATHCONV=1; img="$(grep track2-env-base@ "$root/data/extracted/kit/IMAGES.txt" | tr -d '\r')"
for t in "$@"; do echo "$t: $(timeout 300 docker run --rm --network none -v "$(cygpath -m "$root/runs/v4/harness"):/h:ro" "$img" bash /h/tests/box_test.sh $t 2>&1 | tee /tmp/hop_$t.txt | grep -E '^(Ran|OK|FAILED)' | tr '\n' ' ')"; grep -q '^OK' /tmp/hop_$t.txt || tail -25 /tmp/hop_$t.txt; done
