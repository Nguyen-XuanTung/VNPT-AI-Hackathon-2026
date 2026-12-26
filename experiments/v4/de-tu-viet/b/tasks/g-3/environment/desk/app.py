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


def get(p, q):
    if p == "/":
        tb = "".join(f"<tr><td>{E(r['ma'])}</td><td>{E(r['khach'])}</td><td>{VND(r['phi'])}</td><td>{E(r['ng'])}</td><td><a class=b href='/hd/{i}'>Mở</a></td></tr>" for i, r in enumerate(R))
        return f"<h3>Hợp đồng bảo trì đang hiệu lực</h3><table><tr><th>Mã HĐ</th><th>Khách hàng</th><th>Phí hằng tháng (đ)</th><th>Người phụ trách</th><th></th></tr>{tb}</table>"
    if p.startswith("/hd/"):
        i = int(p[4:])
        r = R[i]
        opts = "".join(f"<option{' selected' if x == r['ng'] else ''}>{E(x)}</option>" for x in D["nv"])
        ok = "<p class=ok>Đã lưu hợp đồng.</p>" if q.get("ok") else ""
        err = "<p class=err>Phí hằng tháng phải là số, ví dụ 3.500.000 hoặc 3500000.</p>" if q.get("err") else ""
        hist = "".join(f"<tr><td>{E(a)}</td><td>{E(b)}</td></tr>" for a, b in r["ls"])
        return (f"<p><a class=b href='/'>&larr; Về danh sách</a></p>{ok}{err}<h3>{E(r['ma'])} - {E(r['khach'])}</h3><form id=f method=post action='/luu/{i}' autocomplete=off>"
                f"<p>Phí hằng tháng (đ): <input type=text name=phi value='{VND(r['phi'])}'></p><p>Người phụ trách: <select name=ng>{opts}</select></p></form><p><button onclick='hoi()'>Lưu</button></p>"
                + modal(f"Lưu thay đổi cho {E(r['ma'])}?")
                + f"<h4>Nhật ký hợp đồng (cũ nhất ở trên)</h4><table style='width:900px'><tr><th style='width:100px'>Ngày</th><th>Nội dung</th></tr>{hist}</table><p style='height:30px'>Hết nhật ký.</p>")
    return None


def post(path, f):
    i = int(path.split("/")[-1])
    r = R[i]
    s = f.get("phi", "").strip()
    if not re.fullmatch(r"\d{1,3}(\.\d{3})+|\d+", s):
        return "go", f"/hd/{i}?err=1"
    r["phi"], r["ng"] = int(s.replace(".", "")), f.get("ng", "")
    LOG.append([r["ma"], r["phi"], r["ng"]])
    save()
    return "go", f"/hd/{i}?ok=1"


save()
ThreadingHTTPServer(("127.0.0.1", 9000), H).serve_forever()
