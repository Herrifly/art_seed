"""Meta tools of lazy mode (search_tools, load_skill, use_tool) and what they have opened in this session."""

from collections.abc import Callable
from typing import Any

from art_seed.errors import ToolError
from art_seed.skills.loader import Skill
from art_seed.skills.render import skill_payload, tool_list
from art_seed.tools.base import Tool, ToolContext, params
from art_seed.tools.tool_search import rank_tools

# Outputs of these tools carry instructions and schemas, not data.
PROTECTED_OUTPUTS = frozenset({"load_skill", "search_tools"})


class SkillSession:
    def __init__(
        self,
        skills: dict[str, Skill],
        run_tool: Callable[[Tool, dict[str, Any]], str],
        core: dict[str, Tool],
    ):
        self.loaded: list[str] = []  # skill names in load order
        self.discovered: list[str] = []  # tool names in the order search_tools found them
        self._skills = skills
        self._run_tool = run_tool
        self._core = core
        self._skill_of = {t.name: s.name for s in skills.values() for t in s.tools}
        self._skill_tools = {t.name: t for s in skills.values() for t in s.tools}

    def context_to_restore(self) -> str:
        """Re-injected after a summary compaction so instructions and found schemas are not lost."""
        parts = [skill_payload(self._skills[n]) for n in self.loaded]
        found = [self._skill_tools[n] for n in self.discovered if self._skill_of[n] not in self.loaded]
        if found:
            parts.append(tool_list(found))
        return "\n\n".join(parts)

    def tools(self) -> list[Tool]:
        return [
            Tool(
                "search_tools",
                "Find tools that are not in your tool list (git, tests, lint, logs, data files, archives, web, "
                "text, system, docs). Call a found tool with use_tool(name, arguments).",
                params(
                    ["query"],
                    query={"type": "string"},
                    limit={"type": "integer", "default": 5, "minimum": 1, "maximum": 10},
                ),
                self._search_tools,
            ),
            Tool(
                "load_skill",
                "Load a skill by name: returns its instructions and the extra tools it provides.",
                params(["name"], name={"type": "string", "enum": list(self._skills)}),
                self._load_skill,
            ),
            Tool(
                "use_tool",
                "Call a tool found by search_tools or provided by a loaded skill.",
                params(
                    ["name", "arguments"],
                    name={"type": "string", "description": "Tool name."},
                    arguments={"type": "object", "description": "Arguments matching the tool's params."},
                ),
                self._use_tool,
            ),
        ]

    def _search_tools(self, ctx: ToolContext, query: str, limit: int = 5) -> str:
        found = [tool for _, tool in rank_tools(query, self._skills, int(limit))]
        if not found:
            return f"No tools match '{query}'. Skills: {', '.join(self._skills)}"
        self.discovered += [t.name for t in found if t.name not in self.discovered]
        return tool_list(found)

    def _load_skill(self, ctx: ToolContext, name: str) -> str:
        if name not in self._skills:
            raise ToolError(f"Unknown skill '{name}'. Available: {', '.join(self._skills)}.")
        if name in self.loaded:
            return f"Skill '{name}' is already loaded; its instructions are earlier in the conversation."
        self.loaded.append(name)
        return skill_payload(self._skills[name])

    def _use_tool(self, ctx: ToolContext, name: str, arguments: dict[str, Any]) -> str:
        if name in self._core:
            return self._run_tool(self._core[name], arguments)
        tool = self._skill_tools.get(name)
        if tool is None:
            raise ToolError(f"Unknown skill tool '{name}'.")
        if (skill := self._skill_of[name]) not in self.loaded and name not in self.discovered:
            raise ToolError(f"Tool '{name}' is not available yet. Call search_tools or load_skill('{skill}') first.")
        return self._run_tool(tool, arguments)
