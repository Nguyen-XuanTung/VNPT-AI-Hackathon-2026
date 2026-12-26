import json,pathlib,sys,collections as C
sys.stdout.reconfigure(encoding="utf-8"); R=pathlib.Path(sys.argv[1])/"kit/jobs"
def tasks(b):
    o={}
    for f in sorted((R/b).glob("*/result.json")):
        r=json.loads(f.read_text(encoding="utf-8")); u=[x for x in map(json.loads,(f.parent/"agent/usage.jsonl").read_text(encoding="utf-8").splitlines()) if x["status"]==200 and x["model"].endswith("v-pro")]
        t=lambda x:(x["prompt"] or 0)+(x["completion"] or 0)
        o[r["task_name"][4:]]=dict(main=[t(x) for x in u if x["role"]=="main"],oth={k:sum(t(x) for x in u if x["role"]==k) for k in ("auditor","scout","reader")},m=((r.get("agent_result") or {}).get("metadata") or {}))
    return o
v4,v3=tasks("v4-20261226"),tasks("v3-20261225"); S=lambda d:sum(sum(x["main"])+sum(x["oth"].values()) for x in d.values())
c=[k for k in v4]; r=S(v4)/S({k:v3[k] for k in c}); left={k:v for k,v in v3.items() if k not in v4}; est=S(v4)+S(left)*r
print("V4 73 đề",f"{S(v4):,}","tỷ lệ so V3",round(r,3),"| còn lại (xác nhận)",f"{S(left)*r:,.0f}","| ước 100 đề",f"{est:,.0f}")
for k in (1,2,3,4,6):
    a=sum(sum(x["main"][:k]) for x in v4.values()); au=sum(x["oth"]["auditor"]+x["oth"]["scout"] for x in v4.values())
    b=sum(sum(x["main"][:k]) for x in v3.values()); bu=sum(x["oth"]["auditor"]+x["oth"]["scout"] for x in v3.values())
    print(f"Pro lái {k} bước đầu + soát + chọn link: 73 đề V4 {(a+au)/1e6:.2f} tr | cả 100 đề theo nhật ký V3 {(b+bu)/1e6:.2f} tr | bỏ soát {b/1e6:.2f} tr")
P=sorted(((sum(x["main"])+sum(x["oth"].values()),k) for k,x in v4.items())); T=sum(p for p,_ in P)
for lim in (50_000,100_000,150_000,200_000,300_000): s=[p for p,_ in P if p<=lim]; print("đề dưới",lim,":",len(s),"đề, chiếm",f"{sum(s)/T:.0%}")
print("10 đề nặng nhất:",[(k,round(p/1000)) for p,k in P[::-1][:10]],f"{sum(p for p,_ in P[::-1][:10])/T:.0%}")
print("nếu mỗi đề bị chặn trần Pro:",{lim:f"{(sum(min(p,lim) for p,_ in P))/1e6:.1f} tr/73" for lim in (100_000,150_000,200_000)})
print("mode/meta keys",sorted(next(iter(v4.values()))["m"]))
