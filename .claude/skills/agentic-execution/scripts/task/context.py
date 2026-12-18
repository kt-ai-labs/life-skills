#!/usr/bin/env python3
"""Retrieve complete working Brief/Plan and the current pointer, read-only."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.cli import Parser, execute
from common.context import context


def main():
    parser = Parser(description=__doc__)
    parser.add_argument("task_dir", type=Path)
    for name in ("brief", "plan", "ledger"):
        parser.add_argument("--" + name + "-path", type=Path, help="explicit authorized mapping")
    args = parser.parse_args()
    return context(args.task_dir, args.brief_path, args.plan_path, args.ledger_path)


if __name__ == "__main__":
    sys.exit(execute("context", main))
