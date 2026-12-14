from dataclasses import dataclass, field
from typing import Any

Message = dict[str, Any]


@dataclass(frozen=True)
class ToolCall:
    id: str
    name: str
    arguments: str  # raw JSON string, exactly as the model produced it

    def to_api(self) -> dict[str, Any]:
        return {"id": self.id, "type": "function", "function": {"name": self.name, "arguments": self.arguments}}


@dataclass(frozen=True)
class Usage:
    prompt_tokens: int = 0
    completion_tokens: int = 0
    cached_tokens: int = 0

    @classmethod
    def from_api(cls, data: dict[str, Any] | None) -> "Usage":
        data = data or {}
        # DeepSeek reports prompt_cache_hit_tokens, OpenAI/vLLM report prompt_tokens_details.cached_tokens.
        cached = data.get("prompt_cache_hit_tokens")
        if cached is None:
            cached = (data.get("prompt_tokens_details") or {}).get("cached_tokens", 0)
        return cls(data.get("prompt_tokens", 0), data.get("completion_tokens", 0), cached or 0)


@dataclass
class LLMResponse:
    content: str
    tool_calls: list[ToolCall] = field(default_factory=list)
    finish_reason: str = "stop"
    usage: Usage = field(default_factory=Usage)

    def to_message(self) -> Message:
        msg: Message = {"role": "assistant", "content": self.content or None}
        if self.tool_calls:
            msg["tool_calls"] = [tc.to_api() for tc in self.tool_calls]
        return msg
