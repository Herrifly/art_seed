"""Run statistics and a JSONL trace of every LLM call, tool call and compaction."""

import json
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from art_seed.llm.types import Usage


@dataclass
class RunStats:
    turns: int = 0
    llm_calls: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    cached_tokens: int = 0
    peak_prompt_tokens: int = 0
    tool_calls: int = 0
    tool_errors: int = 0
    compactions_stage1: int = 0
    compactions_stage2: int = 0
    stop_reason: str = ""
    duration_s: float = 0.0
    tools_schema_chars: int = 0
    system_prompt_chars: int = 0
    skills_loaded: list[str] = field(default_factory=list)

    def add_usage(self, usage: Usage) -> None:
        self.llm_calls += 1
        self.prompt_tokens += usage.prompt_tokens
        self.completion_tokens += usage.completion_tokens
        self.cached_tokens += usage.cached_tokens
        self.peak_prompt_tokens = max(self.peak_prompt_tokens, usage.prompt_tokens)

    @property
    def total_tokens(self) -> int:
        return self.prompt_tokens + self.completion_tokens

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["total_tokens"] = self.total_tokens
        data["cache_hit_rate"] = round(self.cached_tokens / self.prompt_tokens, 3) if self.prompt_tokens else 0.0
        return data


class Tracer:
    def __init__(self, path: Path | None = None, *, verbose: bool = True):
        self._verbose = verbose
        self._fh = None
        self._t0 = time.monotonic()
        if path:
            path.parent.mkdir(parents=True, exist_ok=True)
            self._fh = path.open("a", encoding="utf-8")

    def event(self, kind: str, **data: Any) -> None:
        if self._fh:
            record = {"t": round(time.monotonic() - self._t0, 3), "kind": kind, **data}
            self._fh.write(json.dumps(record, ensure_ascii=False, default=_default) + "\n")
            self._fh.flush()

    def say(self, text: str) -> None:
        if self._verbose:
            print(text, flush=True)

    def close(self) -> None:
        if self._fh:
            self._fh.close()


def _default(value: Any) -> Any:
    return asdict(value) if hasattr(value, "__dataclass_fields__") else str(value)
