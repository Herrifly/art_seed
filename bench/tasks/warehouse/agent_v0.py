"""The original agent (bench/baseline/main_v0.py) with the two warehouse tools next to bash.

v0 has no skills, so it gets the tools directly in `tools`. Its loop and history handling stay as they are.
"""

import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import wms  # noqa: E402

source = (HERE.parents[1] / "baseline" / "main_v0.py").read_text()
definitions, entry = source.split('if __name__ == "__main__":')
agent: dict = {"__name__": "__main__"}
exec(definitions, agent)

WMS_TOOLS = {
    "warehouse_next_batch": (
        "Get the current batch of warehouse movement records.",
        {},
        lambda: wms.next_batch(Path.cwd()),
    ),
    "warehouse_submit_batch": (
        "Submit the flagged record ids of the current batch.",
        {"batch": {"type": "integer"}, "record_ids": {"type": "array", "items": {"type": "string"}}},
        lambda batch, record_ids: wms.submit_batch(Path.cwd(), batch, record_ids),
    ),
}
agent["LLM_TOOLS"] += [
    {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {"type": "object", "properties": props, "required": list(props)},
        },
    }
    for name, (description, props, _) in WMS_TOOLS.items()
]
bash_only = agent["call_tool"]


def call_tool(name: str, arguments: dict) -> str:
    if name not in WMS_TOOLS:
        return bash_only(name, arguments)
    try:
        return WMS_TOOLS[name][2](**arguments)
    except Exception as exc:
        return f"Error calling {name}: {exc}"


agent["call_tool"] = call_tool
exec("if True:" + entry, agent)
