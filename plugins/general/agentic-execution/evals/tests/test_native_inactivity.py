"""Synthetic clocks and actual capture/process owners, never a model experiment."""

import json
import io
from pathlib import Path
import queue
import os
import signal
import sys
import tempfile
import threading
import time
import unittest
from types import SimpleNamespace

from evalkit.adapters.codex_appserver import AppServerSession, NativeArrival, OutcomeUnknown, StdioTransport
from evalkit.native_activity import CallerStopped, InactivityFailure, NativeActivity, check_stop
from evalkit.owned_process import run_owned
from evalkit.capture_io import OwnedCapture
from unittest.mock import patch
from tests.test_semantic_transitions import Clock


class ActivityTests(unittest.TestCase):
    def setUp(self):
        self.clock = Clock()
        self.activity = NativeActivity(clock=self.clock)
        self.activity.start(0)
        self.activity.issued({"id": 1, "method": "thread/start", "params": {}})
        self.observe({"id": 1, "result": {"thread": {"id": "root"}}}, 0)
        self.observe(self.event("turn/started", turn={"id": "turn"}), 0)

    def event(self, method, **fields):
        return {"method": method, "params": {"threadId": "root", "turnId": "turn", **fields}}

    def observe(self, event, at):
        self.activity.observe(event, at, {"source": "synthetic", "at": at})

    def test_exact_continuous_boundary_and_no_first_activity(self):
        for at, failed in ((1799, False), (1800, True)):
            with self.subTest(at=at):
                activity = NativeActivity(clock=lambda: at)
                activity.start(0)
                if failed:
                    with self.assertRaises(InactivityFailure):
                        activity.check()
                else:
                    activity.check()
                self.assertEqual(activity.state()["anchor_kind"], "native_launch_no_activity_yet")

    def test_unrestricted_active_duration_and_exact_last_reference(self):
        for n in range(1, 6):
            self.observe(self.event("item/agentMessage/delta", itemId="output", delta=f"meaningful-{n}"), n * 1799)
            self.clock.value = n * 1799 + 1
            self.activity.check()
        self.assertGreater(self.clock(), 1500)
        self.assertEqual(self.activity.state()["last_meaningful_capture"]["at"], 8995)

    def test_repeated_text_is_activity_but_same_arrival_identity_is_not(self):
        event = self.event("item/agentMessage/delta", itemId="output", delta="same text")
        for at in (1000, 2000, 3000, 4000):
            self.observe(event, at)
        self.assertEqual(self.activity.last, 4000)
        reference = {"source": "synthetic", "at": 4000}
        self.activity.observe(event, 5000, reference)
        self.assertEqual(self.activity.last, 4000)

    def test_heartbeat_telemetry_poll_unknown_unrelated_and_duplicate_floods_do_not_reset(self):
        for n in range(1, 1800):
            for event in (self.event("heartbeat", tick=n), self.event("thread/tokenUsage/updated", tokens=n),
                    self.event("unknown/event", output=str(n)),
                    {"method": "turn/started", "params": {"threadId": "other", "turn": {"id": str(n)}}},
                    self.event("turn/started", turn={"id": "turn", "noise": n}),
                    self.event("item/started", item={"id": str(n), "type": "unknown"})):
                self.observe(event, n)
            self.activity.issued({"id": n + 1, "method": "hooks/list", "params": {"threadId": "root"}})
            self.observe({"id": n + 1, "result": {"data": []}}, n)
        self.clock.value = 1800
        with self.assertRaises(InactivityFailure):
            self.activity.check()

    def test_late_event_cannot_revive_and_backlog_does_not_get_consumption_time(self):
        self.observe(self.event("item/agentMessage/delta", itemId="output", delta="late"), 1800)
        self.clock.value = 1800
        with self.assertRaises(InactivityFailure):
            self.activity.check()
        self.assertEqual(self.activity.state()["inactivity_boundary_monotonic"], 1800)

    def test_matched_execution_reply_and_native_child_link_reset(self):
        self.activity.issued({"id": 5, "method": "thread/inject_items", "params": {"threadId": "root"}})
        self.observe({"id": 5, "result": {}}, 1799)
        self.observe(self.event("item/started", item={"id": "child-call", "type": "collabAgentToolCall",
            "receiverThreadIds": ["child"]}), 1800)
        self.observe({"method": "turn/started", "params": {"threadId": "child", "turn": {"id": "child-turn"}}}, 3599)
        self.clock.value = 3600
        self.activity.check()
        self.assertEqual(self.activity.last, 3599)


class QueueTransport:
    ended = False
    started_monotonic = 0

    def __init__(self, messages):
        self.queue = queue.Queue()
        self.receipt_count = len(messages)
        for n, (message, at) in enumerate(messages, 1):
            self.queue.put(NativeArrival(message, at=at, utc="synthetic-time", sequence=n))

    def recv(self, timeout):
        try:
            return self.queue.get(timeout=timeout)
        except queue.Empty:
            return None

    def close(self):
        self.ended = True

    def send(self, message):
        pass


class CaptureBoundaryTests(unittest.TestCase):
    def test_native_reader_classifies_before_receipt_publication_and_silence_check(self):
        activity = NativeActivity(clock=lambda: 1800)
        activity.start(0)
        activity.issued({"id": 1, "method": "initialize", "params": {}})
        transport = StdioTransport.__new__(StdioTransport)
        transport._p = SimpleNamespace(stdout=io.BytesIO(b'{"id":1,"result":{"userAgent":"synthetic"}}\n'))
        transport._q, transport._eof = queue.Queue(), threading.Event()
        transport._read_error, transport.receipt_count = None, 0
        transport.receipt_lock = threading.Lock()
        entered, release, checked = threading.Event(), threading.Event(), threading.Event()
        errors = []
        def observe(message, at, sequence):
            entered.set()
            release.wait()
            activity.observe(message, at, {"native_arrival_sequence": sequence})
        transport.arrival_observer = observe
        session = AppServerSession.__new__(AppServerSession)
        session.t, session.activity, session._request_stop = transport, activity, None
        def check():
            try:
                session._capture_boundary()
            except Exception as exc:
                errors.append(exc)
            finally:
                checked.set()
        with patch("evalkit.adapters.codex_appserver.time.monotonic", return_value=1799):
            reader = threading.Thread(target=transport._read)
            reader.start()
            self.assertTrue(entered.wait(5))
            checker = threading.Thread(target=check)
            checker.start()
            try:
                self.assertEqual(transport.receipt_count, 0)
                self.assertFalse(checked.wait(0.05))
            finally:
                release.set()
                reader.join(5)
                checker.join(5)
        self.assertFalse(reader.is_alive())
        self.assertFalse(checker.is_alive())
        self.assertEqual(errors, [])
        self.assertEqual(activity.last, 1799)
        self.assertEqual(transport.receipt_count, 1)
        self.assertEqual(transport._q.get_nowait().at, 1799)
        self.assertIsNone(transport._read_error)

    def session(self, root, *, at, received_at, message=None):
        clock = Clock()
        activity = NativeActivity(clock=clock)
        activity.issued({"id": 1, "method": "initialize", "params": {}})
        transport = QueueTransport([])
        session = AppServerSession(transport, root, clock=clock, fsync=False, native_activity=activity)
        clock.value = at
        transport.receipt_count = 1
        transport.queue.put(NativeArrival(message or {"id": 1, "result": {"userAgent": "synthetic"}},
            at=received_at, utc="synthetic-time", sequence=1))
        with session._response_cv:
            self.assertTrue(session._response_cv.wait_for(
                lambda: session._recorded_receipt == 1 or session.capture_error is not None, timeout=5))
        self.assertIsNone(session.capture_error)
        return session, clock

    def test_actual_owned_capture_startup_has_no_cleanup_speed_deadline(self):
        with tempfile.TemporaryDirectory() as directory:
            elapsed, checks = [0], []
            def host_time():
                elapsed[0] += 1000
                return elapsed[0]
            def check():
                checks.append(True)
            with patch("evalkit.capture_io.time", SimpleNamespace(monotonic=host_time)):
                writer = OwnedCapture(Path(directory) / "capture.jsonl", kind="event", fsync=False,
                    clock=lambda: 0, check_forward=check)
            try:
                self.assertTrue(checks)
                self.assertEqual(elapsed[0], 0)
                writer.write({"method": "heartbeat"})
                self.assertEqual(writer.state()["records"], 1)
            finally:
                writer.close()
            self.assertTrue(writer.cleanup["children_exit_verified"])

    def test_actual_owned_capture_startup_obeys_inactivity_and_caller_stop(self):
        for failure in (InactivityFailure, CallerStopped):
            with self.subTest(failure=failure), tempfile.TemporaryDirectory() as directory:
                processes = []
                from evalkit.capture_io import subprocess
                start = subprocess.Popen
                def launch(*args, **kwargs):
                    process = start(*args, **kwargs)
                    if "evalkit.capture_io" in args[0]:
                        processes.append(process)
                    return process
                def check():
                    raise failure("synthetic startup boundary")
                with patch("evalkit.capture_io.subprocess.Popen", side_effect=launch):
                    with self.assertRaises(failure):
                        OwnedCapture(Path(directory) / "capture.jsonl", kind="event", fsync=False,
                            clock=lambda: 0, check_forward=lambda: None, check_ready=check)
                self.assertEqual(len(processes), 1)
                self.assertIsNotNone(processes[0].poll())

    def test_blocked_input_and_output_readiness_respond_to_known_transport_eof(self):
        for target in ("request", "event"):
            with self.subTest(target=target), tempfile.TemporaryDirectory() as directory:
                clock, stop, transport = Clock(), threading.Event(), QueueTransport([])
                processes, cleanup, errors, sessions, sent = [], [], [], [], []
                transport.send = sent.append
                launched = threading.Event()
                from evalkit.capture_io import subprocess
                start, abort = subprocess.Popen, OwnedCapture.abort
                ready = AppServerSession._capture_ready_boundary

                def launch(*args, **kwargs):
                    process = start(*args, **kwargs)
                    if "evalkit.capture_io" in args[0]:
                        processes.append(process)
                        if args[0][-2] == target:
                            os.kill(process.pid, signal.SIGSTOP)
                            transport.close()
                            launched.set()
                    return process

                def finish(writer):
                    result = abort(writer)
                    cleanup.append(result)
                    return result

                def check(session):
                    self.assertFalse(hasattr(session, "_state_lock"))
                    return ready(session)

                def construct():
                    try:
                        sessions.append(AppServerSession(transport, Path(directory), clock=clock,
                            fsync=False, native_activity=NativeActivity(clock=clock), stop_event=stop))
                    except BaseException as exc:
                        errors.append(exc)

                thread = threading.Thread(target=construct)
                try:
                    with patch("evalkit.capture_io.subprocess.Popen", side_effect=launch), \
                            patch.object(OwnedCapture, "abort", finish), \
                            patch.object(AppServerSession, "_capture_ready_boundary", check):
                        thread.start()
                        self.assertTrue(launched.wait(5))
                        thread.join(5)
                        self.assertFalse(thread.is_alive())
                    self.assertEqual(sessions, [])
                    self.assertEqual(len(errors), 1)
                    self.assertIsInstance(errors[0], OutcomeUnknown)
                    self.assertNotIsInstance(errors[0], (CallerStopped, InactivityFailure))
                    self.assertEqual(clock(), 0)
                    self.assertEqual(sent, [])
                    self.assertTrue(cleanup)
                    self.assertTrue(all(row["children_exit_verified"] for row in cleanup))
                    self.assertTrue(all(process.poll() is not None for process in processes))
                finally:
                    stop.set()
                    thread.join(5)
                    for session in sessions:
                        session.close()

    @unittest.skipUnless(os.name == "posix", "Actual stopped capture workers require POSIX")
    def test_actual_stdio_eof_with_buffered_error_ends_blocked_capture_readiness(self):
        for target in ("request", "event"):
            for buffered in (False, True):
                with self.subTest(target=target, buffered=buffered), tempfile.TemporaryDirectory() as directory:
                    root = Path(directory)
                    clock, stop = Clock(), threading.Event()
                    peer = "import sys; sys.stdin.readline(); " + (
                        "print('{\"error\":{\"code\":-1,\"message\":\"synthetic EOF error\"}}', flush=True)"
                        if buffered else "pass")
                    transport = StdioTransport([sys.executable, "-u", "-c", peer], cwd=root,
                        env={"PATH": os.environ.get("PATH", "")}, stderr_path=root / "peer.stderr")
                    processes, cleanup, errors, sessions, sent = [], [], [], [], []
                    transport.send = sent.append
                    launched = threading.Event()
                    from evalkit.capture_io import subprocess
                    start, abort = subprocess.Popen, OwnedCapture.abort
                    ready = AppServerSession._capture_ready_boundary

                    def launch(*args, **kwargs):
                        process = start(*args, **kwargs)
                        if "evalkit.capture_io" in args[0]:
                            processes.append(process)
                            if args[0][-2] == target:
                                os.kill(process.pid, signal.SIGSTOP)
                                _, status = os.waitpid(process.pid, os.WUNTRACED)
                                self.assertTrue(os.WIFSTOPPED(status))
                                # Release only the synthetic peer, not a native request.
                                transport._p.stdin.write(b"release\n")
                                transport._p.stdin.flush()
                                self.assertTrue(transport._eof.wait(5))
                                transport._reader.join(5)
                                self.assertFalse(transport._reader.is_alive())
                                self.assertEqual(transport._p.wait(timeout=5), 0)
                                self.assertTrue(transport.stream_ended)
                                self.assertEqual(transport.ended, not buffered)
                                self.assertEqual(transport._q.qsize(), int(buffered))
                                launched.set()
                        return process

                    def finish(writer):
                        result = abort(writer)
                        cleanup.append(result)
                        return result

                    def check(session):
                        self.assertFalse(hasattr(session, "_state_lock"))
                        return ready(session)

                    def construct():
                        try:
                            sessions.append(AppServerSession(transport, root, clock=clock, fsync=False,
                                native_activity=NativeActivity(clock=clock), stop_event=stop))
                        except BaseException as exc:
                            errors.append(exc)

                    thread = threading.Thread(target=construct)
                    try:
                        with patch("evalkit.capture_io.subprocess.Popen", side_effect=launch), \
                                patch.object(OwnedCapture, "abort", finish), \
                                patch.object(AppServerSession, "_capture_ready_boundary", check):
                            thread.start()
                            self.assertTrue(launched.wait(5))
                            thread.join(5)
                            self.assertFalse(thread.is_alive())
                        self.assertEqual(sessions, [])
                        self.assertEqual(len(errors), 1)
                        self.assertIsInstance(errors[0], OutcomeUnknown)
                        self.assertNotIsInstance(errors[0], (CallerStopped, InactivityFailure))
                        evidence = errors[0].capture_readiness
                        self.assertTrue(evidence["stream_ended"])
                        self.assertFalse(evidence["capture_drain_complete"])
                        self.assertIsNone(evidence["read_error"])
                        self.assertEqual(len(evidence["buffered_receipts"]), int(buffered))
                        self.assertEqual(clock(), 0)
                        self.assertEqual(sent, [])
                        self.assertTrue(cleanup)
                        self.assertTrue(all(row["children_exit_verified"] for row in cleanup))
                        self.assertTrue(all(process.poll() is not None for process in processes))
                        self.assertEqual(transport._q.qsize(), int(buffered))
                        if buffered:
                            receipt = transport._q.get_nowait()
                            self.assertEqual(receipt["error"]["message"], "synthetic EOF error")
                            self.assertEqual(receipt.sequence, 1)
                            self.assertEqual(transport.receipt_count, 1)
                            self.assertEqual(evidence["buffered_receipts"][0]["message"], dict(receipt))
                            self.assertEqual(evidence["buffered_receipts"][0]["native_arrival_sequence"], receipt.sequence)
                            self.assertEqual(evidence["buffered_receipts"][0]["native_received_monotonic"], receipt.at)
                    finally:
                        stop.set()
                        thread.join(5)
                        for session in sessions:
                            session.close()
                        transport.close()

    def test_actual_pump_preserves_transport_arrival_across_both_queues(self):
        for at, received_at, failed in ((1800, 1799, False), (1800, 0, True), (1800, 1800, True)):
            with self.subTest(at=at, received_at=received_at), tempfile.TemporaryDirectory() as directory:
                session, clock = self.session(Path(directory), at=at, received_at=received_at)
                try:
                    if failed:
                        with self.assertRaises(InactivityFailure):
                            session.check_forward()
                    else:
                        session.check_forward()
                    row = json.loads((Path(directory) / "protocol-output.jsonl").read_text())
                    self.assertEqual(row["native_received_monotonic"], received_at)
                    self.assertEqual(row["arrival_provenance"], "transport_receipt")
                    self.assertEqual(row["observed_monotonic"], at)
                finally:
                    self.assertTrue(session.close()["capture_drain_complete"])

    def test_captured_rpc_error_precedes_inactivity(self):
        with tempfile.TemporaryDirectory() as directory:
            session, _ = self.session(Path(directory), at=1800, received_at=1800,
                message={"id": 1, "error": {"code": -1, "message": "synthetic technical failure"}})
            try:
                with self.assertRaisesRegex(Exception, "Native request failed") as result:
                    session.check_forward()
                self.assertNotIsInstance(result.exception, InactivityFailure)
            finally:
                session.close()

    def test_blocked_owned_output_leaves_state_access_and_inactivity_detection_live(self):
        with tempfile.TemporaryDirectory() as directory:
            clock, activity = Clock(), NativeActivity()
            activity.clock = clock
            transport = QueueTransport([])
            session = AppServerSession(transport, Path(directory), clock=clock, fsync=False, native_activity=activity)
            entered = threading.Event()
            original = session.out.write_record
            def write(fields):
                entered.set()
                return original(fields)
            try:
                os.kill(session.out._p.pid, signal.SIGSTOP)
                with patch.object(session.out, "write_record", side_effect=write):
                    transport.receipt_count = 1
                    transport.queue.put(NativeArrival({"method": "heartbeat", "params": {}}, at=0, utc="fixture", sequence=1))
                    self.assertTrue(entered.wait(5))
                    self.assertIsNone(session.live_state()["root_active_turn"])
                    clock.value = 1800
                    with self.assertRaises(InactivityFailure):
                        session.check_forward()
                    # Controlled owned-worker termination, not thread preemption.
                    cleanup = session.out.abort()
                    self.assertTrue(cleanup["children_exit_verified"])
                state = session.close()
                self.assertFalse(state["capture_drain_complete"])
                self.assertIsNotNone(state["capture_error"])
                self.assertTrue(all(w["children_exit_verified"] for w in state["capture_workers"]))
            finally:
                session.close()

    @unittest.skipUnless(os.name == "posix", "Actual stopped capture workers require POSIX")
    def test_session_shutdown_retains_secondary_abort_error_and_finishes_input(self):
        for secondary in (False, True):
            with self.subTest(secondary=secondary), tempfile.TemporaryDirectory() as directory:
                clock, transport = Clock(), QueueTransport([])
                session = AppServerSession(transport, Path(directory), clock=clock, fsync=False,
                    native_activity=NativeActivity(clock=clock))
                entered = threading.Event()
                write, abort = session.out.write_record, session.out.abort
                def blocked_write(fields):
                    entered.set()
                    return write(fields)
                def abort_output():
                    result = abort()
                    self.assertIsNotNone(session.out._p.poll())
                    if secondary:
                        raise OSError("SIMULATED secondary error after actual output exit")
                    return result
                try:
                    os.kill(session.out._p.pid, signal.SIGSTOP)
                    _, status = os.waitpid(session.out._p.pid, os.WUNTRACED)
                    self.assertTrue(os.WIFSTOPPED(status))
                    with patch.object(session.out, "write_record", side_effect=blocked_write), \
                            patch.object(session.out, "abort", side_effect=abort_output):
                        transport.receipt_count = 1
                        transport.queue.put(NativeArrival({"method": "heartbeat", "params": {}},
                            at=0, utc="synthetic", sequence=1))
                        self.assertTrue(entered.wait(5))
                        shutdown = session.close()
                    self.assertFalse(shutdown["capture_drain_complete"])
                    self.assertIsNotNone(shutdown["capture_error_before_cleanup"])
                    self.assertIn("EvalKitError: Owned capture", shutdown["capture_error_before_cleanup"])
                    self.assertEqual(shutdown["capture_error_before_cleanup"], shutdown["capture_error"])
                    self.assertFalse(session._pump.is_alive())
                    self.assertEqual(clock(), 0)
                    for writer in (session.inp, session.out):
                        self.assertIsNotNone(writer._p.poll())
                        self.assertTrue(writer._p.stdin.closed and writer._p.stdout.closed)
                    self.assertTrue(all(row["children_exit_verified"] and row["direct_exit"] is not None
                        for row in shutdown["capture_workers"]))
                    self.assertIs(session.close(), shutdown)
                    if secondary:
                        self.assertTrue(any(row["operation"] == "abort" and row["kind"] == "event"
                            and "SIMULATED secondary" in row["error"] for row in shutdown["capture_cleanup_errors"]))
                finally:
                    # Test containment is separate from candidate cleanup assertions.
                    for writer in (session.inp, session.out):
                        if writer._p.poll() is None:
                            writer.abort()
                    session._pump.join(5)

    @unittest.skipUnless(os.name == "posix", "Owned capture process containment requires POSIX")
    def test_abort_attempts_remaining_descriptors_after_finalization_error(self):
        for operation in ("process_group", "stdin_close"):
            with self.subTest(operation=operation), tempfile.TemporaryDirectory() as directory:
                writer = OwnedCapture(Path(directory) / "capture.jsonl", kind="event", fsync=False,
                    clock=lambda: 0, check_forward=lambda: None)
                original_close = writer._p.stdin.close
                def fail_after_close():
                    original_close()
                    raise OSError("SIMULATED descriptor finalization error after actual close")
                target, name, effect = ((writer, "_finish_process_group", OSError("SIMULATED group evidence error"))
                    if operation == "process_group" else (writer._p.stdin, "close", fail_after_close))
                try:
                    with patch.object(target, name, side_effect=effect):
                        with self.assertRaises(OSError):
                            writer.abort()
                    self.assertIsNotNone(writer._p.poll())
                    self.assertTrue(writer._p.stdin.closed and writer._p.stdout.closed)
                    self.assertIsNotNone(writer.cleanup["direct_exit"])
                    self.assertEqual(writer.cleanup["errors"][0]["operation"], operation)
                    self.assertEqual(writer.cleanup["children_exit_verified"], operation != "process_group")
                finally:
                    if writer._p.poll() is None:
                        writer._p.kill()
                        writer._p.wait(5)
                    writer._p.stdin.close()
                    writer._p.stdout.close()

    def test_blocked_owned_input_honors_caller_stop_and_owned_exit(self):
        with tempfile.TemporaryDirectory() as directory:
            stop = threading.Event()
            transport = QueueTransport([])
            transport.started_monotonic = time.monotonic()
            session = AppServerSession(transport, Path(directory), fsync=False,
                native_activity=NativeActivity(), stop_event=stop)
            errors, entered = [], threading.Event()
            def write():
                entered.set()
                try:
                    session._record_input({"request": {"method": "initialize", "id": 1}})
                except Exception as exc:
                    errors.append(exc)
            try:
                os.kill(session.inp._p.pid, signal.SIGSTOP)
                thread = threading.Thread(target=write)
                thread.start()
                self.assertTrue(entered.wait(5))
                stop.set()
                thread.join(5)
                self.assertFalse(thread.is_alive())
                self.assertIsInstance(errors[0], CallerStopped)
                self.assertTrue(session.inp.abort()["children_exit_verified"])
                self.assertFalse(session.close()["capture_drain_complete"])
            finally:
                session.close()

    def test_blocked_owned_input_stops_for_known_technical_causes_without_inactivity(self):
        for cause in ("native", "eof", "server_request", "capture"):
            with self.subTest(cause=cause), tempfile.TemporaryDirectory() as directory:
                clock, stop, transport = Clock(), threading.Event(), QueueTransport([])
                session = AppServerSession(transport, Path(directory), clock=clock, fsync=False,
                    native_activity=NativeActivity(clock=clock), stop_event=stop)
                session.thread_id = "root"
                entered, errors, sent = threading.Event(), [], []
                original = session.inp.write_record
                def write(fields, **kwargs):
                    entered.set()
                    return original(fields, **kwargs)
                def send():
                    try:
                        session.notify("synthetic/input")
                    except Exception as exc:
                        errors.append(exc)
                transport.send = sent.append
                thread = threading.Thread(target=send)
                try:
                    os.kill(session.inp._p.pid, signal.SIGSTOP)
                    with patch.object(session.inp, "write_record", side_effect=write):
                        thread.start()
                        self.assertTrue(entered.wait(5))
                        if cause == "eof":
                            transport.close()
                        elif cause == "capture":
                            session._capture_failed(RuntimeError("synthetic capture failure"))
                        else:
                            message = ({"method": "error", "params": {"threadId": "root", "error": {"message": "synthetic"}}}
                                if cause == "native" else {"id": "approval", "method": "item/tool/requestUserInput", "params": {"threadId": "root"}})
                            transport.receipt_count = 1
                            transport.queue.put(NativeArrival(message, at=0, utc="synthetic", sequence=1))
                            with session._response_cv:
                                self.assertTrue(session._response_cv.wait_for(lambda: session._recorded_receipt == 1, timeout=5))
                        thread.join(5)
                    self.assertFalse(thread.is_alive())
                    self.assertEqual(len(errors), 1)
                    self.assertNotIsInstance(errors[0], InactivityFailure)
                    self.assertEqual(clock(), 0)
                    self.assertEqual(sent, [])
                    self.assertTrue(session.inp.abort()["children_exit_verified"])
                    shutdown = session.close()
                    self.assertFalse(shutdown["capture_drain_complete"])
                    self.assertTrue(all(w["children_exit_verified"] for w in shutdown["capture_workers"]))
                    if cause == "native":
                        self.assertTrue(shutdown["native_error_before_shutdown"])
                        self.assertEqual(shutdown["native_failures"][0]["message"], message)
                finally:
                    stop.set()
                    thread.join(5)
                    session.inp.abort()
                    session.close()

    def test_native_failure_server_request_and_capture_error_precede_inactivity(self):
        messages = [{"method": "error", "params": {"threadId": "root", "error": {"message": "synthetic"}}},
            {"method": "turn/completed", "params": {"threadId": "root", "turn": {"id": "turn", "status": "failed"}}},
            {"method": "hook/completed", "params": {"threadId": "root", "turnId": "turn", "run": {"id": "hook", "status": "failed"}}},
            {"id": "approval", "method": "item/commandExecution/requestApproval", "params": {"threadId": "root"}},
            {"_unparseable_line": "synthetic damaged protocol"}]
        for message in messages:
            with self.subTest(message=message), tempfile.TemporaryDirectory() as directory:
                session, _ = self.session(Path(directory), at=1800, received_at=1800, message=message)
                session.thread_id = "root"
                try:
                    with self.assertRaises(Exception) as result:
                        session.check_forward()
                    self.assertNotIsInstance(result.exception, InactivityFailure)
                finally:
                    session.close()


class OwnedHelperTests(unittest.TestCase):
    def test_cancelled_owned_helper_preserves_partial_output_and_verified_exit(self):
        with tempfile.TemporaryDirectory() as directory:
            stop, preserved, checks = threading.Event(), [], []
            def check():
                checks.append(True)
                if len(checks) >= 4:
                    stop.set()
                check_stop(stop)
            with self.assertRaises(CallerStopped):
                run_owned([sys.executable, "-B", "-c", "import time; print('partial',flush=True); time.sleep(60)"],
                          cwd=Path(directory), check_forward=check, preserve=preserved.append)
            self.assertEqual(len(preserved), 1)
            self.assertIn(b"partial", preserved[0]["stdout"])
            self.assertTrue(preserved[0]["cleanup"]["children_exit_verified"])
            self.assertIsNotNone(preserved[0]["exit_code"])

    def test_live_native_inactivity_ends_owned_helper_without_resetting_activity(self):
        with tempfile.TemporaryDirectory() as directory:
            activity, preserved, checks = NativeActivity(clock=lambda: 1800), [], []
            activity.start(0)
            def check():
                checks.append(True)
                if len(checks) >= 4:
                    activity.check()
            with self.assertRaises(InactivityFailure):
                run_owned([sys.executable, "-B", "-c", "import time; print('partial',flush=True); time.sleep(60)"],
                          cwd=Path(directory), check_forward=check, preserve=preserved.append)
            self.assertIn(b"partial", preserved[0]["stdout"])
            self.assertTrue(preserved[0]["cleanup"]["children_exit_verified"])
            self.assertEqual(activity.state()["inactivity_boundary_monotonic"], 1800)


if __name__ == "__main__":
    unittest.main()
