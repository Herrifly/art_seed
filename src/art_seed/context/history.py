"""Read-only helpers over the message history."""

from typing import Any

from art_seed.llm.types import Message


def turn_start(messages: list[Message], keep_turns: int) -> int | None:
    """Index of the assistant message that starts the last `keep_turns` turns (never inside head [0:2])."""
    starts = [i for i, m in enumerate(messages) if m["role"] == "assistant" and i >= 2]
    if keep_turns <= 0:
        return len(messages)
    if len(starts) <= keep_turns:
        return None
    return starts[-keep_turns]


def calls_by_id(messages: list[Message]) -> dict[str, dict[str, Any]]:
    return {tc["id"]: tc["function"] for m in messages for tc in m.get("tool_calls") or []}
