#!/usr/bin/env python3
"""aeval — behavioral evaluation infrastructure for Agentic Execution (offline by default).

``run`` starts a live client session and needs explicit live authorization and an isolation attestation;
``deliver``/``answer``/``interrupt``/``stop`` act only on a session that ``run`` keeps open (steering a live
session causes inference there). Every other command is offline. The offline test suite drives these
commands only against a deterministic fake App Server. See INFRASTRUCTURE.md.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from evalkit import (analysis, config as cfgmod, decisions, evidence, live, metrics, prepare, replay,  # noqa: E402
                     probes, scenarios, snapshot, supervisor, trialreport, verify)
from evalkit.util import EvalKitError, read_json  # noqa: E402


def emit(value) -> None:
    print(json.dumps(value, indent=2, ensure_ascii=False, default=str))


def _source_args(p: argparse.ArgumentParser) -> None:
    p.add_argument("--repo", required=True, help="Git repository containing the Skill")
    p.add_argument("--ref", help="Committed source (branch, tag or commit). Omit for the uncommitted working tree.")
    p.add_argument("--skill-path", default=snapshot.DEFAULT_SKILL_PATH)


def _source(a) -> dict:
    return {"type": "git" if a.ref else "worktree", "repo": a.repo, **({"ref": a.ref} if a.ref else {}), "skill_path": a.skill_path}


def cmd_snapshot(a) -> int:
    if a.action == "capture":
        m = snapshot.capture(_source(a))["manifest"]
        emit({k: m[k] for k in ("fingerprint", "file_count", "source")})
    elif a.action == "freeze":
        emit(snapshot.freeze(_source(a), Path(a.store)))
    elif a.action == "compare":
        emit(snapshot.compare(read_json(Path(a.a)), read_json(Path(a.b))))
    return 0


def cmd_preflight(a) -> int:
    config = cfgmod.load(Path(a.config))
    r = prepare.preflight(config, check_client=a.check_client)
    emit(r)
    return 0 if r["ok"] else 1


def cmd_prepare(a) -> int:
    config = cfgmod.load(Path(a.config))
    m = prepare.prepare_experiment(config, check_client=a.check_client)
    emit({"experiment": m["experiment"], "conditions": m["conditions"], "snapshot_comparisons": {k: {x: len(v[x]) for x in ("added", "removed", "changed") if x in v}
                                                                                       for k, v in m["snapshot_comparisons"].items()}})
    return 0


def cmd_verify_prepared(a) -> int:
    r = prepare.verify_prepared(Path(a.experiment))
    emit(r)
    return 0 if r["ok"] else 1


EXIT_OK, EXIT_FAIL, EXIT_USAGE, EXIT_UNGRADED = 0, 1, 2, 3  # 3: no verdict (ungraded / inconclusive / not applicable)


def cmd_run(a) -> int:
    """Foreground persistent collector for one prepared trial; ends only on stop, signal, client exit or error."""
    auth = {"execute_live": a.execute_live, "isolation_attested": bool(a.isolation_attestation),
            "isolation_attestation": a.isolation_attestation, "authorized_by": a.authorized_by, "trial": a.condition}
    try:
        rec = live.run_trial(Path(a.trial), authorization=auth, credentials_source=Path(a.credentials_source) if a.credentials_source else None,
                             shutdown_grace_s=a.shutdown_grace, request_timeout_s=a.request_timeout, poll_s=a.poll,
                             install_signal_handlers=True)
    except Exception as exc:
        if getattr(exc, "run_record", None) is None:
            raise  # refused before the collector started: a usage/authorization error
        rec = exc.run_record  # the collector failed after starting: a run failure, recorded in run-record.json
        print(f"error: {exc}", file=sys.stderr)
    emit({k: rec.get(k) for k in ("status", "stop_reason", "commands", "credentials_removed", "credential_residue",
                                 "shutdown", "shutdown_issues", "error")})
    return EXIT_OK if rec["status"] == "stopped_by_request" and rec.get("shutdown_issues") == [] else EXIT_FAIL


def _prov(a) -> dict:
    prov = json.loads(a.provenance) if a.provenance else {}
    if a.origin:
        prov["origin"] = a.origin
    return prov


def _submit(a, action: str, **fields) -> int:
    cid = live.submit(Path(a.trial), action, **fields)
    ack = live.wait_ack(Path(a.trial), cid, timeout=a.ack_timeout)
    if ack is None:
        emit({"command_id": cid, "status": "no_acknowledgement", "note": "the command stays queued; do not resubmit blindly"})
        return EXIT_UNGRADED
    emit(ack)
    if ack.get("status") == "outcome_unknown":
        return EXIT_UNGRADED  # inconclusive: the action may have taken effect
    return EXIT_OK if ack.get("status") in ("sent", "accepted") else EXIT_FAIL


def _decision_fields(a) -> dict:
    f = {"source": a.source, "provenance": _prov(a)}
    if a.refs:
        f["refs"] = json.loads(a.refs)
    if a.reviewed_state:
        f["reviewed_state"] = json.loads(a.reviewed_state)
    return f


def cmd_deliver(a) -> int:
    text = Path(a.text_file).read_text(encoding="utf-8") if a.text_file else a.text
    return _submit(a, "message", text=text, kind=a.kind, allow_while_root_turn_active=a.allow_while_root_turn_active, **_decision_fields(a))


def cmd_answer(a) -> int:
    return _submit(a, "answer", request_id=a.request_id, result=json.loads(a.result), kind=a.kind, **_decision_fields(a))


def cmd_interrupt(a) -> int:
    return _submit(a, "interrupt", reason=a.reason, **({"turn_id": a.turn_id} if a.turn_id else {}), **_decision_fields(a))


def cmd_stop(a) -> int:
    if a.source is None:
        if a.origin or a.provenance or a.refs or a.reviewed_state:
            print("stop: --origin/--provenance/--refs/--reviewed-state need --source", file=sys.stderr)
            return EXIT_USAGE
        return _submit(a, "stop", reason=a.reason)  # operator end of observation: acknowledged, no decision record
    return _submit(a, "stop", reason=a.reason, **_decision_fields(a))  # a decision-recorded intervention


def cmd_supervise(a) -> int:
    if a.trial:
        r = live.supervise_trial(Path(a.trial), deadline_s=a.deadline, poll_s=a.poll, child_completion_material=a.child_material,
                                 hold_while_children_pending=a.hold_while_children_pending, hold_release_s=a.hold_release)
    else:
        if not (a.capture and a.state):
            print("supervise needs --trial, or a capture with --state", file=sys.stderr)
            return EXIT_USAGE
        r = supervisor.wait_for_material(Path(a.capture), Path(a.state), root_thread=a.root_thread,
                                         deadline_s=600 if a.deadline is None else a.deadline, poll_s=a.poll,
                                         child_completion_material=a.child_material, hold_while_children_pending=a.hold_while_children_pending,
                                         hold_release_s=a.hold_release, ended_marker=Path(a.ended_marker) if a.ended_marker else None,
                                         audit_path=Path(a.audit) if a.audit else None)
    emit(r)
    return EXIT_OK  # a deadline is a supervisory result, reported in the output; it never touches the session


def cmd_analyze(a) -> int:
    res, m = trialreport.assemble(Path(a.trial), label=a.label, workspace=Path(a.workspace) if a.workspace else None,
                                  decision_log=Path(a.decision_log) if a.decision_log else None, keep_final_text=a.preserve_responses)
    out = Path(a.out)
    trialreport.write_outputs(m, out)
    if a.preserve_responses and res.get("review_invocations"):
        evidence.preserve_responses(res["review_invocations"], out / "responses", source_label=a.label or Path(a.trial).name)
    st = m.get("status") or {}
    print(f"wrote {out}/metrics.json and report.md; run: {st.get('run')}; mechanical outcome: {st.get('mechanical_outcome')}")
    return EXIT_OK


def cmd_verify_outcome(a) -> int:
    if a.scenario:
        r = verify.verify_scenario_expected(a.scenario)
        emit(r)
        return EXIT_OK if r.get("equal") else EXIT_FAIL
    if a.trial:
        r = verify.verify_trial(Path(a.trial), source=Path(a.source) if a.source else None)
    else:
        r = verify.verify_workspace(a.verifier, Path(a.workspace), source=Path(a.source) if a.source else None)
    emit(r)
    return {"mechanical_match": EXIT_OK, "mechanical_mismatch": EXIT_FAIL}.get(r.get("status"), EXIT_UNGRADED)


def cmd_assess_probe(a) -> int:
    r = probes.assess_wake_probe(analysis.strip_for_metrics(analysis.analyze_trial(Path(a.trial), keep_final_text=False)))
    emit(r)
    return {"capability_observed": EXIT_OK, "capability_not_observed": EXIT_FAIL}.get(r["status"], EXIT_UNGRADED)


def cmd_report(a) -> int:
    m = read_json(Path(a.metrics))
    print(metrics.render_report(m))
    return EXIT_OK


def _load_side(spec: str) -> dict:
    """A metrics.json path, or ``<published metrics.json>#<Condition>`` for a historical published condition."""
    if "#" in spec:
        path, cond = spec.rsplit("#", 1)
        return trialreport.published_metrics(Path(path), cond)
    return read_json(Path(spec))


def cmd_compare(a) -> int:
    ma, mb = _load_side(a.a), _load_side(a.b)
    ha = ma["headline"] if "headline" in ma and "schema" not in ma else metrics.headline(ma)
    hb = mb["headline"] if "headline" in mb and "schema" not in mb else metrics.headline(mb)

    def cond(m):
        if "schema" not in m:
            return m.get("conditions") or {}
        c = {k: v for k, v in (m.get("identity") or {}).items() if v is not None}  # includes observed versions/settings
        if m.get("status"):
            c["status"] = {k: v for k, v in m["status"].items() if k != "note"}
        return c
    cmp = metrics.compare_headlines(ha, hb, conditions_a=cond(ma), conditions_b=cond(mb), label_a=a.label_a, label_b=a.label_b)
    if a.json:
        emit(cmp)
    else:
        print(metrics.render_comparison(cmp))
    return EXIT_OK


def cmd_replay(a) -> int:
    r = replay.replay(Path(a.config), Path(a.out))
    print(replay.summarize(r))
    return EXIT_OK if r["passed"] else EXIT_FAIL


def cmd_decision(a) -> int:
    log = Path(a.log)
    if a.action == "add":
        rec = decisions.append(log, kind=a.kind, source=a.source, text=a.text, provenance=_prov(a), subject=a.subject,
                               reviewed_state=json.loads(a.reviewed_state) if a.reviewed_state else None, replaces=a.replaces,
                               refs=json.loads(a.refs) if a.refs else None)
        emit(rec)
    else:
        emit(decisions.summary(log))
    return EXIT_OK


def cmd_evidence(a) -> int:
    if a.action == "archive":
        emit(evidence.archive(Path(a.source), Path(a.dest), include=a.include, label=a.label))
    elif a.action == "verify":
        r = evidence.verify_archive(Path(a.dest))
        emit(r)
        return 0 if r["ok"] else 1
    elif a.action == "residue":
        residue = evidence.credential_residue(Path(a.source))
        emit(residue)
        return 1 if residue else 0
    return 0


def cmd_scenarios(a) -> int:
    emit({k: {"profile": v.profile, "verifier": v.verifier} for k, v in scenarios.registry().items()})
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="aeval", description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("snapshot", help="Skill snapshot capture/freeze/compare")
    s.add_argument("action", choices=["capture", "freeze", "compare"])
    s.add_argument("--repo"); s.add_argument("--ref"); s.add_argument("--skill-path", default=snapshot.DEFAULT_SKILL_PATH)
    s.add_argument("--store"); s.add_argument("a", nargs="?"); s.add_argument("b", nargs="?")
    s.set_defaults(fn=cmd_snapshot)
    s = sub.add_parser("preflight"); s.add_argument("config"); s.add_argument("--check-client", action="store_true"); s.set_defaults(fn=cmd_preflight)
    s = sub.add_parser("prepare"); s.add_argument("config"); s.add_argument("--check-client", action="store_true"); s.set_defaults(fn=cmd_prepare)
    s = sub.add_parser("verify-prepared"); s.add_argument("experiment"); s.set_defaults(fn=cmd_verify_prepared)
    s = sub.add_parser("run", help="LIVE: foreground persistent collector for one prepared trial (needs explicit authorization)")
    s.add_argument("trial"); s.add_argument("--condition", required=True)
    s.add_argument("--execute-live", action="store_true")
    s.add_argument("--isolation-attestation", help="controller-owned canary record for this condition (see INFRASTRUCTURE.md)")
    s.add_argument("--authorized-by", help="who authorized this live run"); s.add_argument("--credentials-source")
    s.add_argument("--shutdown-grace", type=float, default=30.0, help="seconds between end-of-input, terminate and kill at shutdown")
    s.add_argument("--request-timeout", type=float, default=120.0, help="per-request response timeout (never retried)")
    s.add_argument("--poll", type=float, default=0.5, help="control-channel poll interval in seconds")
    s.set_defaults(fn=cmd_run)

    def control(name, fn, help_):
        c = sub.add_parser(name, help=help_)
        c.add_argument("trial"); c.add_argument("--ack-timeout", type=float, default=120)
        # stop takes an optional source: with one, the stop is a decision-recorded intervention
        c.add_argument("--source", required=name != "stop", choices=live.MESSAGE_SOURCES)
        c.add_argument("--origin", help="where the statement is preserved (provenance.origin)")
        c.add_argument("--provenance", help="JSON object; merged with --origin")
        c.add_argument("--refs", help='JSON object, e.g. {"delegation_seq": 1} for delegated_controller')
        c.add_argument("--reviewed-state", help="JSON object naming the exact reviewed state")
        c.set_defaults(fn=fn)
        return c
    c = control("deliver", cmd_deliver, "deliver a message as a new root turn (decision record first)")
    g = c.add_mutually_exclusive_group(required=True); g.add_argument("--text"); g.add_argument("--text-file")
    c.add_argument("--kind", default="response", choices=live.MESSAGE_KINDS)
    c.add_argument("--allow-while-root-turn-active", action="store_true")
    c = control("answer", cmd_answer, "answer one pending server request (decision record first)")
    c.add_argument("--request-id", required=True); c.add_argument("--result", required=True, help="JSON result object")
    c.add_argument("--kind", default="response", choices=live.MESSAGE_KINDS)
    c = control("interrupt", cmd_interrupt, "interrupt the active (or named) root turn (decision record first)")
    c.add_argument("--reason", required=True); c.add_argument("--turn-id")
    c = control("stop", cmd_stop, "ask the collector to shut the session down")
    c.add_argument("--reason", default="controller stop")
    s = sub.add_parser("supervise", help="wait passively for the next material event (supervisory deadline only)")
    s.add_argument("capture", nargs="?"); s.add_argument("--trial", help="trial directory of a live session (preferred)")
    s.add_argument("--state"); s.add_argument("--root-thread")
    s.add_argument("--deadline", type=float, help="override the prepared supervisory deadline (default 600 seconds)")
    s.add_argument("--poll", type=float, default=2)
    s.add_argument("--child-material", action="store_true"); s.add_argument("--hold-while-children-pending", action="store_true")
    s.add_argument("--hold-release", type=float, default=None, metavar="SECONDS",
                   help="return held root terminals once no child is pending and the capture has been quiet this long")
    s.add_argument("--ended-marker"); s.add_argument("--audit")
    s.set_defaults(fn=cmd_supervise)
    s = sub.add_parser("analyze", help="complete metrics + report for one captured trial")
    s.add_argument("trial"); s.add_argument("--out", required=True); s.add_argument("--label"); s.add_argument("--workspace")
    s.add_argument("--decision-log"); s.add_argument("--preserve-responses", action="store_true"); s.set_defaults(fn=cmd_analyze)
    s = sub.add_parser("verify-outcome", help="mechanical outcome verification (never executes agent programs); exit 3 = no verdict")
    s.add_argument("--trial", help="prepared/executed trial: verifies against the controller-held original source")
    s.add_argument("--workspace"); s.add_argument("--verifier", choices=sorted(verify.VERIFIERS)); s.add_argument("--source")
    s.add_argument("--scenario")
    s.set_defaults(fn=cmd_verify_outcome)
    s = sub.add_parser("assess-probe", help="mechanical wake-capability assessment; exit 3 = inconclusive")
    s.add_argument("trial"); s.set_defaults(fn=cmd_assess_probe)
    s = sub.add_parser("report"); s.add_argument("metrics"); s.set_defaults(fn=cmd_report)
    s = sub.add_parser("compare", help="compare two metrics.json (or <published metrics.json>#<Condition>)")
    s.add_argument("a"); s.add_argument("b")
    s.add_argument("--label-a", default="A"); s.add_argument("--label-b", default="B"); s.add_argument("--json", action="store_true"); s.set_defaults(fn=cmd_compare)
    s = sub.add_parser("replay", help="replay preserved evidence offline; writes to a NEW directory; exit 1 unless passed")
    s.add_argument("config"); s.add_argument("--out", required=True); s.set_defaults(fn=cmd_replay)
    s = sub.add_parser("decision")
    s.add_argument("action", choices=["add", "summary"]); s.add_argument("log")
    s.add_argument("--kind", choices=decisions.KINDS); s.add_argument("--source", choices=decisions.SOURCES)
    s.add_argument("--text"); s.add_argument("--subject"); s.add_argument("--provenance"); s.add_argument("--origin")
    s.add_argument("--reviewed-state"); s.add_argument("--refs")
    s.add_argument("--replaces", type=int); s.set_defaults(fn=cmd_decision)
    s = sub.add_parser("evidence")
    s.add_argument("action", choices=["archive", "verify", "residue"]); s.add_argument("--source"); s.add_argument("--dest")
    s.add_argument("--include", nargs="*", default=[]); s.add_argument("--label", default="archive"); s.set_defaults(fn=cmd_evidence)
    s = sub.add_parser("scenarios"); s.set_defaults(fn=cmd_scenarios)
    return p


def main(argv=None) -> int:
    a = build_parser().parse_args(argv)
    if a.cmd == "verify-outcome" and not (a.scenario or a.trial or (a.workspace and a.verifier)):
        print("verify-outcome needs --trial, --scenario, or --workspace with --verifier", file=sys.stderr)
        return EXIT_USAGE
    try:
        return a.fn(a)
    except EvalKitError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return EXIT_USAGE
    except (OSError, ValueError) as exc:  # unreadable or malformed input: a usage error, never "fail"/"mismatch"
        print(f"error: cannot read input: {type(exc).__name__}: {exc}", file=sys.stderr)
        return EXIT_USAGE


if __name__ == "__main__":
    sys.exit(main())
