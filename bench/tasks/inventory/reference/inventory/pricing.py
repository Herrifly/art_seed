from decimal import ROUND_HALF_UP, Decimal

# (minimum quantity, discount rate), checked from the largest tier down
BULK_TIERS = [(100, Decimal("0.10")), (50, Decimal("0.05"))]
CENT = Decimal("0.01")


def apply_discount(price: Decimal, percent: Decimal) -> Decimal:
    """Price after a percentage discount, rounded to cents."""
    return (price * (100 - percent) / 100).quantize(CENT, ROUND_HALF_UP)


def bulk_discount(qty: int) -> Decimal:
    """Discount rate for an order of `qty` units: 10% from 100 units, 5% from 50 units."""
    for min_qty, rate in BULK_TIERS:
        if qty >= min_qty:
            return rate
    return Decimal("0")


def order_total(unit_price: Decimal, qty: int) -> Decimal:
    return apply_discount(unit_price * qty, bulk_discount(qty) * 100)
