#!/usr/bin/env python3
"""Read or update a bounded region of an existing Execution Plan."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.task_cli import main

if __name__ == "__main__":
    sys.exit(main("execution-plan"))
