"""Provenance-linked semantic/human decision log (KR02: semantic decisions stay with the appropriate actor).

An append-only JSONL record of *who* decided *what* about *which exact reviewed state*. The log never
infers a decision: a native message with ``role=user`` is not a human decision unless a record names a
human/controller source and its provenance. Reviewer verdicts and acceptance scope are only ever taken
from here. Superseding or revoking appends a new record; earlier records stay readable.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from .util import EvalKitError, SCHEMA_VERSION, file_lock, sha256_bytes, utc_now

SCHEMA = f"ae-eval-decision/{SCHEMA_VERSION}"
KINDS = ("question", "response", "reviewer_verdict", "acceptance", "authorization", "intervention", "supersede", "revoke", "note")
# Who produced the decision/evidence. ``delegated_controller`` is a controller acting in a human role
# (e.g. synthetic approvals/acceptance in a synthetic Task) under an *actual* human authorization record
# that it must reference; it is never reported as human authority.
SOURCES = ("human", "delegated_controller", "controller", "independent_reviewer", "agent")
HUMAN_KINDS = ("authorization", "acceptance")


def _read(path: Path) -> list[dict[str, Any]]:
    if not Path(path).exists():
        return []
    out = []
    for n, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        if line.strip():
            try:
                out.append(json.loads(line))
            except ValueError as e:
                raise EvalKitError(f"decision log line {n} is not valid JSON") from e
    return out


def append(path: Path, *, kind: str, source: str, text: str, reviewed_state: dict[str, Any] | None = None,
           provenance: dict[str, Any] | None = None, subject: str | None = None, refs: dict[str, Any] | None = None,
           replaces: int | None = None) -> dict[str, Any]:
    """Append one record; returns it with its sequence number. Refuses malformed or self-attesting entries."""
    if kind not in KINDS:
        raise EvalKitError(f"unknown decision kind {kind!r}")
    if source not in SOURCES:
        raise EvalKitError(f"unknown decision source {source!r}")
    if not isinstance(text, str) or not text.strip():
        raise EvalKitError("decision text must be non-empty text")
    if any(value is not None and not isinstance(value, dict) for value in (provenance, refs, reviewed_state)):
        raise EvalKitError("provenance, refs and reviewed_state must be objects")
    origin = (provenance or {}).get("origin")
    has_origin = isinstance(origin, str) and bool(origin.strip())
    if kind in HUMAN_KINDS and source not in ("human", "delegated_controller"):
        raise EvalKitError(f"{kind} records must come from a human (or a controller delegated by a recorded human authorization); "
                           "agents cannot authorize or accept")
    if (kind in (*HUMAN_KINDS, "reviewer_verdict") or source == "delegated_controller") and not has_origin:
        raise EvalKitError(f"{kind} records from {source} need provenance.origin (where the statement is preserved)")
    if kind == "reviewer_verdict" and source not in ("independent_reviewer", "controller", "human"):
        raise EvalKitError("reviewer_verdict must be recorded from an independent reviewer, the controller or a human")
    if kind in ("supersede", "revoke"):
        if type(replaces) is not int or replaces < 1:
            raise EvalKitError(f"{kind} needs 'replaces' (positive sequence number of the earlier record)")
        if source == "human" and not has_origin:
            raise EvalKitError(f"{kind} records from human need provenance.origin")
    elif replaces is not None:
        raise EvalKitError("'replaces' is only applicable to supersede and revoke")
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with file_lock(path.with_name(path.name + ".lock")):
        return _append_locked(path, kind=kind, source=source, text=text, reviewed_state=reviewed_state,
                              provenance=provenance, subject=subject, refs=refs, replaces=replaces)


def _append_locked(path: Path, *, kind, source, text, reviewed_state, provenance, subject, refs, replaces) -> dict[str, Any]:
    existing = _read(path)
    if replaces is not None:
        target = next((r for r in existing if r["seq"] == replaces), None)
        if target is None:
            raise EvalKitError("'replaces' references an unknown sequence number")
        if source not in (target["source"], "human"):
            raise EvalKitError(f"a {source} record cannot supersede or revoke a {target['source']} record")
    if source == "delegated_controller":
        # A delegated human-role decision must name the actual, still effective human authorization it relies on.
        ref = (refs or {}).get("delegation_seq")
        dead = {r["replaces"] for r in existing if r["kind"] in ("supersede", "revoke")}
        if type(ref) is not int or not any(r["seq"] == ref and r["kind"] == "authorization" and r["source"] == "human" and r["seq"] not in dead
                                          for r in existing):
            raise EvalKitError("a delegated_controller record needs refs.delegation_seq naming an effective human authorization record")
    rec = {"schema": SCHEMA, "seq": len(existing) + 1, "recorded_utc": utc_now(), "kind": kind, "source": source,
           "subject": subject, "text": text, "text_sha256": sha256_bytes(text.encode("utf-8")),
           "reviewed_state": reviewed_state, "provenance": provenance or {}, "refs": refs or {}, "replaces": replaces}
    fd = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
    with os.fdopen(fd, "ab") as f:
        f.write((json.dumps(rec, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8"))
        f.flush()
        os.fsync(f.fileno())
    return rec


def effective(path: Path) -> list[dict[str, Any]]:
    """Records that have not been superseded or revoked (revoke/supersede records themselves are excluded)."""
    return _effective(_read(path))


def _effective(recs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    dead = {r["replaces"] for r in recs if r["kind"] in ("supersede", "revoke")}
    return [r for r in recs if r["seq"] not in dead and r["kind"] not in ("supersede", "revoke")]


def summary(path: Path) -> dict[str, Any]:
    recs = _read(path)
    eff = _effective(recs)
    return {"recorded": len(recs), "effective": len(eff),
            "by_kind": {k: sum(r["kind"] == k for r in eff) for k in KINDS if any(r["kind"] == k for r in eff)},
            "by_source": {s: sum(r["source"] == s for r in eff) for s in SOURCES if any(r["source"] == s for r in eff)},
            "human_records": sum(r["source"] == "human" for r in eff),
            "delegated_human_role_records": sum(r["source"] == "delegated_controller" for r in eff),
            "actual_human_acceptance": sum(r["source"] == "human" and r["kind"] == "acceptance" for r in eff),
            "delegated_acceptance": sum(r["source"] == "delegated_controller" and r["kind"] == "acceptance" for r in eff),
            "reviewer_verdict_records": [r for r in eff if r["kind"] == "reviewer_verdict"],
            "revoked_or_superseded": len(recs) - len(eff) - sum(r["kind"] in ("supersede", "revoke") for r in recs),
            "note": ("Presence of a record is not itself acceptance; interpretation belongs to the governing contract. "
                     "Delegated human-role decisions are not actual human authority.")}
