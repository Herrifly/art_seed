"""Model mistakes must come back as errors, and no tool may leave the working directory."""

import sqlite3
import zipfile

import httpx
import pytest

from art_seed.context.summary import call_lines
from art_seed.errors import LLMError
from art_seed.llm.client import OpenAICompatClient
from art_seed.llm.types import ToolCall
from art_seed.skills.loader import load_skills
from art_seed.tools.base import ToolContext
from art_seed.tools.common import iter_files
from art_seed.tools.files import EDIT_FILE, READ_FILE
from art_seed.tools.registry import ToolRegistry


@pytest.fixture
def run(tmp_path):
    workdir = tmp_path / "wd"
    workdir.mkdir()
    registry = ToolRegistry(
        ToolContext(workdir=workdir, bash_timeout=5),
        [READ_FILE, EDIT_FILE],
        load_skills(),
        "eager",
        output_limit=8_000,
        spill_dir=workdir / "out",
    )
    return lambda name, arguments: registry.execute(ToolCall("1", name, arguments))


@pytest.mark.parametrize(
    ("name", "arguments"),
    [
        ("edit_file", '{"path": "bin", "old_text": "a", "new_text": "b"}'),
        ("read_file", '{"path": "a\\u0000b"}'),
        ("archive_list", '{"path": "bad.zip"}'),
        ("http_get", '{"url": "http://a:abc/"}'),
    ],
)
def test_model_mistakes_are_returned_as_errors(run, tmp_path, name, arguments):
    (tmp_path / "wd" / "bin").write_bytes(b"\xff\xfe\x00a")
    with zipfile.ZipFile(tmp_path / "wd" / "bad.zip", "w") as zf:
        zf.writestr("x", "y" * 100)
    data = (tmp_path / "wd" / "bad.zip").read_bytes()
    (tmp_path / "wd" / "bad.zip").write_bytes(data[:10] + data[-22:])  # valid end record, broken directory
    assert run(name, arguments).is_error


def test_glob_cannot_leave_the_working_directory(tmp_path):
    (tmp_path / "wd").mkdir()
    (tmp_path / "secret.txt").write_text("secret")
    assert list(iter_files(tmp_path / "wd", "../*")) == []


def test_replace_leaves_non_utf8_files_alone(run, tmp_path):
    (tmp_path / "wd" / "latin.txt").write_bytes(b"caf\xe9 a\r\n")
    run("replace_in_files", '{"pattern": "a", "replacement": "b", "glob": "*.txt", "dry_run": false}')
    assert (tmp_path / "wd" / "latin.txt").read_bytes() == b"caf\xe9 a\r\n"


def test_sqlite_path_cannot_be_used_to_escape(run, tmp_path):
    with sqlite3.connect(tmp_path / "o.db") as conn:
        conn.execute("create table t (x)")
    result = run("sqlite_query", '{"db": "%2e%2e/o.db", "sql": "select name from sqlite_master"}')
    assert result.is_error


@pytest.mark.parametrize("body", [b"<html>", b'{"choices": []}'])
def test_malformed_200_is_an_llm_error(settings, body):
    transport = httpx.MockTransport(lambda request: httpx.Response(200, content=body))
    client = OpenAICompatClient(settings, transport=transport)
    with pytest.raises(LLMError):
        client.complete([], [])


def test_stubbed_failure_is_still_marked_in_the_call_log():
    stub = "[output cleared to save context: bash({}) -> 'Error: boom', 9 lines; re-run if needed]"
    messages = [
        {"role": "assistant", "tool_calls": [{"id": "1", "function": {"name": "bash", "arguments": '{"c": 1}'}}]},
        {"role": "tool", "tool_call_id": "1", "content": stub},
    ]
    assert call_lines(messages) == ['bash {"c":1} -> failed']


def test_failed_summary_request_ends_the_run_with_a_report(make_agent, monkeypatch):
    agent, _ = make_agent([])

    def fail(messages, tools):
        raise LLMError("HTTP 500")

    monkeypatch.setattr(agent._compactor, "maybe_compact", fail)
    assert agent.run("task").stats.stop_reason == "llm_error"
