"""Deterministic, offline, single-pass trace analysis (KR02, KR03, KR04).

Reads preserved or live captures as *data*; never executes agent code; never writes beside its inputs.
Every unmatched, malformed or ambiguous fact stays explicit (unknown is not zero, absence is not proof).

Trial layout understood (historical native lifecycle layout, also produced by the Codex adapter)::

    <trial>/thread-start.json           root thread identity (optional but preferred)
    <trial>/protocol-input.jsonl        {"observed_monotonic", "request"}   (optional)
    <trial>/protocol-output.jsonl       {"observed_monotonic", "event"}     (optional)
    <trial>/client-home/sessions/**.jsonl   native session JSONL per context
"""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any

from . import events
from .accounting import ContextUsage, total
from .util import EvalKitError, Row, is_regular_unlinked, read_jsonl, seconds_between, sha256_file, sha256_text, source_path

SCHEMA = "ae-eval-trial-analysis/1"
TRACKED_CALLS = ("wait_agent", "spawn_agent", "followup_task", "send_message", "request_user_input_async",
                 "list_agents", "wait", "sleep")
DISPATCH_CALLS = ("spawn_agent", "followup_task")


def _alias_for(path: Path, root: Path | None) -> str:
    try:
        return path.relative_to(root).as_posix() if root else path.name
    except ValueError:
        return path.name


def _json_or_none(text: Any) -> Any:
    if isinstance(text, (dict, list)):
        return text
    try:
        return json.loads(text)
    except (TypeError, ValueError):
        return None


def _text_of(content: Any) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(c.get("text", "") for c in content if isinstance(c, dict) and isinstance(c.get("text"), str))
    return ""


def analyze_context(path: Path, *, alias: str | None = None, byte_limit: int | None = None,
                    keep_final_text: bool = True) -> dict[str, Any]:
    """Analyze one native session JSONL (one context). `byte_limit` restricts to a frozen prefix."""
    path = Path(path)
    if not is_regular_unlinked(path):
        raise EvalKitError("native session must be a regular, unlinked file")
    alias = alias or path.name
    usage = ContextUsage()
    meta: dict[str, Any] = {}
    settings: list[dict[str, Any]] = []
    turns: list[dict[str, Any]] = []
    open_turn: dict[str, Any] | None = None
    calls: dict[str, dict[str, Any]] = {}
    call_list: list[dict[str, Any]] = []
    call_counts: Counter = Counter()
    compactions: list[dict[str, Any]] = []
    responses: list[tuple] = []
    item_census: Counter = Counter()
    external_inputs: list[dict[str, Any]] = []
    anomalies = {"malformed_lines": 0, "truncated_tail": 0, "not_object": 0, "out_of_order_timestamps": 0,
                 "orphan_outputs": 0, "duplicate_call_ids": 0}
    last_ts = None
    lines = 0
    last_row: Row | None = None
    for row in read_jsonl(path, byte_limit=byte_limit):
        lines = row.line
        last_row = row
        if row.error:
            anomalies[{"malformed": "malformed_lines", "truncated_tail": "truncated_tail", "not_object": "not_object"}[row.error]] += 1
            continue
        e = row.obj
        ts = e.get("timestamp")
        if isinstance(ts, str):
            if last_ts and ts < last_ts:
                anomalies["out_of_order_timestamps"] += 1
            last_ts = max(last_ts, ts) if last_ts else ts
        kind = e.get("type")
        p = e.get("payload") if isinstance(e.get("payload"), dict) else {}
        sub = p.get("type")
        ref = events.source_ref(alias, row.line, row.byte)
        if kind == "session_meta":
            src = p.get("source")
            spawn = (src.get("subagent") or {}).get("thread_spawn", {}) if isinstance(src, dict) else {}
            meta = {"context_id": p.get("id"), "cli_version": p.get("cli_version"),
                    "parent_context_id": p.get("parent_thread_id") or spawn.get("parent_thread_id"),
                    "agent_path": p.get("agent_path") or spawn.get("agent_path"),
                    "started": p.get("timestamp") or ts}
        elif kind == "turn_context":
            settings.append({"turn_id": p.get("turn_id"), "model": p.get("model"), "effort": p.get("effort"),
                             "basis": "turn_context"})
        elif kind == "event_msg" and sub == "thread_settings_applied":
            ts_ = p.get("thread_settings") or {}
            settings.append({"turn_id": None, "model": ts_.get("model"), "effort": ts_.get("reasoning_effort"),
                             "basis": "thread_settings_applied"})
        elif kind == "event_msg" and sub == "task_started":
            attr = p.get("turn_attribution") or {}
            open_turn = {"turn_id": p.get("turn_id"), "root_turn_id": p.get("root_turn_id"), "start": ts, "end": None,
                         "duration_ms": None, "error": None, "terminal": False, "trigger": attr.get("turn_trigger"),
                         "initiating_agent_path": attr.get("initiating_agent_path"), "start_ref": ref}
            turns.append(open_turn)
        elif kind == "event_msg" and sub == "task_complete":
            turn = next((t for t in reversed(turns) if t["turn_id"] == p.get("turn_id") and not t["terminal"]), None)
            if turn is None:
                turn = {"turn_id": p.get("turn_id"), "start": None, "start_ref": None, "orphan_terminal": True}
                turns.append(turn)
            turn.update(end=ts, duration_ms=p.get("duration_ms"), error=p.get("error"), terminal=True, end_ref=ref,
                        has_final_message=bool(p.get("last_agent_message")))
            if open_turn is turn:
                open_turn = None
            final = p.get("last_agent_message")
            if isinstance(final, str) and final:
                turn["final_message_sha256"] = sha256_text(final)
                turn["final_message_bytes"] = len(final.encode("utf-8"))
                if keep_final_text:
                    turn["final_message"] = final
        elif kind == "token_usage_record":
            usage.response(row.line, p.get("usage"), p.get("response_id"), p.get("turn_id"))
            u = p.get("usage") or {}
            if isinstance(u.get("input_tokens"), int):
                responses.append((ts, p.get("turn_id"), u.get("input_tokens"), u.get("cached_input_tokens"),
                                  u.get("output_tokens"), u.get("reasoning_output_tokens"), u.get("total_tokens")))
        elif kind == "event_msg" and sub == "token_count" and p.get("info"):
            info = p["info"]
            usage.cumulative_update(row.line, info.get("total_token_usage"), info.get("last_usage_includes_reasoning"))
        elif kind == "compacted":
            usage.compaction(row.line, p.get("compaction_response_id"))
            compactions.append({"timestamp": ts, "line": row.line, "window_number": p.get("window_number"), "ref": ref})
        elif kind == "event_msg" and sub == "item_completed":
            item_census[(p.get("item") or {}).get("type", "unknown")] += 1
        elif kind == "response_item" and sub in ("function_call", "custom_tool_call"):
            name = p.get("name", "unknown")
            call_counts[name] += 1
            cid = p.get("call_id")
            rec = {"name": name, "call_id": cid, "timestamp": ts, "line": row.line, "ref": ref,
                   "turn_id": (open_turn or {}).get("turn_id")}
            if name in TRACKED_CALLS:
                rec["arguments"] = p.get("arguments", p.get("input"))
            if cid in calls:
                anomalies["duplicate_call_ids"] += 1
            calls[cid] = rec
            call_list.append(rec)
        elif kind == "response_item" and sub in ("function_call_output", "custom_tool_call_output"):
            rec = calls.get(p.get("call_id"))
            if rec is None:
                anomalies["orphan_outputs"] += 1
            else:
                rec["end"] = ts
                if ts and rec["timestamp"]:
                    rec["seconds"] = seconds_between(rec["timestamp"], ts)
                if rec["name"] in TRACKED_CALLS:
                    rec["output"] = p.get("output")
        elif kind == "response_item" and sub == "message" and p.get("role") == "user":
            md = e.get("metadata") or {}
            if md.get("client_authored"):
                external_inputs.append({"timestamp": ts, "line": row.line, "bytes": len(_text_of(p.get("content")).encode())})
    source_sha = sha256_file(path) if byte_limit is None else None
    result = usage.result()
    per_turn = {}
    for t in turns:
        u = usage.usage_for_turn(t.get("turn_id"))
        t["usage"] = u
        if u:
            per_turn[t["turn_id"]] = u
    return {
        "alias": alias, "schema": events.NATIVE_SCHEMA, "analysis_schema": SCHEMA, **meta,
        "source": {"bytes": path.stat().st_size if byte_limit is None else byte_limit, "lines": lines,
                   "sha256": source_sha, "frozen_prefix_bytes": byte_limit,
                   "last_line_complete": bool(last_row and not last_row.error)},
        "anomalies": anomalies, "observed_settings": settings, "turns": turns, "usage": result,
        "outer_calls": dict(call_counts), "outer_call_total": sum(call_counts.values()), "calls": call_list,
        "compactions": compactions, "model_responses": len(usage.responses), "responses_timeline": responses,
        "item_completions_by_type": dict(item_census), "external_inputs": external_inputs,
    }


# ----------------------------------------------------------------------------- protocol streams

def analyze_protocol(trial: Path, root_thread: str | None) -> dict[str, Any] | None:
    out_path = source_path(trial, "protocol-output.jsonl")
    in_path = source_path(trial, "protocol-input.jsonl")
    if out_path is None:
        return None
    methods: Counter = Counter()
    classes: Counter = Counter()
    seen_keys: set = set()
    duplicates = 0
    items: dict[tuple, str] = {}
    roots: list[dict[str, Any]] = []
    children: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []
    server_requests: list[dict[str, Any]] = []
    unclassified: Counter = Counter()
    anomalies = {"malformed_lines": 0, "truncated_tail": 0, "not_object": 0, "missing_event_wrapper": 0, "unparseable_peer_lines": 0}
    monotonic_regressions = 0
    last_mono = None
    error_response_ids = set()
    acknowledged_turns = {}
    for row in read_jsonl(out_path):
        if row.error:
            anomalies[{"malformed": "malformed_lines", "truncated_tail": "truncated_tail", "not_object": "not_object"}[row.error]] += 1
            continue
        if "unparseable_line" in row.obj:  # peer output that was not JSON, preserved verbatim by the collector
            anomalies["unparseable_peer_lines"] += 1
            continue
        ev = row.obj.get("event")
        if not isinstance(ev, dict):
            anomalies["missing_event_wrapper"] += 1
            continue
        if "id" in ev and "method" not in ev and "error" in ev:
            error_response_ids.add(str(ev["id"]))
        if "id" in ev and "method" not in ev and isinstance(ev.get("result"), dict):
            turn = ev["result"].get("turn")
            if isinstance(turn, dict) and isinstance(turn.get("id"), str):
                ack = acknowledged_turns.setdefault(str(ev["id"]), set())
                ack.add(turn["id"])
        mono = row.obj.get("observed_monotonic")
        if isinstance(mono, (int, float)):
            if last_mono is not None and mono < last_mono:
                monotonic_regressions += 1
            last_mono = mono
        key = events.event_key(ev)
        if key is not None:
            if key in seen_keys:
                duplicates += 1
                continue
            seen_keys.add(key)
        method = ev.get("method")
        methods[str(method)] += 1
        c = events.classify_protocol_event(ev, root_thread=root_thread)
        classes[c["class"]] += 1
        if c["class"] == "other":
            unclassified[str(method)] += 1
        params = ev.get("params") or {}
        if method == "item/completed":
            it = params.get("item") or {}
            items[(params.get("threadId"), it.get("id"))] = it.get("type")
        if method == "turn/completed":
            t = params.get("turn") or {}
            terminal = {"turn_id": t.get("id"), "status": t.get("status"), "error_code": (t.get("error") or {}).get("codexErrorInfo"),
                        "duration_ms": t.get("durationMs"), "line": row.line}
            if params.get("threadId") == root_thread and root_thread is not None:
                roots.append(terminal)
            elif params.get("threadId"):
                children.append({"thread_id": params["threadId"], **terminal})
        if method == "error":
            errors.append({"line": row.line, "thread_id": params.get("threadId"), "turn_id": params.get("turnId")})
        if c["reason"] == "server_request":
            server_requests.append({"line": row.line, "method": method})
    starts: list[dict[str, Any]] = []
    failed_starts: list[dict[str, Any]] = []
    has_input = in_path is not None
    input_anoms = {"malformed_lines": 0, "truncated_tail": 0, "not_object": 0, "invalid_request": 0}
    if has_input:
        attempts, send_failed = [], set()
        for row in read_jsonl(in_path):
            if row.error:
                input_anoms["malformed_lines" if row.error == "malformed" else row.error] += 1
                continue
            if isinstance(row.obj.get("send_failed"), dict):
                send_failed.add(str(row.obj["send_failed"].get("id")))
                continue
            req = row.obj.get("request")
            if not isinstance(req, dict):
                input_anoms["invalid_request"] += 1
                continue
            if req.get("method") == "turn/start":
                params = req.get("params")
                thread_id = params.get("threadId") if isinstance(params, dict) else None
                if req.get("id") is None or not isinstance(thread_id, str) or not thread_id:
                    input_anoms["invalid_request"] += 1
                attempts.append({"line": row.line, "id": str(req.get("id")), "thread_id": thread_id})
        for a in attempts:  # a start without any response stays counted: whether it took effect is unknown
            reason = "send_failed" if a["id"] in send_failed else "error_response" if a["id"] in error_response_ids else None
            (failed_starts if reason else starts).append({
                "line": a["line"], "thread_id": a["thread_id"], "acknowledged_turn_ids": sorted(acknowledged_turns.get(a["id"], ())),
                **({"reason": reason} if reason else {})})
    material = classes.get("material", 0)
    live = classes.get("liveness_only", 0)
    return {"methods": dict(methods), "classification": dict(classes), "duplicate_events_dropped": duplicates,
            "completed_items_by_type": dict(Counter(items.values())), "root_terminals": roots, "child_terminals": children, "errors": errors,
            "server_requests": server_requests, "client_turn_starts": starts, "client_turn_starts_not_taken_effect": failed_starts,
            "client_turn_start_coverage": ("partial" if any(input_anoms.values()) else "observed") if has_input else "unavailable",
            "protocol_output_coverage": "partial" if any(anomalies.values()) else "observed",
            "unclassified_methods": dict(unclassified),
            "material_events": material, "liveness_only_events": live,
            "liveness_note": "Liveness-only events never require a model wake; a host that still returns control on them is a measured limitation, not solved.",
            "anomalies": {**anomalies, "monotonic_regressions": monotonic_regressions, "input": input_anoms},
            "sha256": {"protocol-output.jsonl": sha256_file(out_path),
                       **({"protocol-input.jsonl": sha256_file(in_path)} if has_input else {})}}


# ----------------------------------------------------------------------------- reviews, waits, recovery

def _match_context(d: dict[str, Any], contexts: list[dict[str, Any]], parent_id: str | None) -> dict[str, Any] | None:
    out = _json_or_none(d.get("output")) or {}
    args = _json_or_none(d.get("arguments"))
    args = args if isinstance(args, dict) else {}
    out = out if isinstance(out, dict) else {}
    kids = [c for c in contexts if c.get("parent_context_id") == parent_id]
    ident = out.get("agent_id")
    if ident:
        hit = [c for c in kids if c.get("context_id") == ident]
        if len(hit) == 1:
            return hit[0]
    task, target = args.get("task_name"), args.get("target")
    hits = [c for c in kids if (task and (c.get("agent_path") or "").endswith("/" + str(task)))
            or (target and (target == c.get("context_id") or target == c.get("agent_path")
                            or (c.get("agent_path") or "").endswith("/" + str(target))))]
    return hits[0] if len(hits) == 1 else None


def review_invocations(root: dict[str, Any], contexts: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Actual dispatches and their reviewer attempts. No verdicts: status is mechanical, judgment is not."""
    dispatches = sorted((c for c in root["calls"] if c["name"] in DISPATCH_CALLS), key=lambda c: c["timestamp"] or "")
    invocations = []
    seen_contexts: Counter = Counter()
    for i, d in enumerate(dispatches, 1):
        ctx = _match_context(d, contexts, root.get("context_id"))
        args = _json_or_none(d.get("arguments"))
        args = args if isinstance(args, dict) else {}
        rec: dict[str, Any] = {"invocation": i, "dispatch_call": d["name"], "dispatch_timestamp": d["timestamp"],
                               "dispatch_ref": d["ref"], "context_id": ctx["context_id"] if ctx else None,
                               "requested_profile": {"model": args.get("model"), "effort": args.get("reasoning_effort") or args.get("effort")},
                               "correlation": "matched" if ctx else "unmatched"}
        if ctx is None or not isinstance(d["timestamp"], str):
            if ctx is not None:
                rec["correlation"] = "unmatched"
            rec.update(context_relationship="unknown", terminal_status="unknown", turns=[])
            rec["verdict"] = None
            invocations.append(rec)
            continue
        first = seen_contexts[ctx["context_id"]] == 0
        seen_contexts[ctx["context_id"]] += 1
        rec["context_relationship"] = "fresh" if first and d["name"] == "spawn_agent" else "retained"
        nxt = next((x["timestamp"] for x in dispatches[i:] if _same(x, ctx, contexts, root) and x["timestamp"]), None)
        t = [x for x in ctx["turns"] if x.get("start") and x["start"] >= d["timestamp"] and (nxt is None or x["start"] < nxt)]
        rec["turns"] = [{"turn_id": x.get("turn_id"), "start": x["start"], "end": x.get("end"), "terminal": x.get("terminal"),
                         "error": (x.get("error") or {}).get("codex_error_info") if isinstance(x.get("error"), dict) else x.get("error"),
                         "usage": x.get("usage"), "duration_ms": x.get("duration_ms")} for x in t]
        observed = [s for s in ctx["observed_settings"] if s["turn_id"] in {x.get("turn_id") for x in t}] or ctx["observed_settings"][-1:]
        rec["observed_profile"] = {"model": observed[-1]["model"], "effort": observed[-1]["effort"],
                                   "basis": "client-recorded native settings; not server attestation"} if observed else None
        if not t:
            rec["terminal_status"] = "no_turn_observed"
        else:
            last = t[-1]
            if not last.get("terminal"):
                rec["terminal_status"] = "interrupted_no_terminal_record"
            elif last.get("error"):
                rec["terminal_status"] = "terminal_error"
            elif last.get("has_final_message"):
                rec["terminal_status"] = "terminal_response"
            else:
                rec["terminal_status"] = "terminal_empty_response"
            rec["response"] = _response_metadata(last)
            rec["responses"] = [{**_response_metadata(x), "_response_text": x.get("final_message")} for x in t
                                if x.get("final_message_sha256")]
            rec["resources"] = total(x["usage"] for x in t if x.get("usage")) if any(x.get("usage") for x in t) else None
            rec["resource_scope"] = "reviewer-context turns attributed to this dispatch; separate from Executor and Controller"
            rec["end"] = last.get("end")
        rec["verdict"] = None
        rec["verdict_note"] = "Verdicts and acceptance scope are semantic: supply them through the decision log, not from parsing."
        invocations.append(rec)
    return invocations


def _response_metadata(turn: dict[str, Any]) -> dict[str, Any]:
    return {"present": bool(turn.get("final_message_sha256")), "sha256": turn.get("final_message_sha256"),
            "bytes": turn.get("final_message_bytes"), "source": turn.get("end_ref"), "turn_id": turn.get("turn_id")}


def _same(dispatch: dict[str, Any], ctx: dict[str, Any], contexts: list[dict[str, Any]], root: dict[str, Any]) -> bool:
    other = _match_context(dispatch, contexts, root.get("context_id"))
    return bool(other and other["context_id"] == ctx["context_id"])


def blocking_waits(root: dict[str, Any]) -> list[dict[str, Any]]:
    out = []
    for c in root["calls"]:
        if c["name"] != "wait_agent":
            continue
        args = _json_or_none(c.get("arguments"))
        args = args if isinstance(args, dict) else {}
        out.append({"start": c["timestamp"], "end": c.get("end"), "seconds": c.get("seconds"),
                    "requested_timeout_ms": args.get("timeout_ms"), "ref": c["ref"],
                    "returned": c.get("end") is not None})
    return out


def analyze_trial(trial: Path, *, label: str | None = None, keep_final_text: bool = True) -> dict[str, Any]:
    """Analyze one trial/condition directory in the common layout."""
    trial = Path(trial)
    label = label or trial.name
    sessions = native_session_paths(trial)
    contexts = [analyze_context(p, alias=_alias_for(p, trial), keep_final_text=keep_final_text) for p in sessions]
    root_thread = None
    ts_path = source_path(trial, "thread-start.json")
    if ts_path is not None:
        try:
            root_thread = json.loads(ts_path.read_text(encoding="utf-8"))["thread"]["id"]
        except (ValueError, KeyError, TypeError):
            root_thread = None
    roots = [c for c in contexts if (root_thread and c.get("context_id") == root_thread) or (not root_thread and not c.get("parent_context_id"))]
    problems: list[str] = []
    if len(roots) != 1:
        problems.append(f"expected exactly one root context, found {len(roots)}")
    root = roots[0] if roots else None
    for c in contexts:
        c["role"] = "executor" if c is root else ("reviewer" if c.get("parent_context_id") else "unknown")
    protocol = analyze_protocol(trial, root.get("context_id") if root else root_thread)
    result: dict[str, Any] = {"schema": SCHEMA, "label": label, "problems": problems, "contexts": contexts, "protocol": protocol}
    if root is None:
        return result
    reviews = review_invocations(root, [c for c in contexts if c is not root])
    waits = blocking_waits(root)
    turns = [t for t in root["turns"] if t.get("start")]
    active = sum((t.get("duration_ms") or 0) for t in turns) / 1000 if turns else None
    wall = seconds_between(turns[0]["start"], max(t["end"] for t in turns if t.get("end"))) if any(t.get("end") for t in turns) else None
    child_active = [{"context_id": c["context_id"], "turn_id": t.get("turn_id"), "start": t.get("start"), "end": t.get("end")}
                    for c in contexts if c is not root for t in c["turns"]]
    pending = [{"invocation": r["invocation"], "dispatch": r["dispatch_timestamp"], "end": r.get("end")} for r in reviews]
    uncertainty = list(problems)
    uncertainty += [f"invocation {r['invocation']}: dispatch not matched to a reviewer context" for r in reviews if r["correlation"] == "unmatched"]
    uncertainty += [f"invocation {r['invocation']}: {r['terminal_status']}" for r in reviews
                    if r["terminal_status"] in ("interrupted_no_terminal_record", "terminal_error", "no_turn_observed")]
    for c in contexts:
        for k, v in c["anomalies"].items():
            if v:
                uncertainty.append(f"{c['alias']}: {k}={v}")
    result["root_context_id"] = root.get("context_id")
    result["review_invocations"] = reviews
    result["waiting"] = {
        "blocking_waits": waits,
        "blocking_wait_calls": len(waits), "blocking_wait_seconds": round(sum(w["seconds"] or 0 for w in waits), 3),
        "open_waits_excluded": sum(w["seconds"] is None for w in waits),  # never returned: excluded, so the sum is a lower bound
        "pending_intervals": pending, "child_active_intervals": child_active,
        "overlap_note": "Blocking, pending and child-active intervals overlap parent work and each other; never add them.",
    }
    result["recovery"] = {
        "compactions": {c["alias"]: len(c["compactions"]) for c in contexts if c["compactions"]},
        "failed_or_errored_turns": [{"alias": c["alias"], "turn_id": t.get("turn_id"), "error": t.get("error")}
                                    for c in contexts for t in c["turns"] if t.get("error")],
        "unterminated_turns": [{"alias": c["alias"], "turn_id": t.get("turn_id")} for c in contexts for t in c["turns"] if not t.get("terminal")],
        "client_turn_starts": len(protocol["client_turn_starts"]) if protocol and protocol["client_turn_start_coverage"] != "unavailable" else None,
        "uncertainty": uncertainty,
    }
    result["executor_summary"] = {
        "turns": len(turns), "responses": root["model_responses"], "outer_calls": root["outer_call_total"],
        "outer_call_types": root["outer_calls"], "compactions": len(root["compactions"]),
        "active_turn_seconds": active, "wall_span_seconds": wall,
        "open_turns_excluded": sum(t.get("duration_ms") is None for t in turns),  # no duration recorded: the sum is a lower bound
        "definitions": {"active_turn_seconds": "sum of native task_complete duration_ms (model work, tools and blocking waits)",
                        "wall_span_seconds": "first turn start to last turn end; also contains quota pauses and input/scheduling gaps"},
    }
    result["review_summary"] = {"invocations": len(reviews), "contexts": len({r["context_id"] for r in reviews if r["context_id"]}),
                                "terminal_statuses": dict(Counter(r["terminal_status"] for r in reviews))}
    return result


def native_session_paths(trial: Path) -> list[Path]:
    root = source_path(trial, "client-home/sessions", directory=True)
    if root is None:
        return []
    sessions = []
    for path in sorted(root.rglob("*")):
        if path.is_symlink():
            raise EvalKitError("linked entry in native session inventory")
        if path.suffix == ".jsonl":
            sessions.append(source_path(trial, path.relative_to(trial).as_posix()))
    return sessions


def strip_for_metrics(analysis: dict[str, Any]) -> dict[str, Any]:
    """Compact, shareable-with-controller view: no response text, calls, or per-response timelines."""
    clean = json.loads(json.dumps(analysis, default=str))
    for c in clean.get("contexts", []):
        for k in ("calls", "responses_timeline"):
            c.pop(k, None)
        for t in c.get("turns", []):
            t.pop("final_message", None)
    for r in clean.get("review_invocations", []):
        r.pop("_response_text", None)
        for response in r.get("responses", []):
            response.pop("_response_text", None)
    return clean
