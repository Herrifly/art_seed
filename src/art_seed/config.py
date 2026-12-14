"""Runtime settings, read from environment variables (prefix ART_) and an optional .env file.

Any OpenAI-compatible endpoint works: switch provider/model with ART_LLM_BASE_URL and ART_LLM_MODEL.
"""

from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="ART_", env_file=".env", extra="ignore")

    # LLM endpoint
    llm_base_url: str = "https://api.deepseek.com/v1"
    llm_api_key: str = ""
    llm_model: str = "deepseek-chat"
    temperature: float = 0.1
    max_output_tokens: int = 4096
    request_timeout: float = 180.0
    max_retries: int = 5

    # Context management. context_window is the harness budget, it may be smaller than the model's window.
    context_window: int = 64_000
    compaction: bool = True
    clear_threshold: float = 0.60  # compaction trigger
    clear_target: float = 0.40  # where compaction must end; stage 2 (LLM summary) runs if stage 1 cannot get here
    keep_recent_turns: int = 4
    tool_output_limit: int = 8_000  # chars; larger outputs are cut to head+tail and spilled to a file

    # Tools
    tool_loading: Literal["lazy", "eager"] = "lazy"
    bash_timeout: int = 120
    workdir: Path = Path.cwd()

    # Run limits
    max_turns: int = 80
    max_total_tokens: int = 3_000_000
    state_dir_name: str = ".art_seed"

    @property
    def state_dir(self) -> Path:
        return self.workdir / self.state_dir_name
