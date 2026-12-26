"""Metadata V3: đầu ra bị cắt giữa và số lần model phải mở lại tệp o<N>.txt ở bước sau. Chỉ đếm."""
import collections,glob,json,re,sys
sys.stdout.reconfigure(encoding="utf-8")
C=collections.Counter(); size=[]; cost=0
for f in glob.glob("kit/jobs/v3-20261225/*__*/agent/trajectory.json"):
    t=json.load(open(f,encoding="utf-8")); m=[s for s in t["steps"] if s["source"]=="agent" and s.get("tool_calls")]
    prev=set()
    for s in m:
        code=" ".join(json.dumps(c["arguments"],ensure_ascii=False) for c in s["tool_calls"]); back=set(re.findall(r"/tmp/w/o(\d+)\.txt|\bo(\d+)\.txt",code)); back={a or b for a,b in back}
        C["bước"]+=1
        if back & prev: C["bước mở lại đầu ra vừa bị cắt"]+=1; only=len(s["tool_calls"])==1; C["  chỉ để mở lại"]+=only; cost+=((s.get("metrics") or {}).get("prompt_tokens",0)) if only else 0
        prev=set()
        for o in (s.get("observation") or {}).get("results",[]):
            x=str(o.get("content")); k=re.search(r"\.\.\.\[(\d+) chars cut; full output in /tmp/w/o(\d+)\.txt",x)
            if k: C["kết quả bị cắt"]+=1; size.append(int(k[1])); prev.add(k[2])
size.sort(); print(dict(C)); print("phần bị cắt (ký tự) p25/p50/p75/p90",[size[int(len(size)*q)] for q in (.25,.5,.75,.9)],"token của các bước chỉ để mở lại",cost)
