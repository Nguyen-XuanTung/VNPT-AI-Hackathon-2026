"""Lời giải thứ hai h-2."""
import csv, openpyxl, math
from fractions import Fraction as F
from datetime import datetime, timedelta
from pathlib import Path
P = Path(__file__).resolve().parents[1] / "tasks/h-2/environment/files"
wb = openpyxl.load_workbook(P / "so_nhan_mau.xlsx")
S = [r for s in wb for r in s.iter_rows(values_only=True) if r[0] and str(r[0]).startswith("M26-")]
do = {}
for r in csv.DictReader(open(P / "ket_qua_do.csv", encoding="utf-8"), delimiter=";"):
    do.setdefault(r["ma_mau"], {}).setdefault(r["chi_tieu"], []).append(r)
LIM = {"PH": (6, 8.5, 1), "DO_DUC": (0, 2, 1), "CLO_DU": (.2, 1, 2), "AMONI": (0, .3, 2), "NITRAT": (0, 50, 0), "ASEN": (0, .01, 3), "MANGAN": (0, .1, 2)}
def x(r):
    s = r["gia_tri"].replace(",", "."); q = F(s.strip("<")) * (F(1, 2) if "<" in s else 1)
    return q * {"µg/L": F(1, 1000), "mg N/L": F(443, 100)}.get(r["don_vi"], 1)
res = {}
for ma, ng, diem, lay, nhan, nd in S:
    if diem == "Mẫu kiểm soát": continue
    k = do[ma]
    if nd > 8 or nhan - lay > timedelta(days=1) or "ASEN" not in k or "ECOLI" not in k:
        res[ma] = ["LAY_LAI", []]; continue
    bad = []
    new = lay >= datetime(2026, 11, 15)
    for c in ["PH", "DO_DUC", "CLO_DU", "AMONI", "NITRAT", "ASEN", "MANGAN", "ECOLI"]:
        if c not in k: continue
        L = [r for r in k[c] if r["loai_do"] == "Thay thế"] or k[c]
        if c == "ECOLI":
            if max(x(r) for r in L) > 0: bad.append(c)
            continue
        lo, hi, n = LIM[c]
        if ng.startswith("Giếng"):
            if c == "CLO_DU": continue
            if c == "AMONI": hi = 1
            if c == "MANGAN" and new: hi = .3
        if ng.startswith("Trạm") and c == "DO_DUC" and new: hi = 5
        tb = sum(map(x, L)) / len(L)
        it = math.floor(tb * 10 ** n + F(1, 2))
        if it > round(hi * 10 ** n) or it < round(lo * 10 ** n): bad.append(c)
    res[ma] = ["KHONG_DAT" if bad else "DAT", bad]
