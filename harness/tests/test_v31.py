"""Kiểm thử V3.1 (P0 & P1): Semaphore(5), cửa sổ TPM 62s, tách 429 concurrency, _speeds lạnh,
không raise lỗi hạ tầng ra Harbor, guard.gui_bypass, hang_cuts, finish() 430-520s, gui_think, CUT_CALL, VNPTAI_MODELS Vòng 2."""
import asyncio
import json
import os
import threading
import time
import types
import unittest
from unittest import mock

import httpx
import openai

from bengbeng import agent, guard, llm, prompts
from tests.gateway import Gateway, error, reply
from tests.test_agent import FINISH, Base, Box, ClockTest as _Clock
from tests.test_llm import MSG, FakeTime


class ConcurrencyV31Test(unittest.TestCase):
    def setUp(self):
        self.env = mock.patch.dict(os.environ, {"VNPTAI_MODELS": "v-flash, v-swift, v-pro", "HARNESS_CONC": "5"})
        self.env.start()
        llm._limiter = llm.Limiter(1000, window=1)
        llm._limiter.GAP = 0
        llm._budget = llm.Budget(0)
        llm._sem = None
        llm._sems.clear()

    def tearDown(self):
        self.env.stop()
        llm._limiter = llm._budget = llm._sem = None
        llm._sems.clear()

    def test_semaphore_caps_parallel_http_calls_at_5(self):
        lock = threading.Lock()
        state = {"active": 0, "peak": 0}

        def slow_ok(body):
            with lock:
                state["active"] += 1
                state["peak"] = max(state["peak"], state["active"])
            try:
                time.sleep(0.15)
                return reply("ok", prompt=100, completion=10)
            finally:
                with lock:
                    state["active"] -= 1

        gw = Gateway([slow_ok])
        try:
            async def go():
                c = llm.LLM(gw.url, "k", "t")
                try:
                    return await asyncio.gather(*[c.chat("v-pro", MSG, deadline=time.monotonic() + 30) for _ in range(10)])
                finally:
                    await c.close()

            rs = asyncio.run(go())
            self.assertEqual(len(rs), 10)
            self.assertLessEqual(state["peak"], 5)
            self.assertGreaterEqual(state["peak"], 2)
        finally:
            gw.close()

    def test_timeout_holds_slot_then_releases_and_cancel_never_leaks(self):
        sleeps = []
        real_sleep = asyncio.sleep

        async def spy_sleep(sec):
            sleeps.append(sec)
            await real_sleep(0)

        async def go():
            llm._sem = asyncio.Semaphore(1)
            c = llm.LLM("http://127.0.0.1:9/v1", "k", "t")

            async def timeout_once(**kw):
                raise openai.APITimeoutError(request=httpx.Request("POST", "http://127.0.0.1:9/v1"))

            c.client.chat.completions.create = timeout_once
            with mock.patch.object(llm.asyncio, "sleep", spy_sleep):
                with self.assertRaises(openai.APIConnectionError):
                    await c.chat("v-pro", MSG, deadline=time.monotonic() + 30, attempts=1, timeout_tries=1)
            self.assertTrue(any(abs(s - 1.5) < 1e-6 for s in sleeps), sleeps)
            self.assertEqual(llm._sem._value, 1)

            # CancelledError inside HTTP call must still release semaphore slot.
            started = asyncio.Event()

            async def hang_forever(**kw):
                started.set()
                await real_sleep(10)

            c.client.chat.completions.create = hang_forever
            task = asyncio.create_task(c.chat("v-pro", MSG, deadline=time.monotonic() + 30))
            await started.wait()
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
            self.assertEqual(llm._sem._value, 1)
            await c.close()

        asyncio.run(go())

    def test_waiting_for_semaphore_past_deadline_raises_out_of_time(self):
        async def go():
            sem = asyncio.Semaphore(1)
            await sem.acquire()
            llm._sem = sem
            c = llm.LLM("http://127.0.0.1:9/v1", "k", "t")
            try:
                with self.assertRaises(llm.OutOfTime):
                    await c.chat("v-pro", MSG, deadline=time.monotonic() + 5.2)
            finally:
                sem.release()
                await c.close()

        asyncio.run(go())


class LimiterV31Test(unittest.TestCase):
    def tearDown(self):
        llm._limiter = None

    def test_round2_defaults_and_round1_floor_guard(self):
        with mock.patch.dict(os.environ, {}, clear=False):
            for k in ("HARNESS_RPM", "HARNESS_RPM_MAX", "HARNESS_TPM"):
                os.environ.pop(k, None)
            llm._limiter = None
            lim = llm.limiter()
            self.assertEqual((lim.rpm, lim.ceiling, lim.tpm, lim.floor, lim.GAP), (28, 28, 280_000, 16, 0.25))

        with mock.patch.dict(os.environ, {"HARNESS_RPM": "8"}, clear=False):
            os.environ.pop("HARNESS_RPM_MAX", None)
            llm._limiter = None
            lim = llm.limiter()
            self.assertEqual((lim.rpm, lim.ceiling, lim.floor), (8, 8, 6))

    def test_tpm_sliding_window_and_reconcile(self):
        f = FakeTime()
        lim = llm.Limiter(rpm=100, window=62.0, clock=f.clock, wall=f.clock, sleep=f.sleep, tpm=280_000)

        async def go():
            e1 = await lim.acquire("t", 1e9, est_tokens=150_000)
            t1 = f.t
            e2 = await lim.acquire("t", 1e9, est_tokens=120_000)
            t2 = f.t
            self.assertLess(t2 - t1, 2.0)
            # Reconciling e1 down frees room immediately.
            lim.reconcile(e1, 50_000)
            e3 = await lim.acquire("t", 1e9, est_tokens=100_000)
            t3 = f.t
            self.assertLess(t3 - t2, 2.0)
            # Window is now at 50k + 120k + 100k = 270k; next 50k must wait until t1 + 62s.
            await lim.acquire("t", 1e9, est_tokens=50_000)
            t4 = f.t
            self.assertGreaterEqual(t4 - t1, 62.0)
            # Single request larger than tpm on empty window does not deadlock.
            f.t += 100.0
            await lim.acquire("t", f.t + 10.0, est_tokens=350_000)

        asyncio.run(go())

    def test_concurrency_429_and_short_retry_after_do_not_lower_rpm(self):
        f = FakeTime()
        lim = llm.Limiter(rpm=28, clock=f.clock, wall=f.clock, sleep=f.sleep)
        with mock.patch.object(llm.random, "uniform", lambda a, b: 3.0):
            lim.rejected(None, short=True)
            self.assertEqual((lim.rpm, lim.rejects, lim.pause_until - f.t), (28, 0, 3.0))
            lim.rejected(2.0)
            self.assertEqual((lim.rpm, lim.rejects, lim.pause_until - f.t), (28, 0, 3.0))
            lim.rejected(4.0)
            self.assertEqual((lim.rpm, lim.rejects, lim.pause_until - f.t), (28, 0, 4.0))
            # Regular RPM 429 pauses until minute boundary and drops rpm on repeated hits.
            f.t = 1030.0
            lim.rejected(None)
            self.assertEqual((lim.rpm, lim.rejects), (28, 1))
            self.assertGreater(lim.pause_until - f.t, 25.0)
            f.t = lim.pause_until + 1
            lim.rejected(10.0)
            self.assertEqual((lim.rpm, lim.rejects), (27, 2))

    def test_chat_detects_concurrency_429_and_reconciles_tpm(self):
        with mock.patch.dict(os.environ, {"VNPTAI_MODELS": "v-flash,v-swift,v-pro"}):
            lim = llm.Limiter(rpm=28, window=62.0, tpm=280_000)
            lim.GAP = 0
            llm._limiter, llm._budget = lim, llm.Budget(0)
            calls = []

            def spy_rejected(self_, ra, short=False):
                calls.append((ra, short))

            gw = Gateway([error(429, "Too many concurrent requests, max 5"), reply("ok", prompt=300, completion=90)])
            try:
                async def go():
                    c = llm.LLM(gw.url, "k", "t")
                    try:
                        return await c.chat("v-pro", MSG, deadline=time.monotonic() + 30)
                    finally:
                        await c.close()

                with mock.patch.object(llm.Limiter, "rejected", spy_rejected):
                    r = asyncio.run(go())
                self.assertEqual(r.choices[0].message.content, "ok")
                self.assertEqual(calls, [(None, True)])
                # Rejected 429 reconciled to 0, 200 OK reconciled to 300 + 90 = 390.
                self.assertEqual(sum(x[1] for x in lim.tokens_sent), 390)
            finally:
                gw.close()
                llm._limiter = llm._budget = None

    def test_502_503_504_and_connect_errors_reconcile_tpm_to_zero(self):
        with mock.patch.dict(os.environ, {"VNPTAI_MODELS": "v-flash,v-swift,v-pro"}):
            lim = llm.Limiter(rpm=100, window=62.0, tpm=280_000)
            lim.GAP = 0
            llm._limiter, llm._budget = lim, llm.Budget(0)
            gw = Gateway([error(502), error(503), error(504), "drop", reply("ok", prompt=200, completion=50)])
            try:
                async def go():
                    c = llm.LLM(gw.url, "k", "t")
                    try:
                        with mock.patch.object(llm.LLM, "_backoff", mock.AsyncMock()):
                            r = await c.chat("v-pro", MSG, deadline=time.monotonic() + 30)
                            self.assertEqual(r.choices[0].message.content, "ok")
                            # ConnectTimeout must also reconcile its TPM entry to 0.
                            cause = type("ConnectTimeout", (Exception,), {})()

                            async def conn_timeout(**kw):
                                raise openai.APITimeoutError(request=httpx.Request("POST", gw.url)) from cause

                            c.client.chat.completions.create = conn_timeout
                            with self.assertRaises(openai.APIConnectionError):
                                await c.chat("v-pro", MSG, deadline=time.monotonic() + 30, attempts=1, timeout_tries=1)
                    finally:
                        await c.close()

                asyncio.run(go())
                # 502, 503, 504, drop, and ConnectTimeout all reconciled to 0; only the 200 OK (200+50=250) remains.
                self.assertEqual(sum(x[1] for x in lim.tokens_sent), 250)
                self.assertEqual(sum(1 for x in lim.tokens_sent if x[1] == 0), 5)
            finally:
                gw.close()
                llm._limiter = llm._budget = None

    def test_speeds_cold_start_and_patience(self):
        with mock.patch.dict(os.environ, {"VNPTAI_MODELS": "v-flash,v-swift,v-pro"}):
            llm._limiter, llm._budget = llm.Limiter(1000, window=1), llm.Budget(0)
            llm._limiter.GAP = 0
            with mock.patch.object(llm, "_speeds", llm.deque(maxlen=12)):
                self.assertEqual(llm.patience(5000, 42, 85), 58.0)     # 0 samples -> 100 tok/s
                llm._speeds.append(150.0)
                self.assertEqual(llm.patience(5000, 42, 85), 58.0)     # 1 sample > 100 capped at 100
                llm._speeds.clear()
                llm._speeds.append(50.0)
                self.assertEqual(llm.patience(2000, 20, 85), 48.0)     # 1 sample < 100 used directly
                llm._speeds.append(90.0)
                self.assertAlmostEqual(llm.patience(2100, 25, 50), 38.0)  # 2 samples -> median 70 tok/s

                llm._speeds.clear()
                gw = Gateway([reply("short", completion=79), reply("ok", completion=80)])
                try:
                    async def go():
                        c = llm.LLM(gw.url, "k", "t")
                        try:
                            await c.chat("v-pro", MSG, deadline=time.monotonic() + 30)
                            self.assertEqual(len(llm._speeds), 0)
                            await c.chat("v-pro", MSG, deadline=time.monotonic() + 30)
                            self.assertEqual(len(llm._speeds), 1)
                        finally:
                            await c.close()

                    asyncio.run(go())
                finally:
                    gw.close()
                    llm._limiter = llm._budget = None


class AgentV31Test(Base):
    def test_models_order_v_flash_first_routes_all_roles_to_v_pro(self):
        env = {"VNPTAI_MODELS": "v-flash, v-swift, v-pro"}
        with mock.patch.dict(os.environ, env):
            box = Box(card={"card": "x", "scans": ["/app/files/1.png"], "gui": "", "site": "http://x/"})
            box.pages = lambda w: json.dumps({"card": "WEB", "scans": []} if w[0] == "card" else {"ask": ["a"]})
            gw = Gateway([lambda b: reply('{"open":[1]}') if "ITEMS" in str(b["messages"][1]["content"])
                          else reply("=== [1]\ntext") if any(isinstance(p, dict) and p.get("type") == "image_url" for m in b["messages"] if isinstance(m.get("content"), list) for p in m["content"])
                          else reply("OK") if "independent examiner" in str(b["messages"][0]["content"])
                          else reply("", [FINISH])])
            try:
                logs = os.path.join(self.tmp.name, "m1")
                os.makedirs(logs)
                a = agent.HarnessAgent.__new__(agent.HarnessAgent)
                a.logger = __import__("logging").getLogger("t")
                a.logs_dir = __import__("pathlib").Path(logs)
                a.main_model, a.think, a.gui_think, a.read_model, a.read_fallback, a.save_images = "v-pro", "medium", "", "v-pro", "", False
                ctx = types.SimpleNamespace(n_input_tokens=0, n_output_tokens=0, metadata={})
                conn = types.SimpleNamespace(resolved_base_url=gw.url, api_key="k", model_id="v-flash")
                with mock.patch.object(agent.HarnessAgent, "model_connection", conn, create=True), \
                     mock.patch.object(agent.HarnessAgent, "session_id", "m1", create=True):
                    asyncio.run(a.run("Task", box, ctx))
                self.assertGreaterEqual(len(gw.bodies), 4)
                self.assertEqual({b["model"] for b in gw.bodies}, {"v-pro"})
            finally:
                gw.close()

    def test_infra_errors_never_raise_and_500_slims_before_first_retry(self):
        # APIConnectionError exits cleanly (not reviewed, not acted).
        with mock.patch.object(llm.Limiter, "failed", lambda s: None):
            r = self.run_one(["drop"])
        self.assertIsNone(r.err)
        self.assertEqual(r.ctx.metadata["outcome"], "gateway:APIConnectionError")
        self.assertIn("stopped by the gateway", r.raw)

        # HTTP 500 (sau 2 lần thử của LLM.chat) làm Run.main nén lịch sử ngay trước lần retry đầu tiên (broken == 1).
        big = "X" * 3000
        self.gw = Gateway([
            lambda b: reply("", [("bash", {"command": "echo big"})], reasoning="R" * 1000) if len(self.gw.bodies) == 1
            else error(500, "server error") if len(self.gw.bodies) in (2, 3)
            else reply("", [FINISH])
        ])
        try:
            r = asyncio.run(self.one(self.gw, Box(bash=lambda s: (big, 0)), name="s500"))
            self.assertIsNone(r.err)
            self.assertEqual(r.ctx.metadata["outcome"], "finished")
            # Request 2 & 3 had full tool output (3000 X); Request 4 (first outer retry after 500) must be slimmed.
            req2_tool = [m["content"] for m in self.gw.bodies[1]["messages"] if m["role"] == "tool"][0]
            req4_tool = [m["content"] for m in self.gw.bodies[3]["messages"] if m["role"] == "tool"][0]
            self.assertIn("X" * 2000, req2_tool)
            self.assertIn("...[cut]", req4_tool)
            self.assertLess(len(req4_tool), len(req2_tool))
            self.assertNotIn("reasoning_content", self.gw.bodies[3]["messages"][2])
        finally:
            self.gw.close()

        # Quota 429 exits cleanly without outer retry waves.
        with mock.patch.object(llm.Limiter, "rejected", lambda s, r: None):
            r = self.run_one([error(429, "You exceeded your current quota")], name="q429")
        self.assertIsNone(r.err)
        self.assertEqual(r.ctx.metadata["outcome"], "gateway:RateLimitError")

        # OutOfTime raised inside Run.main is caught cleanly by HarnessAgent.run.
        with mock.patch.object(agent.Run, "main", side_effect=llm.OutOfTime()):
            r = self.run_one([reply("", [FINISH])], name="oot")
        self.assertIsNone(r.err)
        self.assertEqual(r.ctx.metadata["outcome"], "out_of_time")

    def test_hang_cuts_for_http_x11_nongui_and_auditor(self):
        seen = []
        real_chat = llm.LLM.chat

        async def spy(self_, model, msgs, **kw):
            seen.append((kw.get("role", "main"), kw.get("hang_cuts")))
            return await real_chat(self_, model, msgs, **kw)

        with mock.patch.object(llm, "_speeds", llm.deque(maxlen=12)), mock.patch.object(llm.LLM, "chat", spy):
            for gui_kind, want_main in (
                ("http", (25.0, 25.0 * 1.35, 110)),
                ("x11", (29.0, 29.0 * 1.35, 110)),
                ("", (58.0, 58.0 * 1.35, 105)),
            ):
                with self.subTest(gui=gui_kind):
                    seen.clear()
                    box = Box(card={"card": "x", "scans": [], "gui": gui_kind, "site": ""})
                    r = self.run_one([reply("", [FINISH])], box, name=f"hc_{gui_kind or 'none'}")
                    self.assertIsNone(r.err)
                    main_cuts = next(c for role, c in seen if role == "main")
                    audit_cuts = next(c for role, c in seen if role == "auditor")
                    self.assertEqual(main_cuts, want_main)
                    self.assertEqual(audit_cuts, (85,))
            # Slower speed raises auditor dynamic patience above 85s up to 110s.
            llm._speeds.extend([70.0, 70.0])
            seen.clear()
            self.run_one([reply("", [FINISH])], Box(), name="hc_slow")
            audit_cuts = next(c for role, c in seen if role == "auditor")
            self.assertEqual(audit_cuts, (108.0,))

    def test_gui_think_hook_boosts_on_zoom_error_unchanged_and_drops_on_last_call(self):
        box = Box(card={"card": "x", "scans": [], "gui": "http", "site": ""})
        n = {"shot": 0}

        def screen(s):
            n["shot"] += 1
            if n["shot"] == 5:
                return json.dumps({"log": "the screen did not change after these actions; check focus"}) + "\n" + json.dumps({"shot": "final", "w": 1280, "h": 720, "b64": "QUJD"})
            return json.dumps({"shot": "final", "w": 1280, "h": 720, "b64": "QUJD"})

        box.screen = screen
        script = [
            reply("", [("gui", {"actions": [{"type": "click", "x": 10, "y": 10}]})]),                # step 1 -> medium
            reply("", [("gui", {"actions": [{"type": "shot", "box": [0, 0, 100, 100]}]})]),          # step 2 -> low (after normal click)
            reply("", [("gui", {"actions": [{"type": "click", "x": 20, "y": 20}]})]),                # step 3 -> medium (after shot box)
            reply("", [("gui", {"actions": [{"type": "click", "x": 30, "y": 30}]})]),                # step 4 -> low (after normal click)
            reply("", [("view", {"items": ["/app/a.png"]})]),                                        # step 5 -> medium (after unchanged screen)
            reply("", [("bash", {"command": "echo hi"})]),                                           # step 6 -> medium (after view)
            reply("", [FINISH]),                                                                     # step 7 -> low
        ]
        gw = Gateway(script + [reply("OK")])
        try:
            logs = os.path.join(self.tmp.name, "gt")
            os.makedirs(logs)
            a = agent.HarnessAgent.__new__(agent.HarnessAgent)
            a.logger = __import__("logging").getLogger("t")
            a.logs_dir = __import__("pathlib").Path(logs)
            a.main_model, a.think, a.gui_think, a.read_model, a.read_fallback, a.save_images = "v-pro", "medium", "low", "v-pro", "", False
            ctx = types.SimpleNamespace(n_input_tokens=0, n_output_tokens=0, metadata={})
            conn = types.SimpleNamespace(resolved_base_url=gw.url, api_key="k")
            with mock.patch.object(agent.HarnessAgent, "model_connection", conn, create=True), \
                 mock.patch.object(agent.HarnessAgent, "session_id", "gt", create=True):
                asyncio.run(a.run("GUI task", box, ctx))
            efforts = [b.get("reasoning_effort") for b in gw.bodies[:7]]
            self.assertEqual(efforts, ["medium", "low", "medium", "low", "medium", "medium", "low"])
        finally:
            gw.close()

    def test_cut_call_truncated_json_does_not_execute_and_retries_with_11000(self):
        box = Box()
        truncated = {
            "id": "c1", "object": "chat.completion", "model": "mock/v-pro",
            "choices": [{
                "index": 0, "finish_reason": "length",
                "message": {
                    "role": "assistant", "content": "",
                    "tool_calls": [{"id": "tc1", "type": "function", "function": {"name": "bash", "arguments": '{"command": "echo SECRET_TRUNC'}}],
                },
            }],
            "usage": {"prompt_tokens": 100, "completion_tokens": 5000},
        }
        r = self.run_one([truncated, reply("", [("bash", {"command": "echo ok"})]), reply("", [FINISH])], box)
        self.assertIsNone(r.err)
        self.assertFalse(any("SECRET_TRUNC" in s for s in box.scripts))
        self.assertIn("echo ok", box.scripts)
        self.assertIn("length limit inside this call", r.raw)
        self.assertEqual(self.gw.bodies[1]["max_tokens"], 11_000)

    def test_gui_bypass_blocked_in_agent_bash_and_edit_then(self):
        for gui_kind in ("x11", "http"):
            with self.subTest(gui=gui_kind):
                self.tearDown(), self.setUp()
                box = Box(card={"card": "x", "scans": [], "gui": gui_kind, "site": ""})
                r = self.run_one([
                    reply("", [("bash", {"command": "xdotool click 1"})]),
                    reply("", [("bash", {"command": "curl -s http://gui.local:8000/v1/screenshot"})]),
                    reply("", [("edit", {"path": "/tmp/w/a.py", "old": "a", "new": "b", "then": "import -window root /tmp/a.png"})]),
                    reply("", [FINISH]),
                ], box)
                self.assertIsNone(r.err)
                self.assertFalse(any("xdotool" in s or "gui.local:8000" in s or "import -window" in s for s in box.scripts))
                self.assertEqual(r.raw.count("is disabled on screen tasks"), 3)

    def test_prompts_contain_v31_rules(self):
        self.assertIn("under 300 words", prompts.AUDITOR)
        self.assertIn("not shown in the material given to you", prompts.AUDITOR)
        self.assertIn("Never chain `goto`", prompts.GUI)
        self.assertIn("dropdown or combobox", prompts.GUI)
        self.assertIn("/app/output", prompts.GUI)
        self.assertNotIn("unless gui itself fails", prompts.GUI_HTTP)
        self.assertIn("application URLs", prompts.GUI_HTTP)
        self.assertIn("ERP", prompts.GUI_HTTP)
        self.assertIn("ERP", prompts.GUI_NOTE)

    def test_step_does_not_increment_on_transient_gateway_retry(self):
        box = Box(card={"card": "x", "scans": [], "gui": "http", "site": ""})
        script = (
            [error(429, "rate limit")] * llm.LLM.MAX_429
            + [reply("", [("gui", {"actions": [{"type": "click", "x": 10, "y": 10}]})]), reply("", [FINISH]), reply("OK")]
        )
        gw = Gateway(script)
        try:
            logs = os.path.join(self.tmp.name, "step_retry")
            os.makedirs(logs)
            a = agent.HarnessAgent.__new__(agent.HarnessAgent)
            a.logger = __import__("logging").getLogger("t")
            a.logs_dir = __import__("pathlib").Path(logs)
            a.main_model, a.think, a.gui_think, a.read_model, a.read_fallback, a.save_images = "v-pro", "medium", "low", "v-pro", "", False
            ctx = types.SimpleNamespace(n_input_tokens=0, n_output_tokens=0, metadata={})
            conn = types.SimpleNamespace(resolved_base_url=gw.url, api_key="k")
            with mock.patch.object(llm.Limiter, "rejected", lambda s, r: None), \
                 mock.patch.object(agent.HarnessAgent, "model_connection", conn, create=True), \
                 mock.patch.object(agent.HarnessAgent, "session_id", "step_retry", create=True):
                asyncio.run(a.run("GUI task", box, ctx))
            self.assertEqual(ctx.metadata["outcome"], "finished")
            # Only 2 successful main turns (gui click + finish); failed 429 wave did not bump step.
            self.assertEqual(ctx.metadata["steps"], 2)
            main_bodies = [b for b in gw.bodies if "independent examiner" not in str(b["messages"][0]["content"])]
            # Turn 1 after retry must still have reasoning_effort="medium", turn 2 drops to "low".
            self.assertEqual(main_bodies[llm.LLM.MAX_429]["reasoning_effort"], "medium")
            self.assertEqual(main_bodies[llm.LLM.MAX_429 + 1]["reasoning_effort"], "low")
        finally:
            gw.close()


class FinishClockV31Test(_Clock):
    test_warning_marks = test_command_never_runs_past_the_limit = test_late_finish_is_confirmed_without_examiner = test_facts_and_faults_by_the_clock = None
    test_known_fault_near_the_end_is_written_down = test_no_model_call_after_stop = test_budget_gone_between_two_steps_keeps_the_files = None

    def test_finish_at_450s_accepts_immediately_without_review_loop(self):
        self.shift, self.zero = 0.0, time.monotonic()
        r = self.run_one([reply("", [("bash", {"command": "tua"})]), reply("", [FINISH])], Box(bash=self.jump(450)), name="f450")
        self.assertIsNone(r.err)
        self.assertEqual((r.ctx.metadata["outcome"], r.ctx.metadata["reviewed"], r.ctx.metadata["verified"], len(self.gw.bodies)), ("finished", 1, "unverified", 2))

    def test_finish_below_430s_with_cut_auditor_keeps_one_self_review(self):
        self.shift, self.zero = 0.0, time.monotonic()
        r = self.run_one([reply("", [("bash", {"command": "tua"})]), reply("", [FINISH])], Box(bash=self.jump(200)), verdict=reply("", finish="length"), name="f200")
        self.assertIsNone(r.err)
        self.assertEqual((r.ctx.metadata["outcome"], r.ctx.metadata["reviewed"], r.ctx.metadata["audit"], r.ctx.metadata["verified"]), ("finished", 2, "failed:cut", "unverified"))


class GuardV31Test(unittest.TestCase):
    def test_gui_bypass_refused(self):
        for cmd in (
            "xdotool click 1",
            "DISPLAY=:99 sudo xdotool key Return",
            "timeout 10 /usr/bin/xdotool type hi",
            "import -window root /tmp/s.png",
            "xwd -root -out /tmp/s.xwd",
            "scrot /tmp/a.png",
            "xwininfo -root -tree",
            "wmctrl -l",
            "xprop -root",
            "xclip -o",
            "xsel -ob",
            "ps aux",
            "pgrep -af python",
            "pidof xterm",
            "cat /proc/1/cmdline",
            "ls /proc",
            "find /proc -maxdepth 2 -name cmdline",
            "find / -path '/proc/*/environ'",
            "curl -s http://gui.local:8000/v1/screenshot",
            "wget -qO- http://gui.local:8000/v1/screenshot",
            "curl -s http://erp.local/api/orders",
            "wget -qO- http://erp.local",
            "getent hosts erp.local",
            "nc -zv erp.local 80",
            "nmap erp.local",
            "cat /etc/hosts",
            "python3 -c 'import subprocess; subprocess.run([\"xdotool\", \"key\", \"a\"])'",
            "python3 -c 'import requests'",
            "python3 -c 'from urllib.request import urlopen'",
            "python3 -c 'import socket'",
            "python3 -c 'import httpx'",
            "python3 -c 'import aiohttp'",
            "python3 -c 'import http.client'",
            "python3 -c 'from http import client'",
            "python3 -c \"open('/proc/1/environ').read()\"",
            "python3 -c \"open('/etc/hosts').read()\"",
            "python3 - <<'EOF'\nimport urllib.request\nurllib.request.urlopen('http://gui.local:8000/v1/screenshot')\nEOF",
            "python3 - <<'EOF'\nimport subprocess\nsubprocess.run(['import', '-window', 'root', '/tmp/a.png'])\nEOF",
            "cat <<'EOF' > /tmp/w/a.py\nimport requests\nrequests.get('http://erp.local')\nEOF",
            "cat > /tmp/w/b.sh <<EOF\nps aux\nEOF",
            "echo 'import requests' > /tmp/w/c.py",
            "bash -c 'xdotool mousemove 10 10'",
            "x=$(curl -s http://gui.local:8000/v1/screenshot)",
        ):
            with self.subTest(cmd):
                msg = guard.gui_bypass(cmd)
                self.assertTrue(msg.startswith("[not run:"), (cmd, msg))
                self.assertIn("gui", msg)

    def test_gui_bypass_allowed(self):
        for cmd in (
            'python3 -c "import os, json; print(1)"',
            "python3 - <<'EOF'\nimport pathlib, re\nprint('ok')\nEOF",
            "python3 - <<'EOF'\nimport json, decimal, math, csv, datetime, openpyxl\ndata = {\"requests\": [1, 2], \"ps\": 3, \"item\": \"CPU Socket AM5\"}\nopen('/app/output/answer.json', 'w').write(json.dumps(data))\nEOF",
            "cat <<'EOF' > /app/output/answer.json\n{\"requests\": [{\"id\": 1, \"note\": \"ok; ps aux\"}], \"ps\": 5}\nEOF",
            "echo '{\"status\": \"ok; curl\"}' > /app/output/answer.json",
            "grep -rn xdotool /app",
            "grep -rn 'gui.local:8000' /app",
            'echo "do not use xdotool or gui.local:8000"',
            "cat > /tmp/w/note.txt <<'EOF'\nxdotool click 1\nimport -window root\nhttp://gui.local:8000\nEOF",
            "# xdotool click 1\nls /app",
            "mkdir -p /tmp/w /app/output; find / -name '*.pdf' -not -path '/usr/*' -not -path '/proc/*' 2>/dev/null | head",
            "find / ! -path '/proc*' -name '*.txt'",
            "find / -path /proc -prune -o -name '*.pdf' -print",
        ):
            with self.subTest(cmd):
                self.assertEqual(guard.gui_bypass(cmd), "", cmd)

    def test_gui_bypass_allow_net_flag(self):
        # allow_net=True (bài lai web+gui) cho phép mạng thường nhưng vẫn chặn gui.local, X11, ps, /proc.
        self.assertEqual(guard.gui_bypass("curl -s http://app.local:8000/api/items", allow_net=True), "")
        self.assertEqual(guard.gui_bypass("python3 -c 'import requests'", allow_net=True), "")
        for blocked in ("curl -s http://gui.local:8000/v1/screenshot", "ps aux", "cat /proc/1/cmdline", "xdotool click 1"):
            with self.subTest(blocked):
                self.assertTrue(guard.gui_bypass(blocked, allow_net=True).startswith("[not run:"), blocked)


if __name__ == "__main__":
    unittest.main()
