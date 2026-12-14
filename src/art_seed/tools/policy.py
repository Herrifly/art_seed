"""Deterministic safety policy. Decisions are made here, the model only gets told about a refusal."""

import re
from pathlib import Path

from art_seed.errors import PolicyViolation

_BLOCKED_COMMANDS = [
    (re.compile(r"\bsudo\b"), "sudo is not allowed"),
    (re.compile(r"\brm\s+(-\w*\s+)*-\w*[rf]\w*\s+(/|~|\$HOME)(\s|/?$|/\*)"), "recursive delete of / or home"),
    (re.compile(r"\bmkfs(\.\w+)?\b|\bdd\b.*\bof=/dev/"), "writing to block devices"),
    (re.compile(r"\b(shutdown|reboot|halt|poweroff)\b"), "power management"),
    (re.compile(r":\(\)\s*\{\s*:\|:&\s*\};:"), "fork bomb"),
    (re.compile(r"\bgit\s+push\b"), "git push is not allowed"),
]


def check_command(command: str) -> None:
    for pattern, reason in _BLOCKED_COMMANDS:
        if pattern.search(command):
            raise PolicyViolation(f"Blocked by harness policy: {reason}.")


def resolve_in_workdir(workdir: Path, path: str) -> Path:
    """Resolve `path` relative to workdir and refuse anything outside of it."""
    if "\0" in path:
        raise PolicyViolation("Blocked by harness policy: NUL byte in a path.")
    root = workdir.resolve()
    target = (root / path).resolve()
    if target != root and root not in target.parents:
        raise PolicyViolation(f"Blocked by harness policy: {path!r} is outside the working directory.")
    return target
