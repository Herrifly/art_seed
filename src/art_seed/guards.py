"""Guards that stop the agent loop from spinning."""

from art_seed.llm.types import ToolCall
from art_seed.tools.registry import ToolResult


class RepeatGuard:
    """Detects the model retrying an identical failing call. Nudge once, then stop the run."""

    def __init__(self, nudge_at: int = 3, stop_at: int = 5):
        self.nudge_at, self._stop_at = nudge_at, stop_at
        self._last: tuple[str, str, str] | None = None
        self._count = 0

    def check(self, calls: list[ToolCall], results: list[ToolResult]) -> str | None:
        """Returns None, 'nudge' or 'stop'."""
        failing = [(c.name, c.arguments, r.output) for c, r in zip(calls, results, strict=True) if r.is_error]
        if len(failing) != len(calls) or len(set(failing)) != 1:
            self._last, self._count = None, 0
            return None
        self._count = self._count + 1 if failing[0] == self._last else 1
        self._last = failing[0]
        if self._count >= self._stop_at:
            return "stop"
        return "nudge" if self._count == self.nudge_at else None
