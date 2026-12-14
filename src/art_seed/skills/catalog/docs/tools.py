import re

from art_seed.tools.base import Tool, ToolContext, params
from art_seed.tools.policy import resolve_in_workdir

HEADING_RX = re.compile(r"^(#{1,6})\s+(.*)$")


def markdown_outline(ctx: ToolContext, path: str) -> str:
    lines = resolve_in_workdir(ctx.workdir, path).read_text().splitlines()
    out = [f"{n}: {line}" for n, line in enumerate(lines, 1) if HEADING_RX.match(line)]
    return "\n".join(out) or "No headings."


def upsert_section(ctx: ToolContext, path: str, heading: str, body: str, level: int = 2) -> str:
    target = resolve_in_workdir(ctx.workdir, path)
    lines = target.read_text().splitlines() if target.exists() else []
    start = next((i for i, ln in enumerate(lines) if (m := HEADING_RX.match(ln)) and m[2].strip() == heading), None)
    section = [f"{'#' * level} {heading}", "", *body.strip().splitlines(), ""]
    if start is None:
        lines += ([""] if lines and lines[-1] else []) + section
        action = "appended"
    else:
        own = len(HEADING_RX.match(lines[start])[1])
        end = next(
            (i for i in range(start + 1, len(lines)) if (m := HEADING_RX.match(lines[i])) and len(m[1]) <= own),
            len(lines),
        )
        lines[start:end] = section
        action = "replaced"
    target.write_text("\n".join(lines).rstrip() + "\n")
    return f"Section {heading!r} {action} in {path}"


TOOLS = [
    Tool(
        "markdown_outline",
        "List Markdown headings of a file with line numbers.",
        params(["path"], path={"type": "string"}),
        markdown_outline,
    ),
    Tool(
        "upsert_section",
        "Replace the body of the Markdown section with this exact heading text, or append "
        "the section at the end of the file if it does not exist.",
        params(
            ["path", "heading", "body"],
            path={"type": "string"},
            heading={"type": "string"},
            body={"type": "string"},
            level={"type": "integer", "description": "Heading level, default 2."},
        ),
        upsert_section,
    ),
]
