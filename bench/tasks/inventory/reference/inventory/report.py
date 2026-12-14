from decimal import Decimal

from .models import Item
from .store import Store


def category_totals(items: list[Item]) -> dict[str, Decimal]:
    totals: dict[str, Decimal] = {}
    for item in items:
        totals[item.category] = totals.get(item.category, Decimal("0")) + item.value
    return dict(sorted(totals.items()))


def format_report(store: Store) -> str:
    lines = [f"{cat}: {total:.2f}" for cat, total in category_totals(store.items()).items()]
    lines.append(f"TOTAL: {store.total_value():.2f}")
    return "\n".join(lines)
