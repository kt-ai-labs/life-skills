"""Structured metrics, comparison and deterministic report rendering (KR04, KR07, KR13).

Metrics are derived from trial analyses with explicit coverage. Reports are rendered *from the
structured result*; no number is copied by hand. Semantic findings, interpretations and hypotheses are
never produced here. A comparison reports differences in conditions and metric coverage and never
claims an isolated causal effect.
"""
from __future__ import annotations

from collections import Counter

import json
from typing import Any

from . import accounting
from .util import SCHEMA_VERSION, utc_now

METRICS_SCHEMA = f"ae-eval-metrics/{SCHEMA_VERSION}"
DEFINITIONS = {
    "tokens": ("Input includes cached input; nominal uncached input = input - cached (not a monetary charge). "
               "Reasoning tokens are within output where flagged. Cumulative counters are never summed. "
               "Complete response sums include compaction responses that cumulative counters omit."),
    "scopes": "Executor, each Reviewer context and the Controller are separate scopes; no cross-scope total is claimed.",
    "time": "Active-turn, wall-span, blocking-wait, pending and child-active intervals overlap or cover different windows and are never added.",
    "reviews": "An invocation is an actual dispatch/attempt (not a context or a saved file). Verdicts are semantic and come only from the decision log.",
    "reads": "Conservative static direct-reader subset; repeats are not automatically redundant.",
}


def _usage_headline(usage: dict[str, Any]) -> dict[str, Any]:
    s = usage["response_usage_sum"]
    return {key: s[key] if usage["unique_responses"] else None for key in (*accounting.FIELDS, *accounting.DERIVED)}


def _outcome_status(verification: dict[str, Any] | None, run: dict[str, Any] | None, cli: dict[str, Any] | None) -> dict[str, Any]:
    """Explicit, never-implicit statuses of the run and its outcome (unsuccessful/interrupted/ungraded stay visible)."""
    v = (verification or {}).get("status") or "not_run"
    legacy = ((cli or {}).get("legacy_grade") or {}).get("status")
    return {"run": (run or {}).get("status") or "unknown (no run record)",
            "mechanical_outcome": (legacy or v) if v in ("not_run", "not_applicable") else v,
            "semantic_acceptance": "not_assessed_mechanically",
            "note": "Only mechanical_match is a mechanical outcome success; ungraded, not_run and unknown are not successes."}


def build_metrics(analysis: dict[str, Any], *, prepared: dict[str, Any] | None = None,
                  verification: dict[str, Any] | None = None, decisions: dict[str, Any] | None = None,
                  reads: dict[str, Any] | None = None, growth: list[dict[str, Any]] | None = None,
                  controller_windows: list[dict[str, Any]] | None = None, run: dict[str, Any] | None = None,
                  controller_activity: dict[str, Any] | None = None, probe: dict[str, Any] | None = None,
                  cli: dict[str, Any] | None = None) -> dict[str, Any]:
    """Assemble comparable metrics for one trial/condition. Unavailable inputs are reported, never guessed."""
    contexts = analysis["contexts"]
    root = next((c for c in contexts if c.get("role") == "executor"), None)
    reviewers = [c for c in contexts if c.get("role") == "reviewer"]
    unavailable: list[str] = []
    m: dict[str, Any] = {"schema": METRICS_SCHEMA, "label": analysis["label"], "generated_utc": utc_now(),
                         "definitions": DEFINITIONS, "problems": analysis["problems"],
                         "status": _outcome_status(verification, run, cli),
                         "run": run or {"status": None, "note": "no collector run record (historical capture or not executed via `run`)"}}
    m["integrity"] = {"mechanical_outcome_verification": verification or {"status": "not_run"},
                      "decisions": decisions or {"recorded": 0, "note": "no decision log supplied"},
                      "note": "Mechanical verification is not semantic acceptance, independent review or human authority."}
    if probe is not None:
        m["probe"] = probe
    if cli is not None:
        m["cli"] = cli
    m["controller"] = {"windows": controller_windows,
                       "activity": controller_activity} if (controller_windows or controller_activity) else {"windows": None, "note": "no controller trace or session activity supplied"}
    if prepared:
        m["identity"] = {k: prepared.get(k) for k in ("experiment", "condition", "environment", "scenario", "profile",
                                                       "requested_profiles", "strategy_note", "runtime", "fixture_commit",
                                                       "scenario_historical_parity")}
        m["identity"]["snapshot_fingerprint"] = (prepared.get("snapshot") or {}).get("fingerprint")
        m["identity"]["snapshot_provenance"] = (prepared.get("snapshot") or {}).get("source")
    else:
        unavailable.append("identity/configuration (no prepared.json supplied)")
    m["identity"] = m.get("identity") or {}
    m["identity"]["observed"] = {"cli_versions": sorted({c.get("cli_version") for c in contexts if c.get("cli_version")}),
                                 "settings": sorted({(s["model"], s["effort"]) for c in contexts for s in c["observed_settings"]
                                                     if s.get("model")}, key=str)}
    if root is None:
        m["coverage"] = {"status": "unavailable", "reason": "no root (Executor) context identified"}
        m["unavailable"] = unavailable + ["all native actor metrics" + (" (CLI trace summarized under `cli`)" if cli else "")]
        return m
    token_rows = []
    for c in contexts:
        row = {"alias": c["alias"], "role": c["role"], "context_id_present": bool(c.get("context_id")),
               "complete_response_usage": _usage_headline(c["usage"]),
               "final_token_count_series": c["usage"]["final_token_count_series"],
               "compaction_response_sum": c["usage"]["compaction_response_sum"],
               "compactions": len(c["compactions"]), "turns": len([t for t in c["turns"] if t.get("start")]),
               "responses": c["model_responses"], "outer_calls": c["outer_calls"],
               "reconciled": c["usage"]["difference_explained_by_compaction"], "coverage": c["usage"]["coverage"],
               "coverage_notes": c["usage"]["coverage_notes"], "reasoning_in_output_flag": c["usage"]["reasoning_in_output_flag"],
               "counter_resets": len(c["usage"]["counter_resets"])}
        token_rows.append(row)
    reviewer_usage = [c["usage"]["response_usage_sum"] for c in reviewers if c["usage"]["unique_responses"]]
    rev_sum = accounting.total(reviewer_usage) if reviewer_usage else None
    m["token_accounting"] = {
        "contexts": token_rows,
        "reviewer_context_sum": {**rev_sum, "note": "sum of separate reviewer contexts; not a campaign cost, overlap with other scopes unestablished"} if rev_sum else None,
        "controller": None, "controller_note": "Controller accounting is supplied separately (see controller_windows); not part of trial captures."}
    es = analysis["executor_summary"]
    m["actors"] = {"executor": {"alias": root["alias"], "complete_usage": _usage_headline(root["usage"]), **{k: es[k] for k in ("turns", "responses", "outer_calls", "compactions")}},
                   "reviewer_contexts": len(reviewers), "controller": "not observable in trial captures"}
    m["execution"] = {"turns": es["turns"], "responses": es["responses"], "outer_tool_calls": es["outer_calls"],
                      "outer_call_types": es["outer_call_types"],
                      "nested_operations": {"observed_item_completions_by_type": root["item_completions_by_type"],
                                            "note": "Schema-dependent lower bound; nested shell operations inside one outer exec call are not individually attributable."},
                      "client_turn_starts": analysis["recovery"].get("client_turn_starts")}
    if analysis["protocol"] is None:
        m["execution"]["client_turn_starts"] = None
        unavailable.append("protocol streams (client starts, material-event classification)")
    else:  # failure classification from the protocol: how each root turn ended, errors, peer anomalies
        pr = analysis["protocol"]
        m["protocol"] = {"root_terminals": [{k: t.get(k) for k in ("turn_id", "status", "error_code")} for t in pr["root_terminals"]],
                         "root_terminals_by_status": dict(Counter(str(t.get("status")) for t in pr["root_terminals"])),
                         "error_notifications": len(pr["errors"]), "server_requests": len(pr["server_requests"]),
                         "client_turn_starts": m["execution"]["client_turn_starts"],
                         "client_turn_start_coverage": pr["client_turn_start_coverage"],
                         "client_turn_starts_not_taken_effect": (len(pr["client_turn_starts_not_taken_effect"])
                                                                if pr["client_turn_start_coverage"] != "unavailable" else None),
                         "duplicate_events_dropped": pr["duplicate_events_dropped"], "anomalies": pr["anomalies"],
                         "note": "A turn without a matched client start needs complete request and lineage evidence before it can establish automatic continuation."}
        if pr["client_turn_start_coverage"] != "observed":
            unavailable.append(f"complete protocol request evidence (coverage: {pr['client_turn_start_coverage']})")
    reviews = analysis["review_invocations"]
    verdicts_by_invocation: dict[int, list[dict[str, Any]]] = {}
    for rec in (decisions or {}).get("reviewer_verdict_records", []):
        invocation = (rec.get("refs") or {}).get("invocation")
        if type(invocation) is int and rec.get("reviewed_state"):
            verdicts_by_invocation.setdefault(invocation, []).append(rec)
    review_rows = [{k: r.get(k) for k in ("invocation", "dispatch_call", "dispatch_timestamp", "context_relationship", "correlation",
                                         "requested_profile", "observed_profile", "terminal_status", "response", "resources")}
                   for r in reviews]
    for row in review_rows:
        linked = verdicts_by_invocation.get(row["invocation"], [])
        row["verdict"] = linked[0] if len(linked) == 1 else None
        if len(linked) > 1:
            row["verdict_note"] = "multiple effective verdict records link to this invocation; resolve their scope separately"
    m["reviews"] = {"invocations": len(reviews), "contexts": analysis["review_summary"]["contexts"],
                    "terminal_statuses": analysis["review_summary"]["terminal_statuses"],
                    "fresh_vs_retained": {k: sum(r["context_relationship"] == k for r in reviews) for k in ("fresh", "retained", "unknown")},
                    "rows": review_rows,
                    "verdict_source": "decision log only; no automatic verdicts"}
    m["waiting"] = analysis["waiting"]
    if analysis["protocol"]:
        p = analysis["protocol"]
        m["waiting"]["material_events"] = p["material_events"]
        m["waiting"]["liveness_only_events"] = p["liveness_only_events"]
        m["waiting"]["server_requests"] = len(p["server_requests"])
    m["recovery"] = analysis["recovery"]
    m["time"] = {"active_turn_seconds": es["active_turn_seconds"], "wall_span_seconds": es["wall_span_seconds"],
                 "blocking_wait_seconds": analysis["waiting"]["blocking_wait_seconds"],
                 "open_turns_excluded": es.get("open_turns_excluded", 0),
                 "open_waits_excluded": analysis["waiting"].get("open_waits_excluded", 0), "definitions": DEFINITIONS["time"]}
    m["context_and_artifacts"] = {"compactions_by_context": analysis["recovery"]["compactions"]}
    if reads is not None:
        m["context_and_artifacts"]["direct_reads"] = reads
    else:
        unavailable.append("direct-read census (needs the final workspace)")
    if growth:
        last = growth[-1]
        m["context_and_artifacts"]["artifact_growth"] = {"commits": len(growth), "final_total_bytes": last["total_bytes"],
                                                         "final_categories": last["categories"], "series_available": True}
    else:
        unavailable.append("artifact growth (needs workspace Git history)")
    if not controller_windows:
        unavailable.append("controller inference measurements (controller trace windows)")
    if not controller_activity:
        unavailable.append("controller transport/decision activity (no live session directory)")
    if verification is None:
        unavailable.append("mechanical outcome verification")
    m["information_value"] = {"status": "not_assessed", "note": "Operation purpose/necessity classification needs semantic assessment; none is invented."}
    m["lifecycle"] = {"status": "not_assessed_mechanically",
                      "note": "Phase/batch/checkpoint/authority states are semantic Task records; use the decision log or a lifecycle census."}
    m["unavailable"] = unavailable
    m["coverage"] = {"status": "partial" if unavailable or any(r["coverage"] != "complete" for r in token_rows) else "complete",
                     "unavailable": unavailable}
    return m


# ----------------------------------------------------------------------------- headline view & comparison

def headline(metrics: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Flat comparable measures: {name: {value, coverage}}. Missing measures are simply absent."""
    h: dict[str, dict[str, Any]] = {}
    run = metrics.get("run") or {}
    integrity = (run.get("capture_integrity") or {}).get("status")
    capture_issue = integrity in ("changed", "incomplete") or run.get("capture_drain_complete") is False

    def put(name, value, coverage="observed"):
        if value is not None:
            if capture_issue:
                coverage = f"capture:unverified ({coverage})"
            h[name] = {"value": value, "coverage": coverage}
    ex = (metrics.get("actors") or {}).get("executor")
    if not ex:
        return h
    rows = (metrics.get("token_accounting") or {}).get("contexts") or []
    ex_cov = next((r["coverage"] for r in rows if r["alias"] == ex["alias"]), "unknown")
    rv_cov = sorted({r["coverage"] for r in rows if r["role"] == "reviewer"})
    rv_cov = rv_cov[0] if len(rv_cov) == 1 else ("mixed:" + ",".join(rv_cov) if rv_cov else "unknown")
    for k, v in ex["complete_usage"].items():
        put(f"executor.{k}", v, f"tokens:{ex_cov}")
    for k in ("turns", "responses", "outer_calls", "compactions"):
        put(f"executor.{k}", ex[k])
    t = metrics["time"]
    lower = lambda n: f"lower-bound:{n}-open-excluded" if n else "observed"  # unknown durations are never counted as zero
    put("time.active_turn_seconds", t["active_turn_seconds"], lower(t.get("open_turns_excluded", 0)))
    put("time.wall_span_seconds", t["wall_span_seconds"])
    w = metrics["waiting"]
    put("waiting.blocking_wait_calls", w["blocking_wait_calls"])
    put("waiting.blocking_wait_seconds", w["blocking_wait_seconds"], lower(t.get("open_waits_excluded", 0)))
    r = metrics["reviews"]
    put("reviews.invocations", r["invocations"])
    put("reviews.contexts", r["contexts"])
    put("reviews.interrupted_or_error", sum(v for k, v in r["terminal_statuses"].items() if k != "terminal_response"))
    rs = (metrics["token_accounting"].get("reviewer_context_sum") or {})
    for k in ("input_tokens", "cached_input_tokens", "nominal_uncached_input", "output_tokens", "reasoning_output_tokens"):
        put(f"reviewers.{k}", rs.get(k), f"tokens:{rv_cov}")
    pr = metrics.get("protocol")
    if pr:
        put("execution.client_turn_starts", metrics["execution"].get("client_turn_starts"),
            "protocol:possibly-effective" if pr.get("client_turn_start_coverage") == "observed" else "protocol:incomplete")
    if pr:
        for status in ("failed", "interrupted"):
            put(f"protocol.root_turns_{status}", pr["root_terminals_by_status"].get(status, 0))
    for role, rd in ((metrics["context_and_artifacts"].get("direct_reads")) or {}).items():
        put(f"reads.{role}.direct_path_reads", rd["observable_direct_path_reads"], "conservative-lower-bound")
        put(f"reads.{role}.complete_confirmed_exposures", rd["complete_confirmed_exposures"], "conservative-lower-bound")
    ca = metrics["context_and_artifacts"].get("artifact_growth")
    if ca:
        put("artifacts.final_total_bytes", ca["final_total_bytes"])
    return h


def public_condition_headline(public: dict[str, Any], condition: str) -> dict[str, dict[str, Any]]:
    """Map the published research measurements to the common headline names (original definitions kept)."""
    c = public["conditions"][condition]
    h = {}

    def put(name, value, coverage="observed"):
        if value is not None:
            h[name] = {"value": value, "coverage": coverage}
    for k, v in c["complete_response_usage"].items():
        put(f"executor.{k}", v, "tokens:complete")
    put("executor.turns", c["parent_turns"]); put("executor.responses", c["parent_model_responses"])
    put("executor.outer_calls", c["parent_outer_calls"]); put("executor.compactions", c["parent_compactions"])
    put("time.active_turn_seconds", c["parent_active_seconds"]); put("time.wall_span_seconds", c["parent_wall_seconds"])
    put("waiting.blocking_wait_calls", c["native_blocking_wait_calls"]); put("waiting.blocking_wait_seconds", c["native_blocking_wait_seconds"])
    put("reviews.invocations", c["reviewer_invocations"]); put("reviews.contexts", c["reviewer_contexts"])
    put("execution.client_turn_starts", c["client_turn_start_requests"], "protocol:recorded-requests")
    return h


def compare_headlines(a: dict[str, dict], b: dict[str, dict], *, conditions_a: dict[str, Any], conditions_b: dict[str, Any],
                      label_a: str = "A", label_b: str = "B") -> dict[str, Any]:
    """Absolute values, deltas, coverage and condition differences. No causal claim; no pooling."""
    diffs = []
    keys = sorted(set(conditions_a) | set(conditions_b))
    for k in keys:
        if conditions_a.get(k) != conditions_b.get(k):
            diffs.append({"factor": k, label_a: conditions_a.get(k), label_b: conditions_b.get(k)})
    rows = []
    for name in sorted(set(a) | set(b)):
        va, vb = a.get(name), b.get(name)
        row: dict[str, Any] = {"measure": name, label_a: va, label_b: vb}
        if va and vb and isinstance(va["value"], (int, float)) and isinstance(vb["value"], (int, float)):
            row["coverage_match"] = va["coverage"] == vb["coverage"]
            if row["coverage_match"] and not va["coverage"].startswith("capture:unverified"):
                delta = vb["value"] - va["value"]
                row["delta"] = round(delta, 3) if isinstance(delta, float) else delta
                row["relative_percent"] = round(100 * delta / va["value"], 2) if va["value"] else None
            else:
                row["delta"] = None
                row["note"] = "capture integrity or measure coverage precludes a comparable delta"
        else:
            row["delta"] = None
            row["note"] = "not comparable: measure absent on one side (unavailable or unobserved)"
        rows.append(row)
    return {"schema": f"ae-eval-comparison/{SCHEMA_VERSION}", "labels": [label_a, label_b],
            "condition_differences": diffs, "measures": rows,
            "isolated_effect_claimable": False,
            "interpretation_limits": ["Differences in environment, model, strategy, interruptions or runtime prevent an isolated causal attribution.",
                                      "A single pair of runs does not establish a Skill effect; repeat with predeclared criteria and alternate order.",
                                      "Measures with different coverage definitions are shown side by side, never silently pooled."]}


# ----------------------------------------------------------------------------- rendering

def _fmt(v: Any) -> str:
    if isinstance(v, float):
        return f"{v:,.3f}"
    if isinstance(v, int) and not isinstance(v, bool):
        return f"{v:,}"
    return "—" if v is None else str(v)


def _render_integrity(metrics: dict[str, Any], L: list[str]) -> None:
    integ = metrics["integrity"]
    v = integ["mechanical_outcome_verification"]
    L.append("## Integrity")
    L.append(f"- Mechanical outcome verification: **{v.get('status')}** ({v.get('source_basis', 'n/a')}) — {integ['note']}")
    for prob in (v.get("problems") or [])[:10]:
        L.append(f"  - {prob}")
    d = integ["decisions"]
    L.append(f"- Decisions recorded: {d.get('recorded', 0)}; by source `{json.dumps(d.get('by_source', {}), sort_keys=True)}`; "
             f"actual human acceptance records {d.get('actual_human_acceptance', 0)}, delegated human-role acceptance {d.get('delegated_acceptance', 0)}")
    act = (metrics.get("controller") or {}).get("activity")
    if act:
        L.append(f"- Controller activity (infrastructure-recorded): waits {act.get('supervisor_waits', 0)}, returns "
                 f"`{json.dumps(act.get('supervisor_returns_by_reason', {}), sort_keys=True)}`, held root terminals {act.get('held_root_terminals', 0)}, "
                 f"commands `{json.dumps(act.get('commands_by_action_and_status', {}), sort_keys=True)}`")


def render_report(metrics: dict[str, Any]) -> str:
    """Readable private report generated from the structured metrics."""
    L: list[str] = []
    L.append(f"# Evaluation metrics report — {metrics['label']}")
    L.append("")
    L.append("*Private, generated from structured metrics. Mechanical measurements only: no semantic finding, acceptance or verdict.*")
    L.append("")
    ident = metrics.get("identity", {})
    L.append("## Identity and configuration")
    for k in ("experiment", "condition", "environment", "scenario", "profile", "snapshot_fingerprint", "fixture_commit"):
        if ident.get(k) is not None:
            L.append(f"- **{k}**: `{ident[k]}`")
    if ident.get("requested_profiles"):
        L.append(f"- **requested profiles**: `{json.dumps(ident['requested_profiles'], sort_keys=True)}`")
    obs = ident.get("observed", {})
    L.append(f"- **observed client versions**: {', '.join(obs.get('cli_versions', [])) or 'unknown'}")
    L.append(f"- **observed settings (model, effort)**: {', '.join('/'.join(map(str, s)) for s in obs.get('settings', [])) or 'unknown'}")
    L.append("")
    st = metrics.get("status") or {}
    L.append("## Status")
    L.append(f"- Run: **{st.get('run')}**; mechanical outcome: **{st.get('mechanical_outcome')}**; semantic acceptance: {st.get('semantic_acceptance')}")
    run = metrics.get("run") or {}
    if run.get("termination"):
        L.append(f"- Termination: `{json.dumps(run['termination'], sort_keys=True)}`; capture drained: {run.get('capture_drain_complete')}; "
                 f"unresolved at shutdown: `{json.dumps(run.get('unresolved_at_shutdown'), sort_keys=True)}`")
    if run.get("credential_residue"):
        L.append(f"- **credential residue**: {run['credential_residue']}")
    if run.get("error"):
        L.append(f"- collector error: {run['error']}")
    if run.get("shutdown_issues"):
        L.append(f"- collector shutdown issues: {', '.join(run['shutdown_issues'])}")
    if "probe" in metrics:
        L.append(f"- Capability probe: **{metrics['probe'].get('status')}** — {metrics['probe'].get('scope', '')}")
    if "cli" in metrics:
        tr = metrics["cli"].get("trace") or {}
        L.append(f"- CLI trace: terminal={tr.get('terminal')}, command items {tr.get('completed_command_items')}, decision {tr.get('decision')!r}; "
                 f"legacy grade **{(metrics['cli'].get('legacy_grade') or {}).get('status')}**")
    L.append("")
    L.append(f"## Coverage — **{metrics.get('coverage', {}).get('status', 'unknown')}**")
    for u in metrics.get("unavailable", []):
        L.append(f"- unavailable: {u}")
    for p in metrics.get("problems", []):
        L.append(f"- problem: {p}")
    L.append("")
    if "token_accounting" not in metrics:
        _render_integrity(metrics, L)
        return "\n".join(L) + "\n"
    L.append("## Token accounting (complete per-response sums, per scope)")
    L.append("")
    L.append(f"_{DEFINITIONS['tokens']}_")
    L.append("")
    L.append("| Context | Role | Input | Cached (within input) | Nominal uncached | Output | Reasoning (within output) | Compactions | Reconciled | Coverage |")
    L.append("|---|---|---:|---:|---:|---:|---:|---:|---|---|")
    for r in metrics["token_accounting"]["contexts"]:
        u = r["complete_response_usage"]
        L.append(f"| {r['alias'][-28:]} | {r['role']} | {_fmt(u['input_tokens'])} | {_fmt(u['cached_input_tokens'])} | {_fmt(u['nominal_uncached_input'])} | "
                 f"{_fmt(u['output_tokens'])} | {_fmt(u['reasoning_output_tokens'])} | {r['compactions']} | {r['reconciled']} | {r['coverage']} |")
    L.append("")
    e = metrics["execution"]
    t = metrics["time"]
    L.append("## Execution and time")
    L.append(f"- Executor turns {_fmt(e['turns'])}, responses {_fmt(e['responses'])}, outer tool calls {_fmt(e['outer_tool_calls'])} (`{json.dumps(e['outer_call_types'], sort_keys=True)}`)")
    L.append(f"- Active-turn seconds {_fmt(t['active_turn_seconds'])}; wall span {_fmt(t['wall_span_seconds'])}; blocking-wait seconds {_fmt(t['blocking_wait_seconds'])}"
             + (f" (lower bounds: {t.get('open_turns_excluded', 0)} open turn(s), {t.get('open_waits_excluded', 0)} open wait(s) excluded)"
                if t.get("open_turns_excluded") or t.get("open_waits_excluded") else ""))
    L.append(f"- _{DEFINITIONS['time']}_")
    L.append("")
    r = metrics["reviews"]
    L.append("## Reviews")
    L.append(f"- Invocations {r['invocations']} in {r['contexts']} contexts; terminal statuses `{json.dumps(r['terminal_statuses'], sort_keys=True)}`; "
             f"fresh/retained `{json.dumps(r['fresh_vs_retained'], sort_keys=True)}`")
    L.append("")
    L.append("| # | Dispatch | Context | Terminal status | Requested | Observed | Input | Output | Response SHA-256 |")
    L.append("|---:|---|---|---|---|---|---:|---:|---|")
    for x in r["rows"]:
        res = x.get("resources") or {}
        rp, op = x.get("requested_profile") or {}, x.get("observed_profile") or {}
        resp = (x.get("response") or {}).get("sha256")
        L.append(f"| {x['invocation']} | {x['dispatch_call']} | {x['context_relationship']} | {x['terminal_status']} | "
                 f"{rp.get('model')}/{rp.get('effort')} | {op.get('model')}/{op.get('effort')} | {_fmt(res.get('input_tokens'))} | "
                 f"{_fmt(res.get('output_tokens'))} | {(resp or '—')[:12]} |")
    L.append("")
    w = metrics["waiting"]
    L.append("## Waiting")
    L.append(f"- Blocking waits {w['blocking_wait_calls']} ({_fmt(w['blocking_wait_seconds'])} s); pending intervals {len(w['pending_intervals'])}; "
             f"child-active intervals {len(w['child_active_intervals'])}")
    if "material_events" in w:
        L.append(f"- Protocol events: material {_fmt(w['material_events'])}, liveness-only {_fmt(w['liveness_only_events'])}, server requests {w['server_requests']}")
    L.append("")
    rec = metrics["recovery"]
    L.append("## Recovery and uncertainty")
    L.append(f"- Compactions by context: `{json.dumps(rec['compactions'], sort_keys=True)}`; errored turns {len(rec['failed_or_errored_turns'])}; unterminated turns {len(rec['unterminated_turns'])}; client turn starts {rec['client_turn_starts']}")
    for u in rec["uncertainty"]:
        L.append(f"- unresolved: {u}")
    L.append("")
    ca = metrics["context_and_artifacts"]
    L.append("## Context and artifacts")
    if "artifact_growth" in ca:
        g = ca["artifact_growth"]
        L.append(f"- Artifact tree: {g['commits']} retained commits, final {_fmt(g['final_total_bytes'])} bytes (`{json.dumps(g['final_categories'], sort_keys=True)}`)")
    if "direct_reads" in ca:
        for role, s in ca["direct_reads"].items():
            L.append(f"- Direct reads ({role}): {s['observable_direct_path_reads']} reads, {s['unique_paths']} unique paths, "
                     f"{s['actor_path_version_repeats']} version-identified repeats, {s['complete_confirmed_exposures']} complete confirmed exposures")
        L.append(f"- _{DEFINITIONS['reads']}_")
    L.append("")
    _render_integrity(metrics, L)
    L.append("- Information value, lifecycle phases and acceptance: not assessed mechanically.")
    return "\n".join(L) + "\n"


def render_comparison(cmp: dict[str, Any]) -> str:
    a, b = cmp["labels"]
    L = [f"# Comparison — {a} vs {b}", "", "*Generated from structured metrics. Not a causal claim.*", ""]
    L.append("## Condition differences")
    if cmp["condition_differences"]:
        for d in cmp["condition_differences"]:
            L.append(f"- **{d['factor']}**: {a}=`{json.dumps(d[a], sort_keys=True)}` / {b}=`{json.dumps(d[b], sort_keys=True)}`")
    else:
        L.append("- none recorded (still not an isolated effect)")
    L.append("")
    L.append("## Measures")
    L.append("")
    L.append(f"| Measure | {a} | {b} | Δ | Δ % | Coverage |")
    L.append("|---|---:|---:|---:|---:|---|")
    for row in cmp["measures"]:
        va, vb = row.get(a), row.get(b)
        cov = (va or vb or {}).get("coverage", "")
        if va and vb and va["coverage"] != vb["coverage"]:
            cov = f"{va['coverage']} vs {vb['coverage']}"
        L.append(f"| {row['measure']} | {_fmt(va['value']) if va else '—'} | {_fmt(vb['value']) if vb else '—'} | "
                 f"{_fmt(row.get('delta'))} | {_fmt(row.get('relative_percent'))} | {cov} |")
    L.append("")
    L.append("## Interpretation limits")
    for x in cmp["interpretation_limits"]:
        L.append(f"- {x}")
    return "\n".join(L) + "\n"
