"""Kiểm đề trong Docker: dựng image, nộp right/wrong1..3, chấm bằng tests/test.sh thật.
Dùng: python check.py h-1 h-2 ...   (chỉ tạo và xoá những thứ có tên h4c-*)"""
import json, os, shutil, subprocess, sys, tempfile, time
from pathlib import Path
C = Path(__file__).resolve().parent
ENV = {**os.environ, "MSYS_NO_PATHCONV": "1"}
def sh(*a, ok=True, inp=None, timeout=900):
    r = subprocess.run([str(x) for x in a], capture_output=True, text=True, encoding="utf-8", errors="replace", env=ENV, input=inp, timeout=timeout)
    if ok and r.returncode: raise SystemExit(f"LỖI {a[:6]}\n{r.stdout[-1500:]}\n{r.stderr[-2500:]}")
    return r
def cham(n, tmp):
    log = tmp / "logs"; log.mkdir()
    a = ["docker", "run", "--rm", "--name", f"h4c-{n}-ver", "--memory", "900m", "--network", "none", "-v", f"{tmp / 'app' / 'output'}:/app/output", "-v", f"{tmp / 'app' / 'files'}:/app/files", "-v", f"{log}:/logs/verifier"]
    if (tmp / "out").exists(): a += ["-v", f"{tmp / 'out'}:/out"]
    r = sh(*a, f"h4c-{n}-tests", "bash", "/tests/test.sh", ok=False)
    p = log / "reward.json"
    if not p.exists(): raise SystemExit("không có reward.json\n" + r.stdout[-800:] + r.stderr[-1500:])
    bad = [x for x in r.stdout.splitlines() if "check" in x[:6] and " 1.00 " not in x or "TRƯỢT" in x]
    return json.loads(p.read_text()), bad
REPLAY = r'''
import json,re,sys,urllib.request as q,urllib.parse as u
ck=open("/app/.session").read().strip(); base=sys.argv[1]
def rq(p,d=None):
    r=q.Request(base+p,data=u.urlencode(d).encode() if d else None,headers={"Cookie":ck})
    return q.urlopen(r,timeout=10).read().decode()
for a in json.load(sys.stdin):
    h=rq(a["page"]); k=re.search(r'type="hidden" name="(\w+)" value="(\w+)"',h); f=dict(a["form"]); f[k[1]]=k[2]
    assert "Đã" in rq(a["path"],f)
print("ok")
'''
def main(n):
    t, k = C / "tasks" / n, C / "check" / n
    web = (t / "environment" / "docker-compose.yaml").exists()
    t0 = time.time()
    sh("docker", "build", "-q", "-t", f"h4c-{n}-main", t / "environment"); sh("docker", "build", "-q", "-t", f"h4c-{n}-tests", t / "tests")
    kq = {}
    for v in ["none", "right", "wrong1", "wrong2", "wrong3"]:
        tmp = Path(tempfile.mkdtemp(prefix="h4c-", dir=C / "_tmp")); (tmp / "app").mkdir()
        try:
            if not web:
                sh("docker", "create", "--name", f"h4c-{n}-box", f"h4c-{n}-main")
                if v != "none":
                    for f in (k / v).iterdir():
                        if f.name != "why.txt": sh("docker", "cp", f, f"h4c-{n}-box:/app/output/{f.name}")
                for d in ("output", "files"): sh("docker", "cp", f"h4c-{n}-box:/app/{d}", tmp / "app" / d)
                sh("docker", "rm", "-f", f"h4c-{n}-box")
            else:
                ov = tmp / "ov.yaml"; svc, src = ("desktop", "/home/user/state.json") if n == "h-7" else ("site", "/data/state.json")
                ov.write_text(f"services:\n  main:\n    image: h4c-{n}-main\n    command: [\"sleep\", \"infinity\"]\n    mem_limit: 300m\n  {svc}:\n    mem_limit: {'1000m' if n == 'h-7' else '300m'}\n")
                dc = ["docker", "compose", "-p", f"h4c-{n}", "-f", t / "environment" / "docker-compose.yaml", "-f", ov]
                try:
                    sh(*dc, "up", "-d", "--wait")
                    if v != "none":
                        if n == "h-7":
                            sh("docker", "cp", C / "gen" / "h7_drive.py", f"h4c-{n}-main-1:/tmp/d.py")
                            r = sh("docker", "exec", "-i", f"h4c-{n}-main-1", "python3", "/tmp/d.py", inp=(k / v / "target.json").read_text("utf-8")); print(n, v, r.stdout.strip()[-200:])
                        else:
                            host = {"h-5": "dieuxe.local", "h-6": "lothuoc.local"}[n]
                            sh("docker", "exec", "-i", f"h4c-{n}-main-1", "python3", "-c", REPLAY, f"http://{host}:8080", inp=(k / v / "actions.json").read_text("utf-8"))
                    (tmp / "out").mkdir(); sh("docker", "exec", f"h4c-{n}-{svc}-1", "sh", "-c", f"mkdir -p /out && cp {src} /out/state.json"); sh("docker", "cp", f"h4c-{n}-{svc}-1:/out/state.json", tmp / "out" / "state.json")
                    for d in ("output", "files"): sh("docker", "cp", f"h4c-{n}-main-1:/app/{d}", tmp / "app" / d)
                finally:
                    sh(*dc, "down", "-v", "-t", "1", ok=False)
            rw, bad = cham(n, tmp); kq[v] = rw["reward"]
            print(f"{n} {v:7s} {rw}  trượt: {[b.split()[1] for b in bad][:4] if v not in ('none',) else len(bad)}")
        finally:
            sh("docker", "rm", "-f", f"h4c-{n}-box", ok=False); shutil.rmtree(tmp, ignore_errors=True)
    dat = kq["right"] == 1.0 and all(kq[w] < 1.0 for w in ("wrong1", "wrong2", "wrong3")) and kq["none"] < 0.5
    print(n, "ĐẠT" if dat else "KHÔNG ĐẠT", f"{time.time() - t0:.0f} s")
    sh("docker", "rmi", f"h4c-{n}-main", f"h4c-{n}-tests", ok=False)
    return dat
if __name__ == "__main__":
    sys.exit(0 if all([main(n) for n in sys.argv[1:]]) else 1)
