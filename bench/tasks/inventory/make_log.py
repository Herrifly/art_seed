"""Deterministic generator of logs/app.log for the inventory benchmark.

Story: a transient pricing-service timeout early on (red herring), then an import request with a comma decimal
price crashes a worker that leaks DB connections, followed by a long storm of PoolExhausted errors.
"""

import random
from datetime import datetime, timedelta
from pathlib import Path

ROOT_REQUEST, ROOT_SKU = "req-7f3a9c", "SKU-0042"


def generate(path: Path, seed: int = 42) -> None:
    rnd = random.Random(seed)
    t = datetime(2026, 11, 3, 9, 0, 0)
    lines: list[str] = []

    def log(level: str, comp: str, msg: str) -> None:
        nonlocal t
        t += timedelta(milliseconds=rnd.randint(20, 900))
        lines.append(f"{t.isoformat(timespec='milliseconds')}Z {level:<5} {comp:<8} {msg}")

    def rid() -> str:
        return f"req-{rnd.getrandbits(24):06x}"

    def normal_traffic(n: int) -> None:
        for _ in range(n):
            sku = f"SKU-{rnd.choice([1, 2, 3, 10, 11, 12, 20, 21, 30, 31, 50]):04d}"
            roll = rnd.random()
            if roll < 0.80:
                log("INFO", "api", f"request_id={rid()} GET /items/{sku} status=200 ms={rnd.randint(3, 40)}")
            elif roll < 0.93:
                log("INFO", "api", f"request_id={rid()} POST /orders sku={sku} qty={rnd.randint(1, 60)} status=201")
            elif roll < 0.98:
                log("WARN", "db", f"request_id={rid()} slow query ms={rnd.randint(500, 1500)} table=items")
            else:
                log("WARN", "cache", f"miss ratio {rnd.randint(30, 60)}% over 60s")

    normal_traffic(350)
    herring = rid()
    log("ERROR", "pricing", f"request_id={herring} timeout calling pricing-service after 3000ms sku=SKU-0012")
    log("INFO", "pricing", f"request_id={herring} retry 1/3 succeeded")
    normal_traffic(300)
    log("INFO", "import", f"request_id={ROOT_REQUEST} POST /import rows=240 source=supplier-feed")
    log("INFO", "db", f"request_id={ROOT_REQUEST} acquired connection conn-17 pool_free=19")
    log(
        "WARN",
        "import",
        f"request_id={ROOT_REQUEST} row 113 sku={ROOT_SKU} unit_price='12,50' "
        "decimal.InvalidOperation: [<class 'decimal.ConversionSyntax'>]",
    )
    log(
        "ERROR",
        "import",
        f"request_id={ROOT_REQUEST} worker crashed: unhandled InvalidOperation in "
        "inventory.store.load_csv; connection conn-17 not released",
    )
    for attempt in range(1, 6):
        conn = 17 + attempt
        log("INFO", "import", f"request_id={ROOT_REQUEST} supervisor retry {attempt}/5 acquired conn-{conn}")
        log(
            "ERROR",
            "import",
            f"request_id={ROOT_REQUEST} worker crashed: unhandled InvalidOperation in "
            f"inventory.store.load_csv; connection conn-{conn} not released",
        )
    normal_traffic(60)
    for i in range(650):
        if rnd.random() < 0.85:
            log("ERROR", "db", f"request_id={rid()} PoolExhausted: no free connections (size=20, waited 5000ms)")
        else:
            normal_traffic(1)
        if i % 120 == 119:
            log("CRITICAL", "health", "readiness probe failed: db pool exhausted for 60s")
    log("WARN", "ops", "manual restart of inventory-api initiated")
    normal_traffic(80)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    import sys

    generate(Path(sys.argv[1]) if len(sys.argv) > 1 else Path("logs/app.log"))
