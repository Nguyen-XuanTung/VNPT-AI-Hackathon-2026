"""Cổng quản lý lô thuốc: danh sách lô, chi tiết, lập phiếu thu hồi. Trạng thái ghi ra /data/state.json."""
import html, json, os, threading, urllib.parse as U
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
S = json.load(open("/seed/data.json", encoding="utf-8"))
LO = {r["id"]: r for r in S["lo"]}
PH = S["phieu"]
LOG, LOCK, OUT = [], threading.Lock(), "/data/state.json"
HT = {"TRA_NCC": "Trả nhà cung cấp", "HUY": "Tiêu huỷ", "BIET_TRU": "Biệt trữ"}
E = lambda x: html.escape(str(x), quote=True)


def save():
    os.makedirs("/data", exist_ok=True)
    with open(OUT + ".tmp", "w", encoding="utf-8") as f:
        json.dump({"log": LOG}, f, ensure_ascii=False)
    os.replace(OUT + ".tmp", OUT)


def page(title, body):
    return f"""<!doctype html><html lang="vi"><head><meta charset="utf-8"><title>{E(title)}</title><style>
body{{font:15px sans-serif;margin:0;color:#222}}nav{{background:#20603d;color:#fff;padding:10px 20px}}nav a{{color:#fff;margin-right:18px}}main{{padding:16px 20px;max-width:1100px}}
table{{border-collapse:collapse;width:100%}}td,th{{border:1px solid #bbb;padding:5px 8px;text-align:left}}th{{background:#edf5ef}}.tb{{padding:8px;background:#fff6d8;border:1px solid #e0c96a}}</style></head><body>
<nav><b>Quản lý lô thuốc - Nhà thuốc Minh Tâm</b> &nbsp; <a href="/lo">Lô thuốc</a><a href="/phieu">Phiếu thu hồi</a><a href="/cua-hang">Cửa hàng</a></nav><main><h2>{E(title)}</h2>{body}</main></body></html>"""


def bang(h, rows):
    return "<table><tr>" + "".join(f"<th>{E(x)}</th>" for x in h) + "</tr>" + "".join("<tr>" + "".join(f"<td>{x}</td>" for x in r) + "</tr>" for r in rows) + "</table>"


def ds(q):
    k = q.get("tim", [""])[0].strip().lower()
    L = [r for r in S["lo"] if not k or k in r["thuoc"].lower() or k in r["cua_hang"].lower() or k in r["so_lo_ds"].lower()]
    n = max(1, (len(L) + 11) // 12)
    try:
        t = min(n, max(1, int(q.get("trang", ["1"])[0])))
    except ValueError:
        t = 1
    b = f"<form method='get' action='/lo'>Tìm thuốc, cửa hàng, số lô: <input name='tim' value='{E(k)}'> <button>Tìm</button></form><p>Có {len(L)} lô, trang {t}/{n}.</p>"
    b += bang(["Mã", "Thuốc", "Số lô (lúc nhập)", "Cửa hàng", "Tồn (hộp)", "Thao tác"], [[r["id"], E(r["thuoc"]), E(r["so_lo_ds"]), E(r["cua_hang"]), r["hop"] + (1 if r["le"] else 0), f"<a href='/lo/{r['id']}'>Xem</a>"] for r in L[(t - 1) * 12:t * 12]])
    b += "<p>" + " ".join(f"<a href='/lo?{U.urlencode({'tim': k, 'trang': i})}'>{i}</a>" if i != t else f"<b>{i}</b>" for i in range(1, n + 1)) + "</p>"
    return page("Danh sách lô thuốc", b)


def ct(r, tb=""):
    b = (f"<p class='tb'>{E(tb)}</p>" if tb else "") + bang(["Mục", "Giá trị"], [[E(a), E(v)] for a, v in [
        ("Mã", r["id"]), ("Thuốc", r["thuoc"]), ("Số đăng ký", r["sdk"]), ("Số lô trên bao bì (kiểm kê 02/12/2026)", r["so_lo"]), ("Ngày sản xuất", r["nsx"]), ("Hạn dùng", r["hd"]), ("Cửa hàng", r["cua_hang"]),
        ("Quy cách", r["quy_cach"]), ("Tồn hộp nguyên", f"{r['hop']} hộp"), ("Tồn lẻ từ hộp đã mở", f"{r['le']} viên")]])
    P = [p for p in PH if p["lo"] == r["id"]]
    b += "<h3>Phiếu thu hồi của lô</h3>" + (bang(["Phiếu", "Thông báo", "Hình thức", "Số lượng (viên)", "Trạng thái", ""], [[p["so"], p["thong_bao"], E(HT[p["hinh_thuc"]]), p["so_luong"], E(p["trang_thai"]), f"<a href='/phieu/{p['so']}/huy'>Huỷ phiếu</a>" if p["trang_thai"] == "Hiệu lực" else ""] for p in P]) if P else "<p>(chưa có)</p>")
    b += f"""<h3>Lập phiếu thu hồi</h3><form method="post" action="/lo/{r['id']}/phieu"><input type="hidden" name="xac_thuc" value="{r['khoa']}">
<p>Số thông báo: <input name="thong_bao" placeholder="TB-..." size="10"> Hình thức: <select name="hinh_thuc"><option value=""></option>{''.join(f"<option value='{k}'>{k}</option>" for k in HT)}</select>
Số lượng (viên): <input name="so_luong" size="8"> <button>Lập phiếu</button></p></form><p><a href="/lo/{r['id']}/xuat-het">Xuất hết tồn của lô</a> | <a href="/lo">Về danh sách</a></p>"""
    return page("Lô " + r["id"], b)


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def tra(self, code, s, loc=None):
        b = s.encode("utf-8")
        self.send_response(code)
        if loc:
            self.send_header("Location", loc)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def vao(self):
        ck = dict(x.strip().split("=", 1) for x in self.headers.get("Cookie", "").split(";") if "=" in x)
        if ck.get("sid") == S["sid"]:
            return True
        self.tra(401, page("Chưa đăng nhập", "<p>Thiếu hoặc sai cookie phiên.</p>"))

    def do_GET(self):
        u = U.urlsplit(self.path)
        p = [x for x in u.path.split("/") if x]
        if not self.vao():
            return
        with LOCK:
            if not p:
                return self.tra(302, "", "/lo")
            if p == ["lo"]:
                return self.tra(200, ds(U.parse_qs(u.query)))
            if p == ["phieu"]:
                return self.tra(200, page("Phiếu thu hồi", bang(["Phiếu", "Lô", "Thông báo", "Hình thức", "Số lượng (viên)", "Ngày lập", "Trạng thái"], [[x["so"], f"<a href='/lo/{x['lo']}'>{x['lo']}</a>", x["thong_bao"], E(HT[x["hinh_thuc"]]), x["so_luong"], x["ngay"], E(x["trang_thai"])] for x in PH])))
            if p == ["cua-hang"]:
                return self.tra(200, page("Cửa hàng", bang(["Cửa hàng", "Tình trạng"], [[E(a), E(b)] for a, b in S["cua_hang"]])))
            if p[0] == "lo" and len(p) in (2, 3) and p[1] in LO:
                r = LO[p[1]]
                if len(p) == 2:
                    return self.tra(200, ct(r))
                if p[2] == "xuat-het":
                    LOG.append({"viec": "xuat_het", "lo": r["id"]})
                    r["hop"] = r["le"] = 0
                    save()
                    return self.tra(200, ct(r, "Đã xuất hết tồn của lô."))
            if p[0] == "phieu" and len(p) == 3 and p[2] == "huy":
                for x in PH:
                    if x["so"] == p[1] and x["trang_thai"] == "Hiệu lực":
                        x["trang_thai"] = "Đã huỷ"
                        LOG.append({"viec": "huy_phieu", "phieu": x["so"], "lo": x["lo"], "thong_bao": x["thong_bao"], "hinh_thuc": x["hinh_thuc"], "so_luong": x["so_luong"]})
                        save()
                        return self.tra(200, ct(LO[x["lo"]], f"Đã huỷ phiếu {x['so']}."))
        self.tra(404, page("Không tìm thấy", "<p>Không có trang này.</p>"))

    def do_POST(self):
        n = min(int(self.headers.get("Content-Length") or 0), 65536)
        f = {k: v[0].strip() for k, v in U.parse_qs(self.rfile.read(n).decode("utf-8", "replace"), keep_blank_values=True).items()}
        if not self.vao():
            return
        p = [x for x in U.urlsplit(self.path).path.split("/") if x]
        with LOCK:
            if len(p) == 3 and p[0] == "lo" and p[1] in LO and p[2] == "phieu":
                r = LO[p[1]]
                sl = f.get("so_luong", "").replace(".", "")
                loi = "Sai mã xác thực, tải lại trang chi tiết." if f.get("xac_thuc") != r["khoa"] else "Số thông báo phải có dạng TB-<số>." if not (f.get("thong_bao", "").startswith("TB-") and f["thong_bao"][3:].isdigit()) else \
                    "Chưa chọn hình thức." if f.get("hinh_thuc") not in HT else "Số lượng phải là số nguyên dương." if not sl.isdigit() or int(sl) < 1 else ""
                if loi:
                    return self.tra(400, ct(r, "Chưa lập phiếu: " + loi))
                x = {"so": f"P{len(PH) + 401}", "lo": r["id"], "thong_bao": f["thong_bao"], "hinh_thuc": f["hinh_thuc"], "so_luong": int(sl), "ngay": "03/12/2026", "trang_thai": "Hiệu lực"}
                PH.append(x)
                LOG.append({"viec": "lap_phieu", "phieu": x["so"], "lo": r["id"], "thong_bao": x["thong_bao"], "hinh_thuc": x["hinh_thuc"], "so_luong": x["so_luong"]})
                save()
                return self.tra(200, ct(r, f"Đã lập phiếu {x['so']}."))
        self.tra(404, page("Không tìm thấy", "<p>Không có trang này.</p>"))


save()
ThreadingHTTPServer(("0.0.0.0", 8080), H).serve_forever()
