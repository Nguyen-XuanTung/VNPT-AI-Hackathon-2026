"""python runs/bang4.py [json]   Bảng so B, A+, D, E và từng model lái một mình trên đề mù, từ mọi job t4-*. Lượt bị mạng máy này làm hỏng được đánh dấu và không tính (xem NET).
Một lượt "mạng xấu" khi có từ 3 lỗi kết nối/quá giờ trở lên. W = F + 2S + 4P."""
import collections,json,pathlib,re,statistics as st,sys
sys.stdout.reconfigure(encoding="utf-8"); R=pathlib.Path(__file__).resolve().parent; W={"v-flash":1,"v-swift":2,"v-pro":4}; LOAI=json.loads((R/"v4_dev/loai.json").read_text(encoding="utf-8")) if (R/"v4_dev/loai.json").exists() else {}
C=collections.defaultdict(list)
for f in sorted(R.glob("kit/jobs/t4-*/*__*/result.json")):
    r=json.loads(f.read_text(encoding="utf-8")); m=(r.get("agent_result") or {}).get("metadata") or {}
    if not m: continue
    u=[json.loads(l) for l in (f.parent/"agent/usage.jsonl").read_text(encoding="utf-8").splitlines()]; tk=collections.Counter(); rq=collections.Counter(); w=0; last=None; sw=0; bad=0
    for x in u:
        k=x["model"].rsplit("/",1)[-1]
        if x["status"]==200:
            n=(x["prompt"] or 0)+(x["completion"] or 0); tk[k]+=n; w+=n*W[k]; rq[k]+=1
            if x["role"]=="main": sw+=last is not None and k!=last; last=k
        elif x["status"]!=429: bad+=1
    main=[k for k in rq if any(x["role"]=="main" and x["model"].endswith(k) and x["status"]==200 for x in u)]
    mode=m.get("mode") or "?"; cfg={"a":"A+","b":"B","d":"D","e":"E"}.get(mode,mode)
    if set(main)=={"v-swift"}: cfg="Swift lái"
    if set(main)=={"v-flash"}: cfg="Flash lái"
    C[cfg].append(dict(job=f.parts[-3],de=f.parent.name.split("__")[0],diem=((r.get("verifier_result") or {}).get("rewards") or {}).get("reward"),s=m.get("seconds"),w=w,tok=dict(tk),req=dict(rq),doi=sw,cuu=len(m.get("rescues") or []),loi=bad,r429=sum(x["status"]==429 for x in u),soat=m.get("audit") or "chưa",ket=m.get("outcome"),mang=bad>=3 or f.parts[-3] in LOAI))
if sys.argv[1:]==["json"]: print(json.dumps(C,ensure_ascii=False,indent=1)); sys.exit()
de=sorted({x["de"] for v in C.values() for x in v}); order=[c for c in ("A+","B","D","E","Swift lái","Flash lái") if c in C]
print("| Đề |"+"|".join(order)+"|"); print("|---"*(len(order)+1)+"|")
cell=lambda x: f"{'✔' if x['diem']==1 else '✘ '+format(x['diem'] or 0,'.2f')} {x['s']:.0f}s {x['w']/1000:.0f}k"+(" (mạng hỏng)" if x["mang"] else "")
for d in de: print(f"| {d} |"+"|".join("<br>".join(cell(x) for x in C[c] if x["de"]==d) or "–" for c in order)+"|")
for c in order:
    v=[x for x in C[c] if not x["mang"]]; ok=[x for x in v if x["diem"]==1]
    if not v: continue
    t=collections.Counter(); q=collections.Counter(); [t.update(x["tok"]) or q.update(x["req"]) for x in v]; T=sum(t.values()) or 1
    print(f"{c}: đạt {len(ok)}/{len(v)} | W mỗi đề đạt {sum(x['w'] for x in v)/len(ok)/1000:.0f}k" if ok else f"{c}: đạt 0/{len(v)}","| W trung bình",f"{sum(x['w'] for x in v)/len(v)/1000:.0f}k","| giây trung vị",round(st.median(x["s"] for x in v)),"| token",{k:f"{n/T:.0%}" for k,n in t.items()},"| request",dict(q),"| đổi model",sum(x["doi"] for x in v),"| V Pro cứu",sum(x["cuu"] for x in v))
