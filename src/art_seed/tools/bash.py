import os
import re
import signal
import subprocess

from art_seed.errors import ToolError
from art_seed.tools.base import Tool, ToolContext, params
from art_seed.tools.policy import check_command

MAX_TIMEOUT = 600
SECRET_ENV_RX = re.compile(r"^ART_|KEY|TOKEN|SECRET|PASSW|CREDENTIAL|AUTH", re.I)


def child_env() -> dict[str, str]:
    """Environment for commands run on the model's behalf, without the harness key and other secrets:
    whatever a command prints ends up in the conversation and is sent to the LLM provider."""
    return {k: v for k, v in os.environ.items() if not SECRET_ENV_RX.search(k)}


def _decode(data: bytes) -> str:
    return data.decode("utf-8", errors="replace")


def run_shell(ctx: ToolContext, command: str, timeout: int | None = None) -> tuple[int, str]:
    """Run a shell command with stdin closed, in its own process group; kill the whole group on timeout."""
    limit = min(timeout or ctx.bash_timeout, MAX_TIMEOUT)
    proc = subprocess.Popen(
        command,
        shell=True,
        cwd=ctx.workdir,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        start_new_session=True,
        env=child_env(),
    )
    try:
        out, _ = proc.communicate(timeout=limit)
    except subprocess.TimeoutExpired:
        os.killpg(proc.pid, signal.SIGKILL)
        out, _ = proc.communicate()
        tail = _decode(out)[-2000:]
        raise ToolError(
            f"Command timed out after {limit}s and was killed. Narrow it down, run it in the background, "
            f"or pass a larger timeout (max {MAX_TIMEOUT}). Last output:\n{tail}"
        ) from None
    return proc.returncode, _decode(out)


def bash(ctx: ToolContext, command: str, timeout: int | None = None) -> str:
    check_command(command)
    code, out = run_shell(ctx, command, timeout)
    return f"exit={code}\n{out}"


BASH = Tool(
    name="bash",
    description=(
        "Run a shell command in the working directory and return exit code plus combined stdout/stderr. "
        "stdin is closed, so interactive programs fail fast. Prefer read_file/grep/edit_file for files."
    ),
    parameters=params(
        ["command"],
        command={"type": "string", "description": "Shell command."},
        timeout={"type": "integer", "description": f"Seconds, default 120, max {MAX_TIMEOUT}."},
    ),
    run=bash,
)
