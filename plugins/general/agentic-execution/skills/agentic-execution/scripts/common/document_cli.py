"""Small document-specific CRUD interfaces over shared Markdown mechanics."""

from pathlib import Path

from common import documents
from common.cli import Parser, execute, stdin


def main(kind, interface):
    def call():
        parser = Parser(description=f"{kind} {interface}: draft mechanics only, no authority inference")
        parser.add_argument("task_dir", type=Path)
        parser.add_argument("--path", type=Path, help="explicit authorized target mapping")
        parser.add_argument("--counterpart-path", type=Path, help="explicit authorized other-definition mapping")
        if interface == "init":
            parser.add_argument("--task-id", required=True)
            parser.add_argument("--title", required=True)
            if kind == "plan":
                parser.add_argument("--checkpointing", required=True, choices=tuple(documents.CHECKPOINTING))
        else:
            operations = ("read", "set", "delete") if interface == "section" else ("add", "read", "update", "delete")
            parser.add_argument("operation", choices=operations + (("regroup",) if interface == "groups" else ()))
            parser.add_argument("--expected-version")
            if interface == "section":
                parser.add_argument("sections", nargs="+", help="heading path components; use framing for Brief framing")
                parser.add_argument("--framing", choices=documents.FRAMINGS)
            else:
                parser.add_argument("id", nargs="?")
                parser.add_argument("--title")
                if interface == "objectives":
                    parser.add_argument("--section")
                    parser.add_argument("--group", help="existing G-ID for Objective add in a grouped document")
                elif interface == "tools":
                    parser.add_argument("--objective")
        args = parser.parse_args()
        if interface == "init":
            return documents.initialize(args.task_dir, kind, args.task_id, args.title, args.path, args.counterpart_path,
                                        getattr(args, "checkpointing", None))
        needs_content = args.operation == "regroup" or (interface != "groups" and args.operation in ("add", "set", "update"))
        content = stdin() if needs_content else ""
        if interface == "section":
            return documents.section(args.task_dir, kind, args.operation, args.sections, content, args.expected_version,
                                     args.framing, args.path, args.counterpart_path)
        if interface == "objectives":
            return documents.objective(args.task_dir, kind, args.operation, args.id, args.title, content, args.section,
                                       args.expected_version, args.path, args.counterpart_path, args.group)
        if interface == "groups":
            return documents.group(args.task_dir, kind, args.operation, args.id, args.title, content,
                                   args.expected_version, args.path, args.counterpart_path)
        return documents.tool(args.task_dir, args.operation, args.id, args.title, content, args.objective,
                              args.expected_version, args.path, args.counterpart_path)
    return execute(interface, call)
