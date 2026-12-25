"""Giữ nhịp, 429, retry, phân loại lỗi, ngân sách. Dùng gateway giả và đồng hồ giả."""
import asyncio
import datetime as dt
import email.utils
import json
import os
import time
import unittest
from pathlib import Path
from unittest import mock

import openai

from bengbeng import llm
from tests.gateway import Gateway, chunks, error, raw, reply, sse

MSG = [{"role": "user", "content": "xin chào"}]


class FakeTime:
    def __init__(self):
        self.t = 1000.0

    def clock(self):
        return self.t

    async def sleep(self, s):
        self.t += max(s, 0.001)
        await asyncio.sleep(0)


def free_gate():
    """Bộ điều tiết không giữ ai lại, cho các test không nói về nhịp."""
    g = llm.Gate()
    g.rpm, g.slots, g.tpm, g.GAP, g.SIDE = 10**9, 10**9, dict.fromkeys(g.tpm, 10**12), 0, 10**9
    return g


class GateTest(unittest.TestCase):
    """Bộ điều tiết theo hạn mức công bố, trên đồng hồ giả. Đồng hồ giả bắt đầu ở giây thứ 40 của một phút."""

    def make(self, profile="private"):
        f = FakeTime()
        return f, llm.Gate(profile, clock=f.clock, wall=f.clock, sleep=f.sleep)

    def drive(self, f, g, jobs, seconds=6.0):
        """Mỗi việc là (model, token vào, token ra, số lần, phụ). Trả danh sách (giây gửi, model, tổng token)."""
        sent = []

        async def one(kind, prompt, out, n, side):
            for _ in range(n):
                t = await g.acquire(kind, prompt, 1e9, side)
                sent.append((f.t, kind, prompt + out))
                until = f.t + seconds
                while f.t < until:
                    await f.sleep(min(0.25, until - f.t))
                g.release(t, prompt, out)
                g.ok(kind)

        async def all_():
            await asyncio.gather(*[one(*j) for j in jobs])
        asyncio.run(all_())
        return sent

    def per_minute(self, sent, pick):
        c = {}
        for t, kind, n in sent:
            c[(int(t // 60), kind if pick else "")] = c.get((int(t // 60), kind if pick else ""), 0) + (n if pick else 1)
        return c

    def test_published_limits(self):
        self.assertEqual((llm.PROFILES["private"]["tpm"]["pro"], llm.PROFILES["public"]["tpm"]["pro"], llm.PROFILES["private"]["rpm"], llm.PROFILES["public"]["rpm"]), (80_000, 53_300, 30, 20))
        with mock.patch.dict(os.environ, {"HARNESS_PROFILE": ""}):
            llm._gate = None
            self.assertEqual(llm.gate().profile, "private")
        with mock.patch.dict(os.environ, {"HARNESS_PROFILE": "public"}):
            llm._gate = None
            self.assertEqual(llm.gate().profile, "public")
        llm._gate = None

    def test_requests_per_minute_are_shared_by_the_models(self):
        f, g = self.make("public")
        sent = self.drive(f, g, [("pro", 10, 10, 40, False), ("flash", 10, 10, 40, False)], 0.2)
        self.assertLessEqual(max(self.per_minute(sent, False).values()), 20 + 6)      # giây đầu phút còn tính vào phút trước, vì hai đồng hồ lệch nhau
        per = {}
        for t, *_ in sent:
            per[int((t - g.EDGE) // 60)] = per.get(int((t - g.EDGE) // 60), 0) + 1
        self.assertLessEqual(max(per.values()), 20)

    def test_tokens_per_minute_are_counted_per_model(self):
        f, g = self.make()
        sent = self.drive(f, g, [("pro", 19_000, 1000, 12, False), ("swift", 9_000, 1000, 12, False)])
        per = {}
        for t, kind, n in sent:
            per[(int((t - g.EDGE) // 60), kind)] = per.get((int((t - g.EDGE) // 60), kind), 0) + n
        self.assertLessEqual(max(n for (_, k), n in per.items() if k == "pro"), 80_000)
        self.assertLessEqual(max(n for (_, k), n in per.items() if k == "swift"), 100_000)

    def test_a_waiting_reader_does_not_hold_the_main_work(self):
        f, g = self.make()

        async def go():
            seats = [await g.acquire("pro", 100, 1e9, True) for _ in range(g.SIDE)]
            fifth = asyncio.ensure_future(g.acquire("pro", 100, 1e9, True))
            for _ in range(8):
                await f.sleep(0.25)
            t = f.t
            g.release(await g.acquire("pro", 100, f.t + 30), 100, 10)
            self.assertLess(f.t - t, 3)
            self.assertFalse(fifth.done())
            g.release(seats[0], 100, 10)
            g.release(await fifth, 100, 10)
        asyncio.run(go())

    def test_a_very_long_retry_after_is_one_minute_at_most(self):
        f, g = self.make()
        for after in (3600.0, 60000.0):
            g.rejected("pro", after)
            self.assertLess(g.pause["pro"] - g.clock(), 70)

    def test_one_model_out_of_tokens_does_not_hold_the_others(self):
        f, g = self.make()
        g._roll()
        g.used["pro"] = 80_000
        self.assertGreater(g.wait_for("pro"), 15)
        self.assertEqual(g.wait_for("flash"), 0)

    def test_the_first_second_of_a_minute_still_belongs_to_the_old_one(self):
        f, g = self.make()
        g._roll()
        g.used["pro"] = 80_000
        f.t = 1020.5
        self.assertGreater(g.wait_for("pro"), 0)
        f.t = 1021.05
        self.assertEqual(g.wait_for("pro"), 0)

    def test_a_reply_that_ends_in_the_next_minute(self):
        f, g = self.make()

        async def go():
            f.t = 1018.0
            t = await g.acquire("pro", 5000, 1e9)
            self.assertEqual(g.used["pro"], 5000)
            f.t = 1025.0
            g.release(t, 5200, 900)
            self.assertEqual(g.used["pro"], 900)
            t = await g.acquire("pro", 5000, 1e9)
            g.release(t, 4000, 500)
            self.assertEqual(g.used["pro"], 5400)
            t = await g.acquire("pro", 5000, 1e9)
            g.release(t, refused=True)
            self.assertEqual((g.used["pro"], g.active, g.sent), (5400, 0, 2))
        asyncio.run(go())

    def test_never_more_than_five_at_once_and_side_work_leaves_a_seat(self):
        f, g = self.make()
        most = []

        async def one(side):
            t = await g.acquire("flash", 100, 1e9, side)
            most.append((g.active, g.side))
            for _ in range(20):
                await f.sleep(0.25)
            g.release(t, 100, 10)

        async def all_():
            await asyncio.gather(*[one(True) for _ in range(9)], *[one(False) for _ in range(4)])
        asyncio.run(all_())
        self.assertEqual((max(a for a, _ in most), max(b for _, b in most)), (5, 4))

    def test_requests_are_spaced(self):
        f, g = self.make()
        at = sorted(t for t, *_ in self.drive(f, g, [("pro", 10, 1, 1, False)] * 5, 0.1))
        self.assertTrue(all(b - a >= llm.Gate.GAP - 1e-6 for a, b in zip(at, at[1:])))

    def test_deadline_raises_out_of_time(self):
        f, g = self.make()

        async def go():
            g._roll()
            g.used["pro"] = 90_000
            with self.assertRaises(llm.OutOfTime):
                await g.acquire("pro", 10, f.t + 10)
            self.assertEqual((g.queue, g.active), ([], 0))
        asyncio.run(go())

    def test_what_a_429_means_is_read_from_the_ledger(self):
        f, g = self.make()
        g._roll()
        g.used["pro"] = 70_000
        self.assertEqual(g.rejected("pro", None), "tpm")
        self.assertGreaterEqual(g.wait_for("pro"), g.to_next_minute())
        self.assertEqual(g.wait_for("flash"), 0)                              # chỉ model hết token phải chờ
        f, g = self.make()
        g._roll()
        g.sent = 29
        self.assertEqual(g.rejected("flash", None), "rpm")
        self.assertGreater(g.wait_for("pro"), 0)                              # số request là hạn mức chung
        f, g = self.make()
        self.assertEqual(g.rejected("flash", None, 5), "slots")
        self.assertLess(g.wait_for("flash"), 6)
        f, g = self.make()
        self.assertEqual(g.rejected("pro", None), "unknown")                 # đồng đội dùng chung khóa
        self.assertEqual(g.wait_for("flash"), 0)
        first = g.pause["pro"]
        self.assertEqual((g.rejected("pro", None), g.pause["pro"]), ("unknown", first))      # cùng một đợt chỉ tính một lần
        f.t = first + 0.1
        g.rejected("pro", None)
        self.assertGreater(g.wait_for("flash"), 0)

    def test_retry_after_is_respected(self):
        f, g = self.make()
        g.rejected("pro", 37.0)
        self.assertGreaterEqual(g.wait_for("pro"), 37)

    def test_waits_grow_when_429_goes_on(self):
        f, g = self.make()
        waits = []
        for _ in range(7):
            g.rejected("pro", None)
            waits.append(g.wait_for("pro"))
            f.t = g.pause["pro"] + 0.01
        self.assertLess(waits[0], 12)
        self.assertTrue(all(w <= 60 + 45 + 2 for w in waits))
        self.assertGreater(min(waits[4:]), 40)

    def test_foreign_load_on_the_shared_key(self):
        """Đồng đội dùng một nửa hạn mức: gateway giả từ chối khi tổng vượt. Không gửi dồn dập, và việc vẫn xong."""
        f, g = self.make("public")
        real, done, tries = {}, 0, 0

        async def go():
            nonlocal done, tries
            while done < 12:
                t = await g.acquire("pro", 9000, 1e9)
                tries += 1
                m = int(f.t // 60)
                if real.get(m, 26_000) + 9000 > 53_300:
                    g.release(t, refused=True)
                    g.rejected("pro", None, t["at"])
                    continue
                real[m] = real.get(m, 26_000) + 10_000
                for _ in range(20):
                    await f.sleep(0.25)
                g.release(t, 9000, 1000)
                g.ok("pro")
                done += 1
        asyncio.run(go())
        self.assertLess(f.t - 1000, 10 * 60)
        self.assertLess(tries, 12 * 3)

    def test_cancelled_waiter_leaves_the_queue(self):
        g = llm.Gate()

        async def go():
            g._roll()
            g.used["pro"] = 90_000
            t = asyncio.create_task(g.acquire("pro", 10, time.monotonic() + 100))
            await asyncio.sleep(0.05)
            t.cancel()
            await asyncio.gather(t, return_exceptions=True)
            self.assertEqual((g.queue, g.active), ([], 0))
        asyncio.run(go())

    def test_retry_after_as_a_date(self):
        when = email.utils.format_datetime(dt.datetime.now(dt.timezone.utc) + dt.timedelta(seconds=40))
        self.assertAlmostEqual(llm.retry_after({"retry-after": when}), 40, delta=2)
        self.assertEqual((llm.retry_after({"retry-after": "7"}), llm.retry_after({}), llm.retry_after({"retry-after": "soon"})), (7.0, None, None))

    def test_circuit_breaker(self):
        f, g = self.make()
        for _ in range(6):
            g.failed()
        self.assertGreaterEqual(g.wait_for("swift"), 19)

    def test_size_of_a_picture_is_read_from_the_png(self):
        import base64
        import struct
        png = b"\x89PNG\r\n\x1a\n" + b"\0\0\0\rIHDR" + struct.pack(">II", 1280, 720) + b"\0" * 40
        self.assertEqual(llm.picture_tokens("data:image/png;base64," + base64.b64encode(png).decode()), 900)
        self.assertEqual(llm.picture_tokens("data:image/png;base64,AAAA"), 1000)
        jpg = b"\xff\xd8\xff\xe0" + struct.pack(">H", 16) + b"JFIF" + bytes(10) + b"\xff\xdb" + struct.pack(">H", 67) + bytes(65) + b"\xff\xc0" + struct.pack(">HBHH", 17, 8, 960, 960) + bytes(10)
        self.assertEqual(llm.picture_tokens("data:image/jpeg;base64," + base64.b64encode(jpg).decode()), 900)
        self.assertEqual(llm.picture_tokens("data:image/jpeg;base64," + base64.b64encode(jpg[:30]).decode()), 1000)


class ChatTest(unittest.TestCase):
    STREAM = "1"

    def setUp(self):
        self.env = mock.patch.dict(os.environ, {"VNPTAI_MODELS": "mock/v-flash,mock/v-swift,mock/v-pro", "HARNESS_STREAM": self.STREAM})
        self.env.start()
        llm._gate, llm._budget = free_gate(), llm.Budget(0)
        llm._live.clear()
        llm._mute.clear()
        llm._speeds.clear()
        self.quick = [mock.patch.object(llm.Gate, "rejected", lambda s, k, r, at=0: setattr(s, "seen", r) or "test"),
                      mock.patch.object(llm.LLM, "_backoff", staticmethod(lambda n, d: asyncio.sleep(0)))]
        for q in self.quick:
            q.start()

    def tearDown(self):
        for q in self.quick:
            q.stop()
        self.env.stop()
        self.gw.close()
        llm._gate = llm._budget = None

    def call(self, script, seconds=30, **kw):
        self.gw, self.rows = Gateway(script), []

        async def go():
            c = self.c = llm.LLM(self.gw.url, "khoa-thu", "t", self.rows.append)
            try:
                return await c.chat("v-pro", kw.pop("messages", MSG), deadline=time.monotonic() + seconds, **kw)
            finally:
                await c.close()
        return asyncio.run(go())

    def test_ok_and_request_shape(self):
        self.call([reply("a")], think="medium")
        b = self.gw.bodies[0]
        self.assertEqual((b["model"], b["stream"], b["reasoning_effort"]), ("mock/v-pro", self.STREAM == "1", "medium"))
        self.assertEqual((self.rows[0]["status"], self.rows[0]["prompt"], self.rows[0]["completion"]), (200, 100, 10))
        self.assertEqual(llm.budget().used, 110)
        self.assertEqual(llm.budget().held, 0)

    def test_429_then_ok(self):
        r = self.call([error(429, headers={"Retry-After": "3"}), reply("a")])
        self.assertEqual(r.choices[0].message.content, "a")
        self.assertEqual([x["status"] for x in self.rows], [429, 200])
        self.assertEqual(llm._gate.seen, 3.0)
        self.assertGreater(self.rows[0]["unverified_tokens"], 0)
        self.assertEqual((llm._gate.active, self.c.good), (0, 1))

    def test_429_forever_waits_until_the_time_is_over(self):
        """Hạn mức đặt lại mỗi phút: bị từ chối bao nhiêu lần cũng chờ tiếp, và hết giờ là hết giờ chứ không phải lỗi làm sập lượt."""
        with mock.patch.object(llm.Gate, "rejected", lambda s, k, r, at=0: s.pause.update({k: s.clock() + 0.4}) or "test"), self.assertRaises(llm.OutOfTime):
            self.call([error(429)], seconds=8)
        self.assertGreater(len(self.gw.bodies), 3)

    def test_503_surfaces_as_internal_server_error_after_retries(self):
        with mock.patch.object(llm.Gate, "failed", lambda s: None), self.assertRaises(openai.InternalServerError) as e:
            self.call([error(503)])
        self.assertEqual(type(e.exception).__name__, "InternalServerError")
        self.assertEqual(len(self.gw.bodies), llm.LLM.DOWN)

    def test_gateway_down_for_a_while_then_back(self):
        with mock.patch.object(llm.Gate, "failed", lambda s: None):
            r = self.call([error(503), "drop", "drop", error(502), "drop", error(504), reply("sống lại")])
        self.assertEqual(r.choices[0].message.content, "sống lại")

    def test_out_of_quota_is_not_hammered(self):
        with self.assertRaises(openai.RateLimitError):
            self.call([error(429, "You exceeded your current quota, please check your plan")])
        self.assertEqual(len(self.gw.bodies), 2)

    def test_429_does_not_use_up_the_tries_of_a_short_call(self):
        r = self.call([error(429), error(429), error(429), reply("a")], attempts=2, timeout_tries=1)
        self.assertEqual(r.choices[0].message.content, "a")

    def test_hang_cuts_follow_the_number_of_hangs_not_of_429(self):
        seen, real = [], llm.LLM._once

        async def once(c, body, kind, cut, hangs, end, row):
            seen.append((round(cut), hangs))
            return await real(c, body, kind, cut, hangs, end, row)
        with mock.patch.object(llm.LLM, "_once", once):
            r = self.call([error(429), ("slow", 6.4, reply("x")), error(429), reply("a")], hang_cuts=(6, 9, 20))
        self.assertEqual(r.choices[0].message.content, "a")
        self.assertEqual(seen, [(6, 0), (6, 0), (9, 1), (9, 1)])
        self.assertEqual([x["status"] for x in self.rows], [429, None, 429, 200])

    def test_patience_follows_the_measured_speed_of_each_model(self):
        self.assertEqual(llm.patience(5500, 45, 85), 63)                      # chưa đo được gì: 100 token mỗi giây
        llm._speeds["pro"].extend([150] * 6)
        self.assertEqual((llm.patience(5500, 45, 85), round(llm.patience(2500, 32, 50)), llm.patience(5500, 45, 85, "swift")), (45, 32, 63))
        llm._speeds["pro"].extend([60] * 12)
        self.assertEqual((llm.patience(5500, 45, 85), round(llm.patience(2500, 32, 50))), (85, 50))
        llm._speeds.clear()
        self.call([reply("a", completion=900), reply("b", completion=20)])
        self.assertEqual(len(llm._speeds["pro"]), 1)

    def test_cancelled_request_is_counted(self):
        self.gw, self.rows = Gateway([("slow", 3, reply("x"))]), []

        async def go():
            c = llm.LLM(self.gw.url, "khoa-thu", "t", self.rows.append)
            t = asyncio.create_task(c.chat("v-pro", MSG, deadline=time.monotonic() + 30))
            await asyncio.sleep(0.6)
            t.cancel()
            await asyncio.gather(t, return_exceptions=True)
            await c.close()
        asyncio.run(go())
        self.assertEqual((self.rows[0]["error"], llm.budget().held), ("Cancelled", 0))
        self.assertGreater(llm.budget().used, 0)

    def test_500_only_two_tries(self):
        with self.assertRaises(openai.InternalServerError):
            self.call([error(500)])
        self.assertEqual(len(self.gw.bodies), 2)

    def test_dropped_connection_has_the_exact_retryable_name(self):
        with mock.patch.object(llm.Gate, "failed", lambda s: None), self.assertRaises(openai.APIConnectionError) as e:
            self.call(["drop"])
        self.assertEqual(type(e.exception).__name__, "APIConnectionError")

    def test_slow_gateway_is_not_reported_as_api_timeout_error(self):
        with self.assertRaises(openai.APIConnectionError) as e:
            self.call([("slow", 6.5, reply("x"))], hang_cuts=(5,), attempts=1)
        self.assertEqual(type(e.exception).__name__, "APIConnectionError")

    def test_harness_deadline_is_out_of_time_not_gateway_error(self):
        with self.assertRaises(llm.OutOfTime):
            self.call([reply("a")], seconds=4)
        self.assertEqual(len(self.gw.bodies), 0)

    def test_context_overflow_and_bad_request(self):
        with self.assertRaises(llm.ContextOverflow):
            self.call([error(400, "maximum context length exceeded")])
        self.gw.close()
        with self.assertRaises(openai.BadRequestError):
            self.call([error(400, "invalid role")])
        self.assertEqual(self.rows[0]["unverified_tokens"], 0)

    def test_wrong_key_is_not_retried(self):
        with self.assertRaises(openai.AuthenticationError):
            self.call([error(401)])
        self.assertEqual(len(self.gw.bodies), 1)

    def test_missing_usage_is_counted_as_unverified(self):
        self.call([reply("a", usage=False)])
        self.assertGreater(self.rows[0]["unverified_tokens"], 0)
        self.assertGreater(llm.budget().used, 0)

    def test_empty_choices_is_retried(self):
        r = self.call([reply("a") | {"choices": []}, reply("b")])
        self.assertEqual(r.choices[0].message.content, "b")

    def test_budget_stops_before_sending(self):
        llm._budget = llm.Budget(3000)
        with self.assertRaises(llm.BudgetStop):
            self.call([reply("a")], max_tokens=4096)
        self.assertEqual(len(self.gw.bodies), 0)
        self.assertEqual(llm.budget().held, 0)

    def test_every_answer_and_loss_is_counted_once(self):
        """Trần nằm trong bộ nhớ: harness không đọc hay ghi tệp nào trên máy ngoài logs_dir."""
        llm._budget = llm.Budget(100_000)
        self.call([error(429), "drop", reply("a", prompt=300, completion=40)])
        self.assertEqual((llm.budget().used, llm.budget().held), (340 + sum(r.get("unverified_tokens") or 0 for r in self.rows), 0))


class PlainChatTest(ChatTest):
    """Mọi test trên, không nhận theo luồng."""
    STREAM = "0"


class StreamTest(unittest.TestCase):
    """Câu trả lời đến theo mẩu: ghép lại đúng, và phần dở dang không bao giờ được dùng."""
    setUp, tearDown, call, STREAM = ChatTest.setUp, ChatTest.tearDown, ChatTest.call, "1"

    def two(self, **kw):
        return sse(reply("Tôi đọc rồi ghi.", [("bash", {"command": "echo 'xin chào' " + "x" * 300}), ("finish", {"summary": "xong"})], reasoning="nghĩ " * 300), **kw)

    def test_text_reasoning_and_calls_are_put_together(self):
        for same in (False, True):                                           # có cổng đánh số 0 cho mọi lệnh
            r = self.call([self.two(same_index=same)], think="medium")
            m = r.choices[0].message
            self.assertEqual((m.content, m.reasoning_content, r.choices[0].finish_reason), ("Tôi đọc rồi ghi.", "nghĩ " * 300, "tool_calls"))
            self.assertEqual([t.function.name for t in m.tool_calls], ["bash", "finish"])
            self.assertEqual(json.loads(m.tool_calls[0].function.arguments)["command"], "echo 'xin chào' " + "x" * 300)
            self.assertEqual(json.loads(m.tool_calls[1].function.arguments), {"summary": "xong"})
            self.assertEqual((r.usage.prompt_tokens, r.usage.completion_tokens), (100, 10))
            self.assertEqual(self.gw.bodies[0]["stream_options"], {"include_usage": True})
            self.gw.close()

    def test_a_stream_cut_at_any_point_is_sent_again_and_never_used(self):
        n = len(chunks(self.two()))
        for stop in (0, 1, 4, 8, n - 2):
            r = self.call([self.two(stop=stop), reply("lần hai")])
            self.assertEqual((r.choices[0].message.content, r.choices[0].message.tool_calls), ("lần hai", None))
            self.assertEqual([x["status"] for x in self.rows], [None, 200])
            self.assertGreater(self.rows[0]["unverified_tokens"], 0)
            self.gw.close()

    def test_what_was_received_before_a_cut_is_counted(self):
        self.call([self.two(stop=8), reply("lần hai")])
        self.assertEqual(self.rows[0]["unverified_tokens"], self.rows[0]["est"] + self.rows[0]["chunks"])
        self.assertGreater(self.rows[0]["chunks"], 0)
        self.assertEqual(sum(llm.gate().used.values()), self.rows[0]["unverified_tokens"] + 110)

    def test_usage_lost_at_the_end_keeps_the_reply_and_marks_the_tokens(self):
        r = self.call([self.two(stop=len(chunks(self.two())) - 1)])
        self.assertEqual(len(self.gw.bodies), 2 if self.rows[0]["status"] is None else 1)
        self.assertGreater(sum(x.get("unverified_tokens") or 0 for x in self.rows), 0)
        self.assertIsNotNone(r.choices[0].message)

    def test_a_lost_tail_does_not_cost_a_finished_reply(self):
        n = len(chunks(self.two()))
        for kw in ({"stop": n - 1}, {"stall": (n - 1, 9)}):
            t = time.monotonic()
            r = self.call([self.two(**kw), reply("lần hai")])
            self.assertEqual(([c.function.name for c in r.choices[0].message.tool_calls], len(self.gw.bodies)), (["bash", "finish"], 1))
            self.assertLess(time.monotonic() - t, 6)
            self.assertGreater(self.rows[0]["unverified_tokens"], 0)
            self.gw.close()

    def test_calls_without_numbers_and_with_repeated_names(self):
        def calls(c):
            return [t for x in c["choices"] for t in x["delta"].get("tool_calls") or []]

        def bare(c):                                                         # không đánh số, chỉ mẩu đầu của mỗi lệnh có mã
            for t in calls(c):
                t.pop("index")
            return c

        def nameless(c):                                                     # không đánh số, không mã
            for t in calls(bare(c) if calls(c) and "index" in calls(c)[0] else c):
                t.pop("id", None)
            return c
        ids = {}

        def chatty(c):                                                       # mẩu nào cũng nhắc lại mã và tên
            for t in calls(c):
                ids[t["index"]] = (t.get("id"), t["function"].get("name")) if t.get("id") else ids[t["index"]]
                t["id"], t["function"]["name"] = ids[t["index"]]
            return c
        for shape in (bare, nameless, chatty):
            r = self.call([self.two(shape=shape)])
            m = r.choices[0].message
            self.assertEqual([t.function.name for t in m.tool_calls], ["bash", "finish"], shape.__name__)
            self.assertEqual(json.loads(m.tool_calls[0].function.arguments)["command"], "echo 'xin chào' " + "x" * 300)
            self.assertEqual(json.loads(m.tool_calls[1].function.arguments), {"summary": "xong"})
            self.gw.close()

    def test_reasoning_under_another_name_counts_as_progress(self):
        def other(c):
            for x in c["choices"]:
                if "reasoning_content" in x["delta"]:
                    x["delta"]["reasoning"] = x["delta"].pop("reasoning_content")
            return c
        with mock.patch.object(llm.LLM, "FIRST", (1.0, 1.0)):
            llm._live["pro"] = True
            r = self.call([sse(reply("xong", reasoning="nghĩ " * 1200), gap=0.12, shape=other)], hang_cuts=(60,))
        self.assertEqual((r.choices[0].message.reasoning_content, len(self.rows)), ("nghĩ " * 1200, 1))

    def test_pieces_that_never_pause_still_obey_the_clock(self):
        llm._live["pro"] = True
        t = time.monotonic()
        r = self.call([sse(reply("x" * 40 * 500), gap=0.04), reply("lần hai")], hang_cuts=(1.0,))
        self.assertEqual(r.choices[0].message.content, "lần hai")
        self.assertLess(time.monotonic() - t, 13)

    def test_the_key_never_reaches_the_log(self):
        self.call([error(503, "bad upstream for khoa-thu"), reply("a")])
        self.assertNotIn("khoa-thu", json.dumps(self.rows))

    def test_a_gateway_that_ignores_stream(self):
        r = self.call([self.two(whole=True)])
        self.assertEqual((len(r.choices[0].message.tool_calls), r.usage.prompt_tokens, llm._live["pro"]), (2, 100, False))

    def test_silence_inside_a_live_stream_is_noticed_early(self):
        with mock.patch.object(llm.LLM, "QUIET", 1.0):
            llm._live["pro"] = True
            t = time.monotonic()
            r = self.call([self.two(stall=(5, 6)), reply("lần hai")], hang_cuts=(60,))
        self.assertEqual(r.choices[0].message.content, "lần hai")
        self.assertLess(time.monotonic() - t, 5)
        self.assertEqual(self.rows[0]["chunks"], 5)

    def test_no_first_word_is_noticed_early_unless_the_gateway_buffers(self):
        with mock.patch.object(llm.LLM, "FIRST", (1.0, 5.0)):
            llm._live["pro"] = True
            r = self.call([("slow", 4, reply("chậm")), reply("nhanh")], hang_cuts=(60,))
            self.assertEqual((r.choices[0].message.content, len(self.rows)), ("nhanh", 2))
            self.gw.close()
            llm._live["pro"] = False                                         # cổng gom câu trả lời: im 4 giây là bình thường
            r = self.call([("slow", 4, reply("chậm")), reply("nhanh")], hang_cuts=(60,))
            self.assertEqual((r.choices[0].message.content, len(self.rows)), ("chậm", 1))

    def test_heavy_pictures_get_time_to_travel(self):
        pic = [{"role": "user", "content": [{"type": "text", "text": "x"}, {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + "A" * 1_000_000}}]}]
        self.assertAlmostEqual(llm.heft(pic), 1.0, 3)
        self.assertEqual(llm.heft([{"role": "assistant", "content": None}, {"role": "tool", "content": "x"}]), 0)
        with mock.patch.object(llm.LLM, "FIRST", (1.0,)), mock.patch.object(llm.LLM, "HEAVY", 3.0):
            r = self.call([("slow", 2, reply("chậm")), reply("nhanh")], hang_cuts=(60,), messages=pic)
            self.assertEqual((r.choices[0].message.content, len(self.rows)), ("chậm", 1))

    def test_live_or_buffered_is_learnt_from_the_first_replies(self):
        self.call([self.two(gap=0.15)])
        self.assertTrue(llm._live["pro"])
        self.gw.close()
        self.call([("slow", 3, self.two())])
        self.assertFalse(llm._live["pro"])

    def test_a_model_not_heard_yet_is_trusted_to_stream_once(self):
        """Tiến trình mới, model chưa trả lời lần nào: chờ mẩu đầu ngắn. Đã im một lần mà chưa model nào cho thấy luồng thật thì chờ trọn câu."""
        with mock.patch.object(llm.LLM, "FIRST", (1.0, 1.0, 1.0)):
            r = self.call([("slow", 3, reply("chậm")), ("slow", 3, reply("chậm nữa"))], hang_cuts=(60,))
            self.assertEqual((r.choices[0].message.content, len(self.rows)), ("chậm nữa", 2))
            self.gw.close()
            llm._live["flash"] = True                                        # model khác đã cho thấy luồng thật
            r = self.call([("slow", 3, reply("chậm")), reply("nhanh")], hang_cuts=(60,))
            self.assertEqual((r.choices[0].message.content, len(self.rows)), ("nhanh", 2))

    def test_an_error_inside_the_stream(self):
        r = self.call([raw('data: {"error": {"message": "upstream failed", "code": 503}}\n\n', "text/event-stream"), reply("a")])
        self.assertEqual(r.choices[0].message.content, "a")
        self.gw.close()
        r = self.call([raw('data: {"error": {"message": "Rate limit exceeded", "code": 429}}\n\n', "text/event-stream"), reply("a")])
        self.assertEqual((r.choices[0].message.content, self.rows[0].get("why")), ("a", "test"))

    def test_strange_bodies_are_asked_again(self):
        for body, kind in (("", "text/event-stream"), ("<html>502</html>", "text/html"), ("null", "application/json"), ("[]", "application/json"), ('{"choices": [{}]}', "application/json"),
                           ('data: {"choices": [{"index": 0}]}\n\n', "text/event-stream"), ("data: not json\n\n", "text/event-stream")):
            r = self.call([raw(body, kind), reply("a")])
            self.assertEqual(r.choices[0].message.content, "a", body)
            self.gw.close()


class ReachTest(unittest.TestCase):
    """Chờ đường tới gateway trước khi đồng hồ của lượt chạy."""

    def go(self, url, *results, seconds=5.0, env=None):
        it, tried = iter(results), []

        async def connect(host, port):
            tried.append((host, port))
            r = next(it, True)
            if r is not True:
                raise r
            return None, mock.Mock()

        async def main():
            real = asyncio.sleep
            with mock.patch.object(llm.asyncio, "open_connection", connect), mock.patch.object(llm.asyncio, "sleep", lambda s: real(0.01)):
                return await llm.reach(url, seconds)
        with mock.patch.dict(os.environ, env or {}):
            return asyncio.run(main()), tried

    def test_three_good_connections_in_a_row(self):
        s, tried = self.go("https://gw.vn/v1")
        self.assertEqual(tried, [("gw.vn", 443)] * 3)
        self.assertLess(s, 1)
        self.assertEqual(len(self.go("http://gw.vn:8080/v1", True, True, OSError(), True)[1]), 6)

    def test_it_never_waits_longer_than_told_and_says_nothing_behind_a_proxy(self):
        t = time.monotonic()
        self.go("https://gw.vn", *[OSError()] * 10_000, seconds=0.4)
        self.assertLess(time.monotonic() - t, 2)
        self.assertEqual(self.go("https://gw.vn", env={"HTTPS_PROXY": "http://p"}), (0.0, []))
