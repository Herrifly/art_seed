"""Skill = folder with SKILL.md (frontmatter: name, description; body: instructions) and optional tools.py.

tools.py exposes TOOLS: list[Tool]. Their schemas stay out of the prompt until the skill is loaded.
"""

import importlib.util
from dataclasses import dataclass
from pathlib import Path

from art_seed.tools.base import Tool

CATALOG_DIR = Path(__file__).parent / "catalog"


@dataclass(frozen=True)
class Skill:
    name: str
    description: str
    body: str
    tools: tuple[Tool, ...] = ()


def parse_skill_md(text: str) -> tuple[dict[str, str], str]:
    if not text.startswith("---\n"):
        raise ValueError("SKILL.md must start with a '---' frontmatter block")
    head, _, body = text[4:].partition("\n---\n")
    meta = {}
    for line in head.splitlines():
        key, sep, value = line.partition(":")
        if sep:
            meta[key.strip()] = value.strip()
    return meta, body.strip()


def _load_tools(path: Path, skill_name: str) -> tuple[Tool, ...]:
    if not path.is_file():
        return ()
    spec = importlib.util.spec_from_file_location(f"art_seed_skill_{skill_name}", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return tuple(module.TOOLS)


def load_skills(*roots: Path) -> dict[str, Skill]:
    """Load skills from the given roots (default: the bundled catalog), sorted by name for a stable prompt."""
    skills: dict[str, Skill] = {}
    for root in roots or (CATALOG_DIR,):
        for folder in sorted(p for p in root.iterdir() if (p / "SKILL.md").is_file()):
            meta, body = parse_skill_md((folder / "SKILL.md").read_text())
            name = meta.get("name") or folder.name
            skills[name] = Skill(name, meta.get("description", ""), body, _load_tools(folder / "tools.py", name))
    return dict(sorted(skills.items()))
