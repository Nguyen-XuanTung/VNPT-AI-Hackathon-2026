"""python runs/v4_dev/sim.py <image nộp> <thư mục nguồn có submission.json> [đề từ gốc repo] [mode]   Mô phỏng vòng 2: harness chạy trong image nộp (không mạng, chỉ đọc, uid 65534, 2 CPU, 4 GB), task ở container riêng, model giả. 0 token."""
import json,os,pathlib,subprocess,sys,tempfile,threading,time,shutil,uuid
sys.stdout.reconfigure(encoding="utf-8"); R=pathlib.Path(__file__).resolve().parents[2]; img,src=sys.argv[1],pathlib.Path(sys.argv[2]); task=R/(sys.argv[3] if len(sys.argv)>3 else "runs/synth/code-allocate"); mode=sys.argv[4] if len(sys.argv)>4 else ""
tag="v4sim-"+uuid.uuid4().hex[:6]; W=pathlib.Path(tempfile.mkdtemp()); br,lg,tt=W/"bridge",W/"logs",W/"t"; [x.mkdir() for x in (br,lg,tt)]
for a,b in ((R/"runs/v4_dev/drive.py","drive.py"),(R/"runs/v4/harness/tests/gateway.py","gateway.py"),(src/"submission.json","submission.json")): shutil.copy(a,tt/b)
run=lambda *a,**k:subprocess.run(a,capture_output=True,**k)
b=run("docker","build","-q","-t",tag,str(task/"environment")); assert b.returncode==0,b.stderr.decode()[-500:]
run("docker","run","-d","--rm","--name",tag,"--network","none","--entrypoint","sleep",tag,"900")
stop=[0]
def one(p):
    q=json.loads(p.read_text(encoding="utf-8")); n=p.stem
    if q["op"]=="up": r=run("docker","cp",str(br/q["src"]),f"{tag}:{q['dst']}"); o={"return_code":r.returncode,"stdout":"","stderr":r.stderr.decode()}
    else:
        a=["docker","exec"]+(["-w",q["cwd"]] if q["cwd"] else [])+(["-u",str(q["user"])] if q["user"] else [])+[x for k,v in (q["env"] or {}).items() for x in ("-e",f"{k}={v}")]+[tag,"bash","-c",q["command"]]
        r=run(*a,timeout=q["timeout"] or 600); o={"return_code":r.returncode,"stdout":r.stdout.decode("utf-8","replace"),"stderr":r.stderr.decode("utf-8","replace")}
    t=br/f"{n}.rt"; t.write_text(json.dumps(o),encoding="utf-8"); t.rename(br/f"{n}.res")
def loop():
    seen=set()
    while not stop[0]:
        for p in br.glob("*.req"):
            if p not in seen: seen.add(p); threading.Thread(target=one,args=(p,),daemon=True).start()
        time.sleep(0.03)
threading.Thread(target=loop,daemon=True).start()
try:
    r=run("docker","run","--rm","--network","none","--read-only","--user","65534:65534","--tmpfs","/tmp:size=1g","--tmpfs","/work:size=1g","-e","HOME=/work","--cap-drop","ALL","--security-opt","no-new-privileges","--memory","4g","--cpus","2","-e","LITELLM_LOCAL_MODEL_COST_MAP=True","-v",f"{tt}:/t:ro","-v",f"{br}:/bridge","-v",f"{lg}:/logs","--entrypoint","python",img,"/t/drive.py",(task/"instruction.md").read_text(encoding="utf-8"),mode,timeout=300)
    print(r.stdout.decode("utf-8","replace"),r.stderr.decode("utf-8","replace")[-1500:],"rc",r.returncode)
finally: stop[0]=1; run("docker","rm","-f",tag); run("docker","rmi",tag); shutil.rmtree(W,ignore_errors=True)
