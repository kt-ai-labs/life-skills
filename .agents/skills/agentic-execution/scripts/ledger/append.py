#!/usr/bin/env python3
"""Append one event using metadata arguments and literal Markdown STDIN."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.cli import collection_main

if __name__ == "__main__":
    sys.exit(collection_main("ledger", "append"))
