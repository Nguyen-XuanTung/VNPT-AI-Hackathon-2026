"""python buoc.py <job>   Từng bước: giây, chữ hiện ra, thao tác, lời báo của công cụ, token ra."""
import json,glob,sys,pathlib
sys.stdout.reconfigure(encoding="utf-8"); R=pathlib.Path(__file__).resolve().parents[1]
t=json.load(open(glob.glob(str(R/f"kit/jobs/{sys.argv[1]}/*__*/agent/trajectory.json"))[0],encoding="utf-8"))
for s in t["steps"]:
    if s["source"]!="agent":
        if s["step_id"]>4: print("   --",str(s["message"])[:300].replace("\n"," "))
        continue
    a=[(y.get("type"),y.get("x"),y.get("y"),y.get("nth"),y.get("url"),y.get("keys"),y.get("text")) for x in s.get("tool_calls") or [] if x["function_name"]=="gui" for y in (x["arguments"].get("actions") or []) if isinstance(y,dict)]
    o=" ".join(str(x["content"]) for x in (s.get("observation") or {}).get("results",[])); i=[p for p in ("FAILED","did not change","exactly as","not where","no screenshot") if p in o]
    print(s["step_id"],s["timestamp"][14:19],"ra",(s.get("metrics") or {}).get("completion_tokens"),"|",str(s.get("message") or "")[:200].replace("\n"," "),"|"," ".join("/".join(str(v) for v in z if v is not None) for z in a)[:330],[x["function_name"]+str(x["arguments"])[:90] for x in s.get("tool_calls") or [] if x["function_name"]!="gui"],i or "")
