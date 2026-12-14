"""Assembles an Agent: core tools, skills, registry, LLM client."""

from pathlib import Path

from art_seed.config import Settings
from art_seed.llm.client import LLMClient, OpenAICompatClient
from art_seed.loop import Agent
from art_seed.skills.loader import load_skills
from art_seed.tools.base import ToolContext
from art_seed.tools.bash import BASH
from art_seed.tools.files import EDIT_FILE, READ_FILE, WRITE_FILE
from art_seed.tools.registry import ToolRegistry
from art_seed.tools.search import GREP
from art_seed.trace import Tracer

CORE_TOOLS = [BASH, READ_FILE, WRITE_FILE, EDIT_FILE, GREP]


def create_agent(
    settings: Settings,
    *,
    llm: LLMClient | None = None,
    tracer: Tracer | None = None,
    skill_dirs: list[Path] | None = None,
) -> Agent:
    workdir = settings.workdir.resolve()
    settings = settings.model_copy(update={"workdir": workdir})
    registry = ToolRegistry(
        ToolContext(workdir=workdir, bash_timeout=settings.bash_timeout),
        CORE_TOOLS,
        load_skills(*(skill_dirs or [])),
        settings.tool_loading,
        output_limit=settings.tool_output_limit,
        spill_dir=settings.state_dir / "outputs",
    )
    return Agent(settings, llm or OpenAICompatClient(settings), registry, tracer or Tracer())
