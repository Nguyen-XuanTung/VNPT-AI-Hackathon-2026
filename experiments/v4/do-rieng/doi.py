"""python doi.py <số đề cần xong> [giây chờ tối đa]   Chờ batch V4 tới mốc rồi in số liệu tổng hợp, không in tên đề hay nội dung bài."""
import json,pathlib,sys,time,statistics as st,collections
sys.stdout.reconfigure(encoding="utf-8"); R=pathlib.Path(__file__).resolve().parents[1]; J=R/"kit/jobs/v4-20261226"; W={"v-flash":1,"v-swift":2,"v-pro":4}
n=int(sys.argv[1]); end=time.time()+float(sys.argv[2] if len(sys.argv)>2 else 280); F=lambda:[f for f in J.glob("*/result.json")]
while len(F())<n and time.time()<end: time.sleep(5)
out,exc,sec,wt,pro,x429,err,aud=collections.Counter(),collections.Counter(),[],[],0,0,0,collections.Counter()
for f in sorted(F(),key=lambda p:p.stat().st_mtime):
    d=json.loads(f.read_text(encoding="utf-8")); m=(d.get("agent_result") or {}).get("metadata") or {}; out[(m.get("outcome") or "?").split(":")[0]]+=1; exc[(d.get("exception_info") or {}).get("exception_type") or "không"]+=1; sec.append(m.get("seconds") or 0); aud[(m.get("audit") or "chưa soát")]+=1; w=0
    for l in (f.parent/"agent/usage.jsonl").read_text(encoding="utf-8").splitlines():
        r=json.loads(l); k=str(r["model"]).split("/")[-1]; q=(r.get("prompt") or 0)+(r.get("completion") or 0)
        if r["status"]==200: w+=q*W[k]; pro+=q*(k=="v-pro")
        elif r["status"]==429: x429+=1
        else: err+=1
    wt.append(w)
print(time.strftime("%H:%M"),"xong",len(sec),"| kết thúc",dict(out),"| ngoại lệ",dict(exc),"| giây trung vị",round(st.median(sec)) if sec else 0,"tb",round(st.mean(sec)) if sec else 0,"max",round(max(sec or [0])),"| W tb",f"{st.mean(wt)/1000:.0f}k" if wt else 0,"| V Pro",f"{pro/1e6:.2f}M","| 429",x429,"lỗi",err,"| soát",dict(aud))
print("8 lượt gần nhất (giây):",[round(s) for s in sec[-8:]])
