"""python runs/log_buoc3.py <batch> <thư mục ra>   Log vận hành để chia sẻ: không chép chữ nào của đề, tài liệu, lệnh, suy luận hay bài làm. Mọi chuỗi ghi ra đều lấy từ danh sách cố định bên dưới, trừ mã đề và tên model."""
import json,pathlib,re,sys
from collections import Counter
from datetime import datetime
R=pathlib.Path(__file__).resolve().parent; J=R/"kit/jobs"/sys.argv[1]; O=pathlib.Path(sys.argv[2]); (O/"tung-buoc").mkdir(parents=True,exist_ok=True)
T=lambda s: datetime.fromisoformat(s.replace("Z","+00:00")).timestamp()
TOOLS={"bash","edit","view","read_pages","gui","finish"}; ACTS={"shot","click","key","wait","fill","goto","scroll","select","type","drag","double_click","triple_click"}
ROLE={"main":"model chính","auditor":"người soát","reader":"đọc ảnh","scout":"chọn link"}; WEB=("get","submit","post_json","crawl","details","download","fetch_files")
ERR={"KeyError","ValueError","TypeError","IndexError","AttributeError","NameError","SyntaxError","IndentationError","ModuleNotFoundError","ImportError","FileNotFoundError","PermissionError","RuntimeError","AssertionError","ZeroDivisionError","UnicodeDecodeError","JSONDecodeError","HTTPError","URLError","TimeoutError","OSError","Exception"}
def kind(c):
    n,a=c["function_name"],c.get("arguments") or {}
    if n not in TOOLS: return "công cụ lạ"
    if n=="bash":
        s=str(a.get("command") or ""); w=Counter(m for m in re.findall(r"\bweb\.(\w+)\(",s)+[x for x in re.findall(r"(?<![\w.])(\w+)\(",s) if "from web import" in s] if m in WEB)
        t=[f"web.{k}×{v}" for k,v in w.items()]+[x for x,p in (("python",r"\bpython3?\b"),("xdotool",r"\bxdotool\b"),("curl",r"\bcurl\b")) if re.search(p,s)]
        return f"bash({', '.join(t) or 'lệnh thường'}; {len(s)} ký tự)"
    if n=="gui":
        k=Counter(x.get("type") if isinstance(x,dict) and x.get("type") in ACTS else "khác" for x in a.get("actions") or [] ) if isinstance(a.get("actions"),list) else {}
        return "gui("+", ".join(f"{t}×{v}" if v>1 else t for t,v in k.items())+")"
    if n in("view","read_pages"): return f"{n}({len(a.get('items') or [])} mục)"
    if n=="edit": return f"edit({len(a.get('edits') or [])} chỗ)"
    return n
def flag(s):
    f=[]
    if re.search(r"^\[not run",s,re.M): f.append("KHÔNG CHẠY" + (" (lệnh trước hỏng)" if "may depend on it" in s[:400] else ""))
    if "[finish not considered" in s[:200]: f.append("finish phải chờ")
    if re.search(r"\[TIMEOUT after",s[-400:]): f.append("QUÁ GIỜ")
    if "NOT SENT: " in s: f.append("web chưa gửi, chờ xác nhận")
    m=re.search(r"\[exit code (\d+)\]",s[-400:]); f+= [f"exit {m[1]}"] if m else []
    if "Traceback (most recent call last)" in s:
        e=[x.split(".")[-1] for x in re.findall(r"^([\w.]+(?:Error|Exception))\b",s,re.M)]; f.append("lỗi Python "+(e[-1] if e and e[-1] in ERR else "khác"))
    return f
def system(m):
    for p,o in ((r"finish (\d+): (\d+)s, state (?:[0-9a-f]{8}|unread)/(\d+), audit so far (none|ok|doubts|unclear|failed)","báo xong lần {0}; kết quả soát tới lúc này: {3}"),(r"finish accepted at (\d+)s: (checked|unverified|problems)","chấp nhận bài: {1}"),
                (r"site survey: no choice made","khảo sát web: không chọn được link (lỗi gateway)"),(r"site survey: a choice was (cut off|not one clean)","khảo sát web: câu trả lời chọn link bị cắt hoặc sai dạng, không dùng"),(r"stopped by the gateway","dừng vì gateway")):
        x=re.match(p,m)
        if x: return o.format(*x.groups())
    return None
allreq=[]; n=0
for d in sorted(p for p in J.iterdir() if (p/"result.json").exists()):
    r=json.loads((d/"result.json").read_text(encoding="utf-8")); m=r["agent_result"]["metadata"]; name=re.fullmatch(r"[\w.\-]+",r["task_name"].split("/")[-1])[0]
    U=[json.loads(l) for l in (d/"agent/usage.jsonl").read_text(encoding="utf-8").splitlines()]; S=json.loads((d/"agent/trajectory.json").read_text(encoding="utf-8"))["steps"]
    t0=T(r["agent_execution"]["started_at"]); E=[]
    for u in U:
        q={"task":name,"t":round((datetime.fromisoformat(u["ts"].replace("Z","+00:00")).timestamp() if isinstance(u["ts"],str) else u["ts"])-t0,1),**{k:u.get(k) for k in("role","model","think","attempt","rpm","est","wait","status","sec","finish","prompt","completion","unverified_tokens")}}; allreq.append(q)
        if q["status"]!=200: E.append((q["t"],f"      ! {ROLE.get(q['role'],'?')}: "+("bị 429" if q["status"]==429 else "treo hoặc mất kết nối" if q["status"] is None else f"HTTP {int(q['status'])}")+f" sau {q['sec'] or 0:.0f} giây, lần thử {q['attempt']}"))
    for s in S:
        t=round(T(s["timestamp"])-t0,1)
        if s["source"]=="system":
            x=system(s["message"] if isinstance(s["message"],str) else ""); E+= [(t,"      = "+x)] if x else []
        elif s["source"]=="agent":
            x,k=s.get("extra") or {},s.get("metrics") or {}; fin=x.get("finish_reason"); cut=" | BỊ CẮT" if fin=="length" else ""
            line=f"{ROLE.get(x.get('role'),'?')}: vào {k.get('prompt_tokens') or 0:,} ra {k.get('completion_tokens') or 0:,} token, suy luận {len(s.get('reasoning_content') or ''):,} ký tự{cut}"
            res={o.get("source_call_id"):o["content"] if isinstance(o["content"],str) else json.dumps(o["content"]) for o in (s.get("observation") or {}).get("results") or []}
            for c in s.get("tool_calls") or []:
                o=res.get(c["tool_call_id"]); g=flag(o) if o is not None else ["không có kết quả"]; line+=f"\n                → {kind(c)}"+(f" ⇒ {len(o):,} ký tự" if o is not None else "")+(f"  [{'; '.join(g)}]" if g else "")
            E.append((t,line))
    E.sort(key=lambda e:e[0])
    h=f"{name}\nkết thúc: {m['outcome'] if m['outcome'] in('finished','out_of_time') else 'khác'} | {m['seconds']:.0f} giây | người soát: {(m.get('audit') or 'chưa soát').split(':')[0]} | trạng thái: {m.get('verified') if m.get('verified') in('checked','unverified','problems') else 'chưa ghi'}\nlời gọi được {sum(u['status']==200 for u in U)} | 429 {sum(u['status']==429 for u in U)} | treo, lỗi {sum(u['status'] not in(200,429) for u in U)} | token {sum((u.get('prompt') or 0)+(u.get('completion') or 0) for u in U):,}\n\n"
    (O/"tung-buoc"/f"{name}.log").write_text(h+"\n".join(f"{t:7.1f}s  {x}" for t,x in E)+"\n",encoding="utf-8",newline="\n"); n+=1
(O/"requests.jsonl").write_text("\n".join(json.dumps(q,ensure_ascii=False) for q in allreq)+"\n",encoding="utf-8",newline="\n")
print(n,"đề,",len(allreq),"request")
