"""Chạy ma trận thử nghiệm V4 bằng model thật, mỗi làn (model lái chính) một đề một lúc, làn khác nhau chạy cùng lúc.
python runs/ma4.py <tệp kế hoạch> [mã nguồn harness]      Mỗi dòng kế hoạch: <làn> <job t4-...> <thư mục đề từ gốc repo> <tên đề> [tham số agent, cách nhau dấu cách]
Mã được chụp lại một lần lúc bắt đầu. Job đã có thì bỏ qua, nên chạy lại cùng tệp là làm tiếp. Dừng êm: tạo tệp <kế hoạch>.stop
python runs/ma4.py bang [tiền tố job]                      Bảng kết quả."""
import collections,json,os,re,pathlib,shutil,subprocess,sys,threading,time
sys.stdout.reconfigure(encoding="utf-8"); R=pathlib.Path(__file__).resolve().parent; J=R/"kit/jobs"
W={"v-flash":1,"v-swift":2,"v-pro":4}; KEY={"P":"v-pro","S":"v-swift","F":"v-flash"}
def row(job):
    o=[]
    for d in sorted((J/job).glob("*__*")):
        f=d/"result.json"; r=json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}; m=(r.get("agent_result") or {}).get("metadata") or {}; u=[json.loads(l) for l in (d/"agent/usage.jsonl").open(encoding="utf-8")] if (d/"agent/usage.jsonl").exists() else []
        k=collections.Counter(); c=collections.Counter()
        for x in u:
            n=str(x.get("model")).rsplit("/",1)[-1]; k[n]+=(x.get("prompt") or 0)+(x.get("completion") or 0); c[n]+=x["status"]==200
        o.append(dict(job=job,task=d.name.split("__")[0],diem=((r.get("verifier_result") or {}).get("rewards") or {}).get("reward"),ket=m.get("outcome"),soat=m.get("audit"),giay=m.get("seconds"),buoc=m.get("steps"),tok=dict(k),goi=dict(c),W=sum(W.get(a,4)*b for a,b in k.items()),cuu=m.get("rescues"),n429=sum(x["status"]==429 for x in u),loi=sum(x["status"] not in (200,429) for x in u),mang=m.get("network_attempts"),ngoai=(r.get("exception_info") or {}).get("exception_type")))
    return o
def bang(p):
    for d in sorted(J.glob((p or "t4-")+"*")):
        for x in row(d.name): print(f"{x['job']:<22}{x['diem'] if x['diem'] is None else round(x['diem'],3)!s:<7}{x['ket']!s:<14}soát {x['soat']!s:<8}{x['giay']!s:>6}s bước {x['buoc']!s:<4} W {x['W']/1000:>6.0f}k tok {({a[2:]:round(b/1000) for a,b in x['tok'].items()})} 429 {x['n429']} lỗi {x['loi']} {x['ngoai'] or ''}")
def mang(a=None,b=None):
    """Các mẫu đo mạng của v4_dev/mang.log trong khoảng [a,b] giây trong ngày: (tỷ lệ mẫu xấu, số mẫu); không có khoảng thì xem hai mẫu cuối có tốt không."""
    f=R/"v4_dev/mang.log"; v=[]
    for l in (f.read_text(encoding="utf-8",errors="replace").splitlines() if f.exists() else []):
        g=re.match(r"(\d\d):(\d\d):(\d\d) mất (\d+)%, trễ trung vị (\d+)",l)
        if g: v.append((int(g[1])*3600+int(g[2])*60+int(g[3]),int(g[4])>10 or int(g[5])>=250))
    if a is None: return not any(x for _,x in v[-2:])
    w=[x for t,x in v if a<=t<=b]; return f"{sum(w)}/{len(w)}"
sod=lambda: (lambda t:t.tm_hour*3600+t.tm_min*60+t.tm_sec)(time.localtime())
def main(plan,src):
    P=pathlib.Path(plan); L=collections.defaultdict(list)
    for l in P.read_text(encoding="utf-8").splitlines():
        if l.strip() and l[0]!="#": a=l.split(); L[a[0]].append(a[1:])
    snap=R/"v4_dev/snap"/time.strftime("%d%H%M%S"); shutil.copytree(pathlib.Path(src)/"bengbeng",snap/"bengbeng",ignore=shutil.ignore_patterns("__pycache__")); print("mã",snap,flush=True)
    def lane(k):
        for job,tasks,name,*ak in L[k]:
            if P.with_suffix(P.suffix+".stop").exists(): return
            if (J/job).exists(): continue
            left=int(subprocess.run([sys.executable,str(R/"quota.py"),"raw",KEY[k[0]]],capture_output=True,text=True).stdout)
            if left<500_000: print(k,"dừng: còn",left,flush=True); return
            while not mang() and not P.with_suffix(P.suffix+".stop").exists(): time.sleep(15)
            if P.with_suffix(P.suffix+".stop").exists(): return
            for lan in range(4):                                             # máy bận thì kit báo nhầm "Docker daemon is not running" và chưa tạo job: chờ rồi gọi lại
                t0=sod(); t=time.time(); subprocess.run([r"C:\Program Files\Git\bin\bash.exe",(R/"go4.sh").as_posix(),snap.as_posix(),job,tasks,name],env={**os.environ,"AK":" ".join(ak)},capture_output=True)
                if (J/job).exists(): break
                print(k,job,"chưa chạy được, thử lại sau 30 giây",flush=True); time.sleep(30)
            for x in row(job): print(k,job,x["diem"],x["ket"],x["soat"],x["giay"],"s, W",x["W"],"tok",x["tok"],"429",x["n429"],"lỗi",x["loi"],x["ngoai"] or "",f"cả vòng {time.time()-t:.0f}s, mạng xấu {mang(t0,sod())}",flush=True)
    T=[threading.Thread(target=lane,args=(k,)) for k in L]; [(t.start(),time.sleep(4)) for t in T]; [t.join() for t in T]; print("XONG",flush=True)
if sys.argv[1]=="bang": bang(sys.argv[2] if len(sys.argv)>2 else "")
else: main(sys.argv[1],sys.argv[2] if len(sys.argv)>2 else R/"v4/harness")
