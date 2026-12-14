import re
from collections import Counter

from art_seed.errors import ToolError
from art_seed.tools.base import Tool, ToolContext, params
from art_seed.tools.common import compile_regex
from art_seed.tools.policy import resolve_in_workdir

LEVEL_RX = re.compile(r"\b(TRACE|DEBUG|INFO|NOTICE|WARN(?:ING)?|ERROR|CRITICAL|FATAL)\b")
NOISE_RX = re.compile(r"\b[0-9a-f]{6,}\b|\d+")


def _lines(ctx: ToolContext, path: str) -> list[str]:
    target = resolve_in_workdir(ctx.workdir, path)
    if not target.is_file():
        raise ToolError(f"Not a file: {path}")
    return target.read_text(errors="replace").splitlines()


def log_stats(ctx: ToolContext, path: str, top: int = 10) -> str:
    lines = _lines(ctx, path)
    levels: Counter[str] = Counter()
    messages: Counter[str] = Counter()
    for line in lines:
        if m := LEVEL_RX.search(line):
            levels[m.group(1)] += 1
            if m.group(1) not in ("INFO", "DEBUG", "TRACE"):
                messages[f"{m.group(1)} {NOISE_RX.sub('#', line[m.end() :].strip())[:120]}"] += 1
    out = [f"lines={len(lines)}", "levels: " + ", ".join(f"{k}={v}" for k, v in levels.most_common())]
    out += ["top non-info messages (numbers/hex replaced by #):"]
    out += [f"{n:>6}  {msg}" for msg, n in messages.most_common(top)]
    return "\n".join(out)


def log_search(ctx: ToolContext, path: str, pattern: str, max_lines: int = 40) -> str:
    rx = compile_regex(pattern)
    hits = [f"{n}: {line[:300]}" for n, line in enumerate(_lines(ctx, path), 1) if rx.search(line)]
    more = f"\n... {len(hits) - max_lines} more" if len(hits) > max_lines else ""
    return ("\n".join(hits[:max_lines]) + more) if hits else "No matches."


def log_first(ctx: ToolContext, path: str, pattern: str) -> str:
    rx = compile_regex(pattern)
    for n, line in enumerate(_lines(ctx, path), 1):
        if rx.search(line):
            return f"{n}: {line[:500]}"
    return "No matches."


def log_window(ctx: ToolContext, path: str, line: int, before: int = 10, after: int = 10) -> str:
    lines = _lines(ctx, path)
    start, end = max(1, line - before), min(len(lines), line + after)
    return "\n".join(f"{n}: {lines[n - 1][:300]}" for n in range(start, end + 1))


_PATH = {"type": "string", "description": "Log file path."}
TOOLS = [
    Tool(
        "log_stats",
        "Summarize a log file: total lines, count per level, and the most frequent "
        "WARN/ERROR/CRITICAL messages with numbers and hex ids normalized so similar lines group together.",
        params(["path"], path=_PATH, top={"type": "integer", "description": "How many top messages."}),
        log_stats,
    ),
    Tool(
        "log_search",
        "List log lines matching a regex with their line numbers, capped at max_lines.",
        params(
            ["path", "pattern"],
            path=_PATH,
            pattern={"type": "string"},
            max_lines={"type": "integer", "description": "Default 40."},
        ),
        log_search,
    ),
    Tool(
        "log_first",
        "Return the first log line matching a regex, with its line number.",
        params(["path", "pattern"], path=_PATH, pattern={"type": "string"}),
        log_first,
    ),
    Tool(
        "log_window",
        "Show the lines around a given line number of a log file.",
        params(
            ["path", "line"],
            path=_PATH,
            line={"type": "integer"},
            before={"type": "integer"},
            after={"type": "integer"},
        ),
        log_window,
    ),
]
