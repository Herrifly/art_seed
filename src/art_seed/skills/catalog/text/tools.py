import difflib
from collections import Counter

from art_seed.tools.base import Tool, ToolContext, params
from art_seed.tools.common import compile_regex, iter_files
from art_seed.tools.policy import resolve_in_workdir


def diff_files(ctx: ToolContext, a: str, b: str) -> str:
    left = resolve_in_workdir(ctx.workdir, a).read_text().splitlines()
    right = resolve_in_workdir(ctx.workdir, b).read_text().splitlines()
    diff = list(difflib.unified_diff(left, right, a, b, lineterm=""))
    return "\n".join(diff) if diff else "Files are identical."


def replace_in_files(ctx: ToolContext, pattern: str, replacement: str, glob: str, dry_run: bool = True) -> str:
    rx = compile_regex(pattern)
    root = ctx.workdir.resolve()
    report = []
    for f in iter_files(root, glob):
        try:
            text = f.read_bytes().decode()
        except UnicodeDecodeError:
            continue  # rewriting it would corrupt the bytes
        new, n = rx.subn(replacement, text)
        if n:
            report.append(f"{f.relative_to(root)}: {n} replacement(s)")
            if not dry_run:
                f.write_bytes(new.encode())
    prefix = "DRY RUN, nothing written.\n" if dry_run else ""
    return prefix + ("\n".join(report) if report else "No matches.")


def count_lines(ctx: ToolContext, glob: str = "*") -> str:
    root = ctx.workdir.resolve()
    by_ext: Counter[str] = Counter()
    for f in iter_files(root, glob):
        try:
            by_ext[f.suffix or f.name] += len(f.read_text().splitlines())
        except (UnicodeDecodeError, OSError):
            continue
    return "\n".join(f"{n:>8}  {ext}" for ext, n in by_ext.most_common(30)) or "No files."


TOOLS = [
    Tool(
        "diff_files",
        "Unified diff between two text files.",
        params(["a", "b"], a={"type": "string"}, b={"type": "string"}),
        diff_files,
    ),
    Tool(
        "replace_in_files",
        "Regex search-and-replace across all files matching a glob (recursive). "
        "dry_run=true (default) only reports how many replacements each file would get.",
        params(
            ["pattern", "replacement", "glob"],
            pattern={"type": "string"},
            replacement={"type": "string"},
            glob={"type": "string"},
            dry_run={"type": "boolean"},
        ),
        replace_in_files,
    ),
    Tool(
        "count_lines",
        "Count lines of text files grouped by extension (skips VCS and virtualenv dirs).",
        params(glob={"type": "string", "description": "Default '*'."}),
        count_lines,
    ),
]
