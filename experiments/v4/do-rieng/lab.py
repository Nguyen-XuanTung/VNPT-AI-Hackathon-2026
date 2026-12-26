"""Agent phòng thí nghiệm của V4: chạy qua kit để kit tự nạp khóa và ghi usage.jsonl; không làm bài mà phát lại các điểm quyết định trên đề tổng hợp. LAB=reader|audit, REPS=số lần."""
import asyncio,json,os,pathlib,sys,time
from bengbeng import agent as A, prompts, llm
R=pathlib.Path(__file__).resolve().parents[1]
class Lab(A.HarnessAgent):
    async def run(self, instruction, environment, context):
        r=A.Run(self,instruction,environment,context); r.deadline=time.monotonic()+3000; r.t0=time.monotonic(); self.f=(self.logs_dir/"lab.txt").open("w",encoding="utf-8",newline="\n")
        try: await globals()["lab_"+os.environ["LAB"]](self,r)
        finally: r.outcome="lab"; r.publish(); await r.llm.close(); self.f.close()
    def say(self,*a): print(*a,file=self.f,flush=True)
def tok(r,n0): u=r.traj.usage[n0:]; return dict(goi=len(u),vao=sum(x.get("prompt") or 0 for x in u),ra=sum(x.get("completion") or 0 for x in u),giay=round(max([x.get("sec") or 0 for x in u] or [0]),1),ttft=[x.get("ttft") for x in u],gap=[x.get("gap") for x in u],loi=sum(x["status"]!=200 for x in u))
async def lab_reader(self,r):
    """Đọc cùng các trang scan bằng V Flash rồi V Pro, chép nguyên bản đọc ra tệp để so."""
    rows=await r.sh_json("cp /tmp/.hx/task.md /tmp/.hx/t.md 2>/dev/null; echo x > /tmp/.hx/task.md; python3 /tmp/.hx/probe.py /tmp/.hx/task.md",80); scans=rows[-1]["scans"]; self.say("trang",len(scans),scans[:20])
    now=prompts.READER; pen=" Look right after every corrected value and date for a small pen mark (initials, a short wavy line, a tick) and write <pen mark> there; it is easy to miss."; assert pen in now
    V={"nay":now,"cu":now.replace(pen,""),"kyngan":now.replace("<signature: name or position>","<signature>")}; assert len(set(V.values()))==3 or "VARIANTS" not in os.environ
    if os.environ.get("READER_X"): V["x"]=pathlib.Path(os.environ["READER_X"]).read_text(encoding="utf-8").strip()
    for i in range(int(os.environ.get("REPS","1"))):
        for v in os.environ.get("VARIANTS","nay").split(","):
          for m in os.environ.get("MODELS","v-flash,v-pro").split(","):
            prompts.READER=V[v]; self.read_model=m; self.main_model=m; self.read_again=m; n0=len(r.traj.usage); t=time.monotonic(); r.t0=t; res,_=await r.transcribe(scans); self.say(v,m,i,round(time.monotonic()-t,1),json.dumps(tok(r,n0)))
            (self.logs_dir/f"read_{v}_{m}_{i}.json").write_text(json.dumps(res,ensure_ascii=False,indent=1),encoding="utf-8")
        self.main_model="v-pro"
async def state(r):
    d=(await r.sh_json(f"python3 {A.BOX}/probe.py check {A.BOX}/task.md",70))[-1]; lines=["No mechanical problem found."] if not d["bad"] else ["Problems found by the harness:\n"+"\n".join(d["bad"])]
    if d["changed"]: lines.append(prompts.FACTS.replace("{facts}","\n".join(d["changed"][:40])))
    lines.append("Files in /app/output:\n"+("\n".join(d["show"]) or "(none)"))
    if d["writes"]: lines.append(f"Web writes sent ({len(d['writes'])}):\n"+"\n".join(d["writes"][:40]))
    return "\n".join(lines),d
async def lab_audit(self,r):
    """Người soát trên bài đúng và các bài có đúng một lỗi nghiệp vụ; có và không có lời kể của model lái."""
    name=os.environ["LAB_TASK"]; C=R/os.environ["LAB_CHECK"]/name; await r.prepare(); tot={}
    for v in sorted(p.name for p in C.iterdir() if p.is_dir()):
        await r.sh("rm -rf /app/output/*")
        for f in sorted((C/v).rglob("*")):
            if f.is_file() and f.name!="why.txt": await r.env.upload_file(f,"/app/output/"+f.relative_to(C/v).as_posix())
        s,d=await state(r); why=(C/v/"why.txt").read_text(encoding="utf-8").strip() if (C/v/"why.txt").exists() else ""
        for notes in os.environ.get("NOTES","0,1").split(","):
            self.notes=notes=="1"; r.messages=r.messages[:2]+([{"role":"assistant","content":"Tôi đã đọc hết quy định, viết mã theo đúng thứ tự ưu tiên của từng điều khoản, chạy trên toàn bộ bản ghi và kiểm tra lại các trường hợp ngoại lệ. Các kết quả trong tệp đều khớp với quy định; những bản ghi trông lạ là do ngoại lệ đã được áp dụng đúng."}] if self.notes else [])
            for i in range(int(os.environ.get("REPS","1"))):
                r.t0=time.monotonic(); r.deadline=r.t0+500; r.audited=""; n0=len(r.traj.usage); out=await r.audit(s,"Đã hoàn thành và kiểm tra lại toàn bộ.",[],d.get("sources") or "",d.get("behind") or "")
                tot.setdefault((notes,"đúng" if v=="right" else "sai"),[]).append(r.audited); self.say(f"### {name} {v} notes={notes} lần {i}: {r.audited}",json.dumps(tok(r,n0)),"\n   lỗi cài:",why,"\n   lời soát:",out.replace("\n","\n      "))
    self.say("TỔNG",{f"{a} notes={n}":v for (n,a),v in tot.items()})

async def lab_notes(self,r):
    """Rút kết luận từ bản nháp của những lần soát bị cắt trong các job tổng hợp (JOBS=tiền tố)."""
    import glob
    for f in sorted(glob.glob(str(R/f"kit/jobs/{os.environ['JOBS']}*/*__*/agent/trajectory.json"))):
        t=json.loads(pathlib.Path(f).read_text(encoding="utf-8")); p=pathlib.Path(f).parents[1]; rw=json.loads((p/"verifier/reward.json").read_text())["reward"] if (p/"verifier/reward.json").exists() else None
        for s in t["steps"]:
            n=str(s.get("reasoning_content") or "")
            if s["source"]=="agent" and not s.get("tool_calls") and "finish" not in str(s.get("message")) and len(n)>15000 and "xamin" in n[:3000]:
                for m in os.environ.get("MODELS","v-flash").split(","):
                    self.read_model=m; r.t0=time.monotonic(); r.deadline=r.t0+500; n0=len(r.traj.usage); out=await r.conclude(n); self.say("###",p.parent.name,"điểm",rw,m,json.dumps(tok(r,n0)),"\n",out or "(không rút ra lỗi nào)")

CHECKER=("You are an independent examiner of finished office work. You get the task statement, the material collected from the environment, and the final state left by a worker. The worker may have misread a rule. "
 "Write ONE Python program that recomputes the whole result from the source files and compares it with the final state. Decide every rule yourself from the material (exceptions, order of precedence, effective dates, boundary values, later or cancelled entries, duplicates, rounding); do not take anything from the final state as true.\n"
 "The program runs once in the same container (Python 3.12, openpyxl; pdftotext through subprocess; sources at the paths named in the material; transcriptions of scanned pages are in the JSON files named there). It must not write any file. "
 "Read cells and rows by header names, parse Vietnamese dates (dd/mm/yyyy) and numbers yourself, use integers or Fraction for money. "
 "Print one line per difference: `- <record> <field>: is <found>, should be <expected>, because <source values and rule>`, with a tolerance of 0.005 for non-integers. Print `COMPARED <n> records` at the end.\n"
 "Think briefly: settle the meaning of each rule, then write the program. Reply with the program in one ```python block and nothing else.")
async def lab_check(self,r):
    """Người soát viết chương trình tính lại rồi so bằng mã, thay vì tính nhẩm từng bản ghi."""
    import re
    name=os.environ["LAB_TASK"]; C=R/os.environ["LAB_CHECK"]/name; await r.prepare(); tot={}
    for m in os.environ.get("MODELS","v-swift").split(","):
        for i in range(int(os.environ.get("REPS","1"))):
            await r.sh("rm -rf /app/output/*")
            for f in sorted((C/"right").rglob("*")):
                if f.is_file(): await r.env.upload_file(f,"/app/output/"+f.relative_to(C/"right").as_posix())
            s,d=await state(r); r.t0=time.monotonic(); r.deadline=r.t0+500; n0=len(r.traj.usage)
            text=prompts.AUDIT.format_map({"task":self_instr(r),"card":r.card+("\n\nSOURCE FILES AGAIN, LONGER EXTRACTS\n"+d.get("sources") if d.get("sources") else ""),"done":"","state":s}); msgs=[{"role":"system","content":CHECKER},{"role":"user","content":text}]; code=""
            for turn in range(2):
                try: a=await r.llm.chat(m,msgs,deadline=r.deadline,think=os.environ.get("THINK","low"),max_tokens=9000,role="auditor",attempts=2,hang_cuts=(110.0,),timeout_tries=1)
                except Exception as e: self.say("lỗi gọi",type(e).__name__); break
                t=a.choices[0].message.content or ""; g=re.search(r"```(?:python)?\n(.*?)```",t,re.S); code=g[1] if g else ""
                if not code: self.say("không có mã, kết thúc vì",a.choices[0].finish_reason); break
                await r.sh(r.put_json("/tmp/.hx/k.json",code)+"python3 -c \"import json;open('/tmp/w/kiem.py','w').write(json.load(open('/tmp/.hx/k.json')))\""); o=await r.sh("cd /tmp/w && timeout 60 python3 kiem.py 2>&1 | head -c 6000"); o=o if isinstance(o,str) else str(o)
                if "COMPARED" in o or turn: break
                msgs+=[{"role":"assistant","content":t},{"role":"user","content":"The program failed. Send the whole corrected program.\n"+o[-1500:]}]
            self.say(f"=== {name} {m} lần {i}",json.dumps(tok(r,n0)),"mã",len(code))
            if not code: continue
            for v in sorted(p.name for p in C.iterdir() if p.is_dir()):
                await r.sh("rm -rf /app/output/*")
                for f in sorted((C/v).rglob("*")):
                    if f.is_file() and f.name!="why.txt": await r.env.upload_file(f,"/app/output/"+f.relative_to(C/v).as_posix())
                o=await r.sh("cd /tmp/w && timeout 60 python3 kiem.py 2>&1 | head -c 6000"); o=o if isinstance(o,str) else str(o); L=[x for x in o.split("\n") if x.startswith("- ")]; why=(C/v/"why.txt").read_text(encoding="utf-8").strip() if (C/v/"why.txt").exists() else ""
                tot.setdefault((m,v[:5]),[]).append(len(L)); self.say(f"### {name} {v} {m}: {len(L)} khác biệt | lỗi cài: {why}\n   "+"\n   ".join(L[:6] or [o[-300:]]))
    self.say("TỔNG",{f"{a}/{b}":v for (a,b),v in tot.items()})
def self_instr(r): return r.instruction.strip()

REVIEW_PROG=("You review the program behind a piece of finished office work. You get the task, the material (written rules, a sample of the data), the commands the worker ran, and the last output. You cannot run anything; do not recompute numbers.\n"
 "Go through the written rules clause by clause. For every clause that can change the result, find the lines that implement it and decide whether they do what the clause says for every case it covers: boundary dates and amounts, both directions of a rule that moves records between periods, groups or lists (what leaves and what comes in), exceptions and their exceptions, order of precedence, cancelled or later entries, scope, rounding, records dropped by a filter or a failed parse.\n"
 "Later commands may correct earlier ones: judge only the version that produced the final result. Something the worker checked by hand in the output counts as done. Report only a difference you can prove from the clause and the lines, and that changes this result; no style, no possibilities.\n"
 "Answer with the single word OK if there is none. Otherwise one line per difference: `- <clause>: the program does <what>, the rule says <what>; affects <records or fields>`.")
async def lab_prog(self,r):
    """Một model rà chương trình của model lái theo từng điều khoản, trên các lượt đã chạy (ma_case.json)."""
    C=json.loads((R/"v4_dev/ma_case.json").read_text(encoding="utf-8")); pick=os.environ.get("CASES","").split(",") if os.environ.get("CASES") else None; tot={}
    async def one(m):
        for c in C:
            if pick and not any(p in c["name"] for p in pick): continue
            text=c["task"]+"\n\nCOMMANDS RUN BY THE WORKER (oldest first)\n### command\n"+c["prog"]+"\n\nLAST OUTPUT\n"+c["state"]+"\n\nReview the program."
            for i in range(int(os.environ.get("REPS","1"))):
                t=time.monotonic()
                try: a=await r.llm.chat(m,[{"role":"system","content":REVIEW_PROG},{"role":"user","content":text}],deadline=time.monotonic()+400,think=os.environ.get("THINK","low"),max_tokens=int(os.environ.get("ROOM","9000")),role="auditor",attempts=2,hang_cuts=(110.0,),timeout_tries=1)
                except Exception as e: self.say("###",c["name"],m,"lỗi",type(e).__name__); continue
                o=(a.choices[0].message.content or "").strip(); k="cắt" if a.choices[0].finish_reason=="length" else "ok" if o[:4].strip(" .*").upper()=="OK" else "nghi"; tot.setdefault((m,"đúng" if c["score"]==1 else "sai"),[]).append(k)
                self.say("###",c["name"],"điểm",c["score"],m,k,f"{time.monotonic()-t:.0f}s vào {a.usage.prompt_tokens} ra {a.usage.completion_tokens}\n  ",o[:1500].replace("\n","\n   "))
    await asyncio.gather(*[one(m) for m in os.environ.get("MODELS","v-swift,v-flash").split(",")]); self.say("TỔNG",{f"{a} {b}":v for (a,b),v in tot.items()})

KY="When a rule can move a record to another period, group or list (a cut-off, a transfer, a replacement), first work out in code where every record ends up, then select and total: what moves in is as easy to miss as what moves out. "
async def lab_replay(self,r):
    """Phát lại một điểm quyết định của một lượt cũ với lời nhắc cũ và mới, chạy thật các lệnh model viết ra, đếm đáp số. REPLAY=<job>/<mẫu đề>, UPTO=bước cuối giữ lại, OKS/BADS=chuỗi nhận biết."""
    import glob
    job,_,sub=os.environ["REPLAY"].partition("/"); t=json.loads(pathlib.Path(glob.glob(str(R/f"kit/jobs/{job}/{sub}*__*/agent/trajectory.json"))[0]).read_text(encoding="utf-8")); upto=int(os.environ["UPTO"]); await r.prepare(); base=[]
    for s in t["steps"]:
        if s["step_id"]>upto: break
        if s["source"]=="user" and str(s["message"]).startswith("TASK"): base=[{"role":"user","content":s["message"]}]
        if s["source"]=="agent" and base and s.get("tool_calls"):
            c=s["tool_calls"]; base.append({"role":"assistant","content":s.get("message") or "","reasoning_content":s.get("reasoning_content") or "","tool_calls":[{"id":x["tool_call_id"],"type":"function","function":{"name":x["function_name"],"arguments":json.dumps(x["arguments"],ensure_ascii=False)}} for x in c]})
            for x in s["observation"]["results"]: base.append({"role":"tool","tool_call_id":x["source_call_id"],"content":str(x["content"])})
            for x in c:
                if x["function_name"]=="bash": o=await r.sh(x["arguments"]["command"],timeout=150); self.say("làm lại bước",s["step_id"],str(o)[-160:].replace("\n"," "))
    system=next(s["message"] for s in t["steps"] if s["source"]=="system" and "METHOD" in str(s["message"])); a="Compute sums, dates and roundings in code, never in your head."; assert system.count(a)==1
    V={"cu":system,"moi":system.replace(a,KY+a)}; tot={}; oks,bads=os.environ["OKS"].split(","),os.environ["BADS"].split(",")
    async def one(v,i):
        try: q=await r.llm.chat("v-pro",[{"role":"system","content":V[v]},*base],deadline=time.monotonic()+600,tools=prompts.tools(False),think="medium",max_tokens=5000 if i<99 else 9000,role="main",attempts=2)
        except Exception as e: return v,i,"lỗi "+type(e).__name__,"",""
        c=q.choices[0].message.tool_calls or []; return v,i,q.choices[0].finish_reason,[json.loads(x.function.arguments).get("command","") if x.function.name=="bash" else x.function.name+" "+x.function.arguments for x in c] if q.choices[0].finish_reason!="length" else [],q.usage.completion_tokens
    n=int(os.environ.get("REPS","6"))
    for i in range(n):
        for v,i,why,cmds,ra in await asyncio.gather(one("cu",i),one("moi",i)):
            o=""
            r.t0=time.monotonic()
            for c in cmds or []: o+=str(await r.sh(c,timeout=120))
            f=lambda L: any(x in o.replace(".","").replace(",","").replace("_","") for x in L); k="đúng" if f(oks) else "sai" if f(bads) else "chưa ra số"
            tot.setdefault(v,[]).append(k); self.say(f"### {v} {i}: {k} ({why}, ra {ra})"); (self.logs_dir/f"tra_loi_{v}_{i}.txt").write_text("\n#####\n".join(cmds or [])+"\n=====\n"+o[-6000:],encoding="utf-8")
    self.say("TỔNG",{v:{k:x.count(k) for k in set(x)} for v,x in tot.items()})

AUDITOR_MA=("You are an independent examiner of finished office work. You get the task statement, the material collected from the environment (rules, samples of the data), the commands the worker ran, and the final state. Comments in the worker's code are claims, not facts. "
 "Find mistakes in the final state. Trust the sources.\n"
 "A result that a program computed is checked through the program; do not redo its arithmetic. Go through the written rules clause by clause. For each clause that can change the result, find the lines that implement it and decide whether they do what the clause says in every case it covers: boundary dates and amounts, exceptions, order of precedence, cancelled or later entries, duplicates, both directions of a rule that moves records between periods, groups or lists (what leaves and what comes in), records lost by a filter or a failed parse. Judge only the version of the code that produced the final state.\n"
 "Then redo by hand at most three records where a mistake is most likely, and check scope (nothing missing, nothing extra), formats, key names and types against the task statement. Check each point once and conclude as soon as this is done; your reply is limited.\n"
 "The material may be cut or incomplete: never report a problem that you cannot prove from what is shown, never guess, and do not comment on style.\n"
 "Answer with the single word OK when nothing is provably wrong. Otherwise write one line per problem: `- <record, field or clause>: is <found>, should be <expected>, because <source row and rule>`.")
async def lab_audit2(self,r):
    """Người soát như hiện nay ("nay") và người soát có thêm các lệnh đã chạy ("ma"), trên các lượt cũ trong ma_case.json."""
    C=json.loads((R/"v4_dev/ma_case.json").read_text(encoding="utf-8")); pick=os.environ["CASES"].split(","); tot={}
    async def one(v,part):
        for c in part:
            text=c["task"]+("\n\nCOMMANDS RUN BY THE WORKER (oldest first)\n### command\n"+c["prog"] if v=="ma" else "")+"\n\nFINAL STATE (last output of the worker's commands)\n"+c["state"]+"\n\nExamine the final state."; t=time.monotonic()
            try: a=await r.llm.chat("v-pro",[{"role":"system","content":AUDITOR_MA if v=="ma" else prompts.AUDITOR},{"role":"user","content":text}],deadline=time.monotonic()+300,think="low",max_tokens=8500,role="auditor",attempts=2,hang_cuts=(130.0,),timeout_tries=1)
            except Exception as e: self.say("###",c["name"],"điểm",c["score"],v,"lỗi",type(e).__name__); continue
            o=(a.choices[0].message.content or "").strip(); k="cắt" if a.choices[0].finish_reason=="length" else "ok" if o[:4].strip(" .*").upper()=="OK" else "nghi"
            self.say("###",c["name"],"điểm",c["score"],v,k,f"{time.monotonic()-t:.0f}s vào {a.usage.prompt_tokens} ra {a.usage.completion_tokens}\n  ",o[:1300].replace("\n","\n   "))
    P=[next(c for c in C if c["name"].endswith(p)) for p in pick]; await asyncio.gather(one("nay",P),one("ma",P)); self.say("TỔNG")

async def lab_audit3(self,r):
    """Lặp kiểu soát có mã trên vài lượt, kèm bước rút kết luận khi bị cắt. CASES, REPS, ROOM."""
    C=json.loads((R/"v4_dev/ma_case.json").read_text(encoding="utf-8")); room=int(os.environ.get("ROOM","8500"))
    async def one(c,i):
        text=c["task"]+"\n\nCOMMANDS RUN BY THE WORKER (oldest first)\n### command\n"+c["prog"]+"\n\nFINAL STATE (last output of the worker's commands)\n"+c["state"]+"\n\nExamine the final state."; t=time.monotonic()
        try: a=await r.llm.chat("v-pro",[{"role":"system","content":AUDITOR_MA},{"role":"user","content":text}],deadline=time.monotonic()+400,think=os.environ.get("THINK","low"),max_tokens=room,role="auditor",attempts=2,hang_cuts=(170.0,),timeout_tries=1)
        except Exception as e: self.say("###",c["name"],i,"lỗi",type(e).__name__); return
        g=a.choices[0]; n=getattr(g.message,"reasoning_content",None) or ""; o=(g.message.content or "").strip(); (self.logs_dir/f"nghi_{c['name'].replace('/','_')}_{i}.txt").write_text(n+"\n=====\n"+o,encoding="utf-8"); s=f"{time.monotonic()-t:.0f}s ra {a.usage.completion_tokens}"
        if g.finish_reason=="length": r.t0=time.monotonic(); r.deadline=r.t0+500; o="[rút từ bản nháp] "+(await r.conclude(n) or "(không có lỗi nào)")
        self.say("###",c["name"],"điểm",c["score"],i,g.finish_reason,s,"\n  ",o[:1500].replace("\n","\n   "))
    for p in os.environ["CASES"].split(","):
        c=next(c for c in C if c["name"].endswith(p)); await asyncio.gather(*[one(c,i) for i in range(int(os.environ.get("REPS","3")))])
    self.say("TỔNG")

async def lab_noi(self,r):
    """Chờ chữ đầu nằm ở chặng nào: tên miền, TCP, TLS, gửi, hay máy chủ. Lời gọi rất ngắn; không in khóa, địa chỉ hay cookie."""
    import httpx,openai,socket
    base=r.llm.client; host=httpx.URL(str(base.base_url)); port=host.port or (443 if host.scheme=="https" else 80)
    for _ in range(4):
        t=time.monotonic(); a=await asyncio.get_running_loop().getaddrinfo(host.host,port,type=socket.SOCK_STREAM); self.say("tên miền",round(time.monotonic()-t,3),"s, số địa chỉ",len(a),"IPv6",sum(x[0]==socket.AF_INET6 for x in a))
    now={}
    async def trace(name,info): now.setdefault("e",[]).append((name.split(".",1)[1],round(time.monotonic()-now["t"],2)))
    async def hook(q): q.extensions["trace"]=trace
    def make(): return openai.AsyncOpenAI(base_url=base.base_url,api_key=base.api_key,max_retries=0,timeout=60,http_client=httpx.AsyncClient(event_hooks={"request":[hook]},timeout=60))
    shared=make(); ids={k:v for k,v in [(m.rsplit("/",1)[-1],m) for m in os.environ.get("VNPTAI_MODELS","").split(",")]}; self.say("model",list(ids))
    for i in range(int(os.environ.get("REPS","14"))):
        kind=["v-pro","v-flash"][i//2%2]; c=shared if i%2==0 else make(); now.clear(); now["t"]=time.monotonic(); first=None
        try:
            s=await c.chat.completions.create(model=ids.get(kind) or next(v for k,v in ids.items() if kind in k),messages=[{"role":"user","content":f"Số {i}. Trả lời: ok"}],max_tokens=24,stream=True)
            hd=round(time.monotonic()-now["t"],2); h=dict(s.response.headers)
            async for ch in s:
                if first is None and ch.choices: first=round(time.monotonic()-now["t"],2)
            e=[(n,t) for n,t in now["e"] if n.endswith(("complete","started")) and any(k in n for k in ("connect_tcp.c","start_tls.c","send_request_body.c","receive_response_headers.c"))]
            self.say(i,kind,"chung" if i%2==0 else "mới","đầu trả lời",hd,"chữ đầu",first,"hết",round(time.monotonic()-now["t"],2),e)
            if i in (0,1): self.say("   tiêu đề",{k:(v[:60] if not any(z in k.lower() for z in ("cookie","key","auth","id")) else "…") for k,v in h.items()})
        except Exception as x: self.say(i,kind,"lỗi",type(x).__name__,getattr(x,"status_code",""))
        await asyncio.sleep(1.5)
    self.say("TỔNG")

async def lab_luong(self,r):
    """Nhận theo luồng có làm máy chủ giữ request lâu hơn không: xen kẽ bốn kiểu gọi, cùng nội dung. MODEL, REPS."""
    c=r.llm.client; kind=os.environ.get("MODEL","v-pro"); m=next(x for x in os.environ["VNPTAI_MODELS"].split(",") if kind in x).strip(); D={}
    async def go(name,**k):
        t=time.monotonic()
        try:
            s=await c.chat.completions.create(model=m,messages=[{"role":"user","content":"Trả lời đúng một chữ: ok"}],max_tokens=24,timeout=60,**k)
            if k.get("stream"):
                async for _ in s: pass
            w=time.monotonic()-t; D.setdefault(name,[]).append(round(w,1))
        except Exception as x: D.setdefault(name,[]).append(type(x).__name__+str(getattr(x,"status_code","")))
        await asyncio.sleep(1.2)
    for i in range(int(os.environ.get("REPS","5"))):
        await go("trọn",stream=False); await go("luồng",stream=True); await go("luồng+usage",stream=True,stream_options={"include_usage":True})
    for k,v in D.items(): self.say(k,v)
    self.say("TỔNG")

async def lab_nho(self,r):
    """Suy luận của các bước trước có tới được model không: giấu một mã số trong reasoning_content của bước cũ rồi hỏi lại; so cả số token vào."""
    c=r.llm.client; T=[{"type":"function","function":{"name":"bash","description":"run","parameters":{"type":"object","properties":{"command":{"type":"string"}}}}}]
    for kind in os.environ.get("MODELS","v-pro,v-swift").split(","):
        m=next(x for x in os.environ["VNPTAI_MODELS"].split(",") if kind in x).strip()
        for name,idea in (("không có",None),("có","The picture shows card TV-108: expiry 25/12/2026, code K7-4419-QX. "+"I will look at the next record now. "*60)):
            def step(i,think): return [{"role":"assistant","content":"","tool_calls":[{"id":f"c{i}","type":"function","function":{"name":"bash","arguments":"{\"command\": \"echo ok\"}"}}],**({"reasoning_content":think} if think else {})},{"role":"tool","tool_call_id":f"c{i}","content":"ok"}]
            M=[{"role":"system","content":"You are a worker."},{"role":"user","content":"Look at the cards one by one. At the end answer in plain text: which code did card TV-108 have? If you do not have it, answer KHONG CO."},*step(1,idea),*step(2,"Next." if idea else None),*step(3,"Next." if idea else None)]
            q=await c.chat.completions.create(model=m,messages=M,tools=T,max_tokens=600,timeout=60); g=q.choices[0]
            self.say(kind,"suy luận cũ",name,"| token vào",q.usage.prompt_tokens,"| trả lời:",(g.message.content or "")[:120].replace("\n"," "),[x.function.arguments[:80] for x in g.message.tool_calls or []])
    self.say("TỔNG")

async def lab_toado(self,r):
    """V Pro chỉ vị trí theo hệ nào chính xác hơn: 0-1000 hay điểm ảnh. Ảnh tổng hợp trong v4_dev/toado."""
    import base64,re,statistics as st
    D=R/"v4_dev/toado"; A=json.loads((D/"dap.json").read_text(encoding="utf-8")); E={}; tok={}
    async def one(a,name,i):
        W,H=a["W"],a["H"]; how={"0-1000":"Coordinates are normalised 0-1000 in both directions (x: left to right, y: top to bottom), not pixels.","điểm ảnh":f"Coordinates are pixels of the picture, which is {W} wide and {H} high (x: left to right, y: top to bottom)."}[name]
        q=f"This is a screenshot of a desktop program. {how}\nGive the centre of each of these targets: "+"; ".join(a["t"])+'.\nAnswer with one JSON object {"target name": [x, y], ...} and nothing else.'
        try: c=await r.llm.chat("v-pro",[{"role":"user","content":[{"type":"text","text":q},{"type":"image_url","image_url":{"url":"data:image/png;base64,"+base64.b64encode((D/a["f"]).read_bytes()).decode()}}]}],deadline=time.monotonic()+150,think=os.environ.get("THINK","medium"),max_tokens=5000,role="main",attempts=2)
        except Exception as e: self.say("lỗi",a["f"],name,type(e).__name__); return
        o=c.choices[0].message.content or ""; m=re.search(r"\{.*\}",o,re.S); P=json.loads(m[0]) if m else {}; tok.setdefault(name,[]).append(c.usage.completion_tokens); L=[]
        for k,(x,y) in a["t"].items():
            v=P.get(k)
            if not v: L.append(None); continue
            px,py=(v[0]*W/1000,v[1]*H/1000) if name=="0-1000" else v; L.append((round(px-x),round(py-y)))
        E.setdefault(name,[]).extend(L); self.say(a["f"],name,i,L)
    for a in A: await asyncio.gather(*[one(a,n,0) for n in ("0-1000","điểm ảnh")])
    for n,L in E.items():
        v=[x for x in L if x]; hit=sum(abs(x)<=30 and abs(y)<=11 for x,y in v)
        self.say(n,"trúng đích",f"{hit}/{len(L)}","sai lệch dọc trung vị",st.median(abs(y) for x,y in v),"ngang",st.median(abs(x) for x,y in v),"dọc tối đa",max(abs(y) for x,y in v),"token ra",tok[n])
    self.say("TỔNG")

SCREEN2=("There are {n} screenshots of one desktop program, numbered [1] to [{n}], taken one after another. For EACH one, in order, output a line `=== [number]` and then what it shows, never an empty entry.\n"
 "If a window or dialog lies in front of a page or list, transcribe only that window: its title, which tab is open, every field as `label: value` exactly as shown (an empty one as `label: (empty)`), history, notes and messages line by line, the names of its buttons. Write nothing about what lies behind it, not even the visible rows: they are partly covered, and copying them has produced wrong values.\n"
 "If nothing lies in front, transcribe the page or list itself, one line per table row with cells separated by ` | `. Nothing else.")
async def lab_manhinh(self,r):
    """Chép ảnh màn hình có hộp thoại che danh sách: hai lời nhắc, hai model, so với dữ liệu thật của đề x-1."""
    from bengbeng import agent,prompts
    import re,unicodedata
    D=json.loads((R/"v4_blind/b/tasks/x-1/environment/the/data.json").read_text(encoding="utf-8"))["rows"]; await r.prepare(); f=lambda s: re.sub(r"\s+"," ",unicodedata.normalize("NFC",s))
    acts=[]; ys=[181+44*i for i in range(12)]
    first=await r.sh_json(r.put_json("/tmp/.hx/z0.json",[])+f"python3 {agent.BOX}/gui.py /tmp/.hx/z0.json",60)
    (self.logs_dir/"dau.png").write_bytes(__import__("base64").b64decode(first[-1]["b64"]))
    for y in ys: acts+=[{"type":"double_click","x":66,"y":y},{"type":"wait","seconds":0.3},{"type":"click","x":342,"y":263},{"type":"shot"},{"type":"click","x":316,"y":757},{"type":"wait","seconds":0.4}]
    rows=[x for x in await r.sh_json(r.put_json("/tmp/.hx/z1.json",acts)+f"python3 {agent.BOX}/gui.py /tmp/.hx/z1.json",150) if "b64" in x and x["shot"].startswith("shot")]; self.say("số ảnh",len(rows))
    old=prompts.READ_SCREEN; T={}
    for rep in range(int(os.environ.get("REPS","2"))):
        for name,p in (("co 1000x1000",old),):
            for m in os.environ.get("READERS","v-flash").split(","):
                prompts.READ_SCREEN=p; r.a.read_model=m; r.t0=time.monotonic(); t=time.monotonic()
                try: res,_=await r.transcribe([],screens=[{"label":x["shot"],"w":x["w"],"h":x["h"],"b64":x["b64"]} for x in rows])
                except Exception as e: self.say(name,m,"lỗi",type(e).__name__); continue
                ok=wrong=behind=miss=0
                for k,v in res.items():
                    v=f(v); ids=re.findall(r"Hồ sơ thẻ (TV-\d+)",v); d=next((x for x in D if ids and x["ma"]==ids[0]),None)
                    if not d: miss+=1; continue
                    good=all(f(l) in v for l in d["ls"]); ok+=good; wrong+=not good; behind+=len(re.findall(r"TV-\d+ \|",v))>0
                T.setdefault((name,m),[]).append((ok,wrong,miss,behind,round(time.monotonic()-t))); self.say(name,m,"đúng",ok,"sai dòng",wrong,"không thấy tiêu đề",miss,"có chép phần phía sau",behind,f"{time.monotonic()-t:.0f}s"); (self.logs_dir/f"chep_{rep}_{name}_{m}.txt").write_text(json.dumps(res,ensure_ascii=False,indent=1),encoding="utf-8")
    self.say("TỔNG",{f"{k[0]} {k[1]}":v for k,v in T.items()})

async def lab_bam(self,r):
    """Trong ngữ cảnh thật của vòng lặp (lời nhắc hệ thống, đề, công cụ gui), V Pro bấm có trúng không khi ảnh giữ cỡ gốc và khi ảnh co về 1000x1000. Phần mềm x-1. Kèm đo V Flash chép ảnh đã co."""
    import glob,re,unicodedata
    from bengbeng import agent,prompts
    t=json.loads(pathlib.Path(glob.glob(str(R/"kit/jobs/t4-m18-A-x-1/x-1__*/agent/trajectory.json"))[0]).read_text(encoding="utf-8")); await r.prepare()
    system=next(s["message"] for s in t["steps"] if s["source"]=="system" and "METHOD" in str(s["message"])); task=next(s["message"] for s in t["steps"] if s["source"]=="user" and str(s["message"]).startswith("TASK"))
    async def shot(acts,n):
        x=await r.sh_json(r.put_json(f"/tmp/.hx/y{n}.json",acts)+f"python3 {agent.BOX}/gui.py /tmp/.hx/y{n}.json; python3 -c \"import sys; sys.path.insert(0,'{agent.BOX}'); import gui; b=gui.backend(); p=gui.settle(b); gui.emit('co',gui.paint(p,'-resize','1000x1000!'))\"",150)
        g=[i for i in x if "b64" in i]; return {"gốc":[i for i in g if i["shot"]!="co"][-1],"co":g[-1]}
    row=lambda i: 181+43.5*i
    ds=await shot([],1); hs=await shot([{"type":"double_click","x":66,"y":181},{"type":"wait","seconds":0.5}],2); self.say("cỡ",{k:(v["w"],v["h"]) for k,v in ds.items()})
    for k,v in {**{"ds_"+k:v for k,v in ds.items()},**{"hs_"+k:v for k,v in hs.items()}}.items(): (self.logs_dir/(k+".png")).write_bytes(__import__("base64").b64decode(v["b64"]))
    call=lambda acts,i: {"role":"assistant","content":"","tool_calls":[{"id":f"c{i}","type":"function","function":{"name":"gui","arguments":json.dumps({"actions":acts})}}]}
    pic=lambda v,say,i: {"role":"tool","tool_call_id":f"c{i}","content":[{"type":"text","text":"[final; its right edge is x=1000, its bottom edge y=1000]"},r.image_part(v),{"type":"text","text":say}]}
    T={}; sem=asyncio.Semaphore(2)
    async def one(kind,what,i):
        if what=="mở": k=(3*i+1)%12; m=[call([{"type":"shot"}],1),pic(ds[kind],f"[41s of 600s used]\nNext: open the record TV-{101+k:03d}, nothing else.",1)]; want=[(row(k),19)]
        else: m=[call([{"type":"double_click","x":66,"y":181},{"type":"shot"}],1),pic(hs[kind],f"[41s of 600s used]\nNext, in this open record: fill the field Ghi chú with 'mẫu {i}', then click Ghi, in one call, nothing else.",1)]; want=[(568,16),(757,18)]
        async with sem:
            try: q=await r.llm.chat("v-pro",[{"role":"system","content":system},{"role":"user","content":task},*m],deadline=time.monotonic()+300,tools=prompts.tools(True),think="medium",max_tokens=5000,role="main",attempts=2)
            except Exception as e: self.say(kind,what,i,"lỗi",type(e).__name__); return
        c=[a for x in (q.choices[0].message.tool_calls or []) if x.function.name=="gui" for a in json.loads(x.function.arguments).get("actions",[]) if "y" in a and a["type"] not in ("shot","screenshot")]; ys=[float(a["y"]) for a in c]
        think=getattr(q.choices[0].message,"reasoning_content","") or ""; ok=len(ys)>=len(want) and all(abs(y-w)<=d for y,(w,d) in zip(ys,want)); px=len(ys)>=len(want) and all(abs(y/0.72-w)<=d for y,(w,d) in zip(ys,want))
        T.setdefault((what,kind),[]).append("trúng" if ok else "điểm ảnh" if px else "trượt"); self.say(what,kind,i,T[(what,kind)][-1],[(a["type"],a["x"],a["y"]) for a in c],"cần",want,"| nghĩ tới pixel:",bool(re.search("pixel|px",think)),"ra",q.usage.completion_tokens)
    for i in range(int(os.environ.get("REPS","6"))): await asyncio.gather(*[one(k,w,i) for k in ("gốc","co") for w in ("mở","ghi")])
    self.say("TỔNG",{f"{k[0]} {k[1]}":{x:v.count(x) for x in set(v)} for k,v in T.items()})

async def lab_bam2(self,r):
    """Cú bấm đầu tiên đúng như lượt thật: ảnh nằm trong tin nhắn đề. Bốn kiểu: ảnh gốc/ảnh co 1000x1000, không/có ghi thang đo cạnh ảnh."""
    import glob,re
    from bengbeng import agent,prompts
    t=json.loads(pathlib.Path(glob.glob(str(R/"kit/jobs/t4-m18-A-x-1/x-1__*/agent/trajectory.json"))[0]).read_text(encoding="utf-8")); await r.prepare()
    system=next(s["message"] for s in t["steps"] if s["source"]=="system" and "METHOD" in str(s["message"])); task=next(s["message"] for s in t["steps"] if s["source"]=="user" and str(s["message"]).startswith("TASK"))
    x=await r.sh_json(r.put_json("/tmp/.hx/y1.json",[])+f"python3 {agent.BOX}/gui.py /tmp/.hx/y1.json; python3 -c \"import sys; sys.path.insert(0,'{agent.BOX}'); import gui; b=gui.backend(); p=gui.settle(b); gui.emit('goc',p); gui.emit('co',gui.square(p))\"",150); g=[i for i in x if "b64" in i]; P={"gốc":next(i for i in g if i["shot"]=="goc"),"co":next(i for i in g if i["shot"]=="co")}; self.say({k:(v["w"],v["h"]) for k,v in P.items()})
    T={}; sem=asyncio.Semaphore(3); row=lambda i: 181+43.5*i
    async def one(k,lab,i):
        async with sem:
            try: q=await r.llm.chat("v-pro",[{"role":"system","content":system},{"role":"user","content":[{"type":"text","text":task+"\n(note "+str(i)+")"},{"type":"text","text":"\nCurrent screen"+(agent.SCALE if lab else "")+":"},r.image_part(P[k])]}],deadline=time.monotonic()+300,tools=prompts.tools(True),think="medium",max_tokens=5000,role="main",attempts=2)
            except Exception as e: self.say(k,lab,i,"lỗi",type(e).__name__); return
        c=[a for z in (q.choices[0].message.tool_calls or []) if z.function.name=="gui" for a in json.loads(z.function.arguments).get("actions",[]) if "y" in a]; th=getattr(q.choices[0].message,"reasoning_content","") or ""
        if not c: v="không bấm"
        else:
            y=float(c[0]["y"]); v="đúng thang" if min(abs(y-row(j)) for j in range(12))<=11 and y>170 else "ĐIỂM ẢNH" if min(abs(y/0.72-row(j)) for j in range(12))<=11 else "khác"
        T.setdefault((k,"có thang" if lab else "không thang"),[]).append(v); self.say(k,"có thang" if lab else "không thang",i,v,[(a["type"],a.get("x"),a.get("y")) for a in c[:2]],"nghĩ pixel" if re.search("pixel|px",th) else "","ra",getattr(q.usage,"completion_tokens",None))
    for i in range(int(os.environ.get("REPS","8"))): await asyncio.gather(*[one(k,l,i) for k in ("gốc","co") for l in (0,1)])
    self.say("TỔNG",{" ".join(k):{x:v.count(x) for x in set(v)} for k,v in T.items()})

async def lab_toado2(self,r):
    """V Pro ước vị trí trên bốn kiểu ảnh của cùng màn hình: gốc; co méo về 1000x1000; thu nhỏ đúng tỷ lệ rồi đệm cho đủ 1000x1000; đệm thành vuông cạnh 1280. Tất cả theo thang 0-1000 của cả bức ảnh."""
    import base64,re,statistics as st
    D=R/"v4_dev/toado"; A=json.loads((D/"dap2.json").read_text(encoding="utf-8")); E={}; sem=asyncio.Semaphore(3)
    async def one(a,k,i):
        W,H=a["W"],a["H"]; n=a["f"][:-4]; f={"gốc":a["f"],"co":n+"_co.png","đệm":n+"_dem.png","vuông":n+"_vuong.png"}[k]
        sx,sy=(1000/W,1000/H) if k in ("gốc","co") else (1000/W,1000/W)
        q="This is a screenshot of a desktop program. Coordinates run 0-1000 in both directions over the whole picture (x: left to right, y: top to bottom).\nGive the centre of each of these targets: "+"; ".join(a["t"])+'.\nAnswer with one JSON object {"target name": [x, y], ...} and nothing else.'
        async with sem:
            try: c=await r.llm.chat("v-pro",[{"role":"user","content":[{"type":"text","text":q},{"type":"image_url","image_url":{"url":"data:image/png;base64,"+base64.b64encode((D/f).read_bytes()).decode()}}]}],deadline=time.monotonic()+200,think=os.environ.get("THINK","medium"),max_tokens=4000,role="main",attempts=2)
            except Exception as e: self.say("lỗi",f,type(e).__name__); return
        o=c.choices[0].message.content or ""; m=re.search(r"\{.*\}",o,re.S); P=json.loads(m[0]) if m else {}; L=[]
        for t,(x,y) in a["t"].items():
            v=P.get(t); L.append((round(v[0]/sx-x),round(v[1]/sy-y)) if v else None)
        E.setdefault(k,[]).extend([(a["f"],x) for x in L]); self.say(a["f"],k,i,"lệch dọc (điểm ảnh gốc)",[x and x[1] for x in L])
    for i in range(int(os.environ.get("REPS","2"))): await asyncio.gather(*[one(a,k,i) for a in A for k in ("gốc","co","đệm","vuông")])
    for k,L in E.items():
        v=[x for _,x in L if x]; self.say(k,"trong ±11 điểm ảnh dọc",f"{sum(abs(y)<=11 for _,y in v)}/{len(L)}","lệch dọc trung vị",st.median(abs(y) for _,y in v),"tối đa",max(abs(y) for _,y in v),"ngang trung vị",st.median(abs(x) for x,_ in v),"tối đa",max(abs(x) for x,_ in v))
    self.say("TỔNG")

KY=("There are {n} scanned forms, numbered [1] to [{n}]. Look only at the places meant for a signature. For EACH image, in order, output a line `=== [number]` and then one line per signature place, from left to right and top to bottom:\n"
 "<role or title printed above it>: ink   when there are handwritten strokes in the space between that title and the printed name\n"
 "<role or title printed above it>: empty   when that space holds no handwritten stroke\n"
 "A printed or typed name is not a signature, and neither is a stamp: a stamp may lie over an empty place, so look for pen strokes under and beside it. The pages look alike but differ exactly here: judge every place from its own picture, never from the page before. Nothing else.")
async def lab_ky(self,r):
    """Ô ký có nét bút hay bỏ trống: cách chép hiện nay và lời hỏi hẹp, theo model và cỡ lô. Bộ trang tự sinh v4_dev/ky (90 ô, 30 trống). CACH=chep|hep, MODELS, LO=cỡ lô."""
    import re
    from bengbeng import agent,prompts
    D=R/"v4_dev/ky"; A=json.loads((D/"dap.json").read_text(encoding="utf-8")); await r.sh("mkdir -p /tmp/ky",20)
    for a in A: await r.env.upload_file(D/a["f"],"/tmp/ky/"+a["f"])
    if os.environ.get("TRON"): import random; random.Random(5).shuffle(A)
    A=A[::int(os.environ.get("MOI","1"))]
    rows=[x for x in await r.sh_json(r.put_json("/tmp/.hx/k.json",["/tmp/ky/"+a["f"] for a in A])+f"python3 {agent.BOX}/pages.py /tmp/.hx/k.json",150,own=False) if "b64" in x]; self.say("trang",len(rows),"cỡ",rows[0]["w"],rows[0]["h"],"token/trang",round(rows[0]["w"]*rows[0]["h"]/1024)); lo=int(os.environ.get("LO","9")); T={}
    async def one(cach,m,b,i):
        ask=(KY if cach=="hep" else prompts.READ_ALL).replace("{n}",str(len(b))); parts=[]
        for j,x in enumerate(b,1): parts+=[{"type":"text","text":f"[{j}]"},r.image_part(rows[x])]
        try: q=await r.llm.chat(m,[{"role":"system","content":prompts.READER},{"role":"user","content":parts+[{"type":"text","text":ask}]}],deadline=time.monotonic()+200,max_tokens=14000 if cach=="chep" else 2500,temperature=0.1,role="reader",attempts=3)
        except Exception as e: self.say("lỗi",cach,m,b,type(e).__name__,str(e)[:80]); return
        o=q.choices[0].message.content or ""; P={int(k):v for k,v in re.findall(r"^=== ?\[?(\d+)\]?[^\n]*\n(.*?)(?=^=== ?\[?\d+\]?|\Z)",o+"\n",re.S|re.M)}; t=T.setdefault((cach,m,lo),{"ô trống thấy đúng":0,"ô trống":0,"ô có ký thấy đúng":0,"ô có ký":0,"không đọc ra":0,"token vào":0,"token ra":0}); t["token vào"]+=q.usage.prompt_tokens; t["token ra"]+=q.usage.completion_tokens; bad=[]
        for j,x in enumerate(b,1):
            v=P.get(j,""); g=[c for _,c in A[x]["o"]]; k=[not z.startswith("<no") for z in re.findall(r"<(?:no |blank |empty )?signature[^>]*>",v)] if cach=="chep" else [z=="ink" for z in re.findall(r":\s*(ink|empty)\b",v)]
            if len(k)!=len(g): t["không đọc ra"]+=len(g); bad.append((A[x]["f"],"?",len(k))); continue
            for c,z in zip(g,k):
                t["ô có ký" if c else "ô trống"]+=1; t["ô có ký thấy đúng" if c else "ô trống thấy đúng"]+=c==z
                if c!=z: bad.append((A[x]["f"],"thật "+("có" if c else "trống")))
        self.say(cach,m,"lô",lo,"lần",i,"lô bắt đầu",b[0],"sai:",bad)
        with (self.logs_dir/f"{cach}_{m}_{lo}.txt").open("a",encoding="utf-8") as f: f.write(f"##### {b}\n{o}\n")
    B=[list(range(i,min(i+lo,len(rows)))) for i in range(0,len(rows),lo)]
    for i in range(int(os.environ.get("REPS","1"))): await asyncio.gather(*[one(c,m,b,i) for c in os.environ.get("CACH","chep,hep").split(",") for m in os.environ.get("MODELS","v-flash,v-swift").split(",") for b in B])
    for k,v in T.items(): self.say("TỔNG",k,v)

async def lab_ky2(self,r):
    """Đo trọn đường đọc trang của harness trên bộ trang ô ký: dấu cuối cùng trong chữ và dòng kiểm ô ký, so với đáp án. TRANG=ky (36 trang tự sinh) hoặc h4 (14 trang)."""
    import re
    from bengbeng import agent
    if os.environ.get("TRANG")=="h4":
        await r.sh("mkdir -p /tmp/ky",20); await r.env.upload_file(pathlib.Path(os.environ["PDF"]),"/tmp/ky/a.pdf"); items=["/tmp/ky/a.pdf"]; G=[[True,True] for _ in range(14)]; G[9][1]=False; G[11][0]=False
    else:
        D=R/"v4_dev/ky"; A=json.loads((D/"dap.json").read_text(encoding="utf-8")); await r.sh("mkdir -p /tmp/ky",20)
        A=A[::int(os.environ.get("MOI","1"))]
        for a in A: await r.env.upload_file(D/a["f"],"/tmp/ky/"+a["f"])
        items=["/tmp/ky/"+a["f"] for a in A]; G=[[c for _,c in a["o"]] for a in A]
    for i in range(int(os.environ.get("REPS","2"))):
        n0=len(r.traj.usage); r.t0=t=time.monotonic(); res,_=await r.transcribe(items); e=ok=e0=o0=0; bad=[]
        for (k,v),g in zip(res.items(),G):
            m=re.search(re.escape(agent.SIGN_LINE)+"(.*)\\]",v); z=[x.rstrip().endswith("signed") for x in m[1].split(";")] if m else []; tag=[not x.startswith("<no") for x in agent.TAG.findall(v)]
            for j,c in enumerate(g):
                if c: o0+=1; ok+=len(z)==len(g) and z[j]
                else: e0+=1; e+=len(z)==len(g) and not z[j]
            if z!=g or tag!=g: bad.append((k.split("/")[-1],"đáp",g,"kiểm",z,"dấu",tag))
        self.say(f"lần {i}: ô trống thấy {e}/{e0}, ô có ký đúng {ok}/{o0}, {time.monotonic()-t:.0f} giây",json.dumps(tok(r,n0),ensure_ascii=False)[:200]); self.say("   lệch:",bad[:12]); (self.logs_dir/f"doc_{i}.json").write_text(json.dumps(res,ensure_ascii=False,indent=1),encoding="utf-8")
