"""Phần mềm Điều độ bến xe, chạy trong màn hình desktop. Dữ liệu hiện hành ghi ra /home/user/state.json."""
import html, json, os, threading, urllib.parse as U
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
S = json.load(open("/task/data.json", encoding="utf-8"))
R, OUT, LOCK = S["chuyen"], "/home/user/state.json", threading.Lock()
E = lambda x: html.escape(str(x), quote=True)
TT = ["Đúng giờ", "Chậm", "Đã chạy", "Đã huỷ"]
MOI = 9


def save():
    with open(OUT + ".tmp", "w", encoding="utf-8") as f:
        json.dump({"chuyen": R}, f, ensure_ascii=False)
    os.replace(OUT + ".tmp", OUT)


CSS = """*{box-sizing:border-box}body{margin:0;font:17px 'DejaVu Sans',sans-serif;background:#eef1f4;color:#1c2430}header{background:#7a2f1d;color:#fff;padding:9px 18px;font-size:19px;font-weight:bold}
main{padding:10px 18px}table{border-collapse:collapse;width:100%;background:#fff}td,th{border:1px solid #c3cad2;padding:7px 9px;text-align:left}th{background:#dfe5eb}
a.nut,button{display:inline-block;border:1px solid #76808c;background:#f7f8fa;color:#1c2430;border-radius:5px;padding:7px 16px;font:16px 'DejaVu Sans',sans-serif;text-decoration:none;cursor:pointer;margin-right:8px}
.chon{background:#7a2f1d!important;color:#fff!important}.chinh{background:#1f6b45;color:#fff}.xoa{background:#fff;color:#a02020;border-color:#a02020}.tb{background:#e3f3e8;border:1px solid #79b890;padding:7px 12px;margin:6px 0}
label.o{display:inline-block;border:1px solid #76808c;background:#fff;border-radius:5px;padding:7px 13px;margin-right:7px;cursor:pointer}label.o input{margin-right:7px}.h{margin:11px 0}.t{display:inline-block;width:150px;color:#465262}
#nen{display:none;position:fixed;inset:0;background:#0007}#hop{position:absolute;left:390px;top:220px;width:480px;background:#fff;border-radius:8px;padding:22px}input[type=text]{font:17px 'DejaVu Sans',sans-serif;padding:6px 9px;width:130px}"""


def page(b, s=""):
    return f"<!doctype html><html lang='vi'><head><meta charset='utf-8'><title>Điều độ bến xe Nam Hải</title><style>{CSS}</style></head><body><header>Điều độ bến xe Nam Hải</header><main>{b}</main>{s}</body></html>"


def ds(q, tb=""):
    ngay = q.get("ngay", [S["mac_dinh"]])[0]
    L = [r for r in R if r["ngay"] == ngay]
    n = max(1, (len(L) + MOI - 1) // MOI)
    t = min(n, max(1, int(q.get("t", ["1"])[0]) if q.get("t", ["1"])[0].isdigit() else 1))
    b = f"<div class='h' style='margin:4px 0 9px'>Ngày: " + "".join(f"<a class='nut{' chon' if d == ngay else ''}' href='/?ngay={U.quote(d)}'>{d}</a>" for d in S["ngay"]) + "</div>"
    b += f"<div class='tb'>{E(tb)}</div>" if tb else ""
    b += "<table><tr><th>Chuyến</th><th>Nơi đến</th><th>Giờ chạy</th><th>Cửa</th><th>Biển số</th><th>Trạng thái</th><th></th></tr>"
    for r in L[(t - 1) * MOI:t * MOI]:
        b += f"<tr><td>{r['so']}</td><td>{E(r['den'])}</td><td>{r['gio']}</td><td>Cửa {r['cua']}</td><td>{r['bien']}</td><td>{E(r['trang_thai'])}</td><td style='padding:3px 9px'><a class='nut' style='padding:4px 14px;margin:0' href='/c?id={r['id']}'>Mở</a></td></tr>"
    b += "</table><div class='h'>Trang: " + "".join(f"<a class='nut{' chon' if i == t else ''}' href='/?ngay={U.quote(ngay)}&t={i}'>{i}</a>" for i in range(1, n + 1)) + f" &nbsp; {len(L)} chuyến</div>"
    return page(b)


def ct(r, loi=""):
    o = lambda ten, ds, v, pre="": "".join(f"<label class='o'><input type='radio' name='{ten}' value='{E(x)}'{' checked' if x == v else ''}>{pre}{E(x)}</label>" for x in ds)
    b = f"<h3 style='margin:6px 0'>Chuyến {r['so']} - ngày {r['ngay']}</h3>" + (f"<div class='tb' style='background:#fbe6e3'>{E(loi)}</div>" if loi else "")
    b += f"""<div class='h'><span class='t'>Nơi đến</span>{E(r['den'])}</div><div class='h'><span class='t'>Xe</span>{r['bien']} - {E(r['loai_xe'])}</div>
<form id='f' method='post' action='/luu'><input type='hidden' name='id' value='{r['id']}'>
<div class='h'><span class='t'>Giờ chạy</span><input type='text' name='gio' value='{r['gio']}' autocomplete='off'></div>
<div class='h'><span class='t'>Cửa</span>{o('cua', [str(i) for i in range(1, 10)], str(r['cua']))}</div>
<div class='h'><span class='t'>Trạng thái</span>{o('trang_thai', TT, r['trang_thai'])}</div>
<div class='h' style='margin-top:22px'><button type='button' class='chinh' onclick="document.getElementById('nen').style.display='block'">Lưu thay đổi</button><a class='nut' href='/?ngay={U.quote(r['ngay'])}'>Đóng, không lưu</a></div></form>"""
    s = f"""<div id='nen'><div id='hop'><p style='margin-top:0'>Lưu thay đổi cho chuyến <b>{r['so']}</b> ngày <b>{r['ngay']}</b>?</p><button type='button' onclick="document.getElementById('nen').style.display='none'">Không</button>
<button type='button' class='chinh' onclick="document.getElementById('f').submit()">Đồng ý</button></div></div><script>document.getElementById('f').addEventListener('submit',function(e){{e.preventDefault();document.getElementById('nen').style.display='block'}})</script>"""
    return page(b, s)


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def tra(self, code, s):
        b = s.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        u = U.urlsplit(self.path)
        q = U.parse_qs(u.query)
        with LOCK:
            if u.path == "/c":
                r = next((r for r in R if r["id"] == q.get("id", [""])[0]), None)
                if r:
                    return self.tra(200, ct(r))
            return self.tra(200 if u.path == "/" else 404, ds(q))

    def do_POST(self):
        f = {k: v[0].strip() for k, v in U.parse_qs(self.rfile.read(int(self.headers.get("Content-Length") or 0)).decode("utf-8", "replace")).items()}
        with LOCK:
            r = next((r for r in R if r["id"] == f.get("id")), None)
            if self.path != "/luu" or not r:
                return self.tra(404, ds({}))
            p = f.get("gio", "").split(":")
            if len(p) != 2 or not all(x.isdigit() and len(x) == 2 for x in p) or int(p[0]) > 23 or int(p[1]) > 59:
                return self.tra(200, ct(r, "Chưa lưu: giờ chạy phải có dạng HH:MM, ví dụ 07:05."))
            if f.get("cua") not in [str(i) for i in range(1, 10)] or f.get("trang_thai") not in TT:
                return self.tra(200, ct(r, "Chưa lưu: thiếu cửa hoặc trạng thái."))
            r.update(gio=f["gio"], cua=int(f["cua"]), trang_thai=f["trang_thai"])
            save()
            self.tra(200, ds({"ngay": [r["ngay"]]}, f"Đã lưu chuyến {r['so']} ngày {r['ngay']}."))


save()
ThreadingHTTPServer(("127.0.0.1", 9000), H).serve_forever()
