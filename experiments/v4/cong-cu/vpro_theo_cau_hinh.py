import json,subprocess,sys,pathlib,collections as C,statistics as st
sys.stdout.reconfigure(encoding="utf-8"); R=pathlib.Path(sys.argv[1])
d=json.loads(subprocess.run([sys.executable,str(R/"bang4.py"),"json"],capture_output=True,text=True,encoding="utf-8").stdout)
for c,v in d.items():
    g=[x for x in v if not x["mang"]]; print(c,"lượt",len(v),"tốt",len(g),"đạt",sum(x["diem"]==1 for x in g),"Pro/đề",round(sum(x["tok"].get("v-pro",0) for x in g)/max(1,len(g))),"Swift/đề",round(sum(x["tok"].get("v-swift",0) for x in g)/max(1,len(g))),"Flash/đề",round(sum(x["tok"].get("v-flash",0) for x in g)/max(1,len(g))))
G=lambda c,t:[x for x in d.get(c,[]) if not x["mang"] and x["de"]==t]; m=lambda L:sum(L)/len(L)
for c in ("B","D","E","Swift lái","Flash lái"):
    T=sorted({x["de"] for x in d.get(c,[]) if G(c,x["de"]) and G("A+",x["de"])})
    if not T: continue
    f=lambda cc,k:m([m([k(x) for x in G(cc,t)]) for t in T]); P=lambda x:x["tok"].get("v-pro",0); ok=lambda x:x["diem"]==1
    print(f"{c} so A+ trên {len(T)} đề: đạt {f(c,ok):.0%}/{f('A+',ok):.0%} | Pro mỗi đề {f(c,P):,.0f}/{f('A+',P):,.0f} ({f(c,P)/f('A+',P)-1:+.0%}) | Swift {f(c,lambda x:x['tok'].get('v-swift',0)):,.0f} | số lượt {sum(len(G(c,t)) for t in T)}/{sum(len(G('A+',t)) for t in T)}")
    if c=="D":
        for t in T: print("   ",t,[(x["diem"],P(x)) for x in G("D",t)],"A+",[(x["diem"],P(x)) for x in G("A+",t)])
# phần cố định gửi lại
for b in ("v3-20261225","v4-20261226"):
    base=tot=calls=out=0; first=[]; steps=[]
    for f in (R/"kit/jobs"/b).glob("*/agent/usage.jsonl"):
        p=[(x["prompt"] or 0,x["completion"] or 0) for x in map(json.loads,f.read_text(encoding="utf-8").splitlines()) if x["status"]==200 and x["role"]=="main" and x["model"].endswith("v-pro")]
        if not p or not (f.parent.parent/"result.json").exists(): continue
        q=[a for a,_ in p]; first.append(q[0]); steps.append(len(q)); base+=q[0]*0+min(q)*len(q); tot+=sum(q); calls+=len(q); out+=sum(o for _,o in p)
    print(b,"lời gọi lái/đề",round(calls/len(first),1),"| prompt đầu trung vị",st.median(first),"| phần tối thiểu lặp lại chiếm",f"{base/tot:.0%}","của đầu vào lái | ra mỗi lời gọi",round(out/calls))
