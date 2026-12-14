"""Backward-compatible entry point: `python main.py "task"`. The original version is bench/baseline/main_v0.py."""
import sys

from art_seed.cli import main

if __name__ == "__main__":
    sys.exit(main())
