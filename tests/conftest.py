import copy
import itertools
import json
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

import pytest

from art_seed.config import Settings
from art_seed.context.summary import SUMMARY_PROMPT
from art_seed.factory import create_agent
from art_seed.llm.types import LLMResponse, Message, ToolCall, Usage
from art_seed.trace import Tracer

_ids = itertools.count(1)


def call(tool_name: str, raw: str | None = None, /, **args: Any) -> ToolCall:
    return ToolCall(id=f"call_{next(_ids)}", name=tool_name, arguments=raw if raw is not None else json.dumps(args))


def reply(text: str = "", *calls: ToolCall, prompt_tokens: int = 100, finish: str | None = None) -> LLMResponse:
    return LLMResponse(text, list(calls), finish or ("tool_calls" if calls else "stop"), Usage(prompt_tokens, 10, 0))


@dataclass
class Request:
    messages: list[Message]
    tools: list[dict]
    max_tokens: int | None
    tool_choice: str


@dataclass
class FakeLLM:
    """Scripted LLM: each item is a response, an exception to raise, or a callable(messages) -> response."""

    script: list[LLMResponse | Exception | Callable[[list[Message]], LLMResponse]]
    requests: list[Request] = field(default_factory=list)
    summary: LLMResponse | None = None  # if set, answers every summary request

    def complete(self, messages, tools, *, max_tokens=None, tool_choice="auto"):
        self.requests.append(Request(copy.deepcopy(messages), tools, max_tokens, tool_choice))
        if messages[-1]["content"] == SUMMARY_PROMPT and self.summary:
            return self.summary
        item = self.script.pop(0)
        if isinstance(item, Exception):
            raise item
        return item(messages) if callable(item) else item


def assert_valid_history(messages: list[Message]) -> None:
    """Every assistant tool call is answered right after it, and every tool message answers such a call."""
    assert messages[0]["role"] == "system"
    i = 0
    while i < len(messages):
        msg = messages[i]
        if msg["role"] == "assistant" and msg.get("tool_calls"):
            ids = [tc["id"] for tc in msg["tool_calls"]]
            answered = [m["tool_call_id"] for m in messages[i + 1 : i + 1 + len(ids)]]
            assert answered == ids, f"tool results out of order at {i}"
            i += 1 + len(ids)
            continue
        assert msg["role"] != "tool", f"orphan tool message at {i}"
        i += 1


@pytest.fixture
def settings(tmp_path) -> Settings:
    return Settings(_env_file=None, llm_api_key="test", workdir=tmp_path, max_turns=20)


@pytest.fixture
def make_agent(settings):
    def factory(script, summary=None, **overrides):
        llm = FakeLLM(list(script), summary=summary)
        agent = create_agent(settings.model_copy(update=overrides), llm=llm, tracer=Tracer(verbose=False))
        return agent, llm

    return factory
