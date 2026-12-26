"""Chạy TRONG image nộp, dưới giới hạn vòng 2: model giả ở loopback, môi trường của task ở container khác nối qua thư mục /bridge. python /t/drive.py <instruction> <mode hoặc rỗng>"""
import asyncio,json,os,pathlib,sys,time,types,shutil
sys.path[:0]=["/harness","/t"]
import importlib
from gateway import Gateway,error,reply,sse
sub=json.load(open("/t/submission.json")); m,c=sub["agent_import_path"].split(":"); cls=getattr(importlib.import_module(m),c)
P="vnptai-hackathon-2026/"; S=lambda *c:sse(reply("",[("bash",{"command":x}) for x in c])); hit=[]
def answer(b):
    if "examiner" in str(b["messages"][0]["content"]): return sse(reply("OK"))
    if not b.get("tools"): return sse(reply('{"open": []}'))
    k=sum(x["role"]=="assistant" for x in b["messages"])
    if k==1 and not hit: hit.append(1); return error(429)
    return [S("ls -la /app /app/files; id; python3 -V"),S("mkdir -p /app/output; echo '{\"a\": 1}' > /app/output/ket_qua.json"),sse(reply("",[("finish",{"summary":"xong"})]))][min(k,2)]
class Env:
    n=0
    async def call(self,**q):
        Env.n+=1; n=Env.n; t=pathlib.Path(f"/bridge/{n}.tmp"); t.write_text(json.dumps(q)); t.rename(f"/bridge/{n}.req"); r=pathlib.Path(f"/bridge/{n}.res")
        while not r.exists(): await asyncio.sleep(0.02)
        return json.loads(r.read_text())
    async def exec(self,command,cwd=None,env=None,timeout_sec=None,user=None): return types.SimpleNamespace(**await self.call(op="exec",command=command,cwd=cwd,env=env,timeout=timeout_sec,user=user))
    async def upload_file(self,source_path,target_path):
        b=f"/bridge/up{Env.n}_{time.monotonic_ns()}"; shutil.copyfile(source_path,b); await self.call(op="up",src=pathlib.Path(b).name,dst=str(target_path))
    async def upload_dir(self,source_dir,target_dir):
        b=f"/bridge/up{Env.n}_{time.monotonic_ns()}"; shutil.copytree(source_dir,b,copy_function=shutil.copyfile); await self.call(op="up",src=pathlib.Path(b).name,dst=str(target_dir))
async def main():
    gw=Gateway([answer]); os.environ["VNPTAI_MODELS"]=",".join(P+x for x in ("v-flash","v-swift","v-pro"))
    os.environ["VNPTAI_API_KEY"]="khoa-gia"
    a=cls(logs_dir=pathlib.Path("/logs"),model_name="openai/"+P+"v-flash",base_url=gw.url,model_api_key_name="VNPTAI_API_KEY",model_api_format="openai_chat_completions",**({"mode":sys.argv[2]} if len(sys.argv)>2 and sys.argv[2] else {})); print("model_id",a.model_connection.model_id)
    ctx=types.SimpleNamespace(metadata=None,n_input_tokens=0,n_output_tokens=0,n_cache_tokens=0,cost_usd=0,rollout_details=None); env=Env(); t=time.time(); await a.setup(env); await a.run(sys.argv[1],env,ctx); d=ctx.metadata
    print("KẾT QUẢ",{k:d.get(k) for k in ("version","outcome","verified","mode","gui","cage","calls","rejected_429","tokens")},"giây",round(time.time()-t,1)); print("model theo thứ tự gọi",[b["model"].split("/")[-1] for b in gw.bodies]); print("tệp log",sorted(x.name for x in pathlib.Path("/logs").iterdir()),"uid",os.getuid())
    j=json.load(open("/logs/trajectory.json")); assert j["steps"] and d["outcome"]=="finished"; print("ĐẠT")
asyncio.run(main())
