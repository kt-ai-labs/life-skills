#!/usr/bin/env python3
"""Create, read, update or delete Plan Objectives matching Brief identity."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.document_cli import main

if __name__ == "__main__":
    sys.exit(main("plan", "objectives"))
