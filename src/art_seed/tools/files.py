from art_seed.errors import ToolError
from art_seed.tools.base import Tool, ToolContext, params
from art_seed.tools.policy import resolve_in_workdir


def read_file(ctx: ToolContext, path: str, offset: int = 1, limit: int = 300) -> str:
    target = resolve_in_workdir(ctx.workdir, path)
    if not target.is_file():
        raise ToolError(f"Not a file: {path}")
    lines = target.read_text(errors="replace").splitlines()
    start = max(offset, 1)
    chunk = lines[start - 1 : start - 1 + limit]
    body = "\n".join(f"{n:>5}  {line}" for n, line in enumerate(chunk, start))
    rest = len(lines) - (start - 1 + len(chunk))
    return body + (f"\n... {rest} more lines (use offset={start + len(chunk)})" if rest > 0 else "")


def write_file(ctx: ToolContext, path: str, content: str) -> str:
    target = resolve_in_workdir(ctx.workdir, path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content)
    return f"Wrote {len(content.splitlines())} lines to {path}"


def edit_file(ctx: ToolContext, path: str, old_text: str, new_text: str, replace_all: bool = False) -> str:
    target = resolve_in_workdir(ctx.workdir, path)
    if not target.is_file():
        raise ToolError(f"Not a file: {path}")
    text = target.read_text()
    count = text.count(old_text)
    if count == 0:
        raise ToolError(f"old_text not found in {path}. Re-read the file and copy the exact text.")
    if count > 1 and not replace_all:
        raise ToolError(f"old_text occurs {count} times in {path}. Add context to make it unique or set replace_all.")
    target.write_text(text.replace(old_text, new_text) if replace_all else text.replace(old_text, new_text, 1))
    return f"Edited {path}: {count if replace_all else 1} replacement(s)"


_PATH = {"type": "string", "description": "Path relative to the working directory."}

READ_FILE = Tool(
    "read_file",
    "Read a text file with line numbers. Use offset/limit for big files.",
    params(
        ["path"],
        path=_PATH,
        offset={"type": "integer", "description": "First line, 1-based."},
        limit={"type": "integer", "description": "Max lines, default 300."},
    ),
    read_file,
)
WRITE_FILE = Tool(
    "write_file",
    "Create or overwrite a file with the given content.",
    params(["path", "content"], path=_PATH, content={"type": "string"}),
    write_file,
)
EDIT_FILE = Tool(
    "edit_file",
    "Replace an exact text fragment in a file. old_text must match exactly and be unique.",
    params(
        ["path", "old_text", "new_text"],
        path=_PATH,
        old_text={"type": "string"},
        new_text={"type": "string"},
        replace_all={"type": "boolean"},
    ),
    edit_file,
)
