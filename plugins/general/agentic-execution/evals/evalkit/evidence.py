"""Protected evidence capture, exact response preservation and archival (KR02, KR03).

* ``CaptureWriter`` is append-only and flushes (and fsyncs) every record so a crash loses at most the
  record being written; reopening an existing capture requires an explicit ``resume`` and verifies the
  recorded prefix hash first. A record is ``{"observed_monotonic", "observed_utc", <kind>: payload}``.
* ``preserve_responses`` writes every terminal reviewer response as exact bytes with a SHA-256 and a
  provenance reference. Text is never normalized, trimmed or re-encoded.
* ``fidelity`` compares a presented text with the original: ``literal``, ``blockquote_normalized`` (only
  Markdown quote markers differ) or ``differs``. A fidelity result is mechanical, not a verdict.
* ``archive`` copies an explicit inclusion set to a *new* destination with a manifest, excludes
  credentials/databases/caches, never dereferences symlinks, verifies the copy and never changes the
  source. ``verify_archive`` re-checks it later.
"""
from __future__ import annotations

import fnmatch
import json
import os
import re
import shutil
import time
from pathlib import Path
from typing import Any

from .util import EvalKitError, SCHEMA_VERSION, is_regular_unlinked, make_private_dir, read_json, safe_relpath, sha256_bytes, sha256_file, utc_now, write_json

ARCHIVE_SCHEMA = f"ae-eval-archive/{SCHEMA_VERSION}"
DEFAULT_EXCLUDES = ("auth.json", "*.sqlite", "*.sqlite-*", "*.sqlite3", "*.db", "*.db-*", "*.log", "cache/*", "*/cache/*",
                    "**/.git/*", ".git/*", "tmp/*", "*/tmp/*", "*.pem", "*.key", "credentials*", "*.token", ".env", ".env.*")


class CaptureWriter:
    """Append-only protected JSONL capture."""

    def __init__(self, path: Path, *, kind: str, resume: bool = False, expected_prefix: tuple[int, str] | None = None,
                 fsync: bool = True, clock=time.monotonic, utc=utc_now) -> None:
        self.path, self.kind, self._fsync, self._clock, self._utc = Path(path), kind, fsync, clock, utc
        if self.path.exists():
            if not resume:
                raise EvalKitError(f"capture already exists and resume was not requested: {self.path.name}")
            if expected_prefix is None:
                raise EvalKitError("resume requires the expected (size, sha256) of the existing capture")
            size, digest = expected_prefix
            if self.path.stat().st_size != size or sha256_file(self.path) != digest:
                raise EvalKitError("existing capture does not match the recorded prefix; refusing to append")
            flags = os.O_WRONLY | os.O_APPEND
        else:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            flags = os.O_WRONLY | os.O_APPEND | os.O_CREAT | os.O_EXCL
        fd = os.open(self.path, flags, 0o600)
        self._f = os.fdopen(fd, "ab")
        self.records = 0

    def write(self, payload: Any) -> int:
        return self.write_record({self.kind: payload})

    def write_record(self, fields: dict[str, Any]) -> int:
        """Append one record with observation times; ``fields`` names the payload (e.g. an unparseable raw line)."""
        record = {"observed_monotonic": self._clock(), "observed_utc": self._utc(), **fields}
        line = (json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")
        self._f.write(line)
        self._f.flush()
        if self._fsync:
            os.fsync(self._f.fileno())
        self.records += 1
        return len(line)

    def state(self) -> dict[str, Any]:
        self._f.flush()
        return {"size": self.path.stat().st_size, "sha256": sha256_file(self.path), "records": self.records}

    def close(self) -> None:
        self._f.close()

    def __enter__(self) -> "CaptureWriter":
        return self

    def __exit__(self, *exc) -> None:
        self.close()


# ------------------------------------------------------------------------------------------ responses

def preserve_responses(invocations: list[dict[str, Any]], out_dir: Path, *, source_label: str) -> list[dict[str, Any]]:
    """Write each available terminal response as exact UTF-8 bytes; returns an index with provenance."""
    out_dir = make_private_dir(Path(out_dir))
    index = []
    for inv in invocations:
        responses = inv.get("responses")
        if responses is None:  # older analysis callers supplied only the final response
            responses = [{**(inv.get("response") or {}), "_response_text": inv.get("_response_text")}]
        if not responses:
            index.append({"invocation": inv["invocation"], "preserved": False, "reason": "no terminal response text observed",
                          "terminal_status": inv.get("terminal_status")})
        for ordinal, meta in enumerate(responses, 1):
            entry = {"invocation": inv["invocation"],
                     "provenance": {"source": source_label, "native_ref": meta.get("source"), "turn_id": meta.get("turn_id"),
                                    "context_id": inv.get("context_id")}}
            index.append(entry)
            text = meta.get("_response_text")
            if text is None:
                entry.update(preserved=False, reason="no terminal response text observed", terminal_status=inv.get("terminal_status"))
                continue
            data = text.encode("utf-8")
            digest = sha256_bytes(data)
            if meta.get("sha256") and meta["sha256"] != digest:
                entry.update(preserved=False, reason="text digest differs from native record digest",
                             expected_sha256=meta["sha256"], observed_sha256=digest)
                continue
            suffix = f"-response-{ordinal:03d}" if len(responses) > 1 else ""
            name = f"invocation-{inv['invocation']:03d}{suffix}.response.txt"
            try:
                fd = os.open(out_dir / name, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            except FileExistsError as exc:
                raise EvalKitError(f"preserved response already exists: {name}; use a new destination") from exc
            with os.fdopen(fd, "wb") as f:
                f.write(data)
                f.flush()
                os.fsync(f.fileno())
            entry.update(preserved=True, file=name, sha256=digest, bytes=len(data))
    write_json(out_dir / "index.json", {"schema": f"ae-eval-responses/{SCHEMA_VERSION}", "responses": index}, exclusive=True, private=True)
    return index


_QUOTE = re.compile(r"^[ \t]{0,3}>[ \t]?", re.M)


def fidelity(original: str, presented: str) -> dict[str, Any]:
    """Mechanical comparison of an original response with a presented copy."""
    if original == presented:
        return {"result": "literal", "sha256_original": sha256_bytes(original.encode()), "sha256_presented": sha256_bytes(presented.encode())}
    strip = lambda s: _QUOTE.sub("", s).strip("\n")
    if strip(original) == strip(presented):
        return {"result": "blockquote_normalized", "note": "only Markdown quote markers/outer newlines differ"}
    import difflib
    a, b = original.splitlines(), presented.splitlines()
    diff = [l for l in difflib.unified_diff(a, b, lineterm="", n=0) if not l.startswith(("---", "+++", "@@"))]
    return {"result": "differs", "changed_lines": len(diff), "first_differences": diff[:6]}


# ------------------------------------------------------------------------------------------ archive

def _excluded(rel: str, patterns) -> bool:
    return any(fnmatch.fnmatch(rel, p) or fnmatch.fnmatch(Path(rel).name, p) for p in patterns)


def unlinked_path_beneath(root: Path, rel: str) -> Path | None:
    """Resolve a relative entry lexically and refuse a symlink anywhere below the chosen root."""
    path = root
    for component in safe_relpath(rel).split("/"):
        path /= component
        if path.is_symlink():
            return None
    return path


def archive(source: Path, dest: Path, *, include: list[str], exclude: tuple[str, ...] = DEFAULT_EXCLUDES,
            label: str = "archive") -> dict[str, Any]:
    """Copy ``include`` (relative file/dir names under ``source``) to the new ``dest``. Source is never modified."""
    source, dest = Path(source).resolve(), Path(dest)
    if dest.exists():
        raise EvalKitError("archive destination already exists; a new destination is required")
    try:
        if dest.resolve().is_relative_to(source):
            raise EvalKitError("archive destination must not be inside the source")
    except OSError:
        pass
    staging = dest.with_name(f".{dest.name}.archiving")
    try:
        staging.mkdir(parents=True, mode=0o700)
    except FileExistsError as exc:
        raise EvalKitError("archive staging directory exists; inspect it before retrying") from exc
    files, skipped = [], []
    seen = set()
    try:
        for item in include:
            rel = safe_relpath(item)
            base = unlinked_path_beneath(source, rel)
            if base is None:
                skipped.append({"path": rel, "reason": "symlink_not_followed"})
                continue
            if not base.exists():
                skipped.append({"path": rel, "reason": "missing"})
                continue
            walk = [base] if (base.is_file() or base.is_symlink()) else sorted(base.rglob("*"))
            for p in walk:
                r = p.relative_to(source).as_posix()
                if r in seen:
                    continue
                seen.add(r)
                if unlinked_path_beneath(source, r) is None:
                    skipped.append({"path": r, "reason": "symlink_not_followed"})
                elif p.is_dir():
                    continue
                elif _excluded(r, exclude):
                    skipped.append({"path": r, "reason": "excluded_by_policy"})
                elif not is_regular_unlinked(p):
                    skipped.append({"path": r, "reason": "not_regular_unlinked_file"})
                else:
                    target = staging / "files" / r
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(p, target)
                    files.append({"path": r, "bytes": p.stat().st_size, "sha256": sha256_file(p)})
        for f in files:  # verify the copy before it becomes the archive
            if sha256_file(staging / "files" / f["path"]) != f["sha256"]:
                raise EvalKitError(f"archive copy verification failed: {f['path']}")
        manifest = {"schema": ARCHIVE_SCHEMA, "label": label, "created_utc": utc_now(), "files": files, "skipped": skipped,
                    "exclude_policy": list(exclude), "source_modified": False}
        write_json(staging / "manifest.json", manifest, private=True)
        os.rename(staging, dest)
    except BaseException:
        shutil.rmtree(staging, ignore_errors=True)
        raise
    return manifest


def verify_archive(dest: Path) -> dict[str, Any]:
    dest = Path(dest)
    manifest_path = dest / "manifest.json"
    files_root = dest / "files"
    if not is_regular_unlinked(manifest_path) or files_root.is_symlink():
        return {"ok": False, "mismatched_or_missing": ["manifest.json or files directory"], "unlisted": [], "files": 0}
    manifest = read_json(manifest_path)
    bad, listed = [], set()
    for f in manifest["files"]:
        rel = f["path"]
        p = unlinked_path_beneath(files_root, rel)
        if rel in listed or p is None or not is_regular_unlinked(p) or p.stat().st_size != f["bytes"] or sha256_file(p) != f["sha256"]:
            bad.append(rel)
        listed.add(rel)
    extra = sorted(p.relative_to(files_root).as_posix() for p in files_root.rglob("*")
                   if (p.is_symlink() or p.is_file()) and p.relative_to(files_root).as_posix() not in listed)
    return {"ok": not bad and not extra, "mismatched_or_missing": bad, "unlisted": extra, "files": len(manifest["files"])}


def credential_residue(root: Path, *, names: tuple[str, ...] = ("auth.json",)) -> list[str]:
    """Paths under ``root`` that look like copied credentials (to be removed/verified after a live trial)."""
    root = Path(root)
    return sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if p.name in names and (p.is_file() or p.is_symlink()))
