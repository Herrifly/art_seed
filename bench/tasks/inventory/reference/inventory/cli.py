import argparse
import sys

from .report import format_report
from .store import load_csv


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="inventory")
    parser.add_argument("--data", default="data/stock.csv")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("report", help="Stock value per category")
    low = sub.add_parser("low-stock", help="Items with quantity below a threshold")
    low.add_argument("--threshold", type=int, default=5)
    args = parser.parse_args(argv)

    store = load_csv(args.data)
    if args.command == "report":
        print(format_report(store))
    elif args.command == "low-stock":
        low = sorted((i for i in store.items() if i.qty < args.threshold), key=lambda i: (i.qty, i.sku))
        print("\n".join(f"{i.sku},{i.qty}" for i in low) if low else "No low-stock items.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
