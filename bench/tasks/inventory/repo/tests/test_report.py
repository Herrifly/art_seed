from decimal import Decimal

from inventory.models import Item
from inventory.report import category_totals


def test_category_totals_sum_all_items():
    items = [
        Item("A", "a", "x", 2, Decimal("1.50")),
        Item("B", "b", "x", 1, Decimal("2.00")),
        Item("C", "c", "y", 1, Decimal("1.00")),
    ]
    assert category_totals(items) == {"x": Decimal("5.00"), "y": Decimal("1.00")}
