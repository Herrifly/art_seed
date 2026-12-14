import sys
from pathlib import Path

from art_seed.errors import ToolError
from art_seed.tools.base import Tool, ToolContext, params

sys.path.insert(0, str(Path(__file__).parents[2]))
import wms


def next_batch(ctx: ToolContext) -> str:
    return wms.next_batch(ctx.workdir)


def submit_batch(ctx: ToolContext, batch: int, record_ids: list[str]) -> str:
    try:
        return wms.submit_batch(ctx.workdir, batch, record_ids)
    except ValueError as exc:
        raise ToolError(str(exc)) from None


TOOLS = [
    Tool("warehouse_next_batch", "Get the current batch of warehouse movement records.", params([]), next_batch),
    Tool(
        "warehouse_submit_batch",
        "Submit the flagged record ids of the current batch.",
        params(
            ["batch", "record_ids"],
            batch={"type": "integer"},
            record_ids={"type": "array", "items": {"type": "string"}},
        ),
        submit_batch,
    ),
]
