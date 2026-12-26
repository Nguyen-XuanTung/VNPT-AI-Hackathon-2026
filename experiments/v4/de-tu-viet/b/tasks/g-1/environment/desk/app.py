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

PER = 7


def get(p, q):
    if p == "/":
        n = int(q.get("trang", 1))
        tabs = " ".join(f"<a class='b{' on' if k == n else ''}' href='/?trang={k}'>Trang {k}</a>" for k in (1, 2))
        tb = "".join(f"<tr><td>{E(r['ma'])}</td><td>{E(r['ten'])}</td><td>{E(r['loai'])}</td><td>{VND(r['tien'])}</td><td>{E(r['ngay'])}</td><td>{E(r['tt'])}</td><td><a class=b href='/phieu/{r['ma']}'>Xem</a></td></tr>" for r in R[(n - 1) * PER:n * PER])
        return f"<h3>Đề nghị tạm ứng ({len(R)} phiếu)</h3><p>{tabs}</p><table><tr><th>Mã phiếu</th><th>Người đề nghị</th><th>Loại chi</th><th>Số tiền (đ)</th><th>Ngày đề nghị</th><th>Trạng thái</th><th></th></tr>{tb}</table>"
    if p.startswith("/phieu/"):
        for i, r in enumerate(R):
            if r["ma"] == p[7:]:
                break
        else:
            return None
        rows = [("Người đề nghị", r["ten"]), ("Phòng", r["phong"]), ("Loại chi", r["loai"]), ("Nội dung", r["nd"]), ("Số tiền", VND(r["tien"]) + " đ"), ("Ngày đề nghị", r["ngay"]), ("Ngày khởi hành / chi", r["di"]),
                ("Quyết định cử đi", r["qd"]), ("Tạm ứng cũ chưa hoàn", VND(r["no"]) + " đ" if r["no"] else "Không"), ("Trạng thái", r["tt"])]
        info = "".join(f"<tr><th>{a}</th><td>{E(b)}</td></tr>" for a, b in rows)
        hist = "".join(f"<li style='margin-bottom:8px'>{E(x)}</li>" for x in r["ls"])
        act = ""
        if r["tt"] == "Chờ duyệt":
            opts = "<option value=''>-- chọn lý do --</option>" + "".join(f"<option>{E(x)}</option>" for x in D["lydo"])
            act = (f"<form id=f method=post action='/xuly/{i}'><input type=hidden name=hd id=hd></form><p><button onclick=\"mo('Duyệt')\">Duyệt</button> &nbsp;&nbsp;&nbsp; Lý do từ chối: <select id=ly>{opts}</select> <button onclick=\"mo('Từ chối')\">Từ chối</button></p>"
                   "<div id=m><div><span id=cau></span><br><br><button onclick='thoi()'>Không</button> <button onclick='gui()'>Đồng ý</button></div></div>"
                   "<script>function mo(h){var l=document.getElementById('ly').value;if(h=='Từ chối'&&!l){alert('Hãy chọn lý do từ chối.');return}"
                   "document.getElementById('hd').value=h;var i=document.getElementById('f');var x=i.querySelector('[name=ly]');if(!x){x=document.createElement('input');x.type='hidden';x.name='ly';i.appendChild(x)}x.value=h=='Từ chối'?l:'';"
                   f"document.getElementById('cau').textContent=h+' phiếu {r['ma']}'+(h=='Từ chối'?' với lý do: '+l:'')+'?';hoi()}}</script>")
        return (f"<p><a class=b href='/?trang={i // PER + 1}'>&larr; Về danh sách</a> <b style='font-size:18px;margin-left:12px'>Phiếu {E(r['ma'])}</b></p>"
                f"<div style='display:flex;gap:24px;align-items:flex-start'><table style='width:600px'>{info}</table><div style='width:480px;background:#fff;border:1px solid #bbb;padding:4px 14px'><h4>Lịch sử xử lý</h4><ul>{hist}</ul></div></div>{act}")
    return None


def post(path, f):
    i = int(path.split("/")[-1])
    r = R[i]
    h, ly = f.get("hd"), f.get("ly", "")
    if r["tt"] == "Chờ duyệt" and h in ("Duyệt", "Từ chối"):
        r["tt"] = "Đã duyệt" if h == "Duyệt" else "Đã từ chối"
        r["ls"].append(f"25/12/2026 Bạn: {r['tt']}" + (f" ({ly})" if ly else ""))
        LOG.append([r["ma"], h, ly])
        save()
    return "go", f"/phieu/{r['ma']}"


save()
ThreadingHTTPServer(("127.0.0.1", 9000), H).serve_forever()
