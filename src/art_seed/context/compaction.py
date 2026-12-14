"""Staged context compaction, from cheap to expensive.

Triggered when the prompt reaches clear_threshold of the window.
Stage 1 (no LLM, clearing.py): replace old tool outputs with one-line stubs, oldest first, down to clear_target.
Outputs of protected tools are kept. If the protected recent turns alone are too big, protect fewer of them
(down to one).
Stage 2 (LLM, summary.py): only if stage 1 cannot reach clear_target. Summarize the middle of the history; keep
system prompt, task and the last turns verbatim.

Every compaction must end well below the trigger (hysteresis). Otherwise the next turn compacts again, each
time rewriting one more message in the middle of the history, which is a sliding window in disguise and costs
a cache miss on every request.
"""

from collections.abc import Callable
from typing import Any

from art_seed.config import Settings
from art_seed.context.budget import TokenBudget
from art_seed.context.clearing import clear_tool_outputs
from art_seed.context.summary import summarize
from art_seed.llm.client import LLMClient
from art_seed.llm.types import Message


class Compactor:
    def __init__(
        self,
        settings: Settings,
        llm: LLMClient,
        budget: TokenBudget,
        restore: Callable[[], str] = lambda: "",
        on_event: Callable[..., None] = lambda **_: None,
        protected: frozenset[str] = frozenset(),
    ):
        self._s = settings
        self._llm = llm
        self._budget = budget
        self._restore = restore
        self._on_event = on_event
        self._protected = protected
        self._call_log: list[str] = []

    def maybe_compact(self, messages: list[Message], tools: list[dict[str, Any]]) -> list[Message]:
        window = self._s.context_window
        if self._budget.estimate(messages) < self._s.clear_threshold * window:
            return messages
        return self.compact(messages, tools, force=False)

    def compact(self, messages: list[Message], tools: list[dict[str, Any]], *, force: bool) -> list[Message]:
        target = self._s.clear_target * self._s.context_window
        before = self._budget.estimate(messages)
        original, cleared, keep = messages, messages, self._s.keep_recent_turns
        for keep in range(self._s.keep_recent_turns, 0, -1):
            cleared = clear_tool_outputs(cleared, keep, target, self._estimate_fresh, self._protected)
            if self._estimate_fresh(cleared) < target:
                break
        after = self._estimate_fresh(cleared)
        if cleared != messages:
            messages = cleared
            self._on_event(kind="compaction", stage=1, before=before, after=after)
        if force or after >= target:
            # Summarize the history as the model last saw it: the stubs of stage 1 would miss the prompt cache.
            # After an overflow (force) that history is known not to fit, so use the cleared one.
            source = messages if force else original
            summarized = summarize(
                self._llm,
                source,
                tools,
                keep,
                self._restore,
                self._on_event,
                self._call_log,
                self._s.state_dir / "calls.log",
            )
            if summarized is not source:
                messages = summarized
                self._on_event(kind="compaction", stage=2, before=after, after=self._estimate_fresh(messages))
        self._budget.reset()
        return messages

    def _estimate_fresh(self, messages: list[Message]) -> int:
        self._budget.reset()
        return self._budget.estimate(messages)
