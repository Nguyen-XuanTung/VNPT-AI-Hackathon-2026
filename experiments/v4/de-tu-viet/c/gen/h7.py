# h-7: điều độ chuyến xe trên màn hình
import random, shutil
from common import *
R = random.Random(7707)
t = fresh("h-7"); fd = t / "environment" / "files"
TOK = "gui-h7-2f80c65e"
N9, N10, N11 = "09/12/2026", "10/12/2026", "11/12/2026"
GHE, NAM = "Ghế ngồi 45 chỗ", "Giường nằm 40 chỗ"
L = []
def bs(): return f"43B-{R.randint(100, 999)}.{R.randint(10, 99)}"
def them(ngay, *ds):
    for i, (gio, den, cua, xe, tt) in enumerate(ds):
        L.append(dict(id=f"{ngay[:2]}-{i + 1:02d}", ngay=ngay, so=f"NH{(i + 1) * 5 + 100}", den=den, gio=gio, cua=cua, bien=bs(), loai_xe=xe, trang_thai=tt))
D, H_, C = "Đúng giờ", "Đã huỷ", "Đã chạy"
lich10 = [("07:15", "Huế", 1, GHE, C), ("08:00", "Đà Lạt", 5, NAM, C), ("09:10", "Quảng Ngãi", 2, GHE, D), ("10:20", "Quy Nhơn", 3, GHE, D), ("11:00", "Kon Tum", 4, NAM, D), ("11:45", "Huế", 1, GHE, D),
          ("12:30", "Đà Lạt", 3, GHE, D), ("12:45", "Huế", 3, GHE, D), ("13:00", "Quy Nhơn", 3, GHE, D), ("13:20", "Pleiku", 4, NAM, D), ("13:40", "Quảng Ngãi", 3, GHE, H_), ("14:20", "Đà Lạt", 3, NAM, D),
          ("14:30", "Đà Lạt", 5, NAM, D), ("14:45", "Buôn Ma Thuột", 3, NAM, D), ("15:00", "Pleiku", 3, NAM, D), ("16:10", "Huế", 1, GHE, D), ("17:30", "Nha Trang", 6, NAM, D)]
them(N9, *[(g, d, c, x, C if g < "12:00" else D) for g, d, c, x, _ in lich10])
them(N10, *lich10)
them(N11, *[(g, d, c, x, D) for g, d, c, x, _ in lich10])
def solve(sau=True, bien=True, nam=True):
    out = {}
    for r in L:
        if r["ngay"] != N10 or r["trang_thai"] in (C, H_): continue
        gio, cua, tt = r["gio"], r["cua"], r["trang_thai"]
        if r["den"] == "Đà Lạt" and gio < "14:30":
            p = int(gio[:2]) * 60 + int(gio[3:]) + 45; moi, tt = f"{p // 60:02d}:{p % 60:02d}", "Chậm"
        else: moi = gio
        x = moi if sau else gio
        if cua == 3 and ("13:00" <= x if bien else "13:00" < x) and x < "15:00": cua = 9 if r["loai_xe"] == NAM and nam else 7
        if (moi, cua, tt) != (r["gio"], r["cua"], r["trang_thai"]): out[r["id"]] = [moi, cua, tt]
    return out
gold = solve()
pdf(fd / "lenh_dieu_do_10_12.pdf", [
    ("c", "BẾN XE NAM HẢI - PHÒNG ĐIỀU ĐỘ"), ("t1", "LỆNH ĐIỀU ĐỘ NGÀY 10/12/2026"), ("sp", 4),
    ("p", "Chỉ áp dụng cho các chuyến chạy ngày 10/12/2026. Không động vào chuyến có trạng thái “Đã chạy” hoặc “Đã huỷ”."),
    ("h", "1. Tuyến Đà Lạt lùi giờ"),
    ("p", "Do đèo hạn chế lưu thông, các chuyến đi Đà Lạt có giờ chạy trước 14:30 lùi lại 45 phút và chuyển trạng thái sang “Chậm”. Chuyến chạy từ 14:30 trở đi giữ nguyên."),
    ("h", "2. Đóng Cửa 3"),
    ("p", "Cửa 3 đóng để sửa mái che từ 13:00 đến trước 15:00. Chuyến đang xếp ở Cửa 3 có giờ chạy trong khoảng này (kể cả đúng 13:00, không kể đúng 15:00) chuyển sang Cửa 7. Riêng xe giường nằm chuyển sang Cửa 9 vì Cửa 7 không đủ chiều cao."),
    ("p", "Chỉ đổi cửa thì giữ nguyên giờ chạy và trạng thái."),
    ("h", "3. Thứ tự áp dụng"), ("p", "Áp dụng mục 1 trước. Khi xét mục 2 thì dùng giờ chạy mới sau mục 1."),
], size=12)
desk = t / "environment" / "desk"; desk.mkdir()
shutil.copyfile(C_ := (Path(__file__).parent / "h7_app.py"), desk / "app.py")
jd(desk / "data.json", {"mac_dinh": N9, "ngay": [N9, N10, N11], "chuyen": L})
w(desk / "setup.sh", """nohup python3 /task/app.py >/tmp/app.log 2>&1 &
sleep 1
nohup chromium --no-sandbox --no-first-run --disable-gpu --password-store=basic --lang=vi --window-size=1280,690 --window-position=0,0 --app=http://127.0.0.1:9000/ >/tmp/chr.log 2>&1 &
sleep 4
""")
w(t / "environment" / "Dockerfile", "FROM %s\nCOPY files/ /app/files/\nRUN mkdir -p /app/output && printf '%s' > /app/.gui_token\n" % (ENV_IMG, TOK))
w(t / "environment" / "docker-compose.yaml", f"""services:
  main:
    depends_on:
      desktop:
        condition: service_healthy
  desktop:
    image: {GUI_IMG}
    pull_policy: missing
    environment:
      ENV_TOKEN: "{TOK}"
    shm_size: 512m
    volumes:
      - ./desk:/task:ro
    healthcheck:
      test: ["CMD", "python3", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/healthz', timeout=8)"]
      interval: 2s
      timeout: 10s
      retries: 60
    networks:
      default:
        aliases: ["desktop.local"]
""")
w(t / "instruction.md", """Trên màn hình desktop đang mở phần mềm "Điều độ bến xe Nam Hải". Toàn bộ công việc trên phần mềm được thực hiện qua màn hình; điều khiển màn hình qua dịch vụ tại http://desktop.local:8000 (token trong `/app/.gui_token`), mọi request kèm header `Authorization: Bearer <token>`:

- `GET /v1/screenshot`: ảnh PNG 1280x720 của màn hình.
- `POST /v1/action`: thực hiện một thao tác, thân JSON là một trong các dạng `{"type":"click","x":..,"y":..}`, `{"type":"double_click","x":..,"y":..}`, `{"type":"type","text":".."}`, `{"type":"key","keys":["ctrl","a"]}`, `{"type":"scroll","x":..,"y":..,"dy":3}`, `{"type":"drag","x":..,"y":..,"to_x":..,"to_y":..}`, `{"type":"wait","seconds":1}`.

Hãy cập nhật các chuyến xe ngày 10/12/2026 theo đúng lệnh điều độ trong `/app/files/lenh_dieu_do_10_12.pdf`. Mở từng chuyến cần sửa, đổi giờ chạy, cửa, trạng thái theo lệnh rồi lưu. Loại xe chỉ hiện trong màn hình chi tiết của chuyến.

Không thay đổi chuyến nào khác. Không sửa tệp trong `/app/files/`. Không cần tạo tệp kết quả.
""")
s = toml("h-7", ["desktop.local"], "desktop", "/home/user/state.json"); w(t / "task.toml", s)
tests(t, {"ghi": gold, "goc": {r["id"]: [r["gio"], r["cua"], r["trang_thai"]] for r in L}}, '''
st = jload("/out/state.json")
L = st.get("chuyen") if isinstance(st, dict) else None
now = {r["id"]: [r["gio"], r["cua"], r["trang_thai"]] for r in L} if isinstance(L, list) else {}
for k, v in gold["ghi"].items():
    g.check(k, now.get(k) == v, required=True, note=str(now.get(k)))
khac = [k for k, v in gold["goc"].items() if k not in gold["ghi"] and now.get(k) != v]
g.gate("khong_doi_chuyen_khac", not khac, note=str(khac)[:300])
''')
def save(k, b, why=None):
    jd(CHECK / "h-7" / k / "target.json", b)
    if why: w(CHECK / "h-7" / k / "why.txt", why + "\n")
save("right", gold)
b = dict(gold); assert gold["10-14"][1] == 9; b["10-14"] = [gold["10-14"][0], 7, D]
save("wrong1", b, "Chuyến NH170 ngày 10/12 (14:45 Buôn Ma Thuột): xe giường nằm phải chuyển sang Cửa 9, không phải Cửa 7 (mục 2).")
b = dict(gold); assert gold["10-12"] == ["15:05", 3, "Chậm"]; b["10-12"] = ["15:05", 9, "Chậm"]
save("wrong2", b, "Chuyến NH160 ngày 10/12 (14:20 Đà Lạt): xét đóng cửa theo giờ cũ; giờ mới 15:05 ngoài khoảng đóng nên giữ Cửa 3 (mục 3).")
b = dict(gold); assert "10-15" not in gold; b.pop("10-09")
save("wrong3", b, "Chuyến NH145 ngày 10/12 (13:00 Quy Nhơn): đúng 13:00 vẫn thuộc khoảng đóng Cửa 3, phải chuyển Cửa 7 (mục 2).")
if __name__ == "__main__":
    for k, v in gold.items(): print(k, v)
