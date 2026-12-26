"""Tình trạng gateway trong batch: các lời gọi 30 phút gần nhất theo model, không in nội dung."""
import json,pathlib,sys,time,statistics as st,collections
from datetime import datetime,timezone
sys.stdout.reconfigure(encoding="utf-8"); J=pathlib.Path(__file__).resolve().parents[1]/"kit/jobs/v4-20261226"; since=time.time()-60*float(sys.argv[1] if len(sys.argv)>1 else 30); A=collections.defaultdict(list); E=collections.Counter(); w=[]
for f in J.glob("*/agent/usage.jsonl"):
    if f.stat().st_mtime<since: continue
    for l in f.read_text(encoding="utf-8").splitlines():
        r=json.loads(l)
        if datetime.fromisoformat(r["ts"]).timestamp()<since: continue
        k=r["model"].split("/")[-1]
        if r["status"]==200: A[k].append((r.get("ttft") or 0,r.get("sec") or 0)); w.append(r.get("wait") or 0)
        else: E[(k,r["status"],str(r.get("error"))[:50])]+=1
for k,v in A.items(): print(k,len(v),"gọi | chờ chữ đầu trung vị",round(st.median(x[0] for x in v),1),"| trọn câu trung vị",round(st.median(x[1] for x in v),1),"max",round(max(x[1] for x in v)))
print("chờ hạn mức phút: tổng",round(sum(w)),"giây | lỗi",dict(E))
