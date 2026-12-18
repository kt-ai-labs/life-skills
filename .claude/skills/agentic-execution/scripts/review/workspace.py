"""Executor-only exclusive allocation under an authorized existing root."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.cli import Parser, execute
from common import review


def main():
    def call():
        parser = Parser(description="Allocate a new Reviewer workspace; does not authorize invocation")
        parser.add_argument("root", type=Path)
        parser.add_argument("--role", choices=review.ROLES, required=True)
        parser.add_argument("--scope", required=True)
        parser.add_argument("--lineage", required=True)
        args = parser.parse_args()
        return review.allocate(args.root, args.role, args.scope, args.lineage)
    return execute("workspace", call)


if __name__ == "__main__":
    sys.exit(main())
