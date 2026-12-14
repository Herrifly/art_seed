"""The warehouse benchmark must be sound: correct answers pass, a forgotten rule fails, the skill works."""

import importlib.util
import sys
from pathlib import Path

from art_seed.llm.types import ToolCall
from art_seed.skills.loader import CATALOG_DIR, load_skills
from art_seed.tools.base import ToolContext
from art_seed.tools.registry import ToolRegistry

TASK = Path(__file__).parents[1] / "bench" / "tasks" / "warehouse"
sys.path.insert(0, str(TASK))
import wms  # noqa: E402

spec = importlib.util.spec_from_file_location("warehouse_verify", TASK / "verify.py")
warehouse_verify = importlib.util.module_from_spec(spec)
spec.loader.exec_module(warehouse_verify)


def solve(workdir: Path, answer) -> dict:
    for batch in range(1, wms.BATCHES + 1):
        wms.submit_batch(workdir, batch, answer(batch))
    total = sum(len(wms.expected(b)) for b in range(1, wms.BATCHES + 1))
    (workdir / "AUDIT.md").write_text(f"Code {wms.AUDIT_CODE}, total {total}\n")
    return warehouse_verify.verify(workdir)


def test_correct_answers_pass(tmp_path):
    assert solve(tmp_path, lambda b: sorted(wms.expected(b)))["success"]


def test_forgetting_the_rule_change_fails(tmp_path):
    hold_only = lambda b: [r["id"] for r in wms.records(b) if r["zone"] == "C" and r["status"] == "HOLD"]  # noqa: E731
    result = solve(tmp_path, hold_only)
    assert not result["success"]
    assert result["wrong_batches"] == list(range(wms.RULE_BATCH, wms.BATCHES + 1))


def test_notices_are_shown_with_their_batch_only(tmp_path):
    seen = {}
    for batch in range(1, wms.BATCHES + 1):
        seen[batch] = "NOTICE" in wms.next_batch(tmp_path)
        wms.submit_batch(tmp_path, batch, [])
    assert [b for b, has in seen.items() if has] == [wms.CODE_BATCH, wms.RULE_BATCH]


def test_tools_are_reachable_only_after_loading_the_skill(tmp_path):
    registry = ToolRegistry(
        ToolContext(workdir=tmp_path, bash_timeout=5),
        [],
        load_skills(CATALOG_DIR, TASK / "skills"),
        "lazy",
        output_limit=8_000,
        spill_dir=tmp_path,
    )
    call = ToolCall("1", "use_tool", '{"name": "warehouse_next_batch", "arguments": {}}')
    assert registry.execute(call).is_error
    registry.execute(ToolCall("2", "load_skill", '{"name": "warehouse"}'))
    output = registry.execute(call).output
    assert output.startswith("Batch 1 of") and "truncated" not in output


def test_submissions_are_not_visible_in_the_workdir(tmp_path):
    wms.submit_batch(tmp_path, 1, ["M01-01"])
    assert not list(tmp_path.iterdir())
