import random
import time
from collections.abc import Callable
from typing import Any, Protocol

import httpx

from art_seed.config import Settings
from art_seed.errors import ContextOverflowError, LLMError
from art_seed.llm.types import LLMResponse, Message, ToolCall, Usage

RETRYABLE_STATUS = {408, 409, 429, 500, 502, 503, 504}
OVERFLOW_MARKERS = ("context length", "context_length", "maximum context", "too many tokens", "prompt is too long")


class LLMClient(Protocol):
    def complete(
        self,
        messages: list[Message],
        tools: list[dict],
        *,
        max_tokens: int | None = None,
        tool_choice: str = "auto",
    ) -> LLMResponse: ...


class OpenAICompatClient:
    """Chat Completions client for any OpenAI-compatible server (DeepSeek, OpenAI, vLLM, OpenRouter...)."""

    def __init__(
        self,
        settings: Settings,
        *,
        transport: httpx.BaseTransport | None = None,
        sleep: Callable[[float], None] = time.sleep,
    ):
        self._s = settings
        self._sleep = sleep
        self._http = httpx.Client(
            base_url=settings.llm_base_url.rstrip("/"),
            headers={"Authorization": f"Bearer {settings.llm_api_key}"},
            timeout=settings.request_timeout,
            transport=transport,
        )

    def complete(
        self,
        messages: list[Message],
        tools: list[dict],
        *,
        max_tokens: int | None = None,
        tool_choice: str = "auto",
    ) -> LLMResponse:
        payload: dict[str, Any] = {
            "model": self._s.llm_model,
            "messages": messages,
            "temperature": self._s.temperature,
            "max_tokens": max_tokens or self._s.max_output_tokens,
        }
        if tools:
            payload["tools"] = tools
            payload["tool_choice"] = tool_choice
        return _parse(self._post_with_retries(payload))

    def _post_with_retries(self, payload: dict[str, Any]) -> dict[str, Any]:
        last_error = ""
        for attempt in range(self._s.max_retries + 1):
            delay = min(60.0, 2.0**attempt) * (0.5 + random.random() / 2)
            try:
                resp = self._http.post("/chat/completions", json=payload)
            except httpx.TransportError as exc:
                last_error = f"{type(exc).__name__}: {exc}"
            else:
                if resp.status_code == 200:
                    try:
                        return resp.json()
                    except ValueError:
                        raise LLMError(f"not JSON in a 200 reply: {resp.text[:200]}") from None
                body = resp.text[:1000]
                if resp.status_code in (400, 413) and any(m in body.lower() for m in OVERFLOW_MARKERS):
                    raise ContextOverflowError(body)
                if resp.status_code not in RETRYABLE_STATUS:
                    raise LLMError(f"HTTP {resp.status_code}: {body}")
                last_error = f"HTTP {resp.status_code}: {body}"
                if retry_after := resp.headers.get("retry-after", "").strip():
                    delay = float(retry_after) if retry_after.replace(".", "", 1).isdigit() else delay
            if attempt < self._s.max_retries:
                self._sleep(delay)
        raise LLMError(f"giving up after {self._s.max_retries + 1} attempts: {last_error}")


def _parse(data: dict[str, Any]) -> LLMResponse:
    try:
        choice = data["choices"][0]
        msg = choice["message"]
        calls = [
            ToolCall(id=tc["id"], name=tc["function"]["name"], arguments=tc["function"].get("arguments") or "{}")
            for tc in msg.get("tool_calls") or []
        ]
    except (KeyError, IndexError, TypeError):
        raise LLMError(f"unexpected reply shape: {str(data)[:200]}") from None
    return LLMResponse(
        content=(msg.get("content") or "").strip(),
        tool_calls=calls,
        finish_reason=choice.get("finish_reason") or "stop",
        usage=Usage.from_api(data.get("usage")),
    )
