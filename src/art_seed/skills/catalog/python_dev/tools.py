import sys

from art_seed.skills.helpers import sh
from art_seed.tools.base import Tool, ToolContext, params


def run_pytest(ctx: ToolContext, path: str = "", k: str = "", quiet: bool = True, maxfail: int = 0) -> str:
    argv = [sys.executable, "-m", "pytest", "-p", "no:cacheprovider"]
    argv += ["-q", "--tb=line", "-rf"] if quiet else ["--tb=short"]
    argv += [f"--maxfail={maxfail}"] if maxfail else []
    argv += ["-k", k] if k else []
    argv += [path] if path else []
    return sh(ctx, *argv, timeout=300)


def ruff_check(ctx: ToolContext, path: str = ".") -> str:
    return sh(ctx, sys.executable, "-m", "ruff", "check", "--output-format=concise", path)


def ruff_format(ctx: ToolContext, path: str) -> str:
    return sh(ctx, sys.executable, "-m", "ruff", "format", path)


def python_run(ctx: ToolContext, code: str) -> str:
    return sh(ctx, sys.executable, "-c", code, timeout=60)


TOOLS = [
    Tool(
        "run_pytest",
        "Run the pytest suite (or a subset) in the working directory. quiet=true gives one line "
        "per failure; quiet=false gives short tracebacks. Use k to select tests by name expression.",
        params(
            path={"type": "string", "description": "Test file or directory."},
            k={"type": "string", "description": "pytest -k expression."},
            quiet={"type": "boolean", "description": "Default true."},
            maxfail={"type": "integer", "description": "Stop after N failures, 0 = no limit."},
        ),
        run_pytest,
    ),
    Tool(
        "ruff_check",
        "Lint Python files with ruff and list violations as path:line:col code message.",
        params(path={"type": "string", "description": "File or directory, default '.'."}),
        ruff_check,
    ),
    Tool(
        "ruff_format",
        "Format a Python file or directory in place with ruff format.",
        params(["path"], path={"type": "string"}),
        ruff_format,
    ),
    Tool(
        "python_run",
        "Execute a short Python snippet (python -c) in the working directory, 60 s timeout. "
        "Print what you need to see; nothing is returned implicitly.",
        params(["code"], code={"type": "string"}),
        python_run,
    ),
]
