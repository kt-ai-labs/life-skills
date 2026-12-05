#!/usr/bin/env python3
"""Read, add or update one section of an authorized compatible Risk Tripwires file."""
import argparse
from pathlib import Path
import sys

sys.dont_write_bytecode = True
from markdown_records import add, digest, load, parse, update


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for command in ("list", "get", "add", "update"):
        sub = commands.add_parser(command)
        sub.add_argument("path", type=Path)
        if command in ("get", "update"):
            sub.add_argument("--id", required=True)
        if command in ("add", "update"):
            sub.add_argument("--title", required=True)
            sub.add_argument("--content-file", type=Path, required=True)
        if command == "update":
            sub.add_argument("--expected-sha256", required=True)
    args = parser.parse_args()
    # Stable UTF-8 output for redirected pipes and non-UTF-8 host locales.
    sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    try:
        if args.command == "add":
            identity = add(args.path, "risk", args.title, args.content_file.read_text(encoding="utf-8"))
            print(f"Added {identity}")
        elif args.command == "update":
            version = update(args.path, args.id, args.title, args.content_file.read_text(encoding="utf-8"), args.expected_sha256)
            print(f"Updated {args.id}; SHA-256: {version}")
        else:
            _, data = load(args.path)
            _, records, _ = parse(data, "risk")
            if args.command == "get" and args.id not in records:
                raise ValueError("unknown risk identity")
            print(f"SHA-256: {digest(data)}")
            if args.command == "list":
                for identity, (_, _, title) in records.items():
                    print(f"{identity} — {title}")
            else:
                start, end, _ = records[args.id]
                print(data[start:end].decode("utf-8"), end="")
    except (OSError, ValueError) as exc:
        print(f"Risk operation failed: {exc}. Inspect actual records before retrying.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
