"""Prompt-size estimate without a tokenizer.

The last response's usage.prompt_tokens is exact for the messages sent with it. Messages appended since then
are estimated from their JSON size with a chars-per-token ratio calibrated on that same usage.
"""

import json
from typing import Any

from art_seed.llm.types import Message


def chars(value: Any) -> int:
    return len(json.dumps(value, ensure_ascii=False, separators=(",", ":")))


class TokenBudget:
    def __init__(self, tools: list[dict[str, Any]], chars_per_token: float = 3.0):
        self._fixed_chars = chars(tools)
        self.chars_per_token = chars_per_token
        self._anchor: tuple[int, int] | None = None  # (messages sent, exact prompt tokens)

    def observe(self, sent: list[Message], prompt_tokens: int) -> None:
        if prompt_tokens <= 0:
            return
        self._anchor = (len(sent), prompt_tokens)
        self.chars_per_token = (self._fixed_chars + chars(sent)) / prompt_tokens

    def reset(self) -> None:
        """Call after the history was rewritten: the anchor no longer describes a prefix of it."""
        self._anchor = None

    def estimate(self, messages: list[Message]) -> int:
        if self._anchor and self._anchor[0] <= len(messages):
            sent, tokens = self._anchor
            return tokens + int(chars(messages[sent:]) / self.chars_per_token)
        return int((self._fixed_chars + chars(messages)) / self.chars_per_token)
