"""Phần mềm giả chạy trong Chromium; mọi lần ghi nối vào log trong ~/state.json."""
import html
import json
import os
import re
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

D = json.load(open("/task/data.json", encoding="utf-8"))
R, LOG = D["rows"], []
E = lambda s: html.escape(str(s))
VND = lambda n: f"{n:,}".replace(",", ".")
CSS = ("<style>body{font:15px Arial;margin:0;background:#fafafa}header{background:#254;color:#fff;padding:9px 18px;position:sticky;top:0;font-size:17px}header a{color:#fff;margin-left:18px}"
       "main{padding:10px 20px}table{border-collapse:collapse;background:#fff}td,th{border:1px solid #bbb;padding:6px 10px;text-align:left}"
       "button,.b{font:15px Arial;padding:5px 16px;background:#eee;border:1px solid #888;color:#000;text-decoration:none;display:inline-block;border-radius:3px}"
       "input[type=text],select{font:15px Arial;padding:4px;width:320px}.on{background:#254;color:#fff}.err{background:#fdd;border:1px solid #c00;padding:8px 12px;color:#900}"
       ".ok{background:#dfd;border:1px solid #070;padding:6px 12px}#m{display:none;position:fixed;inset:0;background:#0008}#m div{background:#fff;width:430px;margin:150px auto;padding:22px}</style>")
JS = ("<script>function hoi(){document.getElementById('m').style.display='block'}function thoi(){document.getElementById('m').style.display='none'}"
      "function gui(){document.getElementById('f').submit()}</script>")


def save():
    json.dump({"rows": R, "log": LOG}, open(os.path.expanduser("~/state.json"), "w", encoding="utf-8"), ensure_ascii=False)


def page(body):
    return f"<!doctype html><meta charset=utf-8><title>{D['ten']}</title>{CSS}{JS}<header><b>{D['ten']}</b><a href='/'>Danh sách</a></header><main>{body}</main>"


def modal(msg):
    return f"<div id=m><div>{msg}<br><br><button type=button onclick='thoi()'>Không</button> <button type=button onclick='gui()'>Đồng ý</button></div></div>"


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, body, status=200, loc=None):
        b = body.encode()
        self.send_response(status)
        if loc:
            self.send_header("Location", loc)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        u = urllib.parse.urlsplit(self.path)
        out = get(u.path, dict(urllib.parse.parse_qsl(u.query)))
        self.send(page(out if out else "Không tìm thấy"), 200 if out else 404)

    def do_POST(self):
        f = dict(urllib.parse.parse_qsl(self.rfile.read(int(self.headers["Content-Length"])).decode(), keep_blank_values=True))
        kind, val = post(self.path, f)
        if kind == "go":
            self.send("", 303, val)
        else:
            self.send(page(val))


def table():
    tb = "".join(f"<tr><td>{E(a)}</td><td>{E(b)}</td><td>{E(c)}</td><td>{E(x)}</td><td>{'Khẩn' if k else ''}</td></tr>" for a, b, c, x, k in R)
    return f"<table><tr><th>Số ký hiệu</th><th>Nơi gửi</th><th>Ngày đến</th><th>Loại văn bản</th><th>Độ khẩn</th></tr>{tb}</table>"


def form(v, err=""):
    opts = "<option value=''>-- chọn loại --</option>" + "".join(f"<option{' selected' if x == v.get('loai') else ''}>{E(x)}</option>" for x in D["loai"])
    e = f"<p class=err>{E(err)}</p>" if err else ""
    row = lambda a, b: f"<tr><th style='width:150px'>{a}</th><td>{b}</td></tr>"
    return (f"<h3>Vào sổ văn bản mới</h3>{e}<form id=f method=post action='/luu' autocomplete=off><table>"
            + row("Số ký hiệu", f"<input type=text name=so value='{E(v.get('so', ''))}'>")
            + row("Nơi gửi", f"<input type=text name=noi value='{E(v.get('noi', ''))}'>")
            + row("Ngày đến", f"<input type=text name=ngay placeholder='dd/mm/yyyy' value='{E(v.get('ngay', ''))}'>")
            + row("Loại văn bản", f"<select name=loai>{opts}</select>")
            + row("Độ khẩn", f"<label><input type=checkbox name=khan value=1{' checked' if v.get('khan') else ''}> Khẩn</label>")
            + "</table></form><p><button onclick='kiem()'>Lưu vào sổ</button> <a class=b href='/'>Hủy</a></p>" + modal("Lưu văn bản này vào sổ?")
            + "<script>function kiem(){hoi()}</script>")


def get(p, q):
    if p == "/":
        ok = "<p class=ok>Đã lưu văn bản vào sổ.</p>" if q.get("ok") else ""
        return f"{ok}<h3>Sổ văn bản đến ({len(R)} văn bản)</h3><p><a class=b href='/moi'>+ Thêm văn bản</a></p>{table()}"
    if p == "/moi":
        return form({})
    return None


def post(path, f):
    v = {k: f.get(k, "").strip() for k in ("so", "noi", "ngay", "loai", "khan")}
    err = ""
    if not (v["so"] and v["noi"] and v["ngay"] and v["loai"]):
        err = "Chưa nhập đủ Số ký hiệu, Nơi gửi, Ngày đến và Loại văn bản."
    elif not re.fullmatch(r"(0[1-9]|[12]\d|3[01])/(0[1-9]|1[0-2])/\d{4}", v["ngay"]):
        err = "Ngày đến không đúng định dạng dd/mm/yyyy (ngày và tháng đủ hai chữ số, ví dụ 09/02/2027)."
    if err:
        return "page", form(v, err)
    row = [v["so"], v["noi"], v["ngay"], v["loai"], bool(v["khan"])]
    R.append(row)
    LOG.append(row)
    save()
    return "go", "/?ok=1"


save()
ThreadingHTTPServer(("127.0.0.1", 9000), H).serve_forever()
