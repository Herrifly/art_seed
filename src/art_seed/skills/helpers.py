"""Small helpers shared by skill tools."""

import shlex

from art_seed.tools.base import ToolContext
from art_seed.tools.bash import run_shell


def sh(ctx: ToolContext, *argv: str, timeout: int | None = None) -> str:
    code, out = run_shell(ctx, shlex.join(argv), timeout)
    return f"exit={code}\n{out}"
