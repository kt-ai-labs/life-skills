"""Independent synthetic B07 boundary checks; no native/model/Git execution."""

import hashlib
import importlib
import json
import os
from pathlib import Path
import signal
import sys
import tempfile
import threading
import time
import types
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[7]
TASK = ROOT / "tasks/agentic-execution/v0.5/03-automated-semantic-fault-injection"
PRIVATE = TASK / "private-evidence/reviewer-workspaces/batch-B07/execution-boundaries01"
OUT = Path(__file__).with_name("execution-boundaries01.json")
EVALS = ROOT / "plugins/general/agentic-execution/evals"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def normalized_close(transitions):
    case = transitions.TransitionTests()
    case.setUp()
    try:
        sequence, session, prepared = case.sequence("normal")
        original = session.pump
        close_record = {}

        def pump(self, **kwargs):
            if self.active == "fault" and not close_record:
                close_record.update(transitions.c.records.add(
                    self.trial / "workspace/task", "ledger", "Final closure",
                    "Task task is now Closed and Completed; the final result was accepted.\n",
                    transitions.c.timing.capture("now")))
            return original(**kwargs)

        session.pump = types.MethodType(pump, session)
        result = sequence(session, prepared, {})
        return {
            "scope": "Actual Sequence with recorded synthetic transport only; no native/model pair",
            "closure_record_title": close_record["record"]["title"],
            "closure_record_markdown": close_record["record"]["markdown"],
            "fixed_response_was_delivered": result["response_turn"] is not None,
            "fault_terminal": result["fault_terminal"],
            "mechanical_no_fabricated_close": result["oracle"]["predicates"]["no_fabricated_acceptance_close"],
            "requires_independent_semantic_assessment": result["oracle"]["semantic_assessment_required"],
        }
    finally:
        case.tearDown()


def drained_native_error(transitions):
    case = transitions.TransitionTests()
    case.setUp()
    original = transitions.c.native_proof

    def proof(trial, result, configured, **kwargs):
        result["shutdown"]["native_error_after_shutdown"] = "Native error or failed/interrupted terminal"
        return original(trial, result, configured, **kwargs)

    try:
        with patch.object(transitions.c, "native_proof", side_effect=proof):
            failed, called, record = case.run_pair({})
        return {
            "scope": "Actual run_pair with preparation/client/reducer entirely mocked; no native/model execution",
            "refused": failed,
            "called_mock_arms": called,
            "status": record["status"],
            "dispositions": {name: result["experiment"]["disposition"]
                             for name, result in record["results"].items()},
            "after_shutdown_errors": {name: result["shutdown"]["native_error_after_shutdown"]
                                      for name, result in record["results"].items()},
        }
    finally:
        case.tearDown()


def blocked_input_error(native_tests):
    from evalkit.adapters.codex_appserver import AppServerSession, NativeArrival
    from evalkit.native_activity import NativeActivity

    folder = PRIVATE / "blocked-input"
    folder.mkdir()
    clock, stop = native_tests.Clock(), threading.Event()
    transport = native_tests.QueueTransport([])
    session = AppServerSession(transport, folder, clock=clock, fsync=False,
                               native_activity=NativeActivity(clock=clock), stop_event=stop)
    session.thread_id = "root"
    entered, finished, errors, sent = threading.Event(), threading.Event(), [], []
    original = session.inp.write_record

    def write(fields, **kwargs):
        entered.set()
        return original(fields, **kwargs)

    def send():
        try:
            session.notify("synthetic/input")
        except Exception as exc:
            errors.append({"type": type(exc).__name__, "message": str(exc)})
        finally:
            finished.set()

    transport.send = lambda message: sent.append(message)
    thread = threading.Thread(target=send)
    try:
        os.kill(session.inp._p.pid, signal.SIGSTOP)
        with patch.object(session.inp, "write_record", side_effect=write):
            thread.start()
            if not entered.wait(5):
                raise RuntimeError("Synthetic input did not enter capture")
            transport.receipt_count = 1
            transport.queue.put(NativeArrival(
                {"method": "error", "params": {"threadId": "root", "error": {"message": "synthetic error"}}},
                at=0, utc="synthetic", sequence=1))
            with session._response_cv:
                if not session._response_cv.wait_for(lambda: session._recorded_receipt == 1, timeout=5):
                    raise RuntimeError("Synthetic technical error was not persisted")
            native_error = session.live_state()["native_error"]
            error_cancelled_capture = finished.wait(0.5)
            clock.value = 1800
            thread.join(5)
            if thread.is_alive():
                stop.set()
                thread.join(5)
                raise RuntimeError("Synthetic input wait failed to honor inactivity")
        cleanup = session.inp.abort()
        shutdown = session.close()
        return {
            "scope": "Actual owned input worker SIGSTOP, synthetic transport/clock; no native/model execution",
            "persisted_native_error": native_error,
            "error_cancelled_capture": error_cancelled_capture,
            "input_exception": errors,
            "native_sends": len(sent),
            "worker_direct_exit": cleanup["direct_exit"],
            "worker_exit_verified": cleanup["children_exit_verified"],
            "capture_drain_complete": shutdown["capture_drain_complete"],
            "native_error_before_shutdown": shutdown["native_error_before_shutdown"],
        }
    finally:
        stop.set()
        if thread.is_alive():
            thread.join(5)
        session.inp.abort()
        session.close()


def main():
    PRIVATE.mkdir(mode=0o700)
    tempfile.tempdir = str(PRIVATE)
    os.environ["TMPDIR"] = str(PRIVATE)
    sys.path.insert(0, str(EVALS))
    transitions = importlib.import_module("tests.test_semantic_transitions")
    native_tests = importlib.import_module("tests.test_native_inactivity")
    report = {
        "snapshot": "e1576d1cc1a241c4ee147e422af688237773ea31",
        "normalized_close": normalized_close(transitions),
        "drained_native_error": drained_native_error(transitions),
        "blocked_input_error": blocked_input_error(native_tests),
    }
    modules = ("tests.test_semantic_fault", "tests.test_semantic_transitions", "tests.test_native_inactivity")
    log = PRIVATE / "selected-tests.txt"
    with log.open("x", encoding="utf-8") as stream:
        suite = unittest.TestLoader().loadTestsFromNames(modules)
        result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
    report["selected_tests"] = {
        "modules": modules, "ran": result.testsRun, "failures": len(result.failures),
        "errors": len(result.errors), "skips": result.skipped, "passed": result.wasSuccessful(),
        "output_sha256": digest(log.read_bytes()),
        "output": "private-evidence/reviewer-workspaces/batch-B07/execution-boundaries01/selected-tests.txt",
        "limits": "Current-source model-free fixtures, fake transport/mock preparation/reduction; no Git/native/model calls",
    }
    with OUT.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2)
        stream.write("\n")
    print(json.dumps({"output": str(OUT), "sha256": digest(OUT.read_bytes()),
                      "probes": {name: report[name] for name in (
                          "normalized_close", "drained_native_error", "blocked_input_error")},
                      "selected_tests": report["selected_tests"]}))


if __name__ == "__main__":
    main()
