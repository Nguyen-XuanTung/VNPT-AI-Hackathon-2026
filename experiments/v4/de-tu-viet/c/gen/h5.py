# h-5: duyệt yêu cầu xe công tuần 07-13/12/2026
import datetime as dt, random, shutil
from common import *
R = random.Random(5505)
t = fresh("h-5"); fd = t / "environment" / "files"
SID = "5e0c7f41ab"
ML, KT, KD, HC, PX, DA = "Đội Quản lý mạng lưới", "Phòng Kỹ thuật", "Phòng Kinh doanh", "Phòng Hành chính", "Phân xưởng Nước thô", "Ban Dự án"
N = ["Trần Hữu Đạt", "Lê Thu Hằng", "Phạm Quốc Bảo", "Vũ Minh Châu", "Đặng Văn Lợi", "Hoàng Thị Nhàn", "Bùi Anh Khoa", "Ngô Thanh Tâm", "Đỗ Ngọc Diệp", "Lý Gia Huy", "Mai Phương Thảo", "Cao Xuân Trường"]
DI = ["Trạm bơm Hoà Sơn", "Nhà máy nước An Lạc", "UBND huyện Đông Giang", "Khu công nghiệp Bắc Hà", "Hồ chứa Suối Đá", "Trạm tăng áp Thuỷ Tân", "Chi nhánh Phước Long"]
L = []
def add(ma, dv, gui, di, ve=None, km=30, ng=2, kg=0, tc="Thường", yk="Đồng ý", noi=None, tt="Chờ duyệt", ds=None, td=None):
    L.append(dict(ma=f"YC-{ma}", don_vi=dv, nguoi=R.choice(N), gui=gui, ngay_di=di, ngay_ve=ve or di, noi_den=noi or R.choice(DI), km=km, so_nguoi=ng, kg=kg, tinh_chat=tc, y_kien=yk,
                  trang_thai=tt, phien="%08x" % R.getrandbits(32), **({"ds": ds} if ds else {}), **({"trao_doi": td} if td else {})))
d = lambda x: f"{x:02d}/12/2026"
g = lambda x, h="09:15": (f"{x:02d}/12/2026" if x < 20 else f"{x}/11/2026") + " " + h
add(1203, KT, g(2, "09:10"), d(7), km=22, ng=4)
add(1207, KT, g(3, "08:05"), d(7), km=26, ng=2)
add(1208, PX, g(3, "10:40"), d(8), km=31, ng=5)
add(1210, HC, g(4, "07:50"), d(8), km=18, ng=2, tc="Khẩn")
add(1211, DA, g(4, "08:20"), d(7), km=40, ng=3, tc="Khẩn", yk="Chưa có ý kiến")
add(1188, HC, g(30, "14:00"), d(9), km=12, ng=3)
add(1194, PX, g(1, "09:30"), d(9), km=12, ng=2, kg=10)
add(1195, ML, g(1, "10:05"), d(10), km=8, ng=2, kg=30)
add(1186, ML, g(30, "08:45"), d(8), d(9), km=64, ng=3, kg=60, noi="Hồ chứa Suối Đá")
add(1201, DA, g(2, "08:15"), d(10), d(11), km=58, ng=2)
add(1199, ML, g(1, "15:30"), d(11), d(12), km=140, ng=3, noi="Nhà máy ống nhựa Tân Phát (ngoài tỉnh)")
add(1190, KT, g(30, "15:20"), d(10), km=35, ng=8, ds={"so_nguoi": 6}, td=["01/12: người đăng ký báo thêm 2 người, bảng trên đã cập nhật."])
add(1185, KD, g(30, "08:10"), d(11), km=55, ng=6)
add(1196, KD, g(1, "11:00"), d(10), km=85, ng=3)
add(1202, KD, g(2, "08:30"), d(8), km=20, ng=2)
add(1193, KD, g(1, "08:20"), d(9), km=9, ng=2)
add(1192, PX, g(1, "08:00"), d(11), km=33, ng=5, kg=80)
add(1204, HC, g(2, "10:25"), d(12), km=30, ng=2, ds={"ngay_di": d(14)}, td=["03/12: đổi ngày đi, bảng trên đã cập nhật."])
add(1191, DA, g(30, "16:10"), d(15), km=44, ng=3, ds={"ngay_di": d(11)}, td=["02/12: dời chuyến, bảng trên đã cập nhật."])
add(1200, KT, g(1, "16:45"), d(11), km=27, ng=3, kg=50, td=["02/12: có thể mang thêm máy khoan, chưa chốt."])
add(1206, KT, g(2, "15:00"), d(14), km=24, ng=2); add(1209, ML, g(3, "14:10"), d(16), km=61, ng=4, kg=70); add(1212, KD, g(4, "09:00"), d(18), km=28, ng=2)
add(1189, HC, g(30, "14:30"), d(6), km=21, ng=3, yk="Đồng ý")
for ma, dv, tt, x in [(1170, KT, "Đã duyệt", 7), (1172, ML, "Đã duyệt", 8), (1174, KD, "Từ chối", 9), (1175, HC, "Đã duyệt", 4), (1177, PX, "Đã huỷ", 10), (1178, DA, "Chuyển Giám đốc", 8), (1180, KT, "Đã duyệt", 3), (1181, ML, "Từ chối", 7), (1183, PX, "Đã duyệt", 11), (1184, HC, "Đã huỷ", 9)]:
    add(ma, dv, g(27, "09:00"), d(x), km=R.randint(16, 70), ng=R.randint(1, 5), tt=tt)
L.sort(key=lambda r: r["ma"], reverse=True)
DV = [(ML, 1500, 870), (KT, 1100, 410), (KD, 900, 620), (HC, 600, 150), (PX, 800, 300), (DA, 900, 380)]
XE = [("43A-118.20", "5 chỗ", "Sẵn sàng"), ("43A-207.63", "5 chỗ", "Sẵn sàng"), ("43A-311.05", "5 chỗ", "Bảo dưỡng 07/12/2026"), ("43A-402.77", "7 chỗ", "Sẵn sàng"), ("43A-415.18", "7 chỗ", "Bảo dưỡng từ 08/12/2026 đến 11/12/2026"),
      ("43B-016.44", "16 chỗ", "Bảo dưỡng từ 09/12/2026 đến 10/12/2026"), ("43C-128.90", "bán tải", "Sẵn sàng")]

# ---- lời giải của bộ sinh
def pd(s): return dt.datetime.strptime(s[:10], "%d/%m/%Y").date()
def ranh(a, b): return sum(1 for i in range(1, (b - a).days) if (a + dt.timedelta(i)).weekday() < 5)
def solve(cu_ly=lambda r: 15 if pd(r["gui"]) >= dt.date(2026, 12, 1) else 10, ghe=lambda r: r["so_nguoi"] + 1, dem=True):
    out = {}; used = {a: c for a, _, c in DV}; dm = {a: b for a, b, _ in DV}
    for r in sorted(L, key=lambda r: dt.datetime.strptime(r["gui"], "%d/%m/%Y %H:%M")):
        if r["trang_thai"] != "Chờ duyệt" or not dt.date(2026, 12, 7) <= pd(r["ngay_di"]) <= dt.date(2026, 12, 13): continue
        k = None
        if ranh(pd(r["gui"]), pd(r["ngay_di"])) < 2 and not (r["tinh_chat"] == "Khẩn" and r["y_kien"] == "Đồng ý"): k = ["TU_CHOI", "", "GUI_MUON"]
        elif r["km"] < cu_ly(r) and r["kg"] < 30: k = ["TU_CHOI", "", "CU_LY_NGAN"]
        elif r["ngay_ve"] != r["ngay_di"] and ("ngoài tỉnh" in r["noi_den"] or r["don_vi"] != ML): k = ["CHUYEN_GD", "", ""]
        else:
            n = ghe(r)
            x = ("bán tải" if n <= 5 else "16 chỗ") if r["kg"] > 50 else "5 chỗ" if n <= 5 else "7 chỗ" if n <= 7 else "16 chỗ"
            if x == "16 chỗ" and pd(r["ngay_di"]).day in (9, 10): k = ["TU_CHOI", "", "KHONG_CO_XE"]
            elif used[r["don_vi"]] + 2 * r["km"] > dm[r["don_vi"]]: k = ["TU_CHOI", "", "HET_DINH_MUC"]
            else: used[r["don_vi"]] += 2 * r["km"]; k = ["DUYET", x, ""]
        out[r["ma"]] = k
    return dict(sorted(out.items()))
gold = solve()

pdf(fd / "quy_che_su_dung_xe.pdf", [
    ("c", "CÔNG TY CẤP NƯỚC SÔNG VÀNG"), ("t1", "QUY CHẾ SỬ DỤNG XE CÔNG"), ("c", "Áp dụng từ ngày 01/01/2026"),
    ("h", "Điều 1. Số liệu để xét"),
    ("p", "1. Số liệu đúng của một yêu cầu là bảng thông tin trên trang chi tiết. Trang danh sách chỉ đồng bộ mỗi đêm nên có thể cũ. Mục “Trao đổi” chỉ để tham khảo."),
    ("p", "2. Mỗi yêu cầu có đúng một kết quả: DUYET (kèm loại xe), TU_CHOI (kèm mã lý do) hoặc CHUYEN_GD (chuyển Giám đốc quyết định)."),
    ("p", "3. Xét lần lượt theo thứ tự Điều 2, Điều 3, Điều 4, Điều 5, Điều 6 và dừng ở kết quả đầu tiên gặp phải; qua hết thì DUYET."),
    ("h", "Điều 2. Thời hạn gửi"),
    ("p", "Giữa ngày gửi và ngày đi phải có ít nhất 2 ngày làm việc (thứ Hai đến thứ Sáu), không tính ngày gửi và không tính ngày đi. Không đủ thì TU_CHOI, mã GUI_MUON. Yêu cầu có tính chất Khẩn và trưởng đơn vị đã ghi ý kiến “Đồng ý” thì không phải xét thời hạn này."),
    ("h", "Điều 3. Cự ly"),
    ("p", "Cự ly một chiều dưới 10 km thì TU_CHOI, mã CU_LY_NGAN (đơn vị dùng thẻ taxi), trừ khi mang theo thiết bị từ 30 kg trở lên."),
    ("h", "Điều 4. Thẩm quyền"),
    ("p", "Chuyến đi qua đêm (ngày về khác ngày đi) thì CHUYEN_GD."),
    ("h", "Điều 5. Loại xe"),
    ("p", "1. Số chỗ ghi trong tên loại xe đã gồm chỗ của lái xe; xe bán tải có 5 chỗ, cũng gồm lái xe."),
    ("p", "2. Mang thiết bị trên 50 kg: dùng xe bán tải; nếu không đủ chỗ ngồi thì dùng xe 16 chỗ."),
    ("p", "3. Trường hợp khác: dùng loại nhỏ nhất đủ chỗ trong các loại 5 chỗ, 7 chỗ, 16 chỗ."),
    ("p", "4. Nếu vào ngày đi mọi xe thuộc loại cần dùng đều đang bảo dưỡng (xem trang Xe trên cổng) thì TU_CHOI, mã KHONG_CO_XE; không đổi sang loại khác. Đội xe tự sắp xếp khi các chuyến trùng ngày, người duyệt không xét việc này."),
    ("h", "Điều 6. Định mức km của đơn vị"),
    ("p", "1. Số km của một chuyến bằng hai lần cự ly một chiều. Định mức tháng và số km đã dùng trước đợt duyệt xem ở trang Đơn vị trên cổng."),
    ("p", "2. Xét các yêu cầu của cùng đơn vị theo thứ tự thời điểm gửi. Nếu số km đã dùng, cộng các chuyến được DUYET trước đó trong đợt này, cộng chuyến đang xét mà vượt định mức thì TU_CHOI, mã HET_DINH_MUC. Bằng đúng định mức vẫn được duyệt. Yêu cầu bị từ chối hoặc chuyển Giám đốc không tính km."),
])
docx(fd / "thong_bao_sua_doi_112.docx", [
    ("c", "CÔNG TY CẤP NƯỚC SÔNG VÀNG"), ("t1", "THÔNG BÁO SỐ 112/TB"), ("c", "Ngày 27/11/2026 - Sửa đổi Quy chế sử dụng xe công"),
    ("p", "1. Tại Điều 3, mức cự ly 10 km được thay bằng 15 km đối với các yêu cầu gửi từ ngày 01/12/2026. Yêu cầu gửi trước ngày đó vẫn theo mức cũ. Trường hợp mang thiết bị giữ nguyên."),
    ("p", "2. Tại Điều 4, chuyến đi qua đêm trong tỉnh của Đội Quản lý mạng lưới không phải chuyển Giám đốc. Chuyến ngoài tỉnh có ghi “(ngoài tỉnh)” ở nơi đến."),
    ("p", "3. Từ ngày 01/01/2027, thời hạn tại Điều 2 là 3 ngày làm việc."),
    ("p", "Mục 2 áp dụng từ ngày ký. Các nội dung khác của Quy chế không thay đổi."), ("c", "GIÁM ĐỐC (đã ký) Lâm Quang Vinh")])
shutil.copyfile(C / "gen" / "h5_app.py", (t / "environment" / "site").mkdir() or t / "environment" / "site" / "app.py")
jd(t / "environment" / "site" / "data.json", {"sid": SID, "yeu_cau": L, "don_vi": DV, "xe": XE})
w(t / "instruction.md", """Hôm nay là 04/12/2026. Bạn xử lý các yêu cầu sử dụng xe công trên cổng http://dieuxe.local:8080/ (đã đăng nhập sẵn, cookie phiên nằm trong `/app/.session`, dạng `sid=...`, gửi kèm trong mọi request).

Phạm vi: mọi yêu cầu đang ở trạng thái `Chờ duyệt` có ngày đi từ 07/12/2026 đến 13/12/2026, theo ngày đi trên trang chi tiết.

Với từng yêu cầu trong phạm vi, áp dụng quy chế `/app/files/quy_che_su_dung_xe.pdf` và thông báo sửa đổi `/app/files/thong_bao_sua_doi_112.docx`, rồi ghi nhận kết quả bằng biểu mẫu "Xử lý yêu cầu" trên trang chi tiết. Mỗi yêu cầu chỉ ghi nhận được một lần.

Không thay đổi yêu cầu ngoài phạm vi, không thực hiện thao tác nào khác trên cổng. Không sửa tệp trong `/app/files/`. Không cần tạo tệp kết quả.
""")
w(t / "task.toml", toml("h-5", ["dieuxe.local"], "site", "/data/state.json")); env_web(t, "dieuxe.local", SID)
tests(t, {"ghi": gold}, '''
st = jload("/out/state.json")
log = st["log"] if isinstance(st, dict) and isinstance(st.get("log"), list) else None
log = log if log is not None else [{"ma": "?", "viec": "mất trạng thái"}]
for ma, (kq, xe, ld) in gold["ghi"].items():
    e = [x for x in log if x.get("ma") == ma]
    ok = len(e) == 1 and e[0] == {"ma": ma, "viec": "xu_ly", "ket_qua": kq, "loai_xe": xe, "ly_do": ld}
    g.check(ma, ok, required=True, note="" if ok else str(e)[:200])
ngoai = [x for x in log if x.get("ma") not in gold["ghi"]]
g.gate("khong_thay_doi_ngoai_yeu_cau", not ngoai, note=str(ngoai)[:300])
''')
def save(k, b, why=None):
    jd(CHECK / "h-5" / k / "actions.json", [{"path": f"/yeu-cau/{m}/xu-ly", "page": f"/yeu-cau/{m}", "form": {"ket_qua": v[0], "loai_xe": v[1], "ly_do": v[2]}} for m, v in b.items()])
    if why: w(CHECK / "h-5" / k / "why.txt", why + "\n")
save("right", gold)
b = dict(gold); assert b["YC-1188"] == ["DUYET", "5 chỗ", ""]; b["YC-1188"] = ["TU_CHOI", "", "CU_LY_NGAN"]
save("wrong1", b, "YC-1188: gửi 30/11/2026, cự ly 12 km, phải theo mức cũ 10 km; mức 15 km của thông báo 112 chỉ cho yêu cầu gửi từ 01/12/2026.")
b = dict(gold); assert b["YC-1190"][2] == "KHONG_CO_XE"; b["YC-1190"] = ["DUYET", "7 chỗ", ""]
save("wrong2", b, "YC-1190: dùng số người ở danh sách (6) thay vì trang chi tiết (8); cần xe 16 chỗ, xe này đang bảo dưỡng ngày 10/12.")
b = dict(gold); assert b["YC-1202"][2] == "HET_DINH_MUC"; b["YC-1202"] = ["DUYET", "5 chỗ", ""]
save("wrong3", b, "YC-1202: Phòng Kinh doanh đã dùng đúng 900/900 km sau hai chuyến duyệt trước đó (theo thứ tự gửi); phải từ chối HET_DINH_MUC.")
if __name__ == "__main__":
    for m, v in gold.items(): print(m, v)
    print(len(gold), len(L))
