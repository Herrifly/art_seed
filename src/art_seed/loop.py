"""The agent loop: ask the model, run the tool calls, feed results back, manage the context."""

import time
from dataclasses import dataclass

from art_seed.config import Settings
from art_seed.context.budget import TokenBudget, chars
from art_seed.context.compaction import Compactor
from art_seed.errors import ContextOverflowError, LLMError
from art_seed.guards import RepeatGuard
from art_seed.llm.client import LLMClient
from art_seed.llm.types import LLMResponse, Message, ToolCall
from art_seed.prompts import build_system_prompt
from art_seed.tools.meta import PROTECTED_OUTPUTS
from art_seed.tools.registry import ToolRegistry, ToolResult
from art_seed.trace import RunStats, Tracer

TRUNCATED_NOTE = (
    "[harness] Your reply hit the output token limit and its tool call was cut off, so it was dropped. "
    "Write big files in several smaller edits."
)
REPEAT_NUDGE = (
    "[harness] The same call failed {n} times in a row with the same error. Stop repeating it: re-read the "
    "error, inspect the current state, and change the approach."
)


@dataclass
class RunResult:
    answer: str
    stats: RunStats


class Agent:
    def __init__(self, settings: Settings, llm: LLMClient, registry: ToolRegistry, tracer: Tracer):
        self._s = settings
        self._llm = llm
        self._registry = registry
        self._tracer = tracer
        self.tools = registry.schemas()  # frozen for the whole session: part of the cached prefix
        self.system_prompt = build_system_prompt(registry.prompt_section())
        self._budget = TokenBudget(self.tools)
        self._compactor = (
            Compactor(
                settings,
                llm,
                self._budget,
                registry.context_to_restore,
                on_event=self._on_compaction,
                protected=PROTECTED_OUTPUTS,
            )
            if settings.compaction
            else None
        )
        self.stats = RunStats(tools_schema_chars=chars(self.tools), system_prompt_chars=len(self.system_prompt))

    def run(self, task: str) -> RunResult:
        started = time.monotonic()
        messages: list[Message] = [
            {"role": "system", "content": self.system_prompt},
            {"role": "user", "content": task},
        ]
        guard = RepeatGuard()
        answer, stop = "", "max_turns"
        overflow_retry = False
        self._tracer.event(
            "run_start",
            model=self._s.llm_model,
            tool_loading=self._s.tool_loading,
            compaction=self._s.compaction,
            context_window=self._s.context_window,
            tools_schema_chars=self.stats.tools_schema_chars,
            system_prompt_chars=self.stats.system_prompt_chars,
        )
        turn = 0
        while turn < self._s.max_turns:
            turn += 1
            self.stats.turns = turn
            self._tracer.say(f"\n--- turn {turn} ---")
            try:
                if self._compactor:
                    messages = self._compactor.maybe_compact(messages, self.tools)
                resp = self._complete(messages)
            except ContextOverflowError:
                if not self._compactor or overflow_retry:
                    stop = "context_overflow"
                    break
                overflow_retry = True
                messages = self._compactor.compact(messages, self.tools, force=True)
                turn -= 1
                continue
            except LLMError as exc:
                self._tracer.event("llm_error", error=str(exc))
                stop = "llm_error"
                break
            overflow_retry = False

            if resp.content:
                self._tracer.say(f"assistant: {resp.content}")
            if resp.finish_reason == "length" and resp.tool_calls:
                messages += [
                    {"role": "assistant", "content": resp.content or "(cut off)"},
                    {"role": "user", "content": TRUNCATED_NOTE},
                ]
                continue
            messages.append(resp.to_message())
            if not resp.tool_calls:
                answer, stop = resp.content, "done"
                break

            results = [self._execute(call) for call in resp.tool_calls]
            messages += [
                {"role": "tool", "tool_call_id": c.id, "content": r.output}
                for c, r in zip(resp.tool_calls, results, strict=True)
            ]
            verdict = guard.check(resp.tool_calls, results)
            if verdict == "stop":
                stop = "repeated_failures"
                break
            if verdict == "nudge":
                messages.append({"role": "user", "content": REPEAT_NUDGE.format(n=guard.nudge_at)})
            if self.stats.total_tokens >= self._s.max_total_tokens:
                stop = "token_budget"
                break

        self.stats.stop_reason = stop
        self.stats.duration_s = round(time.monotonic() - started, 1)
        self.stats.skills_loaded = list(self._registry.loaded)
        self._tracer.event("run_end", stats=self.stats.to_dict(), answer=answer)
        return RunResult(answer, self.stats)

    def _complete(self, messages: list[Message]) -> LLMResponse:
        resp = self._llm.complete(messages, self.tools)
        if resp.finish_reason == "length" and resp.tool_calls:
            self.stats.add_usage(resp.usage)
            resp = self._llm.complete(messages, self.tools, max_tokens=self._s.max_output_tokens * 2)
        self.stats.add_usage(resp.usage)
        self._budget.observe(messages, resp.usage.prompt_tokens)
        self._tracer.event(
            "llm_call",
            turn=self.stats.turns,
            messages=len(messages),
            usage=resp.usage,
            finish_reason=resp.finish_reason,
            tool_calls=len(resp.tool_calls),
        )
        return resp

    def _execute(self, call: ToolCall) -> ToolResult:
        self._tracer.say(f"tool: {call.name}({call.arguments[:300]})")
        result = self._registry.execute(call)
        self.stats.tool_calls += 1
        self.stats.tool_errors += result.is_error
        self._tracer.say(f"  -> {result.output[:300]}{'...' if len(result.output) > 300 else ''}")
        self._tracer.event(
            "tool_call",
            name=call.name,
            arguments=call.arguments[:2000],
            error=result.is_error,
            output_chars=len(result.output),
        )
        return result

    def _on_compaction(self, *, kind: str, **data: object) -> None:
        if kind == "compaction":
            stage = data["stage"]
            if stage == 1:
                self.stats.compactions_stage1 += 1
            else:
                self.stats.compactions_stage2 += 1
            self._tracer.say(f"[compaction stage {stage}: ~{data['before']} -> ~{data['after']} tokens]")
        elif kind == "summary_call":
            self.stats.add_usage(data["usage"])
        self._tracer.event(kind, **data)
