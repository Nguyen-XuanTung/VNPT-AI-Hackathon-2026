# h-3: phí quá hạn thư viện đến 30/11/2026
import datetime as dt, random
from common import *
R = random.Random(3303)
t = fresh("h-3"); fd = t / "environment" / "files"
D = lambda d, m: dt.date(2026, m, d)
CHOT = D(30, 11)
BD = {}
for i, (m, l) in enumerate([("SV-104", "SV"), ("SV-118", "SV"), ("SV-121", "SV"), ("SV-133", "SV"), ("SV-147", "SV"), ("SV-150", "SV"), ("SV-162", "SV"), ("SV-175", "SV"), ("SV-188", "SV"), ("SV-193", "SV"),
                            ("HV-021", "HV"), ("HV-034", "HV"), ("HV-046", "HV"), ("HV-059", "HV"), ("GV-005", "GV"), ("GV-012", "GV"), ("GV-017", "GV")]):
    BD[m] = l
nghi = [(D(1, 9), "Cả hai", "Nghỉ lễ"), (D(2, 9), "Cả hai", "Nghỉ lễ"), (D(17, 10), "Cơ sở 1", "Bảo trì điện"), (D(2, 11), "Cơ sở 2", "Kiểm kê kho"), (D(3, 11), "Cơ sở 2", "Kiểm kê kho"),
        (D(4, 11), "Cơ sở 2", "Kiểm kê kho"), (D(14, 11), "Cơ sở 1", "Hội thảo toàn trường"), (D(20, 11), "Cả hai", "Lễ kỷ niệm 20/11"), (D(21, 11), "Cơ sở 2", "Chuyển kho")]
# (mã, bạn đọc, loại tài liệu, giá bìa, ngày mượn, gia hạn, ngày trả / báo mất, trạng thái)
TRA, CON, MAT = "Đã trả", "Đang mượn", "Báo mất"
L = [
 ("CS1-001", "SV-104", "GT", 96000, D(5, 10), [], D(17, 11), TRA),        # hạn 19/10: mức cũ, chạm nhiều ngày CN
 ("CS1-002", "SV-118", "GT", 142000, D(19, 10), [], D(12, 11), TRA),      # hạn 02/11: mức mới
 ("CS1-003", "HV-021", "GT", 185000, D(5, 10), [D(26, 10)], D(16, 11), TRA),
 ("CS1-004", "SV-121", "TK", 64000, D(26, 10), [], D(24, 11), TRA),       # chạm trần 50%
 ("CS1-005", "GV-005", "GT", 210000, D(7, 9), [], D(25, 11), TRA),
 ("CS1-006", "SV-133", "GT", 78000, D(2, 11), [], D(19, 11), TRA),        # quá hạn <= 3 ngày
 ("CS1-007", "SV-147", "TK", 250000, D(27, 10), [], D(28, 11), TRA),      # đính chính ngày trả
 ("CS1-008", "SV-150", "TB", 390000, D(20, 10), [], D(16, 11), TRA),
 ("CS1-009", "HV-034", "TK", 175000, D(2, 11), [D(9, 11)], D(26, 11), TRA),   # TK không được gia hạn
 ("CS1-010", "GV-012", "TB", 520000, D(21, 9), [], D(19, 11), TRA),
 ("CS1-011", "SV-162", "GT", 88000, D(31, 10), [], D(21, 11), TRA),       # hạn 14/11 đóng cửa -> 16/11
 ("CS1-012", "SV-175", "GT", 132000, D(26, 10), [], D(27, 11), TRA),
 ("CS1-013", "SV-104", "GT", 99000, D(2, 11), [D(14, 11), D(23, 11)], None, CON),
 ("CS1-014-LT", "HV-046", "GT", 150000, D(1, 10), [], D(20, 11), TRA),
 ("CS1-015", "SV-181", "TK", 120000, D(2, 11), [], D(19, 11), TRA),       # mã bạn đọc sai -> đính chính SV-188
 ("CS1-016", "SV-193", "GT", 105000, D(3, 10), [], D(6, 11), TRA),        # hạn 17/10 đóng cửa -> 19/10
 ("CS1-017", "GV-017", "TK", 98000, D(16, 11), [], D(30, 11), TRA),
 ("CS1-018", "HV-059", "GT", 164000, D(19, 10), [D(10, 11)], D(28, 11), TRA),   # gia hạn sau hạn -> vô giá trị
 ("CS1-019", "SV-121", "TK", 210000, D(20, 10), [], D(30, 10), MAT),       # báo mất trước 01/11: 150%
 ("CS1-020", "SV-133", "GT", 86000, D(12, 10), [D(24, 10), D(31, 10), D(9, 11)], D(23, 11), TRA),  # chỉ 2 lần gia hạn
 ("CS1-021", "SV-188", "GT", 118000, D(28, 10), [], D(28, 11), TRA),      # phiếu đính chính áp cho lượt này
 ("CS1-022", "HV-021", "GT", 92000, D(27, 10), [], None, CON),            # đúng 10 ngày: chưa khoá
 ("CS1-023", "GV-005", "TK", 310000, D(28, 10), [], None, CON),
 ("CS1-024", "SV-150", "GT", 70000, D(4, 11), [], D(18, 11), TRA),
 ("CS2-001", "SV-118", "TK", 134000, D(26, 10), [], D(12, 11), TRA),      # hạn 02/11 kiểm kê -> 05/11
 ("CS2-002", "SV-147", "GT", 125000, D(20, 10), [], D(10, 11), TRA),      # hạn 03/11 -> 05/11; 4 ngày
 ("CS2-003", "HV-034", "GT", 143000, D(13, 10), [], D(17, 11), TRA),      # hạn 03/11 -> 05/11
 ("CS2-004", "SV-162", "TK", 88000, D(5, 11), [], D(12, 11), MAT),        # 200%
 ("CS2-005", "GV-012", "GT", 160000, D(14, 9), [D(28, 10)], None, CON),
 ("CS2-006", "SV-175", "GT", 97000, D(12, 10), [], D(30, 10), TRA),
 ("CS2-007", "HV-046", "TB", 260000, D(19, 10), [], D(24, 11), TRA),
 ("CS2-008", "SV-193", "TK", 156000, D(10, 11), [], D(26, 11), TRA),
 ("CS2-009", "SV-104", "TK", 80000, D(30, 10), [], D(17, 11), TRA),
 ("CS2-010", "HV-059", "GT", 112000, D(26, 10), [], D(28, 11), TRA),
 ("CS2-011", "HV-059", "GT", 112000, D(26, 10), [], D(28, 11), TRA),      # trùng -> huỷ
 ("CS2-012", "GV-017", "GT", 135000, D(1, 10), [], D(20, 11), MAT),       # mất GT: 150%, GV không được giảm
 ("CS2-013-LT", "SV-118", "TK", 200000, D(5, 10), [], D(27, 11), TRA),
 ("CS2-014", "SV-150", "GT", 83000, D(16, 10), [], D(6, 11), TRA),         # hạn 30/10: mức cũ
 ("CS2-015", "HV-046", "GT", 178000, D(9, 10), [], None, CON),            # hạn 30/10, còn mượn
 ("CS2-016", "SV-188", "GT", 109000, D(6, 11), [D(20, 11)], D(30, 11), TRA),   # hạn 20/11 nghỉ, 21 nghỉ, 22 CN -> 23/11; gia hạn hợp lệ
 ("CS2-017", "SV-133", "TK", 91000, D(9, 11), [], D(20, 11), TRA),
 ("CS2-018", "HV-021", "GT", 147000, D(15, 10), [], D(11, 11), TRA),
]
DCH = {"CS1-007": ("tra", D(18, 11)), "CS1-021": ("tra", D(17, 11)), "CS1-015": ("bd", "SV-188"), "CS2-011": ("huy",)}
def dong(d, cs): return d.weekday() == 6 or any(x == d and (c == "Cả hai" or c == f"Cơ sở {cs}") for x, c, _ in nghi)
def doi(d, cs):
    while dong(d, cs): d += dt.timedelta(1)
    return d
def solve(dc=DCH, gt_moi=2000, moi_theo="han", tk_mat=2, demCN=False, an_han=3, gv=True, bo_nghi=False):
    luot, bd = {}, {}
    for ma, b, loai, gia, muon, gh, tra, tt in L:
        if ma.endswith("-LT"): continue
        x = dc.get(ma)
        if x:
            if x[0] == "huy": continue
            if x[0] == "tra": tra = x[1]
            if x[0] == "bd": b = x[1]
        cs = ma[2]; k = BD[b]
        han = doi(muon + dt.timedelta(7 if loai == "TK" else {"SV": 14, "HV": 21, "GV": 45}[k]), cs)
        n = 0
        for g_ in gh:
            if loai != "TK" and n < 2 and g_ <= han: han = doi(han + dt.timedelta(7), cs); n += 1
        if tt == MAT:
            ph = gia * tk_mat if loai == "TK" and tra >= D(1, 11) else gia * 3 // 2; q = 0
        else:
            end = tra or CHOT; q = 0; d = han
            while d < end:
                d += dt.timedelta(1)
                if demCN or not dong(d, cs): q += 1
            moc = han if moi_theo == "han" else muon
            mu = {"GT": gt_moi if moc >= D(1, 11) else 1000, "TK": 5000, "TB": 10000}[loai]
            ph = 0 if q <= an_han else min(q * mu, gia // 2 // 1000 * 1000)
            if k == "GV" and gv: ph //= 2
        luot[ma] = [han.isoformat(), q, ph]
        e = bd.setdefault(b, [0, "Không"]); e[0] += ph
        if tt == CON and q > 10: e[1] = "Có"
    for e in bd.values():
        if e[0] > 100000: e[1] = "Có"
    return {"luot": dict(sorted(luot.items())), "ban_doc": dict(sorted(bd.items()))}
gold = solve()

pdf(fd / "noi_quy_muon_tra.pdf", [
    ("c", "THƯ VIỆN TRƯỜNG ĐẠI HỌC PHƯƠNG NAM"), ("t1", "NỘI QUY MƯỢN TRẢ TÀI LIỆU"), ("c", "Áp dụng từ ngày 01/08/2026"),
    ("h", "Điều 1. Ký hiệu"),
    ("p", "Bạn đọc: sinh viên (mã SV), học viên cao học (mã HV), giảng viên (mã GV). Tài liệu: GT là giáo trình, TK là tài liệu tham khảo, TB là đĩa và thiết bị nghe nhìn. Mã lượt mượn bắt đầu bằng cơ sở nơi mượn (CS1, CS2)."),
    ("h", "Điều 2. Hạn trả"),
    ("p", "1. Thời hạn mượn: sinh viên 14 ngày, học viên cao học 21 ngày, giảng viên 45 ngày. Riêng tài liệu TK là 7 ngày đối với mọi bạn đọc."),
    ("p", "2. Hạn trả là ngày mượn cộng với số ngày tại khoản 1 (mượn ngày 01, thời hạn 14 ngày thì hạn trả là ngày 15)."),
    ("p", "3. Nếu hạn trả rơi vào ngày đóng cửa của cơ sở nơi mượn thì dời đến ngày mở cửa gần nhất sau đó của cơ sở này. Ngày đóng cửa gồm mọi ngày Chủ nhật và các ngày trong danh sách ngày đóng cửa của từng cơ sở. Thứ Bảy mở cửa bình thường."),
    ("h", "Điều 3. Gia hạn"),
    ("p", "1. Mỗi lần gia hạn cộng thêm 7 ngày vào hạn trả hiện hành (hạn đã dời theo khoản 3 Điều 2), kết quả lại áp dụng khoản 3 Điều 2."),
    ("p", "2. Mỗi lượt mượn được gia hạn tối đa 2 lần. Lần gia hạn thực hiện sau hạn trả hiện hành, hoặc vượt quá 2 lần, không có giá trị. Gia hạn đúng ngày hạn trả vẫn có giá trị."),
    ("p", "3. Tài liệu TK không được gia hạn; nếu sổ có ghi gia hạn thì bỏ qua."),
    ("h", "Điều 4. Số ngày quá hạn"),
    ("p", "1. Số ngày quá hạn là số ngày mở cửa của cơ sở nơi mượn, tính từ ngày liền sau hạn trả đến hết ngày trả. Ngày đóng cửa không tính."),
    ("p", "2. Tài liệu chưa trả thì tính đến hết ngày chốt sổ. Tài liệu báo mất không tính số ngày quá hạn (ghi 0)."),
    ("h", "Điều 5. Mức thu"),
    ("p", "1. Phí quá hạn cho mỗi ngày quá hạn: GT 1.000 đ, TK 5.000 đ, TB 10.000 đ."),
    ("p", "2. Quá hạn từ 3 ngày trở xuống thì không thu phí. Quá hạn trên 3 ngày thì thu cho toàn bộ số ngày quá hạn."),
    ("p", "3. Phí quá hạn của một lượt không vượt quá 50% giá bìa; mức trần này được làm tròn xuống đến nghìn đồng."),
    ("p", "4. Giảng viên nộp 50% phí quá hạn sau khi đã áp dụng khoản 3, không làm tròn thêm."),
    ("p", "5. Tài liệu báo mất: bồi thường 150% giá bìa, không thu phí quá hạn, không giảm cho bất kỳ đối tượng nào."),
    ("h", "Điều 6. Mượn liên thư viện"),
    ("p", "Lượt mượn có mã kết thúc bằng “-LT” do thư viện chủ quản theo dõi và thu phí; không đưa vào bảng phí của Thư viện và không tính cho bạn đọc."),
    ("h", "Điều 7. Khoá thẻ"),
    ("p", "Thẻ của bạn đọc bị khoá khi tổng số tiền phải nộp (phí quá hạn và bồi thường, ở cả hai cơ sở) trên 100.000 đ, hoặc khi còn tài liệu chưa trả đã quá hạn trên 10 ngày tính theo Điều 4."),
])
docx(fd / "quyet_dinh_27.docx", [
    ("c", "TRƯỜNG ĐẠI HỌC PHƯƠNG NAM - THƯ VIỆN"), ("t1", "QUYẾT ĐỊNH SỐ 27/QĐ-TV"), ("c", "Ngày 25/10/2026 - Sửa đổi một số điều của Nội quy mượn trả tài liệu"),
    ("p", "Điều 1. Sửa khoản 1 Điều 5 như sau: phí quá hạn đối với tài liệu GT là 2.000 đ cho mỗi ngày quá hạn. Mức của TK và TB không thay đổi. Quy định này áp dụng cho các lượt có hạn trả (đã tính dời ngày và gia hạn) từ ngày 01/11/2026; lượt có hạn trả trước ngày đó áp dụng mức cũ cho toàn bộ số ngày quá hạn."),
    ("p", "Điều 2. Sửa khoản 5 Điều 5 như sau: tài liệu TK báo mất từ ngày 01/11/2026 bồi thường 200% giá bìa. Các loại tài liệu khác không thay đổi."),
    ("p", "Điều 3. Sửa Điều 7 như sau: mức tiền để khoá thẻ là trên 80.000 đ. Quy định tại Điều này áp dụng từ ngày 01/01/2027."),
    ("p", "Điều 4. Các nội dung khác của Nội quy giữ nguyên hiệu lực."), ("c", "GIÁM ĐỐC THƯ VIỆN (đã ký) Tạ Quang Hưng")])
w(fd / "phieu_dinh_chinh.txt", """THƯ VIỆN TRƯỜNG ĐẠI HỌC PHƯƠNG NAM
SỔ PHIẾU ĐÍNH CHÍNH THÁNG 11/2026 (sổ mượn trả chưa sửa theo các phiếu này)

Phiếu 01 (18/11/2026) - Lượt CS1-007: ngày trả đúng là 18/11/2026.
Phiếu 02 (19/11/2026) - Lượt CS1-012: ngày trả đúng là 17/11/2026.
Phiếu 03 (23/11/2026) - Lượt CS1-015: mã bạn đọc đúng là SV-188.
Phiếu 04 (28/11/2026) - Lượt CS2-011 ghi trùng với lượt CS2-010. Huỷ lượt CS2-011.
Phiếu 05 (30/11/2026) - Phiếu 02 ghi nhầm mã lượt: nội dung Phiếu 02 là của lượt CS1-021, lượt CS1-012 giữ nguyên như trong sổ.
""")
hd = ["Mã lượt", "Mã bạn đọc", "Loại tài liệu", "Giá bìa (đ)", "Ngày mượn", "Các ngày gia hạn", "Ngày trả / báo mất", "Trạng thái"]
rr = lambda p: [[a, b, c, d, e, "; ".join(x.strftime("%d/%m/%Y") for x in f_), g_, h] for a, b, c, d, e, f_, g_, h in L if a.startswith(p)]
HO = "Nguyễn Trần Lê Phạm Hoàng Vũ Đặng Bùi".split(); TEN = "An Bình Châu Dung Hà Khánh Lan Minh Nam Phúc Sơn Trang Việt Yến".split()
xlsx(fd / "so_muon_tra.xlsx", {
    "Cơ sở 1": (["Sổ mượn trả - Cơ sở 1", "Các lượt còn phải xét đến ngày chốt sổ 30/11/2026"], hd, rr("CS1"), [], [13, 12, 12, 12, 13, 26, 16, 12]),
    "Cơ sở 2": (["Sổ mượn trả - Cơ sở 2", "Các lượt còn phải xét đến ngày chốt sổ 30/11/2026"], hd, rr("CS2"), [], [13, 12, 12, 12, 13, 26, 16, 12]),
    "Bạn đọc": ([], ["Mã bạn đọc", "Họ tên", "Đối tượng"], [[m, f"{R.choice(HO)} {R.choice(['Thị', 'Văn', 'Đức', 'Thu'])} {R.choice(TEN)}", {"SV": "Sinh viên", "HV": "Học viên cao học", "GV": "Giảng viên"}[l]] for m, l in BD.items()], [], [13, 26, 20]),
    "Ngày đóng cửa": (["Ngày đóng cửa ngoài Chủ nhật"], ["Ngày", "Cơ sở", "Lý do"], [list(x) for x in nghi], [], [14, 12, 26])})
w(t / "instruction.md", """Thư viện Trường Đại học Phương Nam chốt sổ ngày 30/11/2026 và cần bảng phí quá hạn. Tài liệu trong `/app/files/`:

- `noi_quy_muon_tra.pdf`: nội quy; `quyet_dinh_27.docx`: quyết định sửa đổi.
- `so_muon_tra.xlsx`: sổ mượn trả của hai cơ sở, danh sách bạn đọc, ngày đóng cửa; `phieu_dinh_chinh.txt`: các phiếu đính chính sổ.

Lập `/app/output/phi_qua_han.xlsx` có đúng hai sheet, dòng đầu mỗi sheet là tiêu đề:

- `Lượt mượn`: `Mã lượt`, `Hạn trả`, `Số ngày quá hạn`, `Phải nộp`. Mỗi lượt thuộc bảng phí một dòng, kể cả lượt không phải nộp tiền. `Hạn trả` là hạn cuối cùng sau dời ngày và gia hạn, ghi dạng `YYYY-MM-DD`; `Phải nộp` là phí quá hạn hoặc tiền bồi thường, số nguyên đồng.
- `Bạn đọc`: `Mã bạn đọc`, `Tổng phải nộp`, `Khoá thẻ` (`Có` hoặc `Không`). Mỗi bạn đọc có ít nhất một lượt trong sheet `Lượt mượn` một dòng.

Không thêm dòng cộng. Không sửa tệp trong `/app/files/`.
""")
w(t / "task.toml", toml("h-3")); env_plain(t)
tests(t, {"bang": gold}, '''
wb = book("/app/output/phi_qua_han.xlsx")
for sheet, khoa, gd in (("Lượt mượn", "Mã lượt", gold["bang"]["luot"]), ("Bạn đọc", "Mã bạn đọc", gold["bang"]["ban_doc"])):
    head, rows = table(wb, sheet) if wb else ([], None)
    got = {}
    for r in rows or []:
        got.setdefault(nz(r.get(khoa)).upper(), []).append(r)
    for ma, v in gd.items():
        r = got.get(ma, [])
        ok = len(r) == 1
        if ok and sheet == "Lượt mượn":
            ok = day(r[0].get("Hạn trả")) == v[0] and eq(r[0].get("Số ngày quá hạn"), v[1]) and eq(r[0].get("Phải nộp"), v[2])
        elif ok:
            ok = eq(r[0].get("Tổng phải nộp"), v[0]) and nz(r[0].get("Khoá thẻ") or r[0].get("Khóa thẻ")).lower() == v[1].lower()
        g.check(ma, ok, required=True, note="" if ok else str(r)[:200])
    thua = sorted(set(got) - set(gd))
    g.check("khong_thua_" + khoa, bool(got) and not thua, weight=2, required=True, note=str(thua)[:200])
''')
def save(k, b, why=None):
    out_xlsx(CHECK / "h-3" / k / "phi_qua_han.xlsx", {"Lượt mượn": [["Mã lượt", "Hạn trả", "Số ngày quá hạn", "Phải nộp"]] + [[m] + v for m, v in b["luot"].items()], "Bạn đọc": [["Mã bạn đọc", "Tổng phải nộp", "Khoá thẻ"]] + [[m] + v for m, v in b["ban_doc"].items()]})
    if why: w(CHECK / "h-3" / k / "why.txt", why + "\n")
def mix(alt, luot):
    """chỉ một lượt sai, tổng bạn đọc tính lại theo lượt đó"""
    b = json.loads(json.dumps(gold)); a = b["luot"][luot]; assert alt["luot"][luot] != a, luot
    bdm = {x[0]: x[1] for x in L}; bdm["CS1-015"] = "SV-188"
    k = bdm[luot]; b["luot"][luot] = alt["luot"][luot]; b["ban_doc"][k][0] += alt["luot"][luot][2] - a[2]
    lock = b["ban_doc"][k][0] > 100000 or any(x[1] == k and x[7] == CON and b["luot"].get(x[0], [0, 0])[1] > 10 for x in L)
    b["ban_doc"][k][1] = "Có" if lock else "Không"
    return b
save("right", gold)
b = mix(solve(moi_theo="muon"), "CS1-002"); save("wrong1", b, "CS1-002: hạn trả 02/11/2026 nhưng vẫn tính mức cũ 1.000 đ vì xét theo ngày mượn; Quyết định 27 Điều 1 xét theo hạn trả.")
b = mix(solve(demCN=True), "CS2-007"); save("wrong2", b, "CS2-007: số ngày quá hạn tính cả Chủ nhật và ngày đóng cửa; Điều 4 khoản 1 chỉ tính ngày mở cửa.")
b = json.loads(json.dumps(gold)); m = "HV-034"; assert b["ban_doc"][m][1] == "Không" and 80000 < b["ban_doc"][m][0] <= 100000; b["ban_doc"][m][1] = "Có"
save("wrong3", b, f"{m}: xét khoá thẻ theo ngưỡng 80.000 đ của Quyết định 27 Điều 3, mà ngưỡng này chỉ áp dụng từ 01/01/2027.")
if __name__ == "__main__":
    for m, v in gold["luot"].items(): print(m, v)
    for m, v in gold["ban_doc"].items(): print(m, v)
    for k in ({"gt_moi": 1000}, {"moi_theo": "muon"}, {"tk_mat": 1.5}, {"demCN": True}, {"gv": False}, {"dc": {**DCH, "CS1-012": ("tra", D(17, 11))}}):
        a = solve(**k); print(k, [m for m in gold["luot"] if a["luot"].get(m) != gold["luot"][m]])
