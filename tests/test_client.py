import httpx
import pytest

from art_seed.errors import ContextOverflowError, LLMError
from art_seed.llm.client import OpenAICompatClient
from art_seed.llm.types import Usage

OK = {
    "choices": [
        {
            "message": {
                "content": "hi",
                "tool_calls": [
                    {"id": "c1", "type": "function", "function": {"name": "bash", "arguments": '{"command":"ls"}'}}
                ],
            },
            "finish_reason": "tool_calls",
        }
    ],
    "usage": {"prompt_tokens": 1000, "completion_tokens": 5, "prompt_cache_hit_tokens": 768},
}


def client(settings, responses):
    queue = list(responses)
    sleeps = []

    def handler(request):
        return queue.pop(0)

    c = OpenAICompatClient(settings, transport=httpx.MockTransport(handler), sleep=sleeps.append)
    return c, sleeps


def test_retries_on_429_then_parses(settings):
    c, sleeps = client(settings, [httpx.Response(429, headers={"retry-after": "1"}), httpx.Response(200, json=OK)])
    resp = c.complete([{"role": "user", "content": "x"}], [])
    assert sleeps == [1.0]
    assert resp.tool_calls[0].name == "bash" and resp.usage.cached_tokens == 768


def test_overflow_is_classified(settings):
    body = {"error": {"message": "This model's maximum context length is 131072 tokens"}}
    c, _ = client(settings, [httpx.Response(400, json=body)])
    with pytest.raises(ContextOverflowError):
        c.complete([], [])


def test_non_retryable_status_fails_fast(settings):
    c, sleeps = client(settings, [httpx.Response(401, json={"error": "bad key"})])
    with pytest.raises(LLMError):
        c.complete([], [])
    assert sleeps == []


def test_gives_up_after_max_retries(settings):
    s = settings.model_copy(update={"max_retries": 2})
    c, sleeps = client(s, [httpx.Response(503)] * 3)
    with pytest.raises(LLMError, match="giving up"):
        c.complete([], [])
    assert len(sleeps) == 2


def test_usage_openai_style():
    u = Usage.from_api({"prompt_tokens": 10, "completion_tokens": 2, "prompt_tokens_details": {"cached_tokens": 8}})
    assert u == Usage(10, 2, 8)
