# h-2: kết luận mẫu nước tháng 11/2026
import csv, datetime as dt, io, random
from decimal import Decimal as D, ROUND_HALF_UP
from common import *
R = random.Random(2202)
t = fresh("h-2"); fd = t / "environment" / "files"
T = lambda d, h, m=0, mo=11: dt.datetime(2026, mo, d, h, m)
CT = ["PH", "DO_DUC", "CLO_DU", "AMONI", "NITRAT", "ASEN", "MANGAN", "ECOLI"]
DV = {"PH": "-", "DO_DUC": "NTU", "CLO_DU": "mg/L", "AMONI": "mg/L", "NITRAT": "mg/L", "ASEN": "mg/L", "MANGAN": "mg/L", "ECOLI": "CFU/100mL"}
mau, kq = {}, {}   # kq[mã] = [(chỉ tiêu, loại đo, giá trị chuỗi, đơn vị)]
def f(v): return str(v).replace(".", ",")
def base(ng):
    o = {"PH": D(R.randint(66, 80)) / 10, "DO_DUC": D(R.randint(3, 17)) / 10, "CLO_DU": D(R.randint(30, 85)) / 100, "AMONI": D(R.randint(4, 24)) / 100, "NITRAT": D(R.randint(3, 38)),
         "ASEN": D(R.randint(1, 8)) / 1000, "MANGAN": D(R.randint(1, 8)) / 100, "ECOLI": 0}
    if ng == "Giếng khoan": o.pop("CLO_DU")
    return o
DD = {"Nước máy đô thị": ["Trạm bơm Phú Hoà", "Trường THCS Lê Lợi", "Chợ Bến Đá", "Chung cư Hoa Sen", "Bệnh viện Đa khoa số 3", "UBND phường Tân An", "Khu dân cư Bình Minh"],
      "Giếng khoan": ["Hộ ông Trần Lực", "Trại giống Cẩm Lệ", "Hộ bà Nguyễn Thị Sáu", "Xưởng mộc Đại Thành", "Hộ ông Lê Văn Tám", "Trang trại Hồng Phát"],
      "Trạm cấp nước nông thôn": ["Trạm xã Long Hoà", "Trạm xã Tân Phước", "Trạm xã An Khê", "Trạm xã Bình Thuận", "Trạm xã Mỹ Lộc", "Trạm xã Hưng Thạnh"]}
def add(i, ng, lay, gio=5, nd=4.5, over=None, runs=None, thieu=(), dot=None, diem=None):
    ma = f"M26-{i:03d}"
    nhan = lay + dt.timedelta(minutes=int(gio * 60))
    mau[ma] = dict(ng=ng, diem=diem or R.choice(DD[ng]), lay=lay, nhan=nhan, nd=nd, dot=dot or (1 if nhan < T(15, 0) else 2))
    b = base(ng); b.update(over or {})
    L = []
    for c, v in b.items():
        if c in thieu: continue
        if runs and c in runs: L += [(c,) + r for r in runs[c]]
        else: L.append((c, "Chính", f(v), DV[c]))
    kq[ma] = L
M, G, N = DD
add(301, M, T(3, 8), over={"DO_DUC": D("2.0")})                                    # đúng giới hạn: đạt
add(302, G, T(3, 9, 30), over={"MANGAN": D("0.18")})                               # trước 15/11: vượt 0,10
add(303, N, T(4, 7), over={"DO_DUC": D("3.4")})                                    # trước 15/11: vượt
add(304, M, T(4, 10), runs={"ASEN": [("Chính", "10,4", "µg/L")]})                  # 0,0104 -> 0,010 đạt
add(305, G, T(5, 8), over={"AMONI": D("0.86")})                                    # giếng: 1,00 -> đạt
add(306, M, T(5, 9), nd=8.0)                                                       # đúng 8,0 vẫn nhận
add(307, N, T(5, 13), nd=8.6, over={"ECOLI": 4})                                   # nhiệt độ -> lấy lại
add(308, M, T(6, 8), gio=24)                                                       # đúng 24 giờ -> vẫn nhận
add(309, G, T(6, 15), gio=25.5)                                                    # quá 24 giờ
add(310, M, T(9, 8), runs={"DO_DUC": [("Chính", "2,3", "NTU"), ("Lặp", "1,8", "NTU")]})   # tb 2,05 -> 2,1 vượt
add(311, N, T(9, 9), runs={"ASEN": [("Chính", "0,014", "mg/L"), ("Thay thế", "0,006", "mg/L")]})  # thay thế -> đạt
add(312, M, T(9, 14), over={"CLO_DU": D("0.14")})                                  # clo dư thấp hơn mức dưới
add(313, G, T(10, 8), runs={"NITRAT": [("Chính", "12,1", "mg N/L")]})              # x4,43 = 53,6 vượt
add(314, M, T(10, 9), runs={"ASEN": [("Chính", "<5", "µg/L"), ("Lặp", "18", "µg/L")]})    # (2,5+18)/2=10,25 -> 0,010 đạt
add(315, N, T(10, 15), thieu=("ECOLI",))                                           # thiếu kết quả bắt buộc
add(316, M, T(11, 8), runs={"ECOLI": [("Chính", "0", "CFU/100mL"), ("Lặp", "1", "CFU/100mL")]})   # một lần khác 0
add(317, G, T(11, 9))
add(318, M, T(12, 7), over={"PH": D("8.5"), "NITRAT": D("50")})                    # đúng biên
add(319, N, T(12, 10), over={"AMONI": D("0.86"), "DO_DUC": D("2.6")})              # hai chỉ tiêu vượt
add(320, M, T(13, 8), over={"ASEN": D("0.013"), "ECOLI": 7})
add(321, N, T(14, 21), gio=11.5, over={"DO_DUC": D("4.2")})                        # lấy 14/11, nhận 15/11: giới hạn cũ -> vượt
add(322, G, T(14, 20), gio=13, over={"MANGAN": D("0.27")})                         # như trên
add(323, N, T(15, 6), over={"DO_DUC": D("4.8")})                                   # giới hạn mới -> đạt
add(324, G, T(16, 8), over={"MANGAN": D("0.27")})                                  # mới -> đạt
add(325, M, T(16, 9), over={"DO_DUC": D("3.1")})                                   # nước máy không đổi -> vượt
add(326, N, T(17, 8), over={"MANGAN": D("0.16")})                                  # mangan mới chỉ cho giếng -> vượt
add(327, G, T(18, 8), over={"DO_DUC": D("2.9")})                                   # độ đục mới chỉ cho NT -> vượt
add(328, N, T(18, 9), runs={"DO_DUC": [("Chính", "5,3", "NTU"), ("Lặp", "4,7", "NTU")]})  # 5,0 -> đạt
add(329, G, T(19, 8), runs={"MANGAN": [("Chính", "340", "µg/L"), ("Lặp", "0,27", "mg/L")]})  # 0,305 -> 0,31 vượt
add(330, N, T(19, 10), gio=27, over={"DO_DUC": D("4.4")})                          # 30 giờ chỉ từ 01/01/2027
add(331, M, T(20, 8), runs={"PH": [("Chính", "8,7", "-"), ("Lặp", "8,8", "-"), ("Thay thế", "7,4", "-")]})
add(332, G, T(21, 8), runs={"NITRAT": [("Chính", "11,3", "mg N/L")]})              # 50,06 -> 50 đạt
add(333, M, T(23, 8), over={"CLO_DU": D("1.00")})
add(334, N, T(24, 8), runs={"ASEN": [("Chính", "0,012", "mg/L"), ("Lặp", "0,009", "mg/L")]})  # 0,0105 -> 0,011 vượt
add(335, M, T(25, 8))
add(336, G, T(26, 8), runs={"ASEN": [("Chính", "<0,005", "mg/L")]}, over={"AMONI": D("1.04")})   # vượt amoni giếng
add(901, M, T(7, 9), over={"ASEN": D("0.050")}, diem="Mẫu kiểm soát"); add(902, N, T(20, 9), over={"ECOLI": 90}, diem="Mẫu kiểm soát")

# ---- lời giải của bộ sinh
def gioihan(ng, lay, moi=True):
    g = {"PH": ("6.0", "8.5"), "DO_DUC": (None, "2.0"), "CLO_DU": ("0.20", "1.00"), "AMONI": (None, "0.30"), "NITRAT": (None, "50"), "ASEN": (None, "0.010"), "MANGAN": (None, "0.10")}
    if ng == G: g.pop("CLO_DU"); g["AMONI"] = (None, "1.00")
    if moi and lay >= T(15, 0):
        if ng == N: g["DO_DUC"] = (None, "5.0")
        if ng == G: g["MANGAN"] = (None, "0.30")
    return g
def val(s, dv, c):
    duoi = s.startswith("<"); v = D(s.lstrip("<").replace(",", "."))
    if duoi: v /= 2
    if dv == "µg/L": v /= 1000
    if dv == "mg N/L": v *= D("4.43")
    return v
def ket(ma, moi=lambda lay: True):
    m = mau[ma]
    if m["nd"] > 8 or (m["nhan"] - m["lay"]) > dt.timedelta(hours=24) or not {"ASEN", "ECOLI"} <= {r[0] for r in kq[ma]}: return ["LAY_LAI", []]
    vuot = []
    gh = gioihan(m["ng"], m["lay"], moi(m["lay"]))
    for c in CT:
        L = [r for r in kq[ma] if r[0] == c]
        if any(r[1] == "Thay thế" for r in L): L = [r for r in L if r[1] == "Thay thế"]
        if c == "ECOLI":
            if any(r[2] != "0" for r in L): vuot.append(c)
        elif c in gh and L:
            lo, hi = gh[c]
            v = (sum(val(r[2], r[3], c) for r in L) / len(L)).quantize(D(hi), ROUND_HALF_UP)
            if v > D(hi) or (lo and v < D(lo)): vuot.append(c)
    return ["KHONG_DAT" if vuot else "DAT", vuot]
gold = {m: ket(m) for m in mau if mau[m]["diem"] != "Mẫu kiểm soát"}

# ---- tài liệu
pdf(fd / "quy_dinh_05_danh_gia_mau_nuoc.pdf", [
    ("c", "TRUNG TÂM KIỂM NGHIỆM NƯỚC SINH HOẠT"), ("t1", "QUY ĐỊNH SỐ 05/QĐ-KN<br/>Đánh giá mẫu nước sinh hoạt"), ("c", "Ban hành ngày 10/01/2026, áp dụng từ ngày 15/01/2026"),
    ("h", "Điều 1. Phạm vi"), ("p", "Quy định này dùng để kết luận từng mẫu nước gửi về Trung tâm. Mẫu có điểm lấy là “Mẫu kiểm soát” chỉ dùng để kiểm tra nội bộ, không được kết luận và không ghi vào bất kỳ báo cáo nào."),
    ("h", "Điều 2. Các mức kết luận"),
    ("p", "1. <b>LAY_LAI</b>: mẫu không đủ điều kiện theo Điều 3, phải lấy lại. Khi đó không xét các chỉ tiêu."),
    ("p", "2. <b>KHONG_DAT</b>: mẫu đủ điều kiện và có ít nhất một chỉ tiêu không đáp ứng Điều 4."),
    ("p", "3. <b>DAT</b>: các trường hợp còn lại."),
    ("h", "Điều 3. Điều kiện của mẫu"), ("p", "1. Mẫu phải lấy lại nếu rơi vào một trong các trường hợp:"),
    ("li", "a) nhiệt độ bảo quản lúc nhận trên 8,0 °C;"), ("li", "b) thời gian từ lúc lấy đến lúc nhận mẫu trên 24 giờ;"), ("li", "c) không có kết quả nào của Asen hoặc không có kết quả nào của E. coli."),
    ("p", "2. Mẫu đúng 8,0 °C hoặc đúng 24 giờ vẫn được nhận. Thiếu kết quả của chỉ tiêu khác không ảnh hưởng đến kết luận."),
    ("h", "Điều 4. Giới hạn"), ("p", "Giá trị bằng đúng giới hạn là đáp ứng."),
    ("tb", [["Mã chỉ tiêu", "Tên", "Đơn vị", "Nước máy đô thị", "Giếng khoan", "Trạm cấp nước nông thôn"],
            ["PH", "pH", "-", "6,0 đến 8,5", "6,0 đến 8,5", "6,0 đến 8,5"], ["DO_DUC", "Độ đục", "NTU", "không quá 2,0", "không quá 2,0", "không quá 2,0"],
            ["CLO_DU", "Clo dư tự do", "mg/L", "0,20 đến 1,00", "không áp dụng", "0,20 đến 1,00"], ["AMONI", "Amoni", "mg/L", "không quá 0,30", "không quá 1,00", "không quá 0,30"],
            ["NITRAT", "Nitrat (tính theo NO3)", "mg/L", "không quá 50", "không quá 50", "không quá 50"], ["ASEN", "Asen", "mg/L", "không quá 0,010", "không quá 0,010", "không quá 0,010"],
            ["MANGAN", "Mangan", "mg/L", "không quá 0,10", "không quá 0,10", "không quá 0,10"], ["ECOLI", "E. coli", "CFU/100 mL", "0", "0", "0"]], [62, 92, 62, 88, 88, 92]),
    ("h", "Điều 5. Cách tính giá trị để so với giới hạn"),
    ("p", "1. Đổi về đơn vị của bảng tại Điều 4: 1 mg/L = 1000 µg/L; nitrat ghi theo nitơ (mg N/L) thì nhân với 4,43."),
    ("p", "2. Kết quả ghi dạng “&lt;a” (dưới ngưỡng phát hiện a) được tính bằng một nửa của a."),
    ("p", "3. Loại đo “Chính” và “Lặp” của cùng một chỉ tiêu: lấy trung bình cộng. Nếu có loại đo “Thay thế” thì chỉ dùng kết quả “Thay thế”, bỏ mọi kết quả khác của chỉ tiêu đó."),
    ("p", "4. Sau các bước trên mới làm tròn, đến đúng số chữ số thập phân của giới hạn ghi tại Điều 4 (nửa đơn vị trở lên làm tròn lên), rồi so với giới hạn. Không làm tròn ở bước trung gian."),
    ("p", "5. Riêng E. coli không lấy trung bình: có bất kỳ kết quả nào được dùng khác 0 là không đáp ứng."),
])
docx(fd / "cong_van_31_bo_sung.docx", [
    ("c", "TRUNG TÂM KIỂM NGHIỆM NƯỚC SINH HOẠT"), ("t1", "CÔNG VĂN SỐ 31/KN"), ("c", "Ngày 12/11/2026 - V/v điều chỉnh một số giới hạn của Quy định 05/QĐ-KN"),
    ("p", "Kính gửi: các tổ nhận mẫu, tổ phân tích và tổ báo cáo."),
    ("p", "Trung tâm điều chỉnh Quy định 05/QĐ-KN như sau:"),
    ("p", "1. Tại Điều 4, giới hạn độ đục đối với trạm cấp nước nông thôn là không quá 5,0 NTU. Hai loại nguồn còn lại giữ nguyên."),
    ("p", "2. Tại Điều 4, giới hạn mangan đối với giếng khoan là không quá 0,30 mg/L. Hai loại nguồn còn lại giữ nguyên."),
    ("p", "3. Tại điểm b khoản 1 Điều 3, thời gian đối với trạm cấp nước nông thôn là 30 giờ."),
    ("p", "Mục 1 và mục 2 áp dụng cho mẫu có thời điểm lấy mẫu từ 00:00 ngày 15/11/2026. Mục 3 áp dụng cho mẫu có thời điểm lấy mẫu từ 00:00 ngày 01/01/2027."),
    ("p", "Mẫu lấy trước các mốc trên vẫn áp dụng quy định cũ, kể cả khi được nhận hoặc phân tích sau mốc."),
    ("c", "GIÁM ĐỐC (đã ký) Đinh Thị Hải Yến")])
hd = ["Mã mẫu", "Loại nguồn", "Điểm lấy", "Lúc lấy mẫu", "Lúc nhận mẫu", "Nhiệt độ lúc nhận (°C)"]
rr = lambda d: [[m, v["ng"], v["diem"], v["lay"], v["nhan"], v["nd"]] for m, v in sorted(mau.items(), key=lambda x: x[1]["nhan"]) if v["dot"] == d]
for m in mau.values():
    if m["nd"] == 4.5: m["nd"] = R.randint(30, 74) / 10
xlsx(fd / "so_nhan_mau.xlsx", {"Đợt 1": (["Sổ nhận mẫu tháng 11/2026 - đợt 1"], hd, rr(1), ["Các mẫu nhận từ 15/11/2026 ghi ở sheet Đợt 2."], [11, 26, 28, 18, 18, 14]),
                                "Đợt 2": (["Sổ nhận mẫu tháng 11/2026 - đợt 2"], hd, rr(2), [], [11, 26, 28, 18, 18, 14])})
allr = [(m,) + r for m in mau for r in kq[m]]
first = [r for r in allr if r[2] == "Chính"]; later = [r for r in allr if r[2] != "Chính"]
R.shuffle(first); lap = [r for r in later if r[2] == "Lặp"]; tt = [r for r in later if r[2] == "Thay thế"]
s = io.StringIO(); c = csv.writer(s, delimiter=";", lineterminator="\n"); c.writerow(["ma_mau", "chi_tieu", "loai_do", "gia_tri", "don_vi"])
for r in first + lap + tt: c.writerow(r)
w(fd / "ket_qua_do.csv", s.getvalue())
w(t / "instruction.md", """Trung tâm Kiểm nghiệm nước sinh hoạt cần kết luận các mẫu nước nhận trong tháng 11/2026. Tài liệu trong `/app/files/`:

- `quy_dinh_05_danh_gia_mau_nuoc.pdf`: quy định đánh giá; `cong_van_31_bo_sung.docx`: công văn điều chỉnh.
- `so_nhan_mau.xlsx`: sổ nhận mẫu; `ket_qua_do.csv`: kết quả đo (phân cách `;`, dấu thập phân là dấu phẩy).

Ghi `/app/output/ket_luan.json`:

```json
{
  "mau": [{"ma_mau": "M26-...", "ket_luan": "DAT" | "KHONG_DAT" | "LAY_LAI", "khong_dap_ung": ["<mã chỉ tiêu>", ...]}, ...],
  "tong_hop": {"DAT": <số mẫu>, "KHONG_DAT": <số mẫu>, "LAY_LAI": <số mẫu>}
}
```

`khong_dap_ung` liệt kê đủ mã các chỉ tiêu không đáp ứng giới hạn (thứ tự tuỳ ý); mẫu `DAT` và `LAY_LAI` ghi mảng rỗng. Mỗi mẫu cần kết luận xuất hiện đúng một lần. Không sửa tệp trong `/app/files/`.
""")
w(t / "task.toml", toml("h-2")); env_plain(t)
tests(t, {"bang": gold}, '''
o = jload("/app/output/ket_luan.json")
o = o if isinstance(o, dict) else {}
got = {}
for r in o.get("mau") if isinstance(o.get("mau"), list) else []:
    if isinstance(r, dict):
        got.setdefault(nz(r.get("ma_mau")).upper(), []).append(r)
for ma, (kl, v) in gold["bang"].items():
    r = got.get(ma, [])
    d = r[0].get("khong_dap_ung") if len(r) == 1 else None
    ok = len(r) == 1 and nz(r[0].get("ket_luan")).upper() == kl and isinstance(d, list) and sorted(nz(x).upper() for x in d) == sorted(v)
    g.check(ma, ok, required=True, note="" if ok else str(r)[:200])
th = o.get("tong_hop") if isinstance(o.get("tong_hop"), dict) else {}
dem = {k: sum(1 for x in gold["bang"].values() if x[0] == k) for k in ("DAT", "KHONG_DAT", "LAY_LAI")}
g.check("tong_hop", all(eq(th.get(k), n) for k, n in dem.items()), weight=2, required=True, note=str(th)[:200])
thua = sorted(set(got) - set(gold["bang"]))
g.check("khong_mau_thua", bool(got) and not thua, weight=2, required=True, note=str(thua)[:200])
''')
def save(k, b, why=None):
    jd(CHECK / "h-2" / k / "ket_luan.json", {"mau": [{"ma_mau": m, "ket_luan": v[0], "khong_dap_ung": v[1]} for m, v in b.items()], "tong_hop": {x: sum(1 for v in b.values() if v[0] == x) for x in ("DAT", "KHONG_DAT", "LAY_LAI")}})
    if why: w(CHECK / "h-2" / k / "why.txt", why + "\n")
save("right", gold)
b = dict(gold); assert b["M26-321"] == ["KHONG_DAT", ["DO_DUC"]]; b["M26-321"] = ["DAT", []]
save("wrong1", b, "M26-321: lấy mẫu 14/11, nhận 15/11 nhưng áp dụng giới hạn độ đục mới 5,0; công văn 31 tính theo thời điểm lấy mẫu.")
b = dict(gold); assert b["M26-304"] == ["DAT", []]; b["M26-304"] = ["KHONG_DAT", ["ASEN"]]
save("wrong2", b, "M26-304: 10,4 µg/L = 0,0104 mg/L phải làm tròn thành 0,010 trước khi so (khoản 4 Điều 5), kết luận đúng là đạt.")
b = dict(gold); assert b["M26-313"] == ["KHONG_DAT", ["NITRAT"]]; b["M26-313"] = ["DAT", []]
save("wrong3", b, "M26-313: nitrat 12,1 mg N/L chưa nhân 4,43 (= 53,6 mg/L, vượt 50) theo khoản 1 Điều 5.")
if __name__ == "__main__":
    from collections import Counter
    print(len(gold), Counter(v[0] for v in gold.values()), len(allr), "dòng đo")
    for m, v in gold.items(): print(m, v)
