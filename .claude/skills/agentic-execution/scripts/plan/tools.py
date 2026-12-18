#!/usr/bin/env python3
"""Create, read, update or delete Task- or Objective-scoped Plan tools."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.document_cli import main

if __name__ == "__main__":
    sys.exit(main("plan", "tools"))
