"""python runs/v4_dev/xem.py <job> [ký tự mỗi mục]   Kể lại một lượt chạy: lời, suy luận, lệnh, kết quả rút gọn."""
import json,glob,sys
sys.stdout.reconfigure(encoding="utf-8"); n=int(sys.argv[2]) if len(sys.argv)>2 else 250
for f in glob.glob(f"kit/jobs/{sys.argv[1]}/*__*/agent/trajectory.json"):
    t=json.load(open(f,encoding="utf-8"))
    for s in t["steps"][2:]:
        m=str(s.get("message") or "").replace("\n"," ⏎ "); r=str(s.get("reasoning_content") or "").replace("\n"," ")
        print(f"[{s.get('step_id')}] {s['source']} {str(s.get('model_name') or '')[-7:]} {m[:n]}" + (f"\n    NGHĨ({len(r)}) {r[:n]} … {r[-n:]}" if r else ""))
        for c in s.get("tool_calls") or []: print("    GỌI",c["function_name"],json.dumps(c["arguments"],ensure_ascii=False)[:n*2])
        for o in ((s.get("observation") or {}).get("results") or []): print("    RA",str(o.get("content"))[:n].replace("\n"," ⏎ "))
