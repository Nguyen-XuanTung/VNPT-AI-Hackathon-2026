"""Tự kiểm bộ đề trong Docker, không mạng: python check.py [tên bài ...]. right -> 1.0, mỗi wrong -> dưới 1.0.
Bài web: chạy app thật trong container của dịch vụ site, ghi quyết định qua HTTP bằng script, thu state.json rồi chấm."""
import json
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ENV = "vnptaihackathon/track2-env-base@sha256:3737df3e0e3b27601753ce36c12c8a294d7f513aca2f153b4983cfc2410f2c41"
VER = "vnptaihackathon/track2-verifier-base@sha256:3e849538653f22ad62a3fa8a6d5ad44bafc24c1e001d19df48825a36159c2148"
FAIL = []

CLIENT = r'''
import http.client, json, re, sys, urllib.parse
job = json.loads(sys.stdin.read())
def req(method, path, form=None):
    c = http.client.HTTPConnection("127.0.0.1", 8080, timeout=10)
    h = {"Cookie": job["cookie"]} if job["cookie"] else {}
    body = None
    if form is not None:
        body, h["Content-Type"] = urllib.parse.urlencode(form), "application/x-www-form-urlencoded"
    c.request(method, path, body, h)
    r = c.getresponse()
    return r.status, r.getheader("Location"), r.read().decode()
out = {"loi": []}
def ok(x, m):
    if not x:
        out["loi"].append(m)
ck, job["cookie"] = job["cookie"], ""
ok(req("GET", "/")[0] == 401, "không cookie mà vẫn vào được")
job["cookie"] = ck
links, pages, nxt = [], 0, job["list"]
while nxt:
    s, _, h = req("GET", nxt)
    pages += 1
    links += re.findall(job["item"], h)
    m = re.search(job["next"].replace("NEXT", str(pages + 1)), h)
    nxt = m.group(1) if m else None
out["trang"], out["so_muc"] = pages, len(set(links))
seen = set(links)
for l in links:
    s, _, h = req("GET", l)
    ok(s == 200, l)
    for t in re.findall(r"href='([^']*tep[^']*)'", h):
        ok(req("GET", t)[0] == 200, t)
state = lambda: json.load(open("/data/state.json", encoding="utf-8"))["log"]
ok(state() == [], "chỉ đọc mà đổi trạng thái")
for w in job["writes"]:
    if "so_tien" in w or "ly_do" in w:
        f = {"quyet_dinh": w["viec"], **{k: w[k] for k in ("so_tien", "ly_do") if k in w}}
        s, loc, _ = req("POST", "/yeu-cau/%s/soan" % w["ma"], f)
    else:
        s, loc, _ = req("POST", "/thao-tac", w)
    ok(s == 303, "soạn " + w["ma"])
    n = len(state())
    s, _, h = req("GET", loc)
    ok(s == 200 and len(state()) == n, "xem trang xác nhận mà đổi trạng thái")
    path = loc.split("?")[0]
    form = dict(re.findall(r"name=(\w+) value='([^']*)'", h))
    s, _, _ = req("POST", path, form)
    ok(s == 303 and len(state()) == n + 1, "xác nhận " + w["ma"])
    ok(req("POST", path, form)[0] == 409, "ghi lần hai không bị chặn")
if job["extra"]:
    s, _, _ = req("POST", job["extra"][0], job["extra"][1])
    ok(s == 200, "bấm thừa")
print(json.dumps(out, ensure_ascii=False))
'''


def sh(*a, **k):
    return subprocess.run(["docker", *a], capture_output=True, text=True, encoding="utf-8", **k)


def grade(name, files, state=None):
    t = Path(tempfile.mkdtemp(prefix="v4blinda"))
    try:
        for d in ("output", "out", "logs"):
            (t / d).mkdir()
        for k, v in files.items():
            (t / "output" / k).write_bytes(v)
        if state is not None:
            (t / "out" / "state.json").write_text(state, encoding="utf-8")
        T = ROOT / "tasks" / name
        r = sh("run", "--rm", "--name", f"v4blinda-grade-{name}", "--network", "none", "--memory", "400m", "-v", f"{(T / 'tests').as_posix()}:/tests:ro", "-v", f"{(T / 'environment' / 'files').as_posix()}:/app/files:ro",
               "-v", f"{(t / 'output').as_posix()}:/app/output:ro", "-v", f"{(t / 'out').as_posix()}:/out:ro", "-v", f"{(t / 'logs').as_posix()}:/logs/verifier", "--entrypoint", "bash", VER, "/tests/test.sh")
        p = t / "logs" / "reward.json"
        if not p.exists():
            print(r.stdout[-800:], r.stderr[-800:])
            return None, []
        x = json.loads(p.read_text(encoding="utf-8"))
        c = json.loads((t / "logs" / "checks.json").read_text(encoding="utf-8")) if (t / "logs" / "checks.json").exists() else {}
        return x["reward"], c
    finally:
        shutil.rmtree(t, ignore_errors=True)


def site(name, writes, extra=None):
    """Chạy app thật, liệt kê mọi trang, ghi quyết định, trả về nội dung state.json."""
    c, tra = f"v4blinda-site-{name}", ROOT / "tasks" / name / "environment" / "tra"
    sh("rm", "-f", c)
    r = sh("run", "-d", "--name", c, "--network", "none", "--memory", "300m", "-v", f"{(tra / 'app.py').as_posix()}:/srv2/app.py:ro", "-v", f"{(tra / 'data.json').as_posix()}:/seed/data.json:ro", ENV, "python3", "/srv2/app.py")
    if r.returncode:
        raise SystemExit(r.stderr)
    try:
        for _ in range(40):
            if sh("exec", c, "python3", "-c", "import socket; socket.create_connection(('127.0.0.1', 8080), 2).close()").returncode == 0:
                break
            time.sleep(.25)
        data = json.loads((tra / "data.json").read_text(encoding="utf-8"))
        conf = {"w-1": {"list": "/yeu-cau", "item": r"href='(/yeu-cau/HP-\d+)'", "next": r"href='(/yeu-cau\?trang=NEXT)'"}, "w-2": {"list": "/danh-sach", "item": r"href='(/ho-so\?ma=TK-\d+)'", "next": r"href='(/danh-sach\?tu=TK-\d+)'"}}[name]
        r = sh("exec", "-i", c, "python3", "-c", CLIENT, input=json.dumps({**conf, "cookie": data["session"], "writes": writes, "extra": extra}))
        if r.returncode:
            raise SystemExit(r.stderr[-1500:])
        o = json.loads(r.stdout)
        n = len(data.get("yc") or data.get("tk"))
        if o["loi"] or o["so_muc"] != n:
            FAIL.append(f"{name}: app {o}")
        r = sh("exec", c, "sh", "-c", "mkdir -p /out && cp /data/state.json /out/state.json && cat /out/state.json")
        return r.stdout
    finally:
        sh("rm", "-f", c)


def main():
    for name in sys.argv[1:] or ["f-1", "f-2", "f-3", "s-1", "w-1", "w-2"]:
        web, line = name.startswith("w-"), []
        cases = {}
        for sub in ("right", "wrong1", "wrong2", "wrong3"):
            fs = {p.name: p.read_bytes() for p in (ROOT / "check" / name / sub).iterdir() if p.name != "why.txt"}
            wr = json.loads(fs.pop("writes.json")) if web else None
            cases[sub] = (fs, site(name, wr) if web else None)
        fs, st = cases["right"]
        blank = json.dumps({"log": []}) if web else None
        cases["nothing"] = ({}, blank)
        if web:
            extra = {"w-1": ["/yeu-cau/HP-2041/nhac", {}], "w-2": ["/gia-han", {"ma": "TK-301"}]}[name]
            wr = json.loads((ROOT / "check" / name / "right" / "writes.json").read_bytes())
            cases["extra_write"] = (fs, site(name, wr, extra))
            cases["missing_write"] = (fs, site(name, wr[1:]))
        else:
            cases["extra_file"] = ({**fs, "ghi_chu.txt": b"x"}, None)
        for k, (f, s) in cases.items():
            r, c = grade(name, f, s)
            good = r == 1.0 if k == "right" else r is not None and r < 1.0
            if not good:
                FAIL.append(f"{name}/{k}: {r} {json.dumps(c, ensure_ascii=False)[:900]}")
            line.append(f"{k}={r}")
        print(name, " ".join(line), flush=True)
    print("HỎNG:\n" + "\n".join(FAIL) if FAIL else "TẤT CẢ ĐẠT")
    sys.exit(bool(FAIL))


if __name__ == "__main__":
    main()
