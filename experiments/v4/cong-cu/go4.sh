#!/bin/bash
# go4.sh <c|đường dẫn harness> <job t4-...> <thư mục đề từ gốc repo> [tên cảnh ...]   Chạy đề tổng hợp trọn vẹn bằng model thật; không dùng đề public. c = bản đang phát triển (chụp lại lúc bắt đầu). AK='mode=a trim=2' đặt tham số của agent; HARNESS_PROFILE mặc định public vì chạy bằng khóa của đội.
root="$(cd "$(dirname "$0")/.." && pwd)"; ver=$1; job=$2; src=$3; shift 3; inc=(); for t in "$@"; do inc+=(-i "*$t*"); done
case $src in *public*) echo "không dùng đề public để thử"; exit 2;; esac
case $ver in c) h="$root/runs/v4/harness";; *) h="$ver";; esac
snap=$(mktemp -d); cp -r "$h/bengbeng" "$snap/"; export PYTHONUTF8=1 PYTHONWARNINGS=ignore PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$(cygpath -m "$snap")"; case $job in l4-*|t4-*) ;; *) echo "tên job phải bắt đầu bằng l4- hoặc t4-"; exit 2;; esac
left=$(python "$(cygpath -m "$root/runs/sup4.py")" left raw); cap=${CAP:-600000}; [ "$left" -gt $((cap + ${KEEP:-0})) ] || { echo "hết phần token dành cho thử nghiệm: còn $left"; exit 2; }; export HARNESS_TOKEN_CAP=$cap; unset HARNESS_LEDGER; export HARNESS_PROFILE=${HARNESS_PROFILE:-public}; ak=(); for x in $AK; do ak+=(--ak "$x"); done
python "$(cygpath -m "$root/runs/sup4.py")" poll & W=$!; trap "kill $W" EXIT
p="$(cygpath -m "$root/$src")"; cd "$root/runs/kit"; mkdir -p jobs/_logs; [ -e "jobs/$job" ] && { echo "job $job đã có"; exit 2; }
.venv/Scripts/track2.exe run -p "$p" --agent-import-path bengbeng.agent:HarnessAgent --job-name $job -n 1 "${ak[@]}" "${inc[@]}" > jobs/_logs/$job.log 2>&1; echo "rc=$?"
.venv/Scripts/python.exe - "$job" <<'P'
import json,pathlib,sys
for d in sorted(pathlib.Path("jobs",sys.argv[1]).glob("*__*")):
    r=json.loads((d/"result.json").read_text(encoding="utf-8")) if (d/"result.json").exists() else {}; m=(r.get("agent_result") or {}).get("metadata") or {}; u=[json.loads(l) for l in (d/"agent/usage.jsonl").open(encoding="utf-8")] if (d/"agent/usage.jsonl").exists() else []
    ro={}; [ro.__setitem__(x["role"],ro.get(x["role"],0)+1) for x in u]
    print(d.name.split("__")[0],"| điểm",((r.get("verifier_result") or {}).get("rewards") or {}).get("reward"),"|",m.get("outcome"),m.get("verified"),"soát",m.get("audit"),"| giây",m.get("seconds"),"| lời gọi",ro,"| token",sum((x.get("prompt") or 0)+(x.get("completion") or 0) for x in u),"+",sum(x.get("unverified_tokens") or 0 for x in u),"| bước",m.get("steps"),"chế độ",m.get("mode"),"model",m.get("tokens"),"| mạng",m.get("network_attempts"),"| treo",sum(x["status"] is None for x in u),"429",sum(x["status"]==429 for x in u),"|",(r.get("exception_info") or {}).get("exception_type"))
P
