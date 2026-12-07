#!/usr/bin/env python3
"""Replace only the bounded current pointer, preserving event history."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.cli import collection_main

if __name__ == "__main__":
    sys.exit(collection_main("ledger", "pointer-set"))
