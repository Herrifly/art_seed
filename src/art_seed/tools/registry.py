"""Tool registry: which schemas the model sees, and how a call is executed and capped.

Lazy mode keeps the `tools` array constant for the whole session: core tools + search_tools, load_skill, use_tool.
Skill tools are reached through use_tool after search_tools or load_skill, so opening a tool only appends to the
history and never changes the cached prompt prefix.
Eager mode puts every tool schema into `tools` up front (baseline for comparison).
"""

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

from art_seed.context.truncation import truncate_output
from art_seed.errors import ToolError
from art_seed.llm.types import ToolCall
from art_seed.skills.loader import Skill
from art_seed.skills.render import catalog_section, full_section
from art_seed.tools.base import Tool, ToolContext
from art_seed.tools.meta import SkillSession
from art_seed.tools.validation import parse_arguments, validate


@dataclass(frozen=True)
class ToolResult:
    output: str
    is_error: bool = False


class ToolRegistry:
    def __init__(
        self,
        ctx: ToolContext,
        core: list[Tool],
        skills: dict[str, Skill],
        mode: Literal["lazy", "eager"],
        *,
        output_limit: int,
        spill_dir: Path,
    ):
        self.ctx = ctx
        self.mode = mode
        self.skills = skills
        self._output_limit = output_limit
        self._spill_dir = spill_dir
        self._core = {t.name: t for t in core}
        self._skill_of = {t.name: s.name for s in skills.values() for t in s.tools}
        self._session = SkillSession(skills, self._run, self._core)
        if mode == "lazy":
            self._core |= {t.name: t for t in self._session.tools()}
        else:
            self._core |= {t.name: t for s in skills.values() for t in s.tools}
        self._schemas = [t.schema() for t in self._core.values()]

    # ---- what the model sees -------------------------------------------------------------------------
    def schemas(self) -> list[dict[str, Any]]:
        """Constant for the lifetime of the registry, so the prompt prefix stays cacheable."""
        return self._schemas

    def prompt_section(self) -> str:
        return full_section(self.skills) if self.mode == "eager" else catalog_section(self.skills)

    @property
    def loaded(self) -> list[str]:
        return self._session.loaded

    def context_to_restore(self) -> str:
        return self._session.context_to_restore()

    # ---- execution -----------------------------------------------------------------------------------
    def execute(self, call: ToolCall) -> ToolResult:
        try:
            args = parse_arguments(call.arguments)
            output = self._run(self._lookup(call.name), args)
        except (ToolError, OSError, UnicodeError) as exc:
            return ToolResult(f"Error: {exc}", True)
        return ToolResult(truncate_output(output, self._output_limit, self._spill_dir, call.id))

    def _lookup(self, name: str) -> Tool:
        if tool := self._core.get(name):
            return tool
        if skill := self._skill_of.get(name):
            raise ToolError(
                f"'{name}' is a tool of skill '{skill}'. Find it with search_tools or call load_skill('{skill}'), "
                f"then use_tool(name='{name}', arguments={{...}})."
            )
        raise ToolError(f"Unknown tool '{name}'. Available: {', '.join(self._core)}.")

    def _run(self, tool: Tool, args: dict[str, Any]) -> str:
        validate(tool, args)
        return tool.run(self.ctx, **args)
