#!/bin/bash
# lab.sh <job l4-...> <thư mục đề từ gốc repo> <tên đề>   Chạy agent phòng thí nghiệm qua kit. LAB, REPS, NOTES, LAB_CHECK đặt bằng biến môi trường.
root="$(cd "$(dirname "$0")/../.." && pwd)"; job=$1; case $job in l4-*) ;; nop4-*) [ -n "${ENVF:-}" ] || exit 2;; *) echo "job phải bắt đầu bằng l4-"; exit 2;; esac; case $2 in *public*) exit 2;; esac
snap=$(mktemp -d); cp -r "$root/runs/v4/harness/bengbeng" "$snap/"; cp "$root/runs/v4_dev/lab.py" "$snap/lab.py"; sed -i "s#^R=.*#R=pathlib.Path(r\"$(cygpath -m "$root/runs")\")#" "$snap/lab.py"
left=$(python "$(cygpath -m "$root/runs/sup4.py")" left raw); cap=${CAP:-250000}; [ "$left" -gt $((cap + ${KEEP:-0})) ] || { echo "hết phần token dành cho thử nghiệm: còn $left"; exit 2; }
export PYTHONUTF8=1 PYTHONWARNINGS=ignore PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$(cygpath -m "$snap")" HARNESS_TOKEN_CAP=$cap HARNESS_PROFILE=public LAB_TASK=$3
python "$(cygpath -m "$root/runs/sup4.py")" poll & W=$!; trap "kill $W" EXIT; p="$(cygpath -m "$root/$2")"; cd "$root/runs/kit"; mkdir -p jobs/_logs; [ -e "jobs/$job" ] && { echo "job $job đã có"; exit 2; }
ak=(); for x in $AK; do ak+=(--ak "$x"); done
for lan in 1 2 3 4; do .venv/Scripts/track2.exe run -p "$p" --agent-import-path lab:Lab --job-name $job -n 1 "${ak[@]}" -i "*$3*" ${ENVF:+--env-file "$ENVF"} > jobs/_logs/$job.log 2>&1; rc=$?; [ -e "jobs/$job" ] && break; sleep 8; done   # máy bận: kit báo nhầm Docker đã tắt
echo "rc=$rc"; cat jobs/$job/*__*/agent/lab.txt
