"""Lời giải thứ hai, viết tách khỏi gen.py: đọc các file đã sinh, tính lại đáp án.
`skip` = tập bẫy cố ý hiểu sai, `only` = chỉ hiểu sai ở một bản ghi (dùng để đếm bẫy và tạo bài sai)."""
import csv
import json
import math
import re
from datetime import date, timedelta
from fractions import Fraction as Fr
from pathlib import Path


def dt(s):
    d, m, y = map(int, s.strip().split("/"))
    return date(y, m, d)


def add_months(d, n):
    k = d.year * 12 + d.month - 1 + n
    last = (date((k + 1) // 12, (k + 1) % 12 + 1, 1) - timedelta(1)).day
    return date(k // 12, k % 12 + 1, min(d.day, last))


def rows_xlsx(path, sheet):
    import openpyxl
    it = openpyxl.load_workbook(path)[sheet].iter_rows(values_only=True)
    head = next(it)
    return [dict(zip(head, r)) for r in it if any(v is not None for v in r)]


def rows_csv(path):
    return list(csv.DictReader(open(path, encoding="utf-8-sig", newline="")))


# ---------- f-1 bảo hành ----------
F1 = {
    "ngay_hoa_don": "lấy ngày hóa đơn thay vì ngày giao (Chính sách, Điều 9)",
    "doi_moi": "không nối thời hạn của máy đổi mới về máy đầu tiên (Chính sách, Điều 9)",
    "dn_36": "bỏ qua thời hạn 36 tháng của khách doanh nghiệp (Phụ lục 02, Điều 2)",
    "k7_loai_tru": "cho dòng K7 hưởng 36 tháng (Phụ lục 02, Điều 3)",
    "k7_plus": "quên K7 có gói Plus vẫn được 36 tháng (Phụ lục 02, Điều 3)",
    "hieu_luc": "áp dụng Phụ lục 02 cho yêu cầu tiếp nhận trước 01/08/2026 (Phụ lục 02, Điều 5)",
    "pin_18_tat_ca": "cho mọi pin 18 tháng, không xét ngày bắt đầu (Phụ lục 02, Điều 1)",
    "pin_bien": "coi máy bắt đầu đúng 01/07/2025 là chưa được 18 tháng (Phụ lục 02, Điều 1)",
    "ngay_cuoi": "coi đúng ngày hết hạn là đã quá hạn (Chính sách, Điều 3)",
    "bien_30": "coi quá hạn đúng 30 ngày là không được hỗ trợ (Chính sách, Điều 4)",
    "thue_ky": "dùng thuế 8% cho yêu cầu từ 01/10/2026 (Chính sách, Điều 5)",
    "lam_tron": "làm tròn trước khi cộng thuế (Chính sách, Điều 5)",
    "dai_cu": "dùng dải serial thu hồi chưa đính chính (Công văn 143, phần đính chính)",
    "thu_hoi": "bỏ qua diện thu hồi (Công văn 143)",
    "huy": "vẫn xét yêu cầu đã rút (Chính sách, Điều 6)",
    "khoi_phuc": "loại yêu cầu đã được khôi phục (Chính sách, Điều 6)",
    "serial_gan": "tra nhầm sang serial gần giống (đảo hai số cuối)",
}


def f1_load(d):
    dev = {r["serial"]: r for r in rows_csv(d / "thiet_bi_da_ban.csv")}
    grp = {r["Mã lỗi"]: r["Nhóm"] for r in rows_xlsx(d / "yeu_cau_bao_hanh.xlsx", "Mã lỗi")}
    yc = [{"ma": r["Mã YC"], "serial": r["Serial"], "ngay": r["Ngày tiếp nhận"], "loi": r["Mã lỗi"], "cp": r["Chi phí sửa (chưa thuế)"]} for r in rows_xlsx(d / "yeu_cau_bao_hanh.xlsx", "Yêu cầu")]
    dc = [{"ma": r["Mã YC"], "ngay": r["Ngày"], "nd": r["Nội dung"]} for r in rows_xlsx(d / "yeu_cau_bao_hanh.xlsx", "Điều chỉnh")]
    return {"dev": dev, "grp": grp, "yc": yc, "dc": dc}


def f1(D, skip=(), only=None):
    out = {}
    for c in D["yc"]:
        bad = lambda k: k in skip and only in (None, c["ma"])
        ev = sorted((a for a in D["dc"] if a["ma"] == c["ma"]), key=lambda a: dt(a["ngay"]))
        off = bool(ev) and ev[-1]["nd"].startswith("Khách rút")
        if bad("khoi_phuc") and ev:
            off = True
        if off and not bad("huy"):
            out[c["ma"]] = ("LOAI", 0)
            continue
        s = c["serial"]
        tw = s[:-2] + s[-1] + s[-2]
        if bad("serial_gan") and tw != s and tw in D["dev"]:
            s = tw
        m, day, g = D["dev"][s], dt(c["ngay"]), D["grp"][c["loi"]]
        first = m
        while first["thay_cho"] and not bad("doi_moi"):
            first = D["dev"][first["thay_cho"]]
        start = dt(first["ngay_hoa_don" if bad("ngay_hoa_don") else "ngay_giao"])
        new = day >= date(2026, 8, 1) or bad("hieu_luc")
        months = 24 if g == "Máy" else 12
        if new and g == "Pin":
            lim = date(2025, 7, 1)
            if start > lim or (start == lim and not bad("pin_bien")) or bad("pin_18_tat_ca"):
                months = 18
        if new and g == "Máy" and m["loai_khach"] == "Doanh nghiệp" and not bad("dn_36"):
            if m["dong_may"] != "K7" or bad("k7_loai_tru") or (m["goi_dich_vu"] == "Plus" and not bad("k7_plus")):
                months = 36
        end = add_months(start, months)
        hi = 349 if bad("dai_cu") else 339
        recall = c["loi"] == "E07" and s.startswith("K7-24-") and 300 <= int(s[-4:]) <= hi and day <= date(2026, 9, 30) and not bad("thu_hoi")
        late = (day - end).days + (1 if bad("ngay_cuoi") else 0)
        if g == "Sử dụng":
            kl, tl = "THU_PHI", 100
        elif recall or late <= 0:
            kl, tl = "MIEN_PHI", 0
        elif late <= (29 if bad("bien_30") else 30):
            kl, tl = "HO_TRO", 50
        else:
            kl, tl = "THU_PHI", 100
        tax = 8 if day <= date(2026, 9, 30) or bad("thue_ky") else 10
        x = Fr(c["cp"] * tl, 100)
        if bad("lam_tron"):
            x = Fr(math.floor(x / 1000) * 1000)
            out[c["ma"]] = (kl, int(x * (100 + tax) / 100))
        else:
            out[c["ma"]] = (kl, math.floor(x * (100 + tax) / 100 / 1000) * 1000)
    return out


def f1_out(r):
    return {"bao_hanh.json": {"yeu_cau": {k: {"ket_luan": a, "khach_tra": b} for k, (a, b) in r.items()},
                              "tong_khach_tra": sum(b for _, b in r.values()), "so_mien_phi": sum(a == "MIEN_PHI" for a, _ in r.values())}}


# ---------- f-2 đối soát cước ----------
F2 = {
    "ngay_tao": "áp giá theo ngày tạo đơn thay vì ngày lấy hàng (Hợp đồng, Điều 12)",
    "he_so": "vẫn chia 6000 sau 16/10/2026 (Phụ lục 03, Điều 1)",
    "gia_kv2": "dùng giá khu vực 2 cũ sau 16/10/2026 (Phụ lục 03, Điều 2)",
    "chuyen_kv": "không chuyển khu vực của nơi nhận theo Phụ lục 03, Điều 3",
    "canh_60": "quy đổi thể tích cả khi không cạnh nào dài hơn 60 cm (Hợp đồng, Điều 2)",
    "canh_60_bien": "coi cạnh đúng 60 cm là dài hơn 60 cm (Hợp đồng, Điều 2)",
    "tai_lieu": "quy đổi thể tích cho tài liệu (Hợp đồng, Điều 3)",
    "tai_lieu_5kg": "không quy đổi thể tích cho tài liệu cân từ 5 kg (Hợp đồng, Điều 3)",
    "nac_05": "làm tròn khối lượng lên cả kg thay vì nấc 0,5 kg (Hợp đồng, Điều 2)",
    "bien_20": "tính phụ phí khi khối lượng đúng 20 kg (Hợp đồng, Điều 5)",
    "chuyen_hoan": "không tính phí chuyển hoàn (Hợp đồng, Điều 6)",
    "loi_nvc": "vẫn tính phí chuyển hoàn khi lỗi thuộc nhà vận chuyển (Hợp đồng, Điều 6)",
    "huy": "vẫn tính cước vận đơn đã hủy (Hợp đồng, Điều 7)",
    "khoi_phuc": "coi vận đơn đã khôi phục là hủy (Hợp đồng, Điều 7)",
    "vat_ky2": "không tách VAT khỏi số tiền kỳ 2 (Ghi chú bảng kê, mục 2)",
    "dong_thay": "dùng dòng bảng kê đã bị thay (Ghi chú bảng kê, mục 3)",
    "dung_sai": "coi lệch đúng 1.000 đồng là không khớp (Hợp đồng, Điều 9)",
    "ten_gan": "tra nhầm khu vực sang nơi trùng tên ở tỉnh khác",
    "lam_tron": "làm tròn cước chiều đi trước khi tính phí chuyển hoàn (Hợp đồng, Điều 8)",
}
F2_MOVE = {"Tân Phú, Đồng Tháp": 3, "Thạnh Hóa, Tây Ninh": 3, "Bình Minh, Ninh Bình": 2}


def f2_load(d):
    vd = [{"ma": r["Mã vận đơn"], "tao": r["Ngày tạo"], "lay": r["Ngày lấy hàng"], "noi": r["Nơi nhận"], "loai": r["Loại hàng"], "can": r["Khối lượng cân (kg)"], "d": r["Dài (cm)"], "r": r["Rộng (cm)"], "c": r["Cao (cm)"]}
          for r in rows_xlsx(d / "van_don_10_2026.xlsx", "Vận đơn")]
    dc = [{"ma": r["Mã vận đơn"], "ngay": r["Ngày"], "nd": r["Nội dung"]} for r in rows_xlsx(d / "van_don_10_2026.xlsx", "Điều chỉnh")]
    kv = {r["Nơi nhận"]: r["Khu vực"] for r in rows_xlsx(d / "khu_vuc.xlsx", "Khu vực")}
    bk = [{"stt": int(r["stt"]), "ma": r["ma_van_don"], "tien": int(r["so_tien"])} for r in rows_csv(d / "bang_ke_cuoc.csv")]
    return {"vd": vd, "dc": dc, "kv": kv, "bk": bk}


def f2(D, skip=(), only=None):
    out = {}
    for v in D["vd"]:
        bad = lambda k: k in skip and only in (None, v["ma"])
        ev = [a["nd"] for a in sorted((a for a in D["dc"] if a["ma"] == v["ma"]), key=lambda a: dt(a["ngay"]))]
        life = [e for e in ev if e in ("Hủy vận đơn", "Khôi phục vận đơn")]
        off = bool(life) and (life[-1] == "Hủy vận đơn" or bad("khoi_phuc")) and not bad("huy")
        pick = dt(v["lay"])
        new = dt(v["tao"] if bad("ngay_tao") else v["lay"]) >= date(2026, 10, 16)
        noi = v["noi"]
        if bad("ten_gan"):
            noi = next((n for n in D["kv"] if n.split(",")[0] == noi.split(",")[0] and n != noi), noi)
        zone = F2_MOVE.get(noi, D["kv"][noi]) if new and not bad("chuyen_kv") else D["kv"][noi]
        w = Fr(str(v["can"]))
        side = max(v["d"], v["r"], v["c"])
        use = side > 60 or bad("canh_60") or (side == 60 and bad("canh_60_bien"))
        if v["loai"] == "Tài liệu" and not bad("tai_lieu") and (w < 5 or bad("tai_lieu_5kg")):
            use = False
        if use:
            w = max(w, Fr(v["d"] * v["r"] * v["c"], 5000 if new and not bad("he_so") else 6000))
        half = math.ceil(w) * 2 if bad("nac_05") else math.ceil(w * 2)
        a, b = {1: (22000, 2500), 2: (31500, 3800) if new and not bad("gia_kv2") else (30000, 3600), 3: (38000, 5200)}[zone]
        fee = Fr(a + b * max(0, half - 4))
        if zone == 3 and (half > 40 or (half == 40 and bad("bien_20"))):
            fee = fee * 115 / 100
        half_up = lambda x: math.floor(x / 100 + Fr(1, 2)) * 100
        ret = [e for e in ev if e.startswith("Chuyển hoàn")]
        if ret and not bad("chuyen_hoan") and ("lỗi nhà vận chuyển" not in ret[-1] or bad("loi_nvc")):
            fee = Fr(half_up(fee)) * 3 / 2 if bad("lam_tron") else fee * 3 / 2
            fee = Fr(half_up(fee))
        fee = half_up(fee)
        lines = sorted((x for x in D["bk"] if x["ma"] == v["ma"]), key=lambda x: x["stt"])
        inv = lines[0 if bad("dong_thay") else -1]["tien"]
        if pick >= date(2026, 10, 16) and not bad("vat_ky2"):
            inv = round(Fr(inv * 100, 108))
        if off:
            out[v["ma"]] = (0, 0, inv, inv, "KHONG_TINH")
            continue
        df = inv - fee
        lim = 999 if bad("dung_sai") else 1000
        out[v["ma"]] = (half / 2, fee, inv, df, "KHOP" if abs(df) <= lim else "THU_THUA" if df > 0 else "THU_THIEU")
    return out


def f2_sum(r):
    return {"Tổng cước đúng": sum(x[1] for x in r.values()), "Số tiền đề nghị hoàn": sum(x[3] for x in r.values() if x[4] in ("THU_THUA", "KHONG_TINH"))}


# ---------- f-3 thi đua ----------
F3 = {
    "quy4_he_so": "không nhân hệ số 2 cho quý 4 (Quyết định sửa đổi, Điều 1)",
    "lam_tron": "cắt bỏ phần sau hai chữ số thập phân thay vì làm tròn (Quy chế, Điều 4)",
    "bien_diem": "coi điểm đúng ngưỡng 8,00 / 9,00 là chưa đạt (Quy chế, Điều 5)",
    "chi_tieu_20": "dùng 15% cho đơn vị từ 12 người (Quyết định sửa đổi, Điều 2)",
    "thoi_vu": "tính cả lao động thời vụ vào sĩ số (Quy chế, Điều 10)",
    "si_so_du_dk": "sĩ số chỉ đếm người đủ điều kiện xét (Quy chế, Điều 10)",
    "nghi_viec": "tính cả người đã nghỉ việc vào sĩ số (Quy chế, Điều 10)",
    "dieu_dong": "xét theo đơn vị ban đầu, bỏ qua điều động (Quy chế, Điều 10)",
    "dieu_dong_sau": "tính cả điều động có hiệu lực sau 31/12/2026 (Quy chế, Điều 10)",
    "dieu_dong_thu_hoi": "tính cả điều động đã thu hồi (Quy chế, Điều 10)",
    "don_vi_nghi": "coi số buổi nghỉ từ tháng 7 là số ngày (Thông báo chấm công)",
    "bien_nghi": "loại người nghỉ không phép đúng 3 ngày (Quy chế, Điều 3)",
    "ky_luat_huy": "vẫn tính quyết định kỷ luật đã bị hủy (Quy chế, Điều 3)",
    "nhac_nho": "coi nhắc nhở là kỷ luật (Quy chế, Điều 10)",
    "ky_luat_2025": "tính cả quyết định kỷ luật ký năm 2025 (Quy chế, Điều 3)",
    "vao_muon": "loại hẳn người vào làm 02/04–01/07/2026 (Quyết định sửa đổi, Điều 3)",
    "tap_doan": "không cho người điều chuyển tập đoàn xét CSTD (Quyết định sửa đổi, Điều 3)",
    "cstd_vao_muon": "cho người vào làm sau 01/04/2026 xét CSTD (Quyết định sửa đổi, Điều 3)",
    "hoa_diem": "bằng điểm thì xếp theo ngày vào làm, bỏ qua điểm quý 4 (Quy chế, Điều 7)",
}


def f3_load(d):
    nv = [{"ma": r["Mã NV"], "ten": r["Họ tên"], "dv": r["Đơn vị ban đầu"], "vao": r["Ngày vào làm"], "nguon": r["Nguồn"], "hd": r["Hợp đồng"], "nghi": r["Ngày nghỉ việc"] or "", "q": [r["Quý 1"], r["Quý 2"], r["Quý 3"], r["Quý 4"]]}
          for r in rows_xlsx(d / "nhan_su_2026.xlsx", "Nhân sự")]
    dd = [{"ma": r["Mã NV"], "den": r["Đến đơn vị"], "ngay": r["Ngày hiệu lực"], "tt": r["Tình trạng"]} for r in rows_xlsx(d / "nhan_su_2026.xlsx", "Điều động")]
    kp = [{"ma": r["ma_nv"], "thang": int(r["thang"]), "sl": float(r["so_luong"])} for r in rows_csv(d / "nghi_khong_phep.csv")]
    kl = [{"so": r["so_qd"], "ngay": r["ngay_ky"], "ma": r["ma_nv"], "nd": r["noi_dung"]} for r in rows_csv(d / "quyet_dinh_ky_luat.csv")]
    return {"nv": nv, "dd": dd, "kp": kp, "kl": kl}


def f3(D, skip=(), only=None):
    info = {}
    for p in D["nv"]:
        bad = lambda k: k in skip and only in (None, p["ma"])
        w = [1, 1, 1, 1 if bad("quy4_he_so") else 2]
        got = [(Fr(str(x)), k) for x, k in zip(p["q"], w) if x is not None]
        raw = sum(x * k for x, k in got) / sum(k for _, k in got) * 100
        diem = math.floor(raw) if bad("lam_tron") else math.floor(raw + Fr(1, 2))
        unit = p["dv"]
        for m in sorted((m for m in D["dd"] if m["ma"] == p["ma"]), key=lambda m: dt(m["ngay"])):
            if bad("dieu_dong"):
                break
            if (m["tt"] == "Thu hồi" and not bad("dieu_dong_thu_hoi")) or (dt(m["ngay"]) > date(2026, 12, 31) and not bad("dieu_dong_sau")):
                continue
            unit = m["den"]
        gone = bool(p["nghi"]) and dt(p["nghi"]) <= date(2026, 12, 31)
        nghi = sum(Fr(str(k["sl"])) / (2 if k["thang"] >= 7 and not bad("don_vi_nghi") else 1) for k in D["kp"] if k["ma"] == p["ma"])
        mine = [k for k in D["kl"] if k["ma"] == p["ma"]]
        dead = {re.search(r"KL-\d+", k["nd"]).group(0) for k in mine if k["nd"].startswith(("Hủy", "Thay"))}
        act = [k for k in mine if not k["nd"].startswith("Hủy") and (k["so"] not in dead or bad("ky_luat_huy"))
               and (dt(k["ngay"]).year == 2026 or bad("ky_luat_2025")) and ("nhắc nhở" not in k["nd"].lower() or bad("nhac_nho"))]
        vao = dt(p["vao"])
        ok_base = not gone and p["hd"] == "Chính thức" and (nghi < 3 or (nghi == 3 and not bad("bien_nghi"))) and not act
        ld = ok_base and vao <= (date(2026, 4, 1) if bad("vao_muon") else date(2026, 7, 1))
        cs = ld and (vao <= date(2026, 4, 1) or (p["nguon"] == "Điều chuyển tập đoàn" and not bad("tap_doan")) or bad("cstd_vao_muon"))
        e = 1 if bad("bien_diem") else 0
        info[p["ma"]] = {"diem": diem, "dv": unit, "gone": gone and not bad("nghi_viec"), "hd": p["hd"] == "Chính thức" or bad("thoi_vu"), "dk": ld or not bad("si_so_du_dk"),
                         "ld": ld and diem >= 800 + e, "cs": cs and diem >= 900 + e, "key": (-diem, 0 if bad("hoa_diem") else -Fr(str(p["q"][3] or 0)), vao)}
    units, res = {}, {k: "LDTT" if v["ld"] else "KHONG" for k, v in info.items()}
    for u in sorted({v["dv"] for v in info.values()}):
        n = sum(v["dv"] == u and not v["gone"] and v["hd"] and v["dk"] for v in info.values())
        pct = 20 if n >= 12 and not ("chi_tieu_20" in skip and only in (None, u)) else 15
        quota = max(1, n * pct // 100)
        units[u] = (n, quota)
        for k in sorted((k for k, v in info.items() if v["dv"] == u and v["cs"]), key=lambda k: info[k]["key"])[:quota]:
            res[k] = "CSTD"
    return {**{k: (info[k]["diem"], res[k]) for k in info}, **{"ĐV " + u: x for u, x in units.items()}}


def f3_out(r):
    return {"thi_dua.json": {"nhan_vien": {k: {"diem_nam": a / 100, "danh_hieu": b} for k, (a, b) in r.items() if not k.startswith("ĐV ")},
                             "don_vi": {k[3:]: {"si_so": a, "chi_tieu": b} for k, (a, b) in r.items() if k.startswith("ĐV ")}}}


# ---------- s-1 phiếu nhập kho (đọc từ mô tả những gì được vẽ trên trang) ----------
S1 = {
    "chua_co_nhay": "dùng số cũ dù chỗ chữa có ký nháy (Quy định, Điều 4)",
    "chua_khong_nhay": "dùng số mới dù chỗ chữa không có ký nháy (Quy định, Điều 4)",
    "ngay_co_nhay": "dùng ngày cũ dù chỗ chữa ngày có ký nháy (Quy định, Điều 4)",
    "ngay_khong_nhay": "dùng ngày mới dù chỗ chữa ngày không ký nháy (Quy định, Điều 4)",
    "dau_huy": "vẫn ghi sổ phiếu có dấu ĐÃ HỦY (Quy định, Điều 2)",
    "ten_khong_ky": "coi tên in dưới ô ký là chữ ký (Quy định, Điều 3)",
    "kcs_tu_1510": "không đòi chữ ký KCS từ 15/10/2026 (Thông báo 27, mục 1)",
    "kcs_truoc_1510": "đòi chữ ký KCS cả trước 15/10/2026 (Thông báo 27, mục 1)",
    "vpp_mien": "đòi chữ ký KCS cho phiếu văn phòng phẩm (Thông báo 27, mục 2)",
    "vpp_100": "miễn KCS cho phiếu văn phòng phẩm có dòng từ 100 (Thông báo 27, mục 2)",
    "tich_gach": "vẫn tính dấu tích đã bị gạch bỏ (Quy định, Điều 5)",
    "khong_dat": "nhập cả dòng Không đạt (Quy định, Điều 5)",
    "quet_hai_lan": "dùng bản quét thiếu chữ ký (Quy định, Điều 6)",
    "quy_doi": "không đổi thùng giấy ra ream (Quy định, Điều 8)",
    "chung_tu": "lấy số chứng từ thay vì số thực nhận (Quy định, Điều 5)",
}


def s1(P, skip=(), only=None):
    out, tot, by = {}, {}, {}
    for p in P["pages"]:
        by.setdefault(p["so"], []).append(p)
    for so in sorted(by):
        bad = lambda k: k in skip and only in (None, so)
        n = lambda p: sum(bool(x) for x in p["ky"].values())
        p = (min if bad("quet_hai_lan") else max)(by[so], key=n)

        def val(c, yes, no):
            if not isinstance(c, dict):
                return c
            use = c["nhay"]
            if use and bad(yes) or not use and bad(no):
                use = not use
            return c["moi" if use else "cu"]
        day = dt(val(p["ngay"], "ngay_co_nhay", "ngay_khong_nhay"))
        sign = lambda k: bool(p["ky"][k]) or bad("ten_khong_ky")
        ls = [(x["ma"], x["dvt"], x["ct"] if bad("chung_tu") else val(x["tn"], "chua_co_nhay", "chua_khong_nhay"),
               "D" if x["dat"] == 1 or (x["dat"] == -1 and bad("tich_gach")) else "K" if x["kd"] == 1 else "") for x in p["dong"]]
        need = day >= date(2026, 10, 15) and not bad("kcs_tu_1510") or bad("kcs_truoc_1510")
        if need and all(x[0].startswith("VP-") for x in ls) and not bad("vpp_mien") and (all(x[2] < 100 for x in ls) or bad("vpp_100")):
            need = False
        if "ĐÃ HỦY" in p["dau"] and not bad("dau_huy"):
            r = "HUY"
        elif not date(2026, 10, 1) <= day <= date(2026, 10, 31):
            r = "NGOAI_KY"
        elif not sign("thu_kho") or (need and not sign("kcs")) or any(x[3] == "" for x in ls):
            r = "TRA_LAI"
        else:
            r = "GHI_SO"
        q = {}
        if r == "GHI_SO":
            for ma, dvt, sl, kq in ls:
                if kq == "D" or bad("khong_dat"):
                    k = sl * (5 if dvt == "thùng" and not bad("quy_doi") else 1)
                    q[ma] = q.get(ma, 0) + k
                    tot[ma] = tot.get(ma, 0) + k
        out[so] = (r, tuple(sorted(q.items())))
    return out


def s1_out(r):
    tot = {}
    for _, q in r.values():
        for k, v in q:
            tot[k] = tot.get(k, 0) + v
    return {"nhap_kho.json": {"phieu": {k: v[0] for k, v in r.items()}, "nhap_kho": dict(sorted(tot.items()))}}


# ---------- w-1 hoàn học phí ----------
W1 = {
    "o_trang_thai": "tin ô Trạng thái thay vì dòng nhật ký mới nhất (Quy định, Điều 2)",
    "ngoai_dot": "xử lý cả yêu cầu nộp ngoài tháng 10/2026 (Quy định, Điều 1)",
    "bien_7": "coi nộp trước đúng 7 ngày là dưới 7 ngày (Quy định, Điều 3)",
    "tb09_90": "vẫn hoàn 80% cho yêu cầu nộp từ 15/10/2026 (Thông báo TB-09, mục 1)",
    "tb06_85": "dùng mức 85% của thông báo đã bị thay (TB-06, bị TB-09 thay)",
    "tb09_buoi": "vẫn cho tối đa 3 buổi với yêu cầu nộp từ 15/10/2026 (Thông báo TB-09, mục 2)",
    "suc_khoe": "bỏ qua diện sức khỏe có giấy hợp lệ (Quy định, Điều 4)",
    "giay_30": "không nhận giấy cấp đúng 30 ngày trước ngày nộp (Quy định, Điều 4)",
    "giay_cu": "nhận giấy cấp quá 30 ngày (Quy định, Điều 4)",
    "giay_ten": "nhận giấy đứng tên người khác (Quy định, Điều 4)",
    "cap_toc": "áp dụng diện sức khỏe cho lớp cấp tốc (Quy định, Điều 4)",
    "uu_dai": "tính trên học phí niêm yết, không trừ ưu đãi (Quy định, Điều 9)",
    "giao_trinh": "không trừ tiền giáo trình đã nhận (Quy định, Điều 5)",
    "lam_tron": "không làm tròn xuống nghìn đồng (Quy định, Điều 5)",
}


def w1(D, skip=(), only=None):
    out = {}
    for r in D["yc"]:
        bad = lambda k: k in skip and only in (None, r["ma"])
        last = max(r["nhat_ky"], key=lambda x: (dt(x[0].split(" ")[0]), x[0].split(" ")[1]))[2]
        wait = r["tt"] == "Chờ xử lý" if bad("o_trang_thai") else last.endswith("chờ xử lý")
        nop, kg = dt(r["nop"]), dt(r["kg"])
        if not wait or (not date(2026, 10, 1) <= nop <= date(2026, 10, 31) and not bad("ngoai_dot")):
            continue
        new = nop >= date(2026, 10, 15)
        ok = False
        for _, txt in r["tep"]:
            m = re.search(r"Họ tên người bệnh: (.+)\n[\s\S]*Ngày cấp: (\S+)", txt)
            if m and r["ly_do"] == "Sức khỏe":
                age = (nop - dt(m.group(2))).days
                ok = ok or ((m.group(1).strip() == r["ten"] or bad("giay_ten")) and (0 <= age <= (29 if bad("giay_30") else 30) or bad("giay_cu")))
        if (r["loai"] == "Cấp tốc" and not bad("cap_toc")) or bad("suc_khoe"):
            ok = False
        gap = (kg - nop).days
        if ok or gap >= (8 if bad("bien_7") else 7):
            pct = 100
        elif gap > 0:
            pct = 85 if bad("tb06_85") and new else 90 if new and not bad("tb09_90") else 80
        else:
            pct = 50 if r["buoi"] <= (2 if new and not bad("tb09_buoi") else 3) else None
        if pct is None:
            out[r["ma"]] = ("TU_CHOI", "QUA_SO_BUOI")
            continue
        x = Fr((r["hoc_phi"] - (0 if bad("uu_dai") else r["uu_dai"])) * pct, 100) - (180000 if r["gt"] == "Đã nhận" and not bad("giao_trinh") else 0)
        out[r["ma"]] = ("HOAN", int(x) if bad("lam_tron") else math.floor(x / 1000) * 1000)
    return out


# ---------- w-2 rà soát tài khoản ----------
W2 = {
    "o_trang_thai": "tin ô Trạng thái thay vì dòng nhật ký mới nhất (Quy định, Điều 2)",
    "he_thong": "xử lý cả tài khoản hệ thống ngoài phạm vi (Quy định, Điều 1)",
    "huy_nghi_viec": "khóa người đã được hủy quyết định nghỉ việc (Quy định, Điều 3)",
    "nghi_viec_sau": "khóa người nghỉ việc sau 30/11/2026 (Quy định, Điều 3)",
    "nghi_viec_bien": "bỏ qua người nghỉ việc đúng 30/11/2026 (Quy định, Điều 3)",
    "bien_90": "coi đúng 90 ngày là quá 90 ngày (Quy định, Điều 4)",
    "qt_60": "vẫn dùng 90 ngày cho vai trò Quản trị (Thông báo 45, mục 1)",
    "qt_60_bien": "coi đúng 60 ngày là quá 60 ngày (Thông báo 45, mục 1)",
    "dong_bo": "lấy hoạt động đồng bộ tự động làm lần đăng nhập cuối (Quy định, Điều 8)",
    "vang_dai": "khóa người đang nghỉ thai sản hoặc đi học (Quy định, Điều 5)",
    "vang_da_het": "coi kỳ nghỉ đã kết thúc là còn hiệu lực (Quy định, Điều 5)",
    "ha_quyen": "giữ nguyên quyền Quản trị của người vắng dài hạn (Thông báo 45, mục 2)",
    "dich_vu": "áp quy tắc 90 ngày cho tài khoản dịch vụ (Quy định, Điều 6)",
    "phieu_cu": "dùng phiếu gia hạn cũ hơn (Quy định, Điều 6)",
    "phieu_bien": "coi phiếu hết hạn đúng 30/11/2026 là đã hết hạn (Quy định, Điều 6)",
}


def w2(D, hr, skip=(), only=None):
    T, out = date(2026, 11, 30), {}
    for a in D["tk"]:
        bad = lambda k: k in skip and only in (None, a["ma"])
        if a["he_thong"] not in ("Kế toán", "Nhân sự") and not bad("he_thong"):
            continue
        last = max(a["nhat_ky"], key=lambda x: (dt(x[0].split(" ")[0]), x[0].split(" ")[1]))[2]
        locked = a["tt"] == "Đã khóa" if bad("o_trang_thai") else last.startswith("Khóa")
        if locked:
            out[a["ma"]] = ("DA_KHOA", "")
            continue
        mine = [h for h in hr if h["ma_nv"] == a["ma_nv"]] if a["ma_nv"] else []
        killed = {re.search(r"NS-\d+", h["ghi_chu"]).group(0) for h in mine if h["loai"] == "Hủy quyết định"}
        mine = [h for h in mine if h["so_qd"] not in killed or bad("huy_nghi_viec")]
        quit_ = any(h["loai"] == "Nghỉ việc" and (dt(h["tu_ngay"]) < T or (dt(h["tu_ngay"]) == T and not bad("nghi_viec_bien")) or bad("nghi_viec_sau")) for h in mine)
        away = any(h["loai"] in ("Nghỉ thai sản", "Đi học dài hạn") and dt(h["tu_ngay"]) <= T and (dt(h["den_ngay"]) >= T or bad("vang_da_het")) for h in mine)
        idle = (T - dt(a["hoat_dong"] if bad("dong_bo") else a["dang_nhap"])).days
        lim = 60 if a["vai_tro"] == "Quản trị" and not bad("qt_60") else 90
        old = idle > lim or (idle == 90 == lim and bad("bien_90")) or (idle == 60 == lim and bad("qt_60_bien"))
        if a["loai"] == "Dịch vụ" and not bad("dich_vu"):
            ph = sorted((dt(re.search(r"Ngày lập: (\S+)", t).group(1)), dt(re.search(r"Gia hạn đến hết ngày: (\S+)", t).group(1))) for _, t in a["tep"])
            end = ph[0 if bad("phieu_cu") else -1][1]
            r = ("KHOA", "HET_HAN") if end < T or (end == T and bad("phieu_bien")) else ("GIU", "")
        elif quit_:
            r = ("KHOA", "NGHI_VIEC")
        elif old and away and not bad("vang_dai"):
            r = ("HA_QUYEN", "Xem") if a["vai_tro"] == "Quản trị" and not bad("ha_quyen") else ("GIU", "")
        elif old:
            r = ("KHOA", "KHONG_SU_DUNG")
        else:
            r = ("GIU", "")
        out[a["ma"]] = r
    return out


def diff(a, b):
    return sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))
