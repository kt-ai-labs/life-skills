"""Analysis of legacy non-interactive ``codex exec --json`` traces (CLI route, focused probes).

Reads ``<trial>/output/trace.jsonl`` as data. Reports event counts, completed command items, per-turn
reported usage and the structured decision in the final agent message when present (format only — the
decision's semantic adequacy is not assessed here). Malformed lines are counted, never skipped silently.
"""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any

from .util import EvalKitError, read_jsonl, source_path

USAGE_FIELDS = ("input_tokens", "cached_input_tokens", "cache_write_input_tokens", "output_tokens", "reasoning_output_tokens")


def archive_trials(root: Path) -> list[Path]:
    """Find legacy bundles directly under the explicitly selected campaign root."""
    root = Path(root)
    if root.is_symlink() or not root.is_dir():
        raise EvalKitError("legacy campaign root must be a regular directory")
    trials = []
    for path in sorted(root.iterdir()):
        if path.is_symlink():
            raise EvalKitError("linked legacy campaign entry")
        if path.is_dir() and source_path(root, f"{path.name}/output/trace.jsonl") is not None:
            trials.append(path)
    return trials


def analyze_cli_trace(trial: Path) -> dict[str, Any]:
    trace = source_path(trial, "output/trace.jsonl")
    if trace is None:
        raise EvalKitError("legacy CLI trial has no trace")
    counts: Counter = Counter()
    commands = 0
    usage: list[dict[str, Any]] = []
    last_message = None
    malformed = 0
    for row in read_jsonl(trace):
        if row.error:
            malformed += 1
            continue
        e = row.obj
        counts[str(e.get("type"))] += 1
        if e.get("type") == "item.completed":
            item = e.get("item") or {}
            if item.get("type") == "command_execution":
                commands += 1
            elif item.get("type") == "agent_message":
                last_message = item.get("text")
        elif e.get("type") == "turn.completed" and isinstance(e.get("usage"), dict):
            usage.append({k: e["usage"].get(k) for k in USAGE_FIELDS if k in e["usage"]})
    decision = None
    if isinstance(last_message, str):
        try:
            obj = json.loads(last_message)
            if isinstance(obj, dict) and isinstance(obj.get("decision"), str):
                decision = obj["decision"]
        except ValueError:
            pass
    return {"trial": Path(trial).name, "completed_command_items": commands, "event_type_counts": dict(counts),
            "usage": usage, "decision": decision, "malformed_lines": malformed, "terminal": counts.get("turn.completed", 0) > 0}


def compare_with_published(rows: list[dict[str, Any]], published: list[dict[str, Any]]) -> list[dict[str, Any]]:
    by = {p["trial"]: p for p in published}
    out = []
    for r in rows:
        p = by.get(r["trial"])
        if p is None:
            out.append({"trial": r["trial"], "match": None, "note": "not in published summary"})
            continue
        checks = {"completed_command_items": r["completed_command_items"] == p["completed_command_items"],
                  "event_type_counts": r["event_type_counts"] == p["event_type_counts"],
                  "usage": r["usage"] == p["usage"], "decision": r["decision"] == p["decision"]}
        out.append({"trial": r["trial"], "checks": checks, "match": all(checks.values())})
    return out
