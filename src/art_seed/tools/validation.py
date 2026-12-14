"""Parsing and schema validation of tool call arguments. Both raise ToolError, which goes back to the model."""

import json
from typing import Any

import jsonschema

from art_seed.errors import ToolError
from art_seed.tools.base import Tool


def compact_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def parse_arguments(raw: str) -> dict[str, Any]:
    try:
        args = json.loads(raw or "{}")
    except json.JSONDecodeError as exc:
        raise ToolError(f"arguments are not valid JSON ({exc}). Resend the call with valid JSON.") from None
    if not isinstance(args, dict):
        raise ToolError("Arguments must be a JSON object.")
    return args


def validate(tool: Tool, args: dict[str, Any]) -> None:
    try:
        jsonschema.validate(args, tool.parameters)
    except jsonschema.ValidationError as exc:
        raise ToolError(
            f"Invalid arguments for {tool.name}: {exc.message}. Schema: {compact_json(tool.parameters)}"
        ) from None
