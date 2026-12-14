import pytest

from art_seed.skills.loader import load_skills
from art_seed.tools.tool_search import rank_tools
from tests.conftest import call
from tests.test_registry import registry


def found(query, **kwargs):
    return [tool.name for _, tool in rank_tools(query, load_skills(), **kwargs)]


@pytest.mark.parametrize(("query", "first"), [("git diff", "git_diff"), ("log error statistics", "log_stats")])
def test_best_match_comes_first(query, first):
    assert found(query)[0] == first


def test_rank_tools_respects_limit_and_ignores_noise_words():
    assert len(found("git", limit=2)) == 2
    assert found("the and for with a of") == []


def test_no_match_lists_skills(tmp_path):
    res = registry(tmp_path).execute(call("search_tools", query="qqqq zzzz"))
    assert not res.is_error
    assert res.output.startswith("No tools match 'qqqq zzzz'. Skills: archive, data,")


def test_found_tool_can_be_called_without_load_skill(tmp_path):
    reg = registry(tmp_path)
    res = reg.execute(call("search_tools", query="count lines"))
    assert "- count_lines: " in res.output and "required=[]" in res.output
    assert not reg.execute(call("use_tool", name="count_lines", arguments={})).is_error
    assert reg.loaded == []


def test_use_tool_without_search_or_load_gets_a_hint(tmp_path):
    res = registry(tmp_path).execute(call("use_tool", name="git_diff", arguments={}))
    assert res.is_error and "search_tools" in res.output and "load_skill('git')" in res.output


def test_use_tool_validates_arguments_of_found_tool(tmp_path):
    reg = registry(tmp_path)
    reg.execute(call("search_tools", query="count lines"))
    res = reg.execute(call("use_tool", name="count_lines", arguments={"nope": 1}))
    assert res.is_error and "Invalid arguments for count_lines" in res.output


def test_search_limit_is_capped(tmp_path):
    res = registry(tmp_path).execute(call("search_tools", query="file", limit=11))
    assert res.is_error and "Invalid arguments for search_tools" in res.output


def test_context_to_restore_has_loaded_skills_then_found_tools(tmp_path):
    reg = registry(tmp_path)
    assert reg.context_to_restore() == ""

    first = reg.execute(call("search_tools", query="git diff", limit=1))
    assert reg.execute(call("search_tools", query="git diff", limit=1)).output == first.output
    reg.execute(call("search_tools", query="count lines", limit=1))
    restored = reg.context_to_restore()
    assert restored.count("- git_diff: ") == 1
    assert restored.index("- git_diff: ") < restored.index("- count_lines: ")

    reg.execute(call("load_skill", name="text"))
    restored = reg.context_to_restore()
    assert restored.startswith("# Skill text")
    assert restored.count("- count_lines: ") == 1
    assert restored.index("# Skill text") < restored.index("- git_diff: ")


def test_eager_mode_has_no_meta_tools(tmp_path):
    res = registry(tmp_path, "eager").execute(call("search_tools", query="git"))
    assert res.is_error and "Unknown tool 'search_tools'" in res.output
