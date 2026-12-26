#!/bin/bash
# batch4.sh run|resume <mã batch>   Batch chính thức của V4, một đề mỗi lúc. Mã lấy từ worktree đóng băng runs/v4-frozen; trần token của tiến trình = phần còn lại của trần chung trong sup4.py.
root="$(cd "$(dirname "$0")/.." && pwd)"; mode=$1; id=$2; v="$root/runs/v4-frozen"
[ -z "$(git -C "$v" status --porcelain)" ] || { echo "bản đóng băng có thay đổi"; exit 2; }
export PYTHONUTF8=1 PYTHONDONTWRITEBYTECODE=1 PYTHONWARNINGS=ignore PYTHONPATH="$(cygpath -m "$v/harness")"
export HARNESS_TOKEN_CAP=$(python "$(cygpath -m "$root/runs/sup4.py")" left raw); unset HARNESS_RPM HARNESS_RPM_MAX HARNESS_LEDGER HARNESS_STREAM; export HARNESS_PROFILE=public
[ "$HARNESS_TOKEN_CAP" -gt 1000000 ] || { echo "còn quá ít token: $HARNESS_TOKEN_CAP"; exit 2; }
cd "$root/runs/kit"; mkdir -p jobs/_logs; commit=$(git -C "$v" rev-parse HEAD); meta="$root/runs/batch_$id.meta.jsonl"
if [ "$mode" = resume ]; then grep -q "$commit" "$meta" || { echo "commit khác lúc bắt đầu batch"; exit 2; }; elif [ -e "jobs/$id" ]; then echo "batch $id đã có"; exit 2; fi
echo "{\"batch\": \"$id\", \"mode\": \"$mode\", \"n\": 1, \"commit\": \"$commit\", \"cap\": $HARNESS_TOKEN_CAP, \"start\": \"$(date -u +%FT%TZ)\"}" >> "$meta"
if [ "$mode" = run ]; then a=(run --batch-id "$id" --agent-import-path bengbeng.agent:HarnessAgent -n 1); else a=(resume "$id"); fi
.venv/Scripts/track2.exe batch "${a[@]}" > "jobs/_logs/$id.$mode.$(date +%H%M%S).log" 2>&1
echo "rc=$? $(date -u +%FT%TZ)"
