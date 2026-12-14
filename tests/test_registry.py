import json

import pytest

from art_seed.factory import CORE_TOOLS
from art_seed.skills.loader import load_skills
from art_seed.tools.base import ToolContext
from art_seed.tools.registry import ToolRegistry
from tests.conftest import call


def registry(tmp_path, mode="lazy"):
    return ToolRegistry(
        ToolContext(tmp_path, 5),
        CORE_TOOLS,
        load_skills(),
        mode,
        output_limit=8000,
        spill_dir=tmp_path / ".art_seed" / "outputs",
    )


def names(reg):
    return [s["function"]["name"] for s in reg.schemas()]


def test_lazy_mode_exposes_only_core_and_meta_tools(tmp_path):
    reg = registry(tmp_path)
    assert names(reg) == [
        "bash",
        "read_file",
        "write_file",
        "edit_file",
        "grep",
        "search_tools",
        "load_skill",
        "use_tool",
    ]
    assert "log_analysis:" in reg.prompt_section().replace("- log_analysis:", "log_analysis:")


def test_eager_mode_exposes_everything(tmp_path):
    reg = registry(tmp_path, "eager")
    assert len(names(reg)) == 5 + 30
    assert len(json.dumps(reg.schemas())) > 3 * len(json.dumps(registry(tmp_path).schemas()))


def test_use_tool_requires_loaded_skill(tmp_path):
    reg = registry(tmp_path)
    res = reg.execute(call("use_tool", name="count_lines", arguments={}))
    assert res.is_error and "load_skill('text')" in res.output

    loaded = reg.execute(call("load_skill", name="text"))
    assert "count_lines" in loaded.output and reg.loaded == ["text"]
    assert not reg.execute(call("use_tool", name="count_lines", arguments={})).is_error
    assert "already loaded" in reg.execute(call("load_skill", name="text")).output


def test_direct_call_of_deferred_tool_gets_a_hint(tmp_path):
    res = registry(tmp_path).execute(call("log_stats", path="x.log"))
    assert res.is_error and "load_skill('log_analysis')" in res.output and "search_tools" in res.output


@pytest.mark.parametrize(
    ("tool_call", "expected"),
    [
        (call("nope"), "Unknown tool 'nope'"),
        (call("read_file"), "Invalid arguments for read_file"),
        (call("read_file", path="a", extra=1), "Additional properties"),
        (call("load_skill", name="missing"), "Invalid arguments for load_skill"),
        (call("bash", "[1, 2]"), "must be a JSON object"),
    ],
)
def test_model_fixable_errors(tmp_path, tool_call, expected):
    res = registry(tmp_path).execute(tool_call)
    assert res.is_error and expected in res.output


def test_schemas_are_constant_after_loading_skills(tmp_path):
    reg = registry(tmp_path)
    before = json.dumps(reg.schemas())
    reg.execute(call("load_skill", name="git"))
    assert json.dumps(reg.schemas()) == before
