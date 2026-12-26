"""python runs/quota.py [YYYY-MM-DD] [raw <model>]   Token đã dùng trong ngày (giờ Việt Nam) theo từng model, từ mọi usage.jsonl trên máy này, so với hạn mức ngày của đội (FAQ 25/12). Phần chưa rõ tính là đã dùng.
raw <model>: chỉ in số token còn lại của model đó, tính cả phần chưa rõ."""
import collections,datetime as D,json,pathlib,sys
sys.stdout.reconfigure(encoding="utf-8"); R=pathlib.Path(__file__).resolve().parent; TZ=D.timezone(D.timedelta(hours=7)); LIM={"v-flash":60_000_000,"v-swift":50_000_000,"v-pro":40_000_000}
a=sys.argv[1:]; day=D.date.fromisoformat(a.pop(0)) if a and a[0][:2]=="20" else D.datetime.now(TZ).date(); lo=D.datetime.combine(day,D.time(),TZ); hi=lo+D.timedelta(days=1); c=collections.defaultdict(lambda:[0]*5)
for f in R.glob("kit/jobs/*/*/agent/usage.jsonl"):
    if "nop" in f.parts[-4] or f.stat().st_mtime<lo.timestamp(): continue
    for l in f.read_text(encoding="utf-8",errors="replace").splitlines():
        try: r=json.loads(l); t=D.datetime.fromisoformat(r["ts"])
        except (ValueError,KeyError): continue
        if lo<=t<hi:
            x=c[str(r.get("model")).rsplit("/",1)[-1]]; x[0]+=r.get("status")==200; x[1]+=(r.get("prompt") or 0)+(r.get("completion") or 0); x[2]+=r.get("unverified_tokens") or 0; x[3]+=r.get("status")==429; x[4]+=r.get("status") not in (200,429)
left={k:LIM[k]-c[k][1]-c[k][2] for k in LIM}
if a[:1]==["raw"]: print(left[a[1]])
else:
    for k in LIM: print(f"{day} {k}: {c[k][0]} lời gọi, xác nhận {c[k][1]:,}, chưa rõ {c[k][2]:,}, 429 {c[k][3]}, lỗi khác {c[k][4]}, còn {left[k]:,}")
