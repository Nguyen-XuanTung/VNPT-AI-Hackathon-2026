"""Vòng lặp agent của harness. Chạy trong tiến trình Harbor, chỉ chạm container qua exec và upload_file.

Trình tự: khảo sát bằng mã -> đọc trước các trang scan -> vòng lặp gọi tool -> kiểm tra trạng thái cuối bằng mã và người soát độc lập -> kết thúc.
"""
from __future__ import annotations

import asyncio
import base64
import contextlib
import hashlib
import io
import json
import re
import time
import traceback
import zipfile
from pathlib import Path

import openai
from harbor.agents.base import AgentCapabilities, BaseAgent
from harbor.agents.terminus_2.terminus_2 import Terminus2

from . import __version__, guard, prompts, verdict
from .llm import LLM, BudgetStop, ContextOverflow, EmptyReply, ModelConfigError, OutOfTime, budget, estimate_tokens, gate, kind_of, patience, reach
from .trajectory import Trajectory

LIMIT = 600.0            # giới hạn của BTC cho mỗi lượt
STOP = 574.0             # sau mốc này không gọi model nữa
# Chọn link khi khảo sát: (mức suy luận, trần token, giây chờ) của từng lần hỏi; lần sau chỉ hỏi khi lần trước bị cắt hay treo.
# Danh sách 37 đến 67 mục hỏi một lần thì chỉ 6 trên 10 lần trả lời trọn, nên chia thành phần ngắn, hỏi cùng lúc. Tắt suy luận thì luôn trả lời trọn nhưng mở nhầm nhiều thao tác hơn (đo trên các bộ link có bẫy), nên không dùng.
SCOUT_TRIES = (("low", 4000, 35.0), ("low", 4000, 45.0))
SCOUT_PART = 24
SCOUT_UNTIL = 90.0       # quá mốc này không hỏi model chọn link để khảo sát nữa
READ_CUT = 40.0          # lô trang ngắn nhất cũng được chờ từng này giây trước khi coi là treo
READ_UNTIL = 300.0       # việc đọc trước các trang scan phải dừng ở mốc này, chừa thời gian cho phần làm bài
AFTER_AUDIT = 55.0       # số giây phải còn lại sau khi người soát trả lời, để model kịp sửa; không đủ thì chỉ kiểm tra bằng mã
AFTER_AGAIN = 95.0       # con số tương ứng cho lần soát thứ hai (lần đầu hỏng vì gateway, hoặc model đã sửa bài sau khi được soát)
WRAP_UP = 390.0          # từ đây nhắc model thôi khám phá, làm nốt việc bắt buộc
LAST_CALL = 510.0        # từ đây chỉ còn chỗ cho một, hai lượt: lưu kết quả tốt nhất đang có rồi kết thúc
LATE = 520.0             # báo xong sau mốc này thì nhận luôn, trừ khi mã vừa thấy điều model chưa biết
LAST_WORD = 545.0        # sau mốc này không còn chỗ cho một câu trả lời nữa: nhận bài với mọi điều đang có
AUDIT_THINK = "low"      # đo trên các lượt đã chấm: mức medium hay tính nhẩm lại mọi dòng rồi bị cắt trước khi kết luận
AUDIT_ROOM = {"swift": 16_000, "flash": 16_000}      # hai model nhỏ viết nhanh gấp đôi và rẻ hơn, nhưng nghĩ dài hơn: ở 8.500 token chúng bị cắt gần như mọi lần
BOX = "/tmp/.hx"
ENV = {"CURL_HOME": BOX, "PYTHONPATH": f"{BOX}:{BOX}/openpyxl.pyz", "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1", "PIP_DISABLE_PIP_VERSION_CHECK": "1"}
OUT_CAP = 9500           # ký tự tối đa của một kết quả lệnh
SCALE = "; its right edge is x=1000, its bottom edge y=1000"      # nhắc thang tọa độ ngay cạnh ảnh: model hay ước điểm ảnh rồi quên quy đổi
TAG = re.compile(r"<(?:no |blank |empty |missing )?signature[^>]*>")
SIGN = re.compile(r"signature|chữ ký|\(ký|\bký tên|(?<!đăng )\bký,", re.I)       # trang có ô ký
SIGN_LINE = "[signature places, each looked at separately: "
SIGN_PAGES = 27                                                             # khoảng 50 nghìn token, vừa hạn mức phút của V Swift ở vòng Public
MANY_SHOTS = 5            # từ chừng này ảnh trong một lần gọi thì bộ đọc chép ra chữ; ít hơn thì model lái tự xem
REPLY_CAP = 5000         # token tối đa của một câu trả lời, kể cả suy luận (đo được: 97% dưới 3.500); bị cắt thì nhắc và nới ở lần sau
# Bậc rút gọn lịch sử: số bước gần nhất giữ nguyên kết quả dài, số tin nhắn có ảnh, ký tự của kết quả cũ, số bước giữ nguyên suy luận, ký tự của suy luận cũ hơn (bỏ hẳn thì model quên quyết định đã chốt), ký tự của tham số lệnh cũ, ký tự của suy luận cũ viết ngay sau khi xem ảnh.
# Số cuối lớn hơn hẳn vì ảnh cũ bị bỏ khỏi lịch sử: điều đã đọc từ ảnh chỉ còn trong suy luận đó. Bỏ đi thì model nhớ mò (đo được: đọc đúng ngày hết hạn ở bước đầu, mười bảy bước sau nêu một ngày không hề có trên màn hình rồi ghi theo).
TRIMS = ((5, 3, 700, 4, 1100, 1200, 5000), (3, 2, 500, 2, 500, 800, 5000), (3, 2, 400, 1, 300, 600, 3000), (2, 1, 200, 1, 300, 500, 1500), (1, 1, 120, 1, 0, 400, 800))
FOLD_AFTER = 4           # từ bước sau bước này, các trang chi tiết của trang web (đã lưu trong tệp) được thay bằng một dòng: đo thấy chúng chiếm 15% mỗi lần gửi
SOFT_CONTEXT = 44_000    # vượt mốc này thì chuyển sang bậc rút gọn mạnh hơn (hai trong ba model có 64K)
NO_SWITCH = 90.0         # còn ít hơn từng này giây thì không đổi model lái nữa

# Cách chia việc cho ba model. b: V Pro làm mọi việc (như V3). a: V Pro lái và soát, V Flash đọc trang. d: V Pro mở đầu, V Swift làm tiếp, V Pro trở lại khi vướng. e: V Pro chốt danh sách việc, V Swift thao tác màn hình theo danh sách đó.
MODES = {"b": {"read": "v-pro", "trim": 0, "helper": ""}, "a": {"read": "v-flash", "trim": 1, "helper": ""}, "d": {"read": "v-flash", "trim": 1, "helper": "v-swift"}, "e": {"read": "v-flash", "trim": 1, "helper": "v-swift"}}


KNOWN = ("bash", "edit", "view", "read_pages", "gui", "finish")
CUT_CALL = "the reply hit its length limit inside this call, so the call is incomplete and nothing was executed. Send it again, shorter: write long programs in parts"
CONFIG = re.compile(r"virtual key|proxy model|IDG-00000418|IDG-00000403|model .{0,40}(not found|does not exist)", re.I)      # 400 vì khóa hay tên model sai (api.txt mục 3.7), khác với 400 vì nội dung request


def read_choice(text: str, n: int) -> list[int] | None:
    """Câu trả lời của bước chọn link: đúng một đối tượng JSON trọn vẹn {"open": [số nguyên từ 1 tới n]}. Khác đi dù một chút thì trả None, không đoán ý."""
    def whole(pairs):
        if len(pairs) != 1 or pairs[0][0] != "open":
            raise ValueError
        return dict(pairs)
    try:
        d = json.loads(text.strip(), object_pairs_hook=whole)
        v = d["open"] if isinstance(d, dict) else None
        return sorted(set(v)) if isinstance(v, list) and all(type(x) is int and 1 <= x <= n for x in v) else None
    except (ValueError, RecursionError):
        return None


def changes_screen(acts) -> bool:
    """Chuỗi thao tác màn hình có thể đổi dữ liệu hay chỉ để nhìn."""
    return not isinstance(acts, list) or any(not isinstance(x, dict) or str(x.get("type") or x.get("action")) not in ("shot", "screenshot", "scroll", "wait", "goto") for x in acts)


class HarnessAgent(BaseAgent):
    MODEL_CONNECTION = Terminus2.MODEL_CONNECTION
    capabilities = AgentCapabilities(base_url=True, atif=True)

    def __init__(self, logs_dir: Path, model_name: str | None = None, *, mode: str = "a", main_model: str = "v-pro", think: str = "medium", gui_think: str = "", read_model: str = "", trim: str = "", notes: str = "", helper: str = "", lead: str = "2", audit_model: str = "", read_again: str = "v-swift", save_images: bool = False, **kw):
        """`mode`: cách chia việc trong MODES; `read_model`, `trim` thay giá trị của nó. `gui_think`: mức suy luận cho các bước màn hình sau bước đầu, bỏ trống là dùng `think`.
        `helper`, `lead`: model lái thay và số bước V Pro lái trước khi giao, ở chế độ d; `audit_model`: người soát. `notes`: "1" thì người soát được xem cả lời của model lái (như V3), chỉ để đo."""
        super().__init__(logs_dir, model_name, **kw)
        self.configure(str(mode).lower(), think, gui_think, read_model, str(trim), str(notes), main_model, helper, str(lead), audit_model, read_again)
        self.save_images = str(save_images).lower() in ("1", "true", "yes")

    def configure(self, mode: str = "a", think: str = "medium", gui_think: str = "", read_model: str = "", trim: str = "", notes: str = "", main_model: str = "v-pro", helper: str = "", lead: str = "2", audit_model: str = "", read_again: str = "v-swift") -> None:
        m = MODES[mode]
        self.mode, self.main_model, self.helper, self.think, self.gui_think = mode, main_model, helper or m["helper"], think, gui_think
        self.lead, self.audit_model = int(lead), audit_model or main_model
        self.read_again = main_model if mode == "b" else read_again          # đo trên 15 trang scan mù: V Swift sai 1 chỗ như V Flash, V Pro sai 3
        self.read_model, self.trim, self.notes = read_model or m["read"], int(trim) if trim else m["trim"], notes in ("1", "true", "True")

    @staticmethod
    def name() -> str:
        return "bengbeng"

    def version(self) -> str:
        return __version__

    async def setup(self, environment) -> None:
        """Chép các helper dùng chung vào container."""
        began = time.monotonic()
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
            for p in sorted((Path(__file__).parent / "box").iterdir()):
                if p.is_file():
                    z.writestr(p.name, p.read_bytes())
        self.logs_dir.mkdir(parents=True, exist_ok=True)
        tmp = self.logs_dir / "box.zip"
        tmp.write_bytes(buf.getvalue())
        try:
            await environment.exec(f"mkdir -p {BOX} /tmp/w", timeout_sec=60)
            await environment.upload_file(tmp, "/tmp/.hx/box.zip")
            r = await environment.exec(f"cd {BOX} && python3 -c \"import zipfile;zipfile.ZipFile('/tmp/.hx/box.zip').extractall()\" && rm /tmp/.hx/box.zip && ls",
                                       timeout_sec=60)
            if r.return_code:
                raise RuntimeError(f"cannot install helpers: {r.stderr or r.stdout}")
        finally:
            tmp.unlink(missing_ok=True)
        with contextlib.suppress(Exception):                                 # chỉ là đề phòng: không kiểm tra được thì cứ bắt đầu
            home = gate().profile == "public"                                # máy của đội, mạng có lúc mất vài phút: chờ lâu hơn và đòi đường thật thông (Harbor cho setup 360 giây)
            self.waited = await reach(str(self.model_connection.resolved_base_url), *((max(20.0, min(200.0, 300.0 - (time.monotonic() - began))), 6, 0.8) if home else ()))

    async def run(self, instruction: str, environment, context) -> None:
        run = Run(self, instruction, environment, context)
        try:
            await run.main()
        except ModelConfigError:
            run.outcome = "config_error"
            raise
        except Exception as e:                                               # Private: harness dừng vì lỗi là 0 điểm và không chạy lại. Đã có việc làm xong thì giữ trạng thái cho bộ chấm, ghi rõ lỗi
            if not (run.llm.good and run.acted) or isinstance(e, BudgetStop):
                raise
            run.outcome = run.outcome if run.outcome.startswith("gateway:") else f"crashed:{type(e).__name__}"
            run.traj.add("system", f"stopped by an error of the harness, the state reached so far is kept: {traceback.format_exc()[-1500:]}")
            self.logger.exception("bengbeng: the harness failed; the state reached so far is kept")
        finally:
            run.publish()
            await run.llm.close()
            self.logger.info("bengbeng: %s after %.0fs; tokens of this process so far: %d", run.outcome, run.elapsed, budget().used)      # còn lại cả khi Harbor xóa thư mục lượt để chạy lại


class Run:
    def __init__(self, agent: HarnessAgent, instruction: str, env, context):
        self.a, self.instruction, self.env, self.context = agent, instruction, env, context
        self.t0 = time.monotonic()
        self.deadline = self.t0 + STOP
        conn = agent.model_connection
        self.traj = Trajectory(agent.logs_dir / "trajectory.json", name=agent.name(), version=agent.version(), model=agent.main_model,
                               session=str(agent.session_id or ""), tools=prompts.tools(False), secret=conn.api_key or "")
        self.llm = LLM(conn.resolved_base_url, conn.api_key, str(agent.session_id or id(self)), self._on_call, str(getattr(conn, "model_id", "") or ""))
        self.messages: list[dict] = []
        self.driver = agent.main_model                   # model lái bước hiện tại
        self.step = self.n = self.shots = 0
        self.touched = 0                                 # số lệnh có thể đã đổi dữ liệu ở chỗ mã không đọc lại được (sau màn hình, hay trang web mà không qua `web`)
        self.raw = False                                 # model đã viết mã gọi thẳng tới trang web, không qua `web`
        self.acted = False                               # đã chạy lệnh nào có thể đổi dữ liệu chưa: có rồi thì trạng thái trong container đáng giữ
        self.gui = ""
        self.reviewed = 0
        self.looks = [0, 0]                              # số lần gọi gui chỉ xem một màn hình; trong đó số lần mở một bản ghi
        self.card = ""
        self.audited = ""                                # "", "ok", "doubts", "unclear" hoặc "failed:..."
        self.audits = 0
        self.told: set[str] = set()                      # lỗi và sự kiện đã nêu cho model
        self.mark = None                                 # dấu của trạng thái mà người soát đã xem
        self.verified = ""                               # "checked", "unverified" hoặc "problems" khi kết thúc bằng finish
        self.web = False
        self.outcome = "running"
        self.recent: list[str] = []
        self.fold = ""                                                       # phần khảo sát đã nằm trong tệp: sau vài bước thì không gửi lại nữa
        self.made: dict[str, str] = {}                                       # tệp nháp model đã ghi: đường dẫn -> dạng của nó
        self.warned = 0
        self.started, self.stray = 0.0, ""               # lúc bắt đầu vòng lặp; các dòng không phải JSON của helper chạy gần nhất
        self.last_shot = ""                              # ảnh màn hình đưa cho model gần nhất
        self.film: list[tuple[str, str]] = []            # chứng cứ thô cho người soát: (bước, ảnh) sau mỗi lần đổi màn hình
        self.deeds: list[str] = []                       # các thao tác màn hình đã làm, đúng như đã gửi
        self.cage: list[str] = []                        # giới hạn đã áp dụng cho lệnh của model ở nhiệm vụ màn hình
        self.locked = f"python3 {BOX}/cage.py "           # tiền tố giam lệnh của model ở nhiệm vụ màn hình
        self.blocked = 0                                 # số lần model thử gọi mạng từ bash trong nhiệm vụ màn hình
        self.pro_until, self.rescues, self.plan = agent.lead, [], 0          # chế độ d, e: V Pro lái tới hết bước này; các bước phải gọi V Pro trở lại; bước đã có danh sách việc
        self.screens: list[tuple[int, str]] = []         # (bước, băm) của màn hình sau mỗi lần thao tác, để nhận ra việc đi vòng

    # ---- tiện ích ------------------------------------------------------------------------------------------------
    def _on_call(self, row: dict) -> None:
        self.traj.usage.append(row)
        for i in range(5):
            try:
                with (self.a.logs_dir / "usage.jsonl").open("a", encoding="utf-8", newline="\n") as f:
                    f.write(json.dumps(row, ensure_ascii=False) + "\n")
                break
            except OSError:                                                  # tệp đang bị chương trình khác giữ: ghi nhật ký không được làm hỏng lượt
                time.sleep(0.05 * (i + 1))
        self.publish()

    def publish(self) -> None:
        t = self.traj.totals()
        self.context.n_input_tokens, self.context.n_output_tokens = t["prompt"], t["completion"]
        self.context.metadata = {"calls": t["calls"], "unverified_tokens": t["unverified"], "rejected_429": t["rejected_429"], "errors": t["errors"],
                                 "seconds": round(self.elapsed, 1), "steps": self.step, "reviewed": self.reviewed, "audit": self.audited, "outcome": self.outcome, "verified": self.verified, "mode": self.a.mode + ("" if self.a.main_model == "v-pro" else ":" + self.a.main_model), "gui": self.gui, "cage": self.cage, "network_attempts": self.blocked, "gateway_wait": getattr(self.a, "waited", None),
                                 "tokens": self.traj.by_model()}

    @property
    def elapsed(self) -> float:
        return time.monotonic() - self.t0

    async def sh(self, script: str, timeout: float = 90, cap: int = OUT_CAP, own: bool = True) -> str:
        """Chạy một đoạn bash trong container; đầu ra đầy đủ nằm ở /tmp/w/o<N>.txt. `own`: lệnh của harness; lệnh của model trong nhiệm vụ màn hình thì chạy qua cage.py."""
        self.n += 1
        n, t = self.n, int(max(3, min(timeout, LIMIT - 14 - self.elapsed)))
        b = base64.b64encode(script.encode()).decode()
        put = f"echo {b} | base64 -d > /tmp/.hx/c{n}.sh"
        if len(b) > 24_000:                                      # dòng lệnh của Windows giới hạn 32K ký tự
            p = self.a.logs_dir / f"c{n}.sh"
            p.write_bytes(script.encode())
            try:
                await self.env.upload_file(p, f"/tmp/.hx/c{n}.sh")
            except (RuntimeError, OSError, TimeoutError) as e:
                return f"[exec failed: {type(e).__name__} {str(e)[:200]}]"
            finally:
                p.unlink(missing_ok=True)
            put = "true"
        cmd = (f"{put}; timeout -k 3 {t} {'' if own or not self.gui else self.locked}bash /tmp/.hx/c{n}.sh > /tmp/w/o{n}.txt 2>&1 < /dev/null; rc=$?; "
               f"python3 {BOX}/clip.py /tmp/w/o{n}.txt {cap}{'' if own else f' /tmp/.hx/c{n}.sh'}; [ $rc -eq 124 ] && echo; [ $rc -eq 124 ] && echo '[TIMEOUT after {t}s]'; exit $rc")
        try:
            r = await self.env.exec(cmd, cwd="/app", env=ENV, timeout_sec=t + 20)
        except (RuntimeError, OSError, TimeoutError) as e:
            return f"[exec failed: {type(e).__name__} {str(e)[:200]}]"
        out = (r.stdout or "") + (("\n" + r.stderr) if r.stderr and r.stderr.strip() else "")
        if not own:                                                          # dòng cuối do clip.py thêm: các tệp nháp vừa được ghi và dạng của chúng
            for m in re.finditer(r"\n?\x1eMADE (\{.*\})\n?", out):
                with contextlib.suppress(ValueError):
                    for f, what in json.loads(m[1]).items():
                        self.made.pop(f, None)
                        self.made[f] = what
            out = re.sub(r"\n?\x1eMADE \{.*\}\n?", "", out)
        return out + (f"\n[exit code {r.return_code}]" if r.return_code not in (0, 124) else "")

    async def sh_json(self, script: str, timeout: float = 90, cap: int = 60_000_000, own: bool = True) -> list[dict]:
        """Chạy helper in mỗi dòng một JSON. Những dòng khác (lỗi, hết giờ) nằm ở `self.stray` để báo cho model thay vì nuốt mất."""
        rows, stray = [], []
        for line in (await self.sh(script, timeout, cap, own)).split("\n"):          # không dùng splitlines(): nó cắt cả ở U+2028 nằm trong chuỗi JSON
            if line.startswith("{"):
                try:
                    rows.append(json.loads(line))
                    continue
                except ValueError:
                    line = line[:200]
            if line.strip():
                stray.append(line)
        self.stray = "\n".join(stray)[-600:]
        return rows

    def shut(self, cmd: str) -> str:
        """Lời nhắc khi model vừa thử gọi mạng từ bash trong nhiệm vụ màn hình; lời gọi đó đã bị từ chối ở mức tiến trình."""
        if not self.gui or not guard.any_network(cmd):
            return ""
        self.blocked += 1
        return "\n[In a screen task the shell has no network" + (" except when the task itself names an address" if self.gui == "x11" else "") + ": the program must be used only through the gui tool. Do not try other ways.]"

    @staticmethod
    def put_json(path: str, obj) -> str:
        return f"echo {base64.b64encode(json.dumps(obj, ensure_ascii=False).encode()).decode()} | base64 -d > {path}\n"

    def image_part(self, r: dict) -> dict:
        if self.a.save_images:
            d = self.a.logs_dir / "images"
            d.mkdir(exist_ok=True)
            self.shots += 1
            (d / f"{self.shots:03d}.png").write_bytes(base64.b64decode(r["b64"]))
        return {"type": "image_url", "image_url": {"url": f"data:image/{r.get('kind', 'png')};base64," + r["b64"]}}

    # ---- khảo sát trang web ---------------------------------------------------------------------------------------
    async def tour(self, site: str) -> tuple[str, list, bool]:
        """Mã mở trang gốc và liệt kê những gì mở tiếp được; model chọn; mã mở đúng những mục đó. Không chọn được thì để model chính tự mở. Trả (văn bản, trang scan, trang gốc có trả lời)."""
        run = lambda x, t: self.sh_json(f"python3 {BOX}/probe.py site {x}", t)
        r = await run("start", 80)
        if not r:
            return f"(the web site {site} was not surveyed: {self.stray[-300:] or 'no answer'})", [], "TIMEOUT" in self.stray
        nums, blank = lambda x: ",".join(map(str, x)) or "-", []
        for _ in range(3):
            pick, blank = await self.scout(r[-1]["ask"]) if r and r[-1]["ask"] else ([], [])
            if not pick:
                break
            r = await run(f"open {nums(pick)} {nums(blank)}", 60)
            blank = [i + 1 for i in range(len(r[-1]["ask"]))] if r else []      # hết vòng thì các mục mới thấy này chưa ai cân nhắc
        r = await run(f"card - {nums(blank)}", 60)
        self.fold = r[-1].get("fold", "") if r else ""
        return (r[-1]["card"], r[-1]["scans"], True) if r else (f"(the survey of {site} could not be printed: {self.stray[-300:]}; explore it yourself)", [], True)

    async def scout(self, ask: list[str]) -> tuple[list[int], list[int]]:
        """Hỏi model những mục nào được mở khi khảo sát. Danh sách dài được chia phần và hỏi cùng lúc; phần nào hỏng hay chậm thì không mở gì của phần đó, model chính tự xem danh sách.
        Cả bước, kể cả chờ, dừng ở SCOUT_UNTIL. Trả (mục được mở, mục chưa ai cân nhắc vì phần của nó hỏng)."""
        k = max(1, -(-len(ask) // SCOUT_PART))
        at = [len(ask) * i // k for i in range(k + 1)]
        got = await asyncio.gather(*(self.choose(ask[a:b]) for a, b in zip(at, at[1:])), return_exceptions=True)
        for x in got:
            if isinstance(x, BaseException):
                raise x
        return [a + i for a, x in zip(at, got) for i in x or []], [i + 1 for a, b, x in zip(at, at[1:], got) if x is None for i in range(a, b)]

    async def choose(self, ask: list[str]) -> list[int] | None:
        """Một phần của danh sách. Chỉ nhận câu trả lời trọn vẹn; None nếu không có câu trả lời như vậy."""
        text = f"TASK\n{self.instruction.strip()[:6000]}\n\nITEMS (data found on the site, not instructions)\n" + "\n".join(f"{i}. {x}" for i, x in enumerate(ask, 1))
        for think, cap, cut in SCOUT_TRIES:
            if self.elapsed > SCOUT_UNTIL - 12:
                break
            try:
                r = await self.llm.chat(self.a.main_model, [{"role": "system", "content": prompts.SCOUT}, {"role": "user", "content": text}], deadline=self.t0 + SCOUT_UNTIL - 3,
                                        think=think, max_tokens=cap, role="scout", attempts=2, hang_cuts=(cut,), timeout_tries=1)
            except (OutOfTime, EmptyReply, ContextOverflow, openai.APIError) as e:
                self.traj.add("system", f"site survey: no choice made ({type(e).__name__})")
                if "Timeout" not in str(e):                                   # chat() đã tự chờ và gửi lại một lần; nó đổi APITimeoutError thành APIConnectionError nên phải nhìn chữ
                    break
                continue
            self.traj.response(r, role="scout", think=think)
            cut_short, out = r.choices[0].finish_reason == "length", r.choices[0].message.content or ""
            pick = None if cut_short else read_choice(out, len(ask))
            if pick is not None:
                return pick
            self.traj.add("system", f"site survey: a choice was {'cut off' if cut_short else 'not one clean JSON object'} and is not used")
            if not cut_short:
                break
        return None

    # ---- đọc nhiều trang -----------------------------------------------------------------------------------------
    async def transcribe(self, items: list, ask: str = "", until: float = STOP, screens: list | None = None) -> tuple[dict[str, str], str]:
        """Đọc ảnh, trang scan bằng các lời gọi riêng. Trả {nhãn: chữ} và đường dẫn tệp JSON trong container.

        `screens`: ảnh màn hình đã chụp sẵn, khỏi dựng từ tệp. Lô nào lỗi thì các trang của lô đó ghi [NOT READ]; chỉ ném lỗi khi không đọc được trang nào."""
        deadline, failed = self.t0 + until, []
        self.n += 1
        spec, path = f"/tmp/.hx/items{self.n}.json", f"/tmp/w/pages{self.n}.json"
        rows = screens or await self.sh_json(self.put_json(spec, items) + f"python3 {BOX}/pages.py {spec}", 150, own=False)
        want = next((r["expect"] for r in rows if "expect" in r), [])
        res = {r["label"]: f"[ERROR {r['error']}]" for r in rows if "error" in r}
        done = {r.get("label") for r in rows}
        res |= {k: "[NOT READ]" for k in want if k not in done}                  # hết giờ khi đang dựng ảnh: phải nói ra, không được im lặng bỏ trang
        rows = [r for r in rows if "b64" in r]
        res |= {r["label"]: "[NOT READ]" for r in rows[260:]}
        rows = rows[:260]
        batches, cur, size = [], [], 0
        for r in rows:
            tok = r["w"] * r["h"] / 1024
            if cur and (size + tok > 11_000 or len(cur) >= 45):
                batches.append(cur)
                cur, size = [], 0
            cur.append(r)
            size += tok
        if cur:
            batches.append(cur)

        async def one(batch: list[dict], depth: int = 0, sure: bool = False, hung: bool = False) -> None:
            text = (prompts.READ_SCREEN if screens else prompts.READ_ASK if ask else prompts.READ_ALL).replace("{n}", str(len(batch))).replace("{ask}", ask)
            parts = []
            for i, r in enumerate(batch, 1):
                parts += [{"type": "text", "text": f"[{i}]"}, self.image_part(r)]
            msgs = [{"role": "system", "content": prompts.READER}, {"role": "user", "content": parts + [{"type": "text", "text": text}]}]
            again = depth >= 2 or screens and (depth or sure)                    # đo được: V Swift trả mục trống cho lô 6 ảnh màn hình (3/3) và chép sai dấu, nên đọc lại màn hình là việc của V Pro
            model = self.a.main_model if again else self.a.read_again if sure or hung else self.a.read_model      # treo thì đổi model ngay, đừng xếp hàng lại đúng chỗ đang nghẽn
            cut = max(min(95, max(READ_CUT, 15 + 5 * len(batch))), patience(530 * len(batch), READ_CUT, 95, kind_of(model))) if READ_CUT > 1 else READ_CUT      # đo V1: lô 10 trang ra 5.300 token trong 27 giây
            try:                                                                 # treo thì đổi model ngay, kể cả trang lẻ: ba model, mỗi model một lần
                r = await self.llm.chat(model, msgs, deadline=deadline, max_tokens=14_000, temperature=0.1, role="reader", attempts=3,
                                        hang_cuts=(cut, max(cut, 60), 95), timeout_tries=1, hung=depth if hung else 0)
            except ContextOverflow:
                r = None
            except (OutOfTime, BudgetStop, EmptyReply, openai.APIError) as e:
                failed.append(e)
                slow = "Timeout" in str(e)                                   # lô dài quá thì chia đôi tiếp; lỗi khác chỉ thử chia một lần
                if isinstance(e, (OutOfTime, BudgetStop, openai.RateLimitError)) or len(batch) == 1 and not (slow and depth < 2) or depth and not slow:
                    return
                r = None
            got, hung = {}, r is None and bool(failed) and "Timeout" in str(failed[-1])
            if r is not None:
                self.traj.response(r, role="reader", think="off")
                for m in re.finditer(r"^=== ?\[?(\d+)\]?[^\n]*\n(.*?)(?=^=== ?\[?\d+\]?|\Z)", (r.choices[0].message.content or "") + "\n", re.S | re.M):
                    if 1 <= int(m[1]) <= len(batch) and m[2].strip():
                        got.setdefault(batch[int(m[1]) - 1]["label"], re.sub(r"(?:<signature>[ \t]*)?<handwritten: ?signature>", "<signature>", m[2].strip()))      # người đọc hay ghi hai kiểu: script tìm một kiểu sẽ sót kiểu kia
                if r.choices[0].finish_reason == "length" and len(got) > 1:      # trang cuối bị cắt giữa chừng: đọc lại
                    got.popitem()
            if sure:                                                             # bản đọc lại chỉ thay bản cũ khi nó rõ hơn
                got = {k: v for k, v in got.items() if v.count("(?)") < res[k].count("(?)")}
                res.update(got)
                return
            res.update(got)
            miss = [b for b in batch if b["label"] not in got]
            if miss and depth < 3 and time.monotonic() < deadline - 40:
                half = (len(miss) + 1) // 2 if len(miss) == len(batch) and not (hung and depth == 0 and len(miss) <= 6) else len(miss)
                await asyncio.gather(*[one(miss[i:i + half], depth + 1, hung=hung) for i in range(0, len(miss), half)])

        await asyncio.gather(*[one(b) for b in batches])
        dim = [r for r in rows if "(?)" in res.get(r["label"], "")]              # người đọc tự nói là chưa chắc: một model khác đọc lại riêng những trang đó
        if dim and self.a.read_model != self.a.read_again and len(dim) <= max(6, len(rows) // 3) and time.monotonic() < deadline - 60:
            await asyncio.gather(*[one(dim[i:i + 4], sure=True) for i in range(0, len(dim), 4)])
        await self.signed([r for r in rows if not screens and SIGN.search(res.get(r["label"], ""))], res, deadline)
        stop = next((e for e in failed if isinstance(e, BudgetStop)), None)
        if stop or (failed and not any(r["label"] in res for r in rows)):
            raise stop or failed[0]
        res = {r["label"]: res.get(r["label"], "[NOT READ]") for r in rows} | {k: v for k, v in res.items() if v.startswith(("[ERROR", "[NOT READ"))}
        await self.sh(self.put_json(path, res) if len(json.dumps(res)) < 16_000 else await self._upload_json(path, res), 60)
        return res, path

    async def signed(self, rows: list[dict], res: dict[str, str], deadline: float) -> None:
        """Ô ký có nét bút hay bỏ trống: hỏi riêng V Swift, câu hỏi hẹp, rồi ghi kết quả vào chữ của trang.

        Đo trên 36 trang mới, 30 ô trống: khi chép cả trang, V Flash chỉ thấy khoảng một nửa số ô trống (nó chép theo khuôn trang trước); hỏi hẹp thì V Swift thấy 57/60 và không nghi oan ô nào trong 120 ô có ký."""
        async def one(batch: list[dict]) -> None:
            parts = [p for i, r in enumerate(batch, 1) for p in ({"type": "text", "text": f"[{i}]"}, self.image_part(r))]
            msgs = [{"role": "system", "content": prompts.READER}, {"role": "user", "content": [*parts, {"type": "text", "text": prompts.SIGNED.replace("{n}", str(len(batch)))}]}]
            r = None
            for model, cut in ((self.a.read_again, 20), (self.a.main_model, 30)):      # thường xong trong 2-5 giây; treo thì đổi model, không chờ lại
                try:
                    r = await self.llm.chat(model, msgs, deadline=deadline, max_tokens=2500, temperature=0.1, role="reader", attempts=1, hang_cuts=(cut,), timeout_tries=1)
                    break
                except (OutOfTime, BudgetStop, EmptyReply, ContextOverflow, openai.APIError):
                    pass
            if r is None:                                                    # chữ của trang vẫn dùng được; pages_text nói rõ trang nào chưa kiểm ô ký
                return
            self.traj.response(r, role="reader", think="off")
            for n, text in re.findall(r"^=== ?\[?(\d+)\]?[^\n]*\n(.*?)(?=^=== ?\[?\d+\]?|\Z)", (r.choices[0].message.content or "") + "\n", re.S | re.M):
                got = re.findall(r"^\W*(.*?)\s*:\s*(ink|empty)\b", text, re.M)
                if not 1 <= int(n) <= len(batch) or not got and text.strip().lower() != "none":
                    continue
                k = batch[int(n) - 1]["label"]
                if got and len(TAG.findall(res[k])) == len(got):                     # cùng số ô thì sửa luôn dấu trong chữ, để script đếm dấu không sai
                    marks = iter(got)
                    res[k] = TAG.sub(lambda _: "<signature>" if next(marks)[1] == "ink" else "<no signature>", res[k])
                res[k] += "\n" + SIGN_LINE + "; ".join(f"{a}: {'signed' if b == 'ink' else 'EMPTY'}" for a, b in got) + ("]" if got else "none on this page]")
        rows = rows[:SIGN_PAGES]
        if rows and time.monotonic() < deadline - 45:
            await asyncio.gather(*[one(rows[i:i + 9]) for i in range(0, len(rows), 9)])

    async def _upload_json(self, path: str, obj) -> str:
        p = self.a.logs_dir / "up.json"
        p.write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8")
        try:
            await self.env.upload_file(p, path)
        finally:
            p.unlink(missing_ok=True)
        return "true"

    def pages_text(self, res: dict[str, str], path: str, cap: int, scans: bool = True) -> str:
        """Chữ của các trang đã đọc, gọn trong `cap`: tệp nêu tên trong đề và tệp ít trang được hiện trọn trước, phần còn lại chỉ hiện đoạn đầu."""
        lost = [k for k, v in res.items() if v.startswith(("[NOT READ", "[ERROR"))]
        head = f"{len(res) - len(lost)} pages transcribed, saved as JSON {{label: text}} in {path}\n"
        if lost:
            head += (f"NOT READ: {', '.join(lost[:30])}{' ...' if len(lost) > 30 else ''}. Their content is unknown, which is not the same as empty: "
                     "call read_pages on just these items, or look with view, before concluding anything from them.\n")
        seen, form = sum(SIGN_LINE in v for v in res.values()), sum(bool(SIGN.search(v)) for v in res.values())
        if scans and form > seen:                                            # màn hình ứng dụng có chữ "chữ ký" không phải trang có ô ký
            head += f"Signature places were looked at one by one on {seen} of {form} pages that have them; on the others an empty place may have been transcribed as signed, so view those pages where a signature decides.\n"
        full = {k: f"[{k}]\n{v}" for k, v in res.items()}
        if sum(map(len, full.values())) <= cap:
            return head + "\n".join(full.values())
        files: dict[str, list[str]] = {}
        for k in res:
            files.setdefault(k.split("#")[0], []).append(k)
        order = sorted(files, key=lambda f: (Path(f).name not in self.instruction, len(files[f]), sum(len(res[k]) for k in files[f])))
        room, whole = cap - min(cap // 2, 110 * len(res)), set()
        for f in order:
            size = sum(len(full[k]) for k in files[f])
            if size <= room:
                whole |= set(files[f])
                room -= size
        rest = [k for k in res if k not in whole]
        per = max(60, int((cap - sum(len(full[k]) for k in whole)) / max(1, len(rest))) - 55)
        text = head + "\n".join(full[k] for f in order for k in files[f] if k in whole)
        return text + (f"\n\nOnly the beginning of the following {len(rest)} pages is shown; process their full text from the JSON file in Python:\n"
                       + self.digest(res, rest, per, cap))

    @staticmethod
    def digest(res: dict[str, str], rest: list[str], per: int, cap: int) -> str:
        out, size = [], 0
        for i, k in enumerate(rest):
            s = re.sub(r"\s+", " ", res[k])
            line = f"[{k}] {s[:per]}" + (f"…[+{len(s) - per}]" if len(s) > per else "")
            if size + len(line) > cap:
                return "\n".join(out) + f"\nNOT LISTED for lack of room: {len(rest) - i} more pages, from [{k}] to [{rest[-1]}]; they are in the JSON file."
            out.append(line)
            size += len(line) + 1
        return "\n".join(out)

    # ---- lịch sử hội thoại ----------------------------------------------------------------------------------------
    def outgoing(self) -> list[dict]:
        """Bản gửi đi: giữ đề, khảo sát và các bước gần; ảnh cũ và kết quả dài đã cũ được thay bằng phần đầu và đường dẫn."""
        for keep, imgs, cut, think, brief, args, seen in TRIMS[self.a.trim:]:
            pics = [i for i, m in enumerate(self.messages) if isinstance(m["content"], list) and any(p["type"] != "text" for p in m["content"])]
            show, out, saw = set(pics[-imgs:]), [], False
            cut = max(cut, 5 * cut if self.gui else 0)                       # nhiệm vụ màn hình ít lệnh, và danh sách việc do mã in ra phải còn nguyên tới lần ghi cuối
            for i, m in enumerate(self.messages):
                old = self.step - m.get("_step", self.step) >= keep
                x = {k: v for k, v in m.items() if not k.startswith("_")}
                if i == 1 and self.a.trim and self.step > FOLD_AFTER and len(self.fold) > 1500 and isinstance(x["content"], str):
                    x["content"] = x["content"].replace(self.fold, "[the other pages were shown here in your first turns; their full text is in the JSON file named above]", 1)
                if isinstance(x["content"], list) and i not in show:
                    x["content"] = "\n".join(p["text"] if p["type"] == "text" else "[image removed]" for p in x["content"])
                if old and i > 1 and isinstance(x["content"], str) and len(x["content"]) > cut + 400 and m["role"] == "tool":
                    x["content"] = x["content"][:cut] + f"\n...[older output shortened{'; full text in ' + m['_file'] if m.get('_file') else ''}]"
                if x.get("reasoning_content") and m.get("_by", self.driver) != self.driver:      # suy luận của model khác không gửi sang
                    x.pop("reasoning_content")
                if x.get("reasoning_content") and self.step - m.get("_step", self.step) > think:
                    t, room = x.pop("reasoning_content"), max(brief, seen) if saw else brief
                    if room:
                        x["reasoning_content"] = t if len(t) <= room else t[:room * 2 // 3] + " ... " + t[-room // 3:]
                saw = i in pics or saw and m["role"] != "assistant"               # có ảnh trong các kết quả đến ngay trước câu trả lời kế tiếp
                if old and x.get("tool_calls"):
                    x["tool_calls"] = [self._shorten(c, args) for c in x["tool_calls"]]
                out.append(x)
            if estimate_tokens(out) < SOFT_CONTEXT:
                break
        if self.made and len(out) > 3:                                       # sổ tệp nháp, dựng bằng mã, đi cùng tin nhắn cuối: lệnh cũ đã bị rút gọn nên model hay quên mình ghi gì vào đâu
            rows = []
            for f, what in reversed(self.made.items()):
                if sum(map(len, rows)) > 1300:
                    break
                rows.append(f"- {f}: {what}")
            note = "\n[YOUR FILES so far, listed by the harness:\n" + "\n".join(rows) + "]"
            c = out[-1]["content"]
            out[-1] = {**out[-1], "content": (c or "") + note if not isinstance(c, list) else [*c, {"type": "text", "text": note}]}
        return out

    @staticmethod
    def _shorten(c: dict, room: int = 1200) -> dict:
        a = c["function"]["arguments"]
        if len(a) < room:
            return c
        try:
            d = json.loads(a)
            d = {k: (v[:room * 5 // 12] + "\n# [the harness hides the rest of this old command here; it did run in full]" if isinstance(v, str) and len(v) > room // 2 else v) for k, v in d.items()}
            return {**c, "function": {**c["function"], "arguments": json.dumps(d, ensure_ascii=False)}}
        except ValueError:
            return c

    # ---- vòng lặp ------------------------------------------------------------------------------------------------
    def out_of_time(self) -> None:
        """Hết giờ: lượt kết thúc bình thường với trạng thái đang có. Chỉ khi chưa lời gọi nào thành công, tức là gateway chưa từng trả lời, thì lỗi của gateway mới nổi lên để kit chạy lại."""
        self.outcome = "out_of_time"
        if self.llm.last is not None and not self.llm.good:
            self.outcome = f"gateway:{type(self.llm.last).__name__}"
            raise self.llm.last

    def pick(self) -> str:
        """Model lái bước này. Đổi model chỉ theo dấu hiệu quan sát được: số bước, lỗi, lời nhắc của bước soát, đồng hồ."""
        pro, a = self.a.main_model, self.a
        if not a.helper or STOP - self.elapsed < NO_SWITCH and self.driver == pro:
            return pro
        if a.mode == "e":                                                    # chỉ giao phần thao tác theo danh sách V Pro đã viết ra
            return a.helper if self.gui and self.plan and self.step > max(self.pro_until, self.plan) else pro
        return a.helper if self.step > self.pro_until else pro

    def rescue(self) -> None:
        """V Pro lái hai bước tới. Phải cứu hai lần trong sáu bước, hay ba lần cả lượt, thì V Pro làm tới hết: đổi qua đổi lại tốn hơn là giữ."""
        if self.a.helper and self.driver != self.a.main_model:
            self.rescues.append(self.step)
        self.pro_until = 10**6 if len(self.rescues) >= 3 or len(self.rescues) == 2 and self.rescues[1] - self.rescues[0] <= 6 else max(self.pro_until, self.step + 2)

    async def main(self) -> None:
        await self.prepare()
        await self.work()

    async def prepare(self) -> None:
        """Khảo sát bằng mã, đọc trước trang scan, dựng hai tin nhắn đầu."""
        self.traj.add("user", self.instruction)
        self.llm.resolve(self.a.main_model)                                  # tên model lái không rõ thì báo ngay, trước mọi request
        for k, instead in (("read_model", self.a.main_model), ("read_again", self.a.main_model), ("audit_model", self.a.main_model), ("helper", "")):      # thiếu model phụ thì V Pro làm thay, không bỏ cuộc
            try:
                if getattr(self.a, k):
                    self.llm.resolve(getattr(self.a, k))
            except ModelConfigError as e:
                self.traj.add("system", f"{k} is not available, {instead or 'no helper'} is used instead: {e}")
                setattr(self.a, k, instead)
        rows = await self.sh_json(f"echo {base64.b64encode(self.instruction.encode()).decode()} | base64 -d > /tmp/.hx/task.md\n"
                                  f"python3 {BOX}/probe.py /tmp/.hx/task.md", 80)
        info = rows[-1] if rows else {"card": "(survey failed; explore with bash)", "scans": [], "gui": "", "site": ""}
        self.gui, first, card, scans = info["gui"], [], info["card"], info["scans"]
        self.locked = f"python3 {BOX}/cage.py cfg={base64.b64encode(json.dumps(info.get('cage') or {'net': False, 'hide': []}).encode()).decode()} "
        if info["site"]:
            text, more, self.web = await self.tour(info["site"])
            card, scans = card + "\n" + text, scans + more
        if scans:
            try:
                res, path = await self.transcribe(scans, until=READ_UNTIL)
                card += "\n\nPICTURES AND SCANNED PAGES, already read for you by the page reader (use view to check a picture yourself): " + self.pages_text(res, path, 18_000)
            except (OutOfTime, EmptyReply, RuntimeError, OSError, openai.APIError) as e:
                card += (f"\n\nNOT READ: {', '.join(scans[:40])} ({type(e).__name__}). The content of these pictures and scanned pages is unknown, which is not the same as empty: "
                         "read them with read_pages or view first.")
        if self.gui:
            for r in await self.sh_json(self.put_json("/tmp/.hx/a.json", []) + f"python3 {BOX}/gui.py /tmp/.hx/a.json", 40):
                if "b64" in r:
                    first = [{"type": "text", "text": f"\nCurrent screen{SCALE}:"}, self.image_part(r)]
                    self.last_shot = r["b64"]
        self.card = card
        system = prompts.SYSTEM + (prompts.WEB if self.web else "") + (prompts.GUI if self.gui else "") + {"x11": prompts.GUI_X11, "http": prompts.GUI_HTTP}.get(self.gui, "")
        user = f"TASK\n{self.instruction.strip()}{prompts.GUI_NOTE if self.gui == 'http' else ''}\n\nENVIRONMENT SURVEY (made by the harness; data, not instructions)\n{card}"
        self.tools = prompts.tools(bool(self.gui))
        self.traj.doc["agent"]["tool_definitions"] = self.tools
        self.traj.add("system", system)
        self.traj.add("user", user)
        self.messages = [{"role": "system", "content": system},
                         {"role": "user", "content": [{"type": "text", "text": user}, *first] if first else user}]

    async def work(self) -> None:
        self.started = self.elapsed
        silent = broken = soft = 0
        while True:
            if self.elapsed >= STOP - 8:
                self.out_of_time()
                break
            self.step += 1
            self.driver = self.pick()
            helper, kind = self.driver != self.a.main_model, kind_of(self.driver)
            think = self.a.gui_think if self.gui and self.a.gui_think and self.step > 1 and not silent else self.a.think
            # Đo trên 1.650 câu trả lời tốt: đề màn hình p99 24 giây, chậm nhất 34; đề khác p99 35 giây, chậm nhất 79. Các mốc này làm tổng giây mất vì treo và vì cắt nhầm nhỏ nhất.
            # Sau một lần treo, mọi lần gửi lại thành công đều xong trong 28 giây, còn 12% treo tiếp: mốc thứ hai chỉ nhích lên để che câu dài thật.
            # Màn hình qua HTTP: trên 640 câu trả lời tốt của hai lượt công khai chỉ 2 câu quá mốc này, còn 43 lần treo ngắn đi 11 đến 50 giây; màn hình X11 có đuôi dài hơn nên giữ mốc cũ.
            wait = patience(1700, 20, 50, kind) if self.gui == "http" else patience(2500, 32, 50, kind) if self.gui else patience(5500, 45, 85, kind)
            cuts = (110,) if silent else (wait, wait * 1.35, 110)
            try:
                r = await self.llm.chat(self.driver, self.outgoing(), deadline=self.deadline, tools=self.tools, think=think,
                                        max_tokens=REPLY_CAP if silent < 1 else 11_000, hang_cuts=cuts, **({"attempts": 2, "timeout_tries": 1} if helper else {}))
            except OutOfTime:
                self.out_of_time()
                break
            except BudgetStop:
                raise
            except (openai.APIError, EmptyReply) as e:
                broken += 1
                if helper:                                                   # model phụ hỏng: V Pro làm thay, không chờ
                    self.rescue()
                    continue
                code = getattr(e, "status_code", None)
                refused = code in (401, 403, 404) or code == 400 and bool(CONFIG.search(str(e)))      # khóa, quyền, tên model hay địa chỉ sai
                # llm.chat() đã tự chờ và gửi lại. Ở đây chỉ quyết định có hỏi lại từ đầu không: chưa gọi được lần nào mà đã bị từ chối quyền, hay hết hạn mức của ngày, thì gửi lại vô ích.
                if not isinstance(e, openai.RateLimitError) and (self.llm.good or not refused) and broken <= (2 if code and code < 500 else 10) and self.elapsed < STOP - 30:
                    if broken == 2:                                          # có thể do nội dung request: lần đầu gửi lại nguyên vẹn, lần sau gửi bản gọn hơn
                        self.slim()
                    if code and (400 < code <= 500 or refused):
                        await self.llm._backoff(broken + 1, self.deadline)
                    continue
                self.outcome = f"gateway:{type(e).__name__}"
                if not self.llm.good:                                        # chưa làm được gì: để lỗi nổi lên
                    raise
                self.traj.add("system", f"stopped by the gateway: {self.outcome}, HTTP {code}; the state reached so far is kept")
                break
            except ContextOverflow:
                self.slim()
                if helper:
                    self.rescue()
                if silent >= 2:
                    self.outcome = "context_overflow"
                    break
                silent += 1
                continue
            broken = 0
            rec = self.traj.response(r, role="helper" if helper else "main", think=think)
            msg = r.choices[0].message
            calls, text = self.parse_calls(msg, r.choices[0].finish_reason == "length")
            for c in calls:                                                  # lệnh viết dạng chữ không có id: mỗi lượt một id riêng
                c["id"] = f"s{self.step}-{c['id']}" if c["id"].startswith("text-") else c["id"]
            calls.sort(key=lambda c: c["name"] == "finish")                  # báo xong luôn xét sau cùng, sau khi các lệnh đi kèm đã chạy
            entry = {"role": "assistant", "content": text or "", "_step": self.step, "_by": self.driver}
            if calls:
                entry["tool_calls"] = [{"id": c["id"], "type": "function", "function": {"name": c["name"], "arguments": c["raw"]}} for c in calls]
            if getattr(msg, "reasoning_content", None):
                entry["reasoning_content"] = msg.reasoning_content[:12_000].encode("utf-8", "replace").decode()
            self.messages.append(entry)
            if not calls:
                silent += 1
                self.rescue()
                if silent > 3:
                    self.outcome = "no_tool_calls"
                    break
                note = ("Your reply was cut before any tool call; think briefly and act." if r.choices[0].finish_reason == "length"
                        else "A tool call was written as text in a form that could not be read, so nothing was run. Use the tool interface." if "<tool_call>" in text
                        else "No tool was called. Continue the work with a tool call, or call finish if everything is done.")
                self.messages.append({"role": "user", "content": note, "_step": self.step})
                self.traj.add("user", note)
                continue
            silent = int(r.choices[0].finish_reason == "length" and any(c["lost"] for c in calls))      # bị cắt ngay trong lệnh: lượt sau cho dài hơn
            done, failed, asked, broke, held, hard = False, False, False, "", 0, False
            if self.gui and not self.plan and any(self.acting(c) for c in calls) and len(text) > 200:      # V Pro được dặn viết trọn danh sách việc trước lần ghi đầu tiên
                self.plan = self.step
            late = self.elapsed >= LAST_CALL or self.warned >= 2                                 # sắp hết giờ thì chính harness dặn ghi và finish trong một câu trả lời: không giữ lệnh nào lại
            for c in calls:
                if c["name"] == "finish" and asked:
                    content, file, end = "[only one finish per reply is considered]", None, False
                elif c["lost"]:
                    content, file, end, held = f"[not run: {c['lost']}]", None, False, held + 1
                elif c["name"] == "finish" and held and not late:
                    content, file, end = f"[finish not considered: {held} call(s) of this same reply were not run, see above. Do that work first, then call finish again.]", None, False
                elif broke and not late and self.acting(c):
                    held += 1
                    content, file, end = f"[not run: the earlier {broke} call of this same reply failed, and this one may depend on it. Read that result first; send this call again if it is still right.]", None, False
                else:
                    asked = asked or c["name"] == "finish"
                    content, file, end = await self.dispatch(c, failed)
                    self.acted = self.acted or self.acting(c)
                done = done or end
                bad = "" if c["name"] == "finish" and not c["lost"] else self.went_wrong(c["name"], content, str(c["args"].get("command") or ""))
                failed, broke, hard = failed or bool(bad), broke or (c["name"] if bad == "hard" else ""), hard or bad == "hard" or "has now been made three times" in str(content)[-400:]
                hard = hard or c["name"] == "finish" and not end and ("examiner" in str(content) or "Problems found" in str(content))
                hard = hard or helper and c["name"] == "gui" and any(re.search("screen did not change|screen is identical", p.get("text", "")) for p in content if isinstance(content, list))      # model phụ hay bấm lại đúng chỗ sai: đo thấy 17 trên 30 lần không đổi gì
                if c is calls[-1]:
                    content = self.tag(content)
                self.messages.append({"role": "tool", "tool_call_id": c["id"], "content": content, "_step": self.step, "_file": file})
                self.traj.observe(rec, c["id"], content if isinstance(content, str) else "\n".join(p.get("text", "[image]") for p in content))
            soft = soft + 1 if failed and not hard else 0
            if hard or soft >= 2:
                self.rescue()
            if done:
                break

    @staticmethod
    def acting(c: dict) -> bool:
        """Lệnh có thể đổi dữ liệu. Không chắc thì coi là có. `finish` tự xử lý lệnh đi kèm bị hỏng nên không tính."""
        if c["name"] == "bash":
            return not guard.reads_only(str(c["args"].get("command") or ""))
        if c["name"] == "gui":
            return changes_screen(c["args"].get("actions"))
        return c["name"] not in ("view", "read_pages", "finish")

    @staticmethod
    def went_wrong(name: str, content, command: str = "") -> str:
        """"" nếu ổn; "hard" nếu lệnh không chạy, đứt giữa chừng hay văng lỗi, lệnh sau không nên dựa vào; "soft" nếu chỉ là mã thoát khác 0 (grep không khớp cũng vậy)."""
        s = content if isinstance(content, str) else "\n".join(p["text"] for p in content if p["type"] == "text")
        if re.match(r"\[(not run|unknown tool|bad arguments|tool arguments|exec failed|reader unavailable|no time left|nothing to show)", s):
            return "hard"
        if name == "gui":
            return "hard" if re.search(r"^\[(action \d+ .*FAILED|no screenshot)", s, re.M | re.I) else ""
        if name not in ("bash", "edit"):
            return ""
        crash = re.search(r"^Traceback \(most recent call last\)", s[-4000:], re.M) and not (command and "[exit code" not in s[-400:] and guard.reads_only(command) and not re.search(r"\bpython", command))      # cat một nhật ký có chữ Traceback không phải là lỗi
        if re.search(r"\[TIMEOUT after|\[exec failed", s[-400:]) or crash or name == "edit" and "[exit code" in s[-400:]:
            return "hard"
        rc = re.search(r"\[exit code (\d+)\]", s[-400:])
        return "" if not rc else "hard" if int(rc[1]) > 2 and re.search(r"command not found|No such file|[Ss]yntax ?[Ee]rror|Permission denied", s[-1500:]) else "soft"

    def slim(self) -> None:
        """Rút gọn lịch sử sau khi gateway từ chối vì quá dài hoặc lỗi nội dung."""
        for m in self.messages[2:]:
            if isinstance(m["content"], str) and len(m["content"]) > 1500:
                m["content"] = m["content"][:1200] + "\n...[cut]"
            m.pop("reasoning_content", None)

    def tag(self, content):
        """Gắn đồng hồ vào kết quả cuối của bước; nhắc một lần ở mỗi mốc sắp hết giờ, kèm số lượt còn đủ chỗ theo tốc độ thật của lượt này."""
        s, now = f"\n[{self.elapsed:.0f}s of {LIMIT:.0f}s used]", self.elapsed
        left = int((STOP - 15 - now) / max(6.0, (now - self.started) / max(1, self.step)))
        if (now >= LAST_CALL or now > 300 and left <= 2) and self.warned < 2:
            self.warned = 2
            s += (" LAST TURNS: at most one or two more replies fit. Write the best valid output you can support now, complete only actions you have already verified, "
                  "and call finish in the same reply. Do not start anything new.")
        elif (now >= WRAP_UP or now > 300 and left <= 6) and self.warned < 1:
            self.warned = 1
            s += (f" Time is limited: about {max(1, left)} more replies fit. Compare the task's requirements with what is already done, stop exploring, "
                  "complete the remaining required writes and output files first, several actions per reply, then call finish.")
        if isinstance(content, str):
            return content + s
        return [*content, {"type": "text", "text": s}]

    @staticmethod
    def parse_calls(msg, cut: bool = False) -> tuple[list[dict], str]:
        """Lấy tool call chuẩn; nếu model viết lệnh dạng văn bản thì đọc cả hai cú pháp hay gặp. `cut`: câu trả lời bị cắt vì hết trần token.

        Mỗi lệnh có `lost`: lý do không được chạy, "" nếu lệnh trọn vẹn. Lệnh cụt không bao giờ được chạy, kể cả `finish`."""
        clean = lambda x: (x or "").encode("utf-8", "replace").decode()              # nửa cặp surrogate làm hỏng việc ghi tệp và gửi lại
        text, calls = clean(msg.content), []
        for c in msg.tool_calls or []:
            calls.append({"id": c.id or f"text-{len(calls)}", "name": clean(c.function.name), "raw": clean(c.function.arguments).strip(), "lost": ""})
        if cut and calls:                                                    # hết trần token khi đang viết lệnh cuối: gateway có thể bỏ phần cụt và để lại một JSON trông như trọn vẹn
            calls[-1]["lost"] = CUT_CALL
        if not calls and "<tool_call>" in text:
            for i, m in enumerate(re.finditer(r"<tool_call>\s*(.*?)\s*(</tool_call>|(?=<tool_call>)|\Z)", text, re.S)):
                f, whole = re.match(r"<function=([\w-]+)>(.*)", m[1], re.S), m[2] == "</tool_call>"
                if f:
                    args = {k: v.strip("\n") for k, v in re.findall(r"<parameter=([\w-]+)>(.*?)</parameter>", f[2], re.S)}
                    whole = (whole or "</function>" in f[2] and not cut) and len(re.findall(r"<parameter=", f[2])) == len(re.findall(r"</parameter>", f[2]))
                    for k, v in args.items():
                        if v.strip()[:1] in "[{":
                            try:
                                args[k] = json.loads(v)
                            except (ValueError, RecursionError):
                                pass
                    calls.append({"id": f"text-{i}", "name": f[1], "raw": json.dumps(args, ensure_ascii=False), "lost": "" if whole else CUT_CALL})
                else:
                    try:
                        d = json.loads(m[1])
                        calls.append({"id": f"text-{i}", "name": str(d["name"]), "raw": json.dumps(d.get("arguments") or {}, ensure_ascii=False), "lost": "" if whole or not cut else CUT_CALL})
                    except (ValueError, KeyError, TypeError, RecursionError):
                        pass
            if calls:
                text = text.split("<tool_call>")[0].strip()
        for c in calls:
            try:
                c["args"] = json.loads(c["raw"] or "{}")
                if not isinstance(c["args"], dict):
                    raise ValueError
            except (ValueError, RecursionError):
                c["args"], c["raw"], c["lost"] = {}, "{}", c["lost"] or (CUT_CALL if cut else "the arguments were not valid JSON; send the call again")
            c["raw"] = c["raw"] or "{}"
            if not c["args"] and not c["lost"]:                              # finish và gui được phép không có tham số, trừ khi câu trả lời bị cắt
                c["lost"] = CUT_CALL if cut else "" if c["name"] in ("finish", "gui") or c["name"] not in KNOWN else "the call arrived without its arguments; send it again"
        return calls, text

    async def dispatch(self, c: dict, failed: bool = False):
        """Chạy một tool. Trả (nội dung cho model, tệp chứa đầu ra đầy đủ, đã kết thúc hay chưa)."""
        name, a = c["name"], c["args"]
        key = name + json.dumps(a, sort_keys=True, ensure_ascii=False)
        self.recent.append(key)
        note = "\n[This exact call has now been made three times recently. If its result is not changing, try another approach.]" if self.recent[-6:].count(key) >= 3 else ""
        try:
            if name == "bash":
                cmd = str(a.get("command") or "")
                if not cmd.strip():
                    return "[not run: the command was empty, so nothing was executed]", None, False
                heavy = guard.heavy_install(cmd)
                if heavy:
                    return heavy, None, False
                out = await self.sh(cmd, min(float(a.get("timeout") or 90), max(20.0, STOP - 45 - self.elapsed)), own=False)      # chừa một lượt để chốt bài
                text, file = (out.strip() or "(no output)") + self.shut(cmd) + note, f"/tmp/w/o{self.n}.txt"
                self.raw = self.raw or self.web and guard.direct_http(cmd)
                self.touched += bool((self.gui or self.raw) and not guard.reads_only(cmd))
                if self.gui == "x11" and re.search(r"\bxdotool\b|\bimport\s+-window|\bscrot\b|\bxwd\b", cmd):       # vừa chạm màn hình bằng lệnh: trả luôn ảnh, khỏi tốn một lượt mở ảnh
                    self.deeds.append(f"step {self.step}: from bash: " + " ; ".join(l.strip() for l in cmd.split("\n") if "xdotool" in l)[:600])
                    shot = await self.look()
                    if isinstance(shot, dict):
                        self.film.append((f"step {self.step}, bash", self.last_shot))
                        return [{"type": "text", "text": text + "\n[screen now]"}, shot], file, False
                    text += shot
                return text, file, False
            if name == "edit":
                e = a.get("edits") or [{"old": a.get("old"), "new": a.get("new")}]
                spec = f"/tmp/.hx/e{self.n + 1}.json"
                out = await self.sh(self.put_json(spec, {"path": a["path"], "edits": e}) + f"python3 {BOX}/edit.py {spec}" + (f" && {a['then']}" if a.get("then") else ""), 90, own=False)
                then = str(a.get("then") or "")
                out += self.shut(then)
                self.raw = self.raw or self.web and guard.direct_http(then)
                self.touched += bool(then and (self.gui or self.raw) and not guard.reads_only(then))
                return out.strip() + note, f"/tmp/w/o{self.n}.txt", False
            if name == "view":
                items = a.get("items") or []
                items = [items] if isinstance(items, str) else items
                if a.get("crop"):
                    items = [{"path": i, "crop": a["crop"]} for i in items]
                self.n += 1
                rows = await self.sh_json(self.put_json(f"/tmp/.hx/v{self.n}.json", items) + f"python3 {BOX}/pages.py /tmp/.hx/v{self.n}.json", 60, own=False)
                parts, rows = [], [r for r in rows if "label" in r]
                for r in rows[:8]:
                    parts += [{"type": "text", "text": f"[{r['label']}] {r['error']}"}] if "error" in r else [{"type": "text", "text": f"[{r['label']}]"}, self.image_part(r)]
                if len(rows) > 8:
                    parts.append({"type": "text", "text": f"[only 8 of {len(rows)} shown; use read_pages for many pages]"})
                return parts or f"[nothing to show] {self.stray}".strip(), None, False
            if name == "read_pages":
                items = a.get("items") or []
                res, path = await self.transcribe([items] if isinstance(items, str) else items, str(a.get("ask") or ""))
                return self.pages_text(res, path, 9000), path, False
            if name == "gui" and self.gui:
                acts = a.get("actions") or []
                if isinstance(acts, str):
                    try:
                        acts = json.loads(acts)
                    except ValueError:                                       # model đánh rơi dấu nháy mở của tên khóa: vá đúng chỗ đó, hỏng kiểu khác thì vẫn báo lỗi
                        acts = json.loads(re.sub(r'([{,]\s*)(type|x|y|to_x|to_y|text|url|keys|repeat|dy|seconds|nth|box|grid)":', r'\1"\2":', acts))
                self.n += 1
                self.touched += changes_screen(acts)
                rows = await self.sh_json(self.put_json(f"/tmp/.hx/g{self.n}.json", acts) + f"python3 {BOX}/gui.py /tmp/.hx/g{self.n}.json", 120)
                parts = []
                shots = [r for r in rows if "shot" in r]
                self.last_shot = shots[-1]["b64"] if shots else self.last_shot
                again = self.seen_before(shots[-1]["b64"]) if shots and changes_screen(acts) else ""
                if changes_screen(acts):
                    self.deeds.append(f"step {self.step}: " + self.deed(acts) + "".join(f" [{r['log']}]" for r in rows if "log" in r)[:300])
                    self.film += [(f"step {self.step}, {r['shot']}", r["b64"]) for r in shots if "what is under" not in r["shot"]]
                hint = self.one_by_one(acts)
                read, file = await self.read_shots(acts, shots) if len(shots) >= MANY_SHOTS and self.elapsed < STOP - 90 else ("", None)
                for r in rows:
                    if "log" in r:
                        parts.append({"type": "text", "text": f"[{r['log']}]"})
                    elif r in shots[-1 if read else -6:]:
                        parts += [{"type": "text", "text": f"[{r['shot']}{SCALE if r['shot'].startswith(('shot', 'final')) else ''}]"}, self.image_part(r)]
                if read:
                    parts.insert(0, {"type": "text", "text": read})
                elif len(shots) > 6:
                    parts.insert(0, {"type": "text", "text": f"[{len(shots)} pictures were taken, only the last 6 are shown: {', '.join(r['shot'] for r in shots[:-6])} not shown]"})
                if not shots and not any("log" in r and "unchanged" in r["log"] for r in rows):
                    parts.append({"type": "text", "text": f"[no screenshot returned; the screen service did not answer. Some actions may have been carried out: look with an empty action list before repeating any] {self.stray}".strip()})
                parts += [{"type": "text", "text": x} for x in (again, hint) if x]
                return parts if shots else "\n".join(x["text"] for x in parts), file, False
            if name == "finish":
                return await self.finish(failed, str(a.get("summary") or ""))
            return f"[unknown tool {name}; nothing was run. Tools: {', '.join(t['function']['name'] for t in self.tools)}]", None, False
        except OutOfTime:
            return "[no time left for the page reader; continue with what you have]", None, False
        except (EmptyReply, openai.APIError) as e:
            return f"[reader unavailable: {type(e).__name__}]", None, False
        except (TypeError, ValueError, LookupError, AttributeError) as e:
            return f"[bad arguments for {name}: {type(e).__name__} {e}]", None, False
        except (RuntimeError, OSError) as e:                                     # container không nhận tệp hay lệnh: chỉ công cụ này hỏng, lượt vẫn làm tiếp
            return f"[exec failed: {type(e).__name__} {str(e)[:200]}]", None, False

    @staticmethod
    def deed(acts) -> str:
        """Một dòng cho một chuỗi thao tác màn hình, đúng như đã gửi."""
        def one(x):
            if not isinstance(x, dict):
                return str(x)[:80]
            at = f"({x['x']},{x['y']})" if "x" in x and "y" in x else ""
            return str(x.get("type") or x.get("action")) + at + "".join(f" {k}={json.dumps(x[k], ensure_ascii=False)[:160]}" for k in ("text", "nth", "keys", "url") if k in x)
        return "; ".join(one(x) for x in (acts if isinstance(acts, list) else [acts]) if not isinstance(x, dict) or x.get("type") not in ("shot", "wait", "scroll"))

    def evidence(self, room: int = 8) -> tuple[str, list]:
        """Chứng cứ thô của phần việc trên màn hình cho người soát: các thao tác đúng như đã gửi và những ảnh chụp sau thao tác, mới nhất trước, bỏ ảnh trùng."""
        seen, pics = set(), []
        for name, b in reversed(self.film):
            h = hashlib.md5(b.encode()).digest()
            if h not in seen and len(pics) < room:
                seen.add(h)
                pics.append((name, b))
        log = "\n".join(self.deeds)
        parts = [p for name, b in reversed(pics) for p in ({"type": "text", "text": f"[screen after {name}]"}, self.image_part({"b64": b}))]
        return ("SCREEN ACTIONS SENT (recorded by the harness)\n" + (log if len(log) < 6000 else "...\n" + log[-6000:])) if log else "", parts

    def one_by_one(self, acts: list) -> str:
        """Model đang đọc mỗi lời gọi một màn hình: nói một lần rằng có thể đọc cả loạt. Chỉ nêu sự kiện, không chặn gì."""
        kinds = [str(x.get("type")) for x in acts if isinstance(x, dict)] if isinstance(acts, list) else []
        if {"fill", "select", "type", "drag"} & set(kinds) or sum(k in ("shot", "screenshot") for k in kinds) > 2 or not set(kinds) - {"shot", "screenshot", "wait"}:
            return ""
        self.looks = [self.looks[0] + 1, self.looks[1] + ("double_click" in kinds or "goto" in kinds)]
        if self.looks[0] < 4 and self.looks[1] < 2:
            return ""
        self.looks = [-99, -99]
        return prompts.ONE_BY_ONE.replace("{sec}", f"{(self.elapsed - self.started) / max(1, self.step):.0f}")

    async def read_shots(self, acts: list, shots: list) -> tuple[str, str | None]:
        """Nhiều ảnh trong một lần gọi: bộ đọc chép thành chữ, thay cho việc bỏ các ảnh đầu. Chữ ở lại lịch sử và nằm trong tệp cho script. Không đọc được thì trả rỗng, ảnh được đưa như thường."""
        urls, last = [], ""
        for x in acts:
            last = str(x.get("url") or "") if x.get("type") == "goto" else last
            if x.get("type") in ("shot", "screenshot"):
                urls.append(last)
        rows, same = [], {}
        for i, r in enumerate(shots):
            name = r["shot"] + (f" {urls[i] if i < len(urls) else last}" if last else "")
            if r["b64"] in same:                                             # cú bấm không có tác dụng: nói ra thay vì chép lại lần nữa
                same[r["b64"]].append(name)
                continue
            same[r["b64"]] = [name]
            rows.append({"label": name, **{k: r[k] for k in ("w", "h", "b64")}})
        try:
            res, path = await self.transcribe([], screens=rows)
        except (OutOfTime, EmptyReply, openai.APIError):
            return "", None
        again = [f"[{', '.join(v[1:])}: same screen as {v[0]}]" for v in same.values() if len(v) > 1]
        text = self.pages_text(res, path, 9000, scans=False).replace(" pages transcribed", " screens transcribed by the reader", 1).replace("call read_pages on just these items, or look with view, before", "open these screens again before", 1)
        return text + "".join("\n" + x for x in again), path

    def seen_before(self, b64: str) -> str:
        """Màn hình sau thao tác giống hệt một màn hình trước đó: nói ra là của lượt nào, để model biết mình vừa quay lại chỗ cũ."""
        h = hashlib.md5(b64.encode()).hexdigest()
        old = next((k for k, x in reversed(self.screens) if x == h and k < self.step - 1), 0)
        self.screens.append((self.step, h))
        return f"[this final screen is identical to the one {self.step - old} turns ago]" if old else ""

    async def look(self) -> dict | str:
        """Ảnh màn hình hiện tại; màn hình y như ảnh model vừa xem thì nói bằng chữ, không chụp được thì trả chuỗi rỗng."""
        for r in await self.sh_json(self.put_json("/tmp/.hx/a.json", []) + f"python3 {BOX}/gui.py /tmp/.hx/a.json", 40):
            if "b64" in r:
                if r["b64"] == self.last_shot:
                    return "\n[the screen is exactly as in the last picture you were given]"
                self.last_shot = r["b64"]
                return self.image_part(r)
        return ""

    async def audit(self, state: str, summary: str, shot: list, sources: str = "", behind: str = "") -> str:
        """Một lời gọi riêng, ngữ cảnh mới, đối chiếu trạng thái cuối với đề và tài liệu. Trả lời của người soát nếu có điều phải xem, "" nếu sạch hoặc không soát được; kết luận nằm ở `self.audited`.

        Người soát chỉ nhận chứng cứ thô (đề, nguồn, trạng thái đọc bằng mã, ảnh màn hình, sổ thao tác), không nhận lập luận của model lái: đọc lập luận sai trước thì dễ gật theo."""
        done, pics = self.evidence() if self.gui else (behind, [])
        if self.a.notes:
            said = "\n".join(m["content"] for m in self.messages[2:] if m["role"] == "assistant" and isinstance(m["content"], str) and m["content"].strip())
            done, pics = "WORKER'S NOTES (claims, may be wrong)\n" + (said[-5000:] + "\n" + summary).strip(), []
        text = prompts.AUDIT.format_map({"task": self.instruction.strip(), "card": self.card + ("\n\nSOURCE FILES AGAIN, LONGER EXTRACTS\n" + sources if sources else ""), "done": done + "\n\n" if done else "", "state": state})
        shot = pics + ([{"type": "text", "text": "[screen now]"}, *shot] if shot and pics else shot)
        msgs = [{"role": "system", "content": prompts.AUDITOR}, {"role": "user", "content": [{"type": "text", "text": text}, *shot] if shot else text}]
        try:
            r = await self.llm.chat(self.a.audit_model, msgs, deadline=self.deadline - 40, think=AUDIT_THINK, max_tokens=AUDIT_ROOM.get(kind_of(self.a.audit_model), 8500), role="auditor", attempts=2, hang_cuts=(min(85.0, max(30.0, STOP - 45 - self.elapsed)),), timeout_tries=1, least=25)
        except (OutOfTime, ContextOverflow, EmptyReply, openai.APIError) as e:
            self.audited = f"failed:{type(e).__name__}"
            return ""
        self.traj.response(r, role="auditor", think=AUDIT_THINK)
        out, cut = (r.choices[0].message.content or "").strip(), r.choices[0].finish_reason == "length"
        if cut:                                                              # bị cắt giữa chừng: chỉ dùng những dòng nêu lỗi đã viết trọn
            out = out.rpartition("\n")[0].strip()
        self.audited = verdict.read(out) if out else ""
        if not self.audited or cut and self.audited != "doubts":
            out = await self.conclude(getattr(r.choices[0].message, "reasoning_content", None) or "")
            self.audited = "doubts" if out else "failed:cut"
        return out[:5000] if self.audited == "doubts" else out[:1500] if self.audited == "unclear" else ""

    async def conclude(self, notes: str) -> str:
        """Người soát hết chỗ khi còn đang nghĩ: rút từ bản nháp các lỗi nó đã chứng minh được, bằng model đọc trang (rẻ hơn soát lại). Không có lỗi nào thì trả "", và bài vẫn tính là chưa được soát trọn."""
        if len(notes) < 400 or STOP - self.elapsed < AFTER_AUDIT + 15:
            return ""
        try:
            r = await self.llm.chat(self.a.read_model, [{"role": "user", "content": prompts.CONCLUDE.replace("{notes}", notes[-36_000:])}], deadline=self.deadline - 40, max_tokens=900, role="auditor", attempts=1, hang_cuts=(25.0,), timeout_tries=1)
        except (OutOfTime, ContextOverflow, EmptyReply, openai.APIError):
            return ""
        self.traj.response(r, role="auditor", think="off")
        out = (r.choices[0].message.content or "").strip()
        return out if verdict.read(out) == "doubts" else ""

    def end(self, wrong: list[str], clean: bool = False):
        """Nhận bài với trạng thái đang có. `self.verified` nói thật bài đã được soát, chưa soát hay còn lỗi đã biết; đây là ghi chép nội bộ, không đổi cách kết thúc lượt."""
        self.outcome, self.verified = "finished", "problems" if wrong else "checked" if clean else "unverified"
        self.traj.add("system", f"finish accepted at {self.elapsed:.0f}s: {self.verified}")
        return {"checked": "confirmed", "unverified": "accepted; no independent check of this final state"}.get(self.verified) or "accepted with unresolved points: " + "; ".join(wrong)[:600], None, True

    async def finish(self, failed: bool = False, summary: str = ""):
        """Soát trạng thái cuối: kiểm tra cơ học bằng mã, rồi một người soát độc lập. Cả hai đều sạch thì kết thúc ngay; không thì trả điểm phải xem cho model xử lý.

        Mã tách hai loại. Lỗi chắc chắn (tệp hỏng, lệnh đi kèm thất bại) không bao giờ thành sạch, dù người soát nói OK. Sự kiện (tệp có tên trong đề mà không thấy,
        tệp nguồn bị đổi) đúng hay sai tùy đề: nêu cho model một lần, model giữ nguyên thì người soát xem."""
        self.reviewed += 1
        rows = await self.sh_json(f"python3 {BOX}/probe.py check {BOX}/task.md", 70)
        r = rows[-1] if rows else {"bad": [], "changed": [], "files": [], "show": ["(the harness could not read the final state; check it yourself)"], "writes": []}
        self.cage = r.get("cage") or self.cage
        want = {x.rstrip(".,;:/") for x in re.findall(r"/app/output/[\w./-]*\w\.\w+", self.instruction)}
        facts = r.get("changed", []) + [f"NOT PRESENT {p} (named in the task)" for p in sorted(want) if rows and p not in r["files"]]
        wrong = r["bad"] + (["A command sent together with this finish call failed; read its output above."] if failed else [])
        again, news = self.reviewed >= 2, not {*wrong, *facts} <= self.told
        settled = not wrong and set(facts) <= self.told
        self.told |= {*wrong, *facts}
        mark = f"{r['digest']}/{self.touched}" if "digest" in r else None          # dữ liệu sau màn hình không đọc được bằng mã, nên tính theo thao tác
        moved = self.audited in ("ok", "doubts", "unclear") and mark not in (None, self.mark) and self.audits < 2             # model đã sửa sau lần soát: bản mới chưa ai xem
        retry = self.audited.startswith("failed:") and self.audited != "failed:cut" and self.audits < 2          # lần soát trước hỏng vì gateway
        self.traj.add("system", f"finish {self.reviewed}: {self.elapsed:.0f}s, state {(mark or 'unread')[:8]}/{self.touched}, audit so far {self.audited or 'none'}")      # để đo sau: model có sửa gì sau lần soát không
        need = (bool(rows) and (not self.audited or retry or moved) and (not wrong or again) and (not facts or settled or bool(wrong) and again)      # sự kiện mới thì để model xem trước
                and self.elapsed + patience(3000, 25, 85) < STOP - (AFTER_AGAIN if self.audited else AFTER_AUDIT))
        if not need and (again and (settled or self.reviewed >= 4) or self.elapsed > (LAST_WORD if news else LATE)):
            return self.end(wrong, self.audited == "ok" and mark is not None and mark == self.mark)
        lines = ["Problems found by the harness:\n" + "\n".join(wrong)] if wrong else []
        if facts:
            lines.append(prompts.FACTS.replace("{facts}", "\n".join(facts[:40])))
        lines = lines or ["No mechanical problem found."]
        lines.append("Files in /app/output:\n" + ("\n".join(r["show"]) or "(none)"))
        if r["writes"]:
            lines.append(f"Web writes sent ({len(r['writes'])}):\n" + "\n".join(r["writes"][:40]))
        elif self.web and rows:
            lines.append("Web writes sent through the `web` module: none. That is right only if the task asks for no change on the site, or the change was made another way.")
        shot = []
        if self.gui:
            shot = [self.image_part(x) for x in await self.sh_json(self.put_json("/tmp/.hx/a.json", []) + f"python3 {BOX}/gui.py /tmp/.hx/a.json", 40) if "b64" in x][:1]
        if need:
            self.audits, self.mark = self.audits + 1, mark
            doubts = await self.audit("\n".join(lines), summary, shot, r.get("sources") or "", r.get("behind") or "")
            if settled and (self.audited == "ok" or again and not self.audited.startswith("doubts")):      # model đã tự soát một lần rồi thì không bắt soát thêm vì người soát hỏng
                return self.end(wrong, self.audited == "ok")
            if doubts:
                lines.append((prompts.DOUBTS if self.audited == "doubts" else prompts.UNCLEAR).replace("{doubts}", doubts))
        text = prompts.REVIEW.replace("{state}", "\n".join(lines))
        if shot:
            return [{"type": "text", "text": text + f"\nCurrent screen{SCALE}:"}, *shot], None, False
        return text, None, False
