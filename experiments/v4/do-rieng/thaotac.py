"""python thaotac.py <mẫu job> ...   Chuỗi thao tác màn hình từng lời gọi và thời gian mất vì lời gọi hỏng."""
import json,glob,sys,pathlib
sys.stdout.reconfigure(encoding="utf-8"); R=str(pathlib.Path(__file__).resolve().parents[1]).replace("\\","/"); ab={"click":"c","double_click":"C","right_click":"r","fill":"F","select":"S","type":"T","key":"k","scroll":"s","drag":"d","goto":"G","wait":"","shot":"."}
for pat in sys.argv[1:]:
    for f in sorted(glob.glob(f"{R}/kit/jobs/{pat}/*__*/agent/trajectory.json")):
        t=json.load(open(f,encoding="utf-8")); seq=[]
        for s in t["steps"]:
            for x in s.get("tool_calls") or []:
                if x["function_name"]=="gui": seq.append("".join(ab.get(y.get("type"),"?") for y in (x["arguments"].get("actions") or []) if isinstance(y,dict)) or "o")
                else: seq.append("["+x["function_name"][:4]+"]")
        u=[json.loads(l) for l in open(f.replace("trajectory.json","usage.jsonl"),encoding="utf-8")]; bad=[r for r in u if r["status"]!=200]
        print(f.replace("\\","/").split("/jobs/")[1].split("/agent")[0],"| lời gọi",len(u),"hỏng",len(bad),f"mất {sum(r.get('sec') or 0 for r in bad):.0f}s | chờ chữ đầu {sum(r.get('ttft') or 0 for r in u):.0f}s |"," ".join(seq)[:420])
