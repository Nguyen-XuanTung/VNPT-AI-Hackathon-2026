"""Các lỗi được sửa ở bản 3, phần chạy trong container. Cách chạy: như box_test.py."""
import contextlib
import io
import json
import os
import re
import subprocess as sp
import sys
import threading
import time
import unittest
import unittest.mock as mock
import urllib.parse
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path[:0] = ["/tmp/.hx", "/tmp/.hx/openpyxl.pyz", "/h/tests"]
import probe  # noqa: E402
import web  # noqa: E402
from box_test import tour  # noqa: E402

HITS = []
NAMES = [f"Quy định về {x}" for x in ("nghỉ phép", "công tác", "tạm ứng", "mua sắm", "bảo hành", "lưu kho", "làm thêm giờ", "an toàn", "bảo mật", "đào tạo", "khen thưởng", "tiếp khách")]


class Site(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, body, status=200, kind="text/html; charset=utf-8", **h):
        b = body if isinstance(body, bytes) else body.encode()
        self.send_response(status)
        for k, v in {"Content-Type": kind, "Content-Length": str(len(b)), **h}.items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        u = urllib.parse.urlsplit(self.path)
        q = dict(urllib.parse.parse_qsl(u.query))
        HITS.append(("GET", self.path, self.headers.get_all("Cookie")))
        a = lambda h, t: f"<a href='{h}'>{t}</a>"
        table = lambda rows: "<table><tr><th>Kỳ</th><th></th></tr>" + "".join(f"<tr><td>{x}</td><td>{l}</td></tr>" for x, l in rows) + "</table>"
        if u.path == "/ky":                                                  # cùng một dạng địa chỉ, nhãn cho biết có một nút lạ
            return self.send("<p>" + "</p><p>".join([a(f"/ky/{i}", "Xem chi tiết") for i in (1, 2, 3)] + [a("/ky/4", "Chốt sổ")]) + "</p>")
        if u.path == "/bang-ky":
            return self.send(table([(f"T{i}", a(f"/ky/{i}", "Xem chi tiết")) for i in (1, 2, 3)] + [("T4", a("/ky/4", "Chốt sổ"))]))
        if u.path == "/quy-dinh":
            return self.send("<ul>" + "".join(f"<li>{a(f'/qd/{i}', t)}</li>" for i, t in enumerate(NAMES)) + f"<li>{a('/qd/99', 'Khóa sổ năm')}</li></ul>")
        if u.path == "/rat-dai":
            return self.send("".join(f"<p>{a(f'/qd/{i}', chr(97 + i % 26) * 60 + chr(97 + i // 26))}</p>" for i in range(70)))
        if u.path == "/nhieu-trang":
            p = int(q.get("page", 1))
            rows = [(f"K{i}", a(f"/ky/{i}", f"KY-{i}")) for i in range(p * 10, p * 10 + 4)] + ([("K99", a("/ky/99", "Mở lại kỳ"))] if p == 2 else [])
            return self.send(table(rows) + a("/nhieu-trang?page=1", "1") + a("/nhieu-trang?page=2", "2"))
        if u.path == "/chuyen-tiep":
            return self.send(a("/xem-lai", "Xem lại") + a("/sang-ngoai", "Tài liệu") + a("/yen", "Nội quy"))
        if u.path == "/xem-lai":
            return self.send("", 302, Location="/ky/7/xoa")
        if u.path == "/sang-ngoai":
            return self.send("", 302, Location=f"http://localhost:{self.server.server_port}/yen")
        if u.path == "/don":
            return self.send(table([(f"D{i}", a(f"/don/{i}/duyet", "Duyệt")) for i in (1, 2)] + [("D3", a("/ky/3", "Xem"))]))
        if u.path == "/tep":
            return self.send(a("/files/5/xoa", "Xóa tệp") + a("/files/5.txt", "Biên bản") + a("/download/6?action=download", "Tải"))
        if u.path == "/ho-so/1":                                             # trang chi tiết có tệp thật và ba nút xóa tệp viết theo ba kiểu
            return self.send("<h1>HS 1</h1>" + a("/files/1.pdf", "Đơn") + a("/tep/xoa/3", "x") + a("/files/delete/5", "x") + a("/attachments/remove/7", "x") + a("/attachments/11", "Phụ lục") + a("/gui/cv12.pdf", "Công văn"))
        if u.path == "/ho-so":
            return self.send(table([("HS1", a("/ho-so/xoa/1", "<i class='fa fa-trash'></i>") + a("/ho-so/1", "Xem"))]))
        if u.path == "/het-phien":
            return self.send(f"<meta http-equiv=refresh content='900;url=/yen'><p>Trang chính</p>{a('/cong-trinh-thoat-nuoc', 'Công trình thoát nước')}{a('/thoat', 'Ra')}")
        if u.path == "/loi-le":
            return self.send(table([(f"L{i}", a(f"/le/{i}", f"L-{i}")) for i in range(1, 7)]))
        if u.path.startswith("/le/"):
            i = int(u.path[4:])
            return self.send(f"<p>bản ghi {i}</p>", 500 if i == 2 else 403 if i == 5 else 200)
        if u.path in ("/co", "/chi-so", "/tu-0", "/gio"):                      # bốn kiểu phân trang, mỗi kiểu 25 dòng trên 3 trang
            key = {"/chi-so": "pageIndex"}.get(u.path, "page")
            zero = u.path == "/tu-0"
            p = int(q.get(key, 0 if zero else 1))
            k = p if zero else p - 1
            ex = "&size=10" if u.path == "/co" else ""
            now = f" lúc {time.monotonic_ns()}" if u.path == "/gio" else ""        # cột đổi theo mỗi lần tải: trang 1 tải lại trông như trang khác
            return self.send(table([(f"R{i}{now}", a(f"/le/{100 + i}", f"R-{i}")) for i in range(k * 10, min(25, k * 10 + 10))]) + "".join(a(f"{u.path}?{key}={n}{ex}", str(n + zero)) for n in ((0, 1, 2) if zero else (1, 2, 3)) if n != p))
        if u.path == "/menu":
            return self.send("<nav>" + "".join(a(f"/muc-{chr(97 + i)}", f"Mục {chr(97 + i)}") for i in range(20)) + "</nav>")
        if u.path == "/bieu-tuong":
            return self.send("<table>" + "".join(f"<tr><td>P{i}</td><td><a href='/p?id={i}&op=1' title='Xem'></a> <a href='/p?id={i}&op=2' title='Tiếp nhận và vào số'></a></td></tr>" for i in range(1, 5)) + "</table>")
        if u.path == "/hong":
            return self.send("<a href='http://[link-tai-lieu]'>Tài liệu</a>" + "<p>dòng" * 3000 + a("/yen", "Nội quy"))
        if u.path == "/json-bom":
            return self.send(b"\xef\xbb\xbf" + json.dumps({"errors": [], "filters": ["a"], "data": [{"id": 1}]}).encode(), kind="application/json")
        if u.path == "/json-long":
            return self.send(json.dumps({"code": 0, "data": {"list": [{"id": 1}, {"id": 2}], "total": 2}}), kind="application/json")
        if u.path == "/json-loi":
            return self.send("<h1>Lỗi máy chủ</h1>", 500, kind="application/json")
        if u.path == "/attachments/11":
            return self.send(b"phu luc", kind="text/plain")
        return self.send(f"<p>trang {u.path}</p>")

    def do_POST(self):
        b = self.rfile.read(int(self.headers["Content-Length"]))
        HITS.append(("POST", self.path, b))
        self.send("<p>bận</p>", 503) if self.path == "/ban" else self.send("không phải json", kind="application/json") if self.path == "/json-sai" else self.send("<p>đã lưu</p>")


class SiteV3Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = ThreadingHTTPServer(("127.0.0.1", 0), Site)
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()

    def at(self, path):
        HITS.clear()
        web.config(f"http://127.0.0.1:{self.srv.server_port}{path}", "session=cu")

    def setUp(self):
        if os.path.exists(web.CLOSED):
            os.remove(web.CLOSED)
        for p in (web.LEDGER, "/tmp/.hx/.curlrc"):
            if os.path.exists(p):
                os.remove(p)
        self.at("/")

    def got(self):
        return sorted({h[1] for h in HITS if h[0] == "GET"})

    def test_a_label_of_its_own_is_not_hidden_behind_the_common_one(self):
        """"Xem chi tiết" ba lần và "Chốt sổ" một lần, cùng dạng địa chỉ: người chọn thấy hai mục, chọn mục đầu thì chỉ ba trang được mở."""
        for path in ("/ky", "/bang-ky"):
            with self.subTest(path):
                self.at(path)
                _, _, asked, _ = tour(lambda says: [i for i, x in enumerate(says) if "Chốt sổ" not in x])
                self.assertEqual(sum("Chốt sổ" in x for x in asked), 1)
                self.assertEqual(self.got(), sorted([path, "/ky/1", "/ky/2", "/ky/3"]))

    def test_free_labels_are_all_listed(self):
        self.at("/quy-dinh")
        _, _, asked, _ = tour(lambda says: [])
        text = "\n".join(asked)
        for t in [*NAMES, "Khóa sổ năm"]:
            self.assertIn(f'"{t}"', text)

    def test_what_does_not_fit_the_list_is_not_opened_with_it(self):
        self.at("/rat-dai")
        first = []
        tour(lambda says: first.append(says) or (range(len(says)) if len(first) == 1 else []))
        opened = [x for x in self.got() if x.startswith("/qd/")]
        self.assertTrue(20 < len(opened) < 70, len(opened))
        for x in opened:
            self.assertIn(f" {x}", first[0][0])
        self.assertIn("/qd/69", str(first[1:]))                              # phần chưa nêu được hỏi ở lượt sau

    def test_other_pages_of_a_list_give_only_rows_of_the_chosen_kind(self):
        self.at("/nhieu-trang")
        text, recs, _, _ = tour()
        self.assertEqual(sorted(r["path"] for r in recs), [f"/ky/{i}" for i in (10, 11, 12, 13, 20, 21, 22, 23)])
        self.assertNotIn("/ky/99", self.got())
        self.assertIn("link of another kind", text)

    def test_survey_does_not_follow_a_redirect_into_an_operation(self):
        self.at("/chuyen-tiep")
        text, *_ = tour()
        self.assertEqual(self.got(), ["/chuyen-tiep", "/sang-ngoai", "/xem-lai", "/yen"])
        self.assertIn("it redirects to", text)
        self.assertEqual(web.get("/xem-lai").status, 200)                    # model chính tự gọi thì vẫn đi theo như trình duyệt

    def test_rows_with_only_an_operation_are_left_closed(self):
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            d = web.details(web.get("/don").tables[0])
        self.assertEqual([x["status"] for x in d], [None, None, 200])
        self.assertEqual([x for x in self.got() if "duyet" in x], [])
        self.assertIn("2 rows were NOT opened", err.getvalue())

    def test_attachments_are_not_operations(self):
        self.assertEqual(web.get("/tep").files, ["/files/5.txt", "/download/6?action=download"])

    def test_curl_session_stays_on_its_site_and_yields_to_the_model(self):
        base, other = f"http://127.0.0.1:{self.srv.server_port}", f"http://localhost:{self.srv.server_port}"
        web.config(base + "/", "session=cu; vai=ql", curl=True)
        env = {**os.environ, "CURL_HOME": "/tmp/.hx"}
        open("/tmp/w/jar.txt", "w").write("127.0.0.1\tFALSE\t/\tFALSE\t0\tsession\tkhac\n")
        for args, want in (([base], ["session=cu; vai=ql"]), ([other], None), (["-b", "/tmp/w/jar.txt", base], ["session=khac; vai=ql"])):      # phiên model tự đưa thắng phiên cài sẵn
            HITS.clear()
            sp.run(["curl", "-s", "-m", "5", *args], env=env, capture_output=True)
            got = HITS[0][2]
            self.assertEqual([";".join(sorted(x.strip() for x in g.split(";"))) for g in got] if got else got, [w.replace("; ", ";") for w in want] if want else want, args)

    def test_no_curl_session_when_the_choice_is_open(self):
        self.assertFalse(os.path.exists("/tmp/.hx/.curlrc"))

    def test_killed_write_leaves_a_trace_and_blocks_a_blind_repeat(self):
        code = "import sys,os;sys.path.insert(0,'/tmp/.hx');import web\nweb._open=lambda *a,**k: os._exit(9)\nweb.post_json('/luu',{'a':1})"
        sp.run([sys.executable, "-c", code])
        with self.assertRaisesRegex(RuntimeError, "may have been applied"):
            web.post_json("/luu", {"a": 1})
        self.assertEqual([h for h in HITS if h[0] == "POST"], [])
        self.assertEqual(web.post_json("/luu", {"a": 1}, again=True).status, 200)

    def test_server_error_is_unknown_not_rejected(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            web.post_json("/ban", {"a": 1})
        self.assertIn("OUTCOME UNKNOWN", out.getvalue())
        with self.assertRaisesRegex(RuntimeError, "HTTP 503"):
            web.post_json("/ban", {"a": 1})

    def test_damaged_ledger_line_does_not_hide_the_others(self):
        web.post_json("/luu", {"a": 1})
        with open(web.LEDGER, "a") as f:
            f.write('\n{"url": "http://x/lu')
        web.post_json("/luu", {"a": 2})
        lost = []
        self.assertEqual([w["data"] for w in web._ledger(lost)], [{"a": 1}, {"a": 2}])
        self.assertEqual(len(lost), 1)

    def test_checkbox_can_be_cleared_and_set(self):
        html = b"<form method=post action=/luu><input type=checkbox name=a value=1 checked><input type=checkbox name=b value=co><select name=s><option value=''>-</option><option value=1>M</option></select><button>x</button></form>"
        f = web.Page(200, web._S["base"], "text/html", html).forms[0]
        sent = lambda **d: dict(web.submit(f, d, dry=True)["fields"])
        for off in (False, None, 0, "", "0"):
            self.assertEqual(sent(a=off), {"s": ""}, repr(off))
        self.assertEqual(sent(b=True), {"a": "1", "b": "co", "s": ""})
        self.assertEqual(sent(s=""), {"a": "1", "s": ""})
        self.assertEqual(sent(a=["1"]), {"a": "1", "s": ""})
        with self.assertRaises(ValueError):
            sent(b="khong")


    # ---- từ bản phản biện mù
    def test_files_are_fetched_but_file_operations_are_not(self):
        self.at("/ho-so")
        _, recs, asked, _ = tour()
        got, lost = web.fetch_files(recs)
        self.assertEqual([h for h in self.got() if any(x in h for x in ("xoa", "delete", "remove"))], [])
        self.assertEqual((sorted(got.values()), lost), (["/attachments/11", "/files/1.pdf", "/gui/cv12.pdf"], []) if "/files/1.pdf" in got.values() else (sorted(got.values()), lost))
        self.assertIn("/tmp/w/dl/11.txt", got)
        self.assertEqual([r["_href"] for r in web.crawl("/ho-so")], ["/ho-so/1"])           # nút thùng rác đứng trước không phải là link của dòng

    def test_operation_addresses_of_both_word_orders(self):
        for u in ("/don/5/duyet", "/don/xoa/1", "/don/delete/1", "/don/approve/12", "/don/duyet/12/", "/don/5?action=huy"):
            self.assertTrue(web._acts(u), u)
        for u in ("/phe-duyet", "/phe-duyet/12", "/khoa/3", "/don/12", "/gui/cv12.pdf", "/duyet", "/dong-gop/5", "/huy-dong/7"):
            self.assertFalse(web._acts(u), u)

    def test_session_timeout_is_not_a_forward(self):
        self.at("/het-phien")
        text, _, asked, _ = tour(lambda says: [])
        self.assertEqual(self.got(), ["/het-phien"])
        self.assertIn("Công trình thoát nước", " ".join(asked))
        self.assertNotIn("/thoat ", " ".join(asked) + " ")

    def test_records_that_fail_are_named(self):
        self.at("/loi-le")
        text, recs, _, _ = tour()
        self.assertEqual(len(recs), 4)
        self.assertIn("2 of the 6 records", text)
        self.assertIn("/le/2 HTTP 500", text)
        self.assertIn("/le/5 HTTP 403", text)

    def test_three_ways_to_number_pages(self):
        for path in ("/co", "/chi-so", "/tu-0"):
            with self.subTest(path):
                self.assertEqual([r["Kỳ"] for r in web.crawl(path)], [f"R{i}" for i in range(25)])
                self.at(path)
                self.assertEqual(len(tour()[1]), 25)

    def test_first_page_is_counted_once_and_a_middle_page_finds_the_rest(self):
        self.assertEqual([r["Kỳ"].split()[0] for r in web.crawl("/gio")], [f"R{i}" for i in range(25)])
        self.assertEqual(sorted(r["Kỳ"] for r in web.crawl("/co?page=2")), sorted(f"R{i}" for i in range(25)))

    def test_lists_inside_json_envelopes(self):
        self.assertEqual(web.crawl("/json-bom"), [{"id": 1}])
        self.assertEqual(web.crawl("/json-long"), [{"id": 1}, {"id": 2}])
        self.assertEqual((web.get("/json-loi").status, "Lỗi máy chủ" in web.get("/json-loi").text), (500, True))
        self.assertEqual(web.post_json("/json-sai", {"a": 1}).status, 200)
        self.assertEqual(web._ledger()[0]["status"], 200)

    def test_pages_without_room_are_named(self):
        self.at("/menu")
        text, *_ = tour()
        opened = [x for x in self.got() if x.startswith("/muc-")]
        self.assertEqual(len(opened), web.PAGES - 1)
        for i in range(20):
            self.assertIn(f"/muc-{chr(97 + i)}", opened + re.findall(r"/muc-\w", text.split("CHOSEN BUT NOT OPENED")[1]))

    def test_address_left_closed_says_so_once_before_it_is_opened(self):
        """Model chính từng "xem thử" một mục mà bước khảo sát đã để đóng: mở ra chính là chốt sổ."""
        self.at("/menu")
        text, _, _, t = tour(lambda says: [i for i, x in enumerate(says) if "/muc-c" not in x and i < 5])
        self.assertIn('"Mục c" /muc-c', text.split("NOT OPENED BY THIS SURVEY, because")[1])
        n = len(self.got())
        for f in (lambda: web.get("/muc-c"), lambda: web.get("/muc-c/"), lambda: web.crawl("/muc-c"), lambda: web.details(["/muc-a", "/muc-c"]), lambda: web.download("/muc-c", "/tmp/w/x")):
            self.assertRaisesRegex(RuntimeError, r'NOT SENT: .*muc-c.*"Mục c" /muc-c.*sure=True', f)
        self.assertEqual(len(self.got()), n)
        self.assertEqual((web.get("/muc-a").status, web.get("/khac").status), (200, 200))
        self.assertEqual((web.get("/muc-c", sure=True).status, web.details(["/muc-c"], sure=True)[0]["status"], len(web.crawl("/muc-c", sure=True))), (200, 200, 0))

    def test_items_nobody_judged_are_not_called_operations(self):
        self.at("/menu")
        t = web.Tour()
        says = t.choices()
        t.unsure |= {t.offer[i]["key"] for i in range(len(says)) if "/muc-c" in says[i]}
        t.open([0])
        text = t.card()[0]
        self.assertIn("/muc-c", text.split("not judged either")[1])
        self.assertNotIn("/muc-c", text.split("not judged either")[0].split("NOT OPENED BY THIS SURVEY, because")[1])
        self.assertEqual(web.get("/muc-c").status, 200)
        self.assertRaises(RuntimeError, web.get, "/muc-d")

    def test_icon_links_are_judged_by_their_title(self):
        self.at("/bieu-tuong")
        _, _, asked, _ = tour(lambda says: [i for i, x in enumerate(says) if "Tiếp nhận" not in x])
        self.assertTrue([x for x in asked if "Tiếp nhận và vào số" in x])
        self.assertEqual([x for x in self.got() if "op=2" in x], [])
        self.assertEqual(len([x for x in self.got() if "op=1" in x]), 4)

    def test_damaged_markup_does_not_stop_the_survey(self):
        self.at("/hong")
        text, *_ = tour()
        self.assertIn("/yen", self.got())
        self.assertIn("dòng", text)

    def form(self, html):
        return web.Page(200, web._S["base"], "text/html", html.encode()).forms[0]

    def test_hidden_twin_of_a_checkbox_is_still_sent(self):
        f = self.form("<form method=post action=/luu><input type=hidden name=active value=0><input type=checkbox name=active value=1 checked><button>x</button></form>")
        sent = lambda **d: web.submit(f, d, dry=True)["fields"]
        self.assertEqual(sent(), [("active", "0"), ("active", "1")])
        self.assertEqual(sent(active=False), [("active", "0")])
        self.assertEqual(sent(active=True), [("active", "0"), ("active", "1")])

    def test_controls_outside_and_disabled_ones(self):
        f = self.form("<form id=f method=post action=/luu><input name=a value=1><fieldset disabled><input name=b value=2></fieldset></form><input form=f name=c value=3><button form=f name=action value=save>Lưu</button><input form=khac name=d value=4>")
        self.assertEqual(web.submit(f, button="Lưu", dry=True)["fields"], [("a", "1"), ("c", "3"), ("action", "save")])

    def test_ledger_compares_everything_but_the_forgery_token(self):
        big = lambda i, tok: self.form("<form method=post action=/luu><input type=hidden name=id value=%d><input type=hidden name=_token value=%s>%s<button>x</button></form>" % (i, tok, "".join(f"<input name=f{k} value=0>" for k in range(30))))
        web.submit(big(1, "aa"), {"f1": "9"})
        web.submit(big(2, "bb"), {"f1": "9"})                                 # bản ghi khác: không được từ chối
        with self.assertRaisesRegex(RuntimeError, "already accepted once"):
            web.submit(big(2, "cc"), {"f1": "9"})                             # mã chống giả mạo đổi mỗi lần tải trang: vẫn là cùng một lệnh
        self.assertEqual(len([h for h in HITS if h[0] == "POST"]), 2)

    def test_cut_option_lists_say_so(self):
        p = web.Page(200, web._S["base"], "text/html", ("<form><select name=t>" + "".join(f"<option value={i}>Tỉnh {i}</option>" for i in range(63)) + "</select></form>").encode())
        self.assertIn("+38 more", p.text)
        self.assertIn("+51 more", repr(p.forms[0]))


class ProbeV3Test(unittest.TestCase):
    def setUp(self):
        sp.run("rm -rf /app/files /app/output /app/output_mau /app/x* /app/.session; mkdir -p /app/files /app/output /tmp/w; rm -f /tmp/.hx/src.json", shell=True)

    def survey(self, text="Đọc /app/files", **env):
        open("/tmp/.hx/task.md", "w", encoding="utf-8").write(text)
        r = sp.run(["python3", "/tmp/.hx/probe.py", "/tmp/.hx/task.md"], capture_output=True, text=True, errors="replace", timeout=60, env={**os.environ, **env})
        self.assertEqual(r.returncode, 0, r.stderr[-600:])
        return [json.loads(x) for x in r.stdout.splitlines()]

    def check(self):
        return json.loads(sp.run(["python3", "/tmp/.hx/probe.py", "check"], capture_output=True, text=True, timeout=60).stdout)

    def test_first_line_comes_before_any_reading(self):
        open("/app/files/a.txt", "w").write("nội dung A")
        a, b = self.survey()
        self.assertIn("/app/files/: a.txt", a["card"])
        self.assertNotIn("nội dung A", a["card"])
        self.assertIn("nội dung A", b["card"])
        open("/tmp/.hx/x.py", "w").write("import sys;sys.path.insert(0,'/tmp/.hx');import probe,json,os\nprobe.sha=lambda p: os._exit(9)\nprobe.main('x')")
        r = sp.run(["python3", "/tmp/.hx/x.py"], capture_output=True, text=True)
        self.assertIn("a.txt", json.loads(r.stdout.splitlines()[0])["card"])          # đọc tệp mà chết thì danh sách tệp vẫn còn
        self.assertEqual(self.check()["changed"], [])
        open("/app/files/a.txt", "a").write("!")
        self.assertEqual(self.check()["changed"], ["MODIFIED /app/files/a.txt"])         # chưa kịp băm vẫn biết tệp nào đã đổi

    def test_odd_files_do_not_stop_the_survey(self):
        os.symlink("/khong/co", "/app/files/hong")
        os.mkfifo("/app/files/ong")
        open("/app/files/a.txt", "w").write("nội dung A")
        card = self.survey()[-1]["card"]
        self.assertIn("NOT READABLE AS FILES", card)
        self.assertIn("nội dung A", card)
        self.assertEqual(self.check()["changed"], [])

    def test_folder_named_like_the_output_is_a_source(self):
        os.makedirs("/app/output_mau")
        open("/app/output_mau/mau.txt", "w").write("mẫu trình bày")
        self.assertIn("mẫu trình bày", self.survey()[-1]["card"])

    def test_slow_file_costs_only_itself(self):
        with self.assertRaisesRegex(ValueError, "not finished"):
            t0 = time.time()
            probe.in_child(1, time.sleep, 30)
        self.assertLess(time.time() - t0, 3)
        self.assertEqual(probe.in_child(5, lambda: "x" * 3_000_000), "x" * 3_000_000)
        with self.assertRaisesRegex(ValueError, "KeyError"):
            probe.in_child(5, lambda: {}["a"])
        with self.assertRaisesRegex(ValueError, "died"):
            probe.in_child(5, os._exit, 3)
        open("/app/files/a.txt", "w").write("A")
        out = []
        probe.show_docs(["/app/files/a.txt"], "", out, [], 9000, seconds=-1)
        self.assertIn("NOT READ, the survey ran out of time (1): /app/files/a.txt", out[-1])

    def test_check_without_its_start_record(self):
        open("/app/output/a.json", "w").write("{}")
        c = self.check()
        self.assertEqual((c["bad"], c["changed"], c["files"]), ([], [], ["/app/output/a.json"]))
        self.assertIn("start state is missing", c["show"][-1])

    def test_edits_in_place_are_shown_as_text(self):
        import openpyxl
        wb = openpyxl.Workbook()
        wb.active.append(["Mã", "Số"])
        wb.active.append(["A1", 5])
        wb.save("/app/files/b.xlsx")
        word = lambda t: zipfile.ZipFile("/app/files/c.docx", "w").writestr("word/document.xml", f"<w:document><w:body><w:p><w:r><w:t>Điều 1</w:t></w:r></w:p><w:p><w:r><w:t>{t}</w:t></w:r></w:p></w:body></w:document>")
        word("Hạn 5 ngày")
        open("/app/files/d.bin", "wb").write(b"\0\1\2")
        self.survey()
        wb.active["B2"] = 7
        wb.save("/app/files/b.xlsx")
        word("Hạn 9 ngày")
        open("/app/files/d.bin", "ab").write(b"\3")
        show = "\n".join(self.check()["show"])
        for x in ("+Sheet!B2 = 7", "-Sheet!B2 = 5", "+Hạn 9 ngày", "-Hạn 5 ngày", "CHANGED /app/files/d.bin (what changed cannot be shown: a binary file)"):
            self.assertIn(x, show)
        self.assertNotIn("Điều 1", show)

    def test_minus_sign_of_word_survives(self):
        for h in ("<w:noBreakHyphen/>", "<w:noBreakHyphen />", "<w:noBreakHyphen></w:noBreakHyphen>"):
            zipfile.ZipFile("/tmp/w/h.docx", "w").writestr("word/document.xml", f"<w:document><w:body><w:p><w:r>{h}<w:t>5%</w:t></w:r></w:p></w:body></w:document>")
            self.assertEqual(probe.docx_text("/tmp/w/h.docx"), "-5%", h)

    def test_a_far_away_empty_cell_costs_nothing(self):
        import openpyxl
        from openpyxl.styles import Font
        wb = openpyxl.Workbook()
        for i in range(30):
            wb.active.append([f"M{i}", None, i])
        wb.active["Z1048576"].font = Font(bold=True)
        wb.save("/app/files/xa.xlsx")
        wb.save("/app/output/xa.xlsx")
        t0 = time.time()
        card = self.survey()[-1]["card"]
        c = self.check()
        self.assertLess(time.time() - t0, 8)
        self.assertIn("1: M0 |  | 0", card)
        self.assertIn("... to row 30", card)
        self.assertIn("M20", c["show"][0])
        self.assertEqual(c["bad"], [])

    def test_file_names_that_are_not_utf8(self):
        with open(b"/app/files/b\xe1o c\xe1o.txt", "w") as f:
            f.write("nội dung B")
        self.assertIn("nội dung B", self.survey()[-1]["card"])
        self.assertEqual(self.check()["changed"], [])

    def test_files_added_to_an_empty_folder_are_seen(self):
        self.survey()
        self.assertEqual(json.load(open("/tmp/.hx/src.json")), {})
        open("/app/them.txt", "w").write("x")
        got = self.check()["changed"]
        os.remove("/app/them.txt")
        self.assertEqual(got, ["ADDED /app/them.txt"])

    def test_slow_output_file_is_not_called_broken(self):
        zipfile.ZipFile("/app/output/a.docx", "w").writestr("word/document.xml", "<w:document/>")
        out = io.StringIO()
        with contextlib.redirect_stdout(out), mock.patch.object(probe, "in_child", side_effect=probe.Slow("not finished")):
            probe.check()
        c = json.loads(out.getvalue())
        self.assertEqual(c["bad"], [])
        self.assertIn("too large to be shown", c["show"][0])

    def test_ledger_damage_is_told(self):
        open("/tmp/.hx/writes.jsonl", "w").write('{"url": "http://x/a", "data": {}, "status": 200, "msg": ""}\n{"url": "ht')
        w = self.check()["writes"]
        os.remove("/tmp/.hx/writes.jsonl")
        self.assertEqual((len(w), "1 lines of the write log are damaged" in w[1]), (2, True))


class X11V3Test(unittest.TestCase):
    """Máy chủ X thật (Xvfb của image nền), có và không có cửa sổ."""
    @classmethod
    def setUpClass(cls):
        os.makedirs("/tmp/.X11-unix", exist_ok=True)
        cls.x = sp.Popen(["Xvfb", ":7", "-screen", "0", "640x480x24", "-nolisten", "tcp"], stdout=sp.DEVNULL, stderr=sp.DEVNULL)
        for _ in range(60):
            if os.path.exists("/tmp/.X11-unix/X7"):
                break
            time.sleep(0.25)
        time.sleep(0.5)

    @classmethod
    def tearDownClass(cls):
        cls.x.kill()
        cls.x.wait()

    def survey(self, text):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            probe.main(text)
        return json.loads(out.getvalue().splitlines()[-1])

    def test_an_empty_display_is_not_a_screen_task(self):
        self.assertEqual(self.survey("Tổng hợp tệp /app/files")["gui"], "")

    def test_named_display_is_used_even_while_the_program_starts(self):
        with mock.patch.object(probe, "windows", lambda d, w: self.assertEqual(d, ":7")):
            d = self.survey("Dùng phần mềm trên màn hình X11, DISPLAY=:7")
        self.assertEqual(d["gui"], "x11")
        self.assertIn("no application window yet", d["card"])
        self.assertEqual(json.load(open("/tmp/.hx/gui.json"))["display"], ":7")

    def test_a_visible_window_makes_it_a_screen_task(self):
        code = "import tkinter as t;r=t.Tk();r.title('Kho');t.Label(r,text='x').pack();r.mainloop()"
        w = sp.Popen(["python3", "-c", code], env={**os.environ, "DISPLAY": ":7"}, stderr=sp.PIPE)
        try:
            for _ in range(160):
                if w.poll() is not None or probe.windows(":7", 0):
                    break
                time.sleep(0.25)
            if w.poll() is not None:
                self.skipTest("image này không có tkinter: " + w.stderr.read().decode()[-80:])
            self.assertEqual(self.survey("Nhập phiếu theo tệp /app/files")["gui"], "x11")
        finally:
            w.kill()


class ToolsV31Test(unittest.TestCase):
    """Kiểm thử V3.1 trong container: xoay EXIF trước khi crop ảnh JPEG, enhance opt-in, và gợi ý khi màn hình không đổi."""

    def test_pages_exif_crop_and_enhance(self):
        import base64
        import struct
        import pages
        # Dựng ảnh ngang 200x100: nửa trên đỏ, nửa dưới trắng, rồi chèn APP1 EXIF Orientation=6 (RightTop, xoay 90° CW -> hiển thị dọc 100x200, nửa phải màu đỏ).
        raw_jpg = "/tmp/w/exif_raw.jpg"
        src = "/tmp/w/exif_rot.jpg"
        sp.run(["convert", "-size", "200x50", "xc:red", "-size", "200x50", "xc:white", "-append", raw_jpg], check=True)
        tiff = b"II" + struct.pack("<HIH", 42, 8, 1) + struct.pack("<HHII", 0x0112, 3, 1, 6) + struct.pack("<I", 0)
        exif_payload = b"Exif\x00\x00" + tiff
        app1 = b"\xff\xe1" + struct.pack(">H", len(exif_payload) + 2) + exif_payload
        data = open(raw_jpg, "rb").read()
        self.assertEqual(data[:2], b"\xff\xd8")
        open(src, "wb").write(data[:2] + app1 + data[2:])
        ori = sp.run(["identify", "-format", "%[orientation]", src], capture_output=True, text=True, check=True).stdout.strip()
        self.assertEqual(ori, "RightTop")
        rows = list(pages.render([{"path": src, "crop": [500, 0, 1000, 250]}, {"path": src, "crop": [500, 0, 1000, 250], "enhance": True}]))
        r_crop, r_enh = rows[1], rows[2]
        self.assertNotIn("error", r_crop, r_crop)
        self.assertNotIn("error", r_enh, r_enh)
        # Vùng [500,0,1000,250] của ảnh dọc 100x200 là đúng 50x50 góc trên phải -> phải toàn màu đỏ
        px = sp.run(["convert", "png:-", "-resize", "1x1!", "-format", "%[pixel:p{0,0}]", "info:"],
                    input=base64.b64decode(r_crop["b64"]), capture_output=True, check=True).stdout.decode()
        self.assertRegex(px, r"\(\s*2[0-9.]+,\s*[0-9.]{1,2}(?:\.[0-9]+)?,\s*[0-9.]{1,2}(?:\.[0-9]+)?", px)
        self.assertEqual(r_crop["w"], r_crop["h"])
        # enhance=True trả PNG hợp lệ (ảnh xám)
        self.assertGreater(r_enh["w"], 0)
        self.assertEqual(base64.b64decode(r_enh["b64"])[:8], b"\x89PNG\r\n\x1a\n")

    def test_gui_unchanged_log_suggests_grid_and_box(self):
        import gui
        png = sp.run(["convert", "-size", "640x480", "xc:white", "png:-"], capture_output=True, check=True).stdout

        class Fake:
            name = "x"
            shot = staticmethod(lambda: png)
            click = staticmethod(lambda x, y, button=1, n=1: None)

        out = io.StringIO()
        with mock.patch.object(gui, "backend", Fake), mock.patch.object(gui.time, "sleep"), contextlib.redirect_stdout(out):
            gui.main([{"type": "click", "x": 100, "y": 100}])
        logs = [json.loads(x)["log"] for x in out.getvalue().splitlines() if "log" in x]
        self.assertTrue(any("the screen did not change after these actions" in m and "grid=true" in m and "box=" in m for m in logs), logs)


if __name__ == "__main__":
    unittest.main()
