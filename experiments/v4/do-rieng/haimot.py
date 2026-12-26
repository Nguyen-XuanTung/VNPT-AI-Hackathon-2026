"""Chờ chữ đầu chia hai nhóm: điều gì quyết định? Chỉ đọc usage.jsonl của các lượt cũ."""
import json,glob,sys,collections,statistics as st,datetime as dt
R=sys.argv[1]; X=[]
for f in glob.glob(R+"/kit/jobs/*/*__*/agent/usage.jsonl"):
    p=None
    for l in open(f,encoding="utf-8"):
        try: r=json.loads(l)
        except ValueError: continue
        if not r.get("ts") or not isinstance(r["ts"],str): continue
        t=dt.datetime.fromisoformat(r["ts"]).timestamp()
        if r.get("status")==200 and r.get("ttft"):
            X.append(dict(m=r["model"].split("/")[-1],ttft=r["ttft"],p=r.get("prompt") or 0,c=r.get("completion") or 0,role=r["role"],think=r.get("think"),since=(t-p) if p else None,sec=t%60,s10=t%10,fin=r.get("finish"),hour=dt.datetime.fromtimestamp(t).hour,chunks=r.get("chunks"),job=f.replace("\\","/").split("/jobs/")[1].split("/")[0]))
        p=t+(r.get("sec") or 0)
print("số lời gọi",len(X))
for m in ("v-pro","v-swift","v-flash"):
    v=[x["ttft"] for x in X if x["m"]==m]; h=collections.Counter(min(20,int(a)) for a in v); n=len(v) or 1
    print(m,n," ".join(f"{k}:{h[k]/n:.0%}" for k in sorted(h)))
P=[x for x in X if x["m"]=="v-pro"]; slow=lambda L: f"{sum(9<=x['ttft']<16 for x in L)/len(L):.0%} chậm trên {len(L)}" if L else "-"
def cut(name,key,edges):
    print(name," | ".join(f"<{b}: {slow([x for x in P if x[key] is not None and a<=x[key]<b])}" for a,b in zip([-1]+edges,edges+[1e9])))
cut("giây từ lời gọi trước",'since',[0.5,1,2,3,5,8,12,20,40]); cut("token vào",'p',[2000,5000,8000,11000,14000,18000,25000]); cut("giây trong phút",'sec',[10,20,30,40,50]); cut("giây mod 10",'s10',[2,4,6,8]); cut("token ra",'c',[100,300,600,1000,2000,4000])
for k in ("role","think","fin","hour"): print(k,{a:slow([x for x in P if x[k]==a]) for a in sorted({x[k] for x in P},key=str)})
print("--- theo giờ, V Pro main: phân bố ttft");
for h in sorted({x["hour"] for x in P},key=lambda a:(a<12,a)):
    v=[x["ttft"] for x in P if x["hour"]==h]; print(h,len(v),"tứ phân vị",[round(q,1) for q in st.quantiles(v,n=4)] if len(v)>3 else v,"min",min(v))
B=collections.defaultdict(list)
for x in P: B[x["job"]].append(9<=x["ttft"]<16)
a=collections.Counter()
for v in B.values():
    for p,q in zip(v,v[1:]): a[(p,q)]+=1
print("chậm sau chậm",round(a[(1,1)]/max(1,a[(1,1)]+a[(1,0)]),2),"chậm sau nhanh",round(a[(0,1)]/max(1,a[(0,1)]+a[(0,0)]),2))
