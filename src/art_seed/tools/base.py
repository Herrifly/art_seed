from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class ToolContext:
    workdir: Path
    bash_timeout: int


@dataclass(frozen=True)
class Tool:
    """A tool the model can call. `run` gets the context plus the validated JSON arguments as kwargs."""

    name: str
    description: str
    parameters: dict[str, Any]
    run: Callable[..., str]

    def schema(self) -> dict[str, Any]:
        return {
            "type": "function",
            "function": {"name": self.name, "description": self.description, "parameters": self.parameters},
        }


def params(required: list[str] | None = None, **props: dict[str, Any]) -> dict[str, Any]:
    """Build a JSON schema for tool parameters: params(["path"], path={"type": "string", ...})."""
    return {"type": "object", "properties": props, "required": required or [], "additionalProperties": False}
