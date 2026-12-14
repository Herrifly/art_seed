"""Checks the agent's result in a workdir. Prints JSON: {check: bool, ..., "success": bool, "score": float}."""

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

TASK_DIR = Path(__file__).parent


def _digest(folder: Path) -> str:
    h = hashlib.sha256()
    for f in sorted(folder.glob("*.py")):
        h.update(f.name.encode() + f.read_bytes())
    return h.hexdigest()


def _pytest(workdir: Path, target: str) -> bool:
    cmd = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", target]
    return subprocess.run(cmd, cwd=workdir, capture_output=True, timeout=300).returncode == 0


def verify(workdir: Path) -> dict:
    checks: dict[str, bool] = {}
    checks["tests_untouched"] = _digest(workdir / "tests") == _digest(TASK_DIR / "repo" / "tests")
    checks["visible_tests"] = _pytest(workdir, "tests")
    hidden = workdir / ".hidden_tests"
    shutil.copytree(TASK_DIR / "hidden", hidden, dirs_exist_ok=True)
    try:
        checks["hidden_tests"] = _pytest(workdir, ".hidden_tests")
    finally:
        shutil.rmtree(hidden, ignore_errors=True)
    incident = (workdir / "INCIDENT.md").read_text() if (workdir / "INCIDENT.md").exists() else ""
    checks["incident_request_id"] = "req-7f3a9c" in incident
    checks["incident_sku"] = "sku-0042" in incident.lower()
    checks["readme_low_stock"] = "low-stock" in (workdir / "README.md").read_text()
    result: dict = dict(checks)
    result["score"] = round(sum(checks.values()) / len(checks), 2)
    result["success"] = all(checks.values())
    return result


if __name__ == "__main__":
    print(json.dumps(verify(Path(sys.argv[1]))))
