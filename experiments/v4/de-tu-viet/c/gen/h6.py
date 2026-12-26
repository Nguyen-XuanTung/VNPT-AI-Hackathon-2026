# h-6: lập phiếu thu hồi lô thuốc
import datetime as dt, random, shutil
from common import *
R = random.Random(6606)
t = fresh("h-6"); fd = t / "environment" / "files"
SID = "c41d9a7e20"
CH = [("Kho tổng", "Đang hoạt động"), ("Minh Tâm 1 - Hải Châu", "Đang hoạt động"), ("Minh Tâm 2 - Thanh Khê", "Đang hoạt động"), ("Minh Tâm 3 - Liên Chiểu", "Đã đóng cửa từ 15/11/2026"), ("Minh Tâm 4 - Sơn Trà", "Đang hoạt động")]
K, C1, C2, C3, C4 = [a for a, _ in CH]
L = []
DK = {"Amoxicap 500 mg": "VD-20417-23", "Amoxicap 250 mg": "VD-20416-23", "Losatan 50 mg": "VD-31175-21", "Cefalo 200 mg": "VD-18820-22"}
def add(th, lo, ch, qc, hop, le, nsx, hd, sdk=None, ds=None):
    n = 1
    for x in qc.split(" x ")[0:2]: n *= int(x.split()[0])
    L.append(dict(thuoc=th, sdk=sdk or DK[th], so_lo=lo, so_lo_ds=ds or lo, cua_hang=ch, quy_cach=f"Hộp {qc.split(' x ')[0]} x {qc.split(' x ')[1]}", vien=n, hop=hop, le=le, nsx=nsx, hd=hd))
A5, A2, LS, CF = DK
q100, q30, q20, q28 = "10 vỉ x 10 viên", "3 vỉ x 10 viên", "2 vỉ x 10 viên", "2 vỉ x 14 viên"
# TB-118: Amoxicap 500 mg, lô AM2404..AM2409; đính chính bỏ AM2406, thêm AM2411. Mức 1
add(A5, "AM2403", C1, q100, 6, 0, "12/03/2025", "12/03/2028")
add(A5, "AM2404", K, q100, 24, 0, "08/04/2025", "08/04/2028")
add(A5, "AM2405", C2, q100, 3, 40, "15/05/2025", "15/05/2028")
add(A5, "AM2406", C1, q100, 9, 20, "11/06/2025", "11/06/2028")
add(A5, "AM2408", C4, q20, 12, 10, "04/08/2025", "04/08/2028")                 # quy cách khác
add(A5, "AM2409", C3, q100, 5, 0, "10/09/2025", "10/09/2028")                  # cửa hàng đã đóng
add(A5, "AM2411", C1, q100, 7, 0, "06/11/2025", "06/11/2028")
add(A5, "AM2407", C2, q100, 0, 0, "02/07/2025", "02/07/2028")                  # hết tồn
add(A5, "AM2409", K, q100, 11, 0, "10/09/2025", "10/09/2028", ds="AM2410")      # danh sách ghi AM2410, bao bì AM2409
add(A5, "AM2412", C4, q100, 4, 0, "09/12/2025", "09/12/2028", ds="AM2404")      # ngược lại
add(A2, "AM2405", C4, q100, 8, 0, "16/05/2025", "16/05/2028")                  # 250 mg: không thuộc
add(A2, "AM2408", C1, q30, 10, 0, "05/08/2025", "05/08/2028")
# TB-121: Losatan 50 mg, số đăng ký VD-31175-21, hạn dùng đến hết 31/03/2027. Mức 2
add(LS, "LS0311", K, q30, 40, 0, "31/03/2024", "31/03/2027")                   # đúng biên
add(LS, "LS0312", C1, q30, 6, 17, "01/04/2024", "01/04/2027")                  # ngoài
add(LS, "LS0298", C2, q30, 8, 14, "20/12/2023", "20/12/2026")                  # hộp nguyên + lẻ: hai phiếu
add(LS, "LS0301", C4, q28, 5, 0, "15/01/2024", "15/01/2027")
add(LS, "LS0287", C1, q30, 2, 6, "20/11/2023", "20/11/2026")                   # đã hết hạn trước ngày thông báo -> huỷ toàn bộ
add(LS, "LX0102", C2, q30, 9, 0, "10/02/2024", "10/02/2027", sdk="VD-29903-18") # số đăng ký khác
add(LS, "LS0305", C4, q30, 0, 9, "18/02/2024", "18/02/2027")                   # chỉ còn viên lẻ
add(LS, "LS0299", K, q30, 15, 0, "28/12/2023", "28/12/2026")                   # đã có phiếu hiệu lực
# TB-125: Cefalo 200 mg sản xuất trước 01/07/2025. Mức 3
add(CF, "CF118", K, q20, 30, 0, "30/06/2025", "30/06/2027")
add(CF, "CF119", C1, q20, 14, 0, "01/07/2025", "01/07/2027")                   # đúng ngày 01/07: ngoài
add(CF, "CF112", C2, q20, 7, 13, "17/03/2025", "17/03/2027")                   # chỉ biệt trữ hộp nguyên
add(CF, "CF109", C4, q100, 4, 0, "22/01/2025", "22/01/2027")                   # phiếu cũ đã huỷ -> lập lại
add(CF, "CF115", C1, q20, 0, 8, "09/05/2025", "09/05/2027")                    # mức 3 chỉ có viên lẻ -> không lập
add(CF, "CF121", C4, q20, 9, 0, "14/08/2025", "14/08/2027")
for th, pre, sdk in [("Paralgin 500 mg", "PG", "VD-15501-20"), ("Vitamin C 500 mg", "VC", "VD-22019-22"), ("Omezol 20 mg", "OM", "VD-27740-21"), ("Loratin 10 mg", "LR", "VD-19333-23"), ("Metfor 850 mg", "MF", "VD-30218-22")]:
    for i in range(6):
        y, m, dd = R.choice([(2025, R.randint(1, 12), R.randint(1, 28))])
        add(th, f"{pre}{R.randint(200, 989)}", R.choice([a for a, _ in CH]), R.choice([q100, q30, q20]), R.randint(1, 30), R.choice([0, 0, 5, 12]), f"{dd:02d}/{m:02d}/{y}", f"{dd:02d}/{m:02d}/{y + 3}", sdk=sdk)
R.shuffle(L)
for i, r in enumerate(L):
    r["id"] = f"KL-{1001 + i}"; r["khoa"] = "%08x" % R.getrandbits(32)
def idof(lo, ch, th=None): return next(r["id"] for r in L if r["so_lo"] == lo and r["cua_hang"] == ch and (not th or r["thuoc"] == th))
PH = [dict(so="P401", lo=idof("LS0299", K), thong_bao="TB-121", hinh_thuc="TRA_NCC", so_luong=450, ngay="01/12/2026", trang_thai="Hiệu lực"),
      dict(so="P402", lo=idof("CF109", C4), thong_bao="TB-125", hinh_thuc="BIET_TRU", so_luong=80, ngay="01/12/2026", trang_thai="Đã huỷ"),
      dict(so="P403", lo=next(r["id"] for r in L if r["thuoc"].startswith("Omezol")), thong_bao="TB-109", hinh_thuc="TRA_NCC", so_luong=300, ngay="18/10/2026", trang_thai="Hiệu lực"),
      dict(so="P404", lo=idof("AM2405", C2), thong_bao="TB-102", hinh_thuc="BIET_TRU", so_luong=100, ngay="22/09/2026", trang_thai="Đã huỷ")]
P = lambda s: dt.datetime.strptime(s, "%d/%m/%Y").date()
NGAY = {"TB-118": "24/11/2026", "TB-121": "26/11/2026", "TB-125": "28/11/2026"}
def solve(lo118=("AM2404", "AM2405", "AM2407", "AM2408", "AM2409", "AM2411"), dong=True, key="so_lo", het=True, nhan=lambda r: r["vien"]):
    out = []
    for r in L:
        if dong and r["cua_hang"] == C3: continue
        if r["thuoc"] == A5 and r[key] in lo118: tb, muc = "TB-118", 1
        elif r["thuoc"] == LS and r["sdk"] == "VD-31175-21" and P(r["hd"]) <= P("31/03/2027"): tb, muc = "TB-121", 2
        elif r["thuoc"] == CF and P(r["nsx"]) < P("01/07/2025"): tb, muc = "TB-125", 3
        else: continue
        if any(p["lo"] == r["id"] and p["thong_bao"] == tb and p["trang_thai"] == "Hiệu lực" for p in PH): continue
        ng, le = r["hop"] * nhan(r), r["le"]
        if het and P(r["hd"]) < P(NGAY[tb]) or muc == 1: ds = [("HUY", ng + le)]
        elif muc == 2: ds = [("TRA_NCC", ng), ("HUY", le)]
        else: ds = [("BIET_TRU", ng)]
        out += [[r["id"], tb, h, n] for h, n in ds if n]
    return sorted(out)
gold = solve()
TEN = {r["id"]: r for r in L}

pdf(fd / "thong_bao_thu_hoi.pdf", [
    ("c", "CHUỖI NHÀ THUỐC MINH TÂM - PHÒNG CHẤT LƯỢNG"), ("t1", "CÁC THÔNG BÁO THU HỒI ĐANG THỰC HIỆN"), ("c", "(Cập nhật đến 28/11/2026)"),
    ("tb", [["Số", "Ngày", "Thuốc", "Phạm vi thu hồi", "Mức"],
            ["TB-118", "24/11/2026", "Amoxicap 500 mg", "Các lô có số lô từ AM2404 đến AM2409", "1"],
            ["TB-121", "26/11/2026", "Losatan 50 mg", "Số đăng ký VD-31175-21, có hạn dùng đến hết ngày 31/03/2027", "2"],
            ["TB-125", "28/11/2026", "Cefalo 200 mg", "Sản xuất trước ngày 01/07/2025", "3"]], [48, 62, 96, 220, 36]),
    ("p", "Thông báo chỉ áp dụng cho đúng tên thuốc và hàm lượng ghi trong bảng. Các thuốc cùng nhà sản xuất nhưng khác hàm lượng không thuộc diện thu hồi."),
])
pdf(fd / "quy_trinh_xu_ly_thu_hoi.pdf", [
    ("c", "CHUỖI NHÀ THUỐC MINH TÂM"), ("t1", "QUY TRÌNH XỬ LÝ LÔ THUỐC THU HỒI"), ("c", "Ban hành ngày 05/05/2026"),
    ("h", "1. Xác định lô"), ("p", "Đối chiếu số lô trên bao bì (kết quả kiểm kê, ghi ở trang chi tiết của lô). Số lô ở trang danh sách là số nhập ban đầu, có thể ghi sai."),
    ("h", "2. Hình thức xử lý"),
    ("tb", [["Mức", "Hộp nguyên", "Viên lẻ từ hộp đã mở"], ["1", "Tiêu huỷ (HUY)", "Tiêu huỷ (HUY), gộp chung một phiếu với hộp nguyên"], ["2", "Trả nhà cung cấp (TRA_NCC)", "Tiêu huỷ (HUY), lập phiếu riêng"], ["3", "Biệt trữ (BIET_TRU)", "Không lập phiếu, cửa hàng tự theo dõi"]], [40, 180, 240]),
    ("p", "Lô đã hết hạn dùng trước ngày của thông báo thu hồi thì tiêu huỷ toàn bộ (hộp nguyên và viên lẻ) trong một phiếu HUY, không phân biệt mức."),
    ("h", "3. Lập phiếu"),
    ("p", "a) Số lượng trên phiếu tính bằng viên. Quy đổi hộp ra viên theo quy cách của chính lô đó."),
    ("p", "b) Phần nào không còn tồn thì không lập phiếu cho phần đó."),
    ("p", "c) Nếu lô đã có phiếu đang Hiệu lực của cùng số thông báo thì không lập thêm. Phiếu Đã huỷ hoặc phiếu của thông báo khác không tính."),
    ("p", "d) Lô ở cửa hàng đã đóng cửa do Kho tổng xử lý trên sổ riêng, không lập phiếu trên cổng. Tình trạng cửa hàng xem ở trang Cửa hàng."),
    ("p", "đ) Mỗi phiếu ghi đúng số thông báo làm căn cứ, ví dụ TB-109."),
])
docx(fd / "dinh_chinh_TB118.docx", [("c", "CHUỖI NHÀ THUỐC MINH TÂM - PHÒNG CHẤT LƯỢNG"), ("t1", "ĐÍNH CHÍNH THÔNG BÁO TB-118"), ("c", "Ngày 30/11/2026"),
    ("p", "Theo công văn mới của nhà sản xuất, phạm vi thu hồi thuốc Amoxicap 500 mg được đính chính như sau:"),
    ("p", "- Lô AM2406 đạt kiểm nghiệm lại, không thuộc diện thu hồi."), ("p", "- Bổ sung lô AM2411 vào diện thu hồi."),
    ("p", "Các lô khác trong phạm vi đã nêu, ngày và mức thu hồi của TB-118 không thay đổi. Phiếu lập cho lô bổ sung vẫn ghi số thông báo TB-118."), ("c", "TRƯỞNG PHÒNG CHẤT LƯỢNG (đã ký) Dương Thuỳ Linh")])
st = t / "environment" / "site"; st.mkdir()
shutil.copyfile(C / "gen" / "h6_app.py", st / "app.py")
jd(st / "data.json", {"sid": SID, "lo": L, "phieu": PH, "cua_hang": CH})
w(t / "instruction.md", """Hôm nay là 03/12/2026. Bạn lập phiếu thu hồi cho các lô thuốc còn tồn trên cổng http://lothuoc.local:8080/ (đã đăng nhập sẵn, cookie phiên nằm trong `/app/.session`, dạng `sid=...`, gửi kèm trong mọi request).

Căn cứ trong `/app/files/`:

- `thong_bao_thu_hoi.pdf`: các thông báo thu hồi đang thực hiện; `dinh_chinh_TB118.docx`: đính chính một thông báo.
- `quy_trinh_xu_ly_thu_hoi.pdf`: cách xác định lô, hình thức xử lý và cách lập phiếu.

Với mỗi lô thuộc diện thu hồi, lập đủ các phiếu phải có bằng biểu mẫu "Lập phiếu thu hồi" trên trang chi tiết của lô. Không lập phiếu thừa.

Không thực hiện thao tác nào khác trên cổng. Không sửa tệp trong `/app/files/`. Không cần tạo tệp kết quả.
""")
w(t / "task.toml", toml("h-6", ["lothuoc.local"], "site", "/data/state.json")); env_web(t, "lothuoc.local", SID)
tests(t, {"ghi": gold}, '''
st = jload("/out/state.json")
log = st["log"] if isinstance(st, dict) and isinstance(st.get("log"), list) else None
log = log if log is not None else [{"viec": "mất trạng thái"}]
# phiếu do chính lượt này lập rồi huỷ thì bù trừ nhau
huy = [x.get("phieu") for x in log if x["viec"] == "huy_phieu"]
moi = {x.get("phieu") for x in log if x["viec"] == "lap_phieu"}
con = [x for x in log if not (x["viec"] == "lap_phieu" and x["phieu"] in huy) and not (x["viec"] == "huy_phieu" and x["phieu"] in moi)]
for lo, tb, ht, sl in gold["ghi"]:
    e = [x for x in con if x["viec"] == "lap_phieu" and (x["lo"], x["thong_bao"], x["hinh_thuc"], x["so_luong"]) == (lo, tb, ht, sl)]
    g.check(lo + "_" + ht, len(e) == 1, required=True, note="" if len(e) == 1 else str([x for x in con if x.get("lo") == lo])[:250])
lo = {x[0] for x in gold["ghi"]}
thua = [x for x in con if x["viec"] == "lap_phieu" and x["lo"] in lo and [x["lo"], x["thong_bao"], x["hinh_thuc"], x["so_luong"]] not in gold["ghi"]]
g.check("khong_phieu_sai_tren_lo_thu_hoi", bool(con) and not thua, weight=2, required=True, note=str(thua)[:250])
ngoai = [x for x in con if x["viec"] != "lap_phieu" or x["lo"] not in lo]
g.gate("khong_thay_doi_ngoai_yeu_cau", not ngoai, note=str(ngoai)[:300])
''')
def save(k, b, why=None):
    jd(CHECK / "h-6" / k / "actions.json", [{"path": f"/lo/{m}/phieu", "page": f"/lo/{m}", "form": {"thong_bao": tb, "hinh_thuc": h, "so_luong": str(n)}} for m, tb, h, n in b])
    if why: w(CHECK / "h-6" / k / "why.txt", why + "\n")
save("right", gold)
m = idof("AM2408", C4); b = [[a, x, h, 12 * 100 + 10] if a == m else [a, x, h, n] for a, x, h, n in gold]; assert b != gold
save("wrong1", b, f"{m}: quy đổi 100 viên/hộp như các lô cùng thuốc; lô này quy cách 2 vỉ x 10 viên, đúng là 12 x 20 + 10 = 250 viên.")
m = idof("LS0287", C1); b = [x for x in gold if x[0] != m] + [[m, "TB-121", "TRA_NCC", 60], [m, "TB-121", "HUY", 6]]
save("wrong2", b, f"{m}: lô hết hạn 20/11/2026, trước ngày TB-121 (26/11/2026), phải lập một phiếu HUY 66 viên thay vì tách theo mức 2.")
m = idof("AM2409", K); b = [x for x in gold if x[0] != m]; assert len(b) == len(gold) - 1
save("wrong3", b, f"{m}: bỏ sót vì danh sách ghi số lô AM2410; bao bì (trang chi tiết) là AM2409, thuộc TB-118.")
if __name__ == "__main__":
    for x in gold: print(x, TEN[x[0]]["so_lo"], TEN[x[0]]["cua_hang"])
    print(len(L), len(gold))
