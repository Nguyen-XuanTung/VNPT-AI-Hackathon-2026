"""Lời giải thứ hai h-3."""
import re, openpyxl, datetime
from pathlib import Path
P = Path(__file__).resolve().parents[1] / "tasks/h-3/environment/files"
wb = openpyxl.load_workbook(P / "so_muon_tra.xlsx")
o = datetime.date.toordinal
day = lambda v: v.date() if isinstance(v, datetime.datetime) else v
vn = lambda s: datetime.datetime.strptime(s, "%d/%m/%Y").date()
def bang(s, khoa):
    L = [r for r in wb[s].iter_rows(values_only=True) if r[0]]
    i = next(i for i, r in enumerate(L) if r[0] == khoa)
    return [dict(zip(L[i], r)) for r in L[i + 1:]]
doi_tuong = {r["Mã bạn đọc"]: r["Đối tượng"] for r in bang("Bạn đọc", "Mã bạn đọc")}
mo = {}
for cs in ("Cơ sở 1", "Cơ sở 2"):
    nghi = {o(day(r["Ngày"])) for r in bang("Ngày đóng cửa", "Ngày") if r["Cơ sở"] in (cs, "Cả hai")}
    mo[cs] = [x for x in range(o(datetime.date(2026, 8, 1)), o(datetime.date(2027, 3, 1))) if datetime.date.fromordinal(x).isoweekday() != 7 and x not in nghi]
# phiếu đính chính
ph = {int(a): (b, c) for a, b, c in re.findall(r"^Phiếu (\d+) \([^)]*\) - (.*?)(?::|\. Huỷ|$)(.*)$", (P / "phieu_dinh_chinh.txt").read_text("utf-8"), re.M)}
assert "áp" not in ph[1][1] and len(ph) == 5
sua = {"CS1-007": {"Ngày trả / báo mất": vn(re.search(r"\d+/\d+/\d+", ph[1][1])[0])}, "CS1-021": {"Ngày trả / báo mất": vn(re.search(r"\d+/\d+/\d+", ph[2][1])[0])}, "CS1-015": {"Mã bạn đọc": re.search(r"[SHG]V-\d+", ph[3][1])[0]}}
luot, bd = {}, {}
N11, CHOT = o(datetime.date(2026, 11, 1)), o(datetime.date(2026, 11, 30))
for cs in mo:
    ngay = mo[cs]
    toi = lambda x: next(y for y in ngay if y >= x)
    for r in bang(cs, "Mã lượt"):
        ma = r["Mã lượt"]
        if ma == "CS2-011" or ma.endswith("LT"): continue
        r.update(sua.get(ma, {}))
        dt = doi_tuong[r["Mã bạn đọc"]]; tk = r["Loại tài liệu"] == "TK"
        han = toi(o(day(r["Ngày mượn"])) + (7 if tk else {"Sinh viên": 14, "Học viên cao học": 21, "Giảng viên": 45}[dt]))
        lan = 0
        for x in sorted(o(vn(z)) for z in (r["Các ngày gia hạn"] or "").split("; ") if z):
            if not tk and lan < 2 and x <= han: lan += 1; han = toi(han + 7)
        tra = day(r["Ngày trả / báo mất"]); gia = r["Giá bìa (đ)"]
        if r["Trạng thái"] == "Báo mất": qh = 0; tien = gia * (4 if tk and o(tra) >= N11 else 3) // 2
        else:
            het = o(tra) if tra else CHOT
            qh = len([y for y in ngay if han < y <= het])
            gia_ngay = 5000 if tk else 10000 if r["Loại tài liệu"] == "TB" else 1000 if han < N11 else 2000
            tien = min(gia_ngay * qh, gia // 2000 * 1000) if qh > 3 else 0
            if dt == "Giảng viên": tien = tien / 2; assert tien == int(tien); tien = int(tien)
        luot[ma] = [datetime.date.fromordinal(han).isoformat(), qh, tien]
        b = bd.setdefault(r["Mã bạn đọc"], [0, False]); b[0] += tien; b[1] |= r["Trạng thái"] == "Đang mượn" and qh > 10
res = {"luot": luot, "ban_doc": {k: [a, "Có" if a > 100000 or x else "Không"] for k, (a, x) in bd.items()}}
