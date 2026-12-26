"""Sổ token của V4, tính từ 0, chủ dự án gỡ trần 30 triệu tối 25/12/2026, chỉ còn hạn mức ngày của BTC (xem quota.py), gồm mọi thử nghiệm, gửi lại, phần chưa rõ và batch chính thức: cộng usage.jsonl của mọi job V4 (l4-*, t4-*, v4-*), nhớ cả lượt đã bị Harbor xóa để chạy lại, và dừng batch trước khi chạm trần.
python runs/sup4.py left [raw]      số token còn lại
python runs/sup4.py models [tiền tố] token theo model, chi phí có trọng số 1:2:4
python runs/sup4.py poll            ghi sổ mỗi 4 giây cho tới khi bị tắt (chạy kèm các job thử)
python runs/sup4.py watch <batch>   theo dõi batch; dừng giữa hai đề khi còn dưới SOFT, dừng ngay khi còn dưới HARD. Chỉ tắt cây tiến trình track2 của đúng batch này; chạy tiếp bằng batch4.sh resume."""
import json,os,pathlib,subprocess,sys,time
sys.stdout.reconfigure(encoding="utf-8")
R=pathlib.Path(__file__).resolve().parent; J=pathlib.Path(os.environ.get("SUP_JOBS") or R/"kit/jobs"); MEM=pathlib.Path(os.environ.get("SUP_MEM") or R/"sup4.json"); CAP,SOFT,HARD,FLY=int(os.environ.get("SUP_CAP") or 400_000_000),int(os.environ.get("SUP_SOFT") or 650_000),200_000,60_000
def load():
    for f in (MEM,MEM.with_suffix(".bak")):
        try: return json.loads(f.read_text())
        except (OSError,ValueError): pass
    if MEM.exists(): sys.exit("sổ token hỏng cả bản chính lẫn bản sao; không đoán, dừng lại")
    return {}
def save(m):
    t=MEM.with_suffix(f".{os.getpid()}.tmp"); t.write_text(json.dumps(m))
    if MEM.exists(): MEM.with_suffix(".bak").write_bytes(MEM.read_bytes())
    for i in range(8):
        try: t.replace(MEM); return
        except PermissionError: time.sleep(.05*(i+1))
def scan(extra=None):
    """{tệp usage: [xác nhận, chưa rõ, số dòng]}; tệp đã mất vẫn giữ số lần thấy cuối. `extra`: dòng ghi thêm tay (request đang bay lúc bị tắt)."""
    mem=load(); mem.update(extra or {})
    for p in ("l4-*","t4-*","v4-*"):
        for f in J.glob(p+"/*/agent/usage.jsonl"):
            k=f.relative_to(J).as_posix(); s=u=n=0
            try: lines=f.read_text(encoding="utf-8").splitlines()
            except OSError: continue
            for l in lines:
                try: r=json.loads(l)
                except ValueError: continue
                s+=(r.get("prompt") or 0)+(r.get("completion") or 0); u+=r.get("unverified_tokens") or 0; n+=1
            if n>=mem.get(k,[0,0,0])[2]: mem[k]=[s,u,n]
    save(mem); return mem
def used(m=None,pre=""):
    m=m if m is not None else scan(); v=[x for k,x in m.items() if k.startswith(pre)]; return sum(x[0] for x in v),sum(x[1] for x in v)
def models(pre=""):
    """Token theo model từ các tệp còn trên đĩa: {model: [lời gọi, vào, ra, chưa rõ, 429, lỗi khác]}."""
    out={}
    for p in ("l4-*","t4-*","v4-*"):
        for f in J.glob(p+"/*/agent/usage.jsonl"):
            if not f.relative_to(J).as_posix().startswith(pre): continue
            for l in f.read_text(encoding="utf-8").splitlines():
                try: r=json.loads(l)
                except ValueError: continue
                x=out.setdefault(str(r.get("model")).rsplit("/",1)[-1],[0]*6); ok=r.get("status")==200
                x[0]+=ok; x[1]+=r.get("prompt") or 0; x[2]+=r.get("completion") or 0; x[3]+=r.get("unverified_tokens") or 0; x[4]+=r.get("status")==429; x[5]+=not ok and r.get("status")!=429
    return out
def roots(name):
    q="Get-CimInstance Win32_Process -Filter \"Name='track2.exe'\" | Where-Object { $_.CommandLine -like '*batch*%s*' } | ForEach-Object { $_.ProcessId }"%name
    return [int(x) for x in subprocess.run(["powershell","-NoProfile","-Command",q],capture_output=True,text=True).stdout.split()]
def stop(name):
    for p in roots(name): subprocess.run(["taskkill","/F","/T","/PID",str(p)],capture_output=True)
    scan({f"{name}/đang bay {time.time():.0f}":[0,FLY,1]})
def day():
    """V Pro còn lại trong ngày theo hạn mức BTC (quota.py)."""
    try: return int(subprocess.run([sys.executable,str(R/"quota.py"),"raw","v-pro"],capture_output=True,text=True).stdout)
    except ValueError: return 10**9
def watch(name):
    job=J/name; count=lambda: len(list(job.glob("*/result.json"))); done,t,say,miss,pro=count(),0.0,0.0,0,day()
    print("tiến trình",roots(name),"| xong",done,"| còn",f"{CAP-sum(used()):,}",flush=True)
    while True:
        time.sleep(3); l,n=CAP-sum(used()),count()
        if time.time()-say>900: say=time.time(); a,b=used(pre=name); print(time.strftime("%H:%M"),"xong",n,"| batch xác nhận",f"{a:,}","chưa rõ",f"{b:,}","| còn chung",f"{l:,}","| V Pro còn trong ngày",f"{pro:,}",flush=True)
        if time.time()-t>60:
            t=time.time(); pro=day(); miss=0 if roots(name) else miss+1
            if miss>1: print("batch không còn chạy",n,flush=True); return
        if l<HARD or n>done and (l<SOFT or pro<900_000): stop(name); print(f"ĐÃ DỪNG: xong {n}, còn {l:,}, V Pro trong ngày {pro:,}; chờ 00:00 rồi batch4.sh resume",flush=True); return
        done=n
if __name__=="__main__":
    if sys.argv[1]=="left":
        a,b=used(); print(f"xác nhận {a:,} | chưa rõ {b:,} | còn {CAP-a-b:,}") if sys.argv[2:]!=["raw"] else print(CAP-a-b)
    elif sys.argv[1]=="models":
        m=models(*sys.argv[2:3]); w=0
        for k,x in sorted(m.items()): f=4 if "pro" in k else 2 if "swift" in k else 1; w+=f*(x[1]+x[2]); print(k,"| gọi",x[0],"| vào",f"{x[1]:,}","ra",f"{x[2]:,}","| chưa rõ",f"{x[3]:,}","| 429",x[4],"lỗi",x[5])
        print("có trọng số",f"{w:,}")
    elif sys.argv[1]=="poll":
        while True:
            try: scan()
            except PermissionError: pass                # hai tiến trình cùng ghi sổ: lần sau ghi lại
            time.sleep(4)
    else: watch(sys.argv[2])
