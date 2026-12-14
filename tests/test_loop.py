from art_seed.errors import ContextOverflowError
from tests.conftest import assert_valid_history, call, reply


def test_parallel_tool_calls_share_one_assistant_message(make_agent):
    c1, c2 = call("bash", command="echo one"), call("bash", command="echo two")
    agent, llm = make_agent([reply("running", c1, c2), reply("done")])

    result = agent.run("task")

    assert result.answer == "done" and result.stats.stop_reason == "done"
    history = llm.requests[1].messages
    assert_valid_history(history)
    assistant = [m for m in history if m["role"] == "assistant"]
    assert len(assistant) == 1 and len(assistant[0]["tool_calls"]) == 2
    assert "one" in history[-2]["content"] and "two" in history[-1]["content"]


def test_invalid_json_arguments_go_back_to_model(make_agent):
    agent, llm = make_agent([reply("", call("bash", '{"command": "ls"')), reply("fixed")])

    result = agent.run("task")

    assert result.stats.stop_reason == "done"
    assert llm.requests[1].messages[-1]["content"].startswith("Error: arguments are not valid JSON")
    assert result.stats.tool_errors == 1


def test_repeated_failing_call_gets_nudged_then_stopped(make_agent):
    script = [reply("", call("read_file", path="missing.txt")) for _ in range(5)]
    agent, llm = make_agent(script)

    result = agent.run("task")

    assert result.stats.stop_reason == "repeated_failures"
    nudges = [m for m in llm.requests[-1].messages if m["role"] == "user" and "[harness]" in m["content"]]
    assert len(nudges) == 1


def test_overflow_without_compaction_stops(make_agent):
    agent, _ = make_agent([ContextOverflowError("too long")], compaction=False)
    assert agent.run("task").stats.stop_reason == "context_overflow"


def test_overflow_triggers_forced_compaction_and_retry(make_agent):
    script = [reply("", call("bash", command=f"echo {i}")) for i in range(4)]
    script += [ContextOverflowError("maximum context length"), reply("## Goal\nsummary"), reply("finished")]
    agent, llm = make_agent(script, keep_recent_turns=1)

    result = agent.run("task")

    assert result.stats.stop_reason == "done"
    assert result.stats.compactions_stage2 == 1
    summary_request = llm.requests[5]
    assert summary_request.tool_choice == "auto"
    final = llm.requests[-1].messages
    assert_valid_history(final)
    assert final[2]["content"].startswith("Summary of earlier work")


def test_truncated_tool_call_is_retried_with_bigger_budget(make_agent, settings):
    cut = reply("", call("write_file", '{"path": "a.py", "content": "x'), finish="length")
    agent, llm = make_agent([cut, reply("", call("bash", command="true")), reply("ok")])

    assert agent.run("task").stats.stop_reason == "done"
    assert llm.requests[1].max_tokens == settings.max_output_tokens * 2


def test_prompt_prefix_is_stable_across_turns_in_lazy_mode(make_agent):
    script = [
        reply("", call("load_skill", name="text")),
        reply("", call("use_tool", name="count_lines", arguments={})),
        reply("done"),
    ]
    agent, llm = make_agent(script)

    agent.run("task")

    first = llm.requests[0]
    for req in llm.requests[1:]:
        assert req.tools == first.tools
        assert req.messages[: len(first.messages)] == first.messages
    for prev, nxt in zip(llm.requests, llm.requests[1:], strict=False):
        assert nxt.messages[: len(prev.messages)] == prev.messages, "history must be append-only"
