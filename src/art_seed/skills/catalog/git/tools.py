from art_seed.skills.helpers import sh
from art_seed.tools.base import Tool, ToolContext, params


def git_status(ctx: ToolContext) -> str:
    return sh(ctx, "git", "status", "--short", "--branch")


def git_diff(ctx: ToolContext, path: str = "", staged: bool = False, stat_only: bool = False) -> str:
    argv = ["git", "--no-pager", "diff"] + (["--cached"] if staged else []) + (["--stat"] if stat_only else [])
    return sh(ctx, *argv, *(["--", path] if path else []))


def git_log(ctx: ToolContext, n: int = 10, path: str = "") -> str:
    return sh(ctx, "git", "--no-pager", "log", f"-{n}", "--oneline", "--decorate", *(["--", path] if path else []))


def git_add(ctx: ToolContext, paths: list[str]) -> str:
    return sh(ctx, "git", "add", "--", *paths)


def git_commit(ctx: ToolContext, message: str) -> str:
    return sh(ctx, "git", "commit", "-m", message)


TOOLS = [
    Tool(
        "git_status",
        "Show branch and short status of the working tree (modified, staged, untracked files).",
        params(),
        git_status,
    ),
    Tool(
        "git_diff",
        "Show unified diff of working tree or staged changes. Optionally limit to one path or "
        "return only the per-file stat summary, which is much shorter for large change sets.",
        params(
            path={"type": "string", "description": "Limit diff to this path."},
            staged={"type": "boolean", "description": "Diff the index instead of the working tree."},
            stat_only={"type": "boolean", "description": "Only the --stat summary."},
        ),
        git_diff,
    ),
    Tool(
        "git_log",
        "Show recent commits as one line each, optionally only commits touching a path.",
        params(n={"type": "integer", "description": "Number of commits, default 10."}, path={"type": "string"}),
        git_log,
    ),
    Tool(
        "git_add",
        "Stage the given paths for the next commit.",
        params(["paths"], paths={"type": "array", "items": {"type": "string"}}),
        git_add,
    ),
    Tool(
        "git_commit",
        "Create a commit from staged changes with the given message.",
        params(["message"], message={"type": "string"}),
        git_commit,
    ),
]
