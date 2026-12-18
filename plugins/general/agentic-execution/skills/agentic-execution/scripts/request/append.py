#!/usr/bin/env python3
"""Append a faithful supplied Request exchange; authority stays with its owner."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.task_cli import main

if __name__ == "__main__":
    sys.exit(main("request"))
