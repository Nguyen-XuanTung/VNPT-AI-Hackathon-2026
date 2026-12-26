"""Kiểm thử V3.2: TPM tách theo model (76K/95K/114K) + pause_until riêng, read_model=v-flash + read_fallback=v-pro,
van xả ContextOverflow 128K sang v-flash (enable_thinking=True), và siết outgoing() (SOFT_CONTEXT=26_000, GUI 3 ảnh / Non-GUI 1 ảnh)."""
import asyncio
import json
import os
import time
import types
import unittest
from pathlib import Path
from unittest import mock

import bengbeng
from bengbeng import agent, guard, llm, prompts
from tests.gateway import Gateway, error, reply
from tests.test_agent import FINISH, Base, Box
from tests.test_llm import MSG, FakeTime


class LimiterV32Test(unittest.TestCase):
    def tearDown(self):
        llm._limiter = llm._budget = None

    def test_per_model_tpm_defaults_and_env_overrides(self):
        with mock.patch.dict(os.environ, {}, clear=False):
            for k in ("HARNESS_RPM", "HARNESS_RPM_MAX", "HARNESS_TPM", "HARNESS_TPM_PRO", "HARNESS_TPM_SWIFT", "HARNESS_TPM_FLASH"):
                os.environ.pop(k, None)
            llm._limiter = None
            lim = llm.limiter()
            self.assertEqual((lim.rpm, lim.tpm), (28, 280_000))
            self.assertEqual(lim.model_tpm, {"v-pro": 76_000, "v-swift": 95_000, "v-flash": 114_000})

        with mock.patch.dict(
            os.environ,
            {"HARNESS_TPM_PRO": "50000", "HARNESS_TPM_SWIFT": "62000", "HARNESS_TPM_FLASH": "75000"},
            clear=False,
        ):
            llm._limiter = None
            lim = llm.limiter()
            self.assertEqual(lim.model_tpm, {"v-pro": 50_000, "v-swift": 62_000, "v-flash": 75_000})

    def test_per_model_tpm_sliding_window_no_head_of_line_blocking(self):
        f = FakeTime()
        lim = llm.Limiter(
            rpm=100, window=62.0, clock=f.clock, wall=f.clock, sleep=f.sleep,
            tpm=280_000, model_tpm={"v-pro": 76_000, "v-swift": 95_000, "v-flash": 114_000},
        )
        lim.GAP = 0

        async def go():
            e_pro = await lim.acquire("p1", 1e9, est_tokens=70_000, model="vnptai-hackathon-2026/v-pro")
            # v-pro waiter (needs 20K more, 70K+20K > 76K) must wait 62s.
            t_pro_wait = asyncio.create_task(lim.acquire("p2", 1e9, est_tokens=20_000, model="v-pro"))
            await asyncio.sleep(0)
            # FakeTime.sleep advances f.t when t_pro_wait yields; capture current time right before acquiring flash/swift.
            t_before = f.t
            # Concurrent v-flash (100K <= 114K) and v-swift (90K <= 95K) must NOT wait behind v-pro!
            await lim.acquire("f1", 1e9, est_tokens=100_000, model="vnptai-hackathon-2026/v-flash")
            t_flash = f.t
            await lim.acquire("s1", 1e9, est_tokens=90_000, model="v-swift")
            t_swift = f.t
            self.assertEqual(t_flash, t_before)
            self.assertEqual(t_swift, t_before)
            self.assertFalse(t_pro_wait.done())
            # Reconciling e_pro to 0 frees v-pro's window immediately.
            lim.reconcile(e_pro, 0)
            await t_pro_wait
            self.assertLess(f.t - t_before, 2.0)

        asyncio.run(go())

    def test_pause_until_isolated_per_model_and_global_when_empty(self):
        f = FakeTime()
        lim = llm.Limiter(rpm=100, window=62.0, clock=f.clock, wall=f.clock, sleep=f.sleep)
        lim.GAP = 0

        async def go():
            with mock.patch.object(llm.random, "uniform", lambda a, b: 1.0):
                lim.rejected(30.0, model="vnptai-hackathon-2026/v-pro")
            self.assertGreaterEqual(lim.paused_until("v-pro") - f.t, 30.0)
            self.assertEqual(lim.paused_until("v-flash"), 0.0)
            self.assertEqual(lim.pause_until, 0.0)

            t0 = f.t
            # v-pro queues first while paused; v-flash must still pass immediately with 0s wait.
            t_pro = asyncio.create_task(lim.acquire("p", 1e9, est_tokens=1000, model="v-pro"))
            await asyncio.sleep(0)
            t_before = f.t
            await lim.acquire("f", 1e9, est_tokens=1000, model="v-flash")
            self.assertEqual(f.t, t_before)
            self.assertFalse(t_pro.done())
            await t_pro
            self.assertGreaterEqual(f.t - t0, 30.0)

            # Empty model="" pauses all models globally.
            with mock.patch.object(llm.random, "uniform", lambda a, b: 1.0):
                lim.rejected(25.0)
            self.assertGreaterEqual(lim.paused_until("v-pro") - f.t, 25.0)
            self.assertGreaterEqual(lim.paused_until("v-flash") - f.t, 25.0)

        asyncio.run(go())

    def test_chat_routes_tpm_429_per_model_and_rpm_429_globally(self):
        with mock.patch.dict(os.environ, {"VNPTAI_MODELS": "v-flash,v-swift,v-pro"}):
            lim = llm.Limiter(rpm=28, window=62.0, tpm=280_000, model_tpm={"v-pro": 76_000, "v-flash": 114_000})
            lim.GAP = 0
            llm._limiter, llm._budget = lim, llm.Budget(0)
            calls = []

            def spy_rejected(self_, ra, short=False, model=""):
                calls.append((ra, short, model))

            gw = Gateway([
                error(429, "TPM limit exceeded for model", headers={"Retry-After": "12"}),
                error(429, "RPM limit exceeded", headers={"Retry-After": "15"}),
                reply("ok", prompt=120, completion=30),
            ])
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
                self.assertEqual(calls, [(12.0, False, "v-pro"), (15.0, False, "")])
                # Both 429 entries reconciled to 0; only the 200 OK (150) remains.
                self.assertEqual(sum(x[1] for x in lim.tokens_sent), 150)
                self.assertEqual(sum(1 for x in lim.tokens_sent if x[1] == 0), 2)
            finally:
                gw.close()
                llm._limiter = llm._budget = None


class AgentV32Test(Base):
    def make_default_agent(self, name="def"):
        logs = Path(self.tmp.name) / name
        logs.mkdir(exist_ok=True)
        a = agent.HarnessAgent(logs_dir=logs)
        return a, logs

    def run_agent(self, a, gw, box, task="Ghi /app/output/a.json", model_id=""):
        ctx = types.SimpleNamespace(n_input_tokens=0, n_output_tokens=0, metadata={})
        conn = types.SimpleNamespace(resolved_base_url=gw.url, api_key="k", model_id=model_id)
        with mock.patch.object(agent.HarnessAgent, "model_connection", conn, create=True), \
             mock.patch.object(agent.HarnessAgent, "session_id", a.logs_dir.name, create=True):
            try:
                asyncio.run(a.run(task, box, ctx))
                err = None
            except Exception as e:
                err = e
        raw = (a.logs_dir / "trajectory.json").read_text(encoding="utf-8")
        return types.SimpleNamespace(err=err, ctx=ctx, raw=raw)

    def test_version_and_default_models(self):
        self.assertEqual(bengbeng.__version__, "3.2.1")
        a, _ = self.make_default_agent("ver")
        self.assertEqual((a.main_model, a.think, a.gui_think, a.read_model, a.read_fallback), ("v-pro", "medium", "", "v-flash", "v-pro"))

    def test_default_reader_uses_v_flash_without_thinking_and_falls_back_to_v_pro(self):
        with mock.patch.dict(os.environ, {"VNPTAI_MODELS": "vnptai-hackathon-2026/v-flash,vnptai-hackathon-2026/v-swift,vnptai-hackathon-2026/v-pro"}):
            # Case 1: normal read uses v-flash with enable_thinking=False; main & auditor use v-pro.
            a, _ = self.make_default_agent("r_ok")
            box = Box(card={"card": "x", "scans": ["/app/files/1.png"], "gui": "", "site": ""})
            gw = Gateway([
                lambda b: reply("=== [1]\nnoi dung hoa don") if "v-flash" in b["model"]
                else reply("OK") if "independent examiner" in str(b["messages"][0]["content"])
                else reply("", [FINISH])
            ])
            try:
                r = self.run_agent(a, gw, box)
                self.assertIsNone(r.err)
                reader_bodies = [b for b in gw.bodies if "v-flash" in b["model"]]
                pro_bodies = [b for b in gw.bodies if "v-pro" in b["model"]]
                self.assertEqual(len(reader_bodies), 1)
                self.assertEqual(reader_bodies[0].get("extra_body"), None)
                self.assertEqual(reader_bodies[0].get("chat_template_kwargs"), {"enable_thinking": False})
                self.assertNotIn("reasoning_effort", reader_bodies[0])
                self.assertEqual(len(pro_bodies), 2)
                self.assertIn("reasoning_effort", pro_bodies[0])
                self.assertIn("noi dung hoa don", r.raw)
            finally:
                gw.close()

            # Case 2: single-page failure on v-flash falls back cleanly to v-pro.
            a2, _ = self.make_default_agent("r_fb")
            box2 = Box(card={"card": "x", "scans": ["/app/files/only.png"], "gui": "", "site": ""})
            gw2 = Gateway([
                lambda b: error(400, "bad image") if "v-flash" in b["model"]
                else reply("=== [1]\ndoc lai bang pro") if any(
                    isinstance(p, dict) and p.get("type") == "image_url"
                    for m in b["messages"] if isinstance(m.get("content"), list) for p in m["content"]
                )
                else reply("OK") if "independent examiner" in str(b["messages"][0]["content"])
                else reply("", [FINISH])
            ])
            try:
                r2 = self.run_agent(a2, gw2, box2)
                self.assertIsNone(r2.err)
                self.assertIn("doc lai bang pro", r2.raw)
                self.assertNotIn("NOT READ:", r2.raw)
                read_models = [b["model"] for b in gw2.bodies if any(
                    isinstance(p, dict) and p.get("type") == "image_url"
                    for m in b["messages"] if isinstance(m.get("content"), list) for p in m["content"]
                )]
                self.assertEqual(read_models, ["vnptai-hackathon-2026/v-flash", "vnptai-hackathon-2026/v-pro"])
            finally:
                gw2.close()

    def test_context_overflow_relief_valve_switches_to_v_flash_with_thinking(self):
        with mock.patch.dict(os.environ, {"VNPTAI_MODELS": "mock/v-flash,mock/v-swift,mock/v-pro"}):
            # Overflow twice on v-pro -> 1 relief turn on v-flash (enable_thinking=True) -> back to v-pro -> finish!
            a, _ = self.make_default_agent("ovf_ok")
            seq = {"n": 0}

            def handler(b):
                if "independent examiner" in str(b["messages"][0]["content"]):
                    return reply("OK")
                seq["n"] += 1
                if seq["n"] in (1, 2):
                    return error(400, "maximum context length exceeded")
                if seq["n"] == 3:
                    return reply("relief", [("bash", {"command": "echo rescued"})])
                return reply("", [FINISH])

            gw = Gateway([handler])
            box = Box()
            try:
                r = self.run_agent(a, gw, box)
                self.assertIsNone(r.err)
                self.assertEqual(r.ctx.metadata["outcome"], "finished")
                self.assertIn("echo rescued", box.scripts)
                main_bodies = [b for b in gw.bodies if "independent examiner" not in str(b["messages"][0]["content"])]
                self.assertEqual([b["model"] for b in main_bodies], ["mock/v-pro", "mock/v-pro", "mock/v-flash", "mock/v-pro"])
                self.assertEqual(main_bodies[2].get("chat_template_kwargs"), {"enable_thinking": True})
                self.assertNotIn("reasoning_effort", main_bodies[2])
                self.assertIn("trying one relief turn with v-flash", r.raw)
            finally:
                gw.close()

        # Without v-flash available, ContextOverflow stops cleanly after slim retry.
        with mock.patch.dict(os.environ, {"VNPTAI_MODELS": "mock/v-pro"}):
            a2, _ = self.make_default_agent("ovf_nof")
            a2.read_model, a2.read_fallback = "v-pro", ""
            gw2 = Gateway([error(400, "maximum context length exceeded")])
            try:
                r2 = self.run_agent(a2, gw2, Box())
                self.assertIsNone(r2.err)
                self.assertEqual(r2.ctx.metadata["outcome"], "context_overflow")
                self.assertEqual(len(gw2.bodies), 2)
            finally:
                gw2.close()

        # When v-flash relief turn also overflows, stop cleanly at context_overflow.
        with mock.patch.dict(os.environ, {"VNPTAI_MODELS": "mock/v-flash,mock/v-pro"}):
            a3, _ = self.make_default_agent("ovf_both")
            gw3 = Gateway([error(400, "maximum context length exceeded")])
            try:
                r3 = self.run_agent(a3, gw3, Box())
                self.assertIsNone(r3.err)
                self.assertEqual(r3.ctx.metadata["outcome"], "context_overflow")
                self.assertEqual([b["model"] for b in gw3.bodies], ["mock/v-pro", "mock/v-pro", "mock/v-flash"])
            finally:
                gw3.close()

    def test_outgoing_constants_images_gui_vs_nongui_and_soft_context(self):
        self.assertEqual(agent.OUT_CAP, 5500)
        self.assertEqual(agent.KEEP_STEPS, 3)
        self.assertEqual(agent.KEEP_IMAGES, 3)
        self.assertEqual(agent.KEEP_THOUGHTS, 2)
        self.assertEqual(agent.OLD_THOUGHT, 400)
        self.assertEqual(agent.SOFT_CONTEXT, 26_000)
        self.assertEqual(agent.GUI_SOFT_CONTEXT, 34_000)

        def make_run(gui_mode):
            run = agent.Run.__new__(agent.Run)
            run.gui = gui_mode
            run.step = 6
            msgs = [{"role": "system", "content": "sys"}, {"role": "user", "content": "task"}]
            for s in range(1, 6):
                msgs.append({
                    "role": "tool",
                    "tool_call_id": f"c{s}",
                    "_step": s,
                    "_file": f"/tmp/w/o{s}.txt",
                    "content": [{"type": "text", "text": f"shot {s}"}, {"type": "image_url", "image_url": {"url": "data:image/png;base64,QUJD"}}],
                })
            run.messages = msgs
            return run

        def count_imgs(out_msgs):
            return sum(
                1 for m in out_msgs if isinstance(m.get("content"), list)
                for p in m["content"] if p.get("type") == "image_url"
            )

        self.assertEqual(count_imgs(make_run("http").outgoing()), 3)
        self.assertEqual(count_imgs(make_run("x11").outgoing()), 3)
        self.assertEqual(count_imgs(make_run("").outgoing()), 1)

        # Non-GUI: KEEP_THOUGHTS=2, OLD_THOUGHT=400, old tool output shortened to 450 chars.
        ng = make_run("")
        ng.messages = [
            {"role": "system", "content": "sys"},
            {"role": "user", "content": "task"},
            {"role": "assistant", "content": "", "reasoning_content": "R" * 1500, "_step": 4},
            {"role": "tool", "tool_call_id": "t4", "content": "A" * 1200, "_step": 4, "_file": "/tmp/w/o4.txt"},
            {"role": "assistant", "content": "", "reasoning_content": "S" * 1500, "_step": 5},
            {"role": "assistant", "content": "", "reasoning_content": "T" * 1500, "_step": 6},
            {"role": "tool", "tool_call_id": "t6", "content": "B" * 1200, "_step": 6, "_file": "/tmp/w/o6.txt"},
        ]
        ng_out = ng.outgoing()
        self.assertIn("...[older output shortened; full text in /tmp/w/o4.txt]", ng_out[3]["content"])
        self.assertTrue(ng_out[3]["content"].startswith("A" * 450 + "\n"))
        self.assertEqual(ng_out[6]["content"], "B" * 1200)
        self.assertLessEqual(len(ng_out[2]["reasoning_content"]), agent.OLD_THOUGHT + 10)
        self.assertEqual(ng_out[4]["reasoning_content"], "S" * 1500)
        self.assertEqual(ng_out[5]["reasoning_content"], "T" * 1500)

        # GUI: KEEP_THOUGHTS=4, OLD_THOUGHT=1100, KEEP_IMAGES=3, soft_ctx=34_000 (keeps Tier 1 between 26K and 34K).
        gu = make_run("x11")
        gu.messages = [
            {"role": "system", "content": "sys"},
            {"role": "user", "content": "U" * 68_000},  # ~24.3K tokens so Tier 1 stays in (26K, 34K)
        ]
        for s in range(2, 7):
            gu.messages.append({"role": "assistant", "content": "", "reasoning_content": chr(64 + s) * 2000, "_step": s})
            gu.messages.append({
                "role": "tool", "tool_call_id": f"g{s}", "_step": s, "_file": f"/tmp/w/g{s}.txt",
                "content": [{"type": "text", "text": f"p{s}"}, {"type": "image_url", "image_url": {"url": "data:image/png;base64,QUJD"}}],
            })
        gu_est = llm.estimate_tokens(gu.outgoing())
        self.assertGreater(gu_est, agent.SOFT_CONTEXT)
        self.assertLess(gu_est, agent.GUI_SOFT_CONTEXT)
        gu_out = gu.outgoing()
        self.assertEqual(count_imgs(gu_out), 3)
        rc_by_idx = {i: len(m.get("reasoning_content") or "") for i, m in enumerate(gu_out) if m.get("role") == "assistant"}
        # _step 2 (7-2=5 > 4) shortened to OLD_THOUGHT=1100; _step 3,4,5,6 kept full (2000).
        self.assertGreater(rc_by_idx[2], 500)
        self.assertLessEqual(rc_by_idx[2], 1110)
        self.assertEqual([rc_by_idx[4], rc_by_idx[6], rc_by_idx[8], rc_by_idx[10]], [2000, 2000, 2000, 2000])

        # Stored reasoning_content in Run.main is capped at 5,000 (Non-GUI) and SOFT_CONTEXT < 26,000.
        big = "x" * 5400
        r = self.run_one(
            [reply("", [("bash", {"command": f"echo {i}"})], reasoning="Z" * 9000) for i in range(18)] + [reply("", [FINISH])],
            Box(bash=lambda s: (big, 0)),
        )
        self.assertIsNone(r.err)
        main_bodies = [b for b in self.gw.bodies if b.get("tools")]
        last_msgs = main_bodies[-1]["messages"]
        self.assertLess(llm.estimate_tokens(last_msgs), 26_000)
        newest_rc = max(len(m.get("reasoning_content") or "") for m in last_msgs if m.get("role") == "assistant")
        self.assertLessEqual(newest_rc, 5000)

        # Stored reasoning_content on GUI runs keeps up to 8,000 chars.
        r_gui = self.run_one(
            [reply("", [("bash", {"command": "echo 1"})], reasoning="G" * 9000), reply("", [FINISH])],
            Box(card={"card": "x", "scans": [], "gui": "x11", "site": ""}),
            name="gui_rc",
        )
        self.assertIsNone(r_gui.err)
        gui_main = [b for b in self.gw.bodies if b.get("tools")][-1]["messages"]
        gui_rc = max(len(m.get("reasoning_content") or "") for m in gui_main if m.get("role") == "assistant")
        self.assertEqual(gui_rc, 8000)

    def test_prompts_v32_rules(self):
        self.assertIn("Save large data or detailed logs to files in /tmp/w/", prompts.SYSTEM)
        self.assertIn("concise summaries or counts", prompts.SYSTEM)
        self.assertIn("Always use `from web import *`", prompts.WEB)
        self.assertIn("instead of writing raw `curl` or `urllib`", prompts.WEB)
        self.assertIn("not only internal reasoning", prompts.GUI)
        self.assertIn("as you turn pages", prompts.GUI)


class GuardV32Test(unittest.TestCase):
    def test_python_data_tokens_ps_nc_curl_not_falsely_blocked(self):
        for cmd in (
            "python3 -c \"row = {'ps': 1, 'nc': 2, 'curl': 3}; print(row.get('ps'), row.get('nc'), row.get('curl'))\"",
            "python3 -c \"items = ['ps', 'ok']; codes = ['NC', 'nc', 'ps']; x = ('ps', 'x'); status = 'curl'; print(items, codes, x, status)\"",
            "python3 - <<'EOF'\nimport os, json\nrow = {'ps': 10}\nval = row.get('ps')\nitems = ['ps', 'ok']\ncodes = ['NC', 'nc', 'ps']\nx = ('ps', 'x')\nprint(json.dumps({'val': val, 'items': items, 'codes': codes, 'x': list(x)}))\nEOF",
            "cat <<'EOF' > /tmp/w/calc.py\nimport json\nrow = {}\na = row.get('ps')\nb = ['NC', 'nc', 'ps']\nc = ('ps', 'x')\nd = 'curl'\nEOF",
        ):
            with self.subTest(cmd):
                self.assertEqual(guard.gui_bypass(cmd, allow_net=False), "", cmd)

    def test_python_external_process_and_x11_still_blocked(self):
        for cmd in (
            "python3 -c \"import subprocess; subprocess.run(['ps', 'aux'])\"",
            "python3 -c \"import subprocess; subprocess.Popen(['curl', '-s', 'http://erp.local'])\"",
            "python3 -c \"import subprocess; subprocess.run(['nc', '-zv', 'erp.local', '8080'])\"",
            "python3 -c \"import os; os.system('ps aux')\"",
            "python3 -c \"cmds = ['xdotool', 'click', '1']\"",
            "cat <<'EOF' > /tmp/w/run.py\nfrom subprocess import Popen\nPopen(['curl', '-s', 'http://erp.local'])\nEOF",
            "python3 -c \"import shutil; shutil.which('ps')\"",
        ):
            with self.subTest(cmd):
                msg = guard.gui_bypass(cmd, allow_net=False)
                self.assertTrue(msg.startswith("[not run:"), (cmd, msg))


if __name__ == "__main__":
    unittest.main()
