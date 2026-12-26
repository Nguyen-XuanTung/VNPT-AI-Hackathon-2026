"""Lời giải thứ hai h-8: đọc xlsx, dùng Decimal."""
import openpyxl, re, datetime
from decimal import Decimal as D, ROUND_HALF_UP, getcontext
from pathlib import Path
getcontext().prec = 40
wb = openpyxl.load_workbook(Path(__file__).resolve().parents[1] / "tasks/h-8/environment/files/khoi_luong_2025_2026.xlsx")
def bang(s):
    L = [r for r in wb[s].iter_rows(values_only=True)]
    i = next(i for i, r in enumerate(L) if r[0] in ("Mã GV", "Mã lớp"))
    return [dict(zip(L[i], r)) for r in L[i + 1:] if r[0]]
tron = lambda x, n: x.quantize(D(1).scaleb(-n), ROUND_HALF_UP)
lop, da, nc = bang("Lớp học phần"), bang("Đồ án"), bang("NCKH")
res = {}
for g in bang("Giảng viên"):
    m = g["Mã GV"]
    if "Thỉnh" in (g["Ghi chú"] or ""): continue
    tap_su = "Tập sự" in (g["Ghi chú"] or "")
    dm, dn = {"Trợ giảng": (180, 40), "Giảng viên": (280, 100), "Giảng viên chính": (300, 120), "Giảng viên cao cấp": (320, 140)}[g["Chức danh ngày 01/08/2025"]]
    dm, dn = D(dm), D(dn)
    x = re.search(r"(\d+) tháng", g["Nghỉ dài"] or "")
    if x: dm = dm * (12 - int(x[1])) / 12; dn = dn * (12 - int(x[1])) / 12
    pct = []; nhomA = False
    for cv in filter(None, (g["Chức vụ kiêm nhiệm"] or "").split("; ")):
        ten = cv.split(" (")[0]
        p = D({"Trưởng khoa": 30, "Phó trưởng khoa": 25, "Chủ tịch công đoàn trường": 25, "Trưởng bộ môn": 20, "Phó trưởng bộ môn": 15}[ten])
        nhomA |= "khoa" in ten or "công đoàn" in ten
        tu = re.search(r"từ (\d+)/(\d+)", cv)
        if tu: p = p * ((2026 * 12 + 7) - (int(tu[2]) * 12 + int(tu[1])) + 1) / 12
        pct.append(p)
    ti = min(D(35), max(pct or [D(0)]) + min(10, 5 * g["Số lớp cố vấn học tập"]))
    dm = dm * (100 - ti) / 100
    if tap_su: dm /= 2; dn = D(0)
    dm, dn = tron(dm, 0), tron(dn, 0)
    nhom = {}
    for r in lop:
        if r["Mã GV"] == m: nhom.setdefault(r["Mã ghép"] or r["Mã lớp"], []).append(r)
    gio = D(0)
    for L in nhom.values():
        r = L[0]; ss = sum(q["Sĩ số"] for q in L)
        anh = r["Ngôn ngữ giảng dạy"] == "Tiếng Anh" and r["Mã học phần"][:2] != "NN"
        if r["Loại"] == "TH": h = D(r["Số tiết"]) * D("0.7" if ss > 30 else "0.6") * D("1.5" if anh else "1")
        else:
            k = "1" if ss < 51 else ("1.2" if r["Học kỳ"] == "HK2" else "1.1") if ss < 81 else "1.3" if ss < 121 else "1.5"
            h = D(r["Số tiết"]) * D(k) * D("1.5" if anh else "1.3" if r["Bậc"] == "Cao học" else "1")
        gio += tron(h, 1)
    for r in da:
        if r["Mã GV"] == m: gio += min(100, 15 * r["Hướng dẫn một mình"] + 10 * r["Hướng dẫn chính (hai người)"] + 5 * r["Hướng dẫn phụ (hai người)"])
    co = D(0)
    for r in nc:
        d = r["Ngày công bố / nghiệm thu"]
        if r["Mã GV"] != m or d < datetime.datetime(2025, 8, 1) or d > datetime.datetime(2026, 7, 31): continue
        co += D({"Bài báo quốc tế": 150, "Bài báo trong nước": 60}[r["Sản phẩm"]]) / r["Số tác giả"] if r["Số tác giả"] else D(80 if r["Vai trò"] == "Chủ nhiệm" else 30)
    thieu = dn - co if co < dn else D(0)
    vuot = gio - dm if gio >= dm else min(D(0), gio + g["Giờ khảo thí"] - dm)
    vuot = tron(max(D(0), vuot - thieu / 3), 1)
    vuot = min(vuot, D(120 if nhomA else 200)) if not tap_su else D(0)
    gia = {"Trợ giảng": 80000, "Giảng viên": 100000, "Giảng viên chính": 120000, "Giảng viên cao cấp": 150000}[g["Chức danh ngày 31/07/2026"]]
    tien = tron(gia * (vuot if vuot <= 100 else 100 + (vuot - 100) * D("1.3")), 0)
    n = lambda v: int(v) if v == int(v) else float(v)
    res[m] = [n(dm), n(gio), n(thieu), n(vuot), int(tien)]
