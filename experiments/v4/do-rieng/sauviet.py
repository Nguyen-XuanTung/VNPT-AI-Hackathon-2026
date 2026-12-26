"""Metadata V3: sau lần ghi đầu ra đầu tiên, model còn làm gì và có đổi kết quả không. Chỉ đếm, không in nội dung đề."""
import collections,glob,json,re,sys
sys.stdout.reconfigure(encoding="utf-8")
W=re.compile(r"/app/output[^\n]{0,80}['\"]\s*,\s*['\"][wa]|\.save\(|>\s*/app/output|to_excel|json\.dump\(|write_text|write_docx|\.write\(")
tot=collections.Counter(); T=collections.Counter(); per=[]
for f in glob.glob("kit/jobs/v3-20261225/*__*/agent/trajectory.json"):
    t=json.load(open(f,encoding="utf-8")); main=[s for s in t["steps"] if s["source"]=="agent" and s.get("tool_calls")]
    names=[c["function_name"] for s in main for c in s["tool_calls"]]
    if "gui" in names: continue
    web="use the `web` module" in json.dumps(t["steps"][:12],ensure_ascii=False)
    if web: continue
    first=None; later=0; fin=[]; tok=lambda s:(s.get("metrics") or {}).get("prompt_tokens",0)+(s.get("metrics") or {}).get("completion_tokens",0)
    for i,s in enumerate(main):
        code=" ".join(json.dumps(c["arguments"],ensure_ascii=False) for c in s["tool_calls"] if c["function_name"]!="finish")
        writes=bool(W.search(code.replace('\\"','"'))) and "/app/output" in code or any(c["function_name"]=="edit" for c in s["tool_calls"])
        if first is None and writes: first=i
        elif first is not None and writes: later+=1
        if any(c["function_name"]=="finish" for c in s["tool_calls"]): fin.append(i)
    if first is None: tot["không thấy ghi"]+=1; continue
    after=main[first+1:]; per.append((len(main),first+1,len(after),later,len(fin)))
    T["trước"]+=sum(map(tok,main[:first+1])); T["sau"]+=sum(map(tok,after)); tot["đề"]+=1; tot["có sửa sau"]+=later>0; tot["bước sau"]+=len(after); tot["finish lần 2"]+=len(fin)>1
    if fin: T["giữa ghi và finish 1"]+=sum(map(tok,main[first+1:fin[0]+1])); T["sau finish 1"]+=sum(map(tok,main[fin[0]+1:]))
print(dict(tot)); print(dict(T)); print(sorted(per))
