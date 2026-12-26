"""Lấy số liệu tổng hợp của batch V4 vào num.json (không đọc nội dung đề). python runs/report4/fill.py <batch>"""
import collections, json, pathlib, statistics as st, sys
sys.stdout.reconfigure(encoding="utf-8")
R = pathlib.Path(__file__).parents[1]; name = sys.argv[1]; job = R / "kit/jobs" / name; H = R / "report4/num.json"
n = json.loads(H.read_text(encoding="utf-8")) if H.exists() else {}
C = collections.Counter; sec, tok, wt, out, au, x, by, rej, err, unv = [], [], [], C(), C(), C(), {}, C(), 0, 0
W = {"v-flash": 1, "v-swift": 2, "v-pro": 4}
for f in sorted(job.glob("*/result.json")):
    d = json.loads(f.read_text(encoding="utf-8")); m = (d.get("agent_result") or {}).get("metadata") or {}
    out[(m.get("outcome") or "?").split(":")[0]] += 1; au[(m.get("audit") or "chưa soát").split(":")[0]] += 1; x[(d.get("exception_info") or {}).get("exception_type") or "không lỗi"] += 1; sec.append(m.get("seconds") or 0); t = w = 0
    for l in (f.parent / "agent/usage.jsonl").read_text(encoding="utf-8").splitlines():
        r = json.loads(l); unv += r.get("unverified_tokens") or 0; k = str(r["model"]).split("/")[-1]; b = by.setdefault(k, [0, 0, 0])
        if r["status"] == 200: b[0] += 1; b[1] += r["prompt"] or 0; b[2] += r["completion"] or 0; q = (r["prompt"] or 0) + (r["completion"] or 0); t += q; w += q * W[k]
        elif r["status"] == 429: rej[k] += 1
        else: err += 1
    tok.append(t); wt.append(w)
T = len(sec); v = lambda a, k=1: f"{a:.{k}f}".replace(".", ","); calls = sum(b[0] for b in by.values())
n["raw"] = {"batch": name, "tasks": T, "confirmed": sum(tok), "weighted": sum(wt), "unsure": unv, "by_model": by, "out": dict(out), "audit": dict(au), "exceptions": dict(x), "median_s": st.median(sec), "mean_s": st.mean(sec), "p90_s": sorted(sec)[int(T * .9) - 1], "over_500s": sum(s > 500 for s in sec), "median_tok": st.median(tok), "max_tok": max(tok), "r429": dict(rej), "err": err, "calls": calls}
n["batch_rows"] = [["Lượt chạy / nhiệm vụ", f"{T} / 100"], ["Lượt có ngoại lệ", str(T - x["không lỗi"])], ["Kết thúc bình thường / hết giờ", f"{out['finished']} / {out['out_of_time']}"]] + [
 [f"{k.replace('v-', 'V ').title()}: lời gọi; token vào / ra", f"{b[0]}; {v(b[1]/1e6,2)} / {v(b[2]/1e6,2)} triệu"] for k, b in sorted(by.items(), key=lambda i: W[i[0]])] + [
 ["Chi phí có trọng số F + 2S + 4P mỗi nhiệm vụ, trung bình", f"{sum(wt)/T/1000:.0f} nghìn"], ["Thời gian mỗi nhiệm vụ, trung vị / trung bình", f"{st.median(sec):.0f} / {st.mean(sec):.0f} giây"],
 ["429 / lỗi mạng hoặc quá giờ, đều xử lý trong lượt", f"{sum(rej.values())} / {err}"], ["Soát độc lập: sạch / có lỗi / chưa rõ / hỏng / chưa soát", " / ".join(str(au[k]) for k in ("ok", "doubts", "unclear", "failed", "chưa soát"))]]
H.write_text(json.dumps(n, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
print(*[f"{a}: {b}" for a, b in n["batch_rows"]], sep="\n"); print(n["raw"])
