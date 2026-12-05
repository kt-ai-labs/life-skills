"""Gated persistent live collector for ONE prepared trial over the Codex App Server route (KR08 — live part unverified).

Model of operation (the historical persistent-collector design, made reusable):

* ``run_trial`` is a long-running *collector*. It verifies the prepared bundle for this condition only
  (other, already executed conditions stay valid), places credentials only when configured, starts the
  client, records every protocol message, starts the prepared initial turn and then **keeps the session
  open** across any number of turns. It never ends on a turn completion: only an explicit ``stop``
  command, a signal (treated as a stop request), the client ending on its own, or a collector error end it.
* A *controller* (human operator or a model-driven controller) acts through a small file-based control
  channel in the controller-owned session directory: ``deliver`` (a new root turn carrying a human,
  delegated human-role or controller message), ``answer`` (a server request), ``interrupt`` (one root
  turn) and ``stop``. Every action except ``stop`` first appends a provenance-linked decision record and is
  then acknowledged with its actual protocol outcome. The collector never retries, never answers, never
  interrupts and never continues by itself.
* Waiting is done below model reasoning by ``evalkit.supervisor`` on the protocol capture (see
  ``supervise_trial``); a supervisory deadline never touches the session.
* On every exit path the session is shut down deliberately (end of input, then terminate, then kill —
  the method used is recorded), everything the client still emits is drained into the capture, credentials
  are removed and their absence verified, and ``collector-exit.json`` (end marker for the supervisor) and
  ``run-record.json`` are written.

Nothing in the offline suite launches a real client: tests use fake transports and a fake client process.
"""
from __future__ import annotations

import json
import os
import shutil
import signal
import subprocess
import tempfile
import threading
import time
from pathlib import Path
from typing import Any, Callable

from . import decisions, evidence, prepare, supervisor
from .adapters import codex_appserver as cas
from .util import EvalKitError, SHA256_RE, file_lock, make_private_dir, read_json, read_jsonl, sha256_file, sha256_text, utc_now, write_json

RUN_SCHEMA = "ae-eval-run-record/2"
COMMAND_SCHEMA = "ae-eval-control/1"
ACTIONS = ("message", "answer", "interrupt", "stop")
MESSAGE_SOURCES = ("human", "delegated_controller", "controller")
MESSAGE_KINDS = ("response", "authorization", "acceptance", "note", "intervention")
CAPTURE_FILES = ("protocol-input.jsonl", "protocol-output.jsonl", "thread-start.json", "collector-exit.json", "run-record.json")


# ----------------------------------------------------------------------------- locations

def session_dir(trial: Path) -> Path:
    """Controller-owned directory for one trial's live session (control channel, decision log, supervision)."""
    trial = Path(trial)
    return trial.parent.parent / "controller" / "sessions" / trial.name


def paths(trial: Path) -> dict[str, Path]:
    d = session_dir(trial)
    return {"dir": d, "control": d / "control", "processed": d / "control" / "processed", "acks": d / "control-acks.jsonl",
            "decisions": d / "decisions.jsonl", "status": d / "session.json", "control_lock": d / "control.lock",
            "supervisor_state": d / "supervisor-state.json",
            "supervision_audit": d / "supervision-audit.jsonl"}


# ----------------------------------------------------------------------------- controller side (CLI)

def submit(trial: Path, action: str, **fields: Any) -> str:
    """Write one control command for a running collector. Validates locally; returns the command id."""
    if action not in ACTIONS:
        raise EvalKitError(f"unknown control action {action!r}")
    p = paths(trial)
    if not p["control"].is_dir():
        raise EvalKitError("no live session control channel for this trial (has `run` started it?)")
    _validate(action, fields)
    with file_lock(p["control_lock"]):
        status = read_json(p["status"]) if p["status"].is_file() else {}
        if status.get("state") != "running":
            raise EvalKitError(f"the collector is not running (state: {status.get('state', 'unknown')}); nothing was submitted")
        cid = f"{time.time_ns():020d}-{os.getpid()}-{action}"
        cmd = {**fields, "schema": COMMAND_SCHEMA, "id": cid, "action": action, "submitted_utc": utc_now()}
        write_json(p["control"] / f"{cid}.json", cmd, exclusive=True, private=True)
    return cid


def wait_ack(trial: Path, command_id: str, *, timeout: float = 120, poll: float = 0.2) -> dict[str, Any] | None:
    """Return the collector's acknowledgement of ``command_id`` (None if none arrived within ``timeout``)."""
    acks = paths(trial)["acks"]
    end = time.monotonic() + timeout
    while True:
        if acks.is_file():
            for row in read_jsonl(acks):
                if not row.error and row.obj.get("command_id") == command_id:
                    return row.obj
        if time.monotonic() >= end:
            return None
        time.sleep(poll)


def _validate(action: str, f: dict[str, Any]) -> None:
    if action == "stop" and f.get("source") is None and f.get("provenance") is None:
        return  # a bare stop ends the observation; it is recorded in the acknowledgement and run record, not as a decision
    if f.get("source") not in MESSAGE_SOURCES:
        raise EvalKitError(f"source must be one of {MESSAGE_SOURCES}")
    if not isinstance(f.get("provenance"), dict) or not f["provenance"].get("origin"):
        raise EvalKitError("provenance.origin is required (where the human/controller statement is preserved)")
    if action == "message":
        if not isinstance(f.get("text"), str) or not f["text"].strip():
            raise EvalKitError("message text is required")
        if f.get("kind", "response") not in MESSAGE_KINDS:
            raise EvalKitError(f"kind must be one of {MESSAGE_KINDS}")
    elif action == "answer":
        if f.get("request_id") is None or not isinstance(f.get("result"), dict):
            raise EvalKitError("answer needs request_id and a result object")
    elif action == "interrupt":
        if not f.get("reason"):
            raise EvalKitError("interrupt needs a reason")


def supervise_trial(trial: Path, *, deadline_s: float | None = None, poll_s: float = 2.0, hold_while_children_pending: bool = False,
                    hold_release_s: float | None = None, child_completion_material: bool = False, cancel: Callable[[], bool] | None = None,
                    clock: Callable[[], float] = time.monotonic, sleep: Callable[[float], None] = time.sleep) -> dict[str, Any]:
    """Wait passively for the next material event of one trial; report the collector's live state with it."""
    trial = Path(trial)
    p = paths(trial)
    if deadline_s is None:
        prepared = read_json(trial.parent.parent / "controller" / f"{trial.name}.prepared.json")
        deadline_s = prepared["runtime"].get("deadline_seconds") or 600
    root = None
    if (trial / "thread-start.json").is_file():
        root = (read_json(trial / "thread-start.json").get("thread") or {}).get("id")
    if root is None:
        raise EvalKitError("no thread-start.json yet: the session has not started its thread")
    r = supervisor.wait_for_material(trial / "protocol-output.jsonl", p["supervisor_state"], root_thread=root, deadline_s=deadline_s,
                                     poll_s=poll_s, child_completion_material=child_completion_material,
                                     hold_while_children_pending=hold_while_children_pending, hold_release_s=hold_release_s,
                                     ended_marker=trial / "collector-exit.json", cancel=cancel,
                                     audit_path=p["supervision_audit"], clock=clock, sleep=sleep)
    r["session"] = read_json(p["status"]) if p["status"].is_file() else None
    return r


# ----------------------------------------------------------------------------- collector

def _ack(p: dict[str, Path], cmd: dict[str, Any], outcome: dict[str, Any]) -> dict[str, Any]:
    rec = {"command_id": cmd.get("id"), "action": cmd.get("action"), "acknowledged_utc": utc_now(), **outcome}
    fd = os.open(p["acks"], os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
    with os.fdopen(fd, "ab") as f:
        f.write((json.dumps(rec, ensure_ascii=False, separators=(",", ":"), default=str) + "\n").encode("utf-8"))
        f.flush()
        os.fsync(f.fileno())
    return rec


def _decision(p, cmd: dict[str, Any], *, kind: str, subject: str, text: str, refs: dict[str, Any] | None = None) -> dict[str, Any]:
    return decisions.append(p["decisions"], kind=kind, source=cmd["source"], text=text, provenance=cmd["provenance"],
                            subject=subject, refs={**(cmd.get("refs") or {}), **(refs or {}), "command_id": cmd["id"]},
                            reviewed_state=cmd.get("reviewed_state"))


def _handle(session: cas.AppServerSession, p: dict[str, Path], cmd: dict[str, Any], executor: dict[str, str]) -> dict[str, Any]:
    """Execute one controller command. Returns the acknowledgement outcome; never retries."""
    action = cmd.get("action")
    try:
        if cmd.get("schema") != COMMAND_SCHEMA or action not in ACTIONS:
            return {"status": "rejected", "error": "unsupported command schema/action"}
        _validate(action, cmd)
        if action == "stop":
            if cmd.get("source") is None:
                return {"status": "accepted", "stop": True, "decision_seq": None}
            rec = _decision(p, cmd, kind="intervention", subject="session_stop", text=f"stop session: {cmd.get('reason') or ''}")
            return {"status": "accepted", "stop": True, "decision_seq": rec["seq"]}
        state = session.live_state()
        if action == "message":
            if state["root_active_turn"] and not cmd.get("allow_while_root_turn_active"):
                return {"status": "rejected", "error": "a root turn is active; deliver after a root terminal, interrupt first, "
                        "or set allow_while_root_turn_active deliberately", "root_active_turn": state["root_active_turn"]}
            rec = _decision(p, cmd, kind=cmd.get("kind", "response"), subject="turn_start", text=cmd["text"])
            try:
                r = session.turn_start(cmd["text"], model=executor["model"], effort=executor["effort"], decision_seq=rec["seq"])
            except cas.OutcomeUnknown as exc:  # the turn may still start: never report this as a clean failure
                return {"status": "outcome_unknown", "decision_seq": rec["seq"], "error": str(exc),
                        "note": "check the session state (session.json / supervise) before any new delivery; do not resubmit blindly"}
            except EvalKitError as exc:
                return {"status": "failed", "decision_seq": rec["seq"], "error": str(exc)}
            return {"status": "sent", "decision_seq": rec["seq"], "turn_id": (r.get("turn") or {}).get("id"),
                    "text_sha256": sha256_text(cmd["text"]), "pending_child_threads_at_delivery": state["pending_child_threads"]}
        if action == "answer":
            key = str(cmd["request_id"])
            if key not in state["unanswered_server_requests"]:
                return {"status": "rejected", "error": "no such unanswered server request"}
            rec = _decision(p, cmd, kind=cmd.get("kind", "response"), subject="server_request_answer",
                            text=json.dumps(cmd["result"], sort_keys=True), refs={"request_id": key})
            try:
                session.answer_server_request(key, cmd["result"], decision_seq=rec["seq"])
            except Exception as exc:  # the decision exists; the request stays unanswered
                return {"status": "failed", "decision_seq": rec["seq"], "request_id": key, "error": f"{type(exc).__name__}: {exc}"}
            return {"status": "sent", "decision_seq": rec["seq"], "request_id": key}
        if action == "interrupt":
            turn = cmd.get("turn_id") or state["root_active_turn"]
            if not turn:
                return {"status": "rejected", "error": "no active root turn to interrupt"}
            rec = _decision(p, cmd, kind="intervention", subject="turn_interrupt", text=f"interrupt turn: {cmd['reason']}",
                            refs={"turn_id": turn})
            try:
                session.interrupt(turn, decision_seq=rec["seq"])
            except cas.OutcomeUnknown as exc:
                return {"status": "outcome_unknown", "decision_seq": rec["seq"], "turn_id": turn, "error": str(exc),
                        "note": "check the session state before deciding again"}
            except EvalKitError as exc:
                return {"status": "failed", "decision_seq": rec["seq"], "error": str(exc)}
            return {"status": "sent", "decision_seq": rec["seq"], "turn_id": turn}
    except EvalKitError as exc:
        return {"status": "rejected", "error": str(exc)}
    return {"status": "rejected", "error": "unhandled"}


ATTESTATION_SCHEMA = "ae-eval-isolation-attestation/2"
ATTESTATION_CHECKS = ("workspace_writable", "project_root_bounded", "controls_and_evidence_denied",
                      "protected_paths_denied", "network_matches_config", "required_tools_available")


def _check_attestation(exp_dir: Path, condition: str, path: Any, client_config_sha256: str | None) -> dict[str, Any]:
    """The isolation attestation is a controller-owned canary record for this condition, not a bare flag.

    The operator asserts each canary result for the rendered configuration and client binary they checked.
    """
    if not path:
        raise EvalKitError("live execution requires an isolation attestation file (controller-owned canary record)")
    f = Path(path)
    ctl = (Path(exp_dir) / "controller").resolve()
    if f.is_symlink() or not f.is_file() or not f.resolve().is_relative_to(ctl):
        raise EvalKitError("the isolation attestation must be a regular file inside the experiment's controller directory")
    try:
        rec = json.loads(f.read_text(encoding="utf-8"))
    except ValueError as exc:
        raise EvalKitError("the isolation attestation is not valid JSON") from exc
    if not isinstance(rec, dict) or rec.get("schema") != ATTESTATION_SCHEMA or rec.get("condition") != condition \
            or rec.get("result") != "enforced":
        raise EvalKitError(f"the isolation attestation must have schema {ATTESTATION_SCHEMA}, condition {condition!r} "
                           "and result 'enforced'")
    if not client_config_sha256 or rec.get("client_config_sha256") != client_config_sha256:
        raise EvalKitError("the isolation attestation must name the client_config_sha256 of this prepared trial's rendered configuration")
    checks = rec.get("checks")
    if not isinstance(checks, dict) or set(checks) != set(ATTESTATION_CHECKS) or any(v is not True for v in checks.values()):
        raise EvalKitError("the isolation attestation needs a successful result for every canary check")
    binary_hash, version = rec.get("client_sha256"), rec.get("client_version")
    if not isinstance(binary_hash, str) or not SHA256_RE.fullmatch(binary_hash) or not isinstance(version, str) or not version.strip():
        raise EvalKitError("the isolation attestation must identify the tested client version and executable SHA-256")
    return {"file": f.name, "sha256": sha256_file(f), "checks": checks, "client_version": version, "client_sha256": binary_hash}


def _write_status(p: dict[str, Path], status: dict[str, Any]) -> None:
    write_json(p["status"], {**status, "updated_utc": utc_now()}, private=True)


def _read_command(path: Path) -> dict[str, Any]:
    try:
        cmd = read_json(path)
        if isinstance(cmd, dict) and cmd.get("id") == path.stem:
            return cmd
    except (OSError, ValueError):
        pass
    return {"id": path.stem, "action": None}


def _queued(p: dict[str, Path]) -> list[Path]:
    # write_json's dot-prefixed staging files are invisible to the command consumer.
    return sorted(p["control"].glob("[0-9]*.json"))


def _reported_client_version(client: Path, controller: Path) -> list[str]:
    """Check version in a disposable private home, without touching trial state or credentials."""
    # Even --version can create client directories; keep them outside the exclusively initialized trial home.
    with tempfile.TemporaryDirectory(prefix=".client-version-", dir=controller) as scratch:
        home = Path(scratch)
        # Keep CODEX_HOME outside TMPDIR: clients may refuse helper binaries beneath their temp root.
        tmp = home / ".tmp"
        tmp.mkdir(mode=0o700)
        try:
            out = subprocess.run([str(client), "--version"], capture_output=True, text=True, timeout=30, stdin=subprocess.DEVNULL,
                                 cwd=home, env={"PATH": os.environ.get("PATH", ""), "HOME": str(home),
                                                "CODEX_HOME": str(home), "TMPDIR": str(tmp), "LC_ALL": "C"})
        except (OSError, subprocess.SubprocessError):
            return []
    return out.stdout.split() if out.returncode == 0 else []


def run_trial(trial: Path, *, authorization: dict[str, Any], credentials_source: Path | None = None,
              transport_factory: Callable[..., cas.Transport] | None = None, fsync: bool = True, poll_s: float = 0.5,
              stop_event: threading.Event | None = None, shutdown_grace_s: float = 30.0, request_timeout_s: float = 120.0,
              install_signal_handlers: bool = False) -> dict[str, Any]:
    """Run the persistent collector for one prepared trial until stopped. Returns the run record."""
    # Keep symlinks visible to verify_prepared while anchoring paths before the client changes cwd.
    trial = Path(os.path.abspath(trial))
    prepared = read_json(trial / "prepared.json")
    cas.require_live(authorization, prepared=prepared)
    if any((trial / name).exists() for name in CAPTURE_FILES):
        raise EvalKitError("this trial already has captured evidence; a new prepared trial is required")
    rt = prepared["runtime"]
    if prepared["harness"] != "codex" or rt["route"] != "app-server":
        raise EvalKitError("live driver supports the codex app-server route only")
    mode = rt.get("credentials_mode", "none")
    exp_dir = trial.parent.parent
    if mode == "copy-file" and credentials_source is None:
        retained = read_json(exp_dir / "controller/experiment.json")
        credentials_source = Path(retained["runtime"]["isolation"]["credentials"]["source"])
    if (mode == "copy-file") != (credentials_source is not None):
        raise EvalKitError(f"credentials mode of the prepared trial is {mode!r}: "
                           + ("a credential source is required" if mode == "copy-file" else "no credential source may be given"))
    if credentials_source is not None:
        credentials_source = credentials_source.expanduser().resolve()
        import tomllib
        effective = tomllib.loads((exp_dir / "controller" / f"{prepared['condition']}.client-config.toml").read_text())
        rules = effective["permissions"]["trial"]["filesystem"]
        matching = [(len(Path(path).parts), access) for path, access in rules.items()
                    if path.startswith("/") and credentials_source.is_relative_to(Path(path).resolve())]
        if not matching or max(matching)[1] != "none":
            raise EvalKitError("Credential source override is not protected by the attested configuration; prepare again")
    attestation = _check_attestation(exp_dir, prepared["condition"], authorization.get("isolation_attestation"),
                                      rt.get("client_config_sha256"))
    report = prepare.verify_prepared(exp_dir, launch=prepared["condition"], launch_trial=trial)
    if not report["ok"]:
        raise EvalKitError("prepared bundle failed verification: " + "; ".join(report["problems"][:5]))
    if transport_factory is None:
        resolved = shutil.which(rt["client"])
        client = Path(resolved).resolve() if resolved else None
        if client is None or not client.is_file() or sha256_file(client) != attestation["client_sha256"]:
            raise EvalKitError("the executable does not match the client checked by the isolation canary")
        # The hash may be of a launcher whose bytes do not change between releases: bind the reported version too.
        if attestation["client_version"] not in _reported_client_version(client, exp_dir / "controller"):
            raise EvalKitError("the client reports a version other than the one checked by the isolation canary")

        def transport_factory(**kw):
            return cas.StdioTransport(cas.app_server_command(str(client)), cwd=kw["workspace"],
                                      env=cas.client_environment(kw["home"], kw["workspace"]), stderr_path=trial / "stderr.txt")

    p = paths(trial)
    if p["dir"].exists() or p["dir"].is_symlink():
        allowed = {"decisions.jsonl", "decisions.jsonl.lock"}
        if p["dir"].is_symlink() or not p["dir"].is_dir() or any(
                f.name not in allowed or f.is_symlink() or not f.is_file() for f in p["dir"].iterdir()):
            raise EvalKitError("a controller session directory already has runtime or unsafe state; a new prepared trial is required")
        try:
            rows = decisions._read(p["decisions"])
            if any(not isinstance(r, dict) or r.get("schema") != decisions.SCHEMA or r.get("seq") != n
                   or r.get("kind") not in decisions.KINDS or r.get("source") not in decisions.SOURCES
                   or not isinstance(r.get("text"), str) or not r["text"].strip()
                   or r.get("text_sha256") != sha256_text(r["text"])
                   for n, r in enumerate(rows, 1)):
                raise EvalKitError("invalid prelaunch decision log")
            decisions.summary(p["decisions"])
        except (ValueError, KeyError, TypeError) as exc:
            raise EvalKitError("invalid prelaunch decision log") from exc
    workspace, home = trial / "workspace", trial / "client-home"
    cfg_src = exp_dir / "controller" / f"{prepared['condition']}.client-config.toml"
    expected_cfg = rt.get("client_config_sha256")
    if not expected_cfg or not cfg_src.is_file() or sha256_file(cfg_src) != expected_cfg:
        raise EvalKitError("the rendered client configuration is missing or differs from the prepared hash")
    make_private_dir(p["dir"])
    make_private_dir(p["control"])
    make_private_dir(p["processed"])
    home.mkdir(mode=0o700)  # must not pre-exist (verify_prepared also checks this)
    (workspace / ".tmp").mkdir(exist_ok=True)
    (home / "config.toml").write_bytes(cfg_src.read_bytes())
    if sha256_file(home / "config.toml") != expected_cfg:
        raise EvalKitError("client configuration copy verification failed")
    if rt.get("model_catalog_sha256"):
        shutil.copyfile(exp_dir / "controller/model-catalog.json", home / "model-catalog.json")
        if sha256_file(home / "model-catalog.json") != rt["model_catalog_sha256"]:
            raise EvalKitError("Frozen client catalog copy verification failed")
    stop_event = stop_event or threading.Event()
    old_handlers = {}
    if install_signal_handlers:
        for sig in (signal.SIGTERM, signal.SIGINT):
            old_handlers[sig] = signal.signal(sig, lambda *_: stop_event.set())
    record: dict[str, Any] = {"schema": RUN_SCHEMA, "started_utc": utc_now(), "condition": prepared["condition"],
                              "authorized_by": authorization.get("authorized_by"), "status": "not_started",
                              "isolation_attestation": attestation,
                              "client_config_sha256": expected_cfg, "commands": {}}
    status = {"state": "starting", "pid": os.getpid(), "condition": prepared["condition"]}
    _write_status(p, status)
    session = transport = None
    creds_placed = False
    error: BaseException | None = None
    try:
        def startup_stop() -> bool:  # a stop request during startup is honored before the next protocol step
            if stop_event.is_set():
                record["status"] = "stopped_by_signal_before_initial_turn"
                return True
            return False
        if credentials_source is not None:
            creds_placed = True  # set first: a copy that fails midway is still removed in `finally`
            cas.copy_credentials(credentials_source, home, existing_capture_paths=[trial / n for n in CAPTURE_FILES])
        transport = transport_factory(trial=trial, workspace=workspace, home=home)
        session = cas.AppServerSession(transport, trial, fsync=fsync, request_timeout_s=request_timeout_s, keep_inbox=False)
        ex = prepared["requested_profiles"]["executor"]
        steps = (lambda: session.initialize(),
                 lambda: write_json(trial / "effective-config.json", session.config_read(workspace), exclusive=True, private=True),
                 lambda: session.thread_start(cwd=workspace, model=ex["model"]),
                 lambda: session.turn_start((trial / "prompt.txt").read_text(encoding="utf-8"), model=ex["model"],
                                            effort=ex["effort"], initial=True))
        for step in steps:
            if startup_stop():
                break
            step()
        else:
            status.update(state="running", thread_started=True)
            _write_status(p, {**status, "live": session.live_state()})
            record["status"] = "running"
        last_live = None
        while record["status"] == "running":
            if stop_event.is_set():
                record["status"] = "stopped_by_signal"
                break
            if session.transport_ended.is_set():
                record["error"] = session.live_state()["capture_error"]
                record["status"] = "collector_error" if record["error"] else "transport_ended"
                break
            queued = _queued(p)
            if queued:
                cmd_path = queued[0]
                cmd = _read_command(cmd_path)
                if stop_event.is_set() or session.transport_ended.is_set():
                    continue
                outcome = _handle(session, p, cmd, ex)
                _ack(p, cmd, outcome)
                os.rename(cmd_path, p["processed"] / cmd_path.name)
                record["commands"][outcome["status"]] = record["commands"].get(outcome["status"], 0) + 1
                if outcome.get("stop"):
                    record["status"] = "stopped_by_request"
                    record["stop_reason"] = cmd.get("reason")
                continue
            live = session.live_state()
            if live != last_live:
                _write_status(p, {**status, "live": live})
                last_live = live
            stop_event.wait(poll_s)
    except BaseException as exc:  # recorded truthfully, re-raised after cleanup
        error = exc
        record["status"] = "collector_error"
        record["error"] = f"{type(exc).__name__}: {str(exc)[:300]}"
    finally:
        try:  # serialize this transition with submit's status check and publication
            with file_lock(p["control_lock"]):
                _write_status(p, {**status, "state": "stopping", "status": record["status"]})
        except Exception as exc:
            record["stopping_status_error"] = type(exc).__name__
        try:  # a failing shutdown must never skip credential removal or the end records
            if session is not None:
                record["shutdown"] = session.close(grace_s=shutdown_grace_s)
            elif transport is not None:
                transport.close()
        except Exception as exc:
            record["shutdown_error"] = f"{type(exc).__name__}: {str(exc)[:300]}"
        if creds_placed:  # first, before any step that could fail
            try:
                record["credentials_removed"] = cas.remove_credentials(home)
            except OSError as exc:
                record["credentials_removed"] = False
                record["credential_removal_error"] = type(exc).__name__
        try:  # commands that arrived after the stop decision: acknowledged as not processed, never silently dropped
            leftover = 0
            for cmd_path in _queued(p):
                cmd = _read_command(cmd_path)
                _ack(p, cmd, {"status": "not_processed_session_ended"})
                os.rename(cmd_path, p["processed"] / cmd_path.name)
                leftover += 1
            if leftover:
                record["commands"]["not_processed_session_ended"] = leftover
        except Exception as exc:
            record["leftover_command_error"] = f"{type(exc).__name__}: {str(exc)[:200]}"
        try:
            sessions_dir = home / "sessions"
            record["native_sessions"] = {q.relative_to(trial).as_posix(): {"bytes": q.stat().st_size, "sha256": sha256_file(q)}
                                         for q in sorted(sessions_dir.rglob("*.jsonl"))} if sessions_dir.is_dir() else {}
        except Exception as exc:
            record["native_sessions_error"] = f"{type(exc).__name__}: {str(exc)[:200]}"
        record["credential_residue"] = evidence.credential_residue(trial)
        record["finished_utc"] = utc_now()
        for sig, h in old_handlers.items():
            signal.signal(sig, h)
        shutdown = record.get("shutdown") or {}
        term = shutdown.get("termination") or {}
        issues = [key for key in ("stopping_status_error", "shutdown_error", "leftover_command_error",
                                  "credential_removal_error", "native_sessions_error") if key in record]
        if session is not None:
            if (term.get("method"), term.get("exit_code")) not in (("stdin_eof", 0), ("transport_close", None)):
                issues.append("client_did_not_exit_cleanly")
            if shutdown.get("capture_drain_complete") is not True:
                issues.append("capture_drain_incomplete")
            if shutdown.get("transport_close_error"):
                issues.append("transport_close_error")
        if record["credential_residue"]:
            issues.append("credential_residue")
        record["shutdown_issues"] = issues
        exit_rec = {"status": record["status"], "termination": term, "finished_utc": record["finished_utc"],
                    "shutdown_issues": issues,
                    "capture_drain_complete": shutdown.get("capture_drain_complete"),
                    "unresolved_at_shutdown": shutdown.get("unresolved_at_shutdown")}
        write_json(trial / "run-record.json", record, exclusive=True, private=True)
        write_json(trial / "collector-exit.json", exit_rec, exclusive=True, private=True)
        _write_status(p, {**status, "state": "ended", "status": record["status"]})
    if error is not None and not isinstance(error, (KeyboardInterrupt, SystemExit)):
        error.run_record = record  # the collector started: the caller can tell a run failure from a refusal
        raise error
    return record
