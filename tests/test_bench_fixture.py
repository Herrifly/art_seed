"""The benchmark task itself must be sound: the raw repo fails verification, the reference solution passes."""

import shutil
import sys
from pathlib import Path

TASK = Path(__file__).parents[1] / "bench" / "tasks" / "inventory"
sys.path.insert(0, str(TASK))
from make_log import generate  # noqa: E402
from verify import verify  # noqa: E402


def make_workdir(tmp_path: Path, with_reference: bool) -> Path:
    wd = tmp_path / "wd"
    shutil.copytree(TASK / "repo", wd)
    generate(wd / "logs" / "app.log")
    if with_reference:
        shutil.copytree(TASK / "reference", wd, dirs_exist_ok=True)
        (wd / "README.md").write_text((wd / "README.md").read_text() + "\n`low-stock` ...\n")
    return wd


def test_raw_repo_fails(tmp_path):
    result = verify(make_workdir(tmp_path, False))
    assert not result["visible_tests"] and not result["hidden_tests"] and not result["success"]


def test_reference_passes(tmp_path):
    assert verify(make_workdir(tmp_path, True))["success"]


def test_log_is_deterministic(tmp_path):
    generate(tmp_path / "a.log")
    generate(tmp_path / "b.log")
    assert (tmp_path / "a.log").read_bytes() == (tmp_path / "b.log").read_bytes()
