"""Stage 1 of compaction (no LLM): replace old tool outputs with short stubs."""

import contextlib
import json
import re
from collections.abc import Callable
from typing import Any

from art_seed.context.history import calls_by_id, turn_start
from art_seed.llm.types import Message

STUB_PREFIX = "[output cleared to save context"
HEAD_LINES, HEAD_CHARS = 3, 200  # headers, warnings and notices sit at the top of an output
SPILL_RX = re.compile(r"Full output saved to (.+?);")


def clear_tool_outputs(
    messages: list[Message],
    keep_turns: int,
    target: float,
    estimate: Callable[[list[Message]], int],
    protected: frozenset[str],
) -> list[Message]:
    """Stub outputs older than the last `keep_turns` turns, oldest first, until `estimate` drops below `target`.
    Outputs of the `protected` tools stay verbatim."""
    boundary = turn_start(messages, keep_turns)
    if boundary is None:
        return messages
    calls = calls_by_id(messages)
    out = list(messages)
    for i in range(2, boundary):
        msg = out[i]
        if msg["role"] != "tool" or msg["content"].startswith(STUB_PREFIX) or len(msg["content"]) < 300:
            continue
        call = calls.get(msg["tool_call_id"])
        if call and call["name"] in protected:
            continue
        out[i] = {**msg, "content": _stub(msg["content"], call)}
        if estimate(out) < target:
            break
    return out


def _stub(content: str, call: dict[str, Any] | None) -> str:
    what = "tool call"
    if call:
        args = call.get("arguments") or ""
        with contextlib.suppress(json.JSONDecodeError):
            args = json.dumps(json.loads(args), ensure_ascii=False)
        what = f"{call['name']}({args[:150]})"
    head = "\n".join(content.split("\n", HEAD_LINES)[:HEAD_LINES])[:HEAD_CHARS]
    spill = SPILL_RX.search(content)
    where = f"; full output in {spill.group(1)}" if spill else "; re-run if needed"
    return f"{STUB_PREFIX}: {what} -> {head!r}, {content.count(chr(10)) + 1} lines{where}]"
