#!/bin/bash
# pack4.sh r2 | r1 <batch>   Đóng gói V4 từ worktree đóng băng (F, mặc định runs/v4-frozen) vào runs/private-ready/v4-<commit> và runs/nop_v4. Không đụng gói của bản cũ.
set -euo pipefail; export PYTHONUTF8=1
root="$(cygpath -m "$(cd "$(dirname "$0")/.." && pwd)")"; f="${F:-$root/runs/v4-frozen}"; V=4.0.0; I=${I:-bengbeng-harness:$V}
st=$(git -C "$f" status --porcelain) && [ -z "$st" ] || { echo "bản đóng băng có thay đổi"; exit 2; }
C=$(git -C "$f" rev-parse HEAD); o="${O:-$root/runs/private-ready/v4-${C:0:7}}"
case $1 in
src) # thư mục nguồn của code.zip, từ đúng commit
    [ -e "$o/src" ] && { echo "$o/src đã có"; exit 2; }; mkdir -p "$o/src" "$o/x"; git -C "$f" -c core.autocrlf=false archive "$C" harness/bengbeng docker | tar -x -C "$o/x"
    mv "$o/x/harness/bengbeng" "$o/src/bengbeng"; mv "$o/x/docker/"* "$o/src/"; rm -r "$o/x"; printf '**\n!requirements.txt\n!bengbeng\n!bengbeng/**\n**/__pycache__\n' > "$o/src/.dockerignore"; find "$o/src" -maxdepth 2 | sort;;
image) docker build -q --platform linux/amd64 --label org.opencontainers.image.revision=$C -t $I "$o/src"; MSYS_NO_PATHCONV=1 docker image inspect -f '{{.Id}} {{.Size}} {{.Architecture}} {{.Config.WorkingDir}}' $I;;
save) docker save $I | gzip -9n > "$o/image.tar.gz"; ls -la "$o";;
zip) [ -f "$o/src/bao_cao_ky_thuat.pdf" ] || echo "CHÚ Ý: chưa có bao_cao_ky_thuat.pdf"; python - "$o" <<'P'
import pathlib,sys,zipfile
o=pathlib.Path(sys.argv[1]); s=o/"src"
with zipfile.ZipFile(o/"code.zip","w",zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    for p in sorted(x for x in s.rglob("*") if x.is_file() and "__pycache__" not in x.parts):
        i=zipfile.ZipInfo(p.relative_to(s).as_posix(),(2026,12,26,0,0,0)); i.external_attr=0o644<<16; i.compress_type=zipfile.ZIP_DEFLATED; z.writestr(i,p.read_bytes())
P
    (cd "$o"; sha256sum image.tar.gz code.zip | tee SHA256SUMS.txt);;
r1) cd "$root/runs/kit"; PYTHONPATH="$f/harness" .venv/Scripts/track2.exe submit pack "$2" --harness-version $C;;
esac
