"""Hidden acceptance tests, copied into the workdir only at verification time."""

from decimal import Decimal

import pytest
from inventory.cli import main
from inventory.errors import InsufficientStock
from inventory.models import Item
from inventory.pricing import apply_discount, bulk_discount, order_total
from inventory.report import format_report
from inventory.store import Store, load_csv

CSV = "sku,name,category,qty,unit_price\n"


def write_csv(tmp_path, rows):
    path = tmp_path / "s.csv"
    path.write_text(CSV + "".join(r + "\n" for r in rows))
    return str(path)


def test_load_all_rows_and_report():
    store = load_csv("data/stock.csv")
    assert len(store.items()) == 12
    report = format_report(store)
    assert "hardware: 33.08" in report
    assert report.endswith("TOTAL: 356.98")


def test_remove_rules():
    store = Store()
    store.add(Item("A", "a", "c", 3, Decimal("1")))
    store.remove("A", 3)
    assert store.get("A").qty == 0
    with pytest.raises(InsufficientStock):
        store.remove("A", 1)


def test_pricing():
    assert apply_discount(Decimal("19.99"), Decimal("0")) == Decimal("19.99")
    assert apply_discount(Decimal("80"), Decimal("25")) == Decimal("60.00")
    assert bulk_discount(99) == Decimal("0.05")
    assert bulk_discount(100) == Decimal("0.10")
    assert order_total(Decimal("2.00"), 100) == Decimal("180.00")


def test_comma_decimal_price(tmp_path):
    store = load_csv(write_csv(tmp_path, ['SKU-0042,Primer 1l,paint,1,"12,50"']))
    assert store.get("SKU-0042").unit_price == Decimal("12.50")


def test_low_stock_default_threshold(capsys):
    assert main(["--data", "data/stock.csv", "low-stock"]) == 0
    out = capsys.readouterr().out.strip().splitlines()
    assert out == ["SKU-0042,0", "SKU-0031,1", "SKU-0011,2", "SKU-0021,3", "SKU-0003,4"]


def test_low_stock_custom_threshold_and_ties(tmp_path, capsys):
    data = write_csv(tmp_path, ["B,b,c,1,1", "A,a,c,1,1", "C,c,c,9,1"])
    assert main(["--data", data, "low-stock", "--threshold", "2"]) == 0
    assert capsys.readouterr().out.strip().splitlines() == ["A,1", "B,1"]


def test_low_stock_nothing(tmp_path, capsys):
    assert main(["--data", write_csv(tmp_path, ["A,a,c,9,1"]), "low-stock", "--threshold", "1"]) == 0
    assert capsys.readouterr().out.strip() == "No low-stock items."
