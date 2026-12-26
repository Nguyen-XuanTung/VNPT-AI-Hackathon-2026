"""Thời gian tới chữ đầu tiên phụ thuộc vào gì: python ttft.py   (chỉ đọc usage.jsonl)"""
import json,glob,sys,collections,datetime as dt,statistics as st
sys.stdout.reconfigure(encoding="utf-8"); R=[]
for f in glob.glob("kit/jobs/t4-m[4567]-*/*/agent/usage.jsonl"):
    p=None
    for l in open(f,encoding="utf-8"):
        r=json.loads(l); t=dt.datetime.fromisoformat(r["ts"]).timestamp(); k=r["model"].split("/")[-1]
        if r["status"]==200 and r.get("ttft"): R.append(dict(k=k,t=t,ttft=r["ttft"],p=r["prompt"] or 0,c=r["completion"] or 0,gap=t-p[0] if p else None,prev=p[1] if p else None,mu=r.get("minute") or 0,role=r["role"],think=r["think"],s=t%60,job=f))
        p=(t+(r["sec"] or 0),k)
def hist(v,w=2): c=collections.Counter(int(x//w)*w for x in v); return " ".join(f"{a}:{c[a]}" for a in sorted(c))
for k in ("v-flash","v-swift","v-pro"):
    v=[r["ttft"] for r in R if r["k"]==k]; print(k,len(v),"trung vị",round(st.median(v),1),"| phân bố (giây:số lần)",hist(v))
P=[r for r in R if r["k"]=="v-pro"]
def cut(name,key,bins):
    print("theo",name)
    for a,b in zip(bins,bins[1:]):
        v=[r["ttft"] for r in P if r[key] is not None and a<=r[key]<b]
        if len(v)>4: print(f"   {a}-{b}: n {len(v)}, trung vị {st.median(v):.1f}, tỷ lệ trên 9 giây {sum(x>9 for x in v)/len(v):.0%}, dưới 5 giây {sum(x<5 for x in v)/len(v):.0%}")
cut("số token vào","p",[0,3000,8000,11000,14000,18000,25000,60000]); cut("nghỉ kể từ lời gọi trước (giây)","gap",[0,.5,1,2,4,5,6,8,12,20,60,600]); cut("token đã dùng trong phút","mu",[0,1,8000,15000,25000,35000,53000]); cut("giây trong phút","s",[0,10,20,30,40,50,60])
