import itertools

import pytest

from art_seed.context.budget import TokenBudget, chars
from art_seed.context.clearing import STUB_PREFIX, clear_tool_outputs
from art_seed.context.compaction import Compactor
from art_seed.context.summary import SUMMARY_PROMPT
from tests.conftest import FakeLLM, assert_valid_history, call, reply


def history(turns: int, output_size: int = 4000):
    msgs = [{"role": "system", "content": "sys"}, {"role": "user", "content": "task"}]
    for i in range(turns):
        c = call("bash", command=f"cat file{i}")
        msgs.append(reply(f"step {i}", c).to_message())
        msgs.append({"role": "tool", "tool_call_id": c.id, "content": "exit=0\n" + "x" * output_size})
    return msgs


def compactor(settings, llm, **overrides):
    s = settings.model_copy(update={"context_window": 10_000, "keep_recent_turns": 2, **overrides})
    return Compactor(s, llm, TokenBudget([]), restore=lambda: "# Skill git\nbody")


def test_below_threshold_nothing_changes(settings):
    msgs = history(1, 100)
    assert compactor(settings, FakeLLM([])).maybe_compact(msgs, []) is msgs


def test_stage1_clears_old_outputs_and_keeps_recent(settings):
    llm = FakeLLM([])
    msgs = history(8)
    out = compactor(settings, llm).maybe_compact(msgs, [])
    assert_valid_history(out)
    tool_msgs = [m for m in out if m["role"] == "tool"]
    assert tool_msgs[0]["content"].startswith(STUB_PREFIX) and "cat file0" in tool_msgs[0]["content"]
    assert not tool_msgs[-1]["content"].startswith(STUB_PREFIX)
    assert not tool_msgs[-2]["content"].startswith(STUB_PREFIX)
    assert llm.requests == []  # stage 1 needs no LLM


def test_stage2_summary_reuses_prefix_and_keeps_tail(settings):
    llm = FakeLLM([reply("## Goal\nfix bugs")])
    msgs = history(12)
    out = compactor(settings, llm, clear_target=0.0).maybe_compact(msgs, [])

    req = llm.requests[0]
    assert req.tool_choice == "auto", "DeepSeek drops `tools` from the prompt on tool_choice=none: cache miss"
    assert req.messages[:-1] == msgs, "summary request must reuse the history as already sent, or the cache misses"
    assert_valid_history(out)
    assert out[:2] == msgs[:2]
    assert "fix bugs" in out[2]["content"] and "# Skill git" in out[3]["content"]
    assert out[-2:] == msgs[-2:]  # stage 1 could not reach the target, so only the last turn is kept
    assert len(out) < len(msgs)


def test_compaction_leaves_headroom(settings):
    c = compactor(settings, FakeLLM([reply("## Goal\nsummary")]))
    out = c.maybe_compact(history(8), [])
    assert out is not None
    nxt = [*out, *history(1, 200)[2:]]
    assert c.maybe_compact(nxt, []) is nxt  # one more small turn must not trigger another compaction


@pytest.mark.parametrize(("tool", "args"), [("load_skill", {"name": "git"}), ("search_tools", {"query": "git diff"})])
def test_stage1_keeps_instructions_and_found_schemas(make_agent, tool, args):
    def heavy_step(msgs):
        return reply("", call("bash", command="python3 -c \"print('x' * 4000)\""), prompt_tokens=chars(msgs) // 3)

    opening = reply("", call(tool, **args))
    agent, llm = make_agent([opening, *[heavy_step] * 10, reply("done")], context_window=20_000, keep_recent_turns=2)

    result = agent.run("task")

    assert result.stats.compactions_stage1 >= 1 and result.stats.compactions_stage2 == 0
    outputs = [m["content"] for m in llm.requests[-1].messages if m["role"] == "tool"]
    assert outputs[1].startswith(STUB_PREFIX)  # the data output right after it is cleared
    assert not outputs[0].startswith(STUB_PREFIX)


def test_long_run_does_not_rewrite_history_every_turn(make_agent):
    """Regression: compaction used to fire on every turn once the protected recent turns were big,
    rewriting one more message in the middle each time (a sliding window that kills the prompt cache).
    Old logic: 17 rewrites here, fixed: 8."""

    def heavy_step(msgs):
        command = "python3 -c \"print('x' * 4000)\""
        calls = [call("bash", command=command), call("bash", command=command)]
        return reply("", *calls, prompt_tokens=chars(msgs) // 3)

    turns = 30
    agent, llm = make_agent(
        [heavy_step] * turns + [reply("done")],
        summary=reply("## Goal\nsummary"),
        context_window=30_000,
        max_turns=turns + 5,
    )

    result = agent.run("task")

    assert result.stats.stop_reason == "done"
    main = [r for r in llm.requests if r.messages[-1]["content"] != SUMMARY_PROMPT]
    breaks = sum(1 for a, b in itertools.pairwise(main) if b.messages[: len(a.messages)] != a.messages)
    assert result.stats.compactions_stage1 >= 1
    assert breaks <= turns // 3, f"history rewritten {breaks} times in {turns} turns"


def test_summary_falls_back_when_model_calls_a_tool_instead(settings):
    llm = FakeLLM([reply("", call("bash", command="ls")), reply("## Goal\nsummary")])
    out = compactor(settings, llm, clear_target=0.0).maybe_compact(history(12), [])
    assert [r.tool_choice for r in llm.requests] == ["auto", "none"]
    assert "## Goal" in out[2]["content"]


def test_call_log_keeps_exact_arguments_across_summaries(settings):
    llm = FakeLLM([], summary=reply("summary"))
    comp = compactor(settings, llm)

    def turn(i: int, result: str = "ok") -> list[dict]:
        args = f'{{"name": "submit", "arguments": {{"batch": {i}}}}}'
        return [
            {
                "role": "assistant",
                "content": None,
                "tool_calls": [
                    {"id": f"c{i}", "type": "function", "function": {"name": "use_tool", "arguments": args}}
                ],
            },
            {"role": "tool", "tool_call_id": f"c{i}", "content": result},
        ]

    head = [{"role": "system", "content": "s"}, {"role": "user", "content": "task"}]
    messages = head + turn(1) + turn(2, "Error: rejected") + turn(3) + turn(4) + turn(5) + turn(6)
    messages = comp.compact(messages, [], force=True)
    messages += turn(7) + turn(8) + turn(9) + turn(10)
    messages = comp.compact(messages, [], force=True)

    assert_valid_history(messages)
    note = messages[3]["content"]
    assert [f'submit {{"batch":{i}}}' in note for i in range(1, 7)] == [True] * 6
    assert 'submit {"batch":2} -> failed' in note
    assert note.count('submit {"batch":1}') == 1


def test_notice_in_a_cleared_output_and_the_full_call_log_survive(settings):
    llm = FakeLLM([], summary=reply("summary"))
    comp = compactor(settings, llm, keep_recent_turns=1)
    messages = history(6)
    messages[3]["content"] = "Batch 1\nNOTICE: keep me\n" + messages[3]["content"]

    cleared = clear_tool_outputs(messages, 1, 0, chars, frozenset())
    assert cleared[3]["content"].startswith(STUB_PREFIX) and "NOTICE: keep me" in cleared[3]["content"]

    note = comp.compact(messages, [], force=True)[3]["content"]
    saved = (settings.state_dir / "calls.log").read_text().splitlines()
    assert ".art_seed/calls.log" in note
    assert len(saved) == 5 and all(line in note for line in saved)
