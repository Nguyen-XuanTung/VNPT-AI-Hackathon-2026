"""python cho.py <số lượt cần xong> <nhật ký> [giây tối đa]   Chờ đủ số lượt có kết quả rồi in; kèm thời gian gateway giữ request ở 40 lời gọi gần nhất."""
import sys,time,re,json,glob,pathlib,statistics as st
sys.stdout.reconfigure(encoding="utf-8"); D=pathlib.Path(__file__).resolve().parent; need,log,lim=int(sys.argv[1]),D/sys.argv[2],float(sys.argv[3]) if len(sys.argv)>3 else 570; t=time.time()
def rows(): return [l for l in (log.read_text(encoding="utf-8",errors="replace").splitlines() if log.exists() else []) if re.match(r"P .* W ",l)]
while len(rows())<need and time.time()-t<lim and not (log.exists() and "HET" in log.read_text(encoding="utf-8",errors="replace")): time.sleep(5)
print(time.strftime("%H:%M:%S")); [print(r[:210]) for r in rows()[-4:]]
f=sorted(glob.glob(str(D.parent/"kit/jobs/*/*__*/agent/usage.jsonl")),key=lambda p:pathlib.Path(p).stat().st_mtime)[-4:]
v=sorted([r for p in f for r in map(json.loads,open(p,encoding="utf-8"))],key=lambda r:r["ts"])[-40:]; w=[r["ttft"] for r in v if r.get("ttft") and r["status"]==200]
if w: print("gateway giữ request, trung vị",round(st.median(w),1),"giây | từ 9 giây:",f"{sum(x>=9 for x in w)/len(w):.0%}","| hỏng",sum(r["status"]!=200 for r in v),"/",len(v))
