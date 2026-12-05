#!/usr/bin/env python3
"""Append a Human or Agentic Decision to an authorized compatible history."""
import argparse
from pathlib import Path
import sys

sys.dont_write_bytecode = True
from markdown_records import add


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    parser.add_argument("--kind", choices=("human", "agentic"), required=True)
    parser.add_argument("--title", required=True)
    parser.add_argument("--content-file", type=Path, required=True)
    parser.add_argument("--time-kind", choices=("now", "captured", "observed", "historical"), required=True)
    parser.add_argument("--timestamp")
    parser.add_argument("--reason")
    args = parser.parse_args()
    try:
        identity = add(args.path, args.kind, args.title, args.content_file.read_text(encoding="utf-8"),
                       args.time_kind, args.timestamp, args.reason)
    except (OSError, ValueError) as exc:
        print(f"Decision append failed: {exc}. Inspect actual history before retrying.", file=sys.stderr)
        return 1
    print(f"Appended {identity}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
