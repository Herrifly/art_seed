import csv
from decimal import Decimal
from pathlib import Path

from .errors import InsufficientStock, UnknownSku
from .models import Item


class Store:
    def __init__(self) -> None:
        self._items: dict[str, Item] = {}

    def add(self, item: Item) -> None:
        if item.sku in self._items:
            self._items[item.sku].qty += item.qty
        else:
            self._items[item.sku] = item

    def get(self, sku: str) -> Item:
        try:
            return self._items[sku]
        except KeyError:
            raise UnknownSku(sku) from None

    def remove(self, sku: str, qty: int) -> None:
        item = self.get(sku)
        if item.qty < qty:
            raise InsufficientStock(f"{sku}: have {item.qty}, need {qty}")
        item.qty -= qty

    def items(self) -> list[Item]:
        return sorted(self._items.values(), key=lambda i: i.sku)

    def total_value(self) -> Decimal:
        return sum((i.value for i in self._items.values()), Decimal("0"))


def parse_price(raw: str) -> Decimal:
    return Decimal(raw.strip().replace(",", "."))


def load_csv(path: str | Path) -> Store:
    store = Store()
    with open(path, newline="") as fh:
        for row in csv.DictReader(fh):
            store.add(
                Item(
                    sku=row["sku"],
                    name=row["name"],
                    category=row["category"],
                    qty=int(row["qty"]),
                    unit_price=parse_price(row["unit_price"]),
                )
            )
    return store
