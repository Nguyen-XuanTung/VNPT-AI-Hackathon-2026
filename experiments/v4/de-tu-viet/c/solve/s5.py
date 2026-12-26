"""Lời giải thứ hai h-5: đọc data.json như những gì trang chi tiết hiển thị."""
import json, datetime
from pathlib import Path
J = json.load(open(Path(__file__).resolve().parents[1] / "tasks/h-5/environment/site/data.json", encoding="utf-8"))
P = lambda s, f="%d/%m/%Y": datetime.datetime.strptime(s, f)
bd = {}
for _, loai, tt in J["xe"]:
    days = set()
    if "Bảo dưỡng" in tt:
        ds = [P(x) for x in tt.split() if "/" in x]
        d = ds[0]
        while d <= ds[-1]: days.add(d); d += datetime.timedelta(1)
    bd.setdefault(loai, []).append(days)
con = {a: b - c for a, b, c in J["don_vi"]}
res = {}
todo = [r for r in J["yeu_cau"] if r["trang_thai"] == "Chờ duyệt" and P("07/12/2026") <= P(r["ngay_di"]) <= P("13/12/2026")]
todo.sort(key=lambda r: P(r["gui"], "%d/%m/%Y %H:%M"))
for r in todo:
    gui = P(r["gui"].split()[0]); di = P(r["ngay_di"])
    lam = 0; x = gui + datetime.timedelta(1)
    while x < di:
        lam += x.isoweekday() <= 5; x += datetime.timedelta(1)
    khan = r["tinh_chat"] == "Khẩn" and r["y_kien"] == "Đồng ý"
    def xet():
        if lam < 2 and not khan: return "TU_CHOI", "", "GUI_MUON"
        muc = 10 if gui < P("01/12/2026") else 15
        if r["km"] < muc and not r["kg"] >= 30: return "TU_CHOI", "", "CU_LY_NGAN"
        dem = r["ngay_di"] != r["ngay_ve"]
        if dem and not (r["don_vi"].startswith("Đội Quản lý mạng") and "(ngoài tỉnh)" not in r["noi_den"]): return "CHUYEN_GD", "", ""
        khach = r["so_nguoi"]
        if r["kg"] > 50: loai = "bán tải" if khach <= 4 else "16 chỗ"
        else: loai = next(l for l, c in (("5 chỗ", 4), ("7 chỗ", 6), ("16 chỗ", 15)) if khach <= c)
        if all(di in s for s in bd[loai]): return "TU_CHOI", "", "KHONG_CO_XE"
        if r["km"] * 2 > con[r["don_vi"]]: return "TU_CHOI", "", "HET_DINH_MUC"
        con[r["don_vi"]] -= r["km"] * 2
        return "DUYET", loai, ""
    res[r["ma"]] = list(xet())
