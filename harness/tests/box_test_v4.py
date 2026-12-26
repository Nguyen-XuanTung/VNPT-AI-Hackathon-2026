"""V4, trong image nền của BTC: lệnh của model ở nhiệm vụ màn hình không có mạng và không mở được tệp riêng của phần mềm."""
import base64
import contextlib
import io
import json
import os
import re
import shutil
import socket
import subprocess as sp
import sys
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest import mock

import probe

CFG = "/tmp/.hx/cage.json"


def cage(cmd, hide=("/opt/kho",), **kw):
    open("/tmp/.hx/c1.sh", "w").write(cmd)
    cfg = "cfg=" + base64.b64encode(json.dumps({"net": False, "hide": list(hide)}).encode()).decode()
    r = sp.run(["python3", "/tmp/.hx/cage.py", cfg, "bash", "/tmp/.hx/c1.sh"], capture_output=True, text=True, timeout=90, cwd="/tmp", **kw)
    return r.returncode, r.stdout + r.stderr


class CageV4Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.makedirs("/opt/kho/anh", exist_ok=True)
        os.makedirs("/app/files", exist_ok=True)
        open("/opt/kho/data.json", "w").write("bí mật")
        open("/opt/kho/anh/a.txt", "w").write("bí mật")
        open("/opt/khac.txt", "w").write("công khai")
        open("/app/files/a.txt", "w").write("công khai")
        cls.srv = socket.create_server(("127.0.0.1", 0))
        cls.port, cls.hits = cls.srv.getsockname()[1], []

        def serve():
            while True:
                try:
                    c, _ = cls.srv.accept()
                except OSError:
                    return
                cls.hits.append(1)
                c.close()
        threading.Thread(target=serve, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.close()
        shutil.rmtree("/opt/kho", ignore_errors=True)

    def test_no_road_to_the_network(self):
        p = self.port
        for c in (f"curl -sS -m 3 http://127.0.0.1:{p}/", f"wget -q -T 3 -t 1 http://127.0.0.1:{p}/", f"exec 3<>/dev/tcp/127.0.0.1/{p}", f"python3 -c 'import socket; socket.create_connection((\"127.0.0.1\",{p}),2)'",
                  f"python3 -c 'import urllib.request as u; u.urlopen(\"http://127.0.0.1:{p}/\",timeout=2)'", f"python3 -c 'import socket; socket.socket(socket.AF_INET6).connect((\"::ffff:127.0.0.1\",{p}))'",
                  f"perl -MIO::Socket::INET -e 'IO::Socket::INET->new(\"127.0.0.1:{p}\") or die'", f"setsid nohup bash -c 'exec 3<>/dev/tcp/127.0.0.1/{p}'; exit 3",
                  f"python3 -c 'import subprocess as s; s.run([\"curl\",\"-sS\",\"-m\",\"2\",\"http://127.0.0.1:{p}/\"],check=True)'",
                  f"python3 -c 'import ctypes; l=ctypes.CDLL(None,use_errno=True); import sys; sys.exit(0 if l.syscall(425,8,0)>=0 or l.syscall(0x40000029,2,1,0)>=0 else 5)'"):
            rc, out = cage(c)
            self.assertNotEqual(rc, 0, (c, out))
        self.assertEqual(self.hits, [])

    def test_the_files_of_the_program_stay_closed(self):
        os.symlink("/opt/kho/data.json", "/tmp/lien_ket")
        try:
            for c in ("cat /opt/kho/data.json", "cat /tmp/lien_ket", "cat /proc/1/root/opt/kho/data.json", "cd /opt/kho && cat data.json", "echo 1 > /opt/kho/data.json", "rm /opt/kho/data.json", "mv /opt/kho /opt/x", "cp /etc/passwd /opt/kho/moi",
                      "ln /opt/kho/data.json /tmp/cung", "python3 -c 'open(\"/opt/kho/anh/a.txt\").read()'", "truncate -s 0 /opt/kho/data.json", "sed -i s/a/b/ /opt/kho/data.json", "find /opt/kho -type f -exec cat {} + ; exit 3"):
                rc, out = cage(c)
                self.assertNotEqual(rc, 0, c)
                self.assertNotIn("bí mật", out, c)
        finally:
            os.remove("/tmp/lien_ket")
        self.assertEqual(open("/opt/kho/data.json").read(), "bí mật")
        self.assertEqual(sorted(os.listdir("/opt/kho")), ["anh", "data.json"])

    def test_ordinary_work_goes_on(self):
        rc, out = cage("""set -e
cat /app/files/a.txt /opt/khac.txt
mkdir -p /app/output/d /tmp/w; echo '{"a": 1}' > /tmp/w/r.json; mv /tmp/w/r.json /app/output/r.json; mv /app/output/r.json /app/output/d/r.json; jq .a /app/output/d/r.json
python3 - <<'X'
import json, os, tempfile, multiprocessing as mp, openpyxl
wb = openpyxl.Workbook(); wb.active['A1'] = 5; wb.save('/app/output/x.xlsx')
with mp.Pool(2) as p: print(sum(p.map(abs, [-1, -2])))
X
cd /tmp/w && soffice --headless --convert-to pdf /app/output/x.xlsx > /dev/null 2>&1; pdftotext x.pdf - | head -1
rm -r /app/output/d /app/output/x.xlsx; ps aux > /dev/null; exit 7""", env={**os.environ, "PYTHONPATH": "/tmp/.hx:/tmp/.hx/openpyxl.pyz"})
        self.assertEqual(rc, 7, out)
        for x in ("công khai", "3", "5"):
            self.assertIn(x, out)

    def test_the_model_cannot_open_its_own_cage(self):
        cage("echo '{\"net\": true, \"hide\": []}' > /tmp/.hx/cage.json")
        rc, out = cage(f"cat /opt/kho/data.json; exec 3<>/dev/tcp/127.0.0.1/{self.port}")
        self.assertNotIn("bí mật", out)
        self.assertNotEqual(rc, 0)
        with contextlib.suppress(FileNotFoundError):
            os.remove(CFG)

    def test_a_file_of_the_program_in_tmp_does_not_close_tmp(self):
        open("/tmp/kho.db", "w").write("bí mật")
        rc, out = cage("f=$(mktemp) && echo a > $f && cat > /tmp/x1 <<'X'\n" + "b" * 100_000 + "\nX\nwc -c < /tmp/x1", hide=("/tmp/kho.db", "/opt/kho"))
        self.assertEqual((rc, out.strip()), (0, "100001"))
        self.assertEqual(cage("cat /tmp/kho.db", hide=("/tmp/kho.db",))[0], 126)
        os.remove("/tmp/kho.db")

    def test_a_hidden_place_in_the_home_folder_leaves_office_work(self):
        os.makedirs("/root/.config/kho", exist_ok=True)
        try:
            rc, out = cage("mkdir -p /tmp/w && cd /tmp/w && echo 'xin,chao' > h.csv && soffice --headless --convert-to pdf h.csv > /dev/null 2>&1; pdftotext h.pdf -", hide=("/root/.config/kho",))
            self.assertIn("xin", out)
        finally:
            shutil.rmtree("/root/.config/kho")

    def test_x11_socket_still_answers(self):
        with contextlib.suppress(FileNotFoundError):
            os.remove("/tmp/s.sock")
        s = socket.socket(socket.AF_UNIX)
        s.bind("/tmp/s.sock")
        s.listen(1)
        self.assertEqual(cage("python3 -c 'import socket; socket.socket(socket.AF_UNIX).connect(\"/tmp/s.sock\")'")[0], 0)
        s.close()

    def test_a_kernel_without_these_features_falls_back_to_reading_the_command(self):
        code = "import sys; import cage; cage.no_network=lambda: False; cage.hide=lambda p: False; cage.main([sys.argv.pop(), 'bash','/tmp/.hx/c2.sh'])"
        os.makedirs("/tmp/w", exist_ok=True)
        open("/tmp/w/giau.py", "w").write("import socket")                   # mã được ghi ra tệp ở lượt trước
        open("/tmp/w/chay.sh", "w").write("python3 /tmp/w/giau.py")
        cfg = "cfg=" + base64.b64encode(json.dumps({"net": False, "hide": ["/opt/kho"]}).encode()).decode()
        for c, ran in (("curl http://a/", False), ("cat /opt/kho/data.json", False), ("echo chạy được", True), ("python3 -c 'import requests'", False), ("python3 /tmp/w/giau.py", False), ("cd /tmp/w && bash chay.sh", False)):
            open("/tmp/.hx/c2.sh", "w").write(c)
            r = sp.run(["python3", "-c", code, cfg], capture_output=True, text=True, cwd="/tmp/.hx")
            self.assertEqual((r.returncode == 126, "not run" in r.stdout), (not ran, not ran), (c, r.stdout, r.stderr))


class MadeV4Test(unittest.TestCase):
    """Các tệp nháp vừa được ghi và dạng của chúng, để model khỏi mở lại chỉ vì quên cấu trúc."""

    def test_files_written_by_the_last_command_are_described(self):
        os.makedirs("/tmp/w", exist_ok=True)
        with open("/tmp/w/cu.json", "w") as f:
            f.write("{}")
        os.utime("/tmp/w/cu.json", (1, 1))
        time.sleep(0.05)
        open("/tmp/.hx/c900.sh", "w").close()
        time.sleep(0.05)
        for n, x in (("ds.json", json.dumps([{"ma": "A", "con": {"x": [1, 2], "y": 1}}] * 3)), ("kq.json", json.dumps({"K-1": "GIU", "K-2": "KHOA"})), ("hong.json", "{"), ("a.csv", "ma;ten\n1;x\n"),
                     ("giai.py", "import json\njson.dump({}, open('/tmp/w/kq.json', 'w'))\nwb.save('/app/output/a.xlsx')\n"), ("o900.txt", "xong")):
            with open("/tmp/w/" + n, "w") as f:
                f.write(x)
        out = sp.run(["python3", "/tmp/.hx/clip.py", "/tmp/w/o900.txt", "5000", "/tmp/.hx/c900.sh"], capture_output=True, text=True).stdout
        self.assertTrue(out.startswith("xong\n\x1eMADE "), out)
        d = json.loads(out.split("\x1eMADE ")[1])
        self.assertEqual(d, {"/tmp/w/ds.json": 'list of 3, first: {"ma": "A", "con": {"x": "...", "y": 1}}', "/tmp/w/kq.json": 'dict of 2, first: "K-1": "GIU"', "/tmp/w/hong.json": "1 bytes", "/tmp/w/a.csv": "2 lines, first: ma;ten",
                             "/tmp/w/giai.py": "3 lines, writes /tmp/w/kq.json, /app/output/a.xlsx"})
        self.assertEqual(sp.run(["python3", "/tmp/.hx/clip.py", "/tmp/w/o900.txt", "5000"], capture_output=True, text=True).stdout, "xong")
        with open("/tmp/w/nua.json", "w") as f:                                # nửa một emoji, và một symlink hỏng: danh sách này không được làm lệnh của model trông như thất bại
            f.write('["\\ud83d"]')
        os.symlink("/khong/co", "/tmp/w/hong.txt")
        r = sp.run(["python3", "/tmp/.hx/clip.py", "/tmp/w/o900.txt", "5000", "/tmp/.hx/c900.sh"], capture_output=True, text=True)
        self.assertEqual((r.stderr, "/tmp/w/nua.json" in r.stdout), ("", True), r.stdout)
        for n in [*d, "/tmp/w/nua.json", "/tmp/w/hong.txt"]:
            os.remove(n)


class Shop(BaseHTTPRequestHandler):
    """Danh sách phiếu, trang chi tiết đổi sau khi duyệt."""
    state = {}

    def log_message(self, *a):
        pass

    def page(self, body, code=200):
        b = f"<html><body><nav><a href='/ds'>Danh sách</a></nav><main>{body}</main><footer>Công ty Mẫu</footer></body></html>".encode()
        self.send_response(code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        m = re.match(r"/phieu/(P-\d+)$", self.path)
        if m:
            k = m[1]
            return self.page(f"<h1>Phiếu {k}</h1><p>Trạng thái: {self.state.get(k, 'Chờ duyệt')}</p><p>Lịch sử: người lập {k} đã rút lại</p><form method=post action='/phieu/{k}/duyet'><input name=ly_do value=''><button>Duyệt</button></form>"
                             f"<form method=post action='/phieu/{k}/tra-lai'><input name=ly_do value=''><button>Trả lại</button></form>")
        if self.path.startswith("/don"):                                     # phân trang theo con trỏ
            at = int((re.search(r"tu=D-(\d+)", self.path) or [0, 201])[1])
            m = re.match(r"/don/(D-\d+)$", self.path)
            return self.page(f"<p>Đơn {m[1]}</p>") if m else self.page("<table><tr><th>Mã</th></tr>" + "".join(f"<tr><td><a href='/don/D-{i}'>D-{i}</a></td></tr>" for i in range(at, at + 4)) + "</table>"
                                                                       + (f"<a href='/don?tu=D-{at - 4}'>« Trang trước</a>" if at > 201 else "") + (f"<a href='/don?tu=D-{at + 4}'>Trang sau »</a>" if at < 209 else ""))
        if self.path.startswith("/goi"):                                     # "Tiếp" ở đây là một thao tác: gọi số tiếp theo
            return self.page("<table><tr><th>Quầy</th></tr><tr><td>Quầy A-1</td></tr></table><a href='/goi?so=9'>Tiếp</a>")
        self.page("<table><tr><th>Mã</th></tr>" + "".join(f"<tr><td><a href='/phieu/P-{i}'>P-{i}</a></td></tr>" for i in range(101, 107)) + "</table>")

    def do_POST(self):
        self.rfile.read(int(self.headers["Content-Length"]))
        k = self.path.split("/")[2]
        if self.path.endswith("/tra-lai"):
            return self.page(f"<p>Trả lại phiếu {k}?</p><form method=post action='/phieu/{k}/xac-nhan'><button>Xác nhận</button></form>")
        self.state[k] = "Đã trả lại" if self.path.endswith("/xac-nhan") else "Đã duyệt"
        self.page("Đã lưu")


class BehindV4Test(unittest.TestCase):
    """Người soát thấy trang gốc của từng bản ghi trước khi ghi, và các bản ghi cùng loại đã xem mà không ghi."""

    def setUp(self):
        for f in ("seen.jsonl", "writes.jsonl", "web.json", "closed.json", "each.json"):
            with contextlib.suppress(FileNotFoundError):
                os.remove("/tmp/.hx/" + f)
        Shop.state.clear()
        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), Shop)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        import web
        self.w = web
        web.config(f"http://127.0.0.1:{self.srv.server_port}/")

    def tearDown(self):
        self.srv.shutdown()
        self.srv.server_close()

    def test_written_and_unwritten_records(self):
        w = self.w
        with contextlib.redirect_stderr(io.StringIO()):
            recs = w.details(w.crawl("/ds"))
            self.assertEqual(len(recs), 6)
            for k in ("P-102", "P-105"):
                w.submit(w.get(f"/phieu/{k}").forms[0], {"ly_do": "đủ"})
                w.get(f"/phieu/{k}")
        t = w.behind()
        a, b = t.split("PAGES OF THE SAME KIND THAT WERE READ, WITH NO WRITE RECORDED:")
        self.assertEqual(re.findall(r"^\[(\S+)\]", a, re.M), ["/phieu/P-102", "/phieu/P-105"])
        self.assertEqual(sorted(re.findall(r"^\[(\S+)\]", b, re.M)), [f"/phieu/P-{i}" for i in (101, 103, 104, 106)])
        self.assertEqual((a.count("Chờ duyệt"), a.count("Đã duyệt"), a.count("đã rút lại")), (1, 0, 2))      # trạng thái trước khi ghi, không phải sau; dòng giống nhau ở mọi trang nêu một lần
        self.assertEqual(t.count("Công ty Mẫu"), 1)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            probe.check()
        self.assertIn("PAGES OF THE RECORDS", json.loads(out.getvalue())["behind"])

    def each(self, plan):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            ok = self.w.write_each(plan)
        return ok, out.getvalue()

    def test_a_whole_plan_is_written_and_checked_by_code(self):
        plan = [{"page": f"/phieu/P-{i}", "button": "Duyệt", "set": {"ly_do": "đủ"}, "expect": "Đã duyệt"} for i in (102, 105, 106)]
        ok, out = self.each(plan)
        self.assertTrue(ok, out)
        self.assertEqual((sorted(Shop.state), out.count("-> ")), (["P-102", "P-105", "P-106"], 3))
        self.assertIn("3 written and seen on their pages, 0 were already done by an earlier call, 0 not sent", out)
        ok, out = self.each([*plan, {**plan[0], "page": "/phieu/P-101"}])                     # gọi lại cả danh sách: chỉ mục mới được gửi
        self.assertIn("1 written and seen on their pages, 3 were already done", out)

    def test_a_plan_with_a_mistake_sends_nothing(self):
        good = {"page": "/phieu/P-102", "button": "Duyệt", "set": {"ly_do": "đủ"}}
        for bad in ({"page": "/phieu/P-105", "button": "Không có"}, {"page": "/phieu/P-105", "button": "Duyệt", "set": {"la": "1"}}, {"page": "/khong-co/P-9", "button": "Duyệt"}, {"trang": "/phieu/P-105"}, good):
            with self.assertRaisesRegex(ValueError, "NOTHING WAS SENT"):
                self.each([good, bad])
        self.assertEqual(Shop.state, {})

    def test_it_stops_at_the_first_surprise(self):
        plan = [{"page": f"/phieu/P-{i}", "button": "Duyệt", "expect": x} for i, x in ((102, "Đã duyệt"), (105, "Đã lưu kho"), (106, "Đã duyệt"))]
        ok, out = self.each(plan)
        self.assertFalse(ok)
        self.assertEqual(sorted(Shop.state), ["P-102", "P-105"])
        self.assertRegex(out, "STOPPED at item 2: the page changed, but 'Đã lưu kho' is not on it. The last answer of the site: 'Đã lưu'. 1 items were not sent")

    def test_a_second_form_that_asks_for_confirmation(self):
        plan = [{"page": f"/phieu/P-{i}", "button": "Trả lại", "expect": "Đã trả lại"} for i in (102, 105)]
        ok, out = self.each(plan)
        self.assertEqual((ok, Shop.state), (False, {}))
        self.assertIn("the page of the record did not change; the answer page still has buttons ['Xác nhận']", out)
        ok, out = self.each([{**x, "confirm": "Xác nhận"} for x in plan])                  # cùng form đầu được gửi lại, vì lần trước không đổi gì
        self.assertEqual((ok, Shop.state), (True, {"P-102": "Đã trả lại", "P-105": "Đã trả lại"}), out)

    def test_a_list_that_pages_by_cursor(self):
        w = self.w
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual([r["Mã"] for r in w.crawl("/don")], [f"D-{i}" for i in range(201, 213)])
        self.assertEqual((w._next(w.get("/don")).split("/")[-1], w._next(w.get("/don?tu=D-209")), w._next(w.get("/goi"))), ("don?tu=D-205", "", ""))
        w.config(f"http://127.0.0.1:{self.srv.server_port}/don")
        t = w.Tour()
        while says := t.choices():
            t.open(range(len(says)))
        text, recs = t.card()
        self.assertEqual(sorted(r["Mã"] for r in recs if r["Mã"].startswith("D-")), [f"D-{i}" for i in range(201, 213)])
        self.assertIn('the first one, without its text: {"Mã": "D-201"', text)
        self.assertEqual((text.count(t.fold), t.fold.startswith("== ")), (1, True))
        self.assertGreater(len(t.fold), 100)

    def test_a_dry_plan_sends_nothing(self):
        plan = [{"page": "/phieu/P-102", "button": "Duyệt", "dry": True}]
        self.assertEqual((self.each(plan)[0], Shop.state), (True, {}))
        self.assertEqual((self.each([{**plan[0], "dry": False}])[0], Shop.state), (True, {"P-102": "Đã duyệt"}))

    def test_numbers_that_only_look_alike(self):
        """Mã phiên bản trong địa chỉ và con số trong dữ liệu gửi không được nối nhầm lệnh ghi sang bản ghi khác."""
        w, t = self.w, time.time()

        def put(url, data, status=200):
            with open("/tmp/.hx/seen.jsonl", "w") as f:
                f.writelines(json.dumps({"ts": t + i / 10, "url": f"/api/v1/phieu/{i}", "text": f"phiếu {i}"}) + "\n" for i in (3, 7, 8, 9))
            with open("/tmp/.hx/writes.jsonl", "w") as f:
                f.write(json.dumps({"id": "a", "url": url, "data": data, "status": status, "msg": "", "ts": t + 5}) + "\n")
            x = w.behind()
            f = lambda a: re.findall(r"^\[/api/v1/phieu/(\d)\]", (x.split(a)[1].split("PAGES")[0] if a in x else ""), re.M)
            return f("WRITTEN TO, as they were before the write:"), f("it can be a coincidence):"), f("NO WRITE RECORDED:")
        self.assertEqual(put("http://a/api/v1/phieu/7/duyet", {}), (["7"], [], ["3", "8", "9"]))
        self.assertEqual(put("http://a/api/v1/phieu/7/duyet", {"so_ngay": 3}), (["7"], [], ["8", "9"]))
        self.assertEqual(put("http://a/api/v1/duyet", {"id": 7}), ([], ["7"], ["3", "8", "9"]))
        self.assertEqual(put("http://a/api/v1/duyet", {"id": 7, "so_ngay": 3}), ([], ["3", "7"], ["8", "9"]))
        self.assertEqual(put("http://a/api/v1/phieu/7/duyet", {}, 409), ([], [], []))

    def test_nothing_written(self):
        with contextlib.redirect_stderr(io.StringIO()):
            self.w.details(self.w.crawl("/ds"))
        self.assertEqual(self.w.behind().count("/phieu/P-"), 6)
        self.assertLess(len(self.w.behind()), 20_000)


APP = """import tkinter as t, json, os
d = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data.json')))
r = t.Tk(); r.title('Kho'); t.Label(r, text='x').pack(); r.mainloop()
"""


class PrivateV4Test(unittest.TestCase):
    """Tìm thư mục riêng của phần mềm đang chạy trên màn hình X11 thật."""
    @classmethod
    def setUpClass(cls):
        cls.x = sp.Popen(["Xvfb", ":8", "-screen", "0", "640x480x24", "-nolisten", "tcp"], stdout=sp.DEVNULL, stderr=sp.DEVNULL)
        for _ in range(60):
            if os.path.exists("/tmp/.X11-unix/X8"):
                break
            time.sleep(0.25)
        time.sleep(0.5)
        os.makedirs("/app/files", exist_ok=True)
        open("/app/files/quy_dinh.txt", "w").write("quy định")

    @classmethod
    def tearDownClass(cls):
        cls.x.kill()
        cls.x.wait()

    def run_app(self, d, text, cwd="/"):
        os.makedirs(d, exist_ok=True)
        open(f"{d}/app.py", "w").write(APP)
        open(f"{d}/data.json", "w").write("{}")
        w = sp.Popen(["python3", f"{d}/app.py"], env={**os.environ, "DISPLAY": ":8"}, cwd=cwd, stderr=sp.PIPE)
        try:
            for _ in range(100):
                if w.poll() is not None or probe.windows(":8", 0):
                    break
                time.sleep(0.2)
            self.assertIsNone(w.poll(), w.stderr.read() if w.poll() is not None else "")
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                probe.main(text)
            return json.loads(out.getvalue().splitlines()[-1]), json.load(open(CFG))
        finally:
            w.kill()
            w.wait()

    def tearDown(self):
        for d in ("/opt/kho", "/app/phan_mem", "/app/chung"):
            shutil.rmtree(d, ignore_errors=True)
        with contextlib.suppress(FileNotFoundError):
            os.remove(CFG)

    def test_a_program_outside_app(self):
        d, c = self.run_app("/opt/kho", "Phần mềm Kho đang mở trên màn hình X11 (DISPLAY=:8). Làm theo /app/files/quy_dinh.txt")
        self.assertEqual((d["gui"], c), ("x11", {"net": False, "hide": ["/opt/kho"]}))
        self.assertIn("quy định", d["card"])

    def test_a_program_inside_app_is_left_out_of_the_survey_and_of_the_final_check(self):
        d, c = self.run_app("/app/phan_mem", "Phần mềm Kho đang mở trên màn hình (DISPLAY=:8). Làm theo quy định trong /app/files")
        self.assertEqual(c["hide"], ["/app/phan_mem"])
        self.assertNotIn("phan_mem", d["card"])
        json.dump(c, open(CFG, "w"))
        open("/app/phan_mem/data.json", "w").write('{"moi": 1}')
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            probe.check()
        self.assertEqual(json.loads(out.getvalue())["changed"], [])

    def test_what_the_task_names_is_never_hidden(self):
        _, c = self.run_app("/app/chung", "Phần mềm trên DISPLAY=:8 đọc tệp /app/chung/data.json, hãy xem tệp đó")
        self.assertEqual(c["hide"], ["/app/chung/app.py"])

    def test_an_address_in_a_screen_task_opens_no_road(self):
        """Màn hình có thể chính là trình duyệt đang mở địa chỉ đó."""
        for text in ("Dùng phần mềm trên DISPLAY=:8 rồi nhập kết quả vào http://127.0.0.1:9/nhap", "Dùng phần mềm đang mở, dữ liệu lấy từ http://127.0.0.1:9/nhap"):
            d, c = self.run_app("/opt/kho", text)
            self.assertEqual((d["gui"], d["site"], c), ("x11", "", {"net": False, "hide": ["/opt/kho"]}))
            self.assertIn("only through what the screen shows", d["card"])

    def test_data_of_the_program_in_other_places(self):
        """Tệp dữ liệu chỉ mở khi cần nên không thấy qua /proc; chương trình chạy bằng -m; máy chủ nền không có DISPLAY."""
        made = ["/var/lib/kho", "/srv/data", "/usr/local/kho", "/home/nv/kho", "/root/.local/share/kho", "/data/kho"]
        for d in made:
            os.makedirs(d, exist_ok=True)
            open(d + "/kho.db", "w").write("x")
        open("/app/kho.sqlite", "w").write("x")
        open("/app/files/nguon.db", "w").write("x")
        os.makedirs("/work/goi/kho", exist_ok=True)
        open("/work/goi/kho/__main__.py", "w").write("import time; time.sleep(60)")
        server = sp.Popen(["python3", "-m", "kho"], cwd="/work/goi", env={k: v for k, v in os.environ.items() if k != "DISPLAY"})
        try:
            time.sleep(0.4)
            _, c = self.run_app("/opt/kho", "Phần mềm Kho mở trên màn hình. Quy định ở /app/files, mẫu ở /data/kho/kho.db")
            self.assertEqual(set(c["hide"]), {"/var/lib/kho", "/srv/data", "/usr/local/kho", "/home/nv", "/root/.local/share/kho", "/app/kho.sqlite", "/work/goi", "/opt/kho"})
        finally:
            server.kill()
            server.wait()
            for d in [*made, "/home/nv", "/work/goi", "/root/.local"]:
                shutil.rmtree(d, ignore_errors=True)
            os.remove("/app/kho.sqlite")
            os.remove("/app/files/nguon.db")

    def test_an_untouched_image_hides_nothing_else(self):
        _, c = self.run_app("/app/phan_mem", "Phần mềm trên DISPLAY=:8")
        self.assertEqual(c["hide"], ["/app/phan_mem"])


class Desk(BaseHTTPRequestHandler):
    """Danh sách dài phân trang theo con trỏ; quầy mà link "Tiếp" là gọi khách kế tiếp; phiếu chuyển sang trạng thái khác với điều người ghi chờ đợi."""
    total, delay, called, posts, state = 600, 0.0, [], [], {}

    def log_message(self, *a):
        pass

    def page(self, body, code=200):
        b = f"<html><body><main>{body}</main></body></html>".encode()
        self.send_response(code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        table = lambda at, n, d, x: "<table><tr><th>Mã</th></tr>" + "".join(f"<tr><td><a href='/{d}/{x}-{i}'>{x}-{i}</a></td></tr>" for i in range(at, at + n)) + "</table>"
        if self.path.startswith("/ds/") or self.path.startswith("/ve/"):
            return self.page(f"<p>Phiếu {self.path[4:]}</p>")
        if self.path.startswith("/ds"):
            time.sleep(self.delay)
            at, end = int((re.search(r"tu=D-(\d+)", self.path) or [0, 1000])[1]), 1000 + self.total
            return self.page(table(at, min(25, end - at), "ds", "D") + (f"<a href='/ds?tu=D-{at + 25}'>Trang sau</a>" if at + 25 < end else ""))
        if self.path.startswith("/quay"):
            if "goi=" in self.path:
                self.called.append(self.path)
            k = 114 + len(self.called)
            return self.page(table(k, 5, "ve", "A") + f"<a href='/quay?goi=A-{k}'>Tiếp</a>")
        if self.path == "/j/7":
            b = json.dumps({"status": "Đã duyệt", "allowed": []} if "7" in self.state else {"status": "Chờ duyệt", "allowed": ["Đã duyệt"]}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            return self.wfile.write(b)
        if self.path == "/p/9" and "9" in self.state:                        # ghi xong thì form cùng danh sách lựa chọn biến mất
            return self.page(f"<p>Trạng thái: {self.state['9']}</p>")
        if m := re.match(r"/p/(\d)$", self.path):
            return self.page(f"<p>Trạng thái: {self.state.get(m[1], 'Chờ duyệt')}</p><form method=post action='/p/{m[1]}/x'><select name=tt><option>Chờ duyệt</option><option>Đã duyệt</option></select><button>Lưu</button></form>")
        self.page("<a href='/ds'>Danh sách phiếu</a><a href='/quay'>Quầy tiếp dân</a>")

    def do_POST(self):
        self.rfile.read(int(self.headers["Content-Length"]))
        self.posts.append(self.path)
        self.state[self.path.split("/")[2]] = "Đã duyệt" if self.path.startswith(("/p/9", "/p/8")) else "Chờ duyệt cấp 2"
        self.page("Đã ghi nhận")


class SmallV4Test(unittest.TestCase):
    def test_a_turned_photo_is_cropped_the_way_it_is_seen(self):
        import pages
        sp.run(["convert", "-size", "400x200", "xc:white", "-orient", "RightTop", "/tmp/w/xoay.tiff"], check=True)
        r = pages.draw(("/tmp/w/xoay.tiff", None, [0, 0, 1000, 500], None))
        self.assertAlmostEqual(r["w"] / r["h"], 1.0, delta=0.02)             # nhìn thấy 200x400, nửa trên là 200x200

    def test_a_list_that_shows_late_is_not_clicked_shut(self):
        import gui
        for seen, clicks in (((2, 1, 1, 2), 1), ((2, 1, 1, 1, 1, 1, 1, 1, 2), 2), ((1, -1, -1, 2), 1), ((1, 2), 1)):
            b = mock.Mock(**{"name": "x11"})
            b.name, b.windows = "x11", mock.Mock(side_effect=[*seen, *[seen[-1]] * 9])
            with mock.patch.object(gui.time, "sleep"):
                gui.unfold(b, (300, 250), (300, 100) if seen[0] == 2 else None, 1280, 800)
            self.assertEqual(b.click.call_count, clicks, seen)


class DeskV4Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import web
        cls.w, cls.srv = web, ThreadingHTTPServer(("127.0.0.1", 0), Desk)
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()

    def setUp(self):
        Desk.called, Desk.posts, Desk.state, Desk.total, Desk.delay = [], [], {}, 600, 0.0
        for f in ("seen.jsonl", "writes.jsonl", "web.json", "closed.json", "each.json", "tour.pkl"):
            with contextlib.suppress(FileNotFoundError):
                os.remove("/tmp/.hx/" + f)
        self.w.config(f"http://127.0.0.1:{self.srv.server_port}/")

    def plan(self, *ids):
        return [{"page": f"/p/{i}", "button": "Lưu", "set": {"tt": "Đã duyệt"}, "expect": "Đã duyệt"} for i in ids]

    def survey(self, name):
        t = self.w.Tour()
        t.open([i for i, x in enumerate(t.choices()) if name in x])
        ask = t.choices()
        t.open([i for i, x in enumerate(ask) if "row links" in x])
        return t, ask

    def test_a_word_that_was_there_before_does_not_prove_the_write(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertFalse(self.w.write_each(self.plan(1, 2, 3)))
        self.assertEqual((len(Desk.posts), "no more often than before" in out.getvalue()), (1, True), out.getvalue())

    def test_a_plan_given_as_a_generator(self):
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertTrue(self.w.write_each(x for x in self.plan(8)))
        self.assertEqual(len(Desk.posts), 1)

    def test_the_options_that_leave_with_the_form_are_not_missed(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertTrue(self.w.write_each([*self.plan(9), {"page": "/j/7", "post": "/j/7", "json": {"x": 1}, "expect": "Đã duyệt"}]), out.getvalue())
        self.assertEqual(len(Desk.posts), 2)

    def test_next_customer_is_not_a_next_page(self):
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(len(self.w.crawl("/quay", limit=20)), 5)
        t, ask = self.survey("/quay")
        self.assertEqual(Desk.called, [])
        self.assertTrue([x for x in ask if "goi=A-114" in x and "row links" not in x], ask)
        _, ask = self.survey("/ds")
        self.assertTrue([x for x in ask if "row links" in x and "/ds?tu=D-1025" in x], ask)      # người chọn thấy địa chỉ sẽ được đi theo
        self.assertFalse([x for x in ask if x.startswith("the page") and "tu=" in x], ask)

    def test_a_long_or_slow_list_keeps_its_first_page(self):
        t, _ = self.survey("/ds")
        self.assertEqual(len(t.recs) + len(t.rest), 25)
        self.assertIn("rows or more", str(t.lists))
        Desk.total, Desk.delay = 4000, 0.3
        with mock.patch.object(self.w, "TOUR_S", 8):
            t, _ = self.survey("/ds")
        self.assertEqual(len(t.recs) + len(t.rest), 25)
        Desk.total, Desk.delay = 60, 0.0
        t, _ = self.survey("/ds")
        self.assertEqual((len(t.recs) + len(t.rest), "60 rows in total" in str(t.lists)), (60, True), t.lists)


class DialogV4Test(unittest.TestCase):
    """Tk thật trong Xvfb: hộp thoại đóng khi bấm Escape, có hai danh sách thả xuống."""
    APP = """
import tkinter as tk
from tkinter import ttk
log = lambda s: open('/tmp/w/log', 'a').write(s + '\\n')
r = tk.Tk(); r.geometry('1000x500+0+0')
lb = tk.Listbox(r); lb.place(x=20, y=20, width=960, height=460); [lb.insert('end', f'record {i}') for i in range(20)]
lb.bind('<Return>', lambda e: log('Return')); lb.bind('<Button-1>', lambda e: log('click'))
d = tk.Toplevel(r); d.geometry('500x300+200+100'); d.transient(r); d.bind('<Escape>', lambda e: (log('closed'), d.destroy()))
a = ttk.Combobox(d, values=['A1', 'A2', 'A3', 'A4'], state='readonly'); a.set('A1'); a.place(x=20, y=20, width=200)
b = ttk.Combobox(d, values=['B1', 'B2', 'B3', 'B4'], state='readonly'); b.set('B1'); b.place(x=20, y=200, width=200)
k = ttk.Checkbutton(d); k.place(x=300, y=20)
a.bind('<<ComboboxSelected>>', lambda e: log(a.get())); b.bind('<<ComboboxSelected>>', lambda e: log(b.get()))
r.update(); d.after(300, lambda: (d.focus_force(), d.update(), open('/tmp/w/ready', 'w').close())); r.mainloop()
"""

    def test_select_after_a_look_at_a_list(self):
        env = {**os.environ, "DISPLAY": ":61"}
        run = [sp.Popen(["Xvfb", ":61", "-screen", "0", "1000x500x24"], stderr=sp.DEVNULL)]
        time.sleep(1)
        with open("/tmp/.hx/gui.json", "w") as f:
            json.dump({"kind": "x11", "display": ":61"}, f)
        a, b, box = {"x": 320, "y": 260}, {"x": 320, "y": 620}, {"x": 508, "y": 260}
        click, sel, key = lambda p: {"type": "click", **p}, lambda p, n: {"type": "select", **p, "nth": n}, {"type": "key", "keys": ["Escape"]}
        try:
            for calls, want in (([[sel(b, 3)]], ["B3"]), ([[click(a)], [sel(a, 3)]], ["A3"]), ([[click(a)], [sel(b, 3)]], ["B3"]), ([[click(a), key], [sel(a, 3)]], ["A3"]),
                                ([[click(box)], [sel(a, 2), sel(b, 4)]], ["A2", "B4"]), ([[click(a), {"type": "shot"}, sel(a, 4)]], ["A4"]), ([[click(a)], [click(a)], [sel(a, 2)]], ["A2"])):
                for f in ("/tmp/w/log", "/tmp/w/ready", "/tmp/.hx/gui_last.json"):
                    with contextlib.suppress(FileNotFoundError):
                        os.remove(f)
                run.append(sp.Popen([sys.executable, "-c", self.APP], env=env))
                for _ in range(200):
                    if os.path.exists("/tmp/w/ready"):
                        break
                    time.sleep(0.1)
                time.sleep(0.8)
                for x in calls:
                    r = sp.run([sys.executable, "/tmp/.hx/gui.py", "/dev/stdin"], input=json.dumps(x), env=env, capture_output=True, text=True)
                time.sleep(0.3)
                got = open("/tmp/w/log").read().split() if os.path.exists("/tmp/w/log") else []
                self.assertEqual(got, want, (calls, r.stderr[-300:]))
                run.pop().kill()
        finally:
            for p in run:
                p.kill()
                p.wait()

    FIELD = """
import tkinter as tk
r = tk.Tk(); r.overrideredirect(True); r.geometry('1000x500+0+0')
e = tk.Entry(r, insertofftime=0); e.place(x=100, y=200, width=300, height=30)
k = tk.Button(r, text='Save', command=lambda: open('/tmp/w/saved', 'a').write(e.get() + '|')); k.place(x=600, y=400, width=100, height=40)
r.after(300, lambda: open('/tmp/w/ready', 'w').close()); r.mainloop()
"""

    def test_text_that_lands_in_no_field_stops_the_list_before_save(self):
        """Ô ở điểm ảnh y=215 (thang 430). Điền lệch xuống y=520 thì chữ không vào đâu: phải dừng trước nút lưu và cho xem chỗ vừa bấm. Ảnh trả về là 1000x1000."""
        env = {**os.environ, "DISPLAY": ":63"}
        run = [sp.Popen(["Xvfb", ":63", "-screen", "0", "1000x500x24"], stderr=sp.DEVNULL)]
        time.sleep(1)
        with open("/tmp/.hx/gui.json", "w") as f:
            json.dump({"kind": "x11", "display": ":63"}, f)
        for f in ("/tmp/w/saved", "/tmp/w/ready", "/tmp/.hx/gui_last.json"):
            with contextlib.suppress(FileNotFoundError):
                os.remove(f)
        run.append(sp.Popen([sys.executable, "-c", self.FIELD], env=env))
        save, saved = {"type": "click", "x": 650, "y": 840}, lambda: open("/tmp/w/saved").read() if os.path.exists("/tmp/w/saved") else ""
        try:
            for _ in range(100):
                if os.path.exists("/tmp/w/ready"):
                    break
                time.sleep(0.1)
            time.sleep(0.5)
            fill = lambda y, t: {"type": "fill", "x": 200, "y": y, "text": t}
            for acts, want, stopped in (([fill(520, "Hết hạn"), save], "", True), ([{"type": "click", "x": 200, "y": 520}, {"type": "type", "text": "abc"}, save], "", True),
                                        ([fill(430, "Hết hạn"), save], "Hết hạn|", False), ([fill(430, "Hết hạn"), save], "Hết hạn|" * 2, False), ([fill(430, ""), save], "Hết hạn|" * 2 + "|", False)):
                r = sp.run([sys.executable, "/tmp/.hx/gui.py", "/dev/stdin"], input=json.dumps(acts), env=env, capture_output=True, text=True)
                rows = [json.loads(x) for x in r.stdout.splitlines()]
                time.sleep(0.3)
                self.assertEqual((saved(), any("did not appear" in x.get("log", "") for x in rows), any("meant to go" in x.get("shot", "") for x in rows)), (want, stopped, stopped), (acts, r.stderr[-300:]))
                self.assertEqual((rows[-1]["shot"], rows[-1]["w"], rows[-1]["h"]), ("final", 1000, 1000))
        finally:
            for p in run:
                p.kill()
                p.wait()

    def test_a_click_without_effect_says_where_it_landed(self):
        """Màn hình lớn trống, ảnh không co: bấm y=100 là điểm ảnh 108; nếu 100 vốn là điểm ảnh thì phải gửi 93."""
        x = sp.Popen(["Xvfb", ":62", "-screen", "0", "1920x1080x24"], stderr=sp.DEVNULL)
        time.sleep(1)
        with open("/tmp/.hx/gui.json", "w") as f:
            json.dump({"kind": "x11", "display": ":62"}, f)
        try:
            for t in ("click", "double_click"):
                r = sp.run([sys.executable, "/tmp/.hx/gui.py", "/dev/stdin"], input=json.dumps([{"type": t, "x": 300, "y": 100}]), env={**os.environ, "DISPLAY": ":62"}, capture_output=True, text=True)
                logs = " ".join(json.loads(l).get("log", "") for l in r.stdout.splitlines())
                self.assertIn("landed on pixel (576, 108) of the 1920x1080 screen", logs, r.stderr[-300:])
                self.assertIn("x=156 y=93", logs)
                self.assertEqual(json.loads(r.stdout.splitlines()[-1])["w"], 1920)
        finally:
            x.kill()
            x.wait()


if __name__ == "__main__":
    unittest.main()
