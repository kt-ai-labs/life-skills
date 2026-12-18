#!/usr/bin/env python3
"""Read/validate Plan profiles; no model availability or consent inference."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import profiles
from common.cli import Parser, execute


def call():
    parser = Parser(description=__doc__)
    parser.add_argument("task_dir", type=Path)
    parser.add_argument("--path", type=Path, help="explicit authorized Plan mapping")
    parser.add_argument("--gate", choices=tuple(profiles.GATES))
    parser.add_argument("--harness")
    args = parser.parse_args()
    return profiles.read(args.task_dir, args.gate, args.harness, args.path)


if __name__ == "__main__":
    sys.exit(execute("profiles", call))
