# h-8: quy đổi giờ chuẩn giảng viên năm học 2025-2026
import datetime as dt
from fractions import Fraction as Fr
from common import *
t = fresh("h-8"); fd = t / "environment" / "files"
CD = {"TG": "Trợ giảng", "GV": "Giảng viên", "GVC": "Giảng viên chính", "GVCC": "Giảng viên cao cấp"}
# mã: (tên, chức danh đầu năm, chức danh cuối năm, kiêm nhiệm [(chức vụ, từ, đến)], số lớp cố vấn, nghỉ (lý do, tháng), ghi chú, giờ khảo thí)
GV = {
 "K101": ("Nguyễn Hữu Phước", "GVC", "GVC", [("Trưởng khoa", None)], 2, None, "", 22),
 "K102": ("Trần Thị Kim Oanh", "GV", "GV", [("Trưởng bộ môn", "02/2026")], 0, None, "", 18),
 "K103": ("Lê Thu Trang", "GV", "GV", [], 1, ("Nghỉ thai sản", 6), "", 10),
 "K104": ("Phạm Gia Bách", "GV", "GV", [], 0, None, "Tập sự cả năm học", 12),
 "K105": ("Vũ Hoài Nam", "TG", "GV", [], 0, None, "Bổ nhiệm giảng viên từ 01/01/2026", 15),
 "K106": ("Đặng Quốc Cường", "GVCC", "GVCC", [], 0, None, "", 8),
 "K107": ("Hoàng Mỹ Linh", "GV", "GV", [], 0, None, "", 30),
 "K108": ("Bùi Tiến Dũng", "GV", "GV", [("Phó trưởng bộ môn", None)], 1, None, "", 20),
 "K109": ("Đỗ Khánh Vân", "GVC", "GVC", [], 0, None, "", 16),
 "K110": ("Ngô Minh Thư", "GV", "GV", [], 2, None, "", 25),
 "K111": ("Lý Thành Công", "GV", "GV", [], 0, ("Nghỉ ốm", 0), "Nghỉ ốm 20 ngày trong tháng 03/2026", 14),
 "K112": ("Tạ Bích Ngọc", "GVCC", "GVCC", [("Phó trưởng khoa", None), ("Chủ tịch công đoàn trường", None)], 0, None, "", 12),
 "T301": ("Cao Đình Khôi", "GV", "GV", [], 0, None, "Thỉnh giảng", 0),
}
# lớp: (mã lớp, HK, gv, học phần, LT/TH, tiết, sĩ số, ngôn ngữ, bậc, mã ghép)
LP = []
def lop(gv, *ds):
    for hk, hp, loai, tiet, ss, *x in ds:
        LP.append([f"{hp}.{hk}{len(LP) + 11:02d}", hk, gv, hp, loai, tiet, ss, "Tiếng Anh" if "EN" in x else "Tiếng Việt", "Cao học" if "CH" in x else "Đại học", next((k for k in x if k.startswith("G")), "")])
lop("K101", (1, "CK2101", "LT", 45, 96), (1, "CK2101", "LT", 45, 78), (1, "CK5203", "LT", 30, 24, "CH"), (2, "CK2102", "LT", 45, 88), (2, "CK2104", "LT", 45, 64), (2, "CK3301", "TH", 60, 32), (2, "CK5204", "LT", 45, 30, "CH"))
lop("K102", (1, "DT1102", "LT", 60, 80), (1, "DT1102", "LT", 60, 81), (2, "DT2204", "LT", 60, 66), (2, "DT2205", "TH", 90, 30), (2, "DT2206", "LT", 45, 50))
lop("K103", (2, "HH1101", "LT", 60, 72), (2, "HH1102", "LT", 45, 51), (2, "HH1103", "TH", 60, 28))
lop("K104", (1, "CK1101", "LT", 45, 60), (2, "CK1101", "LT", 45, 60), (2, "CK1105", "TH", 90, 31))
lop("K105", (1, "DT1108", "TH", 120, 28), (1, "DT1101", "LT", 45, 48), (2, "DT1108", "TH", 120, 33), (2, "DT1103", "LT", 60, 74))
lop("K106", (1, "DT6101", "LT", 45, 22, "CH", "EN"), (1, "DT3303", "LT", 45, 121), (2, "DT6102", "LT", 45, 18, "CH"), (2, "DT4408", "LT", 60, 55, "EN"), (2, "DT3305", "LT", 60, 120))
lop("K107", (1, "HH2201", "LT", 60, 47), (1, "HH2202", "TH", 60, 30), (2, "HH2203", "LT", 60, 50), (2, "HH2204", "TH", 90, 24))
lop("K108", (1, "CK2201", "LT", 45, 42, "G1"), (1, "CK2202", "LT", 45, 45, "G1"), (1, "CK2205", "LT", 60, 70), (2, "CK2207", "LT", 60, 80), (2, "CK2208", "LT", 45, 38, "G2"), (2, "CK2209", "LT", 45, 40, "G2"), (2, "CK2210", "TH", 90, 35))
lop("K109", (1, "HH3301", "LT", 60, 118), (1, "HH3302", "LT", 60, 52), (2, "HH3303", "LT", 60, 53), (2, "HH3304", "LT", 60, 90), (2, "HH3305", "TH", 90, 30))
lop("K110", (1, "NN1101", "LT", 90, 45, "EN"), (1, "NN1102", "LT", 90, 52, "EN"), (2, "NN1103", "LT", 90, 56, "EN"), (2, "NN1104", "LT", 60, 40, "EN"))
lop("K111", (1, "DT2211", "LT", 45, 62), (1, "DT2212", "TH", 90, 29), (2, "DT2213", "LT", 60, 79), (2, "DT2214", "LT", 45, 83))
lop("K112", (1, "HH4401", "LT", 60, 130), (1, "HH4402", "LT", 45, 82, "EN"), (2, "HH4403", "LT", 60, 92), (2, "HH6101", "LT", 45, 20, "CH"), (2, "HH4405", "LT", 60, 58), (2, "HH4406", "TH", 60, 31, "EN"))
lop("T301", (1, "CK2203", "LT", 45, 60), (2, "CK2203", "LT", 45, 60))
DA = [("K101", 2, 1, 0), ("K102", 3, 0, 1), ("K105", 0, 0, 3), ("K106", 1, 4, 0), ("K108", 2, 0, 2), ("K109", 4, 0, 0), ("K111", 6, 2, 1), ("K112", 1, 2, 2), ("K103", 1, 0, 0), ("K107", 1, 0, 1)]   # một mình, chính, phụ
# NCKH: (gv, sản phẩm, vai trò / số tác giả, ngày công bố hoặc nghiệm thu)
D = dt.date
NC = [("K101", "Bài báo quốc tế", 2, D(2025, 11, 14)), ("K101", "Đề tài cấp trường", "Chủ nhiệm", D(2026, 5, 20)), ("K102", "Bài báo trong nước", 1, D(2026, 3, 2)), ("K102", "Đề tài cấp trường", "Thành viên", D(2026, 5, 20)),
      ("K103", "Bài báo trong nước", 2, D(2025, 9, 10)), ("K105", "Bài báo trong nước", 2, D(2026, 4, 12)), ("K106", "Bài báo quốc tế", 3, D(2026, 1, 25)), ("K106", "Bài báo quốc tế", 2, D(2026, 6, 30)), ("K107", "Đề tài cấp trường", "Chủ nhiệm", D(2025, 12, 18)),
      ("K108", "Bài báo quốc tế", 4, D(2025, 10, 6)), ("K108", "Đề tài cấp trường", "Thành viên", D(2026, 5, 20)), ("K109", "Bài báo quốc tế", 1, D(2025, 7, 28)), ("K109", "Bài báo trong nước", 1, D(2026, 2, 11)), ("K109", "Đề tài cấp trường", "Thành viên", D(2026, 7, 31)),
      ("K110", "Bài báo trong nước", 1, D(2025, 12, 1)), ("K110", "Đề tài cấp trường", "Thành viên", D(2026, 5, 20)), ("K111", "Bài báo quốc tế", 2, D(2026, 8, 3)), ("K111", "Đề tài cấp trường", "Chủ nhiệm", D(2026, 6, 12)),
      ("K112", "Bài báo quốc tế", 2, D(2025, 9, 19)), ("K112", "Bài báo quốc tế", 3, D(2026, 5, 5))]
DM = {"TG": (180, 40), "GV": (280, 100), "GVC": (300, 120), "GVCC": (320, 140)}
KN = {"Trưởng khoa": 30, "Phó trưởng khoa": 25, "Chủ tịch công đoàn trường": 25, "Trưởng bộ môn": 20, "Phó trưởng bộ môn": 15}
GIA = {"TG": 80000, "GV": 100000, "GVC": 120000, "GVCC": 150000}

def r1(x): return Fr(int(x * 10 + Fr(1, 2)), 10)
def r0(x): return int(x + Fr(1, 2))
def f(x): return int(x) if x == int(x) else float(x)
def solve(hk2=Fr(12, 10), ghep=True, cap=35, tapsu=True, nckh_ky=True, tran=True, cd_gia=2, cd_dm=1, k130=True, tranda=100, chitiet=False, nn=True):
    out = {}
    for m, (ten, c1, c2, kn, cv, nghi, gc, kt) in GV.items():
        if gc == "Thỉnh giảng": continue
        ts = gc.startswith("Tập sự") and tapsu
        g0, n0 = map(Fr, DM[(c1, c2)[cd_dm - 1]])
        if nghi and nghi[1] >= 1: k = Fr(12 - nghi[1], 12); g0 *= k; n0 *= k
        ti = max([Fr(KN[c]) * (Fr(6, 12) if tu else 1) for c, tu in kn], default=Fr(0)) + min(5 * cv, 10)
        g0 *= 1 - min(ti, Fr(cap)) / 100
        if ts: g0 /= 2; n0 = Fr(0)
        dm, dn = r0(g0), r0(n0)
        gio = Fr(0); nhom = {}
        for ma, hk, gv, hp, loai, tiet, ss, ng, bac, gh in LP:
            if gv != m: continue
            if gh and ghep: 
                e = nhom.setdefault(gh, [hk, hp, loai, tiet, 0, ng, bac]); e[4] += ss
            else: nhom[ma] = [hk, hp, loai, tiet, ss, ng, bac]
        for hk, hp, loai, tiet, ss, ng, bac in nhom.values():
            ta = Fr(3, 2) if ng == "Tiếng Anh" and not (nn and hp.startswith("NN")) else Fr(1); ch = Fr(13, 10) if bac == "Cao học" else Fr(1)
            if loai == "LT": x = Fr(tiet) * (Fr(1) if ss <= 50 else (hk2 if hk == 2 else Fr(11, 10)) if ss <= 80 else Fr(13, 10) if ss <= 120 else Fr(3, 2)) * max(ta, ch)
            else: x = Fr(tiet) * (Fr(6, 10) if ss <= 30 else Fr(7, 10)) * ta
            gio += r1(x)
        da = sum(15 * a + 10 * b + 5 * c for g_, a, b, c in DA if g_ == m); gio += min(da, tranda)
        nc = Fr(0)
        for g_, sp, vt, ng in NC:
            if g_ == m and (D(2025, 8, 1) <= ng <= D(2026, 7, 31) or not nckh_ky):
                nc += {"Chủ nhiệm": 80, "Thành viên": 30}[vt] if sp.startswith("Đề tài") else Fr(150 if "quốc tế" in sp else 60, vt)
        thieu = max(Fr(0), dn - nc); bu = min(Fr(kt), max(Fr(0), dm - gio))
        v = max(Fr(0), r1(max(Fr(0), gio + bu - dm - thieu / 3)))
        if tran: v = min(v, 120 if any(c in ("Trưởng khoa", "Phó trưởng khoa", "Chủ tịch công đoàn trường") for c, _ in kn) else 200)
        if ts: v = Fr(0)
        gia = GIA[(c1, c2)[cd_gia - 1]]
        tien = min(v, 100) * gia + max(Fr(0), v - 100) * gia * (Fr(13, 10) if k130 else 1)
        out[m] = [dm, f(gio), f(thieu), f(v), r0(tien)]
        if chitiet: print(m, "tỉ lệ", ti, "đồ án", da, "nckh", f(nc), "/", dn, "khảo thí bù", f(bu))
    return out
gold = solve()

P = lambda s: ("p", s)
pdf(fd / "quy_che_lam_viec_giang_vien.pdf", [
    ("c", "TRƯỜNG ĐẠI HỌC KỸ THUẬT BÌNH MINH"), ("t1", "QUY CHẾ<br/>CHẾ ĐỘ LÀM VIỆC CỦA GIẢNG VIÊN"), ("c", "Ban hành kèm theo Quyết định số 212/QĐ-ĐHBM ngày 15/07/2025, hợp nhất đến ngày 05/01/2026"),
    ("h", "CHƯƠNG I. QUY ĐỊNH CHUNG"), ("h", "Điều 1. Phạm vi và đối tượng"),
    P("1. Quy chế quy định định mức giờ chuẩn, cách quy đổi các hoạt động chuyên môn ra giờ chuẩn và thanh toán giờ vượt định mức."),
    P("2. Quy chế áp dụng cho giảng viên cơ hữu, kể cả người đang tập sự. Giảng viên thỉnh giảng làm việc theo hợp đồng riêng, không thuộc đối tượng của Quy chế và không có tên trong bảng tổng hợp giờ chuẩn."),
    ("h", "Điều 2. Giải thích từ ngữ"),
    P("1. Năm học bắt đầu từ ngày 01/08 và kết thúc vào ngày 31/07 năm sau, gồm học kỳ 1 (HK1) và học kỳ 2 (HK2)."),
    P("2. Định mức giảng dạy là số giờ chuẩn giảng dạy phải hoàn thành trong năm học. Định mức nghiên cứu khoa học (NCKH) là số giờ NCKH phải hoàn thành trong năm học. Hai định mức được theo dõi riêng."),
    P("3. Giờ giảng dạy gồm giờ lên lớp quy đổi theo các Điều 9, 10, 11, 12 và giờ hướng dẫn đồ án theo Điều 13. Giờ khảo thí không phải là giờ giảng dạy, chỉ được dùng theo Điều 14."),
    ("h", "Điều 3. Nguyên tắc làm tròn"),
    P("1. Định mức cuối cùng của mỗi người, sau khi áp dụng tất cả các điều từ Điều 4 đến Điều 8, được làm tròn đến số nguyên."),
    P("2. Giờ chuẩn của từng lớp học phần (hoặc từng nhóm lớp ghép) được làm tròn đến một chữ số thập phân rồi mới cộng lại. Giờ vượt định mức được làm tròn đến một chữ số thập phân."),
    P("3. Mọi phép làm tròn đều theo cách nửa đơn vị trở lên làm tròn lên. Ngoài các chỗ nêu tại Điều này, không làm tròn ở bước trung gian."),
    ("h", "CHƯƠNG II. ĐỊNH MỨC"), ("h", "Điều 4. Định mức theo chức danh"),
    P("1. Định mức cho một năm học đủ 12 tháng:"),
    ("tb", [["Chức danh", "Định mức giảng dạy (giờ chuẩn)", "Định mức NCKH (giờ)"], ["Trợ giảng", "180", "40"], ["Giảng viên", "280", "100"], ["Giảng viên chính", "300", "120"], ["Giảng viên cao cấp", "320", "140"]], [150, 170, 150]),
    P("2. Người thay đổi chức danh trong năm học áp dụng định mức của chức danh giữ tại ngày bắt đầu năm học cho cả năm học đó. Chức danh mới chỉ ảnh hưởng đến đơn giá theo Điều 17."),
    ("h", "Điều 5. Giảm định mức giảng dạy do kiêm nhiệm"),
    P("1. Tỉ lệ giảm khi giữ chức vụ trong cả năm học:"),
    ("tb", [["Nhóm", "Chức vụ", "Tỉ lệ giảm"], ["A", "Trưởng khoa", "30%"], ["A", "Phó trưởng khoa", "25%"], ["A", "Chủ tịch công đoàn trường", "25%"], ["B", "Trưởng bộ môn", "20%"], ["B", "Phó trưởng bộ môn", "15%"], ["C", "Cố vấn học tập", "5% cho mỗi lớp, tối đa 10%"]], [60, 230, 180]),
    P("2. Người giữ nhiều chức vụ thuộc nhóm A và nhóm B chỉ được hưởng một tỉ lệ cao nhất. Tỉ lệ của nhóm C được cộng thêm vào tỉ lệ này."),
    P("3. Người giữ chức vụ không đủ năm học thì tỉ lệ giảm nhân với số tháng giữ chức vụ chia 12. Bổ nhiệm từ tháng nào thì tính trọn tháng đó. Cố vấn học tập được coi là làm cả năm học."),
    P("4. Tổng tỉ lệ giảm của một người theo Điều này không quá 35%."),
    P("5. Kiêm nhiệm không làm giảm định mức NCKH."),
    ("h", "Điều 6. Nghỉ dài trong năm học"),
    P("1. Người nghỉ thai sản, nghỉ ốm hoặc đi học tập trung từ 01 tháng trở lên thì cả định mức giảng dạy và định mức NCKH được nhân với (12 trừ số tháng nghỉ) chia 12."),
    P("2. Nghỉ dưới 01 tháng không làm thay đổi định mức."),
    ("h", "Điều 7. Giảng viên tập sự"),
    P("1. Giảng viên tập sự cả năm học được giảm 50% định mức giảng dạy và không phải thực hiện định mức NCKH."),
    P("2. Khối lượng của giảng viên tập sự vẫn được quy đổi và ghi trong bảng tổng hợp, nhưng việc thanh toán theo khoản 4 Điều 16."),
    ("h", "Điều 8. Thứ tự áp dụng"),
    P("Tính lần lượt: định mức theo Điều 4; nhân hệ số nghỉ dài theo Điều 6; giảm theo tổng tỉ lệ kiêm nhiệm tại Điều 5; giảm theo Điều 7 nếu là tập sự; cuối cùng làm tròn theo khoản 1 Điều 3."),
    ("h", "CHƯƠNG III. QUY ĐỔI GIỜ CHUẨN"), ("h", "Điều 9. Giờ lý thuyết"),
    P("1. Giờ chuẩn của một lớp lý thuyết (LT) = số tiết × hệ số lớp đông × hệ số tại Điều 11."),
    P("2. Hệ số lớp đông theo sĩ số:"),
    ("tb", [["Sĩ số", "Đến 50", "Từ 51 đến 80", "Từ 81 đến 120", "Trên 120"], ["Hệ số", "1,0", "1,1", "1,3", "1,5"]], [90, 95, 95, 95, 95]),
    ("h", "Điều 10. Giờ thực hành"),
    P("1. Giờ chuẩn của một lớp thực hành, thí nghiệm (TH) = số tiết × 0,6. Nhóm trên 30 sinh viên thì nhân 0,7 thay cho 0,6."),
    P("2. Không áp dụng hệ số lớp đông tại khoản 2 Điều 9 cho giờ thực hành. Hệ số giảng dạy bằng tiếng Anh tại khoản 1 Điều 11 vẫn áp dụng; hệ số cao học thì không."),
    ("h", "Điều 11. Hệ số ngôn ngữ và bậc đào tạo"),
    P("1. Lớp giảng dạy bằng tiếng Anh: hệ số 1,5. Các học phần ngoại ngữ (mã học phần bắt đầu bằng NN) không được hưởng hệ số này."),
    P("2. Lớp cao học: hệ số 1,3."), P("3. Lớp có cả hai yếu tố trên chỉ áp dụng một hệ số cao nhất. Lớp không có yếu tố nào có hệ số 1,0."),
    ("h", "Điều 12. Lớp ghép"),
    P("Các lớp học phần có cùng mã ghép được giảng chung trong một buổi. Nhóm lớp ghép được tính là một lớp: số tiết tính một lần, sĩ số là tổng sĩ số các lớp trong nhóm."),
    ("h", "Điều 13. Hướng dẫn đồ án tốt nghiệp"),
    P("1. Mỗi đồ án do một người hướng dẫn: 15 giờ chuẩn. Đồ án có hai người hướng dẫn: hướng dẫn chính 10 giờ, hướng dẫn phụ 5 giờ."),
    P("2. Tổng giờ hướng dẫn đồ án của một người trong năm học được tính tối đa 100 giờ."),
    ("h", "Điều 14. Giờ khảo thí"),
    P("Giờ coi thi, chấm thi do phòng Khảo thí xác nhận chỉ được dùng để bù phần giờ giảng dạy còn thiếu so với định mức giảng dạy, tối đa bằng đúng phần còn thiếu. Người đã đủ định mức giảng dạy thì giờ khảo thí không được tính."),
    ("h", "Điều 15. Nghiên cứu khoa học"),
    P("1. Giờ NCKH tính theo Phụ lục 1, chỉ gồm sản phẩm có ngày công bố hoặc ngày nghiệm thu trong năm học."),
    P("2. Người chưa đủ định mức NCKH thì cứ 3 giờ NCKH còn thiếu bị trừ 1 giờ chuẩn khi tính giờ vượt (trừ theo tỉ lệ, kể cả phần lẻ). Giờ NCKH thừa không được cộng vào giờ giảng dạy và không chuyển sang năm sau."),
    ("h", "CHƯƠNG IV. GIỜ VƯỢT ĐỊNH MỨC VÀ THANH TOÁN"), ("h", "Điều 16. Giờ vượt định mức"),
    P("1. Giờ vượt = giờ giảng dạy + giờ khảo thí được bù theo Điều 14 - định mức giảng dạy - số giờ bị trừ theo khoản 2 Điều 15. Kết quả âm thì ghi 0."),
    P("2. Giờ vượt được thanh toán của một người không quá 200 giờ trong một năm học."),
    P("3. Riêng người có giữ chức vụ thuộc nhóm A tại khoản 1 Điều 5, mức tối đa là 120 giờ."),
    P("4. Giảng viên tập sự không được tính giờ vượt; giờ vượt và số tiền ghi 0."),
    P("5. Giờ vượt ghi trong bảng tổng hợp là số giờ sau khi đã áp dụng các khoản 2, 3 và 4."),
    ("h", "Điều 17. Đơn giá"),
    P("1. Đơn giá một giờ vượt theo chức danh tại ngày cuối cùng của năm học: trợ giảng 80.000 đ; giảng viên 100.000 đ; giảng viên chính 120.000 đ; giảng viên cao cấp 150.000 đ."),
    P("2. Từ giờ vượt thứ 1 đến giờ thứ 100 thanh toán 100% đơn giá. Phần vượt trên 100 giờ thanh toán 130% đơn giá."),
    P("3. Số tiền làm tròn đến đồng."),
    ("h", "CHƯƠNG V. TỔ CHỨC THỰC HIỆN"), ("h", "Điều 18. Trách nhiệm"),
    P("1. Khoa và bộ môn kê khai khối lượng của giảng viên trên tệp tổng hợp của năm học. Phòng Tổ chức cán bộ kiểm tra định mức, phòng Đào tạo kiểm tra giờ lên lớp, phòng Khoa học công nghệ kiểm tra giờ NCKH."),
    P("2. Giảng viên có quyền đề nghị điều chỉnh khối lượng trong 10 ngày làm việc kể từ ngày công bố. Số liệu trong tệp tổng hợp đã chốt được dùng để thanh toán."),
    P("3. Giờ họp chuyên môn, tham gia hội nghị, tư vấn tuyển sinh là nhiệm vụ thường xuyên, không quy đổi ra giờ chuẩn."),
    ("h", "Điều 19. Hiệu lực"),
    P("Quy chế áp dụng từ năm học 2025-2026. Các nội dung được sửa đổi sau khi ban hành ghi tại Phụ lục 2 và thay cho nội dung tương ứng trong phạm vi nêu tại đó."),
    ("pb",), ("t1", "PHỤ LỤC 1<br/>Quy đổi sản phẩm nghiên cứu khoa học"),
    ("tb", [["Sản phẩm", "Giờ NCKH", "Cách chia"], ["Bài báo quốc tế", "150 giờ/bài", "Chia đều cho số tác giả"], ["Bài báo trong nước", "60 giờ/bài", "Chia đều cho số tác giả"], ["Đề tài cấp trường, chủ nhiệm", "80 giờ", "Không chia"], ["Đề tài cấp trường, thành viên", "30 giờ/người", "Không chia"]], [190, 110, 170]),
    ("t1", "PHỤ LỤC 2<br/>Các nội dung sửa đổi"), ("c", "(theo Quyết định số 03/QĐ-ĐHBM ngày 05/01/2026)"),
    P("1. Khoản 2 Điều 9: hệ số lớp đông cho sĩ số từ 51 đến 80 là 1,2. Áp dụng cho các lớp của HK2 năm học 2025-2026 trở đi. Các mức sĩ số khác không thay đổi."),
    P("2. Khoản 1 Điều 10: hệ số cho nhóm thực hành trên 30 sinh viên là 0,8. Áp dụng từ năm học 2026-2027."),
    P("3. Khoản 1 Điều 17: đơn giá của giảng viên là 110.000 đ, của giảng viên chính là 130.000 đ. Áp dụng từ năm học 2026-2027."),
], size=11.5)
so = lambda m: (GV[m][3] and "; ".join(c + (f" (từ {tu})" if tu else " (cả năm học)") for c, tu in GV[m][3])) or ""
xlsx(fd / "khoi_luong_2025_2026.xlsx", {
    "Giảng viên": (["Danh sách giảng viên - năm học 2025-2026"], ["Mã GV", "Họ tên", "Chức danh ngày 01/08/2025", "Chức danh ngày 31/07/2026", "Chức vụ kiêm nhiệm", "Số lớp cố vấn học tập", "Nghỉ dài", "Giờ khảo thí", "Ghi chú"],
                   [[m, v[0], CD[v[1]], CD[v[2]], so(m), v[4], f"{v[5][0]} {v[5][1]} tháng" if v[5] and v[5][1] else "", v[7], v[6]] for m, v in GV.items()], [], [8, 24, 18, 18, 46, 12, 22, 10, 40]),
    "Lớp học phần": (["Các lớp học phần đã giảng"], ["Mã lớp", "Học kỳ", "Mã GV", "Mã học phần", "Loại", "Số tiết", "Sĩ số", "Ngôn ngữ giảng dạy", "Bậc", "Mã ghép"], [[x if j != 1 else f"HK{x}" for j, x in enumerate(r)] for r in sorted(LP, key=lambda r: (r[1], r[0]))], [], [14, 8, 8, 13, 7, 8, 8, 18, 10, 9]),
    "Đồ án": (["Hướng dẫn đồ án tốt nghiệp (số đồ án)"], ["Mã GV", "Hướng dẫn một mình", "Hướng dẫn chính (hai người)", "Hướng dẫn phụ (hai người)"], [list(x) for x in sorted(DA)], [], [8, 14, 16, 16]),
    "NCKH": (["Sản phẩm nghiên cứu khoa học đã kê khai"], ["Mã GV", "Sản phẩm", "Số tác giả", "Vai trò", "Ngày công bố / nghiệm thu"], [[a, b, c if isinstance(c, int) else "", c if isinstance(c, str) else "", d] for a, b, c, d in NC], [], [8, 24, 10, 14, 18])})
w(t / "instruction.md", """Phòng Tổ chức cán bộ Trường Đại học Kỹ thuật Bình Minh cần bảng tổng hợp giờ chuẩn năm học 2025-2026.

- `/app/files/quy_che_lam_viec_giang_vien.pdf`: quy chế, gồm cả các phụ lục.
- `/app/files/khoi_luong_2025_2026.xlsx`: khối lượng đã chốt (bốn sheet).

Ghi `/app/output/gio_chuan.json`, mỗi giảng viên thuộc đối tượng của quy chế một phần tử:

```json
[{"ma_gv": "K...", "dinh_muc": 280, "gio_giang": 301.5, "nckh_thieu": 12.5, "gio_vuot": 17.3, "thanh_toan": 1730000}, ...]
```

- `dinh_muc`: định mức giảng dạy cuối cùng; `gio_giang`: tổng giờ giảng dạy theo khoản 3 Điều 2.
- `nckh_thieu`: số giờ NCKH còn thiếu so với định mức NCKH, không thiếu thì ghi `0`.
- `gio_vuot`: giờ vượt được thanh toán; `thanh_toan`: số tiền, đồng.

Không sửa tệp trong `/app/files/`.
""")
w(t / "task.toml", toml("h-8")); env_plain(t)
tests(t, {"cot": ["dinh_muc", "gio_giang", "nckh_thieu", "gio_vuot", "thanh_toan"], "bang": gold}, '''
o = jload("/app/output/gio_chuan.json")
got = {}
for r in o if isinstance(o, list) else []:
    if isinstance(r, dict):
        got.setdefault(nz(r.get("ma_gv")).upper(), []).append(r)
def gan(a, b):
    x = num(a)
    return x is not None and abs(x - b) <= 0.051
for ma, v in gold["bang"].items():
    r = got.get(ma, [])
    ok = len(r) == 1 and all((gan if c == "nckh_thieu" else eq)(r[0].get(c), x) for c, x in zip(gold["cot"], v))
    g.check(ma, ok, required=True, note="" if ok else str(r)[:250])
thua = sorted(set(got) - set(gold["bang"]))
g.check("khong_nguoi_thua", bool(got) and not thua, required=True, note=str(thua)[:200])
''')
K = ["ma_gv", "dinh_muc", "gio_giang", "nckh_thieu", "gio_vuot", "thanh_toan"]
def save(k, b, why=None):
    jd(CHECK / "h-8" / k / "gio_chuan.json", [dict(zip(K, [m] + v)) for m, v in b.items()])
    if why: w(CHECK / "h-8" / k / "why.txt", why + "\n")
save("right", gold)
def one(m, alt, **k):
    b = dict(gold); b[m] = solve(**k)[m]; assert b[m] != gold[m], m; return b
save("wrong1", one("K108", 0, hk2=Fr(11, 10)), "K108: lớp HK2 sĩ số 51-80 vẫn nhân 1,1; Phụ lục 2 mục 1 sửa thành 1,2 cho HK2.")
save("wrong2", one("K105", 0, cd_gia=1), "K105: thanh toán theo đơn giá trợ giảng; Điều 17 dùng chức danh tại ngày cuối năm học (giảng viên).")
save("wrong3", one("K109", 0, nckh_ky=False), "K109: tính cả bài báo công bố 28/07/2025, trước năm học (khoản 1 Điều 15), nên sai số giờ NCKH thiếu và giờ vượt.")
if __name__ == "__main__":
    solve(chitiet=True)
    for m, v in gold.items(): print(m, v)
    for k in ({"hk2": Fr(11, 10)}, {"ghep": False}, {"cap": 100}, {"tapsu": False}, {"nckh_ky": False}, {"tran": False}, {"cd_gia": 1}, {"cd_dm": 2}, {"k130": False}, {"tranda": 999}, {"nn": False}):
        a = solve(**k); print(list(k), [m for m in gold if a[m] != gold[m]])
    print(len(LP), "lớp")
