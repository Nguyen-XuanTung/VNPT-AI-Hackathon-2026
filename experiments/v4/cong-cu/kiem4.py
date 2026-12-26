"""python runs/kiem4.py <batch>   Kiểm kết quả batch từ metadata: đủ đề, không trùng, không ngoại lệ, có trajectory. Không in tên đề hay nội dung bài làm."""
import json,pathlib,sys
from collections import Counter
R=pathlib.Path(__file__).resolve().parent; J=R/"kit/jobs"/sys.argv[1]
want={p.name for p in (R/"kit/tasks").rglob("task.toml") for p in [p.parent]}
seen,exc,traj,models,out,ver,ids,bad,late,mode,scr,net=Counter(),Counter(),0,Counter(),Counter(),Counter(),Counter(),[],0,Counter(),Counter(),0
dirs=[d for d in J.iterdir() if d.is_dir()]
for d in dirs:
    try: r=json.loads((d/"result.json").read_text(encoding="utf-8"))
    except (OSError,ValueError): bad.append("thiếu hoặc hỏng result.json"); continue
    seen[pathlib.PurePath(r["task_id"]["path"].replace("\\","/")).name]+=1; e=r.get("exception_info"); exc[(e or {}).get("exception_type","không")]+=1
    m=((r.get("agent_result") or {}).get("metadata") or {}); out[m.get("outcome")]+=1; mode[m.get("mode")]+=1; scr[(m.get("gui") or "không",tuple(m.get("cage") or ()))]+=1; net+=m.get("network_attempts") or 0; ver[(r.get("agent_info") or {}).get("version")]+=1
    try: t=json.loads((d/"agent/trajectory.json").read_text(encoding="utf-8")); traj+=bool(t.get("steps")); ids[t.get("session_id")]+=1
    except (OSError,ValueError): bad.append("trajectory hỏng")
    for l in (d/"agent/usage.jsonl").read_text(encoding="utf-8").splitlines(): models[json.loads(l).get("model")]+=1
    for k in ((r.get("agent_result") or {}).get("model_usage") or {}): models["result:"+k]+=1
    late+=not r.get("finished_at")
print("thư mục",len(dirs),"| đề khác nhau",len(seen),"| đề trong kit",len(want),"| thiếu",len(want-set(seen)),"| lạ",len(set(seen)-want),"| trùng",sum(v>1 for v in seen.values()))
print("ngoại lệ",dict(exc),"| kết thúc",dict(out),"| bản",dict(ver),"| chế độ",dict(mode),"| màn hình",dict(scr),"| thử gọi mạng",net,"| lượt văng lỗi",sum(str(k).startswith("crashed") for k in out)); print("trajectory có bước",traj,"| session trùng",sum(v>1 for v in ids.values()),"| chưa có giờ xong",late); print("model",dict(models)); print("hỏng",bad)
