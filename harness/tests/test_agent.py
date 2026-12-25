"""Cả vòng lặp agent với gateway giả và container giả: kết thúc, soát bài, hết giờ, lỗi gateway, trajectory, nhiều lượt cùng lúc."""
import asyncio
import base64
import json
import os
import re
import tempfile
import time
import types
import unittest
from pathlib import Path
from unittest import mock

import openai

from bengbeng import agent, llm
from tests.gateway import Gateway, error, reply
from tests.test_llm import free_gate

KEY = "sk-kiem-thu-0123456789"
FINISH = ("finish", {"summary": "xong"})


class Box:
    """Container giả: giải mã script harness gửi vào rồi trả đầu ra định sẵn."""

    def __init__(self, card=None, check=None, bash=None):
        self.card = card or {"card": "khảo sát", "scans": [], "gui": "", "site": ""}
        self.check = check or {"bad": [], "files": ["/app/output/a.json"], "show": ["/app/output/a.json (2b)\n{}"], "writes": []}
        self.bash, self.scripts, self.cmds = bash or (lambda s: ("ok", 0)), [], []
        self.pages = lambda w: json.dumps({"ask": []} if w[0] != "card" else {"card": "WEB SITE", "scans": []})
        self.screen = lambda s: json.dumps({"shot": "final", "w": 1280, "h": 720, "b64": "QUJD"})

    async def upload_file(self, src, dst):
        assert Path(src).is_file()

    async def exec(self, cmd, **kw):
        m = re.match(r"echo (\S+) \| base64 -d > /tmp/\.hx/c\d+\.sh", cmd)
        if not m:
            return types.SimpleNamespace(stdout="", stderr="", return_code=0)
        s = base64.b64decode(m[1]).decode()
        self.scripts.append(s)
        self.cmds.append(cmd)
        out, rc = self.answer(s)
        out = await out if asyncio.iscoroutine(out) else out
        return types.SimpleNamespace(stdout=out, stderr="", return_code=rc)

    def answer(self, s):
        if "probe.py check" in s:
            return json.dumps(self.check, ensure_ascii=False), 0
        if "probe.py site" in s:
            return self.pages(s.split("probe.py site ")[1].split()), 0
        if "probe.py" in s:
            return json.dumps(self.card, ensure_ascii=False), 0
        if "pages.py" in s:
            items = json.loads(base64.b64decode(re.match(r"echo (\S+)", s)[1]))
            return "\n".join([json.dumps({"expect": [str(i) for i in items]})] + [json.dumps({"label": str(i), "w": 1000, "h": 1200, "b64": "QUJD"}) for i in items if "ket" not in str(i)]), 0
        if "gui.py" in s:
            return self.screen(s), 0
        return self.bash(s)


def auditing(script, verdict="OK"):
    """Bọc kịch bản: lời gọi của người soát nhận `verdict`, các lời gọi khác đi theo kịch bản."""
    it = iter(script)
    last = [None]

    def f(body):
        if re.search("independent examiner|notes of an examiner", str(body["messages"][0]["content"])):
            return reply(verdict) if isinstance(verdict, str) else verdict(body) if callable(verdict) else verdict
        last[0] = next(it, last[0])
        return last[0](body) if callable(last[0]) else last[0]
    return [f]


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ps = [mock.patch.dict(os.environ, {"VNPTAI_MODELS": "mock/v-flash,mock/v-swift,mock/v-pro"}),
                   mock.patch.object(llm.LLM, "_backoff", staticmethod(lambda n, d: asyncio.sleep(0)))]
        for p in self.ps:
            p.start()
        llm._gate, llm._budget = free_gate(), llm.Budget(0)
        llm._live.clear()
        llm._mute.clear()
        llm._speeds.clear()

    def tearDown(self):
        for p in self.ps:
            p.stop()
        llm._gate = llm._budget = None
        self.tmp.cleanup()

    async def one(self, gw, box, name="t1", task="Ghi /app/output/a.json", **cfg):
        logs = Path(self.tmp.name) / name
        a = agent.HarnessAgent.__new__(agent.HarnessAgent)
        a.logger = __import__("logging").getLogger("t")
        a.logs_dir, a.save_images = logs, False
        a.configure(**cfg)
        logs.mkdir()
        ctx = types.SimpleNamespace(n_input_tokens=0, n_output_tokens=0, metadata={})
        conn = types.SimpleNamespace(resolved_base_url=gw.url, api_key=KEY)
        with mock.patch.object(agent.HarnessAgent, "model_connection", conn, create=True), mock.patch.object(agent.HarnessAgent, "session_id", name, create=True):
            try:
                await a.run(task, box, ctx)
                err = None
            except Exception as e:
                err = e
        traj = json.loads((logs / "trajectory.json").read_text(encoding="utf-8"))
        return types.SimpleNamespace(err=err, ctx=ctx, traj=traj, logs=logs, raw=(logs / "trajectory.json").read_text(encoding="utf-8"))

    def run_one(self, script, box=None, verdict="OK", **kw):
        self.gw = Gateway(auditing(script, verdict))
        try:
            return asyncio.run(self.one(self.gw, box or Box(), **kw))
        finally:
            self.gw.close()


class LoopTest(Base):
    def test_happy_path(self):
        box = Box()
        r = self.run_one([reply("làm", [("bash", {"command": "echo 1"})], reasoning="nghĩ"), reply("", [FINISH])], box)
        self.assertIsNone(r.err)
        self.assertEqual((r.ctx.metadata["outcome"], r.ctx.metadata["audit"], r.ctx.metadata["reviewed"]), ("finished", "ok", 1))
        self.assertIn("echo 1", box.scripts)
        self.assertEqual((r.ctx.n_input_tokens, r.ctx.n_output_tokens, r.ctx.metadata["calls"]), (300, 30, 3))
        steps = [s for s in r.traj["steps"] if s["source"] == "agent"]
        self.assertEqual(len(steps), 3)
        self.assertTrue(all(s["extra"]["response_id"] for s in steps))
        self.assertEqual([s["step_id"] for s in r.traj["steps"]], list(range(1, len(r.traj["steps"]) + 1)))

    def test_trajectory_matches_harbor_schema(self):
        from harbor.models.trajectories import Trajectory as Model
        r = self.run_one([reply("", [("bash", {"command": "x"})]), reply("", [FINISH])])
        Model.model_validate(r.traj)

    def test_every_tool_call_gets_exactly_one_answer(self):
        self.run_one([reply("", [("bash", {"command": "a"}), ("khong_co", {}), ("bash", "{hỏng")]), reply("", [FINISH])])
        msgs = self.gw.bodies[1]["messages"]
        ids = [c["id"] for m in msgs for c in m.get("tool_calls") or []]
        self.assertEqual(sorted(ids), sorted(m["tool_call_id"] for m in msgs if m["role"] == "tool"))
        self.assertEqual(sum(m["role"] == "system" for m in msgs), 1)

    def test_tool_call_written_as_text(self):
        box = Box()
        txt = "<tool_call><function=bash><parameter=command>echo từ văn bản</parameter></function></tool_call>"
        r = self.run_one([reply(txt), reply("", [FINISH])], box)
        self.assertIn("echo từ văn bản", box.scripts)
        self.assertIsNone(r.err)

    def test_finish_not_confirmed_when_the_command_beside_it_failed(self):
        n = []

        def bash(s):
            n.append(s)
            return ("Traceback", 1) if len(n) == 1 else ("ok", 0)
        r = self.run_one(verdict="- a: is 1, should be 2, because x", script=[reply("", [FINISH]), reply("", [("bash", {"command": "sửa"}), FINISH]), reply("", [("bash", {"command": "sửa lại"}), FINISH])], box=Box(bash=bash))
        self.assertEqual(r.ctx.metadata["reviewed"], 3)
        self.assertEqual(r.ctx.metadata["outcome"], "finished")

    def test_finish_runs_last_and_only_once_per_reply(self):
        box = Box()
        r = self.run_one([reply("", [FINISH, ("bash", {"command": "ghi nốt"}), FINISH])], box)
        self.assertIn("ghi nốt", box.scripts)
        self.assertLess(box.scripts.index("ghi nốt"), next(i for i, s in enumerate(box.scripts) if "probe.py check" in s))
        self.assertEqual((r.ctx.metadata["outcome"], r.ctx.metadata["reviewed"], len(self.gw.bodies)), ("finished", 1, 2))

    def test_failed_screen_action_beside_finish_is_noticed(self):
        """Kết quả của `gui` là danh sách có ảnh; lỗi nằm trong phần chữ."""
        box, n = Box(card={"card": "x", "scans": [], "gui": "http", "site": ""}), []

        def screen(s):
            n.append(s)
            rows = [{"log": "action 1 (click) FAILED: HTTP 500; remaining actions skipped"}] if len(n) == 2 else []
            return "\n".join(json.dumps(x) for x in [*rows, {"shot": "final", "w": 1280, "h": 720, "b64": "QUJD"}])
        box.screen = screen
        r = self.run_one([reply("", [("gui", {"actions": [{"type": "click", "x": 1, "y": 1}]}), FINISH]), reply("", [FINISH])], box)
        self.assertEqual(r.ctx.metadata["reviewed"], 2)
        self.assertIn("A command sent together with this finish call failed", r.raw)

    def test_broken_final_check_is_said_and_never_called_checked(self):
        """Không đọc được trạng thái cuối thì người soát cũng không có gì để soát: model tự kiểm tra lại, và lượt không được ghi là đã soát (V2.1 ghi "checked")."""
        box = Box()
        box.check = None
        real = box.answer
        box.answer = lambda s: ("Traceback", 1) if "probe.py check" in s else real(s)
        r = self.run_one([reply("", [FINISH])], box)
        self.assertEqual((r.ctx.metadata["outcome"], r.ctx.metadata["audit"], r.ctx.metadata["verified"], r.ctx.metadata["reviewed"]), ("finished", "", "unverified", 2))
        self.assertIn("could not read the final state", json.dumps(self.gw.bodies[-1], ensure_ascii=False))
        self.assertNotIn("NOT PRESENT", json.dumps(self.gw.bodies[-1], ensure_ascii=False))

    def test_unclear_examiner_causes_one_self_review_and_no_doubts(self):
        r = self.run_one([reply("", [FINISH])], verdict="Không đủ dữ liệu để kết luận.")
        self.assertEqual((r.ctx.metadata["outcome"], r.ctx.metadata["audit"], r.ctx.metadata["reviewed"]), ("finished", "unclear", 2))
        said = self.gw.bodies[2]["messages"][-1]["content"]
        self.assertIn("not a finding", said)
        self.assertNotIn("reports the points below", said)

    def test_prose_error_is_not_read_as_clean(self):
        for v in ("Sai số tiền.", "Đã ghi trùng hai lần."):
            with self.subTest(v):
                self.tearDown(), self.setUp()
                r = self.run_one([reply("", [FINISH])], verdict=v)
                self.assertEqual((r.ctx.metadata["audit"], r.ctx.metadata["reviewed"]), ("doubts", 2))

    def test_cut_examiner_keeps_complete_points_only(self):
        r = self.run_one([reply("", [FINISH])], verdict=reply("- KH-1: is 5, should be 6\n- KH-2: is", finish="length"))
        said = self.gw.bodies[2]["messages"][-1]["content"]
        self.assertEqual(r.ctx.metadata["audit"], "doubts")
        self.assertIn("KH-1: is 5", said)
        self.assertNotIn("KH-2", said)

    def test_zero_web_writes_are_reported(self):
        self.run_one([reply("", [FINISH])], Box(card={"card": "x", "scans": [], "gui": "", "site": "http://x/"}))
        self.assertIn("Web writes sent through the `web` module: none", json.dumps(self.gw.bodies[-1], ensure_ascii=False))

    def test_only_chosen_addresses_are_opened_by_the_survey(self):
        """Model chọn mục nào thì mã mở đúng mục đó; trả lời hỏng, hỏi hỏng hay treo thì không mở gì và lượt vẫn chạy tiếp."""
        site, reply_none = {"card": "x", "scans": [], "gui": "", "site": "http://x/"}, reply('{"open": []}')
        for answer, opened in ((reply('{"open": [3, 1]}'), ["open", "1,3", "-"]), (reply('{"open": [1, 3, 9]}'), None), (reply("Mở hết 1, 2, 3"), None), (reply_none, None), (error(400, "hỏng"), None)):
            with self.subTest(str(opened)):
                self.tearDown(), self.setUp()
                box, sent = Box(card=site), []

                def pages(w):
                    sent.append(w)
                    return json.dumps({"card": "TRANG", "scans": []} if w[0] == "card" else {"ask": ["a", "b", "c"] if w[0] == "start" else []})
                box.pages = pages
                r = self.run_one([answer, reply("", [FINISH])], box)
                self.assertEqual((r.err, r.ctx.metadata["outcome"]), (None, "finished"))
                self.assertEqual(sent, [["start"], *([opened] if opened else []), ["card", "-", "-" if opened or answer == reply_none else "1,2,3"]])      # trả lời hỏng thì cả ba mục được báo là chưa ai cân nhắc
                self.assertIn("TRANG", self.gw.bodies[1]["messages"][1]["content"])

    def test_dead_site_keeps_the_file_part_of_the_survey(self):
        box = Box(card={"card": "PHẦN TỆP", "scans": [], "gui": "", "site": "http://x/"})
        box.pages = lambda w: "\n[TIMEOUT after 80s]"
        self.run_one([reply("", [FINISH])], box)
        b = self.gw.bodies[0]["messages"]
        self.assertIn("PHẦN TỆP", b[1]["content"])
        self.assertIn("was not surveyed", b[1]["content"])
        self.assertIn("WEB SITE: use the `web` module", b[0]["content"])

    def test_line_separator_inside_json_survives(self):
        r = self.run_one([reply("", [FINISH])], Box(card={"card": "trước\u2028sau", "scans": [], "gui": "", "site": ""}))
        self.assertIn("trước", r.raw)
        self.assertNotIn("survey failed", r.raw)

    def test_heavy_install_is_refused_before_anything_runs(self):
        box = Box()
        self.run_one([reply("", [("bash", {"command": "echo a; pip install easyocr"})]), reply("", [FINISH])], box)
        self.assertFalse([s for s in box.scripts if "easyocr" in s])
        self.assertIn("read_pages", self.gw.bodies[1]["messages"][-1]["content"])

    def test_x11_command_that_touches_the_screen_returns_the_picture(self):
        box = Box(card={"card": "x", "scans": [], "gui": "x11", "site": ""})
        shots = iter(["QUJD", "QUJD", "WFla", "WFla", "WFla"])
        box.screen = lambda s: json.dumps({"shot": "final", "w": 1280, "h": 720, "b64": next(shots)})
        self.run_one([reply("", [("bash", {"command": "xdotool click 1"})]), reply("", [("bash", {"command": "xdotool key a"})]), reply("", [("bash", {"command": "ls"})]), reply("", [FINISH])], box)
        kinds = [type(b["messages"][-1]["content"]).__name__ for b in self.gw.bodies[1:4]]
        self.assertEqual(kinds, ["str", "list", "str"])       # màn hình không đổi thì không gửi lại ảnh cũ

    def test_actions_with_a_lost_quote_are_repaired_and_other_damage_is_reported(self):
        box = Box(card={"card": "khảo sát", "scans": [], "gui": "http", "site": ""})
        r = self.run_one([reply("", [("gui", {"actions": '[{"type": "fill", "x": 43, y": 505, "text": "a, x: b"}, {"type": "shot"}]'})]), reply("", [("gui", {"actions": '[{"type": "click", "x": 43'})]), reply("", [FINISH])], box)
        hits = [re.search(r"echo (\S+) \| base64 -d > /tmp/\.hx/g\d+\.json", x) for x in box.scripts]
        sent = [json.loads(base64.b64decode(m[1])) for m in hits if m]
        self.assertEqual(sent, [[{"type": "fill", "x": 43, "y": 505, "text": "a, x: b"}, {"type": "shot"}]])
        self.assertIn("[bad arguments for gui", r.raw)

    def test_warnings_come_once_each(self):
        with mock.patch.object(agent, "WRAP_UP", 0.0), mock.patch.object(agent, "LAST_CALL", 1.2):
            r = self.run_one([reply("", [("bash", {"command": "a"})]), reply("", [("bash", {"command": "b"})]), reply("", [("bash", {"command": "c"})]), reply("", [("bash", {"command": "d"})]), reply("", [FINISH])],
                             Box(bash=lambda s: (self.nap(0.7), 0)))
        self.assertEqual((r.raw.count("Time is limited: about"), r.raw.count("LAST TURNS")), (1, 1))

    @staticmethod
    async def nap(s):
        await asyncio.sleep(s)
        return "ok"

    def test_doubts_go_back_to_the_model_once(self):
        r = self.run_one([reply("", [FINISH]), reply("", [("bash", {"command": "tính lại"})]), reply("", [FINISH])], verdict="- KH-1: is 5, should be 6, because Điều 2")
        self.assertEqual((r.ctx.metadata["outcome"], r.ctx.metadata["audit"], r.ctx.metadata["reviewed"]), ("finished", "doubts", 2))
        self.assertIn("KH-1: is 5, should be 6", self.gw.bodies[2]["messages"][-1]["content"])
        self.assertEqual(sum("independent examiner" in b["messages"][0]["content"] for b in self.gw.bodies), 1)

    def test_auditor_failure_falls_back_to_self_review(self):
        r = self.run_one([reply("", [FINISH])], verdict=error(400, "hỏng"))
        self.assertIsNone(r.err)
        self.assertEqual((r.ctx.metadata["outcome"], r.ctx.metadata["reviewed"]), ("finished", 2))
        self.assertTrue(r.ctx.metadata["audit"].startswith("failed"))

    def test_auditor_sees_sources_not_the_conversation(self):
        self.run_one([reply("ghi chú", [("bash", {"command": "lệnh riêng"})]), reply("", [FINISH])])
        b = json.dumps(self.gw.bodies[-1], ensure_ascii=False)
        self.assertIn("khảo sát", b)
        self.assertNotIn("ghi chú", b)
        self.assertNotIn("lệnh riêng", b)

    def test_silent_model_stops(self):
        r = self.run_one([reply("không làm gì")])
        self.assertIsNone(r.err)
        self.assertEqual(r.ctx.metadata["outcome"], "no_tool_calls")

    def test_key_never_reaches_the_log(self):
        r = self.run_one([reply(f"khóa là {KEY}", [FINISH])])
        for p in r.logs.rglob("*"):
            if p.is_file():
                self.assertNotIn(KEY, p.read_text(encoding="utf-8", errors="replace"), p.name)


class World(Box):
    """Container giả có trạng thái: lệnh bash của kịch bản đổi trạng thái, lần kiểm cuối đọc đúng trạng thái đó."""

    def __init__(self, files=None, changed=(), bad=(), card=None):
        super().__init__(card=card)
        self.files, self.changed, self.broken = dict(files or {}), list(changed), list(bad)
        self.bash = self.act

    def act(self, s):
        for l in s.splitlines():
            w = l.split(" ", 2)
            if w[0] == "write":
                self.files[w[1]] = w[2]
                self.broken = [b for b in self.broken if w[1] not in b]
            elif w[0] == "fail":
                return "Traceback", 1
        return "ok", 0

    def answer(self, s):
        if "probe.py check" in s:
            st = [sorted(self.files.items()), self.changed]
            return json.dumps({"bad": self.broken, "changed": self.changed, "files": sorted(self.files), "show": [f"{k}\n{v}" for k, v in sorted(self.files.items())], "writes": [], "digest": repr(st)}, ensure_ascii=False), 0
        return super().answer(s)


class FinishTest(Base):
    """Điều phải đúng khi báo xong, không phụ thuộc số lần gọi: lỗi chắc chắn không bao giờ thành sạch, sự kiện không bị gọi là lỗi, bản cuối là bản được soát."""
    TASK = "Ghi /app/output/a.json. Nếu có lỗi thì ghi /app/output/loi.csv"
    GOOD = {"/app/output/a.json": "{}"}

    def seen(self):
        """Phần trạng thái mà người soát đã thấy ở từng lần."""
        return [m if isinstance(m := b["messages"][1]["content"], str) else m[0]["text"] for b in self.gw.bodies if "independent examiner" in b["messages"][0]["content"]]

    def go(self, script, world, **kw):
        r = self.run_one(script, world, task=self.TASK, **kw)
        self.assertIsNone(r.err)
        self.assertEqual(r.ctx.metadata["outcome"], "finished")
        return r, r.ctx.metadata

    def test_conditional_file_is_a_fact_and_still_gets_an_examiner(self):
        r, m = self.go([reply("", [FINISH])], World(self.GOOD))
        self.assertEqual((m["verified"], m["audit"], m["reviewed"]), ("checked", "ok", 2))
        told = self.gw.bodies[1]["messages"][-1]["content"]
        self.assertIn("NOT PRESENT /app/output/loi.csv", told)
        self.assertNotIn("Problems found", told)
        self.assertIn("NOT PRESENT /app/output/loi.csv", self.seen()[0])

    def test_forgotten_file_is_written_and_the_examiner_sees_the_final_version(self):
        r, m = self.go([reply("", [FINISH]), reply("", [("bash", {"command": "write /app/output/a.json {\"x\":7}"}), FINISH]), reply("", [FINISH])], World())
        self.assertEqual((m["verified"], len(self.seen())), ("checked", 1))
        self.assertIn('{"x":7}', self.seen()[0])

    def test_forgotten_file_found_by_the_examiner_only_is_examined_again(self):
        """Model khăng khăng không cần tệp; người soát chỉ ra; bản có tệp phải được soát lại."""
        v = iter(["- a.json: is missing, should be present, because the task asks for it", "OK"])
        r, m = self.go([reply("", [FINISH]), reply("", [FINISH]), reply("", [("bash", {"command": "write /app/output/a.json {\"x\":7}"}), FINISH]), reply("", [FINISH])], World(), verdict=lambda b: reply(next(v)))
        self.assertEqual((m["verified"], m["audit"], len(self.seen())), ("checked", "ok", 2))
        self.assertNotIn('{"x":7}', self.seen()[0])
        self.assertIn('{"x":7}', self.seen()[1])

    def test_broken_required_json_never_becomes_clean(self):
        for verdict in ("OK", "- a: is 1, should be 2, because x", "Không rõ.", error(400, "hỏng")):
            with self.subTest(str(verdict)[:20]):
                self.tearDown(), self.setUp()
                r, m = self.go([reply("", [FINISH])], World(self.GOOD, bad=["INVALID JSON /app/output/a.json: x"]), verdict=verdict)
                self.assertEqual(m["verified"], "problems")
                self.assertIn("accepted with unresolved points: INVALID JSON", r.raw)

    def test_broken_json_that_gets_repaired_is_examined_and_clean(self):
        r, m = self.go([reply("", [FINISH]), reply("", [("bash", {"command": "write /app/output/a.json {\"x\":7}"}), FINISH]), reply("", [FINISH])],
                       World({"/app/output/a.json": "{", "/app/output/loi.csv": ""}, bad=["INVALID JSON /app/output/a.json: x"]))
        self.assertEqual((m["verified"], len(self.seen())), ("checked", 1))
        self.assertIn('{"x":7}', self.seen()[0])

    def test_change_in_place_is_shown_once_not_called_a_problem(self):
        r, m = self.go([reply("", [FINISH])], World(self.GOOD | {"/app/output/loi.csv": ""}, changed=["MODIFIED /app/files/kho.csv"]))
        self.assertEqual((m["verified"], m["reviewed"]), ("checked", 2))
        self.assertNotIn("Problems found", self.gw.bodies[1]["messages"][-1]["content"])

    def test_repair_after_doubts_is_examined_again_and_only_then_clean(self):
        full = self.GOOD | {"/app/output/loi.csv": ""}
        fix = [reply("", [FINISH]), reply("", [("bash", {"command": "write /app/output/a.json {\"x\":7}"}), FINISH]), reply("", [FINISH])]
        v = iter(["- a: is 1, should be 7, because x", "OK"])
        r, m = self.go(fix, World(full), verdict=lambda b: reply(next(v)))
        self.assertEqual((m["verified"], len(self.seen())), ("checked", 2))
        self.tearDown(), self.setUp()
        r, m = self.go(fix, World(full), verdict="- a: is 1, should be 7, because x")          # người soát vẫn chê: không soát lần ba, không tự nhận là sạch
        self.assertEqual((m["verified"], len(self.seen())), ("unverified", 2))

    def test_screen_repair_after_doubts_is_examined_again(self):
        """Dữ liệu nằm sau màn hình: mã không đọc được, nhưng đã bấm thêm thì bản soát cũ hết giá trị; chỉ nhìn thêm thì không."""
        full = self.GOOD | {"/app/output/loi.csv": ""}
        for act, n, says in (("click", 2, "checked"), ("scroll", 1, "unverified")):
            with self.subTest(act):
                self.tearDown(), self.setUp()
                v = iter(["- order 3: is open, should be closed, because x", "OK"])
                fix = [reply("", [FINISH]), reply("", [("gui", {"actions": [{"type": act, "x": 1, "y": 1, "dy": 3}]}), FINISH]), reply("", [FINISH])]
                r, m = self.go(fix, World(full, card={"card": "x", "scans": [], "gui": "http", "site": ""}), verdict=lambda b: reply(next(v)))
                self.assertEqual((m["verified"], len(self.seen())), (says, n))

    def test_unchanged_answer_after_doubts_is_not_examined_twice(self):
        r, m = self.go([reply("", [FINISH])], World(self.GOOD | {"/app/output/loi.csv": ""}), verdict="- a: is 1, should be 7, because x")
        self.assertEqual((m["verified"], len(self.seen()), m["reviewed"]), ("unverified", 1, 2))

    def test_cut_examiner_is_not_a_confirmation(self):
        r, m = self.go([reply("", [FINISH])], World(self.GOOD | {"/app/output/loi.csv": ""}), verdict=reply("", finish="length"))
        self.assertEqual((m["verified"], m["audit"]), ("unverified", "failed:cut"))

    def test_notes_of_a_cut_examiner_are_still_used(self):
        """Người soát hết chỗ khi còn đang nghĩ: một lời gọi rẻ rút lỗi đã chứng minh từ bản nháp; bản nháp không có lỗi thì bài vẫn là chưa được soát trọn."""
        for found, audit in (("- PN-1: is A, should be B, because rule 2", "doubts"), ("OK", "failed:cut")):
            with self.subTest(found):
                self.tearDown(), self.setUp()
                cut = reply("", finish="length")
                cut["choices"][0]["message"]["reasoning_content"] = "PN-1 is A but rule 2 says B. " * 40
                got = []
                r, m = self.go([reply("", [FINISH])], World(self.GOOD | {"/app/output/loi.csv": ""}), verdict=lambda b: got.append(b) or (reply(found) if "NOTES" in str(b["messages"][0]["content"]) else cut))
                self.assertEqual((m["audit"], m["verified"]), (audit, "unverified"))
                self.assertIn("rule 2 says B", str(got[1]["messages"]))
                self.assertTrue(got[1]["model"].endswith("v-flash"))


class ClockTest(Base):
    """Các mốc giờ, thử bằng đồng hồ có thể tua: chỉ harness và bộ gọi model thấy đồng hồ này."""

    def setUp(self):
        super().setUp()
        self.shift, self.t0 = 0.0, None
        clock = types.SimpleNamespace(monotonic=lambda: time.monotonic() + self.shift, time=time.time, strftime=time.strftime, gmtime=time.gmtime)
        self.more = [mock.patch.object(agent, "time", clock), mock.patch.object(llm, "time", clock)]
        for x in self.more:
            x.start()
        self.zero = clock.monotonic()

    def tearDown(self):
        for x in self.more:
            x.stop()
        super().tearDown()

    def jump(self, at):
        """Lệnh bash giả làm đồng hồ của lượt chạy tới giây `at`."""
        def f(script):
            self.shift += at - (time.monotonic() + self.shift - self.zero)
            return "ok", 0
        return f

    def test_warning_marks(self):
        for at, step, want in ((299, 40, 0), (389, 60, 0), (390.5, 60, 1), (509, 60, 1), (510.5, 60, 2), (320, 5, 1), (480, 4, 2)):
            r = types.SimpleNamespace(elapsed=at, started=5.0, step=step, warned=0)
            text = agent.Run.tag(r, "x")
            self.assertEqual((r.warned, "LAST TURNS" in text, "Time is limited" in text), (want, want == 2, want == 1), at)

    def test_command_never_runs_past_the_limit(self):
        """Lệnh treo khi đang ghi: hạn của lệnh co lại theo giờ còn lại, và lượt vẫn còn chỗ để chốt bài."""
        for at, longest in ((100, 300), (430, 99), (525, 21), (526, 21), (560, 21)):
            self.shift, self.zero = 0.0, time.monotonic()
            box = Box(bash=self.jump(at))
            self.run_one([reply("", [("bash", {"command": "echo a"})]), reply("", [("bash", {"command": "ghi", "timeout": 300})]), reply("", [FINISH])], box, name=f"t{at}")
            t = [int(m[1]) for m in (re.search(r"timeout -k 3 (\d+) bash", c) for c in box.cmds) if m]
            self.assertTrue(t and all(x <= longest or x + at <= 598 for x in t[2:]) and all(at + x + 3 <= 600 for x in t[2:]), (at, t))

    def test_late_finish_is_confirmed_without_examiner(self):
        for at, calls in ((431, 1), (478, 1), (485, 0), (521, 0)):
            self.shift, self.zero = 0.0, time.monotonic()
            r = self.run_one([reply("", [("bash", {"command": "echo a"})]), reply("", [FINISH])], Box(bash=self.jump(at)), name=f"f{at}")
            seen = sum("independent examiner" in b["messages"][0]["content"] for b in self.gw.bodies)
            self.assertEqual((r.err, r.ctx.metadata["outcome"], seen), (None, "finished", calls), at)

    def test_facts_and_faults_by_the_clock(self):
        """Tệp thiếu thật, model viết bù ngay khi được nhắc. Báo xong lần đầu ở giây `at`: bản cuối phải có tệp chừng nào còn chỗ cho một câu trả lời."""
        fix = ("bash", {"command": "write /app/output/a.json {\"x\":7}"})
        for at, files, state in ((100, 1, "checked"), (370, 1, "checked"), (436, 1, "checked"), (485, 1, "unverified"), (521, 1, "unverified"), (546, 0, "unverified")):
            self.shift, self.zero = 0.0, time.monotonic()
            w = World()
            act = w.bash
            w.bash = lambda s: self.jump(at)(s) if s == "tua" else act(s)
            r = self.run_one([reply("", [("bash", {"command": "tua"})]), reply("", [FINISH]), reply("", [fix, FINISH]), reply("", [FINISH])], w, name=f"k{at}")
            self.assertEqual((r.err, r.ctx.metadata["outcome"], len(w.files), r.ctx.metadata["verified"]), (None, "finished", files, state), at)

    def test_known_fault_near_the_end_is_written_down(self):
        for at in (521, 546):
            self.shift, self.zero = 0.0, time.monotonic()
            w = World({"/app/output/a.json": "{"}, bad=["INVALID JSON /app/output/a.json: x"])
            w.bash = self.jump(at)
            r = self.run_one([reply("", [("bash", {"command": "tua"})]), reply("", [FINISH])], w, name=f"h{at}")
            self.assertEqual((r.err, r.ctx.metadata["outcome"], r.ctx.metadata["verified"]), (None, "finished", "problems"), at)

    def test_no_model_call_after_stop(self):
        r = self.run_one([reply("", [("bash", {"command": "echo a"})]), reply("", [FINISH])], Box(bash=self.jump(575)))
        self.assertEqual((r.err, r.ctx.metadata["outcome"], len(self.gw.bodies)), (None, "out_of_time", 1))

    def test_budget_gone_between_two_steps_keeps_the_files(self):
        r = self.run_one([reply("", [("bash", {"command": "ghi tệp"})]), reply("", [FINISH])], Box(bash=lambda s: (setattr(llm._budget, "cap", 1), ("ok", 0))[1]))
        self.assertEqual(len(self.gw.bodies), 1)
        self.assertEqual(sum(len(x.get("tool_calls") or []) for x in r.traj["steps"]), 1)


class FailureTest(Base):
    def test_429_from_the_first_call_to_the_deadline_surfaces(self):
        """Chưa lời gọi nào thành công: để đúng lỗi của gateway nổi lên cho kit chạy lại."""
        with mock.patch.object(agent, "STOP", 12.0), mock.patch.object(llm.Gate, "rejected", lambda s, k, r, at=0: s.pause.update({k: s.clock() + 0.3}) or "test"):
            r = self.run_one([error(429)])
        self.assertEqual((type(r.err).__name__, r.ctx.metadata["outcome"]), ("RateLimitError", "gateway:RateLimitError"))
        self.assertGreater(r.ctx.metadata["rejected_429"], 3)

    def test_gateway_lost_after_some_work_keeps_the_work(self):
        """Đã có việc làm xong thì lỗi của gateway, ở bất cứ dạng nào, không làm sập lượt: Private không chạy lại và tính lượt lỗi 0 điểm."""
        for i, (bad, name) in enumerate(((error(429), "out_of_time"), (error(503), None), ("drop", None), (error(500), None), (error(429, "You exceeded your current quota"), "gateway:RateLimitError"))):
            with self.subTest(i), mock.patch.object(agent, "STOP", 40.0), mock.patch.object(llm.Gate, "failed", lambda s: None), mock.patch.object(llm.LLM, "DOWN", 3), \
                    mock.patch.object(llm.Gate, "rejected", lambda s, k, r, at=0: s.pause.update({k: s.clock() + 0.3}) or "test"):
                self.tearDown(), self.setUp()
                box = Box()
                r = self.run_one([reply("", [("bash", {"command": "ghi tệp"})]), bad], box, name=f"g{i}") if name != "out_of_time" else self.short(bad, box)
                self.assertIsNone(r.err)
                self.assertIn("ghi tệp", box.scripts)
                self.assertTrue(r.ctx.metadata["outcome"] == name or name is None and r.ctx.metadata["outcome"].startswith("gateway:"), r.ctx.metadata["outcome"])

    def test_a_burst_of_500_is_waited_out(self):
        """HTTP 500 trong vài giây, từ lời gọi đầu tiên hay giữa chừng, không được làm mất lượt."""
        for i, before in enumerate((0, 1)):
            t = [None]

            def f(body):
                k = sum(m["role"] == "assistant" for m in body["messages"])
                if k >= before:
                    t[0] = t[0] or time.monotonic()
                    if time.monotonic() - t[0] < 8:
                        return error(500)
                return reply("", [("bash", {"command": f"ghi {k}"})] if k < 2 else [FINISH])
            box = Box()
            with mock.patch.object(llm.Gate, "failed", lambda s: None), mock.patch.object(llm.LLM, "_backoff", staticmethod(lambda n, d: asyncio.sleep(0.8))):
                r = self.run_one([f], box, name=f"b{i}")
            self.assertEqual((r.err, r.ctx.metadata["outcome"], [x for x in box.scripts if x.startswith("ghi")]), (None, "finished", ["ghi 0", "ghi 1"]))

    def short(self, bad, box):
        with mock.patch.object(agent, "STOP", 12.0):
            return self.run_one([reply("", [("bash", {"command": "ghi tệp"})]), bad], box, name="g")

    def test_own_timeout_is_never_labelled_as_gateway_error(self):
        async def slow(_):
            await asyncio.sleep(3)
            return "ok"
        with mock.patch.object(agent, "STOP", 12.0):
            r = self.run_one([reply("", [("bash", {"command": "chậm"})])], Box(bash=lambda s: (slow(s), 0)))
        self.assertIsNone(r.err)
        self.assertEqual(r.ctx.metadata["outcome"], "out_of_time")

    def test_late_429_does_not_throw_away_reviewed_work(self):
        with mock.patch.object(agent, "STOP", 12.0), mock.patch.object(agent, "AFTER_AUDIT", -90.0), mock.patch.object(llm.Gate, "rejected", lambda s, k, r, at=0: s.pause.update({k: s.clock() + 60}) or "test"):
            r = self.run_one([reply("", [FINISH]), error(429, headers={"Retry-After": "300"})], verdict="- a: is 1, should be 2, because x")
        self.assertIsNone(r.err)
        self.assertEqual(r.ctx.metadata["outcome"], "out_of_time")

    def test_budget_stop_sends_nothing(self):
        llm._budget = llm.Budget(1000)
        r = self.run_one([reply("", [FINISH])])
        self.assertEqual(type(r.err).__name__, "BudgetStop")
        self.assertEqual(self.gw.bodies, [])

    def test_gateway_error_after_review_keeps_the_result(self):
        with mock.patch.object(llm.Gate, "rejected", lambda s, k, r, at=0: "test"):
            r = self.run_one([reply("", [FINISH]), error(429, "daily quota exceeded")], verdict="- a: is 1, should be 2, because x")
        self.assertIsNone(r.err)
        self.assertEqual(r.ctx.metadata["outcome"], "gateway:RateLimitError")

    def test_empty_replies_do_not_crash_a_good_run(self):
        r = self.run_one([reply("", [("bash", {"command": "a"})])] + [reply("") | {"choices": []}] * 5 + [reply("", [FINISH])])
        self.assertIsNone(r.err)
        self.assertEqual(r.ctx.metadata["outcome"], "finished")

    def test_page_that_was_never_rendered_is_reported(self):
        def f(body):
            return reply("", [FINISH]) if body.get("tools") else reply("=== [1]\nđọc được")
        r = self.run_one([f], Box(card={"card": "x", "scans": ["/app/files/1.png", "/app/files/ket.png"], "gui": "", "site": ""}))
        self.assertIn("NOT READ: /app/files/ket.png", r.raw)
        self.assertIn("đọc được", r.raw)

    def test_hanging_batch_is_split_and_good_pages_are_not_read_twice(self):
        """Lô treo thì chia đôi; phần đã đọc xong không gửi lại; model đọc không bị đổi."""
        seen = []

        async def chat(self_, model, msgs, **kw):
            if kw.get("role") != "reader":
                return await real(self_, model, msgs, **kw)
            names = [p["text"] for p in msgs[1]["content"] if p["type"] == "text"][:-1]
            seen.append((model, len(names), kw["hang_cuts"], kw["timeout_tries"]))
            if len(names) > 2:
                raise openai.APIConnectionError(message="APITimeoutError: x", request=llm.httpx.Request("POST", "http://x"))
            return types.SimpleNamespace(id="r", usage=None, model="m", choices=[types.SimpleNamespace(finish_reason="stop", message=types.SimpleNamespace(content="\n".join(f"=== [{i + 1}]\nchữ" for i in range(len(names))), reasoning_content=None, tool_calls=None))])
        real = llm.LLM.chat
        with mock.patch.object(llm.LLM, "chat", chat):
            r = self.run_one([reply("", [FINISH])], Box(card={"card": "x", "scans": [f"/app/files/{i}.png" for i in range(7)], "gui": "", "site": ""}))
        self.assertIsNone(r.err)
        self.assertNotIn("NOT READ:", r.raw)
        self.assertEqual({m for m, *_ in seen}, {"v-flash", "v-swift", "v-pro"})      # V Flash đọc; treo thì V Swift, còn treo nữa thì V Pro
        self.assertEqual(sum(n for _, n, *_ in seen if n <= 2), 7, seen)
        self.assertTrue(all(c[0] >= 40 for _, _, c, _ in seen))

    def test_page_that_hangs_three_times_is_unknown_not_empty(self):
        """Ba lần treo liên tiếp trên cùng một trang: ngừng gửi lại, nói rõ là chưa đọc được, lượt vẫn đi tiếp."""
        reads, real = [], llm.LLM.chat

        def f(body):
            if body.get("tools"):
                return reply("", [FINISH])
            reads.append(1)
            return ("slow", 1.6, reply("=== [1]\nmuộn"))
        with mock.patch.object(llm.LLM, "chat", lambda *a, **k: real(*a, **(k | {"hang_cuts": tuple(c / 100 for c in k.get("hang_cuts", (70, 110)))}))), mock.patch.object(llm, "max", lambda *a: a[1] if a[0] == 5.0 else max(*a), create=True):
            r = self.run_one([f], Box(card={"card": "x", "scans": ["/app/files/1.png"], "gui": "", "site": ""}))
        self.assertEqual((r.err, r.ctx.metadata["outcome"], len(reads)), (None, "finished", 3))
        self.assertIn("NOT READ: /app/files/1.png", r.raw)
        self.assertNotIn("muộn", r.raw)

    def test_reader_failure_keeps_other_pages(self):
        def read(body):
            if body.get("tools"):
                return reply("", [FINISH])
            n = sum(p["type"] == "image_url" for p in body["messages"][1]["content"])
            return error(400, "bad picture") if n > 5 else reply("\n".join(f"=== [{i + 1}]\ntrang {i + 1}" for i in range(n)))
        items = [f"/app/files/{i}.png" for i in range(12)]
        r = self.run_one([read], Box(card={"card": "x", "scans": items, "gui": "", "site": ""}))
        self.assertIsNone(r.err)
        self.assertIn("trang 1", r.raw)

    def test_page_cut_by_length_is_read_again(self):
        def read(body):
            if body.get("tools"):
                return reply("", [FINISH])
            n = sum(p["type"] == "image_url" for p in body["messages"][1]["content"])
            if n == 4:
                return reply("=== [1]\nđủ một\n=== [2]\nđủ hai\n=== [3]\ncụt lủn", finish="length")
            return reply("\n".join(f"=== [{i + 1}]\nđọc lại {i + 1}" for i in range(n)))
        items = [f"/app/files/{i}.png" for i in range(4)]
        r = self.run_one([read], Box(card={"card": "x", "scans": items, "gui": "", "site": ""}))
        self.assertIn("đủ hai", r.raw)
        self.assertIn("đọc lại 2", r.raw)
        self.assertNotIn("cụt lủn", next(s["message"] for s in r.traj["steps"] if "TASK" in s["message"]))

    def test_reader_down_is_reported_to_the_model(self):
        def f(body):
            return reply("", [FINISH]) if body.get("tools") else error(503)
        self.ps.append(mock.patch.object(llm.Gate, "failed", lambda s: None))
        self.ps[-1].start()
        r = self.run_one([f], Box(card={"card": "x", "scans": ["/app/files/1.png"], "gui": "", "site": ""}))
        self.assertIsNone(r.err)
        self.assertIn("NOT READ: ", r.raw)


class ParallelTest(Base):
    def test_four_runs_share_pace_and_do_not_mix(self):
        sent = []

        class Recorded(llm.Gate):
            async def acquire(self, *a, **k):
                t = await super().acquire(*a, **k)
                sent.append(self.active)
                return t
        llm._gate = Recorded()
        llm._gate.GAP = 0

        def f(body):
            s = body["messages"][1]["content"]
            who = re.search(r"NHIỆM VỤ (\d)", s)[1]
            other = [x for x in re.findall(r"NHIỆM VỤ (\d)", json.dumps(body, ensure_ascii=False)) if x != who]
            return reply(f"lẫn {other}" if other else f"đúng {who}", [FINISH])
        gw = Gateway(auditing([f]))

        async def go():
            return await asyncio.gather(*[self.one(gw, Box(), f"t{i}", f"NHIỆM VỤ {i} /app/output/a.json") for i in range(4)])
        rs = asyncio.run(go())
        gw.close()
        for i, r in enumerate(rs):
            self.assertIsNone(r.err)
            self.assertIn(f"đúng {i}", r.raw)
            self.assertNotIn("lẫn", r.raw)
        self.assertEqual(len(sent), len(gw.times))
        self.assertLessEqual(max(sent), 5)

    def test_one_shared_key_with_bursts_drops_and_slow_answers(self):
        """1, 2, 4 lượt cùng một khóa; gateway cho 10 request mỗi 2 giây, đôi lúc trả chậm hoặc đứt kết nối. Mỗi lệnh ghi phải chạy đúng một lần, đúng thứ tự, không lẫn lượt."""
        for n in (1, 2, 4):
            with self.subTest(n=n):
                self.tearDown(), self.setUp()
                llm._gate = llm.Gate()
                llm._gate.GAP, llm._gate.to_next_minute = 0, lambda: 0.4
                seen, count = {}, [0]

                def f(body):
                    now = int(time.monotonic() / 2)
                    seen[now] = seen.get(now, 0) + 1
                    count[0] += 1
                    if seen[now] > 10 or count[0] == 3:                      # hết quota của cửa sổ, và một đợt 429 bất chợt
                        return error(429, headers={"Retry-After": "0.5"})
                    if count[0] % 11 == 0:
                        return "drop"
                    if re.search("independent examiner|notes of an examiner", str(body["messages"][0]["content"])):
                        return reply("OK")
                    k = sum(m["role"] == "assistant" for m in body["messages"])
                    who = re.search(r"NHIỆM VỤ (\d)", body["messages"][1]["content"])[1]
                    return ("slow", 0.3 if count[0] % 5 == 0 else 0, reply("", [("bash", {"command": f"ghi {who}.{k}"})] if k < 4 else [FINISH]))
                gw, boxes = Gateway([f]), [Box() for _ in range(n)]

                async def go():
                    return await asyncio.gather(*[self.one(gw, boxes[i], f"m{n}{i}", f"NHIỆM VỤ {i} /app/output/a.json") for i in range(n)])
                with mock.patch.object(llm.random, "uniform", lambda a, b: 0.05):
                    rs = asyncio.run(go())
                gw.close()
                for i, r in enumerate(rs):
                    self.assertEqual((r.err, r.ctx.metadata["outcome"], r.ctx.metadata["verified"]), (None, "finished", "checked"))
                    self.assertEqual([x for x in boxes[i].scripts if x.startswith("ghi ")], [f"ghi {i}.{k}" for k in range(4)])
                self.assertGreater(sum(r.ctx.metadata["rejected_429"] for r in rs), 0)


class HistoryTest(Base):
    def test_old_decisions_survive_in_short_form(self):
        first = "Máy số 7 hết hạn, không lập phiếu. " + "z" * 5000
        r = self.run_one([reply("", [("bash", {"command": "0"})], reasoning=first)] + [reply("", [("bash", {"command": f"{i}"})], reasoning="y") for i in range(9)] + [reply("", [FINISH])])
        self.assertIsNone(r.err)
        kept = [b for b in self.gw.bodies if b.get("tools")][-1]["messages"][2]["reasoning_content"]
        self.assertIn("Máy số 7 hết hạn", kept)
        self.assertLess(len(kept), agent.TRIMS[1][4] + 20)

    def test_long_history_stays_small_and_keeps_the_task(self):
        big = "x" * 6500
        r = self.run_one([reply("", [("bash", {"command": f"in {i}"})], reasoning="y" * 3000) for i in range(25)] + [reply("", [FINISH])], Box(bash=lambda s: (big, 0)))
        self.assertIsNone(r.err)
        last = [b for b in self.gw.bodies if b.get("tools")][-1]["messages"]
        self.assertLess(llm.estimate_tokens(last), agent.SOFT_CONTEXT)
        self.assertIn("Ghi /app/output/a.json", last[1]["content"])


if __name__ == "__main__":
    unittest.main()
