"""Small deterministic helpers shared by the evaluation infrastructure (standard library only)."""
from __future__ import annotations

import hashlib
import json
import os
import re
import stat
import tempfile
from contextlib import contextmanager, nullcontext
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, BinaryIO, Iterator

try:
    import fcntl
except ImportError:  # non-POSIX: the operator must serialize concurrent writers
    fcntl = None

SCHEMA_VERSION = 1
SHA256_RE = re.compile(r"[0-9a-f]{64}")
COMMIT_RE = re.compile(r"[0-9a-f]{40}")


class EvalKitError(Exception):
    """Expected, user-reportable failure (bad configuration, failed preflight, unsafe input)."""


@contextmanager
def file_lock(path: Path):
    """Serialize a short filesystem transaction across cooperating local processes on POSIX."""
    fd = os.open(path, os.O_WRONLY | os.O_CREAT, 0o600)
    try:
        if fcntl is not None:
            fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        os.close(fd)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_text(text: str) -> str:
    return sha256_bytes(text.encode("utf-8"))


def sha256_file(path: Path, chunk: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            block = f.read(chunk)
            if not block:
                break
            h.update(block)
    return h.hexdigest()


def canonical_json(value: Any) -> str:
    """Deterministic JSON used for fingerprints (sorted keys, no whitespace)."""
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def fingerprint(value: Any) -> str:
    return sha256_text(canonical_json(value))


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def parse_utc(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def seconds_between(start: str, end: str) -> float:
    return (parse_utc(end) - parse_utc(start)).total_seconds()


def write_private_text(path: Path, text: str) -> None:
    """Create a new derived text file with mode 0600 (never replaces an existing file)."""
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(text)


def write_json(path: Path, value: Any, *, exclusive: bool = False, private: bool = False) -> None:
    """Write JSON atomically; `exclusive` refuses to replace an existing file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if exclusive and path.exists():
        raise EvalKitError(f"Refusing to overwrite existing file: {path.name}")
    text = json.dumps(value, indent=2, ensure_ascii=False, sort_keys=False) + "\n"
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=".tmp-", suffix=".json")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
        if private:
            os.chmod(tmp, 0o600)
        if exclusive:
            # link() fails if the target appeared meanwhile; keeps the no-overwrite guarantee atomic.
            os.link(tmp, path)
            os.unlink(tmp)
        else:
            os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def safe_relpath(value: str) -> str:
    """Validate a POSIX-style relative path; reject absolute, parent and empty components."""
    if not isinstance(value, str) or not value or value.startswith("/") or "\\" in value or "\0" in value:
        raise EvalKitError(f"Unsafe relative path: {value!r}")
    parts = value.split("/")
    if any(p in ("", ".", "..") for p in parts):
        raise EvalKitError(f"Unsafe relative path: {value!r}")
    return value


def source_path(root: Path, rel: str, *, directory: bool = False) -> Path | None:
    """Find an optional regular source below an explicitly selected root without following links below it."""
    root = Path(root)
    if root.is_symlink():
        raise EvalKitError("linked evidence source root is not supported")
    path = root
    parts = safe_relpath(rel).split("/")
    for i, part in enumerate(parts):
        path /= part
        try:
            info = path.lstat()
        except FileNotFoundError:
            return None
        is_directory = i < len(parts) - 1 or directory
        if is_directory and stat.S_ISDIR(info.st_mode):
            continue
        if not is_directory and stat.S_ISREG(info.st_mode) and info.st_nlink == 1:
            continue
        raise EvalKitError(f"linked or unexpected evidence source type: {rel}")
    return path


def make_private_dir(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    os.chmod(path, 0o700)
    return path


def is_regular_unlinked(path: Path) -> bool:
    try:
        mode = path.lstat().st_mode
    except OSError:
        return False
    return stat.S_ISREG(mode) and path.stat().st_nlink == 1


@dataclass(frozen=True)
class Row:
    """One physical JSONL line with source boundary (line number, byte offset)."""

    line: int
    byte: int
    obj: Any = None
    error: str | None = None  # "malformed" | "truncated_tail" | "not_object"
    length: int = 0


def read_jsonl(path: Path | BinaryIO, *, byte_limit: int | None = None) -> Iterator[Row]:
    """Yield every physical line. Malformed lines are *reported*, never skipped silently.

    A final line without a newline that fails to parse is a truncated tail (a live writer or crash),
    distinguished from a malformed complete line. `byte_limit` restricts to a frozen prefix.
    """
    offset = 0
    with path.open("rb") if isinstance(path, Path) else nullcontext(path) as f:
        for number, raw in enumerate(f, 1):
            if byte_limit is not None and offset + len(raw) > byte_limit:
                break
            complete = raw.endswith(b"\n")
            text = raw.strip()
            if not text:
                offset += len(raw)
                continue
            try:
                obj = json.loads(text)
            except ValueError:
                yield Row(number, offset, None, "truncated_tail" if not complete else "malformed", len(raw))
            else:
                if isinstance(obj, dict):
                    yield Row(number, offset, obj, None, len(raw))
                else:
                    yield Row(number, offset, obj, "not_object", len(raw))
            offset += len(raw)
