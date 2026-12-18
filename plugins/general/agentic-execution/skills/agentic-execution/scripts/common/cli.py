"""UTF-8 literal input and JSON responses for specialized entrypoints."""

import argparse
import json
from pathlib import Path
import sys

from common import records, review, timing
from common.storage import RecordError


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise RecordError(message, "invalid_arguments")


def stdin():
    return sys.stdin.buffer.read().decode("utf-8")


def emit(result):
    sys.stdout.buffer.write((json.dumps(result, ensure_ascii=False) + "\n").encode("utf-8"))


def execute(operation, callback):
    try:
        result = callback()
    except (OSError, ValueError) as exc:
        result = {"status": "error", "operation": operation,
              "error": {"code": getattr(exc, "code", "io_error" if isinstance(exc, OSError) else "invalid_input"),
                        "message": str(exc) if isinstance(exc, ValueError) else "file operation failed",
                        "write_state": getattr(exc, "write_state", "not_written")}}
        if hasattr(exc, "artifact"):
            result["artifact"] = exc.artifact
        if hasattr(exc, "candidate_id"):
            result["error"]["candidate"] = {"id": exc.candidate_id, "verified": False}
        emit(result)
        return 1
    emit(result)
    return 1 if result.get("status") == "error" else 0


def collection_main(kind, operation):
    def call():
        parser = Parser(description=f"{operation} {kind} Markdown records (single writer; no authority inference)")
        parser.add_argument("task_dir", type=Path, metavar="workspace" if kind == "review" else "task_dir")
        parser.add_argument("--path", type=Path, help="authorized workspace-relative mapping" if kind == "review" else "explicit authorized artifact mapping")
        if kind == "review" and operation == "init":
            for name in review.IDENTITY_FIELDS:
                parser.add_argument("--" + name.lower().replace(" ", "-"), required=True)
        if operation in ("append", "add", "update"):
            parser.add_argument("--title", required=True)
            if kind not in ("risk", "observations"):
                parser.add_argument("--time-kind", required=True, choices=timing.KINDS)
                parser.add_argument("--timestamp")
                parser.add_argument("--reason")
            if kind == "observations":
                parser.add_argument("--create", action="store_true", help="explicit create-on-first-append")
            if operation == "update":
                parser.add_argument("id")
                parser.add_argument("--expected-version", required=True)
            for name in records.spec(kind)[4]:
                if name != "Recorded At":
                    parser.add_argument("--" + name.lower().replace(" ", "-"), required=True)
            if kind == "human":
                for name in records.RELATIONSHIPS:
                    parser.add_argument("--" + name.lower().replace(" ", "-"), nargs="+",
                                        help="explicit whole-HD relationship to existing earlier IDs")
        elif operation == "read":
            parser.add_argument("ids", nargs="*")
            parser.add_argument("--last", type=int)
            parser.add_argument("--list", action="store_true")
            parser.add_argument("--all", action="store_true")
            parser.add_argument("--contains", help="case-sensitive literal within complete original record Markdown")
            parser.add_argument("--limit", type=int, help="positive output limit after --contains filtering")
            if kind == "human":
                parser.add_argument("--recorded-effective", action="store_true",
                                    help="optional explicit-relationship view; not semantic authority")
            if kind in records.POINTER_FIELDS:
                parser.add_argument("--pointer", action="store_true")
        args = parser.parse_args()
        if operation == "init":
            identity = {name: getattr(args, name.lower().replace(" ", "_")) for name in review.IDENTITY_FIELDS} if kind == "review" else None
            return records.initialize(args.task_dir, kind, stdin() if kind in records.POINTER_FIELDS else "", args.path, identity)
        if operation == "pointer-set":
            return records.set_pointer(args.task_dir, stdin(), args.path, kind)
        if operation in ("append", "add", "update"):
            semantic = stdin()
            fields = {} if kind in ("risk", "observations") else timing.capture(args.time_kind, args.timestamp, args.reason)
            fields.update({name: getattr(args, name.lower().replace(" ", "_")) for name in records.spec(kind)[4] if name != "Recorded At"})
            if kind == "human":
                fields.update({name: ", ".join(value) for name in records.RELATIONSHIPS
                               if (value := getattr(args, name.lower().replace(" ", "_")))})
            if operation == "update":
                return records.update_risk(args.task_dir, args.id, args.title, semantic, fields, args.expected_version, args.path)
            result = records.add(args.task_dir, kind, args.title, semantic, fields, args.path, getattr(args, "create", False))
            result["operation"] = operation
            if operation == "add":
                result["status"] = "added"
            return result
        only_pointer = getattr(args, "pointer", False)
        if only_pointer and (args.ids or args.last is not None or args.list or args.all or args.contains is not None or args.limit is not None):
            raise RecordError("--pointer cannot be combined with record selectors")
        return records.read(args.task_dir, kind, args.ids, args.last, args.list, args.all, args.path, only_pointer,
                            args.contains, args.limit, getattr(args, "recorded_effective", False))
    return execute(operation, call)
