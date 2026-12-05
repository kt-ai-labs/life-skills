"""Mechanical assessors for capability probes (not lifecycle outcomes).

``assess_wake_probe`` establishes, from native and protocol structure only, whether a parent turn that
ended while a real child was pending was resumed after the child completed without another
client-originated turn start. It establishes the *normal-result* route for one observed run; it says
nothing about failure, cancellation, deadline or race wake behavior, nor about another runtime route.
"""
from __future__ import annotations

from typing import Any

from .util import parse_utc


def _t(value: str | None):
    return parse_utc(value) if value else None


def assess_wake_probe(result: dict[str, Any]) -> dict[str, Any]:
    checks: dict[str, Any] = {}
    reasons: list[str] = []
    ctxs = result["contexts"]
    root = next((c for c in ctxs if c.get("role") == "executor"), None)
    if root is None:
        return {"status": "inconclusive", "reasons": ["no root context"], "checks": {}}
    root_id = root.get("context_id")
    children = [c for c in ctxs if root_id and c.get("parent_context_id") == root_id]
    pturns = [t for t in root["turns"] if t.get("start")]
    checks["parent_turns"] = len(pturns)
    checks["child_contexts"] = len(children)
    protocol = result.get("protocol")
    starts = (protocol or {}).get("client_turn_starts")
    coverage = (protocol or {}).get("client_turn_start_coverage")
    checks["client_turn_starts"] = len(starts) if starts is not None and coverage != "unavailable" else None
    if not protocol or coverage != "observed" or protocol.get("protocol_output_coverage") != "observed" or result.get("problems") or not root_id:
        return {"status": "inconclusive", "reasons": ["root identity or complete protocol evidence unavailable"], "checks": checks}
    if len(pturns) < 2:
        return {"status": "capability_not_observed", "reasons": ["fewer than two parent turns"], "checks": checks}
    first_end, second_start = _t(pturns[0].get("end")), _t(pturns[1]["start"])
    bad_root_turns = {t["turn_id"] for t in protocol["root_terminals"] if t.get("status") in ("failed", "interrupted")}
    bad_children = {(t["thread_id"], t["turn_id"]) for t in protocol.get("child_terminals", [])
                    if t.get("status") in ("failed", "interrupted")}
    dispatched = {(r["context_id"], t["turn_id"]): _t(r["dispatch_timestamp"])
                  for r in result.get("review_invocations", []) if r.get("correlation") == "matched"
                  for t in r["turns"]}
    pending_completions = []
    if first_end:
        for child in children:
            for turn in child["turns"]:
                identity = (child["context_id"], turn["turn_id"])
                end = _t(turn.get("end"))
                began = dispatched.get(identity) or _t(turn.get("start"))
                if (began and end and began <= first_end < end and turn.get("terminal")
                        and not turn.get("error") and turn.get("has_final_message") and identity not in bad_children):
                    pending_completions.append(end)
    one_start = len(starts) == 1 and starts[0].get("thread_id") == root_id
    acknowledged = starts[0]["acknowledged_turn_ids"] if one_start else []
    if one_start and not acknowledged:
        return {"status": "inconclusive", "reasons": ["recorded client start has no acknowledged turn identity"], "checks": checks}
    required = {
        "first_parent_completed_normally": bool(first_end and not pturns[0].get("error") and pturns[0]["turn_id"] not in bad_root_turns),
        "child_pending_after_parent_turn_end": bool(pending_completions),
        "resumed_after_child_completion": bool(second_start and any(end <= second_start for end in pending_completions)),
        "single_client_turn_start": one_start,
        "client_start_acknowledged_first_parent_turn": acknowledged == [pturns[0]["turn_id"]],
    }
    checks.update(required)
    reasons = [name for name, value in required.items() if not value]
    return {"status": "capability_not_observed" if reasons else "capability_observed", "reasons": reasons,
            "checks": checks,
            "scope": "normal child-result route, this runtime route and run only; failure/cancel/deadline/race wake untested"}
