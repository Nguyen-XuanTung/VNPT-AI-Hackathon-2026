"""Lời gọi model qua gateway của BTC: một bộ điều tiết theo đúng hạn mức công bố, nhận câu trả lời theo luồng, một tầng gửi lại, trần token, sổ usage.

SDK openai được đặt max_retries=0, nên đây là nơi duy nhất quyết định gửi lại.

Hạn mức (FAQ Q13-Q19, Submission Guide mục 6.3): token mỗi phút tính riêng từng model, số request mỗi phút và số request đồng thời tính chung cả ba.
Private cấp hạn mức cho từng nhiệm vụ, Public cấp cho cả khóa của đội. Mặc định là Private; khi chạy Public đội tự đặt HARNESS_PROFILE=public. Không đoán từ đề.
"""
from __future__ import annotations

import asyncio
import base64
import itertools
import json
import os
import random
import re
import struct
import time
from collections import Counter, defaultdict, deque
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from types import SimpleNamespace as NS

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


PROFILES = {"private": {"rpm": 30, "slots": 5, "tpm": {"flash": 120_000, "swift": 100_000, "pro": 80_000}},
            "public": {"rpm": 20, "slots": 5, "tpm": {"flash": 80_000, "swift": 66_700, "pro": 53_300}}}
CONTEXT = {"flash": 128_000, "swift": 64_000, "pro": 64_000}


def kind_of(model: str) -> str:
    return next((k for k in ("flash", "swift") if k in model.lower()), "pro")


class Gate:
    """Cho request đi khi còn chỗ theo cả ba hạn mức; mọi lần gửi, kể cả gửi lại, đều đi qua đây.

    Gateway đặt lại sổ theo phút đồng hồ (Q16; đo trên 1.500 request: dịch đồng hồ 0,5 đến 1 giây thì khớp nhất). Sổ ở đây chỉ thấy phần của tiến trình này. Vì vậy chỉ chờ khi chính
    mình đã dùng hết phần của phút; còn chỗ thì cứ gửi, và một lần 429 bất ngờ (đồng đội dùng chung khóa) thì chờ sang phút sau. Gateway chỉ trả "Rate limit exceeded", không nói hết loại nào,
    nên loại được suy từ sổ: hết token của model nào thì chỉ model đó chờ, hết request thì cả ba chờ, hết chỗ đồng thời thì chờ chỗ."""

    EDGE = 1.0                # giây sau đầu phút mới coi là sang phút, vì hai đồng hồ lệch nhau
    GAP = 0.15                # giây tối thiểu giữa hai lần gửi
    SIDE = 4                  # việc phụ (đọc trang, khảo sát) không được chiếm hết chỗ đồng thời

    def __init__(self, profile: str = "private", clock=time.monotonic, wall=time.time, sleep=asyncio.sleep):
        p = PROFILES[profile]
        self.profile, self.rpm, self.slots, self.tpm = profile, p["rpm"], p["slots"], p["tpm"]
        self.clock, self.wall, self.sleep = clock, wall, sleep
        self.minute, self.sent, self.used = None, 0, Counter()             # sổ của phút hiện tại
        self.active, self.side, self.last = 0, 0, -1e9
        self.pause, self.rejects, self.failures = defaultdict(float), Counter(), 0
        self.queue: list[tuple[int, str, bool]] = []
        self.seq = itertools.count()

    def _roll(self) -> None:
        m = int((self.wall() - self.EDGE) // 60)
        if m != self.minute:
            self.minute, self.sent, self.used = m, 0, Counter()

    def to_next_minute(self) -> float:
        return 60 - (self.wall() - self.EDGE) % 60

    def wait_for(self, kind: str) -> float:
        """Số giây phải chờ trước khi gửi được cho model này, theo những gì đang biết."""
        self._roll()
        w = max(0.0, self.pause[kind] - self.clock(), self.pause["all"] - self.clock())
        return max(w, self.to_next_minute()) if self.sent >= self.rpm or self.used[kind] >= 0.97 * self.tpm[kind] else w

    async def acquire(self, kind: str, est: int, deadline: float, side: bool = False) -> dict:
        me = (next(self.seq), kind, side)
        self.queue.append(me)
        try:
            while True:
                now, w = self.clock(), self.wait_for(kind)
                if now >= deadline or now + w >= deadline:
                    raise OutOfTime()
                if (w <= 0 and self.active < self.slots and not (side and self.side >= self.SIDE) and now - self.last >= self.GAP
                        and not any(k == kind and n < me[0] and not (s and self.side >= self.SIDE) for n, k, s in self.queue)):
                    self.active, self.side, self.last, self.sent = self.active + 1, self.side + side, now, self.sent + 1
                    self.used[kind] += est
                    return {"kind": kind, "est": est, "minute": self.minute, "side": side, "at": self.active}
                await self.sleep(min(max(w, 0.03), 0.25))
        finally:
            self.queue.remove(me)

    def release(self, t: dict, prompt: int = 0, completion: int = 0, refused: bool = False) -> None:
        """Trả chỗ và thay số ước lượng bằng số thật. Câu trả lời xong ở phút sau thì phần sinh ra được tính vào phút sau."""
        self.active, self.side = self.active - 1, self.side - t["side"]
        self._roll()
        if t["minute"] == self.minute:
            self.used[t["kind"]] += (0 if refused else (prompt or t["est"]) + completion) - t["est"]
        else:
            self.used[t["kind"]] += completion

    def ok(self, kind: str) -> None:
        self.rejects[kind] = self.failures = 0

    def rejected(self, kind: str, after: float | None, at: int = 0) -> str:
        """Ghi nhận một lần 429, trả loại suy được. Hạn mức đặt lại mỗi phút, nên Retry-After dài hơn một phút (hay tính bằng mili giây) không được làm hết giờ của lượt."""
        self._roll()
        now = self.clock()
        why = "tpm" if self.used[kind] >= 0.6 * self.tpm[kind] else "rpm" if self.sent >= 0.8 * self.rpm else "slots" if at >= self.slots else "unknown"
        if now < self.pause[kind]:                                           # nhiều 429 của cùng một đợt chỉ tính một lần
            return why
        self.rejects[kind] += 1
        n = self.rejects[kind]
        wait = min(after, 65.0) if after is not None else random.uniform(2, 4) if why == "slots" and n < 3 else min(10.0, self.to_next_minute()) if why == "unknown" and n < 2 else max(3.0, self.to_next_minute())
        wait += random.uniform(0.3, 1.5) + 15 * min(max(0, n - 2), 3)
        self.pause[kind] = now + wait
        if why == "rpm" or why == "unknown" and n > 1:                       # có thể là hạn mức chung: cả ba cùng chờ
            self.pause["all"] = max(self.pause["all"], now + wait)
        return why

    def failed(self) -> None:
        self.failures += 1
        if self.failures >= 6:                                               # ngắt mạch: gateway đang hỏng
            self.pause["all"], self.failures = max(self.pause["all"], self.clock() + 20), 3


class Budget:
    """Trần token (0 = không đặt). Giữ chỗ trước khi gửi, quyết toán khi có kết quả. Nằm trong bộ nhớ của tiến trình."""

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


_gate: Gate | None = None
_budget: Budget | None = None
_speeds: dict[str, deque] = defaultdict(lambda: deque(maxlen=12))            # token ra mỗi giây của các câu trả lời gần nhất, theo model


async def reach(url: str, seconds: float = 75.0, need: int = 3, quick: float = 1.5) -> float:
    """Chờ đường tới gateway thông: `need` lần liền nối TCP được trong `quick` giây. Chỉ mở rồi đóng kết nối, không gửi request, không tốn token.
    Gọi trước khi đồng hồ của lượt chạy, để một lúc mất mạng không ăn vào 600 giây làm bài. Trả số giây đã chờ; quá `seconds` thì thôi, lượt cứ bắt đầu."""
    u, t0, good = httpx.URL(url), time.monotonic(), 0
    if not u.host or any(os.environ.get(k) or os.environ.get(k.lower()) for k in ("HTTPS_PROXY", "HTTP_PROXY", "ALL_PROXY")):      # đi qua proxy thì nối thẳng không nói lên điều gì
        return 0.0
    while good < need and time.monotonic() - t0 < seconds:
        try:
            _, w = await asyncio.wait_for(asyncio.open_connection(u.host, u.port or (443 if u.scheme == "https" else 80)), quick)
            w.close()
            good += 1
        except (OSError, asyncio.TimeoutError):
            good = 0
            await asyncio.sleep(1.0)
    return round(time.monotonic() - t0, 1)


def patience(tokens: int, low: float, high: float, kind: str = "pro") -> float:
    """Số giây đáng chờ một câu trả lời dài cỡ `tokens` trước khi coi là treo, theo tốc độ sinh chữ đo được gần đây (có đêm gateway chậm gấp đôi)."""
    v = sorted(_speeds[kind])
    return max(low, min(high, 8 + tokens / (v[len(v) // 2] if len(v) >= 4 else 100.0)))


def gate() -> Gate:
    global _gate
    if _gate is None:
        _gate = Gate(os.environ.get("HARNESS_PROFILE", "private").strip().lower() or "private")
    return _gate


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


def picture_tokens(url: str) -> int:
    """Khoảng 1 token cho mỗi 1.024 điểm ảnh (API v1.2 mục 3.4); kích thước đọc từ đầu tệp PNG hay JPEG."""
    try:
        b = base64.b64decode(url.partition(",")[2][:4000])
        if b[:2] == b"\xff\xd8":                                             # JPEG: đi qua các đoạn tới đoạn SOF
            i = 2
            while not 0xC0 <= b[i + 1] <= 0xC3:
                i += 2 + struct.unpack(">H", b[i + 2:i + 4])[0]
            h, w = struct.unpack(">HH", b[i + 5:i + 9])
        else:
            w, h = struct.unpack(">II", b[16:24])
        return max(64, min(4000, w * h // 1024))
    except (ValueError, struct.error, IndexError):
        return 1000


def heft(messages: list) -> float:
    """Số MB ảnh trong lời gọi."""
    return sum(len(p["image_url"]["url"]) for m in messages if isinstance(m.get("content"), list) for p in m["content"] if p["type"] == "image_url") / 1e6


def estimate_tokens(messages: list, tools: list | None = None) -> int:
    chars = img = 0
    for m in messages:
        c = m.get("content")
        for p in c if isinstance(c, list) else [{"type": "text", "text": c or ""}]:
            if p["type"] == "text":
                chars += len(p["text"])
            else:
                img += picture_tokens(p["image_url"]["url"])
        chars += len(m.get("reasoning_content") or "")
        if m.get("tool_calls"):
            chars += len(json.dumps(m["tool_calls"], ensure_ascii=False))
    chars += len(json.dumps(tools or "", ensure_ascii=False))
    return int(chars / 2.9) + img + 120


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


_mute: list[str] = []                                                        # các lần chưa có mẩu nào mà đã hết giờ chờ
_live: dict[str, bool] = {}                                                  # model nào đã thấy trả lời theo luồng thật (chữ đến dần), theo từng model
FOREIGN = ("httpx", "httpx2", "httpcore", "httpcore2", "h11", "h2", "anyio", "ssl")


class LLM:
    """Client của một nhiệm vụ. `on_call` nhận một dict cho mỗi lần gửi, kể cả lần lỗi."""

    TRIES = 4                 # số lần thử tối đa khi request treo hoặc câu trả lời rỗng, nếu nơi gọi không đặt
    DOWN = 14                 # mất kết nối, 5xx: chờ gateway sống lại gần tới hết giờ của lượt
    FIRST = (20.0, 30.0, 45.0)       # giây chờ mẩu đầu ở lần gửi thứ nhất, thứ hai... khi đã biết luồng là thật
    HEAVY = 4.0               # cộng vào mốc chờ mẩu đầu cho mỗi MB ảnh phải gửi lên: đường gửi của máy chạy vòng 1 chậm
    QUIET = 20.0              # giây im lặng tối đa giữa hai mẩu; đo trên 516 câu trả lời: 99% dưới 12 giây, dài nhất 16
    NO_QUOTA = re.compile(r"quota|credit|budget|billing|insufficient|hết hạn mức", re.I)     # 429 vì hết token của ngày: gửi lại vô ích

    def __init__(self, base_url: str, api_key: str, task: str, on_call=None, model_id: str = ""):
        self.client = openai.AsyncOpenAI(base_url=base_url, api_key=api_key, max_retries=0, timeout=120)
        self.secret = api_key or "\0"                    # khóa không bao giờ được vào nhật ký, kể cả khi gateway nhắc lại nó trong lời báo lỗi
        self.task, self.on_call = task, on_call or (lambda row: None)
        self.names, self.given = model_names(model_id), model_id.strip()
        self.good = 0                                    # số lời gọi đã thành công: khóa và tên model chắc chắn từng dùng được
        self.last: Exception | None = None               # lỗi gần nhất của gateway, None sau một lời gọi thành công
        self.stream = os.environ.get("HARNESS_STREAM", "1") != "0"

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

    @staticmethod
    def _whole(s: str) -> bool:
        try:
            return isinstance(json.loads(s), dict)
        except ValueError:
            return False

    async def _once(self, body: dict, kind: str, cut: float, hangs: int, end: float, row: dict):
        """Gửi một lần. `cut`: giây chờ trọn câu trả lời khi chưa biết luồng có thật hay không. Quá mốc thì ném TimeoutError."""
        t0 = time.monotonic()
        wait = httpx.Timeout(max(5.0, end - t0), connect=10.0)
        if not self.stream:
            return self._checked(await asyncio.wait_for(self.client.chat.completions.create(**body, stream=False, timeout=wait), cut))
        live = _live.get(kind)                                               # cổng trung gian có thể gom cả câu trả lời rồi mới chuyển: khi đó mẩu đầu đến cùng lúc với mẩu cuối
        first, quiet = self.FIRST[min(hangs, len(self.FIRST) - 1)] + self.HEAVY * min(8.0, heft(body["messages"])), self.QUIET
        if not live:                                                         # model chưa trả lời lần nào: tin là luồng thật (đã đo trên gateway của BTC), trừ khi đã có lần im lặng mà chưa model nào cho thấy điều đó
            hope = live is None and (any(_live.values()) if _live else not _mute)
            first, quiet = (min(cut, first), min(cut, quiet)) if hope else (cut, cut)
        end = min(end, t0 + (1.7 * cut if live else cut + 25))                # chữ có đến đều mà quá chậm thì cũng coi là treo: chừa giờ cho lần gửi lại
        within = lambda aw, s: asyncio.wait_for(aw, max(0.1, min(s, end - time.monotonic())))
        try:
            s = await within(self.client.chat.completions.create(**body, stream=True, stream_options={"include_usage": True}, timeout=wait), first)
        except asyncio.TimeoutError:
            _mute.append(kind)
            raise
        try:
            if "json" in s.response.headers.get("content-type", ""):         # cổng bỏ qua yêu cầu nhận theo luồng: thân là một câu trả lời trọn
                _live[kind] = False
                return self._checked(json.loads(await within(s.response.aread(), cut) or b"null", object_hook=lambda d: NS(**d)))
            it, text, thought, calls, last = s.__aiter__(), [], [], [], None
            r, seen, gap, n = NS(id=None, model=None, usage=None), None, 0.0, 0
            why = None
            while True:
                now = time.monotonic()
                if now >= end and why is None:                               # các mẩu đến dồn dập cũng không được vượt mốc
                    raise asyncio.TimeoutError()
                try:
                    c = await within(it.__anext__(), 3 if why else first - (now - t0) if not seen else self.QUIET if n >= 8 and last - seen > 2 else quiet)
                except StopAsyncIteration:
                    break
                except Exception as e:
                    if why:                                                  # câu trả lời đã trọn, chỉ phần đuôi (số token, [DONE]) bị mất
                        break
                    if not seen and isinstance(e, asyncio.TimeoutError):
                        _mute.append(kind)
                    raise
                now, n = time.monotonic(), n + 1
                row["chunks"] = n
                r.id, r.model, r.usage = getattr(c, "id", None) or r.id, getattr(c, "model", None) or r.model, getattr(c, "usage", None) or r.usage
                for ch in (getattr(c, "choices", None) or [])[:1]:
                    d, why = ch.delta, ch.finish_reason or why
                    new = getattr(d, "tool_calls", None) or []
                    idea = getattr(d, "reasoning_content", None) or getattr(d, "reasoning", None)      # có cổng đặt tên khác cho phần suy luận
                    if d is None or not (d.content or idea or new):
                        continue
                    gap, seen, last = max(gap, now - last) if last else gap, seen or now, now
                    row["ttft"], row["gap"] = round(seen - t0, 2), round(gap, 2)
                    text.append(d.content or "")
                    thought.append(idea if isinstance(idea, str) else "")
                    for t in new:
                        f, end_call = t.function, calls[-1] if calls else None
                        if isinstance(t.index, int):
                            at = t.index
                        else:                                                # cổng không đánh số: mã khác, hoặc có tên khi lệnh trước đã trọn, là lệnh mới
                            fresh = end_call and (t.id != end_call.id if t.id and end_call.id else bool(f and f.name) and self._whole(end_call.function.arguments))
                            at = end_call.index + bool(fresh) if end_call else 0
                        old = next((x for x in reversed(calls) if x.index == at), None)
                        if old is None or t.id and old.id and t.id != old.id:            # có cổng đánh số 0 cho mọi lệnh: mã lệnh mới là lệnh mới
                            old = NS(index=at, id=t.id, function=NS(name="", arguments=""))
                            calls.append(old)
                        old.id = old.id or t.id
                        if f is not None:
                            old.function.name += f.name if f.name and f.name != old.function.name else ""      # có cổng lặp lại tên ở mọi mẩu
                            old.function.arguments += f.arguments or ""
            end_ = time.monotonic()
            if why is None:                                                  # luồng đứt giữa chừng: phần đã nhận không được dùng
                raise EmptyReply("the stream ended before the reply was finished")
            if seen and n >= 8 and last - seen >= 0.005 * n:                 # chữ đến dần (đo được khoảng 10 ms một mẩu); câu trả lời ngắn cũng nhận ra được
                _live[kind] = True
            elif seen and n >= 8 and last - seen < 0.002 * n and end_ - t0 > 2:      # các mẩu đến cùng một lúc sau khi chờ lâu: cổng gom cả câu rồi mới chuyển
                _live[kind] = False
            r.choices = [NS(finish_reason=why, message=NS(content="".join(text), reasoning_content="".join(thought) or None, tool_calls=calls or None))]
            return self._checked(r)
        finally:
            try:
                await asyncio.wait_for(s.close(), 3)
            except Exception:                                                # đóng một kết nối đã hỏng: không còn gì để làm
                pass

    @classmethod
    def _what(cls, e: Exception) -> tuple[str, int | None]:
        """Loại lỗi: "429", "context", "refused" (4xx, sửa hay bỏ chứ không gửi lại), "500" (có thể do tham số), "down", "hang", "empty"."""
        if isinstance(e, openai.APIStatusError):
            c, s = e.status_code, str(e).lower()
            if c == 400 and any(k in s for k in ("context", "too long", "maximum", "length", "ngữ cảnh")):
                return "context", c
            return "429" if c == 429 else "500" if c == 500 else "down" if c > 500 or c in (408, 409, 425) else "refused", c
        if isinstance(e, asyncio.TimeoutError) or isinstance(e, openai.APITimeoutError) and type(e.__cause__).__name__ != "ConnectTimeout":      # không nối được máy chủ là mất mạng, không phải treo
            return "hang", None
        if isinstance(e, (EmptyReply, openai.APIResponseValidationError, ValueError, TypeError, AttributeError, LookupError)):      # thân 200 mang hình dạng lạ
            return "empty", None
        if isinstance(e, openai.APIConnectionError) or isinstance(e, OSError) or type(e).__module__.split(".")[0] in FOREIGN:
            return "down", None
        if isinstance(e, openai.APIError):                                   # lỗi báo ngay trong luồng
            return "429" if re.search(r"\b429\b|rate.?limit", f"{e} {e.body}", re.I) else "down", None
        raise e

    async def chat(self, model: str, messages: list, *, deadline: float, tools: list | None = None, think: str = "off", max_tokens: int = 4096, temperature: float | None = None,
                   tool_choice: str | None = None, role: str = "main", attempts: int | None = None, hang_cuts: tuple = (70.0, 110.0), timeout_tries: int | None = None, least: float = 5.0, hung: int = 0):
        """`hang_cuts`: số giây chờ trọn câu trả lời ở lần gửi thứ nhất, thứ hai... tính theo số lần đã treo, dùng khi chưa biết luồng có thật; hết danh sách thì dùng số cuối.
        `attempts`, `timeout_tries` giới hạn lỗi và treo, không giới hạn số lần bị 429: hạn mức đặt lại mỗi phút nên cứ chờ tới khi hết giờ của lượt.
        `least`: số giây ít nhất phải còn sau khi được gửi; không còn đủ thì thôi ngay (OutOfTime), khỏi tốn token cho một câu trả lời không kịp nhận."""
        name, kind = self.resolve(model), kind_of(model)
        body: dict = {"model": name, "messages": messages, "max_tokens": max_tokens, "temperature": temperature if temperature is not None else (0.6 if think != "off" else 0.2)}
        if kind == "pro":                                                    # cách bật suy luận theo loại model đã yêu cầu, không theo cách đội cấp key đặt tên
            if think != "off":
                body["reasoning_effort"] = think if think in ("low", "medium", "xhigh") else "medium"
        else:
            body["extra_body"] = {"chat_template_kwargs": {"enable_thinking": think != "off"}}
        if tools:
            body["tools"], body["tool_choice"] = tools, tool_choice or "auto"
        g, bud, guess = gate(), budget(), estimate_tokens(messages, tools)
        refused = other = attempt = 0
        hangs = hung                                                         # việc này đã treo mấy lần ở lời gọi trước (model khác): chờ lâu hơn, đừng cắt mãi ở mốc đầu
        while True:
            attempt += 1
            asked = time.monotonic()
            seat = await g.acquire(kind, guess, deadline - max(5.0, least), side=role in ("reader", "scout"))
            t0, u, sure, unsure, wrong = time.monotonic(), None, 0, guess, None
            row = {"ts": datetime.now(timezone.utc).isoformat(timespec="milliseconds"), "role": role, "model": name, "think": think, "attempt": attempt, "profile": g.profile,
                   "minute": g.used[kind], "est": guess, "wait": round(t0 - asked, 2)}
            try:
                ticket = bud.hold(guess + max_tokens, f"{self.task}:{role}")
            except BudgetStop:
                g.release(seat, refused=True)
                raise
            try:
                cut = max(5.0, min(hang_cuts[min(hangs, len(hang_cuts) - 1)], deadline - t0))
                r = await self._once(body, kind, cut, hangs, deadline, row)
                u = r.usage
                sure, unsure = (u.prompt_tokens + u.completion_tokens, 0) if u else (0, guess)
            except asyncio.CancelledError:                                   # Harbor ngắt lượt khi đang chờ: request đã gửi, coi như đã tốn
                unsure += row.get("chunks") or 0
                self.on_call(row | {"status": None, "error": "Cancelled", "sec": round(time.monotonic() - t0, 2), "unverified_tokens": unsure})
                raise
            except Exception as e:
                what, code = self._what(e)
                wrong = e
                unsure = 0 if what in ("refused", "context") else guess + (row.get("chunks") or 0)      # 429, 5xx, treo: gateway không nói có trừ quota không; mỗi mẩu đã nhận là ít nhất một token
                row |= {"status": code, "error": f"{type(e).__name__}: {e}".replace(self.secret, "***")[:300], "sec": round(time.monotonic() - t0, 2), "unverified_tokens": unsure}
            finally:
                bud.settle(ticket, sure, unsure)
                g.release(seat, u.prompt_tokens if u else 0, u.completion_tokens if u else row.get("chunks") or 0, refused=wrong is not None and what in ("429", "refused", "context"))
            if wrong is None:
                self.good, self.last = self.good + 1, None
                g.ok(kind)
                sec = time.monotonic() - t0
                if u and u.completion_tokens >= 150:
                    _speeds[kind].append(u.completion_tokens / max(0.5, sec - (row.get("ttft") or 1.5)))
                self.on_call(row | {"status": 200, "id": r.id, "sec": round(sec, 2), "finish": r.choices[0].finish_reason, "prompt": u.prompt_tokens if u else None,
                                    "completion": u.completion_tokens if u else None, "unverified_tokens": unsure})
                return r
            self.last = wrong
            if what == "429":
                refused += 1
                row["why"] = g.rejected(kind, retry_after(wrong.response.headers) if isinstance(wrong, openai.APIStatusError) else None, seat["at"])
                self.on_call(row)
                if refused >= 2 and self.NO_QUOTA.search(str(wrong)):
                    raise wrong
                continue
            self.on_call(row)
            if what == "context":
                raise ContextOverflow(str(wrong)[:300]) from wrong
            if what == "refused":
                raise wrong
            other, hangs = other + 1, hangs + (what == "hang")
            g.failed()
            most = timeout_tries if what == "hang" and timeout_tries else attempts or {"500": 2, "down": self.DOWN}.get(what, self.TRIES)      # 500 có thể do tham số: để nơi gọi sửa request
            if other >= most:
                if what == "hang":
                    raise openai.APIConnectionError(message=f"Timeout: no reply after {hangs} tries", request=httpx.Request("POST", str(self.client.base_url))) from wrong
                raise wrong if isinstance(wrong, (openai.APIError, EmptyReply)) else EmptyReply(f"{type(wrong).__name__}: {wrong}"[:200])
            if what == "hang":                                               # đã chờ đủ lâu: gửi lại ngay, nâng nhiệt độ để tránh lặp suy luận lòng vòng
                body["temperature"] = min(1.0, body["temperature"] + 0.3)
            else:
                await self._backoff(other, deadline)

    @staticmethod
    async def _backoff(n: int, deadline: float) -> None:
        await asyncio.sleep(max(0.0, min(random.uniform(1, 2) * 2 ** (n - 1), random.uniform(15, 25), deadline - time.monotonic() - 6)))
