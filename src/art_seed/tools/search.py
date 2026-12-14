from art_seed.tools.base import Tool, ToolContext, params
from art_seed.tools.common import compile_regex, iter_files
from art_seed.tools.policy import resolve_in_workdir

MAX_MATCHES = 100


def grep(ctx: ToolContext, pattern: str, path: str = ".", glob: str = "*") -> str:
    rx = compile_regex(pattern)
    root = resolve_in_workdir(ctx.workdir, path)
    files = [root] if root.is_file() else iter_files(root, glob)
    matches: list[str] = []
    total = 0
    for file in files:
        try:
            lines = file.read_text(errors="strict").splitlines()
        except (UnicodeDecodeError, OSError):
            continue
        rel = file.relative_to(ctx.workdir.resolve())
        for n, line in enumerate(lines, 1):
            if rx.search(line):
                total += 1
                if len(matches) < MAX_MATCHES:
                    matches.append(f"{rel}:{n}: {line[:300]}")
    if not matches:
        return "No matches."
    more = f"\n... {total - MAX_MATCHES} more matches, narrow the pattern" if total > MAX_MATCHES else ""
    return "\n".join(matches) + more


GREP = Tool(
    "grep",
    f"Search files for a Python regex. Returns file:line: text, at most {MAX_MATCHES} matches.",
    params(
        ["pattern"],
        pattern={"type": "string"},
        path={"type": "string", "description": "File or directory, default '.'."},
        glob={"type": "string", "description": "Filename glob, e.g. '*.py'."},
    ),
    grep,
)
