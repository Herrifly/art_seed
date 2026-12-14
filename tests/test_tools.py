import time

import pytest

from art_seed.context.truncation import truncate_output
from art_seed.errors import PolicyViolation, ToolError
from art_seed.skills.catalog.text.tools import count_lines, replace_in_files
from art_seed.tools.base import ToolContext
from art_seed.tools.bash import bash
from art_seed.tools.files import edit_file, read_file
from art_seed.tools.policy import check_command, resolve_in_workdir
from art_seed.tools.search import grep


@pytest.fixture
def ctx(tmp_path):
    return ToolContext(workdir=tmp_path, bash_timeout=5)


def test_bash_stdin_is_closed(ctx):
    start = time.monotonic()
    assert bash(ctx, "cat").startswith("exit=0")
    assert time.monotonic() - start < 2


def test_bash_timeout_kills_process_group(ctx):
    start = time.monotonic()
    with pytest.raises(ToolError, match="timed out"):
        bash(ctx, "sleep 30 & sleep 30", timeout=1)
    assert time.monotonic() - start < 5


def test_bash_survives_invalid_utf8(ctx):
    assert "�" in bash(ctx, r"printf '\377\376'")


@pytest.mark.parametrize("cmd", ["sudo ls", "rm -rf /", "rm -rf ~", "git push origin main", "mkfs.ext4 /dev/sda"])
def test_policy_blocks_dangerous_commands(cmd):
    with pytest.raises(PolicyViolation):
        check_command(cmd)


@pytest.mark.parametrize("cmd", ["rm -rf build/", "rm -rf ./dist", "git status"])
def test_policy_allows_normal_commands(cmd):
    check_command(cmd)


def test_paths_outside_workdir_are_refused(tmp_path):
    with pytest.raises(PolicyViolation):
        resolve_in_workdir(tmp_path, "../etc/passwd")


def test_edit_file_requires_unique_match(ctx, tmp_path):
    (tmp_path / "a.py").write_text("x = 1\nx = 1\n")
    with pytest.raises(ToolError, match="2 times"):
        edit_file(ctx, "a.py", "x = 1", "x = 2")
    with pytest.raises(ToolError, match="not found"):
        edit_file(ctx, "a.py", "y", "z")
    edit_file(ctx, "a.py", "x = 1", "x = 2", replace_all=True)
    assert (tmp_path / "a.py").read_text() == "x = 2\nx = 2\n"


def test_read_file_paginates(ctx, tmp_path):
    (tmp_path / "f.txt").write_text("\n".join(f"line{i}" for i in range(1, 11)))
    out = read_file(ctx, "f.txt", offset=3, limit=2)
    assert "line3" in out and "line4" in out and "line5" not in out and "offset=5" in out


def test_truncation_spills_full_output(tmp_path):
    text = "\n".join(f"row {i}" for i in range(5000))
    out = truncate_output(text, 1000, tmp_path, "c1")
    assert len(out) < 1300 and "row 0" in out and "row 4999" in out
    assert (tmp_path / "c1.txt").read_text() == text
    assert truncate_output("short", 1000, tmp_path, "c2") == "short"


def test_secrets_are_not_inherited_by_commands(ctx, monkeypatch):
    monkeypatch.setenv("ART_LLM_API_KEY", "sk-secret")
    monkeypatch.setenv("GITHUB_TOKEN", "ghp-secret")
    monkeypatch.setenv("SAFE_VAR", "visible")
    out = bash(ctx, "env")
    assert "sk-secret" not in out and "ghp-secret" not in out and "SAFE_VAR=visible" in out


def test_search_tools_skip_service_dirs_and_reject_bad_regex(ctx, tmp_path):
    (tmp_path / ".venv").mkdir()
    (tmp_path / ".venv" / "lib.py").write_text("needle\n")
    (tmp_path / "a.py").write_text("needle\n")
    assert grep(ctx, "needle") == "a.py:1: needle"
    assert grep(ctx, "needle", path="a.py") == "a.py:1: needle"
    assert replace_in_files(ctx, "needle", "x", "*.py") == "DRY RUN, nothing written.\na.py: 1 replacement(s)"
    assert count_lines(ctx) == "       1  .py"
    with pytest.raises(ToolError, match="Invalid regex"):
        grep(ctx, "(")
    with pytest.raises(ToolError, match="Invalid regex"):
        replace_in_files(ctx, "(", "x", "*")
