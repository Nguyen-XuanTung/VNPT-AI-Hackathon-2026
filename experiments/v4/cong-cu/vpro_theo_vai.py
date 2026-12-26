import json,pathlib,sys,collections as C,datetime as D
sys.stdout.reconfigure(encoding="utf-8")
R=pathlib.Path(sys.argv[1])/"kit/jobs"; W={"v-flash":1,"v-swift":2,"v-pro":4}
def rows(b):
    for f in R.glob(b+"/*/agent/usage.jsonl"):
        for l in f.read_text(encoding="utf-8").splitlines():
            x=json.loads(l); x["task"]=f.parts[-3]; x["m"]=x["model"].rsplit("/",1)[-1]; yield x
for b in ("v3-20261225","v4-20261226"):
    role=C.defaultdict(lambda:[0,0,0]); dom=C.defaultdict(lambda:[set(),0,0]); per=C.Counter(); pr=[]
    for x in rows(b):
        if x["status"]!=200: continue
        k=(x["m"],x["role"]); role[k][0]+=1; role[k][1]+=x["prompt"] or 0; role[k][2]+=x["completion"] or 0
        if x["m"]=="v-pro": d=dom[x["task"][:2]]; d[0].add(x["task"]); d[1]+=(x["prompt"] or 0)+(x["completion"] or 0); d[2]+=1; per[x["task"]]+=(x["prompt"] or 0)+(x["completion"] or 0); 
        if x["m"]=="v-pro" and x["role"]=="main": pr.append(x["prompt"] or 0)
    T=sum(v[1]+v[2] for k,v in role.items() if k[0]=="v-pro")
    print("==",b,"V Pro",f"{T:,}","đề",len(per)); 
    for k,v in sorted(role.items(),key=lambda i:-i[1][1]): print("  ",k,"gọi",v[0],"vào",f"{v[1]:,}","ra",f"{v[2]:,}",f"{(v[1]+v[2])/T:.1%} của Pro" if k[0]=="v-pro" else "")
    for k,v in sorted(dom.items()): print("  ",k,"đề",len(v[0]),"Pro",f"{v[1]:,}","mỗi đề",f"{v[1]//len(v[0]):,}","gọi/đề",round(v[2]/len(v[0]),1))
    s=sorted(per.values(),reverse=True); n=len(s); print("   20% đề nặng nhất chiếm",f"{sum(s[:n//5])/sum(s):.0%}","trung vị",f"{s[n//2]:,}"); pr.sort(); print("   prompt lái trung vị",pr[len(pr)//2],"p90",pr[int(len(pr)*.9)])
day=C.defaultdict(C.Counter)
for f in R.glob("*/*/agent/usage.jsonl"):
    j=f.parts[-4]
    if "nop" in j: continue
    for l in f.read_text(encoding="utf-8",errors="replace").splitlines():
        try: x=json.loads(l); t=D.datetime.fromisoformat(x["ts"]).astimezone(D.timezone(D.timedelta(hours=7)))
        except (ValueError,KeyError): continue
        if x["model"].endswith("v-pro"): day[t.strftime("%d/%m")]["batch "+j if j.startswith(("v1-","v2-","v21-","v3-","v4-")) else j.split("-")[0]]+=(x.get("prompt") or 0)+(x.get("completion") or 0)
for d in sorted(day): print(d,f"{sum(day[d].values()):,}",{k:f"{v:,}" for k,v in day[d].most_common(8)})
