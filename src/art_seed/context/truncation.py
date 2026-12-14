"""Stage 0 of context management: cap a tool output before it enters the history."""

from pathlib import Path


def truncate_output(text: str, limit: int, spill_dir: Path, call_id: str) -> str:
    """Keep head and tail of an oversized output; the full text goes to a file the model can grep or read."""
    if len(text) <= limit:
        return text
    spill_dir.mkdir(parents=True, exist_ok=True)
    spill = spill_dir / f"{call_id}.txt"
    spill.write_text(text)
    head, tail = text[: limit * 2 // 3], text[-limit // 3 :]
    omitted = text[len(head) : len(text) - len(tail)].count("\n")
    return (
        f"{head}\n\n[... {omitted} lines / {len(text) - len(head) - len(tail)} chars omitted. Full output saved "
        f"to {spill.as_posix()}; use grep or read_file with offset on it instead of re-running.]\n\n{tail}"
    )
