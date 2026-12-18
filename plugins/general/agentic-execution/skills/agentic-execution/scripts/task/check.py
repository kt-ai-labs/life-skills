#!/usr/bin/env python3
"""Bounded read-only structural preflight; 0 checked, 1 invalid, 2 partial."""

import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import preflight
from common.cli import Parser, execute, stdin


def call():
    parser = Parser(description=__doc__)
    parser.add_argument("task_dir", type=Path)
    for name in (*preflight.DEFAULTS, "review", "original"):
        parser.add_argument("--" + name + "-path", type=Path, help="explicit authorized artifact mapping")
    parser.add_argument("--witnesses", action="store_true", help="read optional structural witness object from UTF-8 JSON STDIN")
    args = parser.parse_args()
    return preflight.check(args.task_dir, {name: value for name in (*preflight.DEFAULTS, "review", "original")
                                        if (value := getattr(args, name + "_path")) is not None},
                           json.loads(stdin()) if args.witnesses else None)


if __name__ == "__main__":
    code = 0

    def checked():
        global code
        result = call()
        code = result["exit_code"]
        return result

    error = execute("check", checked)
    sys.exit(error or code)
