"""Helpers shared by the search tools: regex compilation and the file walk."""

import re
from collections.abc import Iterator
from pathlib import Path

from art_seed.errors import ToolError

SKIP_DIRS = {".git", ".venv", "venv", "node_modules", "__pycache__", ".art_seed", ".pytest_cache", ".ruff_cache"}


def compile_regex(pattern: str) -> re.Pattern[str]:
    try:
        return re.compile(pattern)
    except re.error as exc:
        raise ToolError(f"Invalid regex: {exc}") from None


def iter_files(root: Path, glob: str) -> Iterator[Path]:
    """Sorted files under root matching glob, without the SKIP_DIRS. Nothing outside root: neither through ".."
    in the glob nor through a symlink."""
    for path in sorted(root.rglob(glob)):
        if not path.is_file() or not path.resolve().is_relative_to(root.resolve()):
            continue
        if not SKIP_DIRS.intersection(path.relative_to(root).parts):
            yield path
