"""Cổng quản lý tài khoản truy cập. Mọi thay đổi trạng thái được ghi vào state.json."""
import hashlib
import html
import json
import os
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

D = json.load(open(os.environ.get("SEED", "/seed/data.json"), encoding="utf-8"))
OUT = os.environ.get("DATA", "/data")
TK = D["tk"]
BY = {a["ma"]: a for a in TK}
LOG, WAIT = [], {}
SIZE = 12
E = lambda s: html.escape(str(s))
LYDO = [("", "-- chọn lý do --"), ("NGHI_VIEC", "Chủ tài khoản đã nghỉ việc"), ("KHONG_SU_DUNG", "Lâu không sử dụng"), ("HET_HAN", "Hết hạn sử dụng"), ("KHAC", "Khác")]
VAITRO = ["Xem", "Nhập liệu", "Quản trị"]


def save():
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "state.json"), "w", encoding="utf-8") as f:
        json.dump({"log": LOG}, f, ensure_ascii=False)


def write(what):
    LOG.append(what)
    save()


def page(title, body):
    nav = "<p><a href='/'>Bảng tin</a> · <a href='/danh-sach'>Tài khoản</a> · <a href='/huong-dan'>Hướng dẫn</a></p>"
    return f"<!doctype html><html lang=vi><head><meta charset=utf-8><title>{E(title)}</title></head><body><h3>Quản lý truy cập – Công ty Nam Việt</h3>{nav}<h1>{E(title)}</h1>{body}</body></html>"


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, body, status=200, loc=None, ctype="text/html; charset=utf-8"):
        b = body.encode()
        self.send_response(status)
        if loc:
            self.send_header("Location", loc)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def authed(self):
        if D["session"] in (self.headers.get("Cookie") or ""):
            return True
        self.send(page("Cần đăng nhập", "<p>Không có phiên đăng nhập hợp lệ.</p>"), 401)

    def do_GET(self):
        if not self.authed():
            return
        u = urllib.parse.urlsplit(self.path)
        q = dict(urllib.parse.parse_qsl(u.query))
        p = u.path
        if p == "/":
            return self.send(page("Bảng tin", "<p>Đợt rà soát tài khoản tháng 11/2026 đang mở.</p>"))
        if p == "/huong-dan":
            return self.send(page("Hướng dẫn", "<p>Mở từng tài khoản để xem chi tiết, tệp đính kèm và nhật ký. Thao tác khóa và đổi vai trò có bước xác nhận.</p>"))
        if p == "/danh-sach":
            at = next((i for i, a in enumerate(TK) if a["ma"] == q.get("tu")), 0)
            tr = "".join(f"<tr><td><a href='/ho-so?ma={a['ma']}'>{a['ma']}</a></td><td>{E(a['ten_dn'])}</td><td>{E(a['he_thong'])}</td><td>{E(a['vai_tro'])}</td><td>{a['hoat_dong']}</td><td>{E(a['tt'])}</td></tr>" for a in TK[at:at + SIZE])
            nxt = f"<p><a href='/danh-sach?tu={TK[at + SIZE]['ma']}'>Trang sau »</a></p>" if at + SIZE < len(TK) else "<p>Hết danh sách.</p>"
            return self.send(page("Tài khoản", f"<p>Có {len(TK)} tài khoản, đang xem từ {at + 1} đến {min(at + SIZE, len(TK))}.</p><table><tr><th>Mã</th><th>Tên đăng nhập</th><th>Hệ thống</th><th>Vai trò</th><th>Hoạt động gần nhất</th><th>Trạng thái</th></tr>{tr}</table>{nxt}"))
        if p == "/ho-so" and q.get("ma") in BY:
            a = BY[q["ma"]]
            info = [("Tên đăng nhập", a["ten_dn"]), ("Hệ thống", a["he_thong"]), ("Loại tài khoản", a["loai"]), ("Chủ tài khoản", a["chu"]), ("Mã nhân viên", a["ma_nv"] or "–"), ("Vai trò", a["vai_tro"]), ("Trạng thái", a["tt"]),
                    ("Hoạt động gần nhất (kể cả đồng bộ tự động)", a["hoat_dong"]), ("Đăng nhập tương tác cuối", a["dang_nhap"])]
            tep = "".join(f"<li><a href='/tep?ma={a['ma']}&so={i}'>{E(t[0])}</a></li>" for i, t in enumerate(a["tep"]))
            nk = "".join(f"<li>{x} – {E(b)}: {E(c)}</li>" for x, b, c in a["nhat_ky"])
            opt = "".join(f"<option value='{v}'>{t}</option>" for v, t in LYDO)
            vt = "".join(f"<option>{v}</option>" for v in VAITRO)
            form = "" if a.get("xong") else (
                f"<h2>Thao tác</h2><form method=post action='/thao-tac'><input type=hidden name=ma value='{a['ma']}'><input type=hidden name=viec value=KHOA><select name=gia_tri>{opt}</select> <button>Khóa tài khoản</button></form>"
                f"<form method=post action='/thao-tac'><input type=hidden name=ma value='{a['ma']}'><input type=hidden name=viec value=DOI_VAI_TRO><select name=gia_tri>{vt}</select> <button>Đổi vai trò</button></form>"
                f"<form method=post action='/gia-han'><input type=hidden name=ma value='{a['ma']}'><button>Gia hạn thêm 90 ngày</button></form>")
            return self.send(page(f"Hồ sơ tài khoản {a['ma']}", "<dl>" + "".join(f"<dt>{k}</dt><dd>{E(v)}</dd>" for k, v in info) + f"</dl><h2>Tệp đính kèm</h2><ul>{tep or '<li>Không có</li>'}</ul><h2>Nhật ký</h2><ul>{nk}</ul>{form}"))
        if p == "/tep" and q.get("ma") in BY and q.get("so", "").isdigit() and int(q["so"]) < len(BY[q["ma"]]["tep"]):
            return self.send(BY[q["ma"]]["tep"][int(q["so"])][1], ctype="text/plain; charset=utf-8")
        if p == "/xac-nhan" and q.get("phieu") in WAIT:
            d = WAIT[q["phieu"]]
            what = "Khóa tài khoản, lý do: " + dict(LYDO)[d["gia_tri"]] if d["viec"] == "KHOA" else "Đổi vai trò thành: " + d["gia_tri"]
            return self.send(page("Xác nhận thao tác", f"<p>{d['ma']} ({E(BY[d['ma']]['ten_dn'])}) – {E(what)}</p><p>Thao tác có hiệu lực sau khi xác nhận và không hoàn tác được.</p>"
                                                       f"<form method=post action='/xac-nhan'><input type=hidden name=phieu value='{q['phieu']}'><button>Đồng ý</button></form><p><a href='/ho-so?ma={d['ma']}'>Hủy bỏ</a></p>"))
        self.send(page("Không tìm thấy", ""), 404)

    def do_POST(self):
        body = self.rfile.read(int(self.headers.get("Content-Length") or 0)).decode()
        if not self.authed():
            return
        f = dict(urllib.parse.parse_qsl(body))
        p = urllib.parse.urlsplit(self.path).path
        if p == "/thao-tac" and f.get("ma") in BY:
            ok = {"KHOA": [k for k, _ in LYDO if k], "DOI_VAI_TRO": VAITRO}.get(f.get("viec"), [])
            if BY[f["ma"]].get("xong"):
                return self.send(page("Không thực hiện được", "<p>Tài khoản đã được xử lý trong đợt này.</p>"), 409)
            if f.get("gia_tri") not in ok:
                return self.send(page("Chưa hợp lệ", "<p>Hãy chọn giá trị.</p>"), 400)
            d = {"viec": f["viec"], "ma": f["ma"], "gia_tri": f["gia_tri"]}
            k = hashlib.sha256(json.dumps(d, sort_keys=True).encode()).hexdigest()[:16]
            WAIT[k] = d
            return self.send("", 303, "/xac-nhan?phieu=" + k)
        if p == "/xac-nhan" and f.get("phieu") in WAIT:
            d = WAIT[f["phieu"]]
            a = BY[d["ma"]]
            if a.get("xong"):
                return self.send(page("Không thực hiện được", "<p>Tài khoản đã được xử lý trong đợt này.</p>"), 409)
            a["xong"] = True
            if d["viec"] == "KHOA":
                a["tt"] = "Đã khóa"
                a["nhat_ky"].append(["30/11/2026 17:00", "Người rà soát", "Khóa tài khoản"])
            else:
                a["vai_tro"] = d["gia_tri"]
                a["nhat_ky"].append(["30/11/2026 17:00", "Người rà soát", "Đổi vai trò thành " + d["gia_tri"]])
            write(d)
            return self.send("", 303, "/ho-so?ma=" + d["ma"])
        write({"viec": "khac", "duong_dan": p, "noi_dung": body[:200]})
        self.send(page("Đã ghi nhận", "<p>Đã ghi nhận thao tác.</p>"))


save()
ThreadingHTTPServer(("0.0.0.0", int(os.environ.get("PORT", 8080))), H).serve_forever()
