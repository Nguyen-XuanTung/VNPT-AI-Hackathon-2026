"""Ghi trajectory.json theo định dạng ATIF của Harbor, nguyên tử, sau mỗi bước."""
from __future__ import annotations

import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


class Trajectory:
    def __init__(self, path: Path, *, name: str, version: str, model: str, session: str | None, tools: list, secret: str = ""):
        self.path, self.secret = path, secret
        self.doc = {"schema_version": "ATIF-v1.8", "session_id": session or "run",
                    "agent": {"name": name, "version": version, "model_name": model, "tool_definitions": tools}, "steps": []}
        self.usage: list[dict] = []

    def add(self, source: str, message: str, **kw) -> dict:
        step = {"step_id": len(self.doc["steps"]) + 1, "timestamp": now(), "source": source, "message": message or ""}
        step |= {k: v for k, v in kw.items() if v is not None}
        self.doc["steps"].append(step)
        self.save()
        return step

    def response(self, r, *, role: str, think: str) -> dict:
        """Một bước cho một câu trả lời của model, kèm id của phản hồi."""
        m, u = r.choices[0].message, r.usage
        calls = []
        for c in m.tool_calls or []:
            try:
                args = json.loads(c.function.arguments or "{}")
            except (ValueError, RecursionError):
                args = None
            calls.append({"tool_call_id": c.id, "function_name": c.function.name,
                          "arguments": args if isinstance(args, dict) else {"_raw": c.function.arguments}})
        return self.add("agent", m.content or "", model_name=r.model, reasoning_effort=think,
                        reasoning_content=getattr(m, "reasoning_content", None) or None, tool_calls=calls or None, llm_call_count=1,
                        metrics={"prompt_tokens": u.prompt_tokens, "completion_tokens": u.completion_tokens} if u else None,
                        extra={"response_id": r.id, "role": role, "finish_reason": r.choices[0].finish_reason})

    def observe(self, step: dict, call_id: str | None, content: str) -> None:
        step.setdefault("observation", {"results": []})["results"].append(
            {**({"source_call_id": call_id} if call_id else {}), "content": content})
        self.save()

    def totals(self) -> dict:
        ok = [r for r in self.usage if r.get("status") == 200]
        return {"prompt": sum(r.get("prompt") or 0 for r in ok), "completion": sum(r.get("completion") or 0 for r in ok), "calls": len(ok),
                "unverified": sum(r.get("unverified_tokens") or 0 for r in self.usage), "rejected_429": sum(r.get("status") == 429 for r in self.usage),
                "errors": sum(r.get("status") not in (200, 429) for r in self.usage)}

    def by_model(self) -> dict:
        """{model: [số lời gọi thành công, token vào, token ra]}, để tính chi phí có trọng số."""
        out: dict = {}
        for r in self.usage:
            if r.get("status") == 200:
                x = out.setdefault(str(r.get("model")).rsplit("/", 1)[-1], [0, 0, 0])
                x[0], x[1], x[2] = x[0] + 1, x[1] + (r.get("prompt") or 0), x[2] + (r.get("completion") or 0)
        return out

    def save(self) -> None:
        t = self.totals()
        self.doc["final_metrics"] = {"total_prompt_tokens": t["prompt"], "total_completion_tokens": t["completion"], "total_steps": len(self.doc["steps"]),
                                     "extra": {k: t[k] for k in ("calls", "unverified", "rejected_429", "errors")}}
        s = json.dumps(self.doc, ensure_ascii=False, indent=1)
        if self.secret:
            s = s.replace(self.secret, "<KEY>")
        tmp = self.path.with_suffix(".tmp")
        for i in range(6):
            try:
                tmp.write_text(s, encoding="utf-8", errors="replace")
                os.replace(tmp, self.path)
                return
            except OSError:                              # Windows: tệp đang bị tiến trình khác mở
                time.sleep(0.05 * (i + 1))
        try:
            self.path.write_text(s, encoding="utf-8", errors="replace")
        except OSError:                                  # lần ghi sau có đủ mọi bước; một lần ghi hỏng không được làm hỏng lượt
            pass
