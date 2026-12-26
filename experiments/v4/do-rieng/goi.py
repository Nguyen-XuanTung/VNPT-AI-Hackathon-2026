import json,glob,sys
sys.stdout.reconfigure(encoding="utf-8")
for j in sys.argv[1:]:
    print("##",j)
    for f in glob.glob(f"kit/jobs/{j}/*__*/agent/usage.jsonl"):
        for l in open(f,encoding="utf-8"):
            x=json.loads(l); print(x["ts"][14:19],f"{x['role']:<8}{str(x['model'])[-7:]:<8}{x['status']!s:<5}vào {x.get('prompt')!s:<6} ra {x.get('completion')!s:<6} {x.get('sec')!s:>6}s chữ đầu {x.get('ttft')} {x.get('finish') or ''} {str(x.get('error') or '')[:70]}")
