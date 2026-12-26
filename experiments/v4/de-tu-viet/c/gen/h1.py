# h-1: phiếu thu phí căn hộ tháng 11/2026
import datetime as dt, random
from fractions import Fraction as Fr
from common import *
D = dt.date
R = random.Random(1101)
t = fresh("h-1"); fd = t / "environment" / "files"
HO = "Nguyễn Trần Lê Phạm Hoàng Vũ Đặng Bùi Đỗ Hồ Dương Lý".split(); TEN = "An Bình Châu Dung Giang Hà Hải Khánh Lan Long Mai Minh Nam Ngọc Phúc Quân Sơn Thảo Trang Tú Uyên Việt Yến".split()
ten = lambda: R.choice(HO) + " " + R.choice(["Văn", "Thị", "Minh", "Đức", "Thu", "Quốc"]) + " " + R.choice(TEN)

can = {}  # mã -> dict
def add(ma, tt, ng, bg=None, mau=False):
    can[ma] = dict(ten=ten(), tt=tt, tim=round(tt * 1.087, 1), ng=ng, bg=bg or D(2025, R.randint(5, 12), R.randint(1, 28)), mau=mau)
A = [f"A-{f:02d}{c:02d}" for f in (3, 4, 5, 6, 7, 8) for c in (1, 2, 3, 4)]
B = [f"B-{f:02d}{c:02d}" for f in (3, 4, 5, 6, 7, 8) for c in (1, 2, 3, 4)][:22]
DT = [56.4, 63.7, 68.2, 74.5, 81.3, 92.6]
for m in A + B:
    add(m, R.choice(DT), R.choice([1, 2, 2, 3, 3, 4, 4, 5]))
can["A-0502"].update(mau=True, ng=0); can["B-0601"].update(mau=True, ng=0)
can["A-0703"].update(ng=0); can["B-0404"].update(ng=0)           # căn trống
can["A-0804"].update(bg=D(2026, 11, 12)); can["B-0803"].update(bg=D(2026, 11, 21), ng=0) if "B-0803" in can else None
can["B-0702"].update(bg=D(2026, 11, 21), ng=2)
can["B-0802"].update(bg=D(2026, 12, 5), ng=0)                     # chưa phát sinh
can["A-0403"].update(bg=D(2026, 11, 1))

# xe: (mã, loại, biển, đăng ký, huỷ)
xe = []
def bs(k): return f"{R.choice(['29', '30', '51', '43'])}{R.choice('ABCDEFGHK')}{'1-' if k == 'm' else '-'}{R.randint(10000, 99999)}"
plan_o = {"A-0301": 1, "A-0404": 2, "A-0601": 1, "A-0702": 1, "B-0303": 2, "B-0501": 1, "B-0504": 1, "B-0703": 1, "A-0803": 1, "B-0304": 1}
for m, n in plan_o.items():
    for i in range(n):
        xe.append([m, "Ô tô", bs("o"), D(2026, R.randint(1, 8), R.randint(1, 28)) if i == 0 else D(2026, 9, R.randint(1, 28)), None])
for m in A + B:
    if can[m]["mau"] or m == "B-0802": continue
    for i in range(min(2, max(0, can[m]["ng"] - R.choice([0, 1, 2])))):
        xe.append([m, "Xe máy", bs("m"), D(2026, R.randint(1, 9), R.randint(1, 28)), None])
def moto(m, *ds):
    xe[:] = [x for x in xe if not (x[0] == m and x[1].startswith("Xe máy"))]
    for d in ds:
        d = d if isinstance(d, tuple) else (d, None, "Xe máy")
        xe.append([m, d[2] if len(d) > 2 else "Xe máy", bs("m"), d[0], d[1]])
moto("A-0304", D(2026, 2, 3), D(2026, 5, 9), (D(2026, 6, 1), None, "Xe máy điện"))
moto("B-0403", D(2026, 1, 13), D(2026, 4, 2), D(2026, 11, 16))         # xe thứ ba, nửa tháng
moto("A-0602", D(2026, 3, 3), (D(2026, 3, 9), D(2026, 11, 15), "Xe máy"), D(2026, 8, 8))   # ba xe, một xe huỷ đúng ngày 15
moto("B-0602", D(2026, 3, 5), (D(2026, 4, 9), D(2026, 11, 16), "Xe máy"))  # huỷ ngày 16: thu đủ
moto("A-0801", (D(2026, 1, 5), D(2026, 10, 30), "Xe máy"), D(2026, 11, 15))  # huỷ trước kỳ + đăng ký đúng ngày 15
moto("B-0701", D(2026, 7, 5), (D(2026, 12, 1), None, "Xe máy"))          # đăng ký sau kỳ
moto("A-0704", D(2026, 1, 9), (D(2026, 2, 9), D(2026, 10, 31), "Xe máy"), D(2026, 6, 9), D(2026, 7, 7))
moto("B-0702", D(2026, 11, 22)); moto("A-0804", D(2026, 11, 13), D(2026, 11, 13)); moto("A-0403", D(2026, 11, 2))
xe += [["A-0303", "Xe đạp", "XD-011", D(2026, 5, 5), None], ["B-0502", "Xe đạp điện", "XD-024", D(2026, 8, 1), None], ["B-0302", "Xe đạp", "XD-030", D(2026, 11, 18), None], ["A-0701", "Xe đạp điện", "XD-041", D(2026, 4, 1), None]]
dc = []  # dòng đính chính ở tờ sau: thay hoàn toàn dòng trước cùng biển số
def find(m, k, i=0): return [x for x in xe if x[0] == m and x[1] == k][i]
x = find("A-0601", "Ô tô"); dc.append([x[0], "Ô tô", x[2], x[3], D(2026, 11, 9)])
x = find("B-0501", "Ô tô"); dc.append(["B-0503", "Ô tô", x[2], x[3], None])   # chuyển căn
x = find("A-0304", "Xe máy", 1); dc.append([x[0], "Xe đạp điện", x[2], x[3], None])
assert len({r[2] for r in xe}) == len(xe)
R.shuffle(xe)
cut = 34
to1, to2 = xe[:cut], xe[cut:]
for d in dc:   # bảo đảm dòng gốc ở tờ 1
    for i, x in enumerate(to2):
        if x[2] == d[2]:
            j = next(j for j, y in enumerate(to1) if not any(y[2] == q[2] for q in dc)); to1[j], to2[i] = to2[i], to1[j]
for d in dc: to2.insert(R.randint(2, len(to2) - 1), d)

# nước
nuoc = {"A": [], "B": []}
for m in A + B:
    c = can[m]
    if c["mau"] or c["bg"] > D(2026, 11, 30): continue
    k = 1000 if m[0] == "B" else 1
    use = round(max(0, c["ng"] * R.choice([3.2, 4.1, 4.6, 5.0, 5.7, 6.3]) + R.choice([0, .4, 1.1])), 1)
    a = round(R.uniform(40, 700), 1)
    if m == "A-0302": c["ng"] = 3; use = 15.0      # đúng định mức mới
    if m == "A-0703": use = 1.5
    if m == "B-0404": use = 2.4
    if m == "B-0803": use = 0.0
    dh = f"{'E' if m[0] == 'B' else 'C'}{R.randint(100000, 999999)}"
    rows = [[m, dh, a, round(a + use, 1), D(2026, 11, 28)]]
    if m == "A-0401": rows = [[m, dh, a, round(a + 31.6, 1), D(2026, 11, 27)], [m, dh, a, round(a + 13.6, 1), D(2026, 11, 30)]]
    if m == "B-0402": rows = [[m, dh, a, round(a + 9.2, 1), D(2026, 11, 29)], [m, dh, a, round(a + 19.2, 1), D(2026, 11, 25)]]   # dòng ghi sớm nằm dưới
    if m == "A-0604": rows = [[m, dh, a, round(a + 6.3, 1), D(2026, 11, 14)], [m, "C" + str(R.randint(100000, 999999)), 0, 8.9, D(2026, 11, 28)]]
    if m == "B-0603": rows = [[m, dh, a, round(a + 11.4, 1), D(2026, 11, 10)], [m, "E" + str(R.randint(100000, 999999)), 0.2, 12.7, D(2026, 11, 28)]]
    nuoc[m[0]] += [[r[0], r[1], int(round(r[2] * k)) if k > 1 else r[2], int(round(r[3] * k)) if k > 1 else r[3], r[4]] for r in rows]
# đẩy dòng ghi lại xuống cuối bảng tháp A
z = [r for r in nuoc["A"] if r[0] == "A-0401"][1]; nuoc["A"].remove(z); nuoc["A"].append(z)

# ---- lời giải của bộ sinh
def nghin(v): return int((v + 500) // 1000) * 1000
eff = {}
for r in to1 + to2: eff[r[2]] = r
gold = {}
def solve(gia_B=12500, dinh=5, oto2=1800000, bo=()):
    out = {}
    for m, c in can.items():
        if c["mau"] or c["bg"] > D(2026, 11, 30): continue
        gia = gia_B if m[0] == "B" else 11000
        days = 30 if c["bg"] < D(2026, 11, 1) else 30 - c["bg"].day + 1
        ql = Fr(str(c["tt"])) * gia * days / 30
        if c["ng"] == 0: ql = ql * 7 / 10
        px = Fr(0); km = ko = 0
        for r in sorted((r for r in eff.values() if r[0] == m), key=lambda r: r[3]):
            if r[3] > D(2026, 11, 30) or (r[4] and r[4] < D(2026, 11, 1)): continue
            h = Fr(1)
            if r[3] >= D(2026, 11, 16): h = Fr(1, 2)
            if r[4] and r[4] <= D(2026, 11, 15): h = Fr(1, 2)
            if r[1] == "Ô tô": ko += 1; p = 1250000 if ko == 1 else oto2
            elif r[1].startswith("Xe máy"): km += 1; p = 100000 if km <= 2 else 180000
            else: p = 30000
            px += p * h
        last = {}
        for r in nuoc[m[0]]:
            if r[0] == m and (r[1] not in last or last[r[1]][4] < r[4]): last[r[1]] = r
        use = sum(Fr(str(r[3])) - Fr(str(r[2])) for r in last.values())
        if m[0] == "B": use /= 1000
        dm = dinh * c["ng"]
        nu = (min(use, dm) * 9000 + max(use - dm, 0) * 15500) * Fr(11, 10)
        out[m] = [nghin(ql), nghin(px), nghin(nu)]
        out[m].append(sum(out[m]))
    return out
gold = solve()

# ---- tài liệu
docx(fd / "quy_dinh_thu_phi.docx", [
    ("c", "BAN QUẢN LÝ KHU CĂN HỘ LAM VIÊN"), ("t1", "QUY ĐỊNH THU PHÍ DỊCH VỤ"), ("c", "(Áp dụng từ kỳ phí tháng 03/2026)"),
    ("h", "Điều 1. Phạm vi"),
    ("p", "1. Kỳ phí là một tháng dương lịch. Mỗi căn hộ thuộc diện thu phí có một dòng trong bảng phí của kỳ."),
    ("p", "2. Căn mẫu của chủ đầu tư và căn có ngày bàn giao sau ngày cuối của kỳ phí không thuộc diện thu phí và không ghi trong bảng phí."),
    ("p", "3. Số liệu lấy theo tệp số liệu kỳ phí do bộ phận kỹ thuật và bảo vệ lập; phải đọc cả tiêu đề cột và chú thích dưới bảng."),
    ("h", "Điều 2. Phí quản lý"),
    ("p", "1. Đơn giá: 11.000 đ/m²/tháng, tính trên diện tích thông thuỷ."),
    ("p", "2. Căn bàn giao trong kỳ: phí quản lý tính theo số ngày từ ngày bàn giao (tính cả ngày bàn giao) đến hết kỳ, chia cho số ngày của tháng."),
    ("p", "3. Căn trống, tức là căn có số người đăng ký ở bằng 0, được giảm 30% phí quản lý (áp dụng sau khoản 2, nếu có)."),
    ("h", "Điều 3. Phí gửi xe"),
    ("p", "1. Ô tô: 1.250.000 đ/xe/tháng."),
    ("p", "2. Xe máy, xe máy điện: 100.000 đ/xe/tháng cho xe thứ nhất và xe thứ hai của một căn; 180.000 đ/xe/tháng từ xe thứ ba. Thứ tự xe tính theo ngày đăng ký, trong số các xe còn phải thu phí ở kỳ này."),
    ("p", "3. Xe đạp, xe đạp điện: 30.000 đ/xe/tháng."),
    ("p", "4. Xe đăng ký trong kỳ: đăng ký đến hết ngày 15 thu đủ tháng, đăng ký từ ngày 16 thu 50%. Xe huỷ trong kỳ: huỷ đến hết ngày 15 thu 50%, huỷ từ ngày 16 thu đủ tháng. Xe huỷ trước kỳ hoặc đăng ký sau kỳ không thu."),
    ("p", "5. Danh sách xe có thể nằm trên nhiều tờ. Nếu một biển số xuất hiện hai lần thì dòng ở tờ sau là dòng đính chính và thay hoàn toàn dòng ở tờ trước (kể cả mã căn, loại xe, ngày)."),
    ("h", "Điều 4. Tiền nước"),
    ("p", "1. Định mức: 4 m³/người đăng ký ở/tháng, không chia theo ngày."),
    ("p", "2. Đơn giá: 9.000 đ/m³ trong định mức; 15.500 đ/m³ cho phần vượt định mức. Căn trống không có định mức."),
    ("p", "3. Phí bảo vệ môi trường: cộng thêm 10% trên tiền nước tính theo khoản 2."),
    ("p", "4. Lượng nước = chỉ số cuối trừ chỉ số đầu, tính ra m³ và giữ nguyên phần lẻ. Một đồng hồ được ghi nhiều lần trong kỳ thì chỉ lấy lần ghi có ngày ghi muộn nhất. Căn thay đồng hồ trong kỳ (có hai số đồng hồ khác nhau) thì cộng lượng nước của hai đồng hồ."),
    ("h", "Điều 5. Làm tròn"),
    ("p", "Từng khoản (phí quản lý, phí gửi xe, tiền nước đã gồm phí bảo vệ môi trường) của mỗi căn được làm tròn đến nghìn đồng, phần lẻ từ 500 đồng trở lên làm tròn lên. Tổng phải thu là tổng của ba khoản đã làm tròn."),
])
pdf(fd / "thong_bao_14_2026.pdf", [
    ("c", "BAN QUẢN LÝ KHU CĂN HỘ LAM VIÊN"), ("t1", "THÔNG BÁO SỐ 14/2026"), ("c", "Ngày 20/10/2026 - Về điều chỉnh một số mức phí"), ("sp", 8),
    ("p", "Căn cứ nghị quyết hội nghị nhà chung cư ngày 17/10/2026, Ban quản lý thông báo điều chỉnh Quy định thu phí dịch vụ như sau:"),
    ("li", "1. Đơn giá phí quản lý tại khoản 1 Điều 2: tháp B là 12.500 đ/m²/tháng. Tháp A không thay đổi."),
    ("li", "2. Khoản 1 Điều 3: từ ô tô thứ hai của cùng một căn, mức phí là 1.800.000 đ/xe/tháng. Ô tô thứ nhất không thay đổi. Thứ tự xe tính theo ngày đăng ký."),
    ("li", "3. Mức phí xe máy cho xe thứ nhất và xe thứ hai tại khoản 2 Điều 3 là 130.000 đ/xe/tháng."),
    ("li", "4. Định mức nước tại khoản 1 Điều 4 là 5 m³/người đăng ký ở/tháng. Đơn giá nước không thay đổi."),
    ("p", "Mục 1, 2 và 4 áp dụng từ kỳ phí tháng 11/2026. Mục 3 áp dụng từ kỳ phí tháng 01/2027."),
    ("p", "Các nội dung khác của Quy định thu phí dịch vụ giữ nguyên hiệu lực."), ("sp", 14), ("r", "<b>TRƯỞNG BAN QUẢN LÝ</b><br/>(đã ký)<br/>Phan Quốc Thịnh")])
hc = ["Mã căn", "Chủ hộ", "Diện tích tim tường (m²)", "Diện tích thông thuỷ (m²)", "Ngày bàn giao", "Số người đăng ký ở"]
rc = lambda L: [[m + ("*" if can[m]["mau"] else ""), can[m]["ten"] if not can[m]["mau"] else "Công ty CP Đầu tư Lam Viên", can[m]["tim"], can[m]["tt"], can[m]["bg"], can[m]["ng"]] for m in L]
hx = ["Mã căn", "Loại xe", "Biển số / mã thẻ", "Ngày đăng ký", "Ngày huỷ"]
xlsx(fd / "so_lieu_ky_11_2026.xlsx", {
    "Tháp A": (["Danh sách căn hộ tháp A", "Số liệu đến 30/11/2026"], hc, rc(A), ["* Căn mẫu của chủ đầu tư."], [10, 26, 14, 14, 14, 12]),
    "Tháp B": (["Danh sách căn hộ tháp B", "Số liệu đến 30/11/2026"], hc, rc(B), ["* Căn mẫu của chủ đầu tư."], [10, 26, 14, 14, 14, 12]),
    "Xe - tờ 1": (["Danh sách xe gửi - tờ 1"], hx, to1, ["(tiếp theo ở tờ 2)"], [10, 14, 16, 14, 14]),
    "Xe - tờ 2": (["Danh sách xe gửi - tờ 2"], hx, to2, [], [10, 14, 16, 14, 14]),
    "Nước tháp A": (["Ghi chỉ số nước tháp A - kỳ 11/2026"], ["Mã căn", "Số đồng hồ", "Chỉ số đầu (m³)", "Chỉ số cuối (m³)", "Ngày ghi"], nuoc["A"], [], [10, 14, 14, 14, 14]),
    "Nước tháp B": (["Ghi chỉ số nước tháp B - kỳ 11/2026 (đồng hồ điện tử)"], ["Mã căn", "Số đồng hồ", "Chỉ số đầu (lít)", "Chỉ số cuối (lít)", "Ngày ghi"], nuoc["B"], [], [10, 14, 14, 14, 14]),
})
w(t / "instruction.md", """Ban quản lý khu căn hộ Lam Viên cần bảng phí dịch vụ kỳ tháng 11/2026. Tài liệu trong `/app/files/`:

- `quy_dinh_thu_phi.docx`: quy định thu phí; `thong_bao_14_2026.pdf`: thông báo điều chỉnh.
- `so_lieu_ky_11_2026.xlsx`: danh sách căn hộ hai tháp, danh sách xe gửi, chỉ số nước.

Lập tệp `/app/output/bang_phi.xlsx` có một sheet tên `Kỳ 11-2026`, dòng đầu là tiêu đề, các cột đúng thứ tự:
`Mã căn`, `Phí quản lý`, `Phí gửi xe`, `Tiền nước`, `Tổng`.

Mỗi căn thuộc diện thu phí một dòng (mã căn dạng `A-0301`), tiền ghi bằng số nguyên đồng, khoản không phát sinh ghi `0`. Không thêm dòng cộng. Không sửa tệp trong `/app/files/`.
""")
w(t / "task.toml", toml("h-1")); env_plain(t)
tests(t, {"sheet": "Kỳ 11-2026", "cot": ["Phí quản lý", "Phí gửi xe", "Tiền nước", "Tổng"], "bang": gold}, '''
wb = book("/app/output/bang_phi.xlsx")
head, rows = table(wb, gold["sheet"]) if wb else ([], None)
rows = rows or []
got = {}
for r in rows:
    got.setdefault(nz(r.get("Mã căn")).upper(), []).append(r)
for ma, v in gold["bang"].items():
    r = got.get(ma, [])
    ok = len(r) == 1 and all(eq(r[0].get(c), x) for c, x in zip(gold["cot"], v))
    g.check(ma, ok, required=True, note="" if ok else str(r)[:200])
thua = sorted(set(got) - set(gold["bang"]))
g.check("khong_dong_thua", bool(got) and not thua, weight=3, required=True, note=str(thua)[:200])
''')
head = ["Mã căn", "Phí quản lý", "Phí gửi xe", "Tiền nước", "Tổng"]
def save(k, b, why=None):
    out_xlsx(CHECK / "h-1" / k / "bang_phi.xlsx", {"Kỳ 11-2026": [head] + [[m] + v for m, v in b.items()]})
    if why: w(CHECK / "h-1" / k / "why.txt", why + "\n")
save("right", gold)
def one(m, alt):
    b = {k: list(v) for k, v in gold.items()}; assert alt[m] != b[m], m; b[m] = alt[m]; return b
save("wrong1", one("B-0603", solve(dinh=4)), "B-0603: tính nước theo định mức cũ 4 m³/người; thông báo 14/2026 mục 4 đã nâng lên 5 m³ từ kỳ 11/2026.")
save("wrong2", one("A-0404", solve(oto2=1250000)), "A-0404: ô tô thứ hai vẫn tính 1.250.000 đ; thông báo 14/2026 mục 2 quy định 1.800.000 đ từ xe thứ hai.")
b = {k: list(v) for k, v in gold.items()}; b["A-0602"][1] += 0
v = b["A-0602"]; d = 50000; v[1] += d; v[3] += d
save("wrong3", b, "A-0602: xe máy huỷ đúng ngày 15/11 bị thu đủ tháng; khoản 4 Điều 3 chỉ thu 50% khi huỷ đến hết ngày 15.")
if __name__ == "__main__":
    print(len(gold), "căn;", len(xe), "xe;", sum(v[3] for v in gold.values()))
