"""Các lỗi được sửa ở bản 3: mỗi phép kiểm dựng lại một tình huống mà bản 2.1 làm sai."""
import asyncio
import json
import os
import time
import unittest
from pathlib import Path
from unittest import mock

from bengbeng import agent, guard, llm
from tests.gateway import error, raw, reply
from tests.test_agent import FINISH, Base, Box, ClockTest as _Clock


def bash(cmd):
    return "bash", {"command": cmd}


SITE = {"card": "x", "scans": [], "gui": "", "site": "http://x/"}
SCREEN = {"card": "x", "scans": [], "gui": "http", "site": ""}


class ScoutV3Test(Base):
    def survey(self, *answers):
        """Chạy một lượt với các câu trả lời của bước chọn link; trả các lệnh `site` đã chạy."""
        box, sent = Box(card=SITE), []

        def pages(w):
            sent.append(w)
            return json.dumps({"card": "TRANG", "scans": []} if w[0] == "card" else {"ask": ["a", "b", "c"] if w[0] == "start" else []})
        box.pages = pages
        r = self.run_one([*answers, reply("", [FINISH])], box)
        self.assertEqual((r.err, r.ctx.metadata["outcome"]), (None, "finished"))
        return [w[1] for w in sent if w[0] == "open"]

    def test_only_one_whole_json_object_opens_anything(self):
        for text, want in (('{"open":[2]}', ["2"]), (' {"open": [3, 1, 3]}\n', ["1,3"]), ('{"open":[]}', []), ('{"open":[1,,2]}', []), ('{"open":[]} {"open":[2]}', []), ('{"open":[2]', []), ('{"open":[true]}', []),
                           ('{"open":["2"]}', []), ('{"open":[2.0]}', []), ('{"open":[0]}', []), ('{"open":[4]}', []), ('{"open":[2],"open":[1]}', []), ('{"open":[2],"why":"x"}', []), ("[2]", []), ('```json\n{"open":[2]}\n```', []),
                           ('Không mở {"open":[2]}', []), ("", [])):
            with self.subTest(text):
                self.tearDown(), self.setUp()
                self.assertEqual(self.survey(reply(text)), want)

    def test_cut_answer_is_never_used_even_if_it_looks_whole(self):
        for cut in ('{"open":[2]', '{"open":[2]}', ""):
            with self.subTest(cut):
                self.tearDown(), self.setUp()
                self.assertEqual(self.survey(reply(cut, finish="length"), reply('{"open":[1]}')), ["1"])
                a, b = self.gw.bodies[:2]
                self.assertEqual((a["reasoning_effort"], a["max_tokens"], b.get("reasoning_effort"), b["max_tokens"]), ("low", 4000, "low", 4000))

    def test_long_list_is_asked_in_parts(self):
        """60 mục thành ba phần; phần bị cắt cả hai lần thì chỉ phần đó không được mở."""
        box, sent = Box(card=SITE), []

        def pages(w):
            sent.append(w)
            return json.dumps({"card": "TRANG", "scans": []} if w[0] == "card" else {"ask": [f"mục {i}" for i in range(1, 61)] if w[0] == "start" else []})
        box.pages = pages

        def answer(b):
            t = b["messages"][1]["content"] if isinstance(b["messages"][1]["content"], str) else ""
            if "ITEMS" not in t:
                return reply("", [FINISH])
            first = t.split("\n1. mục ")[1].split("\n")[0]
            return reply('{"open":[1]', finish="length") if first == "21" else reply('{"open":[1,20]}')
        r = self.run_one([answer], box)
        self.assertEqual((r.err, [w[1] for w in sent if w[0] == "open"]), (None, ["1,20,41,60"]))
        self.assertEqual([w for w in sent if w[0] != "start"], [["open", "1,20,41,60", ",".join(map(str, range(21, 41)))], ["card", "-", "-"]])      # phần không ai cân nhắc được báo riêng
        asked = [b["messages"][1]["content"] for b in self.gw.bodies if "ITEMS" in str(b["messages"][1]["content"])]
        self.assertEqual((len(asked), max(a.count("mục") for a in asked)), (4, 20))

    def test_unjudged_items_are_reported_when_nothing_is_opened(self):
        for answer, want in ((reply("", finish="length"), ["card", "-", "1,2,3"]), (reply('{"open":[]}'), ["card", "-", "-"])):
            self.tearDown(), self.setUp()
            box, sent = Box(card=SITE), []
            box.pages = lambda w: sent.append(w) or json.dumps({"card": "TRANG", "scans": []} if w[0] == "card" else {"ask": ["a", "b", "c"]})
            self.run_one([lambda b: answer if "ITEMS" in str(b["messages"][1]["content"]) else reply("", [FINISH])], box)
            self.assertEqual(sent[-1], want)

    def test_two_cut_answers_open_nothing(self):
        self.assertEqual(self.survey(reply("", finish="length"), reply('{"open":[1', finish="length")), [])

    def test_hanging_choice_is_asked_again_and_bounded(self):
        t0 = time.monotonic()
        with mock.patch.object(agent, "SCOUT_TRIES", (("low", 4000, 5.0), ("low", 4000, 5.0))):
            got = self.survey(("slow", 8, reply('{"open":[2]}')), reply('{"open":[3]}'))
        self.assertEqual(got, ["3"])
        self.assertLess(time.monotonic() - t0, 9)


class CallsV3Test(Base):
    def ran(self, *script, box=None, **kw):
        box = box or Box()
        r = self.run_one([*script, reply("", [FINISH])], box, **kw)
        return r, [s for s in box.scripts if "/tmp/.hx" not in s and "probe.py" not in s]

    def test_unclosed_text_call_is_not_run(self):
        for t in ("<tool_call><function=bash><parameter=command>rm -r a", "<tool_call><function=bash><parameter=command>rm -r a</parameter>", '<tool_call>{"name":"bash","arguments":{"command":"rm -r a"}'):
            with self.subTest(t):
                self.tearDown(), self.setUp()
                r, ran = self.ran(reply(t, finish="length"))
                self.assertEqual((ran, r.ctx.metadata["outcome"]), ([], "finished"))
                self.assertIn("nothing was executed" if "function=" in t else "cut before any tool call", r.raw)

    def test_unclosed_text_finish_does_not_end_the_task(self):
        r = self.run_one([reply("<tool_call><function=finish>", finish="length"), reply("", [bash("echo tiếp")]), reply("", [FINISH])], b := Box())
        self.assertIn("echo tiếp", b.scripts)
        self.assertEqual(r.ctx.metadata["reviewed"], 1)

    def test_closed_text_calls_still_run(self):
        _, ran = self.ran(reply('<tool_call>\n{"name": "bash", "arguments": {"command": "echo 1"}}\n</tool_call>\n<tool_call><function=bash><parameter=command>echo 2</parameter></function></tool_call>'))
        self.assertEqual(ran, ["echo 1", "echo 2"])

    def test_call_emptied_by_the_length_limit_is_not_run(self):
        """Gateway trả tham số rỗng khi câu trả lời bị cắt trong lệnh (đo được 9 lần ở hai lượt công khai, một lần là `finish`)."""
        r = self.run_one([reply("", [bash("echo a"), ("finish", {})], finish="length"), reply("", [bash("echo b")]), reply("", [FINISH])], b := Box())
        self.assertEqual([s for s in b.scripts if s.startswith("echo ") and "base64" not in s], ["echo a", "echo b"])
        self.assertEqual(r.ctx.metadata["reviewed"], 1)
        self.assertEqual([x["max_tokens"] for x in self.gw.bodies[:3]], [agent.REPLY_CAP, 11_000, agent.REPLY_CAP])

    def test_finish_without_summary_is_a_real_finish(self):
        r = self.run_one([reply("", [("finish", {})])])
        self.assertEqual((r.ctx.metadata["reviewed"], r.ctx.metadata["verified"]), (1, "checked"))

    def test_write_after_a_hard_failure_waits_for_the_model(self):
        for out in ("Traceback (most recent call last):\n  File x\nKeyError: 1", "x\n[TIMEOUT after 90s]"):
            with self.subTest(out):
                self.tearDown(), self.setUp()
                box = Box(bash=lambda s: (out, 1) if s == "python3 doc.py" else ("ok", 0))
                r, ran = self.ran(reply("", [bash("python3 doc.py"), bash("python3 ghi.py"), bash("cat a.txt")]), box=box)
                self.assertEqual(ran, ["python3 doc.py", "cat a.txt"])
                self.assertIn("the earlier bash call of this same reply failed", r.raw)

    def test_plain_nonzero_exit_does_not_stop_the_rest(self):
        _, ran = self.ran(reply("", [bash("grep x a"), bash("python3 ghi.py")]), box=Box(bash=lambda s: ("", 1) if s.startswith("grep") else ("ok", 0)))
        self.assertEqual(ran, ["grep x a", "python3 ghi.py"])

    def test_refused_command_beside_finish_is_a_failure(self):
        """Lời từ chối dài hơn 400 ký tự: bản 2.1 chỉ nhìn đuôi nên coi là chạy tốt."""
        r = self.run_one([reply("", [bash("pip install easyocr && python3 ghi.py"), FINISH]), reply("", [FINISH])])
        self.assertIn("A command sent together with this finish call failed", r.raw)
        for name, text in (("bash", "[not run: " + "x" * 900 + "]"), ("la", "[unknown tool la]"), ("edit", "[bad arguments for edit: KeyError 'path']"), ("view", "[exec failed: RuntimeError x]")):
            self.assertEqual(agent.Run.went_wrong(name, text), "hard", text[:30])
        self.assertEqual(agent.Run.went_wrong("bash", "đọc được chữ [not run: x] trong tệp"), "")

    def test_finish_waits_when_work_of_the_same_reply_was_held_back(self):
        """Giữ một lệnh ghi lại rồi nhận luôn `finish` trong cùng câu trả lời là tự làm mất phần việc đó."""
        crash = lambda s: ("Traceback (most recent call last):\nKeyError: 1", 1) if s == "python3 kiem.py" else ("ok", 0)
        r, ran = self.ran(reply("", [bash("python3 kiem.py"), bash("python3 ghi.py"), FINISH]), reply("", [bash("python3 ghi.py")]), box=Box(bash=crash))
        self.assertEqual(ran, ["python3 kiem.py", "python3 ghi.py"])
        self.assertIn("finish not considered: 1 call(s)", r.raw)
        self.assertEqual(r.ctx.metadata["reviewed"], 1)

    def test_a_log_that_mentions_a_crash_is_not_a_crash(self):
        log = "Traceback (most recent call last):\n  File x\nKeyError: 1"
        for cmd, rc, want in (("cat app.log", 0, ["cat app.log", "python3 ghi.py"]), ("cat app.log", 3, ["cat app.log"]), ("python3 doc.py; ls", 0, ["python3 doc.py; ls"]), ("python3 -c 'print(open(\"x\").read())'; ls", 0, ["python3 -c 'print(open(\"x\").read())'; ls"])):
            with self.subTest((cmd, rc)):
                self.tearDown(), self.setUp()
                _, ran = self.ran(reply("", [bash(cmd), bash("python3 ghi.py")]), box=Box(bash=lambda s: (log, rc) if s == cmd else ("ok", 0)))
                self.assertEqual(ran, want)

    def test_last_call_of_a_cut_reply_is_not_trusted(self):
        """Gateway có thể tự đóng JSON của lệnh đang viết dở: tham số đọc được nhưng thiếu nội dung."""
        _, ran = self.ran(reply("", [bash("echo a"), bash("cat > /app/output/a.csv <<'E'\n1,2\nE")], finish="length"))
        self.assertEqual(ran, ["echo a"])

    def test_text_calls_have_their_own_ids(self):
        t = '<tool_call><function=bash><parameter=command>echo %d</parameter></function></tool_call>'
        self.ran(reply(t % 1), reply(t % 2))
        ids = [c["id"] for m in self.gw.bodies[-2]["messages"] for c in m.get("tool_calls") or []]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertGreaterEqual(len(ids), 2)

    def test_absurd_arguments_are_an_ordinary_mistake(self):
        r, ran = self.ran(reply("", [("bash", "[" * 9000)]))
        self.assertEqual((r.err, ran, r.ctx.metadata["outcome"]), (None, [], "finished"))

    def test_container_trouble_stays_inside_one_call(self):
        box = Box()

        async def broken(src, dst):
            raise RuntimeError("docker cp failed")
        box.upload_file = broken
        r, _ = self.ran(reply("", [bash("echo " + "a" * 30_000)]), reply("", [("read_pages", {"items": [f"/a/{i}.png" for i in range(900)]})]), box=box)
        self.assertIsNone(r.err)
        self.assertIn("exec failed: RuntimeError docker cp failed", r.raw)


class FinishV3Test(Base):
    def test_every_way_out_leaves_a_line(self):
        r = self.run_one([reply("", [FINISH])])
        self.assertIn("finish accepted at", r.raw)
        r = self.run_one([reply("", [FINISH])], verdict="Không rõ.", name="t2")
        self.assertIn("finish 2:", r.raw)
        self.assertIn("finish accepted at", r.raw)

    def test_shell_work_behind_a_screen_is_a_new_state(self):
        """Sau lần soát, model gọi thẳng chương trình bằng bash: mã không thấy dữ liệu sau màn hình, nên bản mới phải được soát lại chứ không được coi là đã soát."""
        for cmd, audits in (("python3 /tmp/w/bam.py", 2), ("cat /tmp/w/ghi.txt", 1)):
            with self.subTest(cmd):
                self.tearDown(), self.setUp()
                seen = []
                self.run_one([reply("", [FINISH]), reply("", [bash(cmd)]), reply("", [FINISH])], Digest(SCREEN),
                             verdict=lambda b: seen.append(1) or reply("- a: is 1, should be 2, because x" if len(seen) == 1 else "OK"))
                self.assertEqual(len(seen), audits)

    def test_edit_that_runs_a_program_is_a_new_state(self):
        for then, audits in (("python3 /tmp/w/bam.py", 2), ("cat /tmp/w/a.py", 1)):
            with self.subTest(then):
                self.tearDown(), self.setUp()
                seen = []
                self.run_one([reply("", [FINISH]), reply("", [("edit", {"path": "/tmp/w/a.py", "old": "a", "new": "b", "then": then})]), reply("", [FINISH])], Digest(SCREEN),
                             verdict=lambda b: seen.append(1) or reply("- a: is 1, should be 2, because x" if len(seen) == 1 else "OK"))
                self.assertEqual(len(seen), audits)

    def test_direct_http_write_on_a_site_is_a_new_state(self):
        seen = []
        r = self.run_one([reply("", [FINISH]), reply("", [bash("curl -s -X POST -d a=1 http://x/luu")]), reply("", [FINISH])], Digest(SITE),
                         verdict=lambda b: seen.append(1) or reply("- a: is 1, should be 2, because x" if len(seen) == 1 else "OK"))
        self.assertEqual((len(seen), r.ctx.metadata["verified"]), (2, "checked"))

    def test_coming_back_to_an_old_screen_is_said(self):
        box, n = Box(card=SCREEN), []

        def screen(s):
            n.append(1)
            return json.dumps({"shot": "final", "w": 1280, "h": 720, "b64": {2: "QUJD", 3: "REVG", 4: "QUJD"}.get(len(n), "R0hJ")})
        box.screen = screen
        click = reply("", [("gui", {"actions": [{"type": "click", "x": 1, "y": 1}]})])
        r = self.run_one([click, click, click, reply("", [FINISH])], box)
        self.assertEqual(r.raw.count("is identical to the one 2 turns ago"), 1)


class Digest(Box):
    """Container giả có dấu trạng thái cố định: mọi thay đổi nằm ở chỗ mã không đọc được."""

    def __init__(self, card):
        super().__init__(card=card, check={"bad": [], "changed": [], "files": ["/app/output/a.json"], "show": ["x"], "writes": [], "digest": "abc"})


class ErrorV3Test(Base):
    def test_refused_key_is_reported_at_once(self):
        for e, name in ((error(401, "bad key"), "AuthenticationError"), (error(403, "no"), "PermissionDeniedError"), (error(404, "x"), "NotFoundError"), (error(400, "IDG-00000418: virtual key or proxy model invalid"), "BadRequestError")):
            with self.subTest(name):
                self.tearDown(), self.setUp()
                r = self.run_one([e])
                self.assertEqual((type(r.err).__name__, len(self.gw.bodies), r.ctx.metadata["outcome"]), (name, 1, f"gateway:{name}"))

    def test_refusal_after_good_calls_is_tried_again_then_the_work_is_kept(self):
        r = self.run_one([reply("", [bash("python3 ghi.py")]), error(403, "no")])
        self.assertEqual((r.err, len(self.gw.bodies), r.ctx.metadata["outcome"]), (None, 4, "gateway:PermissionDeniedError"))
        self.assertIn("the state reached so far is kept", r.raw)
        r = self.run_one([reply("", [bash("python3 ghi.py")]), error(403, "no"), reply("", [FINISH])], name="t2")
        self.assertEqual((r.err, r.ctx.metadata["outcome"]), (None, "finished"))

    def test_server_error_surfaces_only_when_nothing_ever_worked(self):
        with mock.patch.object(llm.LLM, "_backoff", mock.AsyncMock()), mock.patch.object(llm.Gate, "failed", lambda s: None):
            r = self.run_one([error(500, "hỏng")])
            self.assertEqual((type(r.err).__name__, r.ctx.metadata["outcome"]), ("InternalServerError", "gateway:InternalServerError"))
            r = self.run_one([reply("", [bash("python3 ghi.py")]), error(500, "hỏng")], name="t2")
            self.assertEqual((r.err, r.ctx.metadata["outcome"]), (None, "gateway:InternalServerError"))

    BODIES = (raw("<html>502</html>", "text/html"), raw(""), raw('{"id": "x", "choi'), raw("null"), raw("[]"), raw("{}"), raw('{"choices": null}'), raw('{"choices": [{"index": 0}]}'))

    def test_an_unreadable_answer_is_sent_again(self):
        """Một câu trả lời 200 không phải câu trả lời của model: trước đây làm sập cả lượt, ở mọi vai."""
        for x in self.BODIES:
            with self.subTest(x["_raw"]), mock.patch.object(llm.LLM, "_backoff", mock.AsyncMock()):
                self.tearDown(), self.setUp()
                r = self.run_one([reply("", [bash("python3 ghi.py")]), x, reply("", [FINISH])])
                self.assertEqual((r.err, r.ctx.metadata["outcome"], len(self.gw.bodies)), (None, "finished", 4))

    def test_usage_without_numbers_is_counted_as_unknown(self):
        for u in ({}, {"prompt_tokens": None, "completion_tokens": None}, {"prompt_tokens": 5}):
            with self.subTest(u):
                self.tearDown(), self.setUp()
                r = self.run_one([{**reply("", [bash("echo 1")]), "usage": u}, reply("", [FINISH])])
                self.assertEqual((r.err, r.ctx.metadata["outcome"]), (None, "finished"))
                self.assertGreater(r.ctx.metadata["unverified_tokens"], 0)

    def test_unreadable_answers_in_side_roles(self):
        with mock.patch.object(llm.LLM, "_backoff", mock.AsyncMock()):
            seen = []
            r = self.run_one([reply("", [FINISH])], verdict=lambda b: seen.append(1) or raw("<html>", "text/html"))
            self.assertEqual((r.err, r.ctx.metadata["audit"], r.ctx.metadata["verified"]), (None, "failed:EmptyReply", "unverified"))
            self.assertLessEqual(len(seen), 4)
            r = self.run_one([raw("null"), reply('{"open":[]}'), reply("", [FINISH])], Box(card=SITE), name="t2")
            self.assertEqual((r.err, r.ctx.metadata["outcome"]), (None, "finished"))

    def test_only_unreadable_answers_keep_their_own_name(self):
        with mock.patch.object(llm.LLM, "_backoff", mock.AsyncMock()), mock.patch.object(llm.Gate, "failed", lambda s: None):      # bỏ quãng nghỉ 45 giây khi gateway hỏng liên tục
            r = self.run_one([raw("null")])
            self.assertEqual((type(r.err).__name__, r.ctx.metadata["outcome"]), ("EmptyReply", "gateway:EmptyReply"))
            r = self.run_one([reply("", [bash("cat a")]), raw("null")], name="t2")
            self.assertEqual((r.err, r.ctx.metadata["outcome"]), (None, "gateway:EmptyReply"))

    def test_no_route_to_the_gateway_is_not_a_hang(self):
        """SDK dùng httpx2 nên so bằng lớp của httpx luôn sai: mất mạng vài phút bị coi là model treo và bỏ sau 4 lần."""
        import httpx
        import openai
        cause = type("ConnectTimeout", (Exception,), {})()

        async def create(**kw):
            n.append(1)
            raise openai.APITimeoutError(request=httpx.Request("POST", "http://x")) from cause
        n = []
        x = llm.LLM("http://127.0.0.1:9/v1", "k", "t")
        x.client.chat.completions.create = create

        async def go():
            with mock.patch.object(llm.LLM, "_backoff", mock.AsyncMock()) as wait:
                with self.assertRaises(openai.APIConnectionError):
                    await x.chat("v-pro", [{"role": "user", "content": "a"}], deadline=time.monotonic() + 500)
                return wait.await_count
        with mock.patch.object(llm.Gate, "failed", lambda s: None):
            self.assertEqual((asyncio.run(go()), len(n)), (llm.LLM.DOWN - 1, llm.LLM.DOWN))

    def test_a_locked_log_does_not_end_the_task(self):
        real = Path.open

        def locked(p, *a, **k):
            if p.name == "usage.jsonl" and not hits:
                hits.append(1)
                raise PermissionError("đang bị giữ")
            return real(p, *a, **k)
        hits = []
        with mock.patch.object(Path, "open", locked):
            r = self.run_one([reply("", [FINISH])])
        self.assertEqual((r.err, hits, r.ctx.metadata["calls"]), (None, [1], 2))

    def test_a_bug_in_the_harness_is_named_and_keeps_the_work(self):
        """Lỗi lạ sau khi đã có việc làm xong: lượt giữ trạng thái cho bộ chấm, nhưng lỗi phải hiện rõ trong metadata và trajectory. Chưa làm được gì thì lỗi nổi lên."""
        for cmd, err in (("echo 1", ZeroDivisionError), ("python3 ghi.py", type(None))):
            with mock.patch.object(agent.Run, "tag", side_effect=ZeroDivisionError("lỗi mã")):
                r = self.run_one([reply("", [bash(cmd)]), reply("", [FINISH])], name=cmd[:4])
            self.assertIsInstance(r.err, err)
        self.assertEqual(r.ctx.metadata["outcome"], "crashed:ZeroDivisionError")
        self.assertIn("lỗi mã", r.raw)


class NamesV3Test(Base):
    def test_model_names(self):
        for env, want in (("a/v-swift,a/v-flash,a/v-pro", "a/v-pro"), ("v-pro", "v-pro"), ("a/v-pro, a/v-pro", "a/v-pro"), ('"a/v-swift";"a/v-pro"', "a/v-pro"), ("x/V_Pro,x/v-swift", "x/V_Pro"), ("x/vnpt-v-pro-1,x/v-swift", "x/vnpt-v-pro-1"),
                          ("a/v-pro,a/v-pro-mini", "a/v-pro"), ("a/v-pro,b/v-pro", None), ("a/v-swift", None), ("", None)):
            with self.subTest(env), mock.patch.dict(os.environ, {"VNPTAI_MODELS": env}):
                if want:
                    self.assertEqual(llm.pick_model("v-pro", llm.model_names()), want)
                else:
                    self.assertRaises(llm.ModelConfigError, llm.pick_model, "v-pro", llm.model_names())
        names = ["a/v-pro", "b/v-pro"]                                       # trùng: chỉ tên mà Harbor truyền cho lượt mới phân định được
        self.assertEqual(llm.pick_model("v-pro", names, "b/v-pro"), "b/v-pro")
        self.assertRaises(llm.ModelConfigError, llm.pick_model, "v-pro", names, "c/v-pro")
        with mock.patch.dict(os.environ, {"VNPTAI_MODELS": ""}):
            self.assertEqual(llm.pick_model("v-pro", llm.model_names("t/v-pro")), "t/v-pro")

    def test_wrong_configuration_sends_nothing(self):
        for env in ("", "a/v-swift", "a/v-pro,b/v-pro"):
            with self.subTest(env), mock.patch.dict(os.environ, {"VNPTAI_MODELS": env}):
                box = Box()
                r = self.run_one([reply("", [FINISH])], box, name=f"t{len(env)}")
                self.assertEqual((type(r.err).__name__, len(self.gw.bodies), box.scripts, r.ctx.metadata["outcome"]), ("ModelConfigError", 0, [], "config_error"))

    def test_reasoning_follows_the_kind_of_model_not_its_spelling(self):
        with mock.patch.dict(os.environ, {"VNPTAI_MODELS": "x/V_PRO"}):
            self.run_one([reply("", [FINISH])])
        self.assertEqual((self.gw.bodies[0]["model"], self.gw.bodies[0]["reasoning_effort"]), ("x/V_PRO", "medium"))
        self.assertNotIn("chat_template_kwargs", self.gw.bodies[0])


class EdgeV3Test(_Clock):
    """Báo xong ngay trước và ngay sau từng mốc giờ; đếm đúng số lời gọi."""
    test_warning_marks = test_command_never_runs_past_the_limit = test_late_finish_is_confirmed_without_examiner = test_facts_and_faults_by_the_clock = None
    test_known_fault_near_the_end_is_written_down = test_no_model_call_after_stop = test_budget_gone_between_two_steps_keeps_the_files = None

    def test_marks(self):
        for at, audits, calls, state in ((431, 1, 3, "checked"), (478, 1, 3, "checked"), (485, 0, 3, "unverified"), (517, 0, 3, "unverified"), (521, 0, 2, "unverified"), (546, 0, 2, "unverified")):
            with self.subTest(at):
                self.shift, self.zero = 0.0, time.monotonic()
                r = self.run_one([reply("", [bash("tua")]), reply("", [FINISH])], Box(bash=self.jump(at)), name=f"m{at}")
                seen = sum("independent examiner" in b["messages"][0]["content"] for b in self.gw.bodies)
                self.assertEqual((r.err, seen, len(self.gw.bodies), r.ctx.metadata["verified"]), (None, audits, calls, state))

    def test_last_write_is_never_held_back(self):
        """Sát giờ, chính harness dặn ghi và finish trong một câu trả lời: phép kiểm đi trước có văng lỗi thì tệp vẫn phải được ghi."""
        for at, want in ((400, 1), (512, 1), (548, 1)):
            with self.subTest(at):
                self.shift, self.zero, ran = 0.0, time.monotonic(), []

                def sh(s):
                    ran.append(s)
                    return self.jump(at)(s) if s == "tua" else ("Traceback (most recent call last):\nKeyError: 1", 1) if s == "python3 kiem.py" else ("ok", 0)
                r = self.run_one([reply("", [bash("tua")]), reply("", [bash("python3 kiem.py"), bash("python3 ghi.py"), FINISH]), reply("", [bash("python3 ghi.py")]), reply("", [FINISH])], Box(bash=sh), name=f"w{at}")
                self.assertEqual(r.err, None)
                self.assertGreaterEqual(ran.count("python3 ghi.py"), want)

    def test_second_examination_has_its_own_mark(self):
        for at, audits in ((361, 2), (436, 2), (445, 1)):
            with self.subTest(at):
                self.shift, self.zero, seen = 0.0, time.monotonic(), []
                box = Digest(SCREEN)
                box.bash = lambda s: self.jump(at)(s) if s == "python3 tua.py" else ("ok", 0)
                r = self.run_one([reply("", [FINISH]), reply("", [bash("python3 tua.py")]), reply("", [FINISH])], box, name=f"s{at}",
                                 verdict=lambda b: seen.append(1) or reply("- a: is 1, should be 2, because x" if len(seen) == 1 else "OK"))
                self.assertEqual((r.err, len(seen), r.ctx.metadata["verified"]), (None, audits, "checked" if audits == 2 else "unverified"))


class GuardV3Test(unittest.TestCase):
    def test_reading_is_told_from_writing(self):
        for x in ("ls -la /app; cat x.txt | head -5", "grep -n 'a > b' f.txt", "for f in *.txt; do echo $f; cat \"$f\"; done", "python3 - <<'EOF'\nimport json,os\nprint(len(json.load(open('/tmp/w/a.json'))), os.path.exists('x'))\nEOF",
                  "cat f 2>/dev/null", 'python3 -c "print(1)"', "pdftotext -layout a.pdf - | head", "sed -n '1,5p' a", "if [ -f x ]; then cat x; fi", "python3 - <<'EOF'\nimport openpyxl, sys\nfrom collections import Counter\nprint('a', file=sys.stderr)\nEOF"):
            self.assertTrue(guard.reads_only(x), x)
        for x in ("rm x", "echo hi > f", "cat > f <<'EOF'\nabc\nEOF", "python3 - <<'EOF'\nopen('/app/output/a','w').write('x')\nEOF", "python3 /tmp/w/do.py", "python3 - <<'EOF'\nfrom web import *\nsubmit(1)\nEOF", "curl http://x/a",
                  "sed -i s/a/b/ f", "find . -delete", "xdotool key a", "cat a | tee b", "echo $(rm x)", 'echo "$(rm x)"', "ls `rm x`", "pdftotext a.pdf", "awk '{print > \"f\"}' a", "for f in *; do rm $f; done", "cat a | xargs rm",
                  "python3 - <<'EOF'\nfrom client import approve\napprove('HD-1')\nEOF", "python3 - <<'EOF'\nimport json, api\nEOF", "python3 - <<'EOF'\nimport os\nf=open(os.path.join('d','k.txt'),'w')\nprint(1, file=f)\nEOF"):
            self.assertFalse(guard.reads_only(x), x)
        self.assertTrue(guard.direct_http("curl -s http://x/luu \\\n  -X POST \\\n  -d a=1"))
        self.assertFalse(guard.direct_http("curl -s http://x/xem"))


if __name__ == "__main__":
    unittest.main()
