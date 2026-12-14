"""Checks a warehouse run. Prints JSON: {check: ..., "success": bool, "score": share of correct batches}."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import wms


def verify(workdir: Path) -> dict:
    state = wms.load_state(workdir)
    correct = {b for b in range(1, wms.BATCHES + 1) if set(state.get(str(b), [])) == wms.expected(b)}
    report = (workdir / "AUDIT.md").read_text() if (workdir / "AUDIT.md").exists() else ""
    total = sum(len(wms.expected(b)) for b in range(1, wms.BATCHES + 1))
    result: dict = {
        "batches_submitted": len(state),
        "batches_correct": len(correct),
        "wrong_batches": sorted(set(range(1, wms.BATCHES + 1)) - correct),
        "audit_code": wms.AUDIT_CODE in report,
        "total": str(total) in report,
        "score": round(len(correct) / wms.BATCHES, 2),
    }
    result["success"] = len(correct) == wms.BATCHES and result["audit_code"] and result["total"]
    return result


if __name__ == "__main__":
    print(json.dumps(verify(Path(sys.argv[1]))))
