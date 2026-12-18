"""Thin current-artifact CLI over the shared scanner and safe writer."""

from pathlib import Path

from common import task_records, timing
from common.cli import Parser, execute, stdin


def main(kind):
    def call():
        parser = Parser(description="Bounded " + kind + " mechanics; no authority inference")
        parser.add_argument("task_dir", type=Path)
        parser.add_argument("--path", type=Path, help="explicit authorized artifact mapping")
        if kind == "request":
            parser.add_argument("--speaker", required=True, choices=("Human", "Executor"))
            parser.add_argument("--title", required=True)
            parser.add_argument("--create", action="store_true", help="exclusively create an absent Request")
            parser.add_argument("--time-kind", required=True, choices=timing.KINDS)
            parser.add_argument("--timestamp")
            parser.add_argument("--reason")
        else:
            parser.add_argument("operation", choices=("read", "set"))
            parser.add_argument("region", nargs="?")
            parser.add_argument("--expected-version")
        args = parser.parse_args()
        if kind == "request":
            return task_records.append_request(args.task_dir, args.speaker, args.title, stdin(),
                                               timing.capture(args.time_kind, args.timestamp, args.reason),
                                               args.path, args.create)
        return task_records.execution_plan(args.task_dir, args.operation, args.region,
                                           stdin() if args.operation == "set" else "",
                                           args.expected_version, args.path)
    return execute("append" if kind == "request" else "execution-plan", call)
