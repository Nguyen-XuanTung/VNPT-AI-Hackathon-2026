"""Giữ nhịp, 429, retry, phân loại lỗi, ngân sách. Dùng gateway giả và đồng hồ giả."""
import asyncio
import datetime as dt
import email.utils
import os
import time
import unittest
from pathlib import Path
from unittest import mock

import openai

from bengbeng import llm
from tests.gateway import Gateway, error, reply

MSG = [{"role": "user", "content": "xin chào"}]


class FakeTime:
    def __init__(self):
        self.t = 1000.0

    def clock(self):
        return self.t

    async def sleep(self, s):
        self.t += max(s, 0.001)
        await asyncio.sleep(0)


class LimiterTest(unittest.TestCase):
    def make(self, rpm=8):
        f = FakeTime()
        return f, llm.Limiter(rpm, clock=f.clock, wall=f.clock, sleep=f.sleep)

    def test_never_exceeds_window(self):
        f, lim = self.make(8)

        async def task(name):
            for _ in range(15):
                await lim.acquire(name, 1e9)
                stamps.append(f.t)
        stamps = []

        async def all_():
            await asyncio.gather(*[task(f"t{i}") for i in range(4)])
        asyncio.run(all_())
        self.assertEqual(len(stamps), 60)
        for t in stamps:
            self.assertLessEqual(sum(1 for x in stamps if t - 60 < x <= t), 8)

    def test_no_burst(self):
        f, lim = self.make(8)
        stamps = []

        async def one():
            await lim.acquire("t", 1e9)
            stamps.append(f.t)

        async def all_():
            await asyncio.gather(*[one() for _ in range(8)])
        asyncio.run(all_())
        self.assertTrue(all(b - a >= llm.Limiter.GAP - 1e-6 for a, b in zip(stamps, stamps[1:])))

    def test_fair_between_tasks(self):
        """Nhiệm vụ gửi dồn dập không làm nhiệm vụ khác chết đói."""
        f, lim = self.make(8)
        order = []

        async def greedy():
            await asyncio.gather(*[one("A") for _ in range(24)])

        async def one(n):
            await lim.acquire(n, 1e9)
            order.append(n)

        async def polite():
            for _ in range(3):
                await one("B")

        async def all_():
            await asyncio.gather(greedy(), polite())
        asyncio.run(all_())
        self.assertLess(max(i for i, n in enumerate(order) if n == "B"), 14)

    def test_deadline_raises_out_of_time(self):
        f, lim = self.make(1)

        async def go():
            await lim.acquire("a", f.t + 100)
            with self.assertRaises(llm.OutOfTime):
                await lim.acquire("a", f.t + 30)
            self.assertEqual(lim.queue, [])
        asyncio.run(go())

    def test_rejection_pauses_everyone_and_slows_then_recovers(self):
        f, lim = self.make(8)
        lim.rejected(None)
        self.assertGreater(lim.pause_until, f.t)
        self.assertLess(lim.pause_until - f.t, 64)
        self.assertGreaterEqual(lim.pause_until % 60, 1)      # gửi lại ở đầu phút sau, lệch ngẫu nhiên 1-3 giây
        self.assertLessEqual(lim.pause_until % 60, 3)
        self.assertEqual(lim.rpm, 8)                          # một lần đơn lẻ chỉ là hết suất của phút này
        first = lim.pause_until
        lim.rejected(None)                                    # cùng một đợt: không phạt hai lần
        self.assertEqual((lim.rpm, lim.pause_until), (8, first))
        f.t = first + 1
        lim.rejected(20.0)
        self.assertEqual(lim.rpm, 7)
        self.assertGreaterEqual(lim.pause_until - f.t, 20 + 30)
        for _ in range(20):
            f.t = lim.pause_until + 1
            lim.rejected(5.0)
        self.assertEqual(lim.rpm, lim.floor)
        self.assertEqual(lim.floor, 6)                      # khởi tạo rpm=8 không bao giờ bị đẩy ngược lên FLOOR=16
        for _ in range(llm.Limiter.RECOVER * 10):
            lim.ok()
        self.assertEqual(lim.rpm, 8)
        f2, lim2 = self.make(28)
        for _ in range(20):
            f2.t = lim2.pause_until + 1
            lim2.rejected(10.0)
        self.assertEqual(lim2.rpm, llm.Limiter.FLOOR)
        self.assertEqual(lim2.floor, 16)
        for _ in range(llm.Limiter.RECOVER * 15):
            lim2.ok()
        self.assertEqual(lim2.rpm, 28)

    def test_retry_after_is_respected(self):
        f, lim = self.make(8)
        lim.rejected(37.0)
        self.assertGreaterEqual(lim.pause_until - f.t, 37)

    def test_no_header_backs_off_longer_and_longer(self):
        f, lim = self.make(8)
        waits = []
        for _ in range(6):
            lim.rejected(None)
            waits.append(lim.pause_until - f.t)
            f.t = lim.pause_until
        self.assertTrue(all(w <= 64 for w in waits[:2]))
        self.assertTrue(all(b > 60 for b in waits[2:]))
        self.assertLessEqual(max(waits), 60 * 4 + 4)

    def test_one_request_goes_first_after_a_pause(self):
        """Nhiều việc cùng thức dậy sau 429: gửi lần lượt, cách nhau ít nhất GAP giây."""
        f, lim = self.make(8)
        lim.rejected(30.0)
        stamps = []

        async def one(n):
            await lim.acquire(n, 1e9)
            stamps.append(f.t)

        async def all_():
            await asyncio.gather(*[one(f"t{i}") for i in range(5)])
        asyncio.run(all_())
        self.assertGreaterEqual(stamps[0], 1030)
        self.assertTrue(all(b - a >= llm.Limiter.GAP - 1e-6 for a, b in zip(stamps, stamps[1:])))

    def test_pace_is_raised_only_when_it_is_the_bottleneck(self):
        f, lim = self.make(8)
        lim.ceiling = 10

        async def go(gap, minutes):
            end = f.t + minutes * 60
            while f.t < end:
                await lim.acquire("t", 1e9)
                f.t += gap
                lim.ok()
        asyncio.run(go(12, 20))
        self.assertEqual(lim.rpm, 8)                          # không ai phải chờ thì giữ nguyên
        asyncio.run(go(0.1, 2))
        self.assertEqual(lim.rpm, 9)
        asyncio.run(go(0.1, 30))
        self.assertEqual(lim.rpm, 10)                         # không vượt trần
        lim.rejected(None)
        self.assertEqual((lim.rpm, lim.hold), (9, 2 * llm.Limiter.CLEAN))

    def test_cancelled_waiter_leaves_the_queue(self):
        lim = llm.Limiter(1)

        async def go():
            await lim.acquire("a", time.monotonic() + 100)
            t = asyncio.create_task(lim.acquire("b", time.monotonic() + 100))
            await asyncio.sleep(0.05)
            t.cancel()
            await asyncio.gather(t, return_exceptions=True)
            self.assertEqual(lim.queue, [])
        asyncio.run(go())

    def test_retry_after_as_a_date(self):
        when = email.utils.format_datetime(dt.datetime.now(dt.timezone.utc) + dt.timedelta(seconds=40))
        self.assertAlmostEqual(llm.retry_after({"retry-after": when}), 40, delta=2)
        self.assertEqual((llm.retry_after({"retry-after": "7"}), llm.retry_after({}), llm.retry_after({"retry-after": "soon"})), (7.0, None, None))

    def test_circuit_breaker(self):
        f, lim = self.make(8)
        for _ in range(6):
            lim.failed()
        self.assertGreaterEqual(lim.pause_until - f.t, 45)


class ChatTest(unittest.TestCase):
    def setUp(self):
        self.env = mock.patch.dict(os.environ, {"VNPTAI_MODELS": "mock/v-flash,mock/v-swift,mock/v-pro"})
        self.env.start()
        llm._limiter, llm._budget = llm.Limiter(1000, window=1), llm.Budget(0)
        llm._limiter.GAP = 0
        self.quick = [mock.patch.object(llm.Limiter, "rejected", lambda s, r: setattr(s, "seen", r)),
                      mock.patch.object(llm.LLM, "_backoff", staticmethod(lambda n, d: asyncio.sleep(0)))]
        for q in self.quick:
            q.start()

    def tearDown(self):
        for q in self.quick:
            q.stop()
        self.env.stop()
        self.gw.close()
        llm._limiter = llm._budget = None

    def call(self, script, seconds=30, **kw):
        self.gw, self.rows = Gateway(script), []

        async def go():
            c = self.c = llm.LLM(self.gw.url, "k", "t", self.rows.append)
            try:
                return await c.chat("v-pro", MSG, deadline=time.monotonic() + seconds, **kw)
            finally:
                await c.close()
        return asyncio.run(go())

    def test_ok_and_request_shape(self):
        self.call([reply("a")], think="medium")
        b = self.gw.bodies[0]
        self.assertEqual((b["model"], b["stream"], b["reasoning_effort"]), ("mock/v-pro", False, "medium"))
        self.assertEqual((self.rows[0]["status"], self.rows[0]["prompt"], self.rows[0]["completion"]), (200, 100, 10))
        self.assertEqual(llm.budget().used, 110)
        self.assertEqual(llm.budget().held, 0)

    def test_429_then_ok(self):
        r = self.call([error(429, headers={"Retry-After": "3"}), reply("a")])
        self.assertEqual(r.choices[0].message.content, "a")
        self.assertEqual([x["status"] for x in self.rows], [429, 200])
        self.assertEqual(llm._limiter.seen, 3.0)
        self.assertGreater(self.rows[0]["unverified_tokens"], 0)
        self.assertIsNone(self.c.pending)

    def test_429_forever_surfaces_as_rate_limit(self):
        with self.assertRaises(openai.RateLimitError) as e:
            self.call([error(429)])
        self.assertEqual(type(e.exception).__name__, "RateLimitError")
        self.assertEqual(len(self.gw.bodies), llm.LLM.MAX_429)

    def test_503_surfaces_as_internal_server_error_after_retries(self):
        with mock.patch.object(llm.Limiter, "failed", lambda s: None), self.assertRaises(openai.InternalServerError) as e:
            self.call([error(503)])
        self.assertEqual(type(e.exception).__name__, "InternalServerError")
        self.assertEqual(len(self.gw.bodies), llm.LLM.MAX_DOWN)

    def test_gateway_down_for_a_while_then_back(self):
        with mock.patch.object(llm.Limiter, "failed", lambda s: None):
            r = self.call([error(503), "drop", "drop", error(502), "drop", error(504), reply("sống lại")])
        self.assertEqual(r.choices[0].message.content, "sống lại")
        self.assertIsNone(self.c.pending)

    def test_out_of_quota_is_not_hammered(self):
        with self.assertRaises(openai.RateLimitError):
            self.call([error(429, "You exceeded your current quota, please check your plan")])
        self.assertEqual(len(self.gw.bodies), 2)

    def test_429_does_not_use_up_the_tries_of_a_short_call(self):
        r = self.call([error(429), error(429), error(429), reply("a")], attempts=2, timeout_tries=1)
        self.assertEqual(r.choices[0].message.content, "a")

    def test_hang_cuts_follow_the_number_of_hangs_not_of_429(self):
        seen, real = [], asyncio.wait_for
        with mock.patch.object(llm.asyncio, "wait_for", lambda c, t: seen.append(round(t - 3)) or real(c, t)):
            r = self.call([error(429), ("slow", 6.4, reply("x")), error(429), reply("a")], hang_cuts=(6, 9, 20))
        self.assertEqual(r.choices[0].message.content, "a")
        self.assertEqual(seen, [6, 6, 9, 9])
        self.assertEqual([x["status"] for x in self.rows], [429, None, 429, 200])

    def test_patience_follows_the_measured_speed(self):
        with mock.patch.object(llm, "_speeds", llm.deque(maxlen=12)):
            self.assertEqual(llm.patience(5500, 45, 85), 63)                 # chưa đo được gì: 100 token mỗi giây
            llm._speeds.extend([150] * 6)
            self.assertEqual((llm.patience(5500, 45, 85), round(llm.patience(2500, 32, 50))), (45, 32))
            llm._speeds.extend([60] * 12)
            self.assertEqual((llm.patience(5500, 45, 85), round(llm.patience(2500, 32, 50))), (85, 50))
            llm._speeds.clear()
            self.call([reply("a", completion=900), reply("b", completion=20)])
            self.assertEqual(len(llm._speeds), 1)

    def test_cancelled_request_is_counted(self):
        self.gw, self.rows = Gateway([("slow", 3, reply("x"))]), []

        async def go():
            c = llm.LLM(self.gw.url, "k", "t", self.rows.append)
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
        with mock.patch.object(llm.Limiter, "failed", lambda s: None), self.assertRaises(openai.APIConnectionError) as e:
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
        with mock.patch.object(llm.Limiter, "rejected", lambda s, r: None):
            self.call([error(429), "drop", reply("a", prompt=300, completion=40)])
        self.assertEqual((llm.budget().used, llm.budget().held), (340 + sum(r.get("unverified_tokens") or 0 for r in self.rows), 0))
