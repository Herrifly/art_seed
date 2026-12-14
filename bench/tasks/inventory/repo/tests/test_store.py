from decimal import Decimal

import pytest

from inventory.errors import InsufficientStock, UnknownSku
from inventory.models import Item
from inventory.store import Store, load_csv


def test_load_csv_reads_every_row():
    store = load_csv("data/stock.csv")
    assert len(store.items()) == 12
    assert store.get("SKU-0001").qty == 120


def test_remove_more_than_available_raises():
    store = Store()
    store.add(Item("A", "a", "c", 3, Decimal("1")))
    with pytest.raises(InsufficientStock):
        store.remove("A", 5)
    assert store.get("A").qty == 3


def test_unknown_sku():
    with pytest.raises(UnknownSku):
        Store().get("nope")
