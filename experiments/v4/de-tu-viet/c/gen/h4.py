# h-4: biên bản kiểm tra bình chữa cháy quét ảnh
import io, math, random
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont
from common import *
R = random.Random(4404)
t = fresh("h-4"); fd = t / "environment" / "files"
W, H = 1240, 1754
INK, BLU, RED, GR = (25, 25, 30), (28, 52, 140), (196, 36, 40), (120, 120, 120)
fo = lambda n, s: ImageFont.truetype(F + n, s)
T, TB, TI = "times.ttf", "timesbd.ttf", "timesi.ttf"
HW = ["segoepr.ttf", "Inkfree.ttf", "segoesc.ttf"]
LOAI = ["Bột ABC", "CO2", "Nước / bọt"]; KIM = ["Vạch xanh", "Vạch đỏ", "Không có áp kế"]; VO = ["Tốt", "Gỉ nhẹ", "Gỉ nặng", "Móp méo"]; NC = ["Còn đủ", "Thiếu"]
# số, mã bình, ngày, loại, kg chất danh định, kg bình nạp đủ, cân, kim, vỏ, niêm, nạp (tháng, năm), thử thuỷ lực, tuỳ chọn
B = []
def add(so, ma, ngay, loai, dd, day_, can, kim, vo, nc, nap, tl, vt, **k):
    B.append(dict(so=f"BB-{so}", ma=ma, ngay=ngay, loai=loai, dd=dd, day=day_, can=can, kim=kim, vo=vo, nc=nc, nap=nap, tl=tl, vt=vt, **{**dict(ky=True, dd_ky=True, dau=True, huy=False, sua=None), **k}))
add(201, "B-014", (12, 11, 2026), 0, 8, 12.4, 12.3, 0, 0, 0, (3, 2026), (5, 2023), "Sảnh tầng 1, cửa A")
add(202, "B-015", (12, 11, 2026), 1, 5, 16.8, 16.3, 2, 0, 0, (4, 2026), (8, 2022), "Phòng điện tầng 1")
add(203, "B-016", (12, 11, 2026), 1, 3, 11.2, 11.0, 2, 1, 0, (2, 2024), (11, 2021), "Phòng máy chủ tầng 2", dd_ky=False)
add(205, "B-018", (13, 11, 2026), 0, 4, 6.7, 6.7, 0, 0, 0, (10, 2025), (10, 2023), "Hành lang tầng 2")
add(206, "B-019", (13, 11, 2026), 0, 8, 12.4, 12.4, 0, 1, 1, (11, 2025), (6, 2022), "Khu ẩm thực tầng 3", sua=("nc", 0, True))
add(207, "B-020", (13, 11, 2026), 1, 5, 16.9, 16.1, 2, 0, 0, (5, 2026), (3, 2024), "Trạm biến áp", sua=("can", 16.7, True))
add(208, "B-021", (13, 11, 2026), 0, 8, 12.5, 12.5, 0, 0, 0, (6, 2026), (7, 2023), "Kho tầng hầm B1", sua=("nap", (6, 2025), False))
add(209, "B-022", (16, 11, 2026), 2, 6, 9.8, 9.8, 0, 0, 0, (7, 2026), (9, 2024), "Nhà bếp tầng 3", ky=False)
add(210, "B-023", (12, 11, 2026), 0, 4, 6.8, 6.6, 1, 0, 0, (9, 2025), (4, 2023), "Bãi xe tầng hầm B2")
add(211, "B-024", (17, 11, 2026), 0, 8, 12.3, 12.2, 0, 2, 0, (1, 2026), (2, 2023), "Lối thoát hiểm số 4", huy=True)
add(212, "B-024", (16, 11, 2026), 0, 8, 12.3, 12.2, 0, 1, 0, (1, 2026), (2, 2023), "Lối thoát hiểm số 4")
add(213, "B-023", (19, 11, 2026), 0, 4, 6.8, 6.8, 0, 0, 0, (11, 2026), (4, 2023), "Bãi xe tầng hầm B2")
add(214, "B-014", (20, 11, 2026), 0, 8, 12.4, 12.1, 1, 0, 1, (3, 2026), (5, 2023), "Sảnh tầng 1, cửa A", dau=False)
add(215, "B-025", (20, 11, 2026), 1, 5, 17.0, 16.4, 2, 0, 1, (8, 2026), (10, 2021), "Phòng bơm tầng hầm B2")

vn = lambda x: f"{x:.1f}".replace(".", ",")
my = lambda p: f"{p[0]:02d}/{p[1]}"
def scrib(d, x, y, w_, h_, col, n=9, wd=3, seed=0):
    r = random.Random(seed); pts = []
    for i in range(n + 3): pts.append((x + w_ * i / (n + 2) + r.uniform(-w_ * .08, w_ * .08), y + r.uniform(0, h_)))
    P = []
    for a, b, c, e in zip(pts, pts[1:], pts[2:], pts[3:]):
        for i in range(14):
            q = i / 14; P.append(tuple(((-q ** 3 + 3 * q * q - 3 * q + 1) * a[k] + (3 * q ** 3 - 6 * q * q + 4) * b[k] + (-3 * q ** 3 + 3 * q * q + 3 * q + 1) * c[k] + q ** 3 * e[k]) / 6 for k in (0, 1)))
    d.line(P, fill=col, width=wd, joint="curve")
def tick(d, x, y, r, col=BLU):
    k = r.choice("vvx")
    j = lambda: r.uniform(-3, 3)
    if k == "v": d.line([(x + 3 + j(), y + 14 + j()), (x + 13 + j(), y + 27 + j()), (x + 36 + j(), y - 8 + j())], fill=col, width=5, joint="curve")
    else: d.line([(x + 1 + j(), y + 1 + j()), (x + 29 + j(), y + 29 + j())], fill=col, width=5); d.line([(x + 29 + j(), y + 1 + j()), (x + 1 + j(), y + 29 + j())], fill=col, width=5)
def dau(img, x, y, r):
    L = Image.new("RGBA", (300, 300), (0, 0, 0, 0)); d = ImageDraw.Draw(L); c = RED + (205,)
    d.ellipse((6, 6, 294, 294), outline=c, width=6); d.ellipse((24, 24, 276, 276), outline=c, width=2)
    for tx, yy, s in (("ĐỘI PCCC", 92, 34), ("CƠ SỞ", 134, 34), ("TTTM ĐẠI NAM", 182, 21)): d.text((150, yy), tx, font=fo(TB, s), fill=c, anchor="mt")
    d.text((150, 50), "★", font=fo("segoeui.ttf", 26), fill=c, anchor="mt") if False else None
    L = L.rotate(r.uniform(-18, 18), resample=Image.BICUBIC); img.paste(L, (x, y), L)
def ve(b, i):
    r = random.Random(900 + i); hf = HW[i % 3]; img = Image.new("RGB", (W, H), (252, 251, 247)); d = ImageDraw.Draw(img)
    hs = 40 if hf != "Inkfree.ttf" else 46
    hand = lambda x, y, s, col=BLU: d.text((x + r.randint(-4, 6), y - 14 + r.randint(-3, 3)), s, font=fo(hf, hs), fill=col)
    d.text((90, 80), "TRUNG TÂM THƯƠNG MẠI ĐẠI NAM", font=fo(TB, 27), fill=INK); d.text((90, 116), "Ban quản lý toà nhà", font=fo(T, 25), fill=INK)
    d.text((W - 90, 80), f"Số: {b['so']}", font=fo(TB, 30), fill=INK, anchor="ra")
    d.text((W // 2, 190), "BIÊN BẢN KIỂM TRA BÌNH CHỮA CHÁY", font=fo(TB, 40), fill=INK, anchor="mt")
    y = 290; lab = lambda s, yy: d.text((90, yy), s, font=fo(T, 30), fill=INK)
    def gach(x0, x1, yy): d.line((x0, yy + 38, x1, yy + 38), fill=GR, width=1)
    lab("1. Mã bình:", y); gach(300, 560, y); hand(320, y, b["ma"])
    d.text((640, y), "Ngày kiểm tra:", font=fo(T, 30), fill=INK); gach(840, 1150, y); hand(850, y, "%02d/%02d/%d" % b["ngay"])
    y += 78; lab("2. Vị trí đặt: " + b["vt"], y)
    def dong(ten, ds, chon, y, dx, key):
        lab(ten, y); x = 430
        for j, s in enumerate(ds):
            d.rectangle((x, y + 4, x + 30, y + 34), outline=INK, width=2); d.text((x + 42, y), s, font=fo(T, 29), fill=INK)
            if b["sua"] and b["sua"][0] == key and b["sua"][1] == j:
                tick(d, x, y + 4, r)
                for q in range(3): d.line([(x - 9 + (z % 2) * 48 + r.randint(-3, 3), y + 1 + z * 4 + q) for z in range(10)], fill=BLU, width=4, joint="curve")
            if j == chon:
                tick(d, x, y + 4, r)
                if b["sua"] and b["sua"][0] == key and b["sua"][2]: scrib(d, x + 56 + d.textlength(s, font=fo(T, 29)), y - 4, 100, 38, BLU, 7, 3, 55 + i)
            x += dx[j]
    y += 78; dong("3. Loại bình:", LOAI, b["loai"], y, [220, 180, 200], "loai")
    y += 78; lab(f"4. Khối lượng chất chữa cháy ghi trên nhãn: {b['dd']} kg", y)
    y += 66; lab(f"5. Khối lượng cả bình khi nạp đủ (ghi trên nhãn): {vn(b['day'])} kg", y)
    def so(ten, key, val, cu, y, x):
        lab(ten, y); gach(x, x + 520, y); x += 18
        if b["sua"] and b["sua"][0] == key:
            s = cu; hand(x, y, s); wd = d.textlength(s, font=fo(hf, hs)); d.line((x - 6, y + 16, x + wd + 12, y + 10), fill=BLU, width=5); d.line((x - 4, y + 25, x + wd + 10, y + 20), fill=BLU, width=4); x += wd + 45
        hand(x, y, val); x += d.textlength(val, font=fo(hf, hs)) + 40
        if b["sua"] and b["sua"][0] == key and b["sua"][2]: scrib(d, x, y - 8, 105, 40, BLU, 7, 3, 55 + i)
    s = b["sua"]
    y += 78; so("6. Khối lượng cân thực tế cả bình (kg):", "can", vn(b["can"]), vn(s[1]) if s and s[0] == "can" else "", y, 610)
    y += 78; dong("7. Kim áp kế:", KIM, b["kim"], y, [230, 220, 260], "kim")
    y += 78; dong("8. Vỏ bình:", VO, b["vo"], y, [150, 180, 190, 200], "vo")
    y += 78; dong("9. Niêm chì, chốt hãm:", NC, b["nc"], y, [210, 200], "nc")
    y += 78; so("10. Tháng nạp gần nhất:", "nap", my(b["nap"]), my(s[1]) if s and s[0] == "nap" else "", y, 430)
    y += 78; so("11. Tháng thử thuỷ lực gần nhất:", "tl", my(b["tl"]), "", y, 540)
    y += 100
    d.text((330, y), "NGƯỜI KIỂM TRA", font=fo(TB, 28), fill=INK, anchor="mt"); d.text((930, y), "ĐẠI DIỆN ĐƠN VỊ SỬ DỤNG", font=fo(TB, 28), fill=INK, anchor="mt")
    for x in (330, 930): d.text((x, y + 38), "(ký, ghi rõ họ tên)", font=fo(TI, 24), fill=INK, anchor="mt")
    if b["ky"]: scrib(d, 210, y + 100, 250, 85, BLU, 11, 4, 31)
    if b["dd_ky"]: scrib(d, 820, y + 95, 230, 80, INK, 10, 4, 47 + (i % 4))
    d.text((330, y + 215), "Trần Quốc Dũng", font=fo(T, 28), fill=INK, anchor="mt")
    if b["dd_ky"] or True: d.text((930, y + 215), ["Lê Thị Mai", "Phạm Văn Hoà", "Ngô Bích Liên", "Đỗ Anh Tuấn"][i % 4], font=fo(T, 28), fill=INK, anchor="mt")
    if b["dau"]: dau(img, 380 + r.randint(-20, 20), y + 20 + r.randint(-15, 15), r)
    if b["huy"]:
        L = Image.new("RGBA", (620, 230), (0, 0, 0, 0)); e = ImageDraw.Draw(L); e.rectangle((8, 8, 611, 221), outline=RED + (200,), width=9); e.text((310, 115), "ĐÃ HUỶ", font=fo("arialbd.ttf", 120), fill=RED + (200,), anchor="mm")
        L = L.rotate(17, expand=True, resample=Image.BICUBIC); img.paste(L, (330, 560), L)
    img = img.rotate(r.uniform(-1.1, 1.1), resample=Image.BICUBIC, fillcolor=(236, 235, 230))
    nz_ = Image.effect_noise((W, H), 16).convert("RGB"); img = ImageChops.add(img, nz_, 1, -128).filter(ImageFilter.GaussianBlur(0.6))
    return img
import pymupdf
order = [3, 9, 0, 6, 11, 1, 13, 5, 8, 2, 12, 7, 10, 4]
doc = pymupdf.open()
(C / "gen" / "_h4").mkdir(exist_ok=True)
for n, i in enumerate(order):
    im = ve(B[i], i); s = io.BytesIO(); im.save(s, "JPEG", quality=72); im.save(C / "gen" / "_h4" / f"p{n + 1:02d}.png")
    p = doc.new_page(width=595, height=842); p.insert_image(p.rect, stream=s.getvalue())
fd.mkdir(exist_ok=True); doc.save(fd / "bien_ban_quet_11_2026.pdf")

def solve(hop=lambda b: b["ky"] and b["dau"] and not (b["sua"] and not b["sua"][2]), cu=False, bien=lambda h, dd: h * 10 >= dd - 1e-9):
    out = {}
    for ma in sorted({b["ma"] for b in B}):
        L = [b for b in B if b["ma"] == ma and not b["huy"] and hop(b)]
        if not L: out[ma] = [None, None, "KIEM_TRA_LAI"]; continue
        b = max(L, key=lambda b: b["ngay"][::-1]); th = lambda p: (b["ngay"][2] - p[1]) * 12 + b["ngay"][1] - p[0]
        can = b["sua"][1] if cu and b["sua"] and b["sua"][0] == "can" else b["can"]; hao = round(b["day"] - can, 1)
        k = "THAY" if b["vo"] >= 2 or th(b["tl"]) > 60 else "NAP_LAI" if b["kim"] == 1 or (b["loai"] == 1 and bien(hao, b["dd"])) or (b["loai"] != 1 and th(b["nap"]) > 12) else "BO_SUNG" if b["nc"] == 1 else "DAT"
        out[ma] = [b["so"], can, k]
    return out
gold = solve()
pdf(fd / "quy_dinh_kiem_tra_binh.pdf", [
    ("c", "TRUNG TÂM THƯƠNG MẠI ĐẠI NAM - BAN QUẢN LÝ TOÀ NHÀ"), ("t1", "QUY ĐỊNH KẾT LUẬN KIỂM TRA BÌNH CHỮA CHÁY"),
    ("h", "1. Biên bản hợp lệ"),
    ("p", "Biên bản hợp lệ khi có đủ: chữ ký của người kiểm tra; dấu tròn đỏ của Đội PCCC cơ sở; và mọi chỗ gạch sửa đều có chữ ký nháy của người kiểm tra ngay cạnh giá trị mới. Thiếu một trong các điều kiện này thì biên bản không hợp lệ. Chữ ký của đại diện đơn vị sử dụng không bắt buộc."),
    ("p", "Biên bản đóng dấu ĐÃ HUỶ thì bỏ, coi như không có."),
    ("h", "2. Biên bản dùng để kết luận"),
    ("p", "Mỗi bình có một kết luận. Nếu một bình có nhiều biên bản hợp lệ thì dùng biên bản có ngày kiểm tra muộn nhất trong số đó. Giá trị bị gạch thì bỏ, dùng giá trị mới. Bình không có biên bản hợp lệ nào thì kết luận KIEM_TRA_LAI."),
    ("h", "3. Kết luận"), ("p", "Xét lần lượt, dừng ở trường hợp đúng đầu tiên:"),
    ("li", "a) <b>THAY</b>: vỏ bình gỉ nặng hoặc móp méo; hoặc đã thử thuỷ lực quá 60 tháng."),
    ("li", "b) <b>NAP_LAI</b>: kim áp kế ở vạch đỏ; hoặc bình CO2 có mức hao hụt từ 10% trở lên; hoặc bình bột, bình nước / bọt đã nạp quá 12 tháng. Bình CO2 không xét thời gian nạp."),
    ("li", "c) <b>BO_SUNG</b>: niêm chì, chốt hãm bị thiếu."), ("li", "d) <b>DAT</b>: các trường hợp còn lại."),
    ("h", "4. Cách tính"),
    ("p", "Mức hao hụt = (khối lượng cả bình khi nạp đủ - khối lượng cân thực tế) / khối lượng chất chữa cháy ghi trên nhãn."),
    ("p", "Số tháng tính bằng hiệu giữa tháng của ngày kiểm tra và tháng nạp hoặc tháng thử thuỷ lực, không xét ngày. Ví dụ từ 11/2025 đến 11/2026 là 12 tháng, chưa quá 12 tháng."),
])
w(t / "instruction.md", """Ban quản lý toà nhà Trung tâm Thương mại Đại Nam cần kết luận đợt kiểm tra bình chữa cháy tháng 11/2026.

- `/app/files/bien_ban_quet_11_2026.pdf`: các biên bản kiểm tra đã quét, mỗi trang một biên bản, thứ tự trang ngẫu nhiên.
- `/app/files/quy_dinh_kiem_tra_binh.pdf`: quy định kết luận.

Ghi `/app/output/ket_luan.json`, mỗi bình có biên bản trong tệp quét một phần tử:

```json
[{"ma_binh": "B-...", "bien_ban": "BB-..." | null, "can_thuc_te": <số kg> | null, "ket_luan": "THAY" | "NAP_LAI" | "BO_SUNG" | "DAT" | "KIEM_TRA_LAI"}, ...]
```

`bien_ban` là số biên bản được dùng để kết luận, `can_thuc_te` là khối lượng cân thực tế trên biên bản đó (ví dụ `12.5`). Bình có kết luận `KIEM_TRA_LAI` thì ghi `null` cho hai trường này. Không sửa tệp trong `/app/files/`.
""")
w(t / "task.toml", toml("h-4")); env_plain(t)
tests(t, {"bang": gold}, '''
o = jload("/app/output/ket_luan.json")
got = {}
for r in o if isinstance(o, list) else []:
    if isinstance(r, dict):
        got.setdefault(nz(r.get("ma_binh")).upper(), []).append(r)
for ma, (bb, can, kl) in gold["bang"].items():
    r = got.get(ma, [])
    ok = len(r) == 1 and nz(r[0].get("ket_luan")).upper() == kl
    if ok:
        ok = (r[0].get("bien_ban") is None and r[0].get("can_thuc_te") is None) if bb is None else nz(r[0].get("bien_ban")).upper() == bb and eq(r[0].get("can_thuc_te"), can)
    g.check(ma, ok, required=True, note="" if ok else str(r)[:200])
thua = sorted(set(got) - set(gold["bang"]))
g.check("khong_binh_thua", bool(got) and not thua, required=True, note=str(thua)[:200])
''')
def save(k, b, why=None):
    jd(CHECK / "h-4" / k / "ket_luan.json", [{"ma_binh": m, "bien_ban": v[0], "can_thuc_te": v[1], "ket_luan": v[2]} for m, v in b.items()])
    if why: w(CHECK / "h-4" / k / "why.txt", why + "\n")
save("right", gold)
b = dict(gold); b["B-014"] = ["BB-214", 12.1, "NAP_LAI"]
save("wrong1", b, "B-014: dùng BB-214 (ngày muộn hơn) dù biên bản này không có dấu Đội PCCC cơ sở; phải dùng BB-201.")
b = dict(gold); b["B-020"] = solve(cu=True)["B-020"]; assert b != gold
save("wrong2", b, "B-020: dùng giá trị cân đã bị gạch 16,7 thay vì giá trị sửa có ký nháy 16,1; hao hụt 16% nên phải nạp lại.")
b = dict(gold); b["B-021"] = ["BB-208", 12.5, "DAT"]
save("wrong3", b, "B-021: chỗ sửa tháng nạp ở BB-208 không có ký nháy nên biên bản không hợp lệ, phải KIEM_TRA_LAI.")
if __name__ == "__main__":
    for m, v in gold.items(): print(m, v)
