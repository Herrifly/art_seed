from decimal import Decimal

from inventory.pricing import apply_discount, bulk_discount


def test_apply_discount():
    assert apply_discount(Decimal("100"), Decimal("10")) == Decimal("90.00")


def test_bulk_discount_tiers():
    assert bulk_discount(49) == Decimal("0")
    assert bulk_discount(50) == Decimal("0.05")
    assert bulk_discount(100) == Decimal("0.10")
