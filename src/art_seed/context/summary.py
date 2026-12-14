"""Stage 2 of compaction (LLM): summarize the middle of the history.

The summary request reuses the exact same prefix (system + tools + history) with one extra user message, so it
is served from the cache of the main dialog.
"""

import json
import re
from collections.abc import Callable
from pathlib import Path
from typing import Any

from art_seed.context.budget import chars
from art_seed.context.clearing import STUB_PREFIX, clear_tool_outputs
from art_seed.context.history import turn_start
from art_seed.errors import ContextOverflowError
from art_seed.llm.client import LLMClient
from art_seed.llm.types import LLMResponse, Message
from art_seed.tools.validation import compact_json

SUMMARY_PROMPT = """\
[harness] The context window is almost full. Write a progress summary that will replace the conversation \
so far. Do not call tools. Be specific: paths, function names, commands, numbers, exact error messages.
Use this template, at most 400 words:
## Goal
## Standing instructions (every instruction or notice that still applies, verbatim, also from earlier summaries)
## Done and verified
## Files changed (path: what changed)
## Findings and decisions
## Remaining work (next concrete step first)"""

CONTINUE_NOTE = "[harness] Earlier turns were compacted into the summary above. Continue the task from there."
LOG_HEADER = (
    "Exact log of the compacted tool calls, all of it also in {path}. For counts and totals run a command over "
    "that file (one call per line) instead of adding up by eye:"
)
LOG_LINE_LIMIT, LOG_LIMIT = 200, 4_000
# An error result, either as returned or already stubbed by stage 1.
FAILED_RX = re.compile(rf"Error:|{re.escape(STUB_PREFIX)}.*? -> ['\"]Error:", re.S)


def call_lines(messages: list[Message]) -> list[str]:
    """One line per tool call with arguments. A summary loses exact values, this keeps them."""
    failed = {m["tool_call_id"] for m in messages if m["role"] == "tool" and FAILED_RX.match(m["content"])}
    lines = []
    for tc in (tc for m in messages for tc in m.get("tool_calls") or []):
        name, raw = tc["function"]["name"], tc["function"]["arguments"]
        try:
            args = json.loads(raw or "{}")
        except json.JSONDecodeError:
            continue
        if name == "use_tool" and isinstance(args, dict):
            name, args = args.get("name"), args.get("arguments")
        if args:
            line = f"{name} {compact_json(args)}"
            lines.append(f"{line} -> failed" if tc["id"] in failed else line)
    return lines


def _render_log(lines: list[str], path: str) -> str:
    kept, size = [], 0
    for line in (ln[:LOG_LINE_LIMIT] for ln in reversed(lines)):
        size += len(line) + 1
        if size > LOG_LIMIT:
            break
        kept.append(line)
    omitted = len(lines) - len(kept)
    head = [f"({omitted} older calls omitted)"] if omitted else []
    return "\n".join([LOG_HEADER.format(path=path), *head, *reversed(kept)])


def summarize(
    llm: LLMClient,
    messages: list[Message],
    tools: list[dict[str, Any]],
    keep: int,
    restore: Callable[[], str],
    on_event: Callable[..., None],
    log: list[str],
    log_file: Path,
) -> list[Message]:
    """Head, summary, call log, the `restore` text and the last `keep` turns. Returns `messages` itself if nothing
    to cut. The calls of the cut turns are appended to `log`, which lives as long as the session and is mirrored to
    `log_file` inside the working directory."""
    cut = turn_start(messages, keep) or turn_start(messages, 1)
    if cut is None or cut <= 2:
        return messages

    def ask(history: list[Message]) -> LLMResponse:
        request = [*history, {"role": "user", "content": SUMMARY_PROMPT}]
        # Not tool_choice="none": DeepSeek then leaves `tools` out of the prompt and the whole cache is missed.
        resp = llm.complete(request, tools)
        if resp.tool_calls:
            on_event(kind="summary_call", usage=resp.usage)
            resp = llm.complete(request, tools, tool_choice="none")
        on_event(kind="summary_call", usage=resp.usage, text=resp.content)
        return resp

    try:
        resp = ask(messages)
    except ContextOverflowError:
        # Emergency path: even the history plus the prompt does not fit. Drop every tool output first,
        # protected ones too: `restore` brings them back after the summary.
        resp = ask(clear_tool_outputs(messages, 0, 0, chars, frozenset()))
    summary = resp.content or "(summary unavailable)"
    note = CONTINUE_NOTE
    log += call_lines(messages[2:cut])
    if log:
        log_file.parent.mkdir(parents=True, exist_ok=True)
        log_file.write_text("\n".join(log) + "\n")
        note += f"\n\n{_render_log(log, f'{log_file.parent.name}/{log_file.name}')}"
    if opened := restore():
        note += f"\n\nSkills and tools opened earlier (still usable):\n\n{opened}"
    return [
        *messages[:2],
        {"role": "assistant", "content": f"Summary of earlier work:\n{summary}"},
        {"role": "user", "content": note},
        *messages[cut:],
    ]
