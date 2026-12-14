"""Keyword ranking of skill tools for search_tools."""

import re

from art_seed.skills.loader import Skill
from art_seed.tools.base import Tool

_STOPWORDS = {"the", "and", "for", "with"}


def _tokens(text: str) -> set[str]:
    words = re.findall(r"[a-z0-9]+", text.lower())
    return {w.removesuffix("s") for w in words if len(w) >= 3 and w not in _STOPWORDS}


def rank_tools(query: str, skills: dict[str, Skill], limit: int = 5) -> list[tuple[str, Tool]]:
    """Best (skill name, tool) pairs for the query, ordered by score and then by tool name."""
    wanted = _tokens(query)
    scored = []
    for skill in skills.values():
        for tool in skill.tools:
            in_name, in_skill = _tokens(tool.name), _tokens(skill.name)
            in_description = _tokens(f"{tool.description} {skill.description}")
            score = sum(3 * (t in in_name) + 2 * (t in in_skill) + (t in in_description) for t in wanted)
            if score:
                scored.append((-score, tool.name, skill.name, tool))
    return [(skill_name, tool) for _, _, skill_name, tool in sorted(scored, key=lambda s: s[:2])[:limit]]
