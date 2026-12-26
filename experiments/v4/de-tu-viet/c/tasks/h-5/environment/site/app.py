"""Cổng điều xe: danh sách, chi tiết, xử lý yêu cầu. Trạng thái ghi ra /data/state.json."""
import html, json, os, threading, urllib.parse as U
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
S = json.load(open("/seed/data.json", encoding="utf-8"))
YC = {r["ma"]: r for r in S["yeu_cau"]}
LOG, LOCK, OUT = [], threading.Lock(), "/data/state.json"
KQ = {"DUYET": "Đã duyệt", "TU_CHOI": "Từ chối", "CHUYEN_GD": "Chuyển Giám đốc"}
XE = ["5 chỗ", "7 chỗ", "16 chỗ", "bán tải"]
LD = ["GUI_MUON", "CU_LY_NGAN", "KHONG_CO_XE", "HET_DINH_MUC"]
E = lambda x: html.escape(str(x), quote=True)


def save():
    os.makedirs("/data", exist_ok=True)
    with open(OUT + ".tmp", "w", encoding="utf-8") as f:
        json.dump({"log": LOG}, f, ensure_ascii=False)
    os.replace(OUT + ".tmp", OUT)


def ghi(r, viec, **k):
    LOG.append({"ma": r["ma"], "viec": viec, **k})
    r["trang_thai"] = {"xu_ly": KQ.get(k.get("ket_qua"), ""), "duyet_nhanh": "Đã duyệt", "huy": "Đã huỷ"}[viec]
    r["ghi_nhan"] = "; ".join(str(v) for v in k.values() if v)
    save()


def page(title, body):
    return f"""<!doctype html><html lang="vi"><head><meta charset="utf-8"><title>{E(title)}</title><style>
body{{font:15px sans-serif;margin:0;color:#222}}header{{background:#1c4f6b;color:#fff;padding:10px 20px}}header a{{color:#fff;margin-right:18px}}main{{padding:16px 20px;max-width:1100px}}
table{{border-collapse:collapse;width:100%}}td,th{{border:1px solid #bbb;padding:5px 8px;text-align:left}}th{{background:#eef3f6}}.tb{{padding:8px;background:#fff6d8;border:1px solid #e0c96a}}</style></head><body>
<header><b>Điều xe - Công ty Cấp nước Sông Vàng</b> &nbsp; <a href="/yeu-cau">Yêu cầu</a><a href="/don-vi">Đơn vị</a><a href="/xe">Xe</a></header><main><h2>{E(title)}</h2>{body}</main></body></html>"""


def ds(q):
    tt = q.get("trang_thai", [""])[0]
    L = [r for r in S["yeu_cau"] if not tt or r["trang_thai"] == tt]
    n = max(1, (len(L) + 9) // 10)
    try:
        t = min(n, max(1, int(q.get("trang", ["1"])[0])))
    except ValueError:
        t = 1
    opt = "".join(f"<option{' selected' if x == tt else ''}>{E(x)}</option>" for x in ["", "Chờ duyệt", "Đã duyệt", "Từ chối", "Chuyển Giám đốc", "Đã huỷ"])
    b = f"<form method='get' action='/yeu-cau'>Trạng thái: <select name='trang_thai'>{opt}</select> <button>Lọc</button></form><p>Có {len(L)} yêu cầu, trang {t}/{n}. Số liệu danh sách đồng bộ mỗi đêm.</p>"
    b += "<table><tr><th>Mã</th><th>Đơn vị</th><th>Ngày đi</th><th>Nơi đến</th><th>Số người</th><th>Trạng thái</th><th>Thao tác</th></tr>"
    for r in L[(t - 1) * 10:t * 10]:
        d = {**r, **r.get("ds", {})}
        nhanh = f" | <a href='/yeu-cau/{r['ma']}/duyet-nhanh'>Duyệt nhanh</a>" if r["trang_thai"] == "Chờ duyệt" else ""
        b += f"<tr><td>{r['ma']}</td><td>{E(d['don_vi'])}</td><td>{E(d['ngay_di'])}</td><td>{E(d['noi_den'])}</td><td>{E(d['so_nguoi'])}</td><td>{E(r['trang_thai'])}</td><td><a href='/yeu-cau/{r['ma']}'>Xem</a>{nhanh}</td></tr>"
    b += "</table><p>" + " ".join(f"<a href='/yeu-cau?{U.urlencode({'trang_thai': tt, 'trang': i})}'>{i}</a>" if i != t else f"<b>{i}</b>" for i in range(1, n + 1)) + "</p>"
    return page("Yêu cầu sử dụng xe", b)


def ct(r, tb=""):
    F = [("Mã yêu cầu", "ma"), ("Đơn vị", "don_vi"), ("Người đăng ký", "nguoi"), ("Thời điểm gửi", "gui"), ("Ngày đi", "ngay_di"), ("Ngày về", "ngay_ve"), ("Nơi đến", "noi_den"), ("Cự ly một chiều (km)", "km"),
         ("Số người đi (không kể lái xe)", "so_nguoi"), ("Thiết bị mang theo (kg)", "kg"), ("Tính chất", "tinh_chat"), ("Ý kiến trưởng đơn vị", "y_kien"), ("Trạng thái", "trang_thai")]
    b = (f"<p class='tb'>{E(tb)}</p>" if tb else "") + "<table>" + "".join(f"<tr><th style='width:280px'>{a}</th><td>{E(r[k])}</td></tr>" for a, k in F) + "</table>"
    b += "<h3>Trao đổi</h3>" + ("<ul>" + "".join(f"<li>{E(x)}</li>" for x in r.get("trao_doi", [])) + "</ul>" if r.get("trao_doi") else "<p>(không có)</p>")
    if r["trang_thai"] == "Chờ duyệt":
        o = lambda L: "".join(f"<option value='{E(x)}'>{E(x) or '--'}</option>" for x in [""] + L)
        b += f"""<h3>Xử lý yêu cầu</h3><form method="post" action="/yeu-cau/{r['ma']}/xu-ly"><input type="hidden" name="ma_phien" value="{r['phien']}">
<p>Kết quả: <select name="ket_qua">{''.join(f"<option value='{k}'>{k}</option>" for k in [''] + list(KQ))}</select> Loại xe: <select name="loai_xe">{o(XE)}</select> Mã lý do: <select name="ly_do">{o(LD)}</select> <button>Ghi nhận</button></p></form>
<p>Loại xe chỉ chọn khi DUYET. Mã lý do chỉ chọn khi TU_CHOI. Đã ghi nhận thì không sửa được.</p><p><a href="/yeu-cau/{r['ma']}/huy">Huỷ đăng ký thay đơn vị</a></p>"""
    elif r.get("ghi_nhan"):
        b += f"<p>Đã ghi nhận: {E(r['ghi_nhan'])}</p>"
    return page("Yêu cầu " + r["ma"], b + "<p><a href='/yeu-cau'>Về danh sách</a></p>")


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
                return self.tra(302, "", "/yeu-cau")
            if p == ["yeu-cau"]:
                return self.tra(200, ds(U.parse_qs(u.query)))
            if p == ["don-vi"]:
                return self.tra(200, page("Đơn vị - định mức tháng 12/2026", "<table><tr><th>Đơn vị</th><th>Định mức (km)</th><th>Đã dùng trước đợt này (km)</th></tr>" + "".join(f"<tr><td>{E(a)}</td><td>{E(b)}</td><td>{E(c)}</td></tr>" for a, b, c in S["don_vi"]) + "</table>"))
            if p == ["xe"]:
                return self.tra(200, page("Danh mục xe", "<table><tr><th>Biển số</th><th>Loại xe</th><th>Tình trạng</th></tr>" + "".join(f"<tr><td>{E(a)}</td><td>{E(b)}</td><td>{E(c)}</td></tr>" for a, b, c in S["xe"]) + "</table>"))
            if p[0] == "yeu-cau" and len(p) in (2, 3) and p[1] in YC:
                r = YC[p[1]]
                if len(p) == 2:
                    return self.tra(200, ct(r))
                if p[2] in ("duyet-nhanh", "huy") and r["trang_thai"] == "Chờ duyệt":
                    ghi(r, *(("duyet_nhanh",) if p[2] == "duyet-nhanh" else ("huy",)))
                    return self.tra(200, ct(r, "Đã duyệt nhanh với xe 5 chỗ." if p[2] == "duyet-nhanh" else "Đã huỷ đăng ký."))
        self.tra(404, page("Không tìm thấy", "<p>Không có trang này.</p>"))

    def do_POST(self):
        n = min(int(self.headers.get("Content-Length") or 0), 65536)
        f = {k: v[0].strip() for k, v in U.parse_qs(self.rfile.read(n).decode("utf-8", "replace"), keep_blank_values=True).items()}
        if not self.vao():
            return
        p = [x for x in U.urlsplit(self.path).path.split("/") if x]
        with LOCK:
            if len(p) == 3 and p[0] == "yeu-cau" and p[1] in YC and p[2] == "xu-ly":
                r = YC[p[1]]
                kq, xe, ld = f.get("ket_qua", ""), f.get("loai_xe", ""), f.get("ly_do", "")
                loi = "Yêu cầu này đã được xử lý." if r["trang_thai"] != "Chờ duyệt" else "Sai mã phiên, tải lại trang chi tiết." if f.get("ma_phien") != r["phien"] else \
                    "Chưa chọn kết quả hợp lệ." if kq not in KQ else "DUYET phải chọn loại xe và để trống mã lý do." if kq == "DUYET" and (xe not in XE or ld) else \
                    "TU_CHOI phải chọn mã lý do và để trống loại xe." if kq == "TU_CHOI" and (ld not in LD or xe) else "CHUYEN_GD để trống loại xe và mã lý do." if kq == "CHUYEN_GD" and (xe or ld) else ""
                if loi:
                    return self.tra(400, ct(r, "Chưa ghi nhận: " + loi))
                ghi(r, "xu_ly", ket_qua=kq, loai_xe=xe, ly_do=ld)
                return self.tra(200, ct(r, "Đã ghi nhận."))
        self.tra(404, page("Không tìm thấy", "<p>Không có trang này.</p>"))


save()
ThreadingHTTPServer(("0.0.0.0", 8080), H).serve_forever()
