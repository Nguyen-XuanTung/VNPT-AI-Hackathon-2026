"""Lời giải thứ hai h-7."""
import json
from pathlib import Path
J = json.load(open(Path(__file__).resolve().parents[1] / "tasks/h-7/environment/desk/data.json", encoding="utf-8"))
ph = lambda s: int(s[:2]) * 60 + int(s[3:])
res = {}
for r in J["chuyen"]:
    if r["ngay"] != "10/12/2026" or r["trang_thai"].startswith("Đã"): continue
    p, cua, tt = ph(r["gio"]), r["cua"], r["trang_thai"]
    if "Đà Lạt" in r["den"] and p < 870: p += 45; tt = "Chậm"
    if cua == 3 and 780 <= p < 900: cua = 7 + 2 * r["loai_xe"].startswith("Giường")
    v = ["%02d:%02d" % divmod(p, 60), cua, tt]
    if v != [r["gio"], r["cua"], r["trang_thai"]]: res[r["id"]] = v
