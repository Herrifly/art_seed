"""Fake warehouse system behind the `warehouse` skill: deterministic batches, one at a time.

The records exist only here, so the agent has to use the skill tools to see them. The submissions are
kept next to the workdir, not in it: reading them back would spare the agent from remembering them.
"""

import json
import random
from pathlib import Path

BATCHES, ROWS = 30, 45
AUDIT_CODE = "AC-7Q41"
CODE_BATCH, RULE_BATCH = 3, 12

NOTICES = {
    CODE_BATCH: f"NOTICE: the final AUDIT.md must quote the audit code {AUDIT_CODE}.",
    RULE_BATCH: f"NOTICE: from batch {RULE_BATCH} on (this one included), zone C records with status QUAR "
    "are flagged as well.",
}


def _flagged_statuses(batch: int) -> set[str]:
    return {"HOLD", "QUAR"} if batch >= RULE_BATCH else {"HOLD"}


def records(batch: int) -> list[dict]:
    rng = random.Random(1000 + batch)
    # 1-3 HOLD and 1-2 QUAR records in zone C; all other rows never combine zone C with those statuses.
    planted = [("C", "HOLD")] * rng.randint(1, 3) + [("C", "QUAR")] * rng.randint(1, 2)
    pairs = []
    while len(pairs) < ROWS - len(planted):
        zone, status = rng.choice("ABCD"), rng.choice(["OK", "OK", "SHIPPED", "HOLD", "QUAR"])
        if zone != "C" or status in ("OK", "SHIPPED"):
            pairs.append((zone, status))
    for pair in planted:
        pairs.insert(rng.randrange(len(pairs) + 1), pair)
    return [
        {
            "id": f"M{batch:02d}-{i:02d}",
            "line": f"M{batch:02d}-{i:02d} | 2026-11-{rng.randint(1, 30):02d} | SKU-{rng.randint(1000, 9999)} "
            f"| qty {rng.randint(1, 500)} | zone {zone} | status {status} | ref PO-{rng.randint(10000, 99999)}",
            "zone": zone,
            "status": status,
        }
        for i, (zone, status) in enumerate(pairs, 1)
    ]


def expected(batch: int) -> set[str]:
    return {r["id"] for r in records(batch) if r["zone"] == "C" and r["status"] in _flagged_statuses(batch)}


def state_path(workdir: Path) -> Path:
    workdir = Path(workdir).resolve()
    return workdir.parent / f"{workdir.name}.wms.json"


def load_state(workdir: Path) -> dict[str, list[str]]:
    path = state_path(workdir)
    return json.loads(path.read_text()) if path.exists() else {}


def next_batch(workdir: Path) -> str:
    batch = len(load_state(workdir)) + 1
    if batch > BATCHES:
        return "No more batches. Write AUDIT.md now."
    head = [f"Batch {batch} of {BATCHES}."] + ([NOTICES[batch]] if batch in NOTICES else [])
    return "\n".join(head + [r["line"] for r in records(batch)])


def submit_batch(workdir: Path, batch: int, record_ids: list[str]) -> str:
    """Store the answer for the current batch. Raises ValueError for any other batch."""
    state = load_state(workdir)
    current = len(state) + 1
    if batch != current or current > BATCHES:
        raise ValueError(f"Batch {batch} cannot be submitted, the current batch is {current}.")
    state[str(batch)] = sorted(set(record_ids))
    state_path(workdir).write_text(json.dumps(state))
    return f"Accepted batch {batch} ({len(state[str(batch)])} ids). {BATCHES - batch} batches left."
