"""Lời giải thứ hai h-6."""
import json, re
from pathlib import Path
J = json.load(open(Path(__file__).resolve().parents[1] / "tasks/h-6/environment/site/data.json", encoding="utf-8"))
k = lambda s: tuple(int(x) for x in reversed(s.split("/")))   # (năm, tháng, ngày)
mo = {a for a, b in J["cua_hang"] if not b.startswith("Đã đóng")}
res = []
for r in J["lo"]:
    if r["cua_hang"] not in mo: continue
    a, b = map(int, re.findall(r"\d+", r["quy_cach"]))
    ng, le = r["hop"] * a * b, r["le"]
    tb = None
    if r["thuoc"] == "Amoxicap 500 mg":
        n = int(r["so_lo"][2:])
        if (2404 <= n <= 2409 and n != 2406) or n == 2411: tb, ngay, chia = "TB-118", (2026, 11, 24), {"HUY": ng + le}
    elif r["thuoc"] == "Losatan 50 mg":
        if r["sdk"] == "VD-31175-21" and not k(r["hd"]) > (2027, 3, 31): tb, ngay, chia = "TB-121", (2026, 11, 26), {"TRA_NCC": ng, "HUY": le}
    elif r["thuoc"] == "Cefalo 200 mg":
        if k(r["nsx"]) < (2025, 7, 1): tb, ngay, chia = "TB-125", (2026, 11, 28), {"BIET_TRU": ng}
    if not tb or [p for p in J["phieu"] if (p["lo"], p["thong_bao"], p["trang_thai"]) == (r["id"], tb, "Hiệu lực")]: continue
    if k(r["hd"]) < ngay: chia = {"HUY": ng + le}
    res += [[r["id"], tb, h, n] for h, n in chia.items() if n > 0]
res.sort()
