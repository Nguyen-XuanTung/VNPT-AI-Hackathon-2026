"""V4: chia việc cho ba model, màn hình không có lối tắt, chứng cứ cho người soát, đọc lại trang còn nghi ngờ."""
import asyncio
import json
import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from bengbeng import agent, guard, llm
from tests.gateway import error, reply
from tests.test_agent import FINISH, Base, Box

SCREEN = {"card": "x", "scans": [], "gui": "http", "site": ""}
X11 = {"card": "x", "scans": [], "gui": "x11", "site": ""}
bash = lambda c: ("bash", {"command": c})
gui = lambda *a: ("gui", {"actions": list(a)})
CLICK = {"type": "click", "x": 10, "y": 20}


def drivers(gw):
    """Model lái từng bước, theo thứ tự gửi."""
    return [b["model"].split("-")[-1] for b in gw.bodies if b.get("tools")]


class ModeTest(Base):
    def steps(self, n, **kw):
        return [reply(f"bước {i}", [bash(f"cat {i}")], reasoning=f"nghĩ {i}") for i in range(n)] + [reply("", [FINISH])]

    def test_pro_alone_in_a_and_b(self):
        for m, read in (("a", "v-flash"), ("b", "v-pro")):
            r = self.run_one(self.steps(4), Box(card={"card": "x", "scans": ["/app/files/1.png"], "gui": "", "site": ""}), name=m, mode=m)
            self.assertEqual((r.err, set(drivers(self.gw)), r.ctx.metadata["mode"]), (None, {"pro"}, m))
            self.assertEqual([b["model"] for b in self.gw.bodies if "transcribe" in b["messages"][0]["content"]][0], "mock/" + read)

    def test_swift_goes_on_after_two_steps(self):
        r = self.run_one(self.steps(5), mode="d")
        self.assertEqual((r.err, drivers(self.gw)), (None, ["pro", "pro"] + ["swift"] * 4))
        self.assertEqual(self.gw.bodies[-1]["model"], "mock/v-pro")          # người soát
        self.assertEqual(r.ctx.metadata["verified"], "checked")
        self.assertEqual(sum(x[0] for x in r.ctx.metadata["tokens"].values()), 7)

    def test_reasoning_of_another_model_is_not_sent_but_every_call_keeps_its_answer(self):
        self.run_one(self.steps(5), mode="d")
        for b in self.gw.bodies[2:6]:
            thought = [m["content"] for m in b["messages"] if m.get("reasoning_content")]
            self.assertTrue(all(t not in ("bước 0", "bước 1") for t in thought), thought)
            ids = [c["id"] for m in b["messages"] for c in m.get("tool_calls") or []]
            self.assertEqual(ids, [m["tool_call_id"] for m in b["messages"] if m["role"] == "tool"])
            self.assertIn("chat_template_kwargs", b)
            self.assertNotIn("reasoning_effort", b)

    def test_pro_comes_back_when_a_step_goes_wrong_and_stays_after_the_second_time(self):
        def sh(s):
            return ("Traceback (most recent call last):\nKeyError: 1", 1) if "hỏng" in s else ("ok", 0)
        self.run_one([reply("", [bash(f"python3 hỏng{i}.py" if i in (2, 5) else f"cat {i}")]) for i in range(11)] + [reply("", [FINISH])], Box(bash=sh), mode="d")
        self.assertEqual(drivers(self.gw), ["pro", "pro", "swift", "pro", "pro", "swift"] + ["pro"] * 6)

    def test_a_helper_that_does_not_answer_is_replaced_at_once(self):
        def f(body):
            if body["model"].endswith("swift"):
                return error(503)
            k = sum(m["role"] == "assistant" for m in body["messages"])
            return reply("", [bash(f"ghi {k}")] if k < 5 else [FINISH])
        box = Box()
        with mock.patch.object(llm.Gate, "failed", lambda s: None):
            r = self.run_one([f], box, mode="d")
        self.assertEqual((r.err, r.ctx.metadata["outcome"]), (None, "finished"))
        self.assertEqual([x for x in box.scripts if x.startswith("ghi")], [f"ghi {i}" for i in range(5)])
        self.assertLessEqual(drivers(self.gw).count("swift"), 4)

    def test_a_helper_that_is_not_offered(self):
        with mock.patch.dict(os.environ, {"VNPTAI_MODELS": "x/v-pro"}):
            r = self.run_one(self.steps(4), Box(card={"card": "x", "scans": ["/app/files/1.png"], "gui": "", "site": ""}), mode="d")
        self.assertEqual((r.err, set(drivers(self.gw)), r.ctx.metadata["outcome"]), (None, {"v-pro".split("-")[-1]}, "finished"))

    def test_screen_work_is_handed_over_only_after_the_work_list(self):
        plan = reply("DANH SÁCH VIỆC: " + "HS-01 duyệt vì đủ hồ sơ; " * 12, [gui(CLICK)])
        look, act = reply("nhìn", [gui({"type": "shot"})]), reply("", [gui(CLICK)])
        n = [0]

        def screen(_):
            n[0] += 1
            return json.dumps({"shot": "final", "w": 1280, "h": 720, "b64": f"QUJ{n[0]:04d}"})
        box = Box(card=SCREEN)
        box.screen = screen
        self.run_one([look, look, look, plan, act, act, reply("", [FINISH])], box, mode="e")
        self.assertEqual(drivers(self.gw), ["pro"] * 4 + ["swift"] * 3)
        same = iter([1, 3, 4, 2])                                              # lần bấm thứ hai của model phụ không đổi gì: V Pro trở lại ngay
        box = Box(card=SCREEN)
        box.screen = lambda _: "\n".join([json.dumps({"log": "the screen did not change after these actions"})] * ((k := next(same, 9)) == 2) + [json.dumps({"shot": "final", "w": 1280, "h": 720, "b64": f"QUI{k:04d}"})])
        self.run_one([plan, act, act, act, reply("", [FINISH])], box, name="t3", mode="e")
        self.assertEqual(drivers(self.gw), ["pro", "pro", "swift", "pro", "pro"])
        self.run_one(self.steps(5), name="t2", mode="e")
        self.assertEqual(set(drivers(self.gw)), {"pro"})                     # không phải màn hình: V Pro lái hết


class NotesByCodeTest(Base):
    """Những điều mã ghi hộ để model khỏi tốn bước hỏi lại."""

    def test_files_the_model_wrote_are_listed_once_in_the_last_message(self):
        made = iter(['{"/tmp/w/a.json": "list of 3"}', '{"/tmp/w/b.py": "9 lines"}', '{"/tmp/w/a.json": "list of 4"}', None])

        def run(s):
            x = next(made, None)
            return "xong" + (f"\n\x1eMADE {x}" if x else ""), 0
        r = self.run_one([reply("", [bash(f"python3 {i}.py")]) for i in range(4)] + [reply("", [FINISH])], Box(bash=run))
        self.assertIsNone(r.err)
        last = [b["messages"][-1]["content"] for b in self.gw.bodies if b.get("tools")]
        self.assertNotIn("YOUR FILES", last[0])
        self.assertIn("- /tmp/w/a.json: list of 3]", last[1])
        self.assertTrue(last[4].endswith("- /tmp/w/a.json: list of 4\n- /tmp/w/b.py: 9 lines]"), last[4][-200:])
        self.assertNotIn("MADE", json.dumps(self.gw.bodies) + r.raw)
        self.assertEqual(json.dumps(self.gw.bodies[4]["messages"]).count("YOUR FILES"), 1)

    def test_record_pages_of_the_survey_are_folded_after_a_few_steps(self):
        many = "== /don/4\n" + "nội dung bản ghi " * 200
        box = Box(card={"card": "quy định", "scans": [], "gui": "", "site": "http://x/"})
        box.pages = lambda w: json.dumps({"card": "TRANG\n== /don/1\nmột\n" + many + "\nTỆP ĐÍNH KÈM", "scans": [], "fold": many} if w[0] == "card" else {"ask": []})
        steps = [reply("", [bash(f"cat {i}")]) for i in range(6)] + [reply("", [FINISH])]
        for name, cfg, folded in (("a", {}, [False] * 4 + [True] * 3), ("b", {"mode": "b"}, [False] * 7)):
            self.assertIsNone(self.run_one(list(steps), box, name=name, **cfg).err)
            first = [b["messages"][1]["content"] for b in self.gw.bodies if b.get("tools")]
            self.assertEqual([many not in x for x in first], folded)
            self.assertTrue(all("quy định" in x and "/don/1\nmột" in x and "TỆP ĐÍNH KÈM" in x for x in first))

    def test_links_first_seen_in_the_last_round_are_not_called_judged(self):
        box, sent = Box(card={"card": "x", "scans": [], "gui": "", "site": "http://x/"}), []
        box.pages = lambda w: sent.append(w) or json.dumps({"card": "TRANG", "scans": []} if w[0] == "card" else {"ask": ["a", "b"]})
        self.assertIsNone(self.run_one([reply('{"open":[1]}')] * 3 + [reply("", [FINISH])], box).err)
        self.assertEqual([w for w in sent if w[0] != "start"], [["open", "1", "-"]] * 3 + [["card", "-", "1,2"]])
        sent.clear()
        self.assertIsNone(self.run_one([reply('{"open":[1]}'), reply('{"open":[]}'), reply("", [FINISH])], box, name="t2").err)
        self.assertEqual(sent[-1], ["card", "-", "-"])                       # đã được cân nhắc và để đóng


class ScreenTest(Base):
    def test_commands_of_the_model_run_caged_and_the_harness_does_not(self):
        for card in (SCREEN, X11):
            box = Box(card=card)
            self.run_one([reply("", [bash("cat a"), ("edit", {"path": "/tmp/w/a", "edits": [{"old": "1", "new": "2"}], "then": "cat b"}), ("view", {"items": ["/app/a.png"]}), gui(CLICK)]), reply("", [FINISH])], box, name=card["gui"])
            for s, c in zip(box.scripts, box.cmds):
                mine = "gui.py" in s or "probe.py" in s
                self.assertEqual("cage.py cfg=" in c, not mine, s[:80])
        box = Box()
        self.run_one([reply("", [bash("curl http://x")]), reply("", [FINISH])], box, name="web")
        self.assertFalse(any("cage.py" in c for c in box.cmds))

    def test_screen_work_done_from_bash_reaches_the_examiner(self):
        n = [0]

        def screen(_):
            n[0] += 1
            return json.dumps({"shot": "final", "w": 1280, "h": 720, "b64": f"QUJ{n[0]:04d}"})
        box = Box(card=X11)
        box.screen = screen
        self.run_one([reply("", [gui(CLICK)]), reply("", [bash("export A=1\nxdotool mousemove 5 5 click 1 type HS-03")]), reply("", [FINISH])], box)
        seen = json.dumps(self.gw.bodies[-1]["messages"], ensure_ascii=False)
        self.assertIn("from bash: xdotool mousemove 5 5 click 1 type HS-03", seen)
        self.assertIn("[screen after step 2, bash]", seen)

    def test_a_try_to_reach_the_program_is_answered_and_counted(self):
        r = self.run_one([reply("", [bash("curl -s http://desk:8000/api")]), reply("", [FINISH])], Box(card=SCREEN))
        self.assertIn("only through the gui tool", r.raw)
        self.assertEqual(r.ctx.metadata["network_attempts"], 1)

    def test_network_words(self):
        for x in ("curl -s http://a/b", "wget http://a", "python3 -c 'import requests; requests.get(1)'", "echo > /dev/tcp/a/80", "python3 - <<'E'\nimport urllib.request\nE"):
            self.assertTrue(guard.any_network(x), x)
        for x in ("cat /app/files/curl.txt", "grep -n socket a.txt", "python3 solve.py", "pdftotext a.pdf -", "ls /usr/lib/curl/"):
            self.assertFalse(guard.any_network(x), x)

    def test_the_examiner_gets_actions_and_pictures_but_no_opinion_of_the_worker(self):
        n = [0]

        def screen(_):
            n[0] += 1
            return json.dumps({"shot": "final", "w": 1280, "h": 720, "b64": f"QUJ{n[0]:04d}"})
        box = Box(card=SCREEN)
        box.screen = screen
        fill = {"type": "fill", "x": 100, "y": 200, "text": "HS-01"}
        self.run_one([reply("tôi tin rằng HS-01 là đúng", [gui(fill, CLICK)], reasoning="lập luận riêng")] + [reply("", [gui(CLICK)])] * 11 + [reply("", [("finish", {"summary": "đã làm đúng hết"})])], box)
        b = next(b for b in self.gw.bodies if "independent examiner" in b["messages"][0]["content"])
        parts = b["messages"][1]["content"]
        text = "\n".join(p["text"] for p in parts if p["type"] == "text")
        self.assertIn('fill(100,200) text="HS-01"; click(10,20)', text)
        self.assertEqual(sum(p["type"] == "image_url" for p in parts), 9)     # tám ảnh sau thao tác và màn hình lúc này
        for x in ("tôi tin rằng", "đã làm đúng hết", "lập luận riêng"):
            self.assertNotIn(x, text)

    def test_the_examiner_gets_the_pages_behind_the_writes(self):
        self.run_one([reply("tôi tin rằng đúng", [bash("cat a")]), reply("", [FINISH])], Box(check={"bad": [], "changed": [], "files": ["/app/output/a.json"], "show": ["x"], "writes": ["HTTP 200 POST /phieu/P-1/duyet {}"], "digest": "d", "behind": "PAGES OF THE RECORDS: đã rút lại"}))
        b = json.dumps(self.gw.bodies[-1], ensure_ascii=False)
        self.assertIn("đã rút lại", b)
        self.assertNotIn("tôi tin rằng", b)

    def test_what_was_enforced_is_written_in_the_metadata(self):
        r = self.run_one([reply("", [FINISH])], Box(card=SCREEN, check={"bad": [], "changed": [], "files": ["/app/output/a.json"], "show": ["x"], "writes": [], "digest": "d", "cage": ['{"hide": null, "net": true}']}))
        self.assertEqual((r.ctx.metadata["cage"], r.ctx.metadata["gui"]), (['{"hide": null, "net": true}'], "http"))


class SetupTest(unittest.TestCase):
    def test_a_home_line_is_given_more_time_before_the_clock_starts(self):
        """Khối này nuốt mọi lỗi, nên phải thấy tận mắt là nó có chạy."""
        for profile, want in (("public", (200, 6, 0.8)), ("private", ())):
            asked = []

            async def reach(url, *a):
                asked.append((url, tuple(map(lambda v: v if v < 1 else round(v), a))))
                return 1.5
            with tempfile.TemporaryDirectory() as t, mock.patch.object(agent, "reach", reach), mock.patch.object(agent, "gate", lambda: mock.Mock(profile=profile)), \
                    mock.patch.object(agent.HarnessAgent, "model_connection", mock.Mock(resolved_base_url="https://gw.vn/v1"), create=True):
                a = agent.HarnessAgent(Path(t))
                asyncio.run(a.setup(Box()))
            self.assertEqual((asked, a.waited), ([("https://gw.vn/v1", want)], 1.5))


class ReaderTest(Base):
    def test_only_doubtful_pages_are_read_again_and_only_a_clearer_reading_is_kept(self):
        seen = []

        def f(body):
            if body.get("tools"):
                return reply("", [FINISH])
            n = sum(p["type"] == "image_url" for p in body["messages"][1]["content"])
            seen.append((body["model"].split("-")[-1], n))
            if body["model"].endswith("flash"):
                return reply("\n".join(f"=== [{i + 1}]\n" + ("mã 1(?)3(?)" if i in (1, 3) else f"rõ {i}") for i in range(n)))
            return reply("=== [1]\nmã 123\n=== [2]\nmờ (?) (?) (?)")
        r = self.run_one([f], Box(card={"card": "x", "scans": [f"/app/files/{i}.png" for i in range(6)], "gui": "", "site": ""}))
        self.assertEqual((r.err, seen), (None, [("flash", 6), ("swift", 2)]))
        text = next(s["message"] for s in r.traj["steps"] if "TASK" in s["message"])
        self.assertIn("mã 123", text)
        self.assertEqual(text.count("mã 1(?)3(?)"), 1)
        self.assertNotIn("mờ", text)

    def test_reading_one_record_per_call_is_pointed_out_once(self):
        """Lời nhắc hiện sau lần thứ hai mở một bản ghi riêng lẻ, chỉ một lần, và không hiện trong lượt ghi."""
        one = lambda i: reply("", [gui({"type": "double_click", "x": 60, "y": 180 + 40 * i}, {"type": "shot"})])
        write = lambda i: reply("", [gui({"type": "fill", "x": 60, "y": 180, "text": "a"}, {"type": "click", "x": 9, "y": 9}, {"type": "double_click", "x": 60, "y": 180 + 40 * i})])
        for steps, n in (([one(0), one(1), one(2), one(3), one(4)], 1), ([one(0), write(1), write(2), write(3)], 0), ([reply("", [gui({"type": "goto", "url": f"h/{i}"})]) for i in range(3)], 1)):
            r = self.run_one([*steps, reply("", [FINISH])], Box(card=SCREEN), name=f"n{len(steps)}{n}")
            self.assertEqual((r.err, r.raw.count("[harness: so far each call looked at one screen")), (None, n))

    def test_many_shots_in_one_call_come_back_as_text(self):
        """Từ năm ảnh trở lên: V Flash chép chữ, chữ vào tệp cho script, chỉ ảnh cuối tới V Pro. Bộ đọc hỏng thì ảnh vẫn tới V Pro."""
        for dead in ("", "empty", "dead"):
            seen, last = [], []

            def f(body):
                if body.get("tools"):
                    last.append(body["messages"])
                    return reply("", [gui(*[x for i in range(6) for x in ({"type": "goto", "url": f"h/phieu/{i}"}, {"type": "shot"})])]) if len(last) == 1 else reply("", [FINISH])
                n = sum(p["type"] == "image_url" for p in body["messages"][1]["content"])
                seen.append((body["model"].split("-")[-1], n))
                if dead == "empty" and seen[-1][0] != "pro":
                    return reply("\n".join(f"=== [{i + 1}]" for i in range(n)))
                return {"_status": 500, "error": {"message": "x"}} if dead == "dead" else reply("\n".join(f"=== [{i + 1}]\nHạn: {i + 1}/12/2026\nChữ ký số: chưa có" for i in range(n)))
            box = Box(card=SCREEN)
            calls = [0]

            def screen(_):
                calls[0] += 1
                return json.dumps({"shot": "final", "w": 1280, "h": 720, "b64": "QUJD"}) if calls[0] == 1 else "\n".join(json.dumps({"shot": f"shot{i + 1}" if i < 6 else "final", "w": 1280, "h": 720, "b64": f"QUJ{0 if i == 1 else i:04d}"}) for i in range(7))
            box.screen = screen
            r = self.run_one([f], box, name=f"dead{dead}")
            got = next(m["content"] for m in last[1] if m["role"] == "tool")
            words, pics = " ".join(p.get("text", "") for p in got), sum(p["type"] == "image_url" for p in got)
            self.assertIsNone(r.err)
            if dead == "dead":
                self.assertEqual(pics, 6)
                continue
            self.assertEqual((seen[0], {m for m, _ in seen[1:]}, pics), (("flash", 6), {"pro"} if dead else set(), 1))              # bảy ảnh, hai ảnh trùng nhau chỉ đọc một lần
            for w in ("[shot3 h/phieu/2]", "Hạn: 2/12/2026", "shot2 h/phieu/1: same screen as shot1 h/phieu/0", "/tmp/w/pages"):
                self.assertIn(w, words)
            self.assertNotIn("Signature places", words)                      # màn hình có chữ "chữ ký" không phải trang có ô ký

    def test_a_reader_that_hangs_is_replaced_at_once_and_the_batch_is_not_split(self):
        seen = []

        def f(body):
            if body.get("tools"):
                return reply("", [FINISH])
            n = sum(p["type"] == "image_url" for p in body["messages"][1]["content"])
            seen.append((body["model"].split("-")[-1], n))
            time.sleep(0 if body["model"].endswith("swift") else 7)      # llm.chat() chờ ít nhất 5 giây
            return reply("\n".join(f"=== [{i + 1}]\nrõ {i}" for i in range(n)))
        with mock.patch.object(agent, "READ_CUT", 0.5):
            r = self.run_one([f], Box(card={"card": "x", "scans": [f"/app/files/{i}.png" for i in range(4)], "gui": "", "site": ""}))
        self.assertEqual((r.err, seen), (None, [("flash", 4), ("swift", 4)]))
        self.assertIn("rõ 3", r.raw)

    def test_a_single_page_moves_on_to_another_model_with_more_patience_each_time(self):
        seen, real = [], llm.LLM._once

        async def once(s, body, kind, cut, hangs, *a):
            if isinstance(body["messages"][1]["content"], list):             # chỉ lời gọi đọc ảnh, không tính người soát
                seen.append((kind, hangs))
                if kind != "pro":
                    raise asyncio.TimeoutError()
            return await real(s, body, kind, cut, hangs, *a)
        with mock.patch.object(llm.LLM, "_once", once):
            r = self.run_one([lambda body: reply("", [FINISH]) if body.get("tools") else reply("=== [1]\nrõ")], Box(card={"card": "x", "scans": ["/app/files/1.png"], "gui": "", "site": ""}))
        self.assertEqual((r.err, seen), (None, [("flash", 0), ("swift", 1), ("pro", 2)]))
        self.assertIn("rõ", r.raw)

    def test_signature_places_are_checked_by_a_second_model(self):
        """V Flash chép ô ký trống thành có ký; V Swift chỉ nhìn ô ký và sửa lại. Trang không có ô ký thì không hỏi; V Swift hỏng thì nói rõ trang chưa được kiểm."""
        page = "Người giao\n(ký, ghi rõ họ tên)\n<signature>\nLan\nNgười nhận\n(ký, ghi rõ họ tên)\n<signature>\nTrí"
        for case, swift in (("ok", "=== [1]\nNGƯỜI GIAO: ink\nNGƯỜI NHẬN: empty\n=== [2]\nnone"), ("dead", None)):
            seen = []

            def f(body):
                if body.get("tools"):
                    return reply("", [FINISH])
                n = sum(p["type"] == "image_url" for p in body["messages"][1]["content"]) if isinstance(body["messages"][1]["content"], list) else 0
                if n:
                    seen.append((body["model"].split("-")[-1], n))
                if n == 2:
                    return reply(swift) if swift else {"_status": 500, "error": {"message": "x"}}
                return reply(f"=== [1]\n{page}\n=== [2]\nQuy định: thiếu chữ ký thì trả lại\n=== [3]\nDanh sách hàng") if n else reply("OK")
            r = self.run_one([f], Box(card={"card": "x", "scans": [f"/app/files/{i}.png" for i in range(3)], "gui": "", "site": ""}), name=case)
            text = next(s["message"] for s in r.traj["steps"] if "TASK" in s["message"])
            self.assertEqual((r.err, set(seen)), (None, {("flash", 3), ("swift", 2)} | (set() if swift else {("pro", 2)})), case)
            if swift:
                self.assertIn("(ký, ghi rõ họ tên)\n<no signature>\nTrí", text)
                self.assertIn("looked at separately: NGƯỜI GIAO: signed; NGƯỜI NHẬN: EMPTY]", text)
                self.assertNotIn("may have been transcribed as signed", text)
            else:
                self.assertIn("one by one on 0 of 2 pages", text)

    def test_signatures_are_always_written_one_way(self):
        f = lambda body: reply("", [FINISH]) if body.get("tools") else reply("=== [1]\nThủ kho <signature> <handwritten: signature> Lan | KCS <no signature> Trí | ghi tay <handwritten: 85>")
        r = self.run_one([f], Box(card={"card": "x", "scans": ["/app/files/1.png"], "gui": "", "site": ""}))
        self.assertIn("Thủ kho <signature> Lan | KCS <no signature> Trí | ghi tay <handwritten: 85>", next(s["message"] for s in r.traj["steps"] if "TASK" in s["message"]))

    def test_a_failed_second_reading_changes_nothing(self):
        def f(body):
            if body.get("tools"):
                return reply("", [FINISH])
            return reply("=== [1]\nmã 1(?)3") if body["model"].endswith("flash") else error(400, "hỏng")
        r = self.run_one([f], Box(card={"card": "x", "scans": ["/app/files/1.png"], "gui": "", "site": ""}))
        self.assertIsNone(r.err)
        self.assertIn("mã 1(?)3", r.raw)
        self.assertNotIn("NOT READ:", r.raw)


class TrimTest(Base):
    def test_each_level_sends_less_and_keeps_the_task_and_the_plan(self):
        big, sizes = "x" * 6500, []
        for t in ("0", "1", "2"):
            r = self.run_one([reply(f"KẾ HOẠCH {i}", [bash(f"in {i} " + "z" * 2000)], reasoning="y" * 3000) for i in range(12)] + [reply("", [FINISH])], Box(bash=lambda s: (big, 0)), name=t, trim=t)
            self.assertIsNone(r.err)
            m = [b for b in self.gw.bodies if b.get("tools")][-1]["messages"]
            sizes.append(llm.estimate_tokens(m))
            self.assertIn("Ghi /app/output/a.json", m[1]["content"])
            self.assertTrue(all(f"KẾ HOẠCH {i}" in json.dumps(m, ensure_ascii=False) for i in range(12)))
        self.assertTrue(sizes[0] > sizes[1] > sizes[2], sizes)

    def test_what_was_read_from_a_picture_outlives_the_picture(self):
        """Ảnh cũ bị bỏ; điều đã đọc nằm giữa một đoạn suy luận dài vẫn phải còn, nếu không model nhớ mò rồi ghi sai."""
        note, plain = "a" * 1800 + " TV-108 hết hạn 25/12/2026 " + "b" * 1800, "c" * 1800 + " GIỮA " + "d" * 1800
        look = gui({"type": "click", "x": 1, "y": 1}, {"type": "shot"})
        for m in ("a", "b", "e"):
            r = self.run_one([reply("", [look], reasoning=note), reply("", [bash("in ra")], reasoning="ngắn"), reply("", [bash("x")], reasoning=plain)] + [reply("", [look], reasoning="z" * 9000)] * 6 + [reply("", [FINISH])], Box(card=SCREEN), name=m, mode=m)
            self.assertIsNone(r.err)
            old = [x for x in [b for b in self.gw.bodies if b.get("tools")][-1]["messages"] if x["role"] == "assistant"]
            self.assertIn("TV-108 hết hạn 25/12/2026", old[0]["reasoning_content"])
            self.assertNotIn("GIỮA", old[2].get("reasoning_content") or "")          # suy luận không dựa vào ảnh vẫn rút gọn như thường
            self.assertTrue(5000 <= len(old[4]["reasoning_content"]) < 5100, len(old[4]["reasoning_content"]))


if __name__ == "__main__":
    unittest.main()
