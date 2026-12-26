"""Đếm chuỗi lời gọi gui chỉ xem, mỗi lần một trang (chỉ loại thao tác và địa chỉ rút gọn, không đọc nội dung đề): python gop.py <mẫu job>"""
import json,glob,sys,re,datetime as dt
R=sys.argv[1]; tot=[]
READ={"goto","shot","scroll","wait"}
for f in sorted(glob.glob(f"{R}/kit/jobs/{sys.argv[2]}/*__*/agent/trajectory.json")):
    t=json.load(open(f,encoding="utf-8")); calls=[]
    for s in t["steps"]:
        cs=s.get("tool_calls") or []
        if s.get("source")!="agent" or not cs: continue
        ts=dt.datetime.fromisoformat(s["timestamp"].replace("Z","+00:00")).timestamp()
        g=[c for c in cs if c["function_name"]=="gui"]; a=[x for c in g for x in (c["arguments"].get("actions") or []) if isinstance(x,dict)]
        ty=[x.get("type") for x in a]; pat={re.sub(r"\d+","#",str(x.get("url")).split("?")[0]) for x in a if x.get("type")=="goto"}
        calls.append((ts,len(cs)==len(g)==1 and set(ty)<=READ and ty.count("goto")==1,pat,bool(g)))
    n=sum(c[3] for c in calls)
    if not n: continue
    # chuỗi liên tiếp mở từng trang cùng kiểu địa chỉ
    run=[];waste=0;cnt=0
    for i,c in enumerate(calls+[(0,False,set(),False)]):
        if c[1] and (not run or c[2]==run[-1][2]): run.append(c); continue
        if len(run)>=3: e=calls[i][0] if i<len(calls) else run[-1][0]; k=len(run); cnt+=k; waste+=(e-run[0][0])*(1-(1+(k-1)//5)/k)
        run=[c] if c[1] else []
    tot.append((n,cnt,waste))
print(sys.argv[2],"đề có màn hình",len(tot),"| lời gọi gui trung bình",round(sum(x[0] for x in tot)/max(1,len(tot)),1),"| đề có chuỗi mở từng trang (>=3)",sum(x[1]>0 for x in tot),"| giây có thể bớt: tổng",round(sum(x[2] for x in tot)),"ở từng đề",sorted((round(x[2]) for x in tot if x[2]),reverse=True)[:20])
