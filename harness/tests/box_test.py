"""Kiểm thử các helper chạy trong container (cần Linux, poppler, ImageMagick của image nền):
docker run --rm --network none -v <harness>:/h:ro <env-base> bash /h/tests/box_test.sh"""
import base64
import contextlib
import io
import json
import os
import pickle
import struct
import subprocess as sp
import sys
import threading
import time
import unittest
import unittest.mock as mock
import urllib.parse
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path[:0] = ["/tmp/.hx", "/tmp/.hx/openpyxl.pyz"]
import web  # noqa: E402

HITS = []


class Site(BaseHTTPRequestHandler):
    """Trang quản trị nhỏ: danh sách phân trang, trang chi tiết, biểu mẫu, tải tệp lên, phiên đổi sau khi ghi."""

    def log_message(self, *a):
        pass

    def send(self, body, status=200, kind="text/html; charset=utf-8", **h):
        b = body if isinstance(body, bytes) else body.encode()
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(b)))
        for k, v in h.items():
            self.send_header(k.replace("_", "-"), v)
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        u = urllib.parse.urlsplit(self.path)
        q = dict(urllib.parse.parse_qsl(u.query))
        HITS.append(("GET", self.path, self.headers.get("Cookie")))
        if "session=" not in (self.headers.get("Cookie") or ""):
            return self.send("cấm", 401)
        if u.path == "/admin":
            return self.send('<html><title>Trang chủ</title><nav><a href="/admin">Đầu</a><a href="/phieu">Phiếu</a><a href="/dang-xuat">Thoát</a></nav><p>Xin chào</p></html>')
        if u.path == "/phieu":
            p = int(q.get("page", 1))
            rows = "".join(f'<tr><td><a href="/phieu/{i}">P-{i:03d}</a><td>{i * 1000}</tr>' for i in range((p - 1) * 10 + 1, min(p * 10, 25) + 1))
            nav = "".join(f'<a href="/phieu?page={n}">{n}</a>' for n in (1, 2, 3))
            return self.send(f"<nav><a href='/admin'>Đầu</a></nav><table><tr><th>Mã</th><th>Tiền</th></tr>{rows}</table>{nav}")
        if u.path.startswith("/kho/"):
            i = u.path.split("/")[-1]
            return self.send(f"<div class=menu><a href='/admin'>Đầu</a><a href='/kho'>Kho</a></div><table><tr><th>Tên hàng</th><td>Hàng {i}</td></tr><tr><th>Loại</th><td>A</td></tr></table>")
        if u.path.startswith("/phieu/"):
            i = u.path.split("/")[-1]
            return self.send(f'<h1>P-{int(i):03d}</h1><dl><dt>Người lập</dt><dd>Nguyễn {i}</dd></dl><a href="/files/{i}.txt">Tệp</a>'
                             f'<form method="post" action="/phieu/{i}/duyet"><input type="hidden" name="csrf" value="z{i}"><textarea name="ghi_chu">cũ</textarea>'
                             '<select name="muc"><option value="1">Thấp</option><option value="2" selected>Cao</option></select>'
                             '<input type="checkbox" name="gap" value="co" checked><button name="nut" value="duyet">Duyệt</button><button name="nut" value="tu_choi">Từ chối</button></form>')
        if u.path == "/nhieu":
            return self.send('<form method="post" action="/nhieu/luu"><select name="nhom" multiple><option value="a" selected>A<option value="b">B<option value="c" selected>C</select><select name="trong" multiple><option value="z">Z</select>'
                             '<button>Lưu</button><button formaction="/nhieu/khoa">Khóa</button></form>')
        if u.path == "/hanh-dong":
            return self.send('<table><tr><th>Mã</th><th></th></tr>' + "".join(f'<tr><td>D-{i}</td><td><a href="/don/{i}/duyet">Duyệt</a> <a href="/phieu/{i}">Xem</a></td></tr>' for i in (1, 2))
                             + '</table><a href="/don/9/duyet">Duyệt nhanh</a><a href="/phe-duyet">Danh sách</a>')
        if u.path == "/phe-duyet":
            return self.send("<p>danh sách phê duyệt</p>")
        if u.path == "/hai-bang":
            p = int(q.get("page", 1))
            rows = "".join(f"<tr><td>X-{i}</td></tr>" for i in ((1, 2, 3, 4) if p == 1 else (5,)))
            return self.send(f"<table><tr><th>Mã</th></tr>{rows}</table><table><tr><th>Ghi chú</th></tr><tr><td>a</td></tr><tr><td>b</td></tr></table><a href='/hai-bang?page=2'>2</a>")
        nav = lambda *a: "<nav>" + "".join(f"<a href='{x}'>{x.strip('/')}</a>" for x in a) + "</nav>"
        if u.path == "/gia-han":
            return self.send("<table><tr><th>Mã</th><th></th></tr>" + "".join(f"<tr><td>S{i}<td><a href='/gia-han?gh={i}'>+7 ngày</a></tr>" for i in (1, 2)) + "</table>" + nav("/gia-han?sx=han"))
        if u.path == "/sao":
            return self.send("<html><body><p><a href='/lien-he'>Liên hệ</a> | <a href='/noi-quy'>Nội quy</a></p><p>Đang gọi số 8. <a href='/goi?so=9'>Tiếp</a></p><p>Mức hài lòng: "
                             + " ".join(f"<a href='/hai-long?sao={i}'>{'★' * i}</a>" for i in range(1, 6)) + "</p></body></html>")
        if u.path == "/chuyen":
            return self.send("<html><head><meta http-equiv='Refresh' content='0; url=/phe-duyet'></head><body><img src=a.gif></body></html>")
        if u.path == "/khung":
            return self.send("<html><frameset cols='20%,80%'><frame name=menu src='/kho/1'><frame name=chinh src='/phe-duyet'></frameset></html>")
        if u.path == "/":
            return self.send("<table><tr><td><a href='/'>Trang chủ</a></td></tr></table>" + nav("/", "/phe-duyet"))
        if u.path == "/tram":
            return self.send(nav("/treo", "/nho-giot", "/dut", "/khong-co", "/phieu", "/phe-duyet"))
        if u.path == "/treo":
            return time.sleep(6)
        if u.path == "/dut":
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.send_header("Content-Length", "900")
            self.end_headers()
            self.wfile.write(b"<p>nua trang")
            self.close_connection = True
            return
        if u.path == "/nho-giot":
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            try:
                for _ in range(30):
                    self.wfile.write(b"<p>x</p>")
                    time.sleep(0.2)
            except OSError:
                pass
            return
        if u.path == "/cham":
            return self.send(nav(*[f"/cham/{c}" for c in "abcdefgh"]))
        if u.path.startswith("/cham/"):
            time.sleep(1)
            return self.send(f"<p>trang chậm {'0abcdefgh'.index(u.path[-1])}</p>")
        if u.path == "/the":
            return self.send("".join(f"<div class=card><h3><a href='/phieu/{i}'>P-{i}</a></h3></div>" for i in range(1, 7)))
        if u.path == "/tong":
            p = int(q.get("page", 1))
            return self.send(f"<p>Tổng: 57 đơn</p><table><tr><th>Mã</th></tr>{'<tr><td>T-1</td></tr><tr><td>T-2</td></tr>' if p == 1 else '<tr><td>T-3</td></tr>'}</table><table><tr><th>Kho</th></tr><tr><td>Kho Bắc</td></tr></table>"
                             "<a href='/tong?page=2'>2</a><a href='/tong/cu'>Xem 54 đơn cũ</a>" + ("<p>chốt sổ ngày 5</p>" if p == 2 else ""))
        if u.path == "/spa":
            return self.send("<div id=app></div><script src='/app.js'></script>")
        if u.path == "/spa2":
            return self.send("<nav><a href='#/don'>Đơn</a> <a href='#/noi-quy'>Nội quy và hướng dẫn dành cho nhân viên</a> <a href='javascript:void(0)'>Mở rộng danh mục bên trái</a></nav><h1>Kho</h1><div id=app></div><script>fetch('/api/don').then(r => r.json()); const x = id => fetch(`/api/don/${id}`)</script>")
        if u.path == "/app.js":
            return self.send('const l = await api("/api/don");\nconst d = await api(`/api/don/${id}`);\nawait api("/api/dong-bo");\ndialog("Duyệt", [{name: "ly_do"}]);\nawait api(`/api/don/${id}/duyet`, {ly_do});', kind="application/javascript")
        if u.path == "/api/link":
            return self.send('[{"id": 1}]', kind="application/json", X_Total_Count="45")
        if u.path == "/api/don":
            return self.send(json.dumps({"items": [{"id": i, "ma": f"D-{i}"} for i in (1, 2, 3)], "total": 3}), kind="application/json")
        if u.path.startswith("/api/don/"):
            return self.send(json.dumps({"id": int(u.path[9:]), "ghi_chu": "chi tiết " + u.path[9:]}), kind="application/json")
        if u.path == "/tai-len":
            return self.send('<form method="post" enctype="multipart/form-data"><input name="ten"><input type="file" name="tep"><button>Gửi</button></form>')
        if u.path.startswith("/files/"):
            return self.send(b"noi dung", kind="text/plain")
        self.send("không có", 404)

    def do_POST(self):
        b = self.rfile.read(int(self.headers["Content-Length"]))
        HITS.append(("POST", self.path, b))
        if self.path == "/api/luu":
            return self.send("", 307, Location="/api/luu/")
        if self.path == "/api/luu/":
            return self.send('{"ok": true}', kind="application/json")
        if self.path == "/api/ngoai":
            return self.send("", 308, Location=f"http://localhost:{self.server.server_port}/api/luu/")
        if self.path == "/api/mot-phan":
            return self.send('{"ok": false, "saved": 2, "failed": 1}', kind="application/json")
        if self.path == "/api/mat":
            self.connection.close()
            return
        if self.path.endswith("/loi"):
            return self.send("<p class='error'>Sai trạng thái</p>", 422)
        self.send("", 303, Location="/admin", Set_Cookie="session=moi; Path=/")


def tour(pick=lambda says: range(len(says))):
    """Khảo sát với người chọn giả: mặc định chọn mọi mục được đưa ra."""
    t, asked = web.Tour(), []
    while says := t.choices():
        asked += says
        t.save()
        with open(web.TOUR, "rb") as f:                                      # mỗi bước là một tiến trình riêng
            t = pickle.load(f)
        t.open(list(pick(says)))
    return (*t.card(), asked, t)


class WebTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = ThreadingHTTPServer(("127.0.0.1", 0), Site)
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()

    def setUp(self):
        HITS.clear()
        if os.path.exists(web.LEDGER):
            os.remove(web.LEDGER)
        web.config(f"http://127.0.0.1:{self.srv.server_port}/admin", "session=cu")

    def test_crawl_all_pages_and_details(self):
        rows = web.crawl("/phieu")
        self.assertEqual([r["Mã"] for r in rows], [f"P-{i:03d}" for i in range(1, 26)])
        d = web.details(rows[:3])
        self.assertEqual(d[2]["fields"]["Người lập"], "Nguyễn 3")
        self.assertEqual(d[0]["files"], ["/files/1.txt"])

    def test_vertical_table_and_repeated_menu(self):
        d = web.details([f"/kho/{i}" for i in range(4)])
        self.assertEqual(d[3]["fields"], {"Tên hàng": "Hàng 3", "Loại": "A"})
        self.assertNotIn("/admin", d[0]["text"])
        self.assertIn("Loại", d[0]["text"])

    def test_tour_is_read_only_and_never_logs_out(self):
        text, recs, asked, _ = tour()
        self.assertEqual(len(recs), 25)
        self.assertFalse([h for h in HITS if h[0] == "POST" or "dang-xuat" in h[1]])
        self.assertIn('"P-001" /phieu/1', " ".join(asked))

    def test_only_the_given_address_is_opened_until_somebody_chooses(self):
        text, recs, asked, _ = tour(lambda says: [])
        self.assertEqual([h[1] for h in HITS], ["/admin"])
        self.assertIn("/phieu", " ".join(asked))
        HITS.clear()
        text, recs, asked, _ = tour(lambda says: [i for i, x in enumerate(says) if x.startswith("the page")])
        self.assertEqual({h[1].split("?")[0] for h in HITS}, {"/admin", "/phieu"})       # danh sách được mở, bản ghi thì không
        self.assertEqual(recs, [])

    def test_submit_sends_all_fields_once(self):
        f = web.get("/phieu/4").forms[0]
        with self.assertRaises(ValueError):
            web.submit(f, {"ghi_chu": "x"})                          # hai nút, phải chọn
        with self.assertRaises(ValueError):
            web.submit(f, {"khong_co": 1}, button="Duyệt")
        dry = web.submit(f, {"ghi_chu": "đồng ý"}, button="Duyệt", dry=True)
        self.assertFalse([h for h in HITS if h[0] == "POST"])
        self.assertIn(("csrf", "z4"), dry["fields"])
        web.submit(f, {"ghi_chu": "đồng ý", "muc": "Thấp"}, button="Duyệt")
        sent = dict(urllib.parse.parse_qsl([h for h in HITS if h[0] == "POST"][0][2].decode()))
        self.assertEqual(sent, {"csrf": "z4", "ghi_chu": "đồng ý", "muc": "1", "gap": "co", "nut": "duyet"})
        with self.assertRaises(RuntimeError):
            web.submit(f, {"ghi_chu": "đồng ý", "muc": "Thấp"}, button="Duyệt")
        self.assertEqual(sum(h[0] == "POST" for h in HITS), 1)

    def test_new_cookie_is_kept_and_not_sent_elsewhere(self):
        web.submit(web.get("/phieu/5").forms[0], button="Duyệt")
        self.assertEqual(HITS[-1][2], "session=moi")                 # trang sau chuyển hướng đã dùng phiên mới
        web.get("/phieu")
        self.assertEqual(HITS[-1][2], "session=moi")
        web.get(f"http://localhost:{self.srv.server_port}/phieu")
        self.assertIsNone(HITS[-1][2])

    def test_rejected_write_is_reported(self):
        f = web.get("/phieu/6").forms[0]
        f.action = f.action.replace("duyet", "loi")
        self.assertEqual(web.submit(f, button="Duyệt").status, 422)
        self.assertEqual(json.loads(open(web.LEDGER, encoding="utf-8").read().splitlines()[-1])["status"], 422)

    def posts(self):
        return [h for h in HITS if h[0] == "POST"]

    def test_redirected_write_is_delivered_inside_the_site_only(self):
        p = web.post_json("/api/luu", {"a": 1})
        self.assertEqual((p.status, p.json), (200, {"ok": True}))
        self.assertEqual([(x[1], x[2]) for x in self.posts()], [("/api/luu", b'{"a": 1}'), ("/api/luu/", b'{"a": 1}')])
        HITS.clear()
        p = web.post_json("/api/ngoai", {"a": 2})
        self.assertEqual(p.status, 308)
        self.assertEqual([x[1] for x in self.posts()], ["/api/ngoai"])
        self.assertEqual(json.loads(open(web.LEDGER, encoding="utf-8").read().splitlines()[-1])["status"], 308)
        web.post_json("/api/ngoai", {"a": 2})                        # chưa giao được thì không bị coi là đã ghi

    def test_lost_answer_blocks_a_blind_second_write(self):
        with self.assertRaises(Exception):
            web.post_json("/api/mat", {"a": 1})
        with self.assertRaisesRegex(RuntimeError, "may have been applied"):
            web.post_json("/api/mat", {"a": 1})
        self.assertEqual(len(self.posts()), 1)
        self.assertIsNone(json.loads(open(web.LEDGER, encoding="utf-8").read().splitlines()[-1])["status"])

    def test_partial_success_is_shown_and_not_sent_again(self):
        code = "from web import *\npost_json('/api/mot-phan', {'a': 1})\nprint('{}')"
        r = sp.run(["python3", "-c", code], capture_output=True, text=True, env=os.environ | {"PYTHONPATH": "/tmp/.hx"})
        self.assertEqual(r.stdout, "{}\n")                           # câu trả lời ra stderr, không lẫn vào tệp kết quả của script
        self.assertIn('"failed": 1', r.stderr)
        with self.assertRaisesRegex(RuntimeError, "failed"):
            web.post_json("/api/mot-phan", {"a": 1})

    def test_multiple_select_and_button_with_its_own_target(self):
        f = web.get("/nhieu").forms[0]
        self.assertEqual(f.fields, {"nhom": ["a", "c"]})
        with self.assertRaises(ValueError):
            web.submit(f)                                            # hai nút gửi tới hai nơi, phải chọn
        web.submit(f, button="Khóa")
        self.assertEqual(self.posts()[-1][1:], ("/nhieu/khoa", b"nhom=a&nhom=c"))
        web.submit(f, {"nhom": ["B", "c"], "trong": "Z"}, button="Lưu")
        self.assertEqual(self.posts()[-1][1:], ("/nhieu/luu", b"nhom=b&nhom=c&trong=z"))
        with self.assertRaises(ValueError):
            web.submit(f, {"nhom": ["khong"]}, button="Lưu")

    def test_tour_does_not_open_action_links(self):
        web.config(f"http://127.0.0.1:{self.srv.server_port}/hanh-dong", "session=cu")
        text, recs, _, _ = tour()
        self.assertFalse([h for h in HITS if h[1].endswith("/duyet")])
        self.assertTrue([h for h in HITS if h[1] == "/phe-duyet"])
        self.assertEqual([r["path"] for r in recs], ["/phieu/1", "/phieu/2"])

    def test_crawl_follows_the_same_table(self):
        self.assertEqual([r["Mã"] for r in web.crawl("/hai-bang")], ["X-1", "X-2", "X-3", "X-4", "X-5"])

    def test_one_hanging_page_does_not_lose_the_rest(self):
        """Trang treo, trang nhỏ giọt và trang đứt giữa chừng: phần còn lại vẫn được đọc, chỗ thiếu được nói ra."""
        web.config(f"http://127.0.0.1:{self.srv.server_port}/tram", "session=cu")
        t0 = time.time()
        with mock.patch.object(web, "PAGE_S", 1.0):
            text, recs, _, t = tour()
        self.assertLess(time.time() - t0, 12)
        self.assertIn("danh sách phê duyệt", text)
        self.assertEqual(len(recs), 25)
        left = text.split("NOT READ BY THIS SURVEY:")[1]
        for x in ("/treo", "/nho-giot", "/dut", "/khong-co"):
            self.assertIn(x, left)
        self.assertIsNone(web._cap[0])                                       # lệnh của model sau đó không bị trần này

    def test_total_time_is_bounded_and_the_rest_is_named(self):
        web.config(f"http://127.0.0.1:{self.srv.server_port}/cham", "session=cu")
        t0 = time.time()
        with mock.patch.object(web, "TOUR_S", 5):
            text, recs, _, t = tour()
        self.assertLess(time.time() - t0, 8)
        self.assertIn("survey time is up", text)
        self.assertIn("trang chậm 1", text)

    def test_cards_without_a_table_are_records_too(self):
        web.config(f"http://127.0.0.1:{self.srv.server_port}/the", "session=cu")
        text, recs, asked, _ = tour()
        self.assertEqual([r["path"] for r in recs], [f"/phieu/{i}" for i in range(1, 7)])
        self.assertIn('the 6 addresses of one form labelled like "P-1" linked from /the', asked[0])

    def test_what_was_refused_is_not_asked_again_from_another_page(self):
        web.config(f"http://127.0.0.1:{self.srv.server_port}/gia-han", "session=cu")
        text, recs, asked, _ = tour(lambda says: [i for i, x in enumerate(says) if "+7" not in x])
        self.assertEqual(sum("+7" in x for x in asked), 1)
        self.assertFalse([h for h in HITS if "gh=" in h[1]])
        left = text.split("NOT OPENED BY THIS SURVEY")[1]                    # model chính được biết mục nào bị để lại, để không mở nhầm cho biết
        self.assertIn("+7", left)
        self.assertNotIn("NOT OPENED BY THIS SURVEY", tour()[0])

    def test_the_words_before_a_link_go_with_it(self):
        web.config(f"http://127.0.0.1:{self.srv.server_port}/sao", "session=cu")
        _, _, asked, _ = tour(lambda says: [])
        self.assertIn('the page "Tiếp" /goi?so=9 (after the words "Đang gọi số 8.")', asked)
        self.assertTrue([x for x in asked if "/hai-long?sao=1" in x and 'after the words "Mức hài lòng:"' in x])
        self.assertIn('the page "Nội quy" /noi-quy', asked)
        web.config(f"http://127.0.0.1:{self.srv.server_port}/chuyen", "session=cu")
        self.assertIn("danh sách phê duyệt", tour(lambda says: [])[0])
        self.assertIn("[this page forwards to](http", web.get("/chuyen").text)

    def test_old_pages_made_of_frames(self):
        web.config(f"http://127.0.0.1:{self.srv.server_port}/khung", "session=cu")
        text, recs, asked, _ = tour()
        self.assertIn("frame chinh", " ".join(asked))
        self.assertIn("danh sách phê duyệt", text)

    def test_the_start_page_is_not_offered_again(self):
        web.config(f"http://127.0.0.1:{self.srv.server_port}", "session=cu")
        text, recs, asked, _ = tour()
        self.assertEqual([x for x in asked if '" /' in x and x.endswith(" /")], [])
        self.assertEqual([h[1] for h in HITS].count("/"), 1)

    def test_pages_without_room_are_named(self):
        t = web.Tour()
        t.pages += [(f"http://x/{i}", web.Page(200, f"http://x/{i}", "text/html", f"<p>{'dài ' * 180}</p>".encode())) for i in range(9)]
        text = t.card()[0]
        self.assertIn("Read but not shown here for lack of room", text)
        self.assertIn("http://x/8", text)

    def test_single_page_app(self):
        web.config(f"http://127.0.0.1:{self.srv.server_port}/spa", "session=cu")
        text, recs, asked, _ = tour(lambda says: [i for i, x in enumerate(says) if "dong-bo" not in x])
        self.assertEqual(len(recs), 3)
        self.assertEqual(recs[2]["json"]["ghi_chu"], "chi tiết 3")
        self.assertIn("all 3 items", text)
        self.assertIn("POST /api/don/<id>/duyet", text)
        self.assertFalse([h for h in HITS if "dong-bo" in h[1]])
        self.assertIn("/api/dong-bo", " ".join(asked))

    def test_app_written_inside_the_page(self):
        web.config(f"http://127.0.0.1:{self.srv.server_port}/spa2", "session=cu")
        text, recs, asked, _ = tour()
        self.assertEqual(len(recs), 3)

    def run_py(self, code):
        r = sp.run(["python3", "-c", "from web import *\n" + code], capture_output=True, text=True, env=dict(os.environ, PYTHONPATH=os.path.dirname(web.__file__)), cwd="/tmp")
        return r.stdout, r.stderr

    def test_what_crawl_leaves_out_is_said_beside_the_rows(self):
        out, err = self.run_py("import json; print(json.dumps(crawl('/tong')))")
        self.assertEqual(len(json.loads(out)), 3)                            # đầu ra chuẩn vẫn là JSON sạch
        self.assertIn("3 rows from 2 page(s)", err)
        for x in ("Tổng: 57 đơn", "Xem 54 đơn cũ", "Kho Bắc"):
            self.assertIn(x, err)
        self.assertNotIn("T-1", err)
        self.assertIn("chốt sổ ngày 5", err)                                 # chỉ có ở trang cuối
        out, err = self.run_py("print(len(crawl('/api/link')))")
        self.assertIn("X-Total-Count: 45", err)

    def test_many_crawls_do_not_flood_the_output(self):
        out, err = self.run_py("[crawl('/tong') for _ in range(60)]; print('KET QUA')")
        self.assertLess(len(err), 4000)
        self.assertEqual(open(web.REST, encoding="utf-8").read().count("[crawl /tong: 3 rows"), 60)
        self.assertIn(web.REST, err)

    def test_upload(self):
        open("/tmp/w/hồ sơ.txt", "w", encoding="utf-8").write("nội dung tệp")
        web.submit(web.get("/tai-len").forms[0], {"ten": "a", "tep": "/tmp/w/hồ sơ.txt"})
        b = [h for h in HITS if h[0] == "POST"][0][2].decode()
        self.assertIn('name="tep"; filename="hồ sơ.txt"', b)
        self.assertIn("nội dung tệp", b)


def pdf(n):
    """PDF nhỏ nhất có n trang chữ."""
    text = b"BT /F1 40 Tf 60 700 Td (Trang) Tj ET"
    obj = [b"<</Type/Catalog/Pages 2 0 R>>", b"<</Type/Pages/Count %d/Kids[%s]>>" % (n, b" ".join(b"%d 0 R" % (5 + i) for i in range(n))),
           b"<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>", b"<</Length %d>>stream\n%s\nendstream" % (len(text), text)]
    obj += [b"<</Type/Page/Parent 2 0 R/MediaBox[0 0 595 842]/Resources<</Font<</F1 3 0 R>>>>/Contents 4 0 R>>"] * n
    out, pos = b"%PDF-1.4\n", []
    for i, o in enumerate(obj, 1):
        pos.append(len(out))
        out += b"%d 0 obj%s endobj\n" % (i, o)
    at = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(obj) + 1) + b"".join(b"%010d 00000 n \n" % p for p in pos)
    return out + b"trailer<</Size %d/Root 1 0 R>>\nstartxref\n%d\n%%%%EOF" % (len(obj) + 1, at)


class ToolsTest(unittest.TestCase):
    def sh(self, *a):
        r = sp.run([str(x) for x in a], capture_output=True, text=True)
        return r.stdout + r.stderr, r.returncode

    def test_edit(self):
        open("/tmp/w/e.py", "w").write("a = 1\nb = 2\n")
        spec = lambda *e: json.dump({"path": "/tmp/w/e.py", "edits": [{"old": o, "new": n} for o, n in e]}, open("/tmp/w/e.json", "w"))
        spec(("a = 1", "a = 3"))
        self.assertEqual(self.sh("python3", "/tmp/.hx/edit.py", "/tmp/w/e.json")[1], 0)
        spec(("a = 3", "a = 4"), ("không có", "x"))
        self.assertEqual(self.sh("python3", "/tmp/.hx/edit.py", "/tmp/w/e.json")[1], 1)
        self.assertEqual(open("/tmp/w/e.py").read(), "a = 3\nb = 2\n")     # hỏng một đoạn thì không ghi gì

    def test_clip_keeps_head_tail_and_code_near_error(self):
        open("/tmp/w/x.py", "w").write("\n" * 5 + "print('a' * 20000)\nraise ValueError('hong')\n")
        self.sh("bash", "-c", "python3 /tmp/w/x.py > /tmp/w/x.txt 2>&1")
        s, _ = self.sh("python3", "/tmp/.hx/clip.py", "/tmp/w/x.txt", 3000)
        self.assertLess(len(s), 4500)
        self.assertIn("ValueError: hong", s)
        self.assertIn("raise ValueError", s)

    def test_pages(self):
        sp.run(["convert", "-size", "1240x1754", "xc:white", "-pointsize", "60", "-draw", "text 100,200 'ABC'", "/tmp/w/p1.png"], check=True)
        open("/tmp/w/p.pdf", "wb").write(pdf(2))
        json.dump(["/tmp/w/p.pdf", "/tmp/w/p.pdf#9", "/tmp/w/p1.png", "/tmp/w/khong.png", {"path": "/tmp/w/p1.png", "crop": [0, 0, 500, 200]}], open("/tmp/w/i.json", "w"))
        rows = [json.loads(x) for x in self.sh("python3", "/tmp/.hx/pages.py", "/tmp/w/i.json")[0].splitlines()]
        self.assertEqual(len(rows[0]["expect"]), 6)
        self.assertEqual([("error" in r) for r in rows[1:]], [False, False, True, False, True, False])
        self.assertEqual(rows[1]["kind"], "png")
        sp.run(["convert", "-size", "1240x1754", "xc:gray", "+noise", "Gaussian", "/tmp/w/hat.png"], check=True)                # trang scan có nhiễu hạt: gửi JPEG cho nhẹ
        json.dump(["/tmp/w/hat.png"], open("/tmp/w/i.json", "w"))
        r = json.loads(self.sh("python3", "/tmp/.hx/pages.py", "/tmp/w/i.json")[0].splitlines()[1])
        self.assertEqual((r["kind"], base64.b64decode(r["b64"])[:2]), ("jpeg", b"\xff\xd8"))
        sp.run(["convert", "-size", "1240x1754", "xc:gray", "+noise", "Gaussian", "-alpha", "set", "-region", "600x600+0+0", "-alpha", "transparent", "/tmp/w/trong.png"], check=True)      # nền trong suốt thành trắng, không thành đen
        r = json.loads(sp.run(["python3", "/tmp/.hx/pages.py", "/dev/stdin"], input=json.dumps(["/tmp/w/trong.png"]), capture_output=True, text=True).stdout.splitlines()[-1])
        dot = sp.run(["convert", "jpeg:-", "-crop", "1x1+100+100", "-format", "%[fx:u]", "info:"], input=base64.b64decode(r["b64"]), capture_output=True).stdout
        self.assertEqual((r["kind"], round(float(dot))), ("jpeg", 1))
        self.assertLess(len(r["b64"]), os.path.getsize("/tmp/w/hat.png") * 0.6 * 4 / 3)

    def test_one_bad_page_does_not_lose_the_others(self):
        import pages
        with mock.patch.object(pages, "draw", side_effect=lambda j: 1 / 0 if j[1] == 2 else {"label": pages.label_of(j)}):
            open("/tmp/w/q.pdf", "wb").write(pdf(3))
            rows = list(pages.render(["/tmp/w/q.pdf"]))
        self.assertEqual([r.get("error", "ok")[:4] for r in rows[1:]], ["ok", "Zero", "ok"])

    def test_screen_coordinates(self):
        """Tọa độ ngoài thang: không thao tác nào chạy. Bấm trượt: có ảnh quanh điểm bấm. Phóng to và lưới vẽ trên bản sao."""
        import gui
        png = sp.run(["convert", "-size", "1280x720", "xc:white", "-fill", "blue", "-draw", "rectangle 640,360 700,380", "png:-"], capture_output=True).stdout
        did = []

        class Fake:
            name, lag = "x", 0
            shot = staticmethod(lambda: png)
            click = staticmethod(lambda x, y, button=1, n=1: did.append((x, y)))

        def go(*acts):
            did.clear()
            out = io.StringIO()
            with mock.patch.object(gui, "backend", Fake), mock.patch.object(gui.time, "sleep"), contextlib.redirect_stdout(out):
                gui.main(list(acts))
            return [json.loads(x) for x in out.getvalue().splitlines()]
        r = go({"type": "click", "x": 100, "y": 100}, {"type": "click", "x": 1180, "y": 360})
        self.assertEqual(did, [])
        self.assertIn("x=922, y=500", r[0]["log"])
        self.assertIn("No action of this list", r[0]["log"])
        self.assertIn("FAILED", go({"type": "click", "x": -3, "y": 5})[0]["log"])
        r = go({"type": "click", "x": 0, "y": 0}, {"type": "click", "x": 1000, "y": 1000})
        self.assertEqual(did, [(0, 0), (1279, 719)])
        self.assertEqual([x.get("shot", "log")[:4] for x in r], ["log", "what", "fina"])
        r = go({"type": "click", "x": 5, "y": 5}, {"type": "wait", "seconds": 1}, {"type": "shot"})
        self.assertEqual([x.get("shot", "log")[:4] for x in r], ["log", "what", "fina"])      # thêm shot ở cuối vẫn phải thấy điểm bấm trượt
        r = go({"type": "shot", "box": [500, 500, 547, 528]}, {"type": "shot", "grid": True}, {"type": "shot", "box": [5, 5, 4, 9]})
        self.assertEqual((r[0]["w"], r[0]["h"]), (240, 80))
        blue = sp.run(["convert", "png:-", "-resize", "1x1!", "-format", "%[pixel:p{0,0}]", "info:"], input=base64.b64decode(r[0]["b64"]), capture_output=True).stdout.decode()
        self.assertRegex(blue, r"\(\s*[0-9.]+,\s*[0-9.]+,\s*2[0-9.]+")        # vùng phóng to đúng là ô màu xanh
        self.assertIn("grid", r[1]["shot"])
        self.assertIn("box must be", r[2]["log"])
        self.assertEqual(r[-1]["shot"], "final")

    def test_a_list_left_open_does_not_swallow_the_next_field(self):
        """Cú bấm trước, kể cả ở lần gọi trước, có thể đã mở một danh sách: `fill` bấm thêm một lần; `select` ở đúng ô đó bấm hai lần, ở ô khác thì nhìn màn hình rồi mới biết có phải bấm thêm. Không bao giờ dùng Escape."""
        import gui
        did = []

        class Fake(gui.Http):
            lag, shot = 0, staticmethod(lambda: struct.pack(">8xIIIII", 0, 0, 1000, 1000, len(did)))      # mỗi thao tác làm màn hình đổi

            def __init__(self): pass

            def act(self, **b): did.append(b["type"] + "".join(b.get("keys", [])) + str(b.get("y", "")))
        with mock.patch.object(gui, "backend", Fake), mock.patch.object(gui.time, "sleep"), contextlib.redirect_stdout(io.StringIO()):
            with contextlib.suppress(FileNotFoundError):
                os.remove(gui.LAST)
            f, c, s = (lambda y: {"type": "fill", "x": 1, "y": y, "text": "a"}), (lambda y: {"type": "click", "x": 1, "y": y}), (lambda y: {"type": "select", "x": 1, "y": y, "nth": 2})
            for acts, want in (([f(100), f(200), s(300), c(400)], ["click100", "keyctrla", "type", "click200", "keyctrla", "type", "click300", "keyhome", "keydown", "keyenter", "click400"]),
                               ([f(500), f(600), c(700)], ["click500", "click500", "keyctrla", "type", "click600", "keyctrla", "type", "click700"]),
                               ([s(700)], ["click700", "click700", "keyhome", "keydown", "keyenter"]), ([c(100), c(100), s(100)], ["click100"] * 3 + ["keyhome", "keydown", "keyenter"])):
                did.clear()
                gui.main(acts)
                self.assertEqual(did, want)
            for seen, n in ((True, 1), (False, 2)):
                did.clear()
                with mock.patch.object(gui, "grew", lambda *a: seen):
                    gui.main([c(100), s(500)])
                self.assertEqual(did, ["click100"] + ["click500"] * n + ["keyhome", "keydown", "keyenter"])
            a = sp.run(["convert", "-size", "400x300", "xc:white", "png:-"], capture_output=True).stdout
            b = gui.paint(a, "-fill", "black", "-draw", "rectangle 100,120 260,220")
            self.assertEqual([gui.grew(a, b, p) for p in ((150, 100), (150, 250), (20, 100), (150, 20))] + [gui.grew(a, a, (150, 100))], [True, True, False, False, False])

    def test_select_takes_the_nth_option_whatever_is_chosen_now(self):
        """Màn hình X11 thật với danh sách thả xuống của Tk: chọn theo thứ tự, không theo chỗ danh sách hiện ra."""
        import gui
        app = ("import tkinter as tk; from tkinter import ttk\nr = tk.Tk(); r.geometry('400x200+100+100'); c = ttk.Combobox(r, values=['một', 'hai', 'ba', 'bốn'], state='readonly'); c.set('ba'); c.place(x=20, y=20, width=200)\n"
               "e = ttk.Combobox(r, values=['X', 'Y', 'Z'], state='readonly'); e.set('X'); e.place(x=20, y=150, width=200); e.bind('<<ComboboxSelected>>', lambda _: open('/tmp/w/chon2', 'a').write(e.get() + '\\n'))\n"
               "c.bind('<<ComboboxSelected>>', lambda e: open('/tmp/w/chon', 'a').write(c.get() + '\\n')); open('/tmp/w/san_sang', 'w').close(); r.mainloop()")
        env = {**os.environ, "DISPLAY": ":57"}
        run = [sp.Popen(["Xvfb", ":57", "-screen", "0", "1000x500x24"], stderr=sp.DEVNULL)]
        time.sleep(0.8)
        run.append(sp.Popen([sys.executable, "-c", app], env=env))
        try:
            for _ in range(50):
                if os.path.exists("/tmp/w/san_sang"):
                    break
                time.sleep(0.1)
            time.sleep(0.3)
            json.dump({"kind": "x11"}, open(gui.CFG, "w"))
            r = sp.run([sys.executable, "/tmp/.hx/gui.py", "/dev/stdin"], input=json.dumps([{"type": "select", "x": 200, "y": 260, "nth": n} for n in (4, 1, 2)] + [{"type": "select", "x": 200, "y": 260, "nth": 0}]),
                               env=env, capture_output=True, text=True)
            self.assertEqual(open("/tmp/w/chon", encoding="utf-8").read().split(), ["bốn", "một", "hai"], r.stdout[:300] + r.stderr[-300:])
            self.assertIn("1-based", r.stdout)
            for acts in ([{"type": "click", "x": 200, "y": 260}], [{"type": "select", "x": 200, "y": 520, "nth": 3}]):      # danh sách trên còn mở khi chọn ở ô dưới
                sp.run([sys.executable, "/tmp/.hx/gui.py", "/dev/stdin"], input=json.dumps(acts), env=env, capture_output=True, text=True)
            self.assertEqual((open("/tmp/w/chon2", encoding="utf-8").read().split(), open("/tmp/w/chon", encoding="utf-8").read().split()[3:]), (["Z"], []))
        finally:
            for x in reversed(run):
                x.kill()

    def test_screen_service_that_starts_late(self):
        import gui
        import probe
        n = []

        class Late:
            @staticmethod
            def shot():
                n.append(1)
                if len(n) < 3:
                    raise ConnectionRefusedError("từ chối")
        with mock.patch.object(gui, "backend", Late), mock.patch.object(probe.time, "sleep"):
            self.assertEqual(probe.screen({"kind": "x11"}), "")
            self.assertEqual(len(n), 3)
        with mock.patch.object(gui, "backend", side_effect=OSError("hỏng")), mock.patch.object(probe.time, "sleep"):
            self.assertIn("hỏng", probe.screen({"kind": "x11"}))

    def test_probe_and_check(self):
        import openpyxl
        os.makedirs("/app/files", exist_ok=True)
        wb = openpyxl.Workbook()
        wb.active.append(["Mã", "Số"])
        wb.create_sheet("Ẩn").sheet_state = "hidden"
        wb.save("/app/files/a.xlsx")
        open("/app/files/b.csv", "wb").write("mã,tên\n1,Đỗ\n".encode("utf-8-sig"))
        open("/tmp/.hx/task.md", "w", encoding="utf-8").write("Đọc /app/files/a.xlsx rồi ghi /app/output/kq.json")
        d = json.loads(self.sh("python3", "/tmp/.hx/probe.py", "/tmp/.hx/task.md")[0].splitlines()[-1])
        self.assertIn("hidden", d["card"])
        self.assertIn("Đỗ", d["card"])
        self.assertEqual((d["gui"], d["site"], d["outputs"]), ("", "", ["/app/output/kq.json"]))
        open("/app/output/kq.json", "w").write("{hỏng")
        open("/app/files/b.csv", "a").write("x")
        open("/app/files/moi.txt", "w").write("x")
        c = json.loads(self.sh("python3", "/tmp/.hx/probe.py", "check")[0])
        self.assertEqual([b.split()[0] for b in c["bad"]], ["INVALID"])                     # hỏng là lỗi; đổi tệp nguồn là sự kiện, đúng sai tùy đề
        self.assertEqual(sorted(b.split()[0] for b in c["changed"]), ["ADDED", "MODIFIED"])
        self.assertEqual(c["sources"], "")
        again = json.loads(self.sh("python3", "/tmp/.hx/probe.py", "check")[0])
        open("/app/files/b.csv", "a").write("y")
        later = json.loads(self.sh("python3", "/tmp/.hx/probe.py", "check", "/tmp/.hx/task.md")[0])
        self.assertEqual(c["digest"], again["digest"])
        self.assertNotEqual(c["digest"], later["digest"])                                    # sửa tiếp trong tệp đã đổi cũng là trạng thái mới
        self.assertIn("changed by the worker, shown in their present state: /app/files/b.csv", later["sources"])

    def test_word_file_keeps_old_and_new_apart(self):
        import probe
        r = lambda t, pr="": f"<w:r>{f'<w:rPr>{pr}</w:rPr>' if pr else ''}<w:t xml:space=\"preserve\">{t}</w:t></w:r>"
        body = ("<w:p>" + r("Hạn mức ") + '<w:del w:id="1" w:author="a"><w:r><w:delText>5</w:delText></w:r><w:r><w:delText>00</w:delText></w:r></w:del><w:ins w:id="2">' + r("700") + "</w:ins>" + r(" đồng") + "</w:p>"
                "<w:p>" + r("cũ 1", "<w:strike/>") + r("5%", '<w:strike w:val="true"/>') + r(" mới 20%", '<w:strike w:val="0"/>') + r("nháp", "<w:vanish/>") + '<w:r><w:footnoteReference w:id="3"/></w:r></w:p>'
                "<w:tbl><w:tr><w:tc><w:p>" + r("A &lt; B") + "</w:p></w:tc><w:tc><w:p>" + r("x") + '</w:p></w:tc></w:tr></w:tbl><w:p><w:pPr><w:numPr><w:ilvl w:val=\"0\"/></w:numPr><w:rPr><w:del w:id="9"/></w:rPr></w:pPr>' + r("Khoản cuối")
                + '<w:r><w:sym w:font="Wingdings" w:char="F0FE"/></w:r><w:r><w:instrText> PAGE </w:instrText></w:r></w:p>')
        with zipfile.ZipFile("/tmp/w/a.docx", "w") as z:
            z.writestr("word/document.xml", f"<w:document><w:body>{body}</w:body></w:document>")
            z.writestr("word/footnotes.xml", '<w:footnotes><w:footnote w:id="3"><w:p>' + r("Không áp dụng cho kho B") + "</w:p></w:footnote></w:footnotes>")
            z.writestr("word/header1.xml", "<w:hdr><w:p></w:p></w:hdr>")
        t = probe.docx_text("/tmp/w/a.docx")
        for x in ("Hạn mức [deleted: 500]700 đồng", "[struck: cũ 15%] mới 20%[hidden: nháp][footnote 3]", "A < B | x |", "Khoản cuối[symbol F0FE]", "[footnote 3] Không áp dụng cho kho B", "automatic paragraph numbers"):
            self.assertIn(x, t)
        self.assertNotIn("header1", t)
        self.assertNotIn("PAGE", t)

    def test_sheet_says_what_is_cut_hidden_or_struck(self):
        import openpyxl, probe
        from openpyxl.styles import Font
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.append(["x" * 60, "15", *range(30)])
        ws["B1"].font = Font(strike=True)
        ws.column_dimensions["C"].hidden = True
        wb.save("/tmp/w/b.xlsx")
        t = probe.xlsx_text("/tmp/w/b.xlsx")
        for x in ("…[+15]", "struck_through=['B1']", "hidden_columns(by number)=['3-3']", "more columns]"):
            self.assertIn(x, t)

    def test_unread_files_are_named(self):
        import probe
        with zipfile.ZipFile("/tmp/w/c.zip", "w") as z:
            z.writestr("a", "b")
        out = []
        probe.show_docs(["/tmp/w/c.zip"], "", out, [], 9000)
        self.assertIn("/tmp/w/c.zip", out[-1])

    def test_check_gives_long_extracts_to_the_auditor(self):
        os.makedirs("/app/files", exist_ok=True)
        open("/app/files/dai.csv", "w", encoding="utf-8").write("ma,ten\n" + "".join(f"KH-{i:03d},Tên số {i}\n" for i in range(200)))
        open("/tmp/.hx/task.md", "w", encoding="utf-8").write("Đọc /app/files/dai.csv")
        d = json.loads(self.sh("python3", "/tmp/.hx/probe.py", "/tmp/.hx/task.md")[0].splitlines()[-1])
        self.assertNotIn("KH-150", d["card"])
        c = json.loads(self.sh("python3", "/tmp/.hx/probe.py", "check", "/tmp/.hx/task.md")[0])
        self.assertIn("KH-150", c["sources"])
        self.assertLess(len(c["sources"]), 28000)


if __name__ == "__main__":
    unittest.main()
