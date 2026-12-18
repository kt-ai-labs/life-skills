"""Actual collector startup/inactivity/capture with a synthetic peer and virtual time."""

import hashlib
import json
import os
from pathlib import Path
import queue
import signal
import subprocess
import sys
import tempfile
import threading
import tomllib
import unittest
from unittest.mock import patch

from evalkit import live
from evalkit.adapters import codex_appserver as cas
from tests.test_semantic_transitions import Clock, c
from tests.test_recovery_adapter import native_config
from evalkit.native_activity import CallerStopped, InactivityFailure


class StartupInactivityTests(unittest.TestCase):
    def run_startup(self, *, integrity_seconds=0, verification_seconds=0,
                    capture_method=None, capture_seconds=0, capture_stop=False,
                    missing_response=None, stop_in_wait=False, bounded=True,
                    request_seconds=400, initial_clock=0, credentials=False,
                    shutdown_case=None, readiness_evidence=None, stdio_readiness=False,
                    ended_input=False, abort_failure=False, blocked_shutdown=None):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            control = root / "controller"
            trial = root / "trials/Enabled"
            workspace = trial / "workspace"
            control.mkdir()
            workspace.mkdir(parents=True)
            clock, stop = Clock(), threading.Event()
            executor = {"model": "synthetic-only", "effort": "high"}
            text = live.prepare.codex_config.render_client_config(
                executor=executor, isolation={"network": False}, features={}, workspace=workspace)
            base, digest = tomllib.loads(text), hashlib.sha256(text.encode()).hexdigest()
            (control / "Enabled.client-config.toml").write_text(text)
            (trial / "prompt.txt").write_text("SYNTHETIC STARTUP ONLY\n")
            setup = {"declaration_path": ".codex/hooks.json", "command": "synthetic-only",
                     "native_event": "sessionStart", "matcher": "^compact$"}
            prepared = {"scenario": "codex-semantic-fault", "harness": "codex", "condition": "Enabled",
                        "requested_profiles": {"executor": executor}, "recovery_adapter": {"setup": setup},
                        "runtime": {"route": "app-server", "credentials_mode": "copy-file" if credentials else "none",
                                    "client_config_sha256": digest}}
            (trial / "prepared.json").write_text(json.dumps(prepared))
            attestation = control / "synthetic-attestation.json"
            attestation.write_text(json.dumps({"schema": live.ATTESTATION_SCHEMA, "condition": "Enabled",
                "result": "enforced", "client_config_sha256": digest, "client_sha256": "0" * 64,
                "client_version": "synthetic-only", "checks": dict.fromkeys(live.ATTESTATION_CHECKS, True)}))
            authorization = {"execute_live": True, "isolation_attested": True,
                             "authorized_by": "synthetic unit test, not real authority",
                             "isolation_attestation": str(attestation)}
            credential_source = root / "synthetic-auth.json"
            if credentials:
                credential_source.write_text("SYNTHETIC_CREDENTIAL\n")
                text = live.prepare.codex_config.render_client_config(
                    executor=executor, isolation={"network": False}, features={}, workspace=workspace,
                    controller_owned=[str(credential_source)])
                base = tomllib.loads(text)
                digest = hashlib.sha256(text.encode()).hexdigest()
                (control / "Enabled.client-config.toml").write_text(text)
                prepared["runtime"]["client_config_sha256"] = digest
                (trial / "prepared.json").write_text(json.dumps(prepared))
                receipt = json.loads(attestation.read_text())
                receipt["client_config_sha256"] = digest
                attestation.write_text(json.dumps(receipt))
            calls, sent, captured, callback_checks = [], [], [], []

            class Peer:
                ended = False

                def __init__(self):
                    self.wake = queue.Queue()

                def send(self, message):
                    sent.append({"method": message["method"], "at": clock()})
                    if "id" not in message:
                        return
                    method, params = message["method"], message["params"]
                    if method == missing_response:
                        return
                    clock.value += request_seconds
                    result = {"userAgent": "synthetic"} if method == "initialize" else {}
                    if method == "config/read":
                        result = {"config": native_config(base)}
                    elif method == "hooks/list":
                        trusted = "threadId" in params
                        result = {"data": [{"cwd": str(workspace), "errors": [], "warnings": [], "hooks": [{
                            "source": "project", "sourcePath": str(workspace / setup["declaration_path"]),
                            "handlerType": "command", "command": setup["command"], "eventName": "sessionStart",
                            "matcher": "^compact$", "timeoutSec": 10, "additionalContextLimit": 131072,
                            "isManaged": False, "displayOrder": 0, "key": "synthetic-key", "currentHash": "synthetic-hash",
                            "trustStatus": "trusted" if trusted else "untrusted", "enabled": trusted}]}]}
                    elif method == "thread/start":
                        result = {"thread": {"id": "synthetic-root"}, "model": executor["model"],
                            "approvalPolicy": "never", "cwd": str(workspace),
                            "activePermissionProfile": {"id": "trial", "extends": None},
                            "sandbox": {"type": "workspaceWrite", "networkAccess": False,
                                        "writableRoots": [str(workspace)]}}
                    elif method == "turn/start":
                        result = {"turn": {"id": "synthetic-initial"}}
                    self.session._record({"id": message["id"], "result": result})

                def recv(self, timeout):
                    try:
                        return self.wake.get(timeout=timeout)
                    except queue.Empty:
                        pass
                    return None

                def close(self):
                    self.ended = True
                    self.wake.put(None)

            peer = Peer()
            workers, cleanup = [], []
            if stdio_readiness:
                peer = cas.StdioTransport([sys.executable, "-u", "-c",
                    "import sys; sys.stdin.readline(); "
                    "print('{\"error\":{\"message\":\"synthetic EOF error\"}}', flush=True)"],
                    cwd=root, env={"PATH": os.environ.get("PATH", "")}, stderr_path=root / "peer.stderr")
                peer.send = sent.append

            start, abort = subprocess.Popen, cas.OwnedCapture.abort

            def launch(*args, **kwargs):
                process = start(*args, **kwargs)
                if "evalkit.capture_io" in args[0]:
                    workers.append(process)
                    if stdio_readiness and args[0][-2] == "event":
                        os.kill(process.pid, signal.SIGSTOP)
                        _, status = os.waitpid(process.pid, os.WUNTRACED)
                        self.assertTrue(os.WIFSTOPPED(status))
                        if ended_input:
                            workers[0].terminate()
                            workers[0].wait(timeout=5)
                        peer._p.stdin.write(b"release\n")
                        peer._p.stdin.flush()
                        self.assertTrue(peer._eof.wait(5))
                        peer._reader.join(5)
                        self.assertFalse(peer._reader.is_alive())
                        self.assertEqual(peer._p.wait(timeout=5), 0)
                        self.assertTrue(peer.stream_ended)
                        self.assertFalse(peer.ended)
                return process

            def finish(writer):
                result = abort(writer)
                cleanup.append(result)
                if abort_failure and writer.kind == "event":
                    raise OSError("synthetic failure after actual output-worker abort")
                return result
            if shutdown_case:
                def shutdown(grace):
                    message = {"method": "turn/completed", "params": {"threadId": "synthetic-root",
                        "turn": {"id": "synthetic-initial", "status": "failed" if shutdown_case == "genuine" else "interrupted"}}}
                    if shutdown_case == "turn_error":
                        message["params"]["turn"]["error"] = {"message": "genuine late failure"}
                    if shutdown_case == "wrong_turn":
                        message["params"]["turn"]["id"] = "other-turn"
                    peer.wake.put(message)
                    peer.close()
                    return {"method": "stdin_eof", "exit_code": 0, "children_exit_verified": True}
                peer.shutdown = shutdown
            original = cas.AppServerSession

            class TimedSession(original):
                def __init__(self, transport, path, **kwargs):
                    if not stdio_readiness:
                        peer.session = self
                    if readiness_evidence is not None:
                        error = cas.OutcomeUnknown("Synthetic stream ended during capture readiness")
                        error.capture_readiness = readiness_evidence
                        raise error
                    super().__init__(transport, path, clock=clock, **kwargs)
                    if missing_response:
                        def wait(timeout):
                            clock.value += timeout
                            if stop_in_wait:
                                stop.set()
                        self._response_cv.wait = wait

                def _send(self, message, **kwargs):
                    calls.append({"method": message["method"], "at": clock(),
                                  "deadline": kwargs.get("deadline"), "stop": kwargs.get("stop_event") is stop})
                    return super()._send(message, **kwargs)

                def _record_input(self, fields):
                    super()._record_input(fields)
                    captured.append(fields)
                    if fields.get("request", {}).get("method") == capture_method:
                        clock.value += capture_seconds
                        if capture_stop:
                            stop.set()

            sequence = c.Sequence(trial, authorization=authorization, stop_event=stop, clock=clock)
            clock.value = initial_clock

            def verify(*args, **kwargs):
                clock.value += verification_seconds
                return {"ok": True}

            def integrity(*args, **kwargs):
                clock.value += integrity_seconds

            def callback(session, *args):
                callback_checks.append((session.activity is sequence.activity, session._request_stop is stop))
                if blocked_shutdown:
                    os.kill(session.out._p.pid, signal.SIGSTOP)
                    _, status = os.waitpid(session.out._p.pid, os.WUNTRACED)
                    self.assertTrue(os.WIFSTOPPED(status))
                    entered = threading.Event()
                    write = session.out.write_record
                    def blocked_write(fields):
                        entered.set()
                        return write(fields)
                    session.out.write_record = blocked_write
                    peer.wake.put({"method": "heartbeat", "params": {}})
                    self.assertTrue(entered.wait(5))
                    if blocked_shutdown == "technical":
                        raise cas.EvalKitError("synthetic primary collector failure")
                    if blocked_shutdown == "inactivity":
                        clock.value = sequence.activity.last + 1800
                        session.check_forward()
                        self.fail("Inactivity must end the arm")
                    if blocked_shutdown == "caller":
                        stop.set()
                        session.check_forward()
                        self.fail("Caller stop must end the arm")
                    return {"scope": "synthetic blocked shutdown only"}
                if shutdown_case:
                    session._record({"method": "turn/started", "params": {"threadId": session.thread_id,
                        "turn": {"id": "synthetic-initial"}}})
                    return {"thread_id": session.thread_id,
                            "controlled_stop_decision": None if shutdown_case == "missing_decision" else 1}
                return {"scope": "startup test only"}
            callback.partial_result = sequence.partial_result

            error, record = None, None
            with patch.object(cas, "AppServerSession", TimedSession), \
                    patch.object(live.prepare, "verify_prepared", side_effect=verify), \
                    patch.object(live, "_verify_recovery_bytes", side_effect=integrity), \
                    patch("evalkit.capture_io.subprocess.Popen", side_effect=launch), \
                    patch.object(cas.OwnedCapture, "abort", finish):
                try:
                    record = live.run_trial(trial, authorization=authorization,
                        credentials_source=credential_source if credentials else None,
                        transport_factory=lambda **kwargs: peer, experiment_sequence=callback,
                        native_activity=sequence.activity if bounded else None, stop_event=stop,
                        fsync=False, request_timeout_s=120)
                except Exception as exc:
                    error, record = exc, getattr(exc, "run_record", None)
            self.assertIsNotNone(record)
            if shutdown_case:
                self.assertEqual(record["shutdown_issues"], [] if shutdown_case == "expected" else ["native_error_after_shutdown"])
            elif not ended_input and not abort_failure and not blocked_shutdown:
                self.assertEqual(record["shutdown_issues"], [])
            if calls and not blocked_shutdown:
                self.assertTrue(record["shutdown"]["capture_drain_complete"])
                self.assertTrue(peer.ended)
                self.assertEqual(peer.session.activity is sequence.activity, bounded)
            if credentials:
                self.assertTrue(record["credentials_removed"])
                self.assertFalse((trial / "client-home/auth.json").exists())
            if blocked_shutdown:
                expected = {"technical": "collector_error", "inactivity": "inactivity_failure",
                            "caller": "cancelled", "normal": "experiment_completed"}[blocked_shutdown]
                self.assertEqual(record["status"], expected)
                self.assertNotIn("shutdown_error", record)
                shutdown = record["shutdown"]
                self.assertFalse(shutdown["capture_drain_complete"])
                self.assertIsNotNone(shutdown["capture_error"])
                self.assertTrue(peer.ended)
                self.assertFalse(peer.session._pump.is_alive())
                self.assertEqual(len(workers), 2)
                self.assertTrue(all(process.poll() is not None for process in workers))
                self.assertTrue(all(writer._p.stdin.closed and writer._p.stdout.closed
                                    for writer in (peer.session.inp, peer.session.out)))
                self.assertEqual({row["kind"] for row in shutdown["capture_workers"]}, {"request", "event"})
                self.assertTrue(all(row["children_exit_verified"] and row["direct_exit"] is not None
                                    for row in shutdown["capture_workers"]))
                self.assertEqual(json.loads((trial / "run-record.json").read_text()), record)
                self.assertIs(peer.session.close(), shutdown)
                if abort_failure:
                    errors = shutdown["capture_cleanup_errors"]
                    self.assertTrue(any(row["kind"] == "event" and row["operation"] == "abort"
                        and "synthetic failure after actual output-worker abort" in row["error"] for row in errors))
                    self.assertIn("shutdown_capture_cleanup_errors", record["shutdown_issues"])
                if blocked_shutdown == "technical":
                    self.assertIn("synthetic primary collector failure", record["error"])
                    self.assertNotIsInstance(error, (CallerStopped, InactivityFailure))
                else:
                    self.assertIsNone(error)
            if readiness_evidence is not None:
                self.assertEqual(record["capture_readiness"], readiness_evidence)
                self.assertEqual(json.loads((trial / "run-record.json").read_text())["capture_readiness"], readiness_evidence)
                self.assertTrue(peer.ended)
            if stdio_readiness:
                self.assertIsInstance(error, cas.OutcomeUnknown)
                self.assertEqual(record["status"], "collector_error")
                self.assertEqual(json.loads((trial / "run-record.json").read_text()), record)
                evidence = record["capture_readiness"]
                self.assertTrue(evidence["stream_ended"])
                self.assertFalse(evidence["capture_drain_complete"])
                self.assertEqual(len(evidence["buffered_receipts"]), 1)
                self.assertEqual(peer._q.qsize(), 1)
                receipt = peer._q.get_nowait()
                self.assertEqual(evidence["buffered_receipts"][0]["message"], dict(receipt))
                self.assertEqual(evidence["buffered_receipts"][0]["native_arrival_sequence"], receipt.sequence)
                self.assertEqual(evidence["buffered_receipts"][0]["native_received_monotonic"], receipt.at)
                self.assertEqual(clock(), initial_clock)
                self.assertEqual((calls, sent, captured, callback_checks), ([], [], [], []))
                self.assertEqual(len(workers), 2)
                self.assertTrue(all(process.poll() is not None for process in workers))
                self.assertTrue(cleanup)
                self.assertTrue(all(row["children_exit_verified"] for row in cleanup))
                self.assertEqual({row["kind"] for row in record["capture_cleanup"]}, {"request", "event"})
                self.assertTrue(all(row["cleanup"]["children_exit_verified"] for row in record["capture_cleanup"]))
                self.assertTrue(all(row["cleanup"]["direct_exit"] is not None for row in record["capture_cleanup"]))
                if ended_input or abort_failure:
                    self.assertEqual(record["shutdown_issues"], ["capture_cleanup_errors"])
                    errors = record["capture_cleanup_errors"]
                    self.assertEqual(len(errors), int(ended_input) + int(abort_failure))
                    if ended_input:
                        self.assertEqual(errors[-1]["operation"], "input_close")
                        self.assertIn("BrokenPipeError", errors[-1]["error"])
                    if abort_failure:
                        self.assertEqual(errors[0]["operation"], "event_abort")
                        self.assertIn("OSError", errors[0]["error"])
                else:
                    self.assertNotIn("capture_cleanup_errors", record)
            return calls, sent, captured, record, error, callback_checks

    @unittest.skipUnless(os.name == "posix", "Actual stopped capture workers require POSIX")
    def test_actual_collector_finishes_remaining_workers_after_output_abort_error(self):
        for cause in ("normal", "technical", "inactivity", "caller"):
            for abort_failure in (False, True):
                with self.subTest(cause=cause, abort_failure=abort_failure):
                    self.run_startup(blocked_shutdown=cause, abort_failure=abort_failure, credentials=True)

    @unittest.skipUnless(os.name == "posix", "Actual stopped capture workers require POSIX")
    def test_actual_collector_retains_primary_readiness_and_secondary_cleanup_failure(self):
        for ended_input in (False, True):
            for abort_failure in (False, True):
                with self.subTest(ended_input=ended_input, abort_failure=abort_failure):
                    self.run_startup(stdio_readiness=True, ended_input=ended_input,
                                     abort_failure=abort_failure, credentials=True)

    def test_actual_collector_preserves_partial_readiness_receipts_without_native_send(self):
        evidence = {"stream_ended": True, "capture_drain_complete": False, "read_error": None,
                    "buffered_receipts": [{"message": {"error": {"message": "synthetic EOF error"}},
                        "native_received_monotonic": 1, "native_received_utc": "synthetic",
                        "native_arrival_sequence": 1}]}
        calls, sent, captured, record, error, callbacks = self.run_startup(readiness_evidence=evidence, credentials=True)
        self.assertIsInstance(error, cas.OutcomeUnknown)
        self.assertEqual(record["status"], "collector_error")
        self.assertFalse(record["capture_readiness"]["capture_drain_complete"])
        self.assertEqual((calls, sent, captured, callbacks), ([], [], [], []))

    def test_actual_live_drain_failure_is_retained_and_qualified_before_validity(self):
        for case in ("genuine", "expected", "missing_decision", "turn_error", "wrong_turn"):
            with self.subTest(case=case):
                _, _, _, record, error, _ = self.run_startup(shutdown_case=case)
                self.assertIsNone(error)
                shutdown = record["shutdown"]
                self.assertIsNone(shutdown["native_error_before_shutdown"])
                self.assertTrue(shutdown["native_error_after_shutdown"])
                self.assertEqual(len(shutdown["native_failures"]), 1)
                self.assertIs(shutdown["native_failures"][0]["before_shutdown"], False)
                self.assertEqual(shutdown["unresolved_at_shutdown"]["root_active_turn"], "synthetic-initial")
                self.assertTrue(shutdown["capture_drain_complete"])

    def test_active_startup_exceeds_old_total_without_request_expiry(self):
        calls, _, _, record, error, callbacks = self.run_startup()
        initial = next(row for row in calls if row["method"] == "turn/start")
        self.assertGreater(initial["at"], 1500)
        self.assertIsNone(initial["deadline"])
        self.assertTrue(initial["stop"])
        self.assertIsNone(error)
        self.assertEqual(record["status"], "experiment_completed")
        self.assertEqual(callbacks, [(True, True)])
        for row in calls:
            self.assertIsNone(row["deadline"])

    def test_prelaunch_preparation_has_no_fabricated_native_clock(self):
        for kwargs in ({"verification_seconds": 10000}, {"initial_clock": 10000}):
            with self.subTest(kwargs=kwargs):
                _, sent, _, record, error, callbacks = self.run_startup(**kwargs)
                self.assertIn("turn/start", [row["method"] for row in sent])
                self.assertEqual(record["status"], "experiment_completed")
                self.assertIsNone(error)
                self.assertEqual(callbacks, [(True, True)])

    def test_live_integrity_work_does_not_reset_native_inactivity(self):
        _, sent, _, record, error, callbacks = self.run_startup(integrity_seconds=1800)
        self.assertNotIn("turn/start", [row["method"] for row in sent])
        self.assertEqual(record["status"], "inactivity_failure")
        self.assertIsNone(error)
        self.assertEqual(callbacks, [])

    def test_capture_expiry_or_stop_refuses_forward_delivery_and_preserves_attempt(self):
        for method in ("initialize", "initialized", "hooks/list", "turn/start"):
            for stopped in (False, True):
                with self.subTest(method=method, stopped=stopped):
                    _, sent, captured, _, error, callbacks = self.run_startup(
                        capture_method=method, capture_seconds=0 if stopped else 1800, capture_stop=stopped)
                    self.assertNotIn(method, [row["method"] for row in sent])
                    self.assertTrue(any(row.get("send_failed", {}).get("not_sent") for row in captured))
                    self.assertIsNone(error)
                    self.assertEqual(callbacks, [])

    def test_startup_wait_honors_continuous_inactivity_and_pair_stop(self):
        for stopped in (False, True):
            with self.subTest(stopped=stopped):
                calls, sent, _, record, error, callbacks = self.run_startup(
                    missing_response="turn/start", stop_in_wait=stopped)
                self.assertEqual(sum(row["method"] == "turn/start" for row in sent), 1)
                self.assertIsNone(calls[-1]["deadline"])
                self.assertEqual(record["status"], "cancelled" if stopped else "inactivity_failure")
                self.assertIsNone(error)
                self.assertEqual(callbacks, [])

    def test_experimental_activity_and_ordinary_defaults_remain_distinct(self):
        for bounded in (False, True):
            with self.subTest(bounded=bounded):
                calls, _, _, record, error, callbacks = self.run_startup(bounded=bounded, request_seconds=1)
                self.assertIsNone(error)
                self.assertEqual(record["status"], "experiment_completed")
                self.assertEqual(callbacks, [(bounded, bounded)])
                if not bounded:
                    initial = calls[-1]
                    self.assertEqual(initial["deadline"], initial["at"] + 120)
                    self.assertFalse(initial["stop"])
                    self.assertIsNone(next(row for row in calls if row["method"] == "initialized")["deadline"])

    def test_exhausted_startup_still_removes_placed_credentials(self):
        self.run_startup(credentials=True, capture_method="initialized", capture_seconds=1800)


if __name__ == "__main__":
    unittest.main()
