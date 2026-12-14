import argparse
import sys

from .report import format_report
from .store import load_csv


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="inventory")
    parser.add_argument("--data", default="data/stock.csv")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("report", help="Stock value per category")
    args = parser.parse_args(argv)

    store = load_csv(args.data)
    if args.command == "report":
        print(format_report(store))
    return 0


if __name__ == "__main__":
    sys.exit(main())
