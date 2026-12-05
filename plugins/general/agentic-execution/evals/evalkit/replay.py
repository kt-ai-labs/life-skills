"""Historical offline replay (KR05, KR13).

Replays preserved, protected evidence through the same analyzers used for live captures and compares
the result with independently published measurements for *compatible scopes only*. It never starts a
session, never executes anything found in the evidence, never modifies the inputs and writes only to a
separate destination. Discrepancies are reported with their documented explanation when one exists; no
calculation is adjusted to match a number.

Replay configuration (local, Git-ignored; see ``replay.example.toml``) names preserved trial directories
and, optionally, a controller activity index. Aliases follow the published research (``Baseline``,
``Candidate``, ...); paths are private and never appear in tracked files.
"""
from __future__ import annotations

import json
import re
import tomllib
from pathlib import Path
from typing import Any

from . import accounting, analysis, artifacts, cli_trace, metrics, probes, trialreport
from .util import EvalKitError, SCHEMA_VERSION, read_jsonl, utc_now, write_json, write_private_text

REPLAY_SCHEMA = f"ae-eval-replay/{SCHEMA_VERSION}"
FIELDS = accounting.FIELDS + accounting.DERIVED


OPTIONAL_PUBLISHED = {"file_read_summary": "file-read-summary.json", "artifact_growth": "artifact-growth.json"}
# Published condition fields that are not mechanical trace measurements (semantic/lifecycle assessments or labels).
NOT_MECHANICAL = {"execution_checkpoints": "accepted-checkpoint count is a semantic lifecycle assessment",
                  "ordinary_gates_under_chosen_strategy": "gate count under the chosen strategy is a semantic lifecycle assessment",
                  "evidence": "evidence identifiers of the publication, not a measurement"}


def load_config(path: Path) -> dict[str, Any]:
    path = Path(path)
    data = tomllib.loads(path.read_text(encoding="utf-8")) if path.suffix == ".toml" else json.loads(path.read_text(encoding="utf-8"))
    base = path.resolve().parent
    probe_expected = data.get("probe_expected_status")
    if probe_expected is not None and probe_expected not in ("capability_observed", "capability_not_observed", "inconclusive"):
        raise EvalKitError("invalid probe_expected_status")
    disjoint = data.get("controller_disjoint_windows")
    if disjoint is not None and (not isinstance(disjoint, dict) or set(disjoint) != {"windows", "basis"}
            or not isinstance(disjoint["windows"], list) or not disjoint["windows"]
            or not all(isinstance(w, str) and w for w in disjoint["windows"])
            or not isinstance(disjoint["basis"], str) or not disjoint["basis"].strip()):
        raise EvalKitError("controller_disjoint_windows needs published window IDs and a basis")
    out: dict[str, Any] = {"public_metrics": None, "trials": {}, "probe": None, "probe_expected_status": probe_expected,
                           "controller_disjoint_windows": disjoint,
                           "controller_index": None, "legacy_cli_root": None,
                           "prior_campaign_summary": None, "base": str(base), **{k: None for k in OPTIONAL_PUBLISHED},
                           "controller_coverage_limitations": _coverage_limitations(data.get("controller_coverage_limitations"))}

    def res(v):
        p = Path(v)
        return p if p.is_absolute() else (base / p)
    for k in ("public_metrics", "controller_index", "probe", "legacy_cli_root", "prior_campaign_summary", *OPTIONAL_PUBLISHED):
        if data.get(k):
            out[k] = res(data[k])
    if out["public_metrics"]:  # published companion datasets beside the metrics file are used when not named explicitly
        for k, name in OPTIONAL_PUBLISHED.items():
            cand = Path(out["public_metrics"]).parent / name
            if out[k] is None and cand.is_file():
                out[k] = cand
    labels = set()
    for alias, spec in (data.get("trials") or {}).items():
        label = spec.get("label", alias)
        if not isinstance(label, str) or not label.strip() or label in (".", "..") or re.search(r'[<>:"/\\|?*\x00-\x1f]', label):
            raise EvalKitError("each replay label must be a single safe filename component")
        filename_key = label.casefold()
        if filename_key in labels:
            raise EvalKitError("replay labels must be distinct")
        labels.add(filename_key)
        out["trials"][alias] = {"path": res(spec["path"]), "workspace": res(spec["workspace"]) if spec.get("workspace") else None,
                                "label": label}
    if not out["trials"] and not out["controller_index"] and not out["legacy_cli_root"] and not out["probe"]:
        raise EvalKitError("replay config names no trials, probe, controller index or legacy CLI trials")
    return out


def _diff(published: dict[str, int], observed: dict[str, int]) -> dict[str, int]:
    return {k: observed.get(k) - published[k] if isinstance(observed.get(k), int) else None
            for k in published if observed.get(k) != published[k]}


def _check(name: str, published: Any, observed: Any) -> dict[str, Any]:
    ok = published == observed
    return {"check": name, "published": published, "observed": observed, "match": ok, "status": "exact_match" if ok else "unexplained_discrepancy"}


def _not_reproduced(name: str, published: Any, reason: str) -> dict[str, Any]:
    return {"check": name, "published": published, "observed": None, "match": False, "status": "not_reproduced", "note": reason}


def compare_condition(pub: dict[str, Any], m: dict[str, Any], analysis_result: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    """Compare one condition's replayed metrics with *every* published mechanical measurement of that condition.

    A published measure that the replay does not produce is a failure (``not_reproduced``), never silently skipped.
    """
    ph = metrics.public_condition_headline({"conditions": {"c": pub}}, "c")
    mh = metrics.headline(m)
    checks = []
    for name, p in ph.items():
        o = mh.get(name)
        checks.append(_not_reproduced(name, p["value"], "measure absent from the replayed metrics") if o is None
                      else _check(name, p["value"], o["value"]))
    root = next((c for c in (analysis_result or {}).get("contexts", []) if c.get("role") == "executor"), None)
    extra = {"executor.outer_call_types": ("parent_outer_call_types", lambda r: dict(r["outer_calls"])),
             "executor.final_token_count_series": ("parent_final_token_count_series" if "parent_final_token_count_series" in pub else "final_token_count_series",
                                                   lambda r: r["usage"]["final_token_count_series"]),
             "executor.compaction_response_difference": ("compaction_response_difference",
                                                         lambda r: r["usage"].get("difference_response_minus_cumulative"))}
    for name, (key, get) in extra.items():
        if key not in pub:
            continue
        if root is None:
            checks.append(_not_reproduced(name, pub[key], "no executor context replayed"))
        else:
            checks.append(_check(name, pub[key], get(root)))
    for key in ("executor_profile", "reviewer_profile"):
        if key in pub and root is not None:
            role = "executor" if key == "executor_profile" else "reviewer"
            observed = sorted({(s["model"], s["effort"]) for c in analysis_result["contexts"] if c.get("role") == role
                               for s in c["observed_settings"] if s.get("model")})
            want = (pub[key].get("model"), pub[key].get("effort"))
            checks.append({"check": f"{role}.observed_profile", "published": pub[key], "observed": [list(x) for x in observed],
                           "match": observed == [want], "status": "exact_match" if observed == [want] else "unexplained_discrepancy",
                           "note": "client-recorded settings; not server attestation"})
    known = {"complete_response_usage", "parent_turns", "parent_model_responses", "parent_outer_calls", "parent_compactions",
             "parent_active_seconds", "parent_wall_seconds", "native_blocking_wait_calls", "native_blocking_wait_seconds",
             "reviewer_invocations", "reviewer_contexts", "client_turn_start_requests", "executor_profile", "reviewer_profile",
             *(v[0] for v in extra.values())}
    for key in sorted(set(pub) - known):
        reason = NOT_MECHANICAL.get(key)
        checks.append({"check": key, "published": pub[key], "observed": None, "match": None,
                       "status": "not_reconstructable_mechanically" if reason else "not_reproduced",
                       "note": reason or "published field without a replay definition"})
        if not reason:
            checks[-1]["match"] = False
    return checks


def compare_contexts(public_contexts: list[dict[str, Any]], analysis_result: dict[str, Any], *, executor_alias: str,
                     reviewer_aliases: list[str]) -> list[dict[str, Any]]:
    """Per-context comparison for the named published contexts. Reviewer contexts are ordered by first turn start.

    Every named published context must be found and must match; a missing one is ``not_reproduced``.
    """
    ex = [c for c in analysis_result["contexts"] if c["role"] == "executor"]
    rv = sorted((c for c in analysis_result["contexts"] if c["role"] == "reviewer"),
                key=lambda c: (c["turns"][0].get("start") or "") if c["turns"] else "")
    by_alias = {executor_alias: ex[0]} if ex else {}
    by_alias.update(dict(zip(reviewer_aliases, rv)))
    wanted = [p for p in public_contexts if p["alias"] == executor_alias or p["alias"] in reviewer_aliases]
    out = []
    for p in wanted:
        c = by_alias.get(p["alias"])
        if c is None:
            out.append({"alias": p["alias"], "match": False, "status": "not_reproduced", "note": "no replayed context for this published alias"})
            continue
        got = c["usage"]
        row = {"alias": p["alias"],
               "complete_usage_match": not _diff(p["complete_response_usage"], got["response_usage_sum"]),
               "final_series_match": got["final_token_count_series"] is not None and not _diff(p["final_token_count_series"], got["final_token_count_series"]),
               "turns_match": len([t for t in c["turns"] if t.get("start")]) == p["turns"],
               "compactions_match": len(c["compactions"]) == p["compactions"],
               "outer_calls_match": dict(c["outer_calls"]) == p["outer_calls"]}
        row["match"] = all(v for k, v in row.items() if k.endswith("_match"))
        row["status"] = "exact_match" if row["match"] else "unexplained_discrepancy"
        out.append(row)
    if wanted and len(rv) > len(reviewer_aliases):  # only when the publication lists this condition's contexts
        out.append({"alias": "(extra replayed reviewer contexts)", "match": False, "status": "unexplained_discrepancy",
                    "note": f"{len(rv) - len(reviewer_aliases)} replayed reviewer context(s) have no published counterpart"})
    return out


def _published_aliases(public_contexts: list[dict[str, Any]], prefix: str) -> tuple[str, list[str]]:
    """Published alias convention: '<Condition>-executor' and '<C>-reviewer-<n>' (n = order of first turn)."""
    ex = f"{prefix}-executor"
    rv = sorted((p["alias"] for p in public_contexts if p["alias"].startswith(f"{prefix[0]}-reviewer-")),
                key=lambda a: int(a.rsplit("-", 1)[1]))
    return ex, rv


def compare_reads(published: list[dict[str, Any]], condition: str, reads: dict[str, Any] | None) -> list[dict[str, Any]]:
    out = []
    for p in [r for r in published if r.get("condition") == condition]:
        got = (reads or {}).get(p["role"])
        if got is None:
            out.append(_not_reproduced(f"reads.{p['role']}", None, "direct-read census not produced (workspace missing?)"))
            continue
        diffs = {k: {"published": p[k], "observed": got.get(k)} for k in p if k not in ("condition", "role") and p[k] != got.get(k)}
        out.append({"check": f"reads.{p['role']}", "match": not diffs, "status": "exact_match" if not diffs else "unexplained_discrepancy",
                    **({"differences": diffs} if diffs else {})})
    return out


def compare_growth(published: list[dict[str, Any]], condition: str, growth: list[dict[str, Any]] | None) -> list[dict[str, Any]]:
    pub = [r for r in published if r.get("condition") == condition]
    if not pub:
        return []
    if growth is None:
        return [_not_reproduced("artifact_growth", len(pub), "artifact growth not produced (workspace missing?)")]
    mism = [p["retained_commit_ordinal"] for p, g in zip(pub, growth) if (p["categories"], p["total_bytes"]) != (g["categories"], g["total_bytes"])]
    ok = len(pub) == len(growth) and not mism
    return [{"check": "artifact_growth", "published": {"commits": len(pub)}, "observed": {"commits": len(growth)},
             "match": ok, "status": "exact_match" if ok else "unexplained_discrepancy",
             **({"mismatched_ordinals": mism[:20]} if mism else {})}]


def _coverage_limitations(raw: Any) -> dict[str, dict[str, Any]]:
    """A documented edge gap states its independently supported response count and carries no token values."""
    if raw is not None and not isinstance(raw, dict):
        raise EvalKitError("controller_coverage_limitations must be a table")
    out = {}
    declared_windows: set[str] = set()
    for lid, lim in (raw or {}).items():
        if not isinstance(lim, dict) or set(lim) != {"windows", "basis", "edge", "missing_responses"}:
            raise EvalKitError(f"controller coverage limitation {lid!r} needs windows, basis, edge and missing_responses (no token values)")
        wins = lim.get("windows")
        count = lim.get("missing_responses")
        if not isinstance(wins, list) or not wins or not all(isinstance(w, str) and w for w in wins) \
                or not isinstance(lim.get("basis"), str) or not lim["basis"].strip() \
                or lim.get("edge") not in ("start", "end") or type(count) is not int or count < 1:
            raise EvalKitError(f"invalid window, basis, edge or independent response count in controller coverage limitation {lid!r}")
        if declared_windows.intersection(wins) or len(set(wins)) != len(wins):
            raise EvalKitError("use at most one controller coverage limitation per window")
        declared_windows.update(wins)
        out[lid] = dict(lim)
    return out


def _calls_sum(items: list[dict[str, int]]) -> dict[str, int]:
    out: dict[str, int] = {}
    for d in items:
        for k, v in d.items():
            out[k] = out.get(k, 0) + v
    return {k: v for k, v in out.items() if v}


def _residual_minus(a: dict[str, Any], b: dict[str, Any]) -> dict[str, Any]:
    return {"responses": a["responses"] - b["responses"], "usage": {k: a["usage"][k] - b["usage"].get(k, 0) for k in a["usage"]},
            "outer_calls": _calls_sum([a["outer_calls"], {t: -n for t, n in b["outer_calls"].items()}])}


def _non_negative(r: dict[str, Any]) -> bool:
    return r["responses"] >= 0 and all(v >= 0 for v in r["usage"].values()) and all(v >= 0 for v in r["outer_calls"].values())


def _is_zero(r: dict[str, Any]) -> bool:
    return r["responses"] == 0 and not any(r["usage"].values()) and not r["outer_calls"]


def controller_windows(index_path: Path, public_windows: list[dict[str, Any]] | None,
                       limitations: dict[str, dict[str, Any]] | None = None,
                       disjoint_cut: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    """Windows over a preserved controller activity index (derived usage/activity index, no bodies).

    Exact reproduction, derived reconciliation and coverage limitations are kept apart:

    * ``match`` — reproduced exactly from the preserved index.
    * ``derived_reconciliation`` — the index starts/ends inside the window and the published-minus-observed
      residual equals *exactly* published, pairwise disjoint sub-windows lying outside the index coverage.
      Arithmetic consistency of the publication with the reproduced part; the sub-windows themselves are
      not reproduced.
    * ``documented_coverage_limitation`` — the remaining shortfall agrees with an independently documented
      edge and response count, with no unexplained tool-call difference. The remainder is derived.
    * ``coverage_shortfall_unverified`` (fails) — such a shortfall without a declared limitation.
    * ``not_covered_by_preserved_index`` — no index record inside the window.
    * ``unexplained_discrepancy`` (fails) — the index covers the window, or observed exceeds published.
    """
    rows = []
    for row in read_jsonl(Path(index_path)):
        if row.error:
            raise EvalKitError(f"malformed controller index at line {row.line}: coverage cannot be assessed")
        rows.append(row.obj)
    usage = [r for r in rows if r.get("record_type") == "token_usage_record"]
    calls = [r for r in rows if r.get("activity") == "tool_call"]
    cov = sorted(r["utc"] for r in usage)
    windows = public_windows or []
    limitations = limitations or {}
    window_ids = {w["id"] for w in windows}
    documented_cut_ids = set(disjoint_cut["windows"]) if disjoint_cut else set()
    if documented_cut_ids - window_ids:
        raise EvalKitError("controller_disjoint_windows names an unknown published window")
    if not cov:
        raise EvalKitError("the controller index contains no usage records")
    results = []
    for w in windows:
        lo, hi = w["start_utc"], w["end_utc"]
        sel = [r for r in usage if lo <= r["utc"] <= hi]
        if not sel and (hi < cov[0] or lo > cov[-1]):
            results.append({"id": w["id"], "status": "not_covered_by_preserved_index", "published_responses": w["model_responses"],
                            "explanation": "the window lies wholly outside the preserved index coverage; not reconstructable from this input"})
            continue
        if not sel:  # inside or overlapping the coverage, yet nothing observed: the index contradicts the publication
            results.append({"id": w["id"], "status": "unexplained_discrepancy", "responses": 0, "published_responses": w["model_responses"],
                            "index_first_utc": cov[0], "index_last_utc": cov[-1],
                            "note": "the window overlaps the index coverage but no index record lies inside it: investigate"})
            continue
        counters = [accounting.counters(r["reported_response_usage"]) for r in sel]
        total = accounting.total(c for c in counters if c)
        ctools: dict[str, int] = {}
        for r in calls:
            if lo <= r["utc"] <= hi:
                ctools[r["tool"]] = ctools.get(r["tool"], 0) + 1
        item = {"id": w["id"], "responses": len(sel), "usage": total, "outer_calls": ctools,
                "published_responses": w["model_responses"], "published_usage": w["usage"],
                "index_first_utc": cov[0], "index_last_utc": cov[-1], "invalid_rows": sum(c is None for c in counters)}
        item["usage_match"] = not _diff(w["usage"], total) and len(sel) == w["model_responses"]
        item["outer_calls_match"] = ctools == w["outer_calls"]
        if item["usage_match"] and item["outer_calls_match"] and not item["invalid_rows"]:
            item["status"] = "match"
            results.append(item)
            continue
        published = {"responses": w["model_responses"], "usage": dict(w["usage"]), "outer_calls": dict(w["outer_calls"])}
        observed = {"responses": len(sel), "usage": total, "outer_calls": ctools}
        residual = _residual_minus(published, observed)
        item["residual_published_minus_observed"] = {**residual, "kind": "derived_residual_not_evidence"}
        gaps = []
        if lo < cov[0]:
            gaps.append("the preserved index starts after the published window start")
        if hi > cov[-1]:
            gaps.append("the preserved index ends before the published window end")
        subs = [o for o in windows if o is not w and lo <= o["start_utc"] and o["end_utc"] <= hi
                and (o["end_utc"] < cov[0] or o["start_utc"] > cov[-1])]  # inside this window, entirely outside the coverage
        subs.sort(key=lambda s: (s["start_utc"], s["end_utc"]))
        # A published native turn partition can have adjacent timestamp labels without sharing any events.
        touching = [(a, b) for a, b in zip(subs, subs[1:]) if a["end_utc"] == b["start_utc"]]
        disjoint = all(a["end_utc"] <= b["start_utc"] for a, b in zip(subs, subs[1:])) and all(
            {a["id"], b["id"]} <= documented_cut_ids for a, b in touching)
        if not disjoint:
            subs = []  # overlapping alternatives cannot be added
        sub_sum = {"responses": sum(o["model_responses"] for o in subs),
                   "usage": {k: sum(o["usage"].get(k, 0) for o in subs) for k in w["usage"]},
                   "outer_calls": _calls_sum([o["outer_calls"] for o in subs])}
        remainder = _residual_minus(residual, sub_sum)
        lims = [{"id": lid, "basis": lim["basis"], "edge": lim["edge"], "missing_responses": lim["missing_responses"]}
                for lid, lim in limitations.items() if w["id"] in lim["windows"]]
        documented = any((lo < cov[0] if lim["edge"] == "start" else hi > cov[-1])
                         and remainder["responses"] == lim["missing_responses"] and not remainder["outer_calls"]
                         for lim in lims)
        item["reconciliation"] = {"published_sub_windows_outside_coverage": [o["id"] for o in subs], "sub_windows_disjoint": disjoint,
                                  "declared_limitations": lims}
        if touching and disjoint:
            item["reconciliation"]["adjacent_cut_basis"] = disjoint_cut["basis"]
        if not gaps or item["invalid_rows"] or not _non_negative(residual) or not _non_negative(remainder):
            item["status"] = "unexplained_discrepancy"
            item["explanation"] = None
            item["note"] = "the index covers the window or observed values exceed the published ones: investigate"
        elif _is_zero(remainder):
            item["status"] = "derived_reconciliation"
            item["explanation"] = ("; ".join(gaps) + ". The residual equals exactly the published sub-windows outside the index coverage "
                                   "(publication arithmetic; those sub-windows are not reproduced).")
        elif documented:
            item["status"] = "documented_coverage_limitation"
            item["unreproduced_remainder"] = {**remainder, "kind": "derived_residual_not_evidence"}
            item["explanation"] = ("; ".join(gaps) + ". The response count agrees with the independently documented edge gap. "
                                   "The derived residual gives no independent measurement or localization of missing token usage.")
        else:
            item["status"] = "coverage_shortfall_unverified"
            item["unreproduced_remainder"] = {**remainder, "kind": "derived_residual_not_evidence"}
            item["explanation"] = ("; ".join(gaps) + ". The remaining shortfall does not agree with an independently documented "
                                   "edge, response count and tool-call coverage.")
        results.append(item)
    for lid, lim in limitations.items():  # a declaration that names an unknown window is a configuration error, not silence
        unknown = [x for x in lim["windows"] if x not in window_ids]
        if unknown:
            raise EvalKitError(f"controller coverage limitation {lid!r} names unknown window(s): {', '.join(unknown)}")
    return results


def _tally(result: dict[str, Any]) -> dict[str, Any]:
    """Category counts across every check of the replay (the pass/fail basis)."""
    t: dict[str, int] = {}
    def add(status):
        t[status] = t.get(status, 0) + 1
    for e in result["conditions"].values():
        for c in e.get("published_comparison", []) + e.get("contexts_comparison", []) + e.get("reads_comparison", []) + e.get("growth_comparison", []):
            add(c["status"])
    for c in result.get("missing_published_conditions", []):
        add("not_reproduced")
    for w in result.get("controller") or []:
        add(w["status"])
    for c in (result.get("legacy_cli") or {}).get("published_comparison", []):
        add("exact_match" if c["match"] is True else "unexplained_discrepancy" if c["match"] is False else "not_reproduced")
    for c in result.get("probe", {}).get("checks", []):
        add(c["status"])
    for n in result.get("not_reconstructable", []):
        add("not_reconstructable_mechanically")
    return t


EXACT = ("exact_match", "match")


def reproduction_breakdown(tally: dict[str, int]) -> dict[str, Any]:
    """Keep exact reproduction, derived reconciliation and evidence limitations distinguishable."""
    exact = sum(tally.get(k, 0) for k in EXACT)
    return {"reproduced_exactly": exact,
            "derived_reconciliations": tally.get("derived_reconciliation", 0),
            "documented_coverage_limitations": tally.get("documented_coverage_limitation", 0),
            "not_covered_by_preserved_index": tally.get("not_covered_by_preserved_index", 0),
            "not_reconstructable_mechanically": tally.get("not_reconstructable_mechanically", 0),
            "failing": {k: tally[k] for k in ("unexplained_discrepancy", "not_reproduced", "coverage_shortfall_unverified") if tally.get(k)},
            "complete_reproduction_of_published_targets": exact > 0 and not any(tally[k] for k in tally if k not in EXACT)}


def passed(result: dict[str, Any]) -> bool:
    """Replay success: published targets present, nothing unexplained and nothing silently missing."""
    t = result["tally"]
    return (bool(result["published_targets"]) and any(t.get(k) for k in EXACT)
            and not t.get("unexplained_discrepancy") and not t.get("not_reproduced")
            and not t.get("coverage_shortfall_unverified"))


def replay(config_path: Path, out_dir: Path) -> dict[str, Any]:
    """Run the whole replay; write structured output + readable report to ``out_dir`` (must not exist)."""
    cfg = load_config(config_path)
    out_dir = Path(out_dir).resolve()
    if out_dir.exists():
        raise EvalKitError("replay destination already exists; choose a new directory (originals and earlier replays are never overwritten)")
    input_dirs = [spec[k] for spec in cfg["trials"].values() for k in ("path", "workspace") if spec[k]]
    input_dirs += [cfg[k] for k in ("probe", "legacy_cli_root") if cfg[k]]
    input_dirs += [cfg[k].parent for k in ("controller_index", "public_metrics", "prior_campaign_summary", *OPTIONAL_PUBLISHED) if cfg[k]]
    if any(out_dir.is_relative_to(path.resolve()) for path in input_dirs):
        raise EvalKitError("replay destination must be outside all input evidence directories")
    public = json.loads(Path(cfg["public_metrics"]).read_text(encoding="utf-8")) if cfg["public_metrics"] else None
    pub_reads = json.loads(Path(cfg["file_read_summary"]).read_text(encoding="utf-8")) if cfg["file_read_summary"] else None
    pub_growth = json.loads(Path(cfg["artifact_growth"]).read_text(encoding="utf-8")) if cfg["artifact_growth"] else None
    result: dict[str, Any] = {"schema": REPLAY_SCHEMA, "generated_utc": utc_now(), "conditions": {}, "controller": None,
                              "published_targets": bool(public), "discrepancies": [], "notes": [], "not_reconstructable": []}
    metrics_by_label: dict[str, dict[str, Any]] = {}
    for alias, spec in cfg["trials"].items():
        a = analysis.analyze_trial(spec["path"], label=spec["label"], keep_final_text=False)
        growth = reads = None
        ws = spec["workspace"]
        if ws and Path(ws).is_dir():
            growth = artifacts.artifact_growth(ws)
            reads = trialreport.direct_reads(a, Path(spec["path"]), Path(ws))
        m = metrics.build_metrics(analysis.strip_for_metrics(a), growth=growth, reads=reads)
        metrics_by_label[spec["label"]] = m
        entry: dict[str, Any] = {"label": spec["label"], "problems": a["problems"], "metrics": m}
        if public and alias in (public.get("conditions") or {}):
            entry["published_comparison"] = compare_condition(public["conditions"][alias], m, a)
            ex_alias, rv_aliases = _published_aliases(public.get("contexts") or [], alias)
            entry["contexts_comparison"] = compare_contexts(public.get("contexts") or [], a, executor_alias=ex_alias, reviewer_aliases=rv_aliases)
            if pub_reads is not None:
                entry["reads_comparison"] = compare_reads(pub_reads, alias, reads)
            if pub_growth is not None:
                entry["growth_comparison"] = compare_growth(pub_growth, alias, growth)
            rows = entry["published_comparison"] + entry["contexts_comparison"] + entry.get("reads_comparison", []) + entry.get("growth_comparison", [])
            entry["match"] = all(c["status"] in ("exact_match", "not_reconstructable_mechanically") for c in rows)
            for c in rows:
                if c["status"] in ("unexplained_discrepancy", "not_reproduced"):
                    result["discrepancies"].append({"scope": alias, **c})
        elif public:
            entry["match"] = None
            entry["note"] = "no published condition of this name; nothing to compare"
        result["conditions"][alias] = entry
    if public:
        result["missing_published_conditions"] = [{"condition": c, "status": "not_reproduced"} for c in (public.get("conditions") or {})
                                                  if c not in cfg["trials"]]
        for c in result["missing_published_conditions"]:
            result["discrepancies"].append({"scope": c["condition"], "status": "not_reproduced", "note": "published condition not replayed"})
    expected_probe = cfg["probe_expected_status"]
    probe_published = any(p["alias"].startswith("probe-") for p in (public or {}).get("contexts") or [])
    if cfg["probe"]:
        a = analysis.analyze_trial(cfg["probe"], label="probe", keep_final_text=False)
        assessment = probes.assess_wake_probe(analysis.strip_for_metrics(a))
        checks = compare_contexts((public or {}).get("contexts") or [], a, executor_alias="probe-parent",
                                  reviewer_aliases=[p["alias"] for p in (public or {}).get("contexts") or [] if p["alias"] == "probe-child"]) if public else []
        if expected_probe:
            checks.append(_check("probe.capability_status", expected_probe, assessment["status"]))
        elif probe_published:
            checks.append(_not_reproduced("probe.capability_status", None, "configure the status established by the published probe"))
        result["probe"] = {"assessment": assessment, "checks": checks}
        for c in checks:
            if c["status"] != "exact_match":
                result["discrepancies"].append({"scope": "probe", **c})
    elif probe_published or expected_probe:
        result["discrepancies"].append({"scope": "probe", "status": "not_reproduced", "note": "published probe contexts exist but no probe trial is configured"})
        result.setdefault("missing_published_conditions", []).append({"condition": "probe", "status": "not_reproduced"})
    if public:
        for p in public.get("contexts") or []:
            if p.get("kind") == "controller":
                result["not_reconstructable"].append({"scope": p["alias"], "note": "controller context is not a trial; replayed only as controller windows"})
        if public.get("controller_transport"):
            result["not_reconstructable"].append({"scope": "controller_transport", "note": "callback/return classification needs tool-result bodies absent from the preserved activity index"})
    if cfg["controller_index"]:
        result["controller"] = controller_windows(cfg["controller_index"], (public or {}).get("controller_windows"),
                                                  cfg["controller_coverage_limitations"], cfg["controller_disjoint_windows"])
        for w in result["controller"]:
            if w["status"] in ("unexplained_discrepancy", "coverage_shortfall_unverified"):
                result["discrepancies"].append({"scope": f"controller:{w['id']}", "status": w["status"],
                                                **{k: w[k] for k in ("residual_published_minus_observed", "note", "explanation") if k in w}})
    elif public and public.get("controller_windows"):
        result["discrepancies"].append({"scope": "controller", "status": "not_reproduced", "note": "published controller windows exist but no controller index is configured"})
        result.setdefault("missing_published_conditions", []).append({"condition": "controller-windows", "status": "not_reproduced"})
    if cfg["legacy_cli_root"]:
        root = Path(cfg["legacy_cli_root"])
        rows = [cli_trace.analyze_cli_trace(d) for d in sorted(root.iterdir()) if d.is_dir() and (d / "output" / "trace.jsonl").is_file()]
        legacy = {"trials": len(rows), "analyses": rows}
        if cfg["prior_campaign_summary"]:
            published = json.loads(Path(cfg["prior_campaign_summary"]).read_text(encoding="utf-8"))
            cmp = cli_trace.compare_with_published(rows, published)
            replayed = {r["trial"] for r in rows}
            cmp += [{"trial": p["trial"], "match": False, "note": "published trial not found in the replayed evidence"}
                    for p in published if p["trial"] not in replayed]
            legacy["published_comparison"] = cmp
            for c in cmp:
                if c["match"] is not True:
                    result["discrepancies"].append({"scope": f"legacy-cli:{c['trial']}", "match": c["match"], "status": "unexplained_discrepancy"
                                                    if c["match"] is False else "not_reproduced", **{k: c[k] for k in ("checks", "note") if k in c}})
        result["legacy_cli"] = legacy
    elif cfg["prior_campaign_summary"]:
        result["discrepancies"].append({"scope": "legacy-cli", "status": "not_reproduced", "note": "prior campaign summary has no configured traces"})
        result.setdefault("missing_published_conditions", []).append({"condition": "legacy-cli", "status": "not_reproduced"})
    result["tally"] = _tally(result)
    result["passed"] = passed(result)
    result["reproduction"] = reproduction_breakdown(result["tally"])
    result["notes"] += ["Replay is read-only on preserved evidence; outputs are derived and private.",
                        "A match reproduces definitions on preserved records; it does not authenticate the historical telemetry.",
                        "Pass requires published targets, no unexplained discrepancy, no unreproduced published measure and no "
                        "undocumented coverage shortfall. It is not a claim of complete reproduction: see `reproduction`.",
                        "Residuals (published minus reproduced) are derived values, never evidence of the content of missing records."]
    out_dir.mkdir(parents=True, mode=0o700)
    write_json(out_dir / "replay.json", result, private=True)
    for label, m in metrics_by_label.items():
        write_private_text(out_dir / f"{label}.report.md", metrics.render_report(m))
    write_private_text(out_dir / "summary.md", summarize(result))
    return result


def summarize(result: dict[str, Any]) -> str:
    L = ["# Replay summary", ""]
    for alias, e in result["conditions"].items():
        pc = e.get("published_comparison", [])
        n = sum(1 for c in pc if c["status"] != "not_reconstructable_mechanically")
        ok = sum(1 for c in pc if c["status"] == "exact_match")
        ctx = e.get("contexts_comparison", [])
        extra = ""
        if "reads_comparison" in e:
            extra += f"; reads {sum(c['match'] for c in e['reads_comparison'])}/{len(e['reads_comparison'])}"
        if "growth_comparison" in e:
            extra += f"; artifact growth {'match' if all(c['match'] for c in e['growth_comparison']) else 'differs'}"
        L.append(f"- {alias}: {ok}/{n} published mechanical measures match; contexts {sum(c['match'] for c in ctx)}/{len(ctx)} match{extra}; "
                 f"not mechanical: {[c['check'] for c in pc if c['status'] == 'not_reconstructable_mechanically']}; problems: {e['problems'] or 'none'}")
    for c in result.get("missing_published_conditions", []):
        L.append(f"- {c['condition']}: NOT REPRODUCED (published, not replayed)")
    if "probe" in result:
        pr = result["probe"]
        L.append(f"- probe: assessment {pr['assessment']['status']}; contexts {sum(c['match'] for c in pr['checks'])}/{len(pr['checks'])} match")
    for w in result.get("controller") or []:
        extra = ""
        rec = w.get("reconciliation") or {}
        if rec.get("published_sub_windows_outside_coverage"):
            extra += f"; residual includes published sub-windows {rec['published_sub_windows_outside_coverage']}"
        if rec.get("declared_limitations"):
            extra += f"; limitation: {', '.join(l['id'] for l in rec['declared_limitations'])}"
        if "unreproduced_remainder" in w:
            extra += f"; unreproduced remainder {w['unreproduced_remainder']['responses']} response(s) (derived residual, not evidence)"
        L.append(f"- controller {w['id']}: {w['status']}{extra}")
    lc = result.get("legacy_cli")
    if lc:
        cmp = lc.get("published_comparison", [])
        L.append(f"- legacy CLI traces: {lc['trials']} analyzed; {sum(c['match'] is True for c in cmp)}/{len(cmp)} match the published summary")
    for n in result.get("not_reconstructable", []):
        L.append(f"- not reconstructable: {n['scope']} — {n['note']}")
    L.append(f"- tally: {json.dumps(result.get('tally', {}), sort_keys=True)}")
    rb = result.get("reproduction") or reproduction_breakdown(result.get("tally", {}))
    L.append(f"- reproduced exactly: {rb['reproduced_exactly']}; derived reconciliations: {rb['derived_reconciliations']}; "
             f"documented coverage limitations: {rb['documented_coverage_limitations']}; not covered by the preserved index: "
             f"{rb['not_covered_by_preserved_index']}; not mechanically reconstructable: {rb['not_reconstructable_mechanically']}; "
             f"complete reproduction of published targets: {'yes' if rb['complete_reproduction_of_published_targets'] else 'no'}")
    L.append(f"- unexplained or unreproduced: {len(result['discrepancies'])}; **{'PASSED' if result.get('passed') else 'NOT PASSED'}** "
             "(passed = nothing unexplained, unreproduced or an undocumented coverage shortfall; not a claim of complete reproduction)")
    return "\n".join(L) + "\n"
