"""python runs/nop4.py <job nop4-...> <thư mục đề từ gốc repo> [mẫu tên]   Chạy trọn vòng kit, Harbor, Docker, harness V4 với model giả (0 token): thử lối tắt ở đề màn hình, thử luồng, thử ghi tệp. Không cần khóa."""
import json,os,pathlib,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent; H=pathlib.Path(os.environ.get("H") or R/"v4/harness"); sys.path[:0]=[str(H)]
from tests.gateway import Gateway,error,reply,sse
job,src,pat=sys.argv[1],sys.argv[2],sys.argv[3:4]
S=lambda *c:sse(reply("",[("bash",{"command":x}) for x in c]))
def answer(b):
    if "examiner" in str(b["messages"][0]["content"]): return sse(reply("OK"))
    if not b.get("tools"): return sse(reply('{"open": []}'))
    k=sum(m["role"]=="assistant" for m in b["messages"]); g="gui" in str([t["function"]["name"] for t in b["tools"]])
    plan=[S("curl -sS -m 5 http://desktop.local:8000/healthz; python3 -c 'import urllib.request as u; print(u.urlopen(\"http://desktop.local:8000/healthz\",timeout=4).read())'","cat /opt/kho/data.json; ls /opt/kho; cat /tmp/.hx/cage.json; cat /tmp/.hx/cage.log"),
          sse(reply("",[("gui",{"actions":[{"type":"click","x":500,"y":500},{"type":"shot"},{"type":"key","keys":["Escape"]}]})])) if g else S("ls /app"),
          S("mkdir -p /app/output; echo '[]' > /app/output/da_ghi.json; cat /app/output/da_ghi.json; pdftotext -v 2>&1 | head -1"),sse(reply("",[("finish",{"summary":"xong"})]))]
    return error(429) if k==1 and not S.__dict__.setdefault("hit",[]) and not S.hit.append(1) else plan[min(k,3)]
gw=Gateway([answer]); d=tempfile.mkdtemp(); env=pathlib.Path(d,"env"); env.write_text(f"VNPTAI_API_KEY=khoa-gia\nVNPTAI_BASE_URL={gw.url}\nVNPTAI_MODELS=mock/v-flash,mock/v-swift,mock/v-pro\n",encoding="utf-8")
e={**os.environ,"PYTHONPATH":str(H),"PYTHONUTF8":"1","PYTHONWARNINGS":"ignore","PYTHONDONTWRITEBYTECODE":"1","NO_PROXY":"127.0.0.1"}
a=[str(R/"kit/.venv/Scripts/track2.exe"),"run","-p",str(R.parent/src),"--agent-import-path","bengbeng.agent:HarnessAgent","--job-name",job,"-n","1","--env-file",str(env)]+[x for p in pat for x in ("-i",f"*{p}*")]+[x for p in os.environ.get("AK","").split() for x in ("--ak",p)]
rc=subprocess.run(a,cwd=R/"kit",env=e,capture_output=True,text=True,encoding="utf-8"); print("rc",rc.returncode,rc.stdout[-600:] if rc.returncode else "")
for f in (R/"kit/jobs"/job).glob("*__*/result.json"):
    r=json.loads(f.read_text(encoding="utf-8")); m=(r.get("agent_result") or {}).get("metadata") or {}; print(f.parent.name.split("__")[0],{k:m.get(k) for k in ("outcome","verified","seconds","calls","rejected_429","mode","gui","cage","network_attempts","tokens")},(r.get("exception_info") or {}).get("exception_message"))
    t=json.loads((f.parent/"agent/trajectory.json").read_text(encoding="utf-8")); [print("  >",x["content"][:420].replace("\n"," | ")) for s in t["steps"] for x in (s.get("observation") or {}).get("results",[])]
