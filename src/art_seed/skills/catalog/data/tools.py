import csv
import json
import sqlite3
import tomllib
from typing import Any

from art_seed.errors import ToolError
from art_seed.tools.base import Tool, ToolContext, params
from art_seed.tools.policy import resolve_in_workdir


def _walk(data: Any, key_path: str) -> Any:
    for part in filter(None, key_path.split(".")):
        try:
            data = data[int(part)] if isinstance(data, list) else data[part]
        except (KeyError, IndexError, ValueError, TypeError):
            raise ToolError(f"Path element {part!r} not found") from None
    return data


def _render(value: Any) -> str:
    if isinstance(value, dict):
        return "keys: " + ", ".join(map(str, value))
    return json.dumps(value, ensure_ascii=False, indent=1)[:6000]


def json_get(ctx: ToolContext, path: str, key_path: str = "") -> str:
    target = resolve_in_workdir(ctx.workdir, path)
    try:
        data = json.loads(target.read_text())
    except json.JSONDecodeError as exc:
        raise ToolError(f"Invalid JSON: {exc}") from None
    return _render(_walk(data, key_path))


def toml_get(ctx: ToolContext, path: str, key_path: str = "") -> str:
    target = resolve_in_workdir(ctx.workdir, path)
    try:
        data = tomllib.loads(target.read_text())
    except tomllib.TOMLDecodeError as exc:
        raise ToolError(f"Invalid TOML: {exc}") from None
    return _render(_walk(data, key_path))


def csv_summary(ctx: ToolContext, path: str, sample: int = 5) -> str:
    with resolve_in_workdir(ctx.workdir, path).open(newline="") as fh:
        rows = list(csv.reader(fh))
    if not rows:
        return "Empty file."
    body = "\n".join(",".join(r) for r in rows[1 : 1 + sample])
    return f"columns: {', '.join(rows[0])}\nrows: {len(rows) - 1}\nsample:\n{body}"


def sqlite_query(ctx: ToolContext, db: str, sql: str) -> str:
    uri = f"{resolve_in_workdir(ctx.workdir, db).as_uri()}?mode=ro"  # as_uri quotes %, ? and #
    try:
        with sqlite3.connect(uri, uri=True) as conn:
            cur = conn.execute(sql)
            rows = cur.fetchmany(200)
            cols = [d[0] for d in cur.description or []]
    except sqlite3.Error as exc:
        raise ToolError(f"SQLite error: {exc}") from None
    return "\n".join([" | ".join(cols)] + [" | ".join(map(str, r)) for r in rows])


TOOLS = [
    Tool(
        "json_get",
        "Read a JSON file and return the value at a dotted key path (e.g. 'items.0.price'). "
        "Objects are shown as their key list so you can drill down step by step.",
        params(["path"], path={"type": "string"}, key_path={"type": "string"}),
        json_get,
    ),
    Tool(
        "toml_get",
        "Read a TOML file and return the value at a dotted key path, e.g. 'project.dependencies'.",
        params(["path"], path={"type": "string"}, key_path={"type": "string"}),
        toml_get,
    ),
    Tool(
        "csv_summary",
        "Show CSV header, number of rows and the first sample rows.",
        params(["path"], path={"type": "string"}, sample={"type": "integer"}),
        csv_summary,
    ),
    Tool(
        "sqlite_query",
        "Run a read-only SQL query against a SQLite database file, up to 200 rows.",
        params(["db", "sql"], db={"type": "string"}, sql={"type": "string"}),
        sqlite_query,
    ),
]
