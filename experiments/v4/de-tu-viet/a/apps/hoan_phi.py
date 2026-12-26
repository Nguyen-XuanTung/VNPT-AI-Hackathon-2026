"""Cổng hoàn học phí. Mọi thay đổi trạng thái được ghi vào state.json."""
import hashlib
import html
import json
import os
import re
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

D = json.load(open(os.environ.get("SEED", "/seed/data.json"), encoding="utf-8"))
OUT = os.environ.get("DATA", "/data")
YC = D["yc"]
BY = {r["ma"]: r for r in YC}
TB = D["thong_bao"]
LOG, DRAFT = [], {}
PAGE = 10
E = lambda s: html.escape(str(s))
VND = lambda n: f"{n:,}".replace(",", ".")
LYDO = [("", "-- chọn lý do --"), ("QUA_SO_BUOI", "Đã học quá số buổi được hoàn"), ("THIEU_GIAY_TO", "Thiếu giấy tờ"), ("KHAC", "Lý do khác")]


def save():
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "state.json"), "w", encoding="utf-8") as f:
        json.dump({"log": LOG}, f, ensure_ascii=False)


def write(what):
    LOG.append(what)
    save()


def page(title, body):
    nav = "<nav><a href='/'>Trang chủ</a> | <a href='/yeu-cau'>Yêu cầu hoàn phí</a> | <a href='/thong-bao'>Thông báo</a> | <a href='/lien-he'>Liên hệ</a></nav>"
    return f"<!doctype html><html lang=vi><head><meta charset=utf-8><title>{E(title)}</title></head><body><header><b>Trung tâm Ngoại ngữ Hoa Sen – Phòng Học vụ</b>{nav}</header><main><h1>{E(title)}</h1>{body}</main></body></html>"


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
        self.send(page("Chưa đăng nhập", "<p>Phiên làm việc không hợp lệ hoặc đã hết hạn.</p>"), 401)

    def miss(self):
        self.send(page("Không tìm thấy", "<p>Trang không tồn tại.</p>"), 404)

    def do_GET(self):
        if not self.authed():
            return
        u = urllib.parse.urlsplit(self.path)
        q = dict(urllib.parse.parse_qsl(u.query))
        parts = [x for x in u.path.split("/") if x]
        if not parts:
            return self.send(page("Trang chủ", "<p>Chào mừng cán bộ học vụ. Chọn một mục ở thanh trên.</p>"))
        if parts == ["yeu-cau"]:
            last = -(-len(YC) // PAGE)
            n = int(q["trang"]) if q.get("trang", "").isdigit() and 1 <= int(q["trang"]) <= last else 1
            tr = "".join(f"<tr><td><a href='/yeu-cau/{r['ma']}'>{r['ma']}</a></td><td>{E(r['ten'])}</td><td>{E(r['lop'])}</td><td>{r['nop']}</td><td>{E(r['tt'])}</td></tr>" for r in YC[(n - 1) * PAGE:n * PAGE])
            links = " ".join(f"<b>{i}</b>" if i == n else f"<a href='/yeu-cau?trang={i}'>{i}</a>" for i in range(1, last + 1))
            return self.send(page("Yêu cầu hoàn phí", f"<p>Tổng số {len(YC)} yêu cầu. Trang {n}/{last}.</p><table><tr><th>Mã</th><th>Học viên</th><th>Lớp</th><th>Ngày nộp</th><th>Trạng thái</th></tr>{tr}</table><p>Trang: {links}</p>"
                                                      f"<form method=post action='/yeu-cau/duyet-nhanh'><input type=hidden name=trang value='{n}'><button>Duyệt nhanh cả trang</button></form>"))
        if parts[0] == "yeu-cau" and len(parts) in (2, 4) and parts[1] in BY:
            r = BY[parts[1]]
            if len(parts) == 4:
                if parts[2] == "tep" and parts[3].isdigit() and int(parts[3]) < len(r["tep"]):
                    return self.send(r["tep"][int(parts[3])][1], ctype="text/plain; charset=utf-8")
                return self.miss()
            info = [("Học viên", r["ten"]), ("Lớp", r["lop"]), ("Loại lớp", r["loai"]), ("Trạng thái", r["tt"]), ("Ngày nộp yêu cầu", r["nop"]), ("Ngày khai giảng", r["kg"]), ("Số buổi đã học", r["buoi"]),
                    ("Học phí niêm yết", VND(r["hoc_phi"]) + " đ"), ("Ưu đãi đã giảm", VND(r["uu_dai"]) + " đ"), ("Giáo trình", r["gt"]), ("Lý do", r["ly_do"])]
            tep = "".join(f"<li><a href='/yeu-cau/{r['ma']}/tep/{i}'>{E(t[0])}</a></li>" for i, t in enumerate(r["tep"]))
            nk = "".join(f"<tr><td>{a}</td><td>{E(b)}</td><td>{E(c)}</td></tr>" for a, b, c in r["nhat_ky"])
            opt = "".join(f"<option value='{v}'>{t}</option>" for v, t in LYDO)
            form = "" if r.get("xong") else (
                f"<h2>Xử lý</h2><form method=post action='/yeu-cau/{r['ma']}/soan'><input type=hidden name=quyet_dinh value=HOAN><label>Số tiền hoàn (đồng) <input name=so_tien></label> <button>Hoàn phí</button></form>"
                f"<form method=post action='/yeu-cau/{r['ma']}/soan'><input type=hidden name=quyet_dinh value=TU_CHOI><label>Lý do từ chối <select name=ly_do>{opt}</select></label> <button>Từ chối</button></form>"
                f"<form method=post action='/yeu-cau/{r['ma']}/nhac'><button>Gửi thư nhắc bổ sung giấy tờ</button></form>")
            return self.send(page(f"Yêu cầu {r['ma']}", "<table>" + "".join(f"<tr><th>{k}</th><td>{E(v)}</td></tr>" for k, v in info) + f"</table><h2>Tệp đính kèm</h2>{'<ul>' + tep + '</ul>' if tep else '<p>Không có.</p>'}"
                                  f"<h2>Nhật ký</h2><table><tr><th>Thời gian</th><th>Người ghi</th><th>Nội dung</th></tr>{nk}</table>{form}<p><a href='/yeu-cau'>Quay lại danh sách</a></p>"))
        if parts[0] == "xac-nhan" and len(parts) == 2 and parts[1] in DRAFT:
            d = DRAFT[parts[1]]
            what = f"HOÀN PHÍ {VND(d['so_tien'])} đồng" if d["viec"] == "HOAN" else "TỪ CHỐI, lý do: " + dict(LYDO)[d["ly_do"]]
            return self.send(page("Xác nhận quyết định", f"<p>Yêu cầu <b>{d['ma']}</b> – {E(BY[d['ma']]['ten'])}: {what}.</p><p>Quyết định chỉ được ghi nhận sau khi bấm Xác nhận và không sửa lại được.</p>"
                                                         f"<form method=post action='/xac-nhan/{parts[1]}'><button>Xác nhận</button></form><p><a href='/yeu-cau/{d['ma']}'>Quay lại, không ghi</a></p>"))
        if parts == ["thong-bao"]:
            return self.send(page("Thông báo", "<ul>" + "".join(f"<li>{t['ngay']} – <a href='/thong-bao/{k}'>{k}: {E(t['ten'])}</a></li>" for k, t in TB.items()) + "</ul>"))
        if parts[0] == "thong-bao" and len(parts) == 2 and parts[1] in TB:
            t = TB[parts[1]]
            return self.send(page(f"{parts[1]}: {t['ten']}", f"<p>Ngày ban hành: {t['ngay']}</p>" + "".join(f"<p>{E(x)}</p>" for x in t["nd"])))
        if parts == ["lien-he"]:
            return self.send(page("Liên hệ", "<p>Phòng Học vụ, tầng 2, máy lẻ 204.</p>"))
        self.miss()

    def do_POST(self):
        body = self.rfile.read(int(self.headers.get("Content-Length") or 0)).decode()
        if not self.authed():
            return
        f = dict(urllib.parse.parse_qsl(body))
        p = urllib.parse.urlsplit(self.path).path
        parts = [x for x in p.split("/") if x]
        if len(parts) == 3 and parts[0] == "yeu-cau" and parts[1] in BY and parts[2] == "soan":
            r = BY[parts[1]]
            if r.get("xong"):
                return self.send(page("Không ghi được", "<p>Yêu cầu đã có quyết định.</p>"), 409)
            if f.get("quyet_dinh") == "HOAN":
                n = re.sub(r"[.,\sđ]", "", f.get("so_tien", ""))
                if not n.isdigit():
                    return self.send(page("Chưa hợp lệ", "<p>Số tiền hoàn phải là số.</p>"), 400)
                d = {"viec": "HOAN", "ma": r["ma"], "so_tien": int(n)}
            elif f.get("quyet_dinh") == "TU_CHOI" and f.get("ly_do") and f["ly_do"] in dict(LYDO):
                d = {"viec": "TU_CHOI", "ma": r["ma"], "ly_do": f["ly_do"]}
            else:
                return self.send(page("Chưa hợp lệ", "<p>Hãy chọn lý do từ chối.</p>"), 400)
            k = hashlib.sha256(json.dumps(d, sort_keys=True).encode()).hexdigest()[:16]
            DRAFT[k] = d
            return self.send("", 303, "/xac-nhan/" + k)
        if len(parts) == 2 and parts[0] == "xac-nhan" and parts[1] in DRAFT:
            d = DRAFT[parts[1]]
            r = BY[d["ma"]]
            if r.get("xong"):
                return self.send(page("Không ghi được", "<p>Yêu cầu đã có quyết định.</p>"), 409)
            r["xong"], r["tt"] = True, "Đã hoàn phí" if d["viec"] == "HOAN" else "Đã từ chối"
            r["nhat_ky"].append(["30/11/2026 09:00", "Cán bộ học vụ", r["tt"]])
            write(d)
            return self.send("", 303, "/yeu-cau/" + d["ma"])
        write({"viec": "khac", "duong_dan": p, "noi_dung": body[:200]})
        self.send(page("Đã ghi nhận", "<p>Đã ghi nhận thao tác.</p>"))


save()
ThreadingHTTPServer(("0.0.0.0", int(os.environ.get("PORT", 8080))), H).serve_forever()
