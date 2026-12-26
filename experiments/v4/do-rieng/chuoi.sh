#!/bin/bash
# chuoi.sh <nhật ký> <kế hoạch=thư mục harness> ...   Chạy lần lượt nhiều kế hoạch của ma4.py, mỗi kế hoạch một bản mã, kèm bộ ghi mạng.
root="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$root"; export PYTHONUTF8=1; log="runs/v4_dev/$1"; shift
( while [ ! -e runs/v4_dev/chuoi.stop ]; do python runs/v4_dev/mang.py 15 >> runs/v4_dev/mang.log 2>&1; sleep 15; done ) & M=$!; trap "kill $M" EXIT; sleep 40
for x in "$@"; do python runs/ma4.py "runs/v4_dev/${x%%=*}" "runs/${x#*=}" >> "$log" 2>&1; done; echo HET >> "$log"
