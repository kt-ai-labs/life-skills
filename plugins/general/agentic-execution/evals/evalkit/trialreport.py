"""One reusable route from a captured (or preserved) trial to complete structured metrics (KR02, KR04, KR13).

``assemble`` wires every available deterministic analysis into the metrics: native/protocol analysis,
direct-read census and artifact growth (when the final workspace is available), independent mechanical
outcome verification against the controller-held original source, the provenance-linked decision log,
the collector's run record (how the run ended), deterministic controller transport/decision activity,
capability-probe assessment and legacy CLI traces. Anything missing is reported as unavailable, never
guessed. Semantic assessments (verdicts, information value, lifecycle phases) are not produced here.
"""
from __future__ import annotations

import importlib.util
import json
from collections import Counter
from pathlib import Path
from typing import Any

from . import analysis, artifacts, cli_trace, decisions, metrics, probes, verify
from .util import EvalKitError, read_json, read_jsonl, sha256_file, source_path, write_private_text

EVALS_DIR = Path(__file__).resolve().parent.parent


def direct_reads(result: dict[str, Any], trial: Path, workspace: Path) -> dict[str, Any] | None:
    """Conservative direct-read summaries per role (executor / reviewer), as in the published research."""
    out: dict[str, Any] = {}
    for role in ("executor", "reviewer"):
        rows: list[dict[str, Any]] = []
        ctxs = [c for c in result["contexts"] if c.get("role") == role]
        for c in ctxs:
            session = source_path(trial, c["alias"])
            if session is None:
                raise EvalKitError("analyzed native session is unavailable for direct reads")
            rows += artifacts.direct_reads(session, workspace, context=c["alias"], role=role)
        if ctxs:
            out[role] = artifacts.read_summary(rows)
    return out or None


def workspace_measurements(trial: Path, workspace: Path | None, result: dict[str, Any]) -> tuple:
    """Derive measures from the prepared workspace or an explicitly selected historical workspace."""
    trial = Path(trial).absolute()
    if workspace is None:
        ws = source_path(trial, "workspace", directory=True)
    else:
        ws = Path(workspace).absolute()
        if ws != trial and ws.is_relative_to(trial):
            ws = source_path(trial, ws.relative_to(trial).as_posix(), directory=True)
        elif ws.is_symlink():
            raise EvalKitError("linked workspace root is not supported")
    if ws is None or not ws.is_dir():
        return None, None
    reads = direct_reads(result, trial, ws) if result["contexts"] else None
    try:  # independent of the direct reads: a growth failure does not discard them
        git_dir = source_path(ws, ".git", directory=True)
        growth = artifacts.artifact_growth(ws) if git_dir is not None else None
    except (EvalKitError, OSError) as exc:
        result["problems"].append(f"artifact growth unavailable: {exc}")
        growth = None
    return growth, reads


def controller_activity(session_dir: Path | None) -> dict[str, Any] | None:
    """Deterministic controller-side activity of a live session: waits, wake-up reasons, commands, decisions.

    Controller *inference* is not observable here; it needs the controller's own trace.
    """
    if session_dir is None or not session_dir.is_dir():
        return None
    out: dict[str, Any] = {"note": "Transport/decision activity recorded by the infrastructure; controller inference not observable here."}
    audit = source_path(session_dir, "supervision-audit.jsonl")
    if audit is not None:
        rows = [r.obj for r in read_jsonl(audit) if not r.error]
        out["supervisor_waits"] = sum(r.get("op") == "wait_start" for r in rows)
        out["supervisor_returns_by_reason"] = dict(Counter(r.get("reason") for r in rows if r.get("op") == "wait_return"))
        out["held_root_terminals"] = sum(r.get("op") == "root_terminal_held" for r in rows)
    acks = source_path(session_dir, "control-acks.jsonl")
    if acks is not None:
        rows = [r.obj for r in read_jsonl(acks) if not r.error]
        out["commands_by_action_and_status"] = dict(Counter(f"{r.get('action')}:{r.get('status')}" for r in rows))
    log = source_path(session_dir, "decisions.jsonl")
    if log is not None:
        out["decisions"] = decisions.summary(log)
    return out


def _legacy_grade(trial: Path, controller_prepared: Path) -> dict[str, Any] | None:
    spec = importlib.util.spec_from_file_location("ae_legacy_grade", EVALS_DIR / "grade.py")
    if spec is None or spec.loader is None:
        return None
    import sys
    sys.path.insert(0, str(EVALS_DIR))  # grade.py imports the legacy run module
    try:
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod.assess(trial, controller_prepared)
    finally:
        sys.path.remove(str(EVALS_DIR))


def capture_integrity(trial: Path, run_record: dict[str, Any]) -> dict[str, Any]:
    """Compare the capture files with the sizes and hashes the collector recorded when it ended."""
    shutdown = run_record.get("shutdown") or {}
    protocols = {"input": "protocol-input.jsonl", "output": "protocol-output.jsonl"}
    expected = {name: shutdown[key] for key, name in protocols.items() if isinstance(shutdown.get(key), dict)}
    native = run_record.get("native_sessions") or {}
    expected.update({rel: rec for rel, rec in native.items() if rel.startswith("client-home/sessions/") and rel.endswith(".jsonl")})
    if not expected:
        return {"status": "not_recorded", "checked": 0, "changed": []}
    changed = set(native.keys() - expected.keys())
    actual = set()
    for name in protocols.values():
        try:
            if source_path(trial, name) is not None:
                actual.add(name)
        except EvalKitError:
            changed.add(name)
    try:
        actual.update(path.relative_to(trial).as_posix() for path in analysis.native_session_paths(trial))
    except EvalKitError:
        changed.add("client-home/sessions")
    changed.update(actual - expected.keys())
    for rel, rec in sorted(expected.items()):
        try:
            f = source_path(trial, rel)
        except EvalKitError:
            f = None
        size = rec.get("size", rec.get("bytes"))
        if f is None or f.stat().st_size != size or sha256_file(f) != rec.get("sha256"):
            changed.add(rel)
    complete = all(name in expected for name in protocols.values()) and not run_record.get("native_sessions_error")
    return {"status": "changed" if changed else ("verified" if complete else "incomplete"),
            "checked": len(expected), "changed": sorted(changed)}


def assemble(trial: Path, *, label: str | None = None, workspace: Path | None = None, decision_log: Path | None = None,
             controller_dir: Path | None = None, keep_final_text: bool = False) -> tuple[dict[str, Any], dict[str, Any]]:
    """Return (analysis, metrics) for one trial directory in the common layout."""
    trial = Path(trial)
    res = analysis.analyze_trial(trial, label=label, keep_final_text=keep_final_text)
    clean = analysis.strip_for_metrics(res)
    # Identity comes from the controller-held copy (the trial copy is agent-visible); a difference is reported.
    exp = trial.parent.parent
    ctl_prepared = source_path(exp, f"controller/{trial.name}.prepared.json")
    agent_path = source_path(trial, "prepared.json")
    agent_prepared = read_json(agent_path) if agent_path is not None else None
    prepared = read_json(ctl_prepared) if ctl_prepared is not None else agent_prepared
    if ctl_prepared is not None and agent_prepared is not None and agent_prepared != prepared:
        res["problems"].append("the trial's prepared.json differs from the controller-held copy; identity taken from the controller copy")
    growth = reads = None
    try:
        growth, reads = workspace_measurements(trial, workspace, res)
    except (EvalKitError, OSError) as exc:
        res["problems"].append(f"workspace measurements unavailable: {type(exc).__name__}")
    verification = None
    if prepared:
        try:
            source_path(trial, "workspace", directory=True)
            if ctl_prepared is None:
                raise EvalKitError("independent controller preparation evidence is missing")
            verification = verify.verify_trial(trial, controller_prepared=ctl_prepared)
        except (EvalKitError, OSError, ValueError, KeyError) as exc:
            verification = {"status": "ungraded", "problems": [f"verification unavailable: {exc}"], "semantic_assessment": "not_performed"}
    sdir = (source_path(Path(controller_dir).parent, Path(controller_dir).name, directory=True) if controller_dir else
            source_path(exp, f"controller/sessions/{trial.name}", directory=True))
    if decision_log:
        log = source_path(Path(decision_log).parent, Path(decision_log).name)
    else:
        log = source_path(sdir, "decisions.jsonl") if sdir is not None else None
    dec = decisions.summary(log) if log is not None else None
    run = None
    run_path = source_path(trial, "run-record.json")
    exit_path = source_path(trial, "collector-exit.json")
    if run_path is not None or exit_path is not None:
        rr = read_json(run_path) if run_path is not None else {}
        ce = read_json(exit_path) if exit_path is not None else {}
        run = {"status": rr.get("status") or ce.get("status"), "termination": ce.get("termination"),
               "capture_drain_complete": ce.get("capture_drain_complete"), "unresolved_at_shutdown": ce.get("unresolved_at_shutdown"),
               "commands": rr.get("commands"), "credential_residue": rr.get("credential_residue"), "error": rr.get("error"),
               "shutdown_issues": rr.get("shutdown_issues", ce.get("shutdown_issues", [])),
               "capture_integrity": capture_integrity(trial, rr)}
        if run["capture_integrity"]["status"] == "changed":
            res["problems"].append("capture files changed or were absent from the collector inventory: "
                                   + ", ".join(run["capture_integrity"]["changed"]))
        elif run["capture_integrity"]["status"] == "incomplete":
            res["problems"].append("collector capture inventory is incomplete")
    probe = None
    if (prepared or {}).get("profile") == "capability-probe":
        # judged with every problem found so far, including capture integrity found while assembling
        probe = probes.assess_wake_probe({**clean, "problems": list(res["problems"])})
    cli = None
    if source_path(trial, "output/trace.jsonl") is not None:
        cli = {"trace": cli_trace.analyze_cli_trace(trial)}
        if ctl_prepared is not None:
            try:
                cli["legacy_grade"] = _legacy_grade(trial, ctl_prepared)
            except Exception as exc:  # legacy grader failure is reported, never hidden
                cli["legacy_grade"] = {"status": "ungraded", "reason": f"{type(exc).__name__}: {exc}"}
    clean["problems"] = list(res["problems"])  # include problems found while assembling
    m = metrics.build_metrics(clean, prepared=prepared, verification=verification, decisions=dec, reads=reads, growth=growth,
                              run=run, controller_activity=controller_activity(sdir), probe=probe, cli=cli)
    return res, m


def write_outputs(m: dict[str, Any], out: Path) -> None:
    out.mkdir(parents=True, exist_ok=False, mode=0o700)
    from .util import write_json
    write_json(out / "metrics.json", m, private=True)
    write_private_text(out / "report.md", metrics.render_report(m))


def published_metrics(path: Path, condition: str) -> dict[str, Any]:
    """A historical condition from published research metrics, wrapped for ``aeval compare`` (no rerun)."""
    public = json.loads(Path(path).read_text(encoding="utf-8"))
    if condition not in (public.get("conditions") or {}):
        raise EvalKitError(f"published metrics have no condition {condition!r}; available: {sorted(public.get('conditions') or {})}")
    c = public["conditions"][condition]
    return {"headline": metrics.public_condition_headline(public, condition),
            "conditions": {"source": "published historical research measurement (original definitions)",
                           "executor_profile": c.get("executor_profile"), "reviewer_profile": c.get("reviewer_profile")}}
