"""Preserve a Reviewer-authored response exactly at its assigned destination."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.cli import Parser, execute
from common import storage


def write(path, data):
    path = Path(path)
    text = data.decode("utf-8")
    if not text.strip():
        raise storage.RecordError("review response must be nonempty UTF-8")
    try:
        storage.create(path, data)
    except storage.RecordError as exc:
        exc.artifact = str(path)
        raise
    return {"status": "created", "operation": "write", "artifact": str(path),
            "bytes": len(data), "sha256": storage.digest(data),
            "verification": {"read_back_matched": True}}


def main():
    def call():
        parser = Parser(description="Write only the assigned original response; no authority inference")
        parser.add_argument("path", type=Path, help="assigned new review response path; parent must exist")
        args = parser.parse_args()
        return write(args.path, sys.stdin.buffer.read())
    return execute("write", call)


if __name__ == "__main__":
    sys.exit(main())
