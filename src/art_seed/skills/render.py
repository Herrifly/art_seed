"""Texts about skills and their tools: prompt sections and meta tool replies."""

from art_seed.skills.loader import Skill
from art_seed.tools.base import Tool
from art_seed.tools.validation import compact_json


def catalog_section(skills: dict[str, Skill]) -> str:
    lines = "\n".join(f"- {s.name}: {s.description}" for s in skills.values())
    return (
        "More tools come from skills: find single tools with search_tools or load a whole skill and its "
        f"instructions with load_skill, then call them via use_tool.\nSkills:\n{lines}"
    )


def full_section(skills: dict[str, Skill]) -> str:
    return "\n\n".join(f"## Skill: {s.name}\n{s.body}" for s in skills.values())


def tool_line(tool: Tool) -> str:
    return (
        f"- {tool.name}: {tool.description} Params: {compact_json(tool.parameters['properties'])}"
        f" required={tool.parameters['required']}"
    )


def tool_list(tools: list[Tool]) -> str:
    return "Tools (call via use_tool):\n" + "\n".join(tool_line(t) for t in tools)


def skill_payload(skill: Skill) -> str:
    return f"# Skill {skill.name}\n{skill.body}" + (f"\n\n{tool_list(list(skill.tools))}" if skill.tools else "")
