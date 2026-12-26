"""Lời giải thứ hai h-1: chỉ đọc /files, viết riêng."""
import sys, openpyxl, datetime, decimal
from pathlib import Path
P = Path(__file__).resolve().parents[1] / "tasks/h-1/environment/files"
D = decimal.Decimal
wb = openpyxl.load_workbook(P / "so_lieu_ky_11_2026.xlsx")
def rows(s):
    o = []; on = False
    for r in wb[s].iter_rows(values_only=True):
        if r[0] == "Mã căn": on = True; H = r; continue
        if on and r[0] and r[1]: o.append(dict(zip(H, r)))
    return o
FIRST, MID, LAST = datetime.datetime(2026, 11, 1), datetime.datetime(2026, 11, 15), datetime.datetime(2026, 11, 30)
xe = {}
for s in ("Xe - tờ 1", "Xe - tờ 2"):
    for r in rows(s): xe[r["Biển số / mã thẻ"]] = r
def k(v): return int((v / 1000).quantize(D(1), decimal.ROUND_HALF_UP)) * 1000
res = {}
for thap in "AB":
    nu = rows("Nước tháp " + thap)
    u = "m³" if thap == "A" else "lít"
    for c in rows("Tháp " + thap):
        m = c["Mã căn"]
        if "*" in m or c["Ngày bàn giao"] > LAST: continue
        dt = D(str(c["Diện tích thông thuỷ (m²)"])); n = c["Số người đăng ký ở"]
        q = dt * (11000 if thap == "A" else 12500)
        if c["Ngày bàn giao"] >= FIRST: q = q * ((LAST - c["Ngày bàn giao"]).days + 1) / 30
        if not n: q *= D("0.7")
        f = {"oto": [], "may": [], "dap": []}
        for x in xe.values():
            if x["Mã căn"] != m: continue
            dk, hu = x["Ngày đăng ký"], x["Ngày huỷ"]
            if dk > LAST or (hu and hu < FIRST): continue
            half = dk > MID or (hu is not None and hu <= MID)
            g = "oto" if "tô" in x["Loại xe"] else "may" if "máy" in x["Loại xe"] else "dap"
            f[g].append((dk, half))
        fee = D(0)
        for g, L in f.items():
            L.sort()
            for i, (_, h) in enumerate(L):
                p = {"oto": 1250000 if i < 1 else 1800000, "may": 100000 if i < 2 else 180000, "dap": 30000}[g]
                fee += D(p) / (2 if h else 1)
        meters = {}
        for r in sorted((r for r in nu if r["Mã căn"] == m), key=lambda r: r["Ngày ghi"]): meters[r["Số đồng hồ"]] = D(str(r[f"Chỉ số cuối ({u})"])) - D(str(r[f"Chỉ số đầu ({u})"]))
        v = sum(meters.values(), D(0)) / (1 if thap == "A" else 1000)
        over = max(D(0), v - 5 * n)
        t = ((v - over) * 9000 + over * 15500) * D("1.1")
        a = [k(q), k(fee), k(t)]
        res[m] = a + [sum(a)]
