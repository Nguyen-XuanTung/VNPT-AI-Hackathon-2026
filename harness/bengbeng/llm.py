"""Lời gọi model qua gateway của BTC: một bộ giữ nhịp và một ngân sách token chung cho cả tiến trình, retry có giới hạn, sổ usage.

SDK openai được đặt max_retries=0, nên đây là nơi duy nhất quyết định gửi lại.

Phân loại lỗi (README của kit: Harbor chỉ chạy lại lượt khi lỗi nổi lên đúng một trong bốn tên ServiceUnavailableError,
InternalServerError, APIConnectionError, RateLimitError):
- 429, 5xx, mất kết nối, quá thời gian chờ là lỗi của gateway. Khi chưa có lời gọi nào thành công sau đó, lỗi được giữ ở
  `LLM.pending`; vòng lặp dùng nó để biết lượt dừng vì gateway hay vì harness tự hết giờ.
- APITimeoutError của SDK là lớp con của APIConnectionError nhưng Harbor so đúng tên lớp, nên được chuyển về APIConnectionError.
- Hết giờ do chính harness (xếp hàng, làm chậm) là OutOfTime, không bao giờ được đổi thành lỗi gateway.
"""
from __future__ import annotations

import asyncio
import heapq
import inspect
import itertools
import json
import os
import random
import re
import statistics
import time
from collections import deque
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

import httpx
import openai


class OutOfTime(Exception):
    """Không còn đủ thời gian của nhiệm vụ để gọi model."""


class BudgetStop(Exception):
    """Chạm trần token đặt trước; không gửi thêm request nào."""


class EmptyReply(Exception):
    """Gateway trả 200 nhưng không có câu trả lời nào, sau khi đã thử lại."""


class ContextOverflow(Exception):
    """Đầu vào vượt ngữ cảnh của model."""


class ModelConfigError(Exception):
    """VNPTAI_MODELS không cho biết chắc tên của model cần gọi. Ném trước khi gửi request nào."""


def model_key(model: str) -> str:
    """Khóa chuẩn ('v-pro', 'v-swift', 'v-flash' hoặc tên cuối) để tách TPM và pause_until theo từng model."""
    s = re.sub(r"[^a-z0-9]", "", (model or "").lower())
    if not s:
        return ""
    for k in ("pro", "swift", "flash"):
        if k in s:
            return f"v-{k}"
    return (model or "").strip().lower().rstrip("/").split("/")[-1]


class Limiter:
    """Không quá `rpm` request trong mọi cửa sổ `window` giây, tính chung mọi nhiệm vụ của tiến trình.

    Gateway đếm theo phút đồng hồ (đo 1.505 request của V1: 78 lần 429 đều đơn lẻ, đều rơi vào giây 22-58 và gửi lại đầu
    phút sau là được). Vì vậy một lần 429 chỉ làm cả tiến trình dừng tới đầu phút sau; bị chặn hai lần liền mới hạ nhịp.
    Nhịp chỉ được nới từng bậc khi chính nó đang bắt các nhiệm vụ phải chờ và cả một quãng dài không có 429; bị chặn lúc
    đang nới thì lùi về và đợi lâu gấp đôi trước khi thử lại. Nhiệm vụ gửi ít trong phút vừa rồi được đi trước.
    """

    FLOOR = 16                # sàn mặc định Vòng 2 (28 RPM -> không hạ quá 16); khi khởi tạo thấp hơn (vd HARNESS_RPM=8 Vòng 1) tự dùng sàn phù hợp
    GAP = 0.25                # giây tối thiểu giữa hai lần gửi, để không dồn nhiều request vào cùng một lúc
    RECOVER = 12              # số lời gọi thành công liên tiếp trước khi tăng lại một bậc
    CLEAN = 150.0             # giây không có 429 trước khi được nới trên mức gốc

    def __init__(self, rpm: int = 28, window: float = 62.0, clock=time.monotonic, wall=time.time, sleep=asyncio.sleep,
                 ceiling: int | None = None, tpm: int = 0, floor: int | None = None,
                 model_tpm: dict[str, int] | None = None):
        self.top, self.rpm, self.window = rpm, rpm, window
        self.ceiling = max(rpm, ceiling or rpm)
        self.floor = floor if floor is not None else (self.FLOOR if rpm >= self.FLOOR else min(6, rpm))
        self.tpm = max(0, int(tpm))
        self.model_tpm: dict[str, int] = {model_key(k): max(0, int(v)) for k, v in (model_tpm or {}).items() if model_key(k) and int(v) > 0}
        self.hold, self.quiet_from, self.bound = self.CLEAN, None, 0       # quãng phải sạch trước lần nới kế tiếp; mốc bắt đầu tính; số request phải chờ vì nhịp
        self.clock, self.wall, self.sleep = clock, wall, sleep
        self.sent: deque[tuple[float, str]] = deque()
        self.tokens_sent: deque[list] = deque()                            # [timestamp, tokens, task, model_key] trong cửa sổ trượt TPM
        self.queue: list[list] = []
        self.seq = itertools.count()
        self.pause_until = 0.0
        self.model_pause_until: dict[str, float] = {}
        self.model_rejects: dict[str, int] = {}
        self.rejects = 0          # số 429 liên tiếp
        self.failures = 0         # số lỗi liên tiếp mọi loại
        self.streak = 0           # số lời gọi thành công liên tiếp

    def paused_until(self, model: str = "") -> float:
        mk = model_key(model)
        return max(self.pause_until, self.model_pause_until.get(mk, 0.0) if mk else 0.0)

    def _ready_at(self, now: float, est_tokens: int, mkey: str) -> tuple[float, bool]:
        ready = max(self.paused_until(mkey), self.sent[-1][0] + self.GAP if self.sent else 0.0)
        rpm_blocked = len(self.sent) >= self.rpm
        if rpm_blocked:
            ready = max(ready, self.sent[len(self.sent) - self.rpm][0] + self.window)
        if self.tpm > 0 and est_tokens > 0 and self.tokens_sent:
            used_tpm = sum(x[1] for x in self.tokens_sent)
            if used_tpm + est_tokens > self.tpm:
                need_free = used_tpm + est_tokens - self.tpm
                freed = 0
                tpm_ready = self.tokens_sent[-1][0] + self.window
                for x in self.tokens_sent:
                    freed += x[1]
                    if freed >= need_free:
                        tpm_ready = x[0] + self.window
                        break
                ready = max(ready, tpm_ready)
        m_cap = self.model_tpm.get(mkey, 0) if mkey else 0
        if m_cap > 0 and est_tokens > 0:
            m_sent = [x for x in self.tokens_sent if len(x) > 3 and x[3] == mkey and x[1] > 0]
            if m_sent:
                used_m = sum(x[1] for x in m_sent)
                if used_m + est_tokens > m_cap:
                    need_free = used_m + est_tokens - m_cap
                    freed = 0
                    m_ready = m_sent[-1][0] + self.window
                    for x in m_sent:
                        freed += x[1]
                        if freed >= need_free:
                            m_ready = x[0] + self.window
                            break
                    ready = max(ready, m_ready)
        return ready, rpm_blocked

    def _trim(self, now: float) -> None:
        while self.sent and self.sent[0][0] <= now - self.window:
            self.sent.popleft()
        while self.tokens_sent and self.tokens_sent[0][0] <= now - self.window:
            self.tokens_sent.popleft()

    async def acquire(self, task: str, deadline: float, est_tokens: int = 0, model: str = ""):
        now = self.clock()
        self._trim(now)
        mkey = model_key(model)
        waiting = sum(1 for e in self.queue if e[3] == task)
        me = [sum(1 for _, t in self.sent if t == task) + waiting, deadline, next(self.seq), task, mkey, int(est_tokens)]
        heapq.heappush(self.queue, me)
        try:
            waited = False
            while True:
                now = self.clock()
                self._trim(now)
                if self.quiet_from is None:
                    self.quiet_from = now
                ready, rpm_blocked = self._ready_at(now, est_tokens, mkey)
                if rpm_blocked and not waited and now >= self.paused_until(mkey):
                    waited, self.bound = True, self.bound + 1
                if now >= deadline or ready >= deadline:
                    raise OutOfTime()
                if ready <= now:
                    first_ok = next((e for e in sorted(self.queue) if self._ready_at(now, e[5], e[4])[0] <= now), None)
                    if first_ok is me:
                        self.sent.append((now, task))
                        entry = None
                        if est_tokens > 0:
                            entry = [now, int(est_tokens), task, mkey]
                            self.tokens_sent.append(entry)
                        return entry
                await self.sleep(min(max(ready - now, 0.03), 0.4))
        finally:
            self.queue.remove(me)
            heapq.heapify(self.queue)

    def reconcile(self, entry, actual_tokens: int) -> None:
        if isinstance(entry, list) and len(entry) >= 2:
            entry[1] = max(0, int(actual_tokens))

    def ok(self, model: str = "") -> None:
        if mk := model_key(model):
            self.model_rejects[mk] = 0
        self.rejects = self.failures = 0
        self.streak += 1
        now = self.clock()
        if self.streak >= self.RECOVER and self.rpm < self.top:
            self.rpm, self.streak = self.rpm + 1, 0
        elif self.top <= self.rpm < self.ceiling and self.bound >= 3 and self.quiet_from is not None and now - self.quiet_from >= self.hold:
            self.rpm, self.quiet_from, self.bound = self.rpm + 1, now, 0

    def rejected(self, retry_after: float | None, short: bool = False, model: str = "") -> None:
        now, wall, mk = self.clock(), self.wall(), model_key(model)
        if mk:
            cur_pause = self.paused_until(mk)
            if short or (retry_after is not None and retry_after <= 4.0):      # 429 ngắn theo model: chờ ngắn, không hạ RPM chung
                wait = max(retry_after or 0.0, random.uniform(2.0, 4.0))
                self.model_pause_until[mk] = max(self.model_pause_until.get(mk, 0.0), now + wait)
                return
            if now < cur_pause:
                return
            mr = self.model_rejects.get(mk, 0) + 1
            self.model_rejects[mk] = mr
            self.failures += 1
            self.streak = 0
            wait = 60 - wall % 60 + 60 * min(max(0, mr - 2), 3)
            if retry_after is not None:
                wait = retry_after + 30 * min(mr - 1, 4)
            self.model_pause_until[mk] = now + wait + random.uniform(1.0, 3.0)
            return
        if short or (retry_after is not None and retry_after <= 4.0):      # 429 do đồng thời hoặc Retry-After ngắn: chờ ngắn, không hạ RPM hay đóng băng cả phút
            wait = max(retry_after or 0.0, random.uniform(2.0, 4.0))
            self.pause_until = max(self.pause_until, now + wait)
            return
        if now < self.pause_until:                                           # nhiều 429 của cùng một đợt chỉ tính một lần
            return
        self.rejects += 1
        self.failures += 1
        self.streak = 0
        if self.rpm > self.top:                                              # bị chặn lúc đang nới: lùi một bậc, lần sau đợi lâu gấp đôi
            self.rpm, self.hold = self.rpm - 1, min(self.hold * 2, 1200.0)
        elif self.rejects > 1:
            self.rpm = max(self.floor, self.rpm - 1)
        self.quiet_from, self.bound = now, 0
        wait = 60 - wall % 60 + 60 * min(max(0, self.rejects - 2), 3)        # đầu phút sau; từ lần thứ ba liên tiếp thì bỏ thêm trọn phút
        if retry_after is not None:
            wait = retry_after + 30 * min(self.rejects - 1, 4)
        self.pause_until = now + wait + random.uniform(1.0, 3.0)

    def failed(self) -> None:
        self.failures += 1
        self.streak = 0
        if self.failures >= 6:                                               # ngắt mạch: gateway đang hỏng
            self.pause_until = max(self.pause_until, self.clock() + 45)
            self.failures = 3


_ORIG_REJECTED = Limiter.rejected


def _call_rejected(lim: Limiter, ra: float | None, short: bool, model: str = "") -> None:
    if getattr(lim.rejected, "__func__", None) is _ORIG_REJECTED:
        lim.rejected(ra, short=short, model=model)
        return
    try:
        params = inspect.signature(lim.rejected).parameters
        var_kw = any(p.kind is inspect.Parameter.VAR_KEYWORD for p in params.values())
    except (TypeError, ValueError):
        params, var_kw = {}, False
    kw = {}
    if short and ("short" in params or var_kw):
        kw["short"] = True
    if model and ("model" in params or var_kw):
        kw["model"] = model
    lim.rejected(ra, **kw)


class Budget:
    """Trần token (0 = không đặt). Giữ chỗ trước khi gửi, quyết toán khi có kết quả. Bản này nằm trong bộ nhớ của tiến trình."""

    def __init__(self, cap: int = 0):
        self.cap, self.used, self.held = cap, 0, 0

    def hold(self, n: int, note: str = ""):
        """Giữ `n` token và trả về phiếu; ném BudgetStop nếu không còn chỗ. Không giữ được thì không được gửi request."""
        if self.cap and self.used + self.held + n > self.cap:
            raise BudgetStop(f"token cap {self.cap} reached: used {self.used}, in flight {self.held}, next request {n}")
        self.held += n
        return n

    def settle(self, ticket, confirmed: int, unsure: int = 0) -> None:
        self.held -= ticket
        self.used += confirmed + unsure


_limiter: Limiter | None = None
_budget: Budget | None = None
_sem: asyncio.Semaphore | None = None
_sems: dict[int, tuple[asyncio.AbstractEventLoop, asyncio.Semaphore]] = {}
_speeds: deque[float] = deque(maxlen=12)                                     # token ra mỗi giây của các câu trả lời gần nhất trong tiến trình


def patience(tokens: int, low: float, high: float) -> float:
    """Số giây đáng chờ một câu trả lời dài cỡ `tokens` trước khi coi là treo, theo tốc độ sinh chữ đo được gần đây (có đêm gateway chậm gấp đôi)."""
    if not _speeds:
        speed = 100.0
    elif len(_speeds) == 1:
        speed = min(100.0, _speeds[0])
    else:
        speed = statistics.median(_speeds)
    return max(low, min(high, 8 + tokens / speed))


def limiter() -> Limiter:
    global _limiter
    if _limiter is None:
        rpm = int(os.environ.get("HARNESS_RPM", "28"))
        ceiling = int(os.environ.get("HARNESS_RPM_MAX", os.environ.get("HARNESS_RPM", "28")))
        tpm = int(os.environ.get("HARNESS_TPM", "280000"))
        model_tpm = {
            "v-pro": int(os.environ.get("HARNESS_TPM_PRO", "76000")),
            "v-swift": int(os.environ.get("HARNESS_TPM_SWIFT", "95000")),
            "v-flash": int(os.environ.get("HARNESS_TPM_FLASH", "114000")),
        }
        _limiter = Limiter(rpm=rpm, ceiling=ceiling, tpm=tpm, model_tpm=model_tpm)
    return _limiter


def conc_semaphore() -> asyncio.Semaphore:
    """Giới hạn số lời gọi HTTP đồng thời tới gateway (mặc định 5 theo luật Vòng 2)."""
    if _sem is not None:
        return _sem
    n = max(1, int(os.environ.get("HARNESS_CONC", "5")))
    loop = asyncio.get_running_loop()
    cur = _sems.get(id(loop))
    if cur is None or cur[0] is not loop or cur[0].is_closed():
        _sems.clear()
        cur = (loop, asyncio.Semaphore(n))
        _sems[id(loop)] = cur
    return cur[1]


def budget() -> Budget:
    global _budget
    if _budget is None:
        _budget = Budget(int(os.environ.get("HARNESS_TOKEN_CAP", "0")))
    return _budget


def model_names(extra: str = "") -> list[str]:
    """Các tên model được cấp, theo VNPTAI_MODELS, không viết cứng tên. `extra`: tên mà Harbor truyền cho lượt, chỉ dùng khi biến môi trường trống."""
    names = [n.strip().strip("\"'") for n in re.split(r"[,;\n]", os.environ.get("VNPTAI_MODELS", ""))]
    return list(dict.fromkeys(n for n in names if n)) or [n for n in [extra.strip()] if n]


def pick_model(short: str, names: list[str], given: str = "") -> str:
    """Tên đầy đủ của model `short` ("v-pro"). Thử lần lượt: đúng phần sau dấu /, giống khi bỏ dấu ngăn cách, có chứa (vnpt-v-pro-1). Không có hay có từ hai tên khác nhau
    thì báo lỗi cấu hình thay vì lấy đại một model khác; `given`, tên mà Harbor truyền cho lượt, phân định khi nó là một trong các tên đó."""
    key = lambda x: re.sub(r"[^a-z0-9]", "", x.lower())
    last = lambda n: n.rstrip("/").split("/")[-1]
    for same in (lambda n: last(n) == short, lambda n: key(last(n)) == key(short), lambda n: key(short) in key(last(n))):
        hit = [n for n in names if same(n)]
        if len(hit) == 1 or given in hit:
            return given if given in hit else hit[0]
        if hit:
            raise ModelConfigError(f"{short!r} matches several names in VNPTAI_MODELS: {', '.join(hit)}")
    raise ModelConfigError(f"no model {short!r} in VNPTAI_MODELS: {', '.join(names) or '(empty)'}")


def estimate_tokens(messages: list, tools: list | None = None) -> int:
    chars = img = 0
    for m in messages:
        c = m.get("content")
        for p in c if isinstance(c, list) else [{"type": "text", "text": c or ""}]:
            if p["type"] == "text":
                chars += len(p["text"])
            else:
                img += 1000
        chars += len(m.get("reasoning_content") or "")
        if m.get("tool_calls"):
            chars += len(json.dumps(m["tool_calls"], ensure_ascii=False))
    chars += len(json.dumps(tools or "", ensure_ascii=False))
    return int(chars / 2.8) + img + 120


def retry_after(headers) -> float | None:
    """Số giây gateway bảo chờ, dạng số hoặc dạng ngày giờ; None nếu không nói."""
    v = (headers.get("retry-after") or "").strip()
    try:
        return max(0.0, float(v))
    except ValueError:
        pass
    try:
        return max(0.0, parsedate_to_datetime(v).timestamp() - time.time())
    except (TypeError, ValueError):
        return None


class LLM:
    """Client của một nhiệm vụ. `on_call` nhận một dict cho mỗi lần gửi, kể cả lần lỗi."""

    MAX_429 = 6               # số lần bị 429 tối đa của một lời gọi
    MAX_OTHER = 4             # số lần thử tối đa khi request treo hoặc câu trả lời rỗng
    MAX_DOWN = 14             # mất kết nối, 502-504: chờ gateway sống lại gần tới hết giờ của lượt, thay vì bỏ lượt sau vài giây
    NO_QUOTA = re.compile(r"quota|credit|budget|billing|insufficient|hết hạn mức", re.I)     # 429 vì hết token: gửi lại vô ích
    CONC_429 = re.compile(r"concurren|simultaneous|in[- ]flight|parallel|too many active", re.I)
    TPM_429 = re.compile(r"\btpm\b|tokens?\s*(per|/)\s*min|token rate|token limit", re.I)
    RPM_429 = re.compile(r"\brpm\b|requests?\s*(per|/)\s*min|request rate", re.I)

    def __init__(self, base_url: str, api_key: str, task: str, on_call=None, model_id: str = ""):
        self.client = openai.AsyncOpenAI(base_url=base_url, api_key=api_key, max_retries=0, timeout=120)
        self.task, self.on_call = task, on_call or (lambda row: None)
        self.names, self.given = model_names(model_id), model_id.strip()
        self.good = 0                                    # số lời gọi đã thành công: khóa và tên model chắc chắn từng dùng được
        self.pending: openai.APIError | None = None      # lỗi gateway gần nhất chưa được một lời gọi thành công nào xóa
        self.pending_since = 0.0                         # lúc chuỗi lỗi đó bắt đầu

    def _fail(self, e: openai.APIError) -> None:
        if self.pending is None:
            self.pending_since = time.monotonic()
        self.pending = e

    async def close(self) -> None:
        await self.client.close()

    def resolve(self, short: str) -> str:
        return pick_model(short, self.names, self.given)

    @staticmethod
    def _checked(r):
        """Câu trả lời 200 mà nơi gọi dùng được: có message, số token là số hoặc không có. Trang HTML, JSON cụt, null hay thiếu trường thành EmptyReply để được gửi lại như mọi lỗi khác của gateway."""
        c = getattr(r, "choices", None)
        m = getattr(c[0], "message", None) if isinstance(c, list) and c else None
        if m is None:
            raise EmptyReply(f"HTTP 200 without a model message: {str(r)[:120]!r}")
        u = getattr(r, "usage", None)
        r.usage = u if all(isinstance(getattr(u, k, None), int) for k in ("prompt_tokens", "completion_tokens")) else None
        for o, k in ((r, "id"), (r, "model"), (c[0], "finish_reason"), (m, "content"), (m, "tool_calls")):
            if not hasattr(o, k):
                setattr(o, k, None)
        m.content = m.content if isinstance(m.content, str) or m.content is None else json.dumps(m.content, ensure_ascii=False)
        m.tool_calls = [t for t in m.tool_calls or [] if isinstance(getattr(getattr(t, "function", None), "name", None), str)] or None
        return r

    async def chat(self, model: str, messages: list, *, deadline: float, tools: list | None = None, think: str = "off",
                   max_tokens: int = 4096, temperature: float | None = None, tool_choice: str | None = None,
                   role: str = "main", attempts: int | None = None,
                   hang_cuts: tuple = (70.0, 110.0), timeout_tries: int | None = None):
        """`hang_cuts`: số giây chờ ở lần gửi thứ nhất, thứ hai... tính theo số lần đã treo, không tính các lần 429; hết danh sách thì dùng số cuối.
        Đo V1: câu trả lời tốt chậm nhất mất 42 giây, request quá mốc là treo và gửi lại thường được ngay; nhiệt độ được nâng để tránh lặp suy luận
        lòng vòng. `attempts`, `timeout_tries` chỉ giới hạn lỗi và treo, không giới hạn số lần bị 429."""
        name = self.resolve(model)
        body: dict = {"model": name, "messages": messages, "max_tokens": max_tokens, "stream": False}
        body["temperature"] = temperature if temperature is not None else (0.6 if think != "off" else 0.2)
        if "pro" in model:                                                   # cách bật suy luận theo loại model đã yêu cầu, không theo cách đội cấp key đặt tên
            if think != "off":
                body["reasoning_effort"] = think if think in ("low", "medium", "xhigh") else "medium"
        else:
            body["extra_body"] = {"chat_template_kwargs": {"enable_thinking": think != "off"}}
        if tools:
            body["tools"] = tools
            body["tool_choice"] = tool_choice or "auto"
        lim, bud, sem = limiter(), budget(), conc_semaphore()
        guess = estimate_tokens(messages, tools)
        rejected = other = attempt = hangs = 0
        while True:
            attempt += 1
            asked = time.monotonic()
            rem_sem = (deadline - 5) - asked
            if rem_sem <= 0:
                raise OutOfTime()
            sem_acquired = False
            try:
                async with asyncio.timeout(rem_sem):
                    await sem.acquire()
                    sem_acquired = True
            except TimeoutError:
                if sem_acquired:
                    sem.release()
                raise OutOfTime() from None
            timed_out = False
            held_budget = False
            ticket = sure = unsure = 0
            tok_entry = None
            backoff_n = 0
            try:
                tok_entry = await lim.acquire(self.task, deadline - 5, guess, model=model)
                ticket = bud.hold(guess + max_tokens, f"{self.task}:{role}")
                held_budget = True
                t0 = time.monotonic()
                row = {"ts": datetime.now(timezone.utc).isoformat(timespec="milliseconds"), "role": role, "model": name, "think": think,
                       "attempt": attempt, "rpm": lim.rpm, "est": guess, "wait": round(t0 - asked, 2)}
                try:
                    cut = max(5.0, min(hang_cuts[min(hangs, len(hang_cuts) - 1)], deadline - t0))
                    r = await asyncio.wait_for(self.client.chat.completions.create(**body, timeout=httpx.Timeout(cut, connect=min(cut, 10.0))), cut + 3)      # timeout của SDK tính từng lần đọc; đây là trần của cả lời gọi
                    unsure = guess
                    u = getattr(self._checked(r), "usage", None)
                    sure, unsure = (u.prompt_tokens + u.completion_tokens, 0) if u else (0, guess)
                except openai.APIStatusError as e:
                    code = e.status_code
                    if code in (400, 401, 403, 404, 429, 502, 503, 504):
                        lim.reconcile(tok_entry, 0)
                    unsure = 0 if code in (400, 401, 403, 404) else guess       # 429, 5xx: gateway không nói có trừ quota không
                    head = {k: v for k, v in e.response.headers.items() if "retry" in k.lower() or "ratelimit" in k.lower()}
                    self.on_call(row | {"status": code, "error": str(e)[:300], "sec": round(time.monotonic() - t0, 2),
                                        "unverified_tokens": unsure, **({"headers": head} if head else {})})
                    if code == 429:
                        self._fail(e)
                        rejected += 1
                        ra = retry_after(e.response.headers)
                        err_s = str(e)
                        is_conc = bool(self.CONC_429.search(err_s))
                        is_short = is_conc or (ra is not None and ra <= 4.0)
                        is_global_rpm = is_conc or bool(self.RPM_429.search(err_s)) or (
                            not self.TPM_429.search(err_s) and len(lim.sent) >= max(1, lim.rpm - 1)
                        )
                        _call_rejected(lim, ra, is_short, "" if is_global_rpm else model)
                        if rejected >= (2 if self.NO_QUOTA.search(err_s) else self.MAX_429):
                            raise
                    elif code == 400 and any(k in str(e).lower() for k in ("context", "too long", "maximum", "length", "ngữ cảnh")):
                        raise ContextOverflow(str(e)[:300]) from e
                    elif code >= 500:
                        self._fail(e)
                        other += 1
                        lim.failed()
                        if other >= (attempts or (2 if code == 500 else self.MAX_DOWN)):       # 500 có thể do tham số: để nơi gọi sửa request
                            raise
                        backoff_n = other
                    else:
                        raise
                except (EmptyReply, json.JSONDecodeError, openai.APIResponseValidationError) as e:
                    unsure = guess
                    e = e if isinstance(e, EmptyReply) else EmptyReply(f"HTTP 200 with an unreadable body: {type(e).__name__}")
                    self.on_call(row | {"status": None, "error": f"EmptyReply: {e}", "sec": round(time.monotonic() - t0, 2), "unverified_tokens": unsure})
                    other += 1
                    lim.failed()
                    if other >= (attempts or self.MAX_OTHER):
                        raise e
                    backoff_n = other
                except (openai.APIConnectionError, asyncio.TimeoutError) as e:   # gồm cả APITimeoutError
                    if not isinstance(e, openai.APIConnectionError):
                        e = openai.APITimeoutError(request=httpx.Request("POST", str(self.client.base_url)))
                    unsure = guess
                    self.on_call(row | {"status": None, "error": f"{type(e).__name__}: {e}"[:300], "sec": round(time.monotonic() - t0, 2),
                                        "unverified_tokens": unsure})
                    err = e if type(e) is openai.APIConnectionError else openai.APIConnectionError(message=f"{type(e).__name__}: {e}", request=e.request)
                    self._fail(err)
                    other += 1
                    lim.failed()
                    slow = isinstance(e, openai.APITimeoutError) and type(e.__cause__).__name__ != "ConnectTimeout"      # không nối được máy chủ là mất mạng, không phải treo; so bằng tên vì SDK mới dùng httpx2 thay cho httpx
                    if not slow:
                        lim.reconcile(tok_entry, 0)
                    timed_out = slow
                    hangs += slow
                    if other >= (timeout_tries if slow and timeout_tries else attempts or (self.MAX_OTHER if slow else self.MAX_DOWN)):
                        raise err from e
                    if slow:                                                     # đã chờ đủ lâu: gửi lại ngay
                        body["temperature"] = min(1.0, body["temperature"] + 0.3)
                    else:
                        backoff_n = other
                except asyncio.CancelledError:                                   # Harbor ngắt lượt khi đang chờ: request đã gửi, coi như đã tốn
                    unsure = guess
                    self.on_call(row | {"status": None, "error": "Cancelled", "sec": round(time.monotonic() - t0, 2), "unverified_tokens": unsure})
                    raise
                else:
                    if u:
                        lim.reconcile(tok_entry, u.prompt_tokens + u.completion_tokens)
                    self.pending, self.good = None, self.good + 1
                    lim.ok(model)
                    if u and u.completion_tokens >= 80:
                        _speeds.append(u.completion_tokens / max(0.5, time.monotonic() - t0 - 1.5))
                    self.on_call(row | {"status": 200, "id": r.id, "sec": round(time.monotonic() - t0, 2), "finish": r.choices[0].finish_reason,
                                        "prompt": u.prompt_tokens if u else None, "completion": u.completion_tokens if u else None,
                                        "unverified_tokens": 0 if u else guess})
                    return r
                finally:
                    if held_budget:
                        bud.settle(ticket, sure, unsure)
            finally:
                try:
                    if timed_out:
                        rem = max(0.0, deadline - time.monotonic() - 5)
                        if rem > 0:
                            await asyncio.sleep(min(1.5, rem))
                finally:
                    sem.release()
            if backoff_n:
                await self._backoff(backoff_n, deadline)

    @staticmethod
    async def _backoff(n: int, deadline: float) -> None:
        await asyncio.sleep(max(0.0, min(random.uniform(1, 3) * 2 ** (n - 1), random.uniform(20, 30), deadline - time.monotonic() - 6)))
