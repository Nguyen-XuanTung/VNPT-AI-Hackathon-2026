#!/bin/bash
# check4.sh <thư mục gói vòng 2> <commit>   Kiểm đúng hai tệp sẽ nộp, theo Submission Guide 1.0: bung mới, nạp image từ tệp, so mã từng tệp với image và commit, tự kiểm mục 7, bộ kiểm thử trong image, mô phỏng vòng 2, quét khóa.
set -uo pipefail; export PYTHONUTF8=1
root="$(cygpath -m "$(cd "$(dirname "$0")/.." && pwd)")"; o="$(cygpath -m "$(cd "$1" && pwd)")"; C=$2; I=bengbeng-harness:4.0.0; d="$(cygpath -m "$(mktemp -d)")"; say(){ printf "%-44s %s\n" "$1" "$2"; }
(cd "$o"; sha256sum -c SHA256SUMS.txt; stat -c '%s %n' code.zip image.tar.gz)
python - "$o/code.zip" "$d/zip" <<'P'
import sys,zipfile; z=zipfile.ZipFile(sys.argv[1]); assert z.testzip() is None; z.extractall(sys.argv[2]); print("code.zip mở được:",len(z.namelist()),"tệp; ở gốc:",sorted({n.split("/")[0] for n in z.namelist()}))
P
gzip -t "$o/image.tar.gz" && got=$(docker load -i "$o/image.tar.gz" | tail -1); say "nạp image từ tệp" "$got"; export MSYS_NO_PATHCONV=1
say "số image trong tệp" "$(tar -xzOf "$(cygpath -u "$o")/image.tar.gz" manifest.json | python -c 'import json,sys; print(len(json.load(sys.stdin)))')"
say "commit, kiến trúc, WORKDIR, VOLUME" "$(docker image inspect -f '{{index .Config.Labels "org.opencontainers.image.revision"}} {{.Os}}/{{.Architecture}} {{.Config.WorkingDir}} {{.Config.Volumes}} {{.Size}}' $I) $([ "$(docker image inspect -f '{{index .Config.Labels "org.opencontainers.image.revision"}}' $I)" = "$C" ] && echo ĐÚNG || echo SAI)"
L="find bengbeng -type f ! -path '*__pycache__*' | LC_ALL=C sort | xargs sha256sum -b"
docker run --rm --network none --entrypoint bash $I -c "$L" > "$d/a"; (cd "$d/zip" && eval "$L") > "$d/b"; mkdir "$d/git"; git -C "$root/runs/v4" -c core.autocrlf=false archive $C harness/bengbeng | tar -x -C "$d/git"; (cd "$d/git/harness" && eval "$L") > "$d/c"
say "mã trong image / code.zip / commit" "$(wc -l < "$d/c") tệp, $(cmp -s "$d/a" "$d/c" && cmp -s "$d/b" "$d/c" && echo TRÙNG || echo KHÁC)"
P=(docker run --rm --network none --read-only --user 65534:65534 --tmpfs /tmp:size=1g --tmpfs /work:size=1g -e HOME=/work --cap-drop ALL --security-opt no-new-privileges --memory 4g --cpus 2 -e LITELLM_LOCAL_MODEL_COST_MAP=True --entrypoint python)
say "tự kiểm mục 7 của Guide" "$("${P[@]}" $I -c "
import importlib, importlib.metadata, json, platform
from harbor.agents.base import BaseAgent
m, c = json.loads('''$(cat "$d/zip/submission.json")''')['agent_import_path'].split(':')
assert issubclass(getattr(importlib.import_module(m), c), BaseAgent); print('OK', platform.python_version(), 'harbor', importlib.metadata.version('harbor'))" 2>&1 | tail -1)"
for t in test_llm test_agent test_verdict test_v3 test_v4; do "${P[@]}" -v "$root/runs/v4/harness/tests:/work/tests:ro" -w /work $I -W ignore -m unittest tests.$t > "$d/$t.log" 2>&1; say "trong image nộp, $t" "$(grep Ran "$d/$t.log") $(tail -n 1 "$d/$t.log")"; done
python "$root/runs/v4_dev/sim.py" $I "$d/zip" > "$d/sim.log" 2>&1; say "mô phỏng vòng 2" "$(grep -c '^ĐẠT' "$d/sim.log") đạt | $(grep 'model theo' "$d/sim.log")"; grep "KẾT QUẢ" "$d/sim.log" || tail -5 "$d/sim.log"
say "lịch sử image có chữ nhạy cảm" "$(docker history --no-trunc $I --format '{{.CreatedBy}}' | grep -ciE 'api.?key|token|secret|password')"
mkdir "$d/s"; docker save $I -o "$d/s/image.tar"; python "$root/runs/scan21.py" "$d/s/image.tar" "$o/code.zip"; python - "$d/zip/bao_cao_ky_thuat.pdf" <<'P'
import sys,pathlib
p=pathlib.Path(sys.argv[1])
if not p.exists(): print("CHƯA CÓ báo cáo PDF"); sys.exit()
import re; print("báo cáo PDF:",p.stat().st_size,"byte,",len(re.findall(rb"/Type\s*/Page[^s]",p.read_bytes())),"trang (đếm thô)")
P
echo "thư mục kiểm: $d"
