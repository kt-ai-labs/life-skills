"""Codex App Server adapter (KR08 live part pending; KR09 adapter boundary): persistent client with protected protocol capture.

Everything specific to the Codex App Server protocol lives here. The adapter

* talks JSON-RPC over an injectable ``Transport`` (real stdio process or a test fake),
* records every client request *before* it is sent and every server message *as soon as it is received*
  (a dedicated pump thread writes the capture, so nothing queued is lost when the session is closed),
  with monotonic and UTC time, in the append-only ``protocol-input.jsonl`` / ``protocol-output.jsonl``
  layout that the analyzers already read; unparseable lines are preserved verbatim, never dropped,
* keeps a small, deterministic view of the live state (active root turn, child threads with open turns,
  unanswered server requests) derived only from the recorded protocol,
* never retries silently and never answers a server request, starts a non-initial turn or interrupts by
  itself: those calls require a decision-log sequence number supplied by the collector (``evalkit.live``),
* distinguishes how a session ended: the peer ended on its own, end of input (graceful), terminate, kill,
* requires explicit, structured authorization before a *live* session can start (``require_live``).

Offline tests exercise it with fake transports and a fake client process; no model is ever contacted by
the offline suite. Live behaviour of the real client remains unverified until the live smoke test.
"""
from __future__ import annotations

import base64
from contextlib import nullcontext
import json
import os
import queue
import select
import shutil
import signal
import subprocess
import threading
import time
from pathlib import Path
from typing import Any, Callable, Protocol

from .. import events
from ..evidence import CaptureWriter
from ..capture_io import OwnedCapture
from ..native_activity import INACTIVITY_SECONDS, NativeActivity, check_stop
from ..owned_process import ProcessOwner
from ..util import EvalKitError, write_json

CLIENT_NAME = "ae-evalkit"
CLIENT_VERSION = "2"
UNPARSEABLE = "_unparseable_line"
UNPARSEABLE_BYTES = "_unparseable_bytes"


def native_failed(message: dict, root: str | None) -> bool:
    p, method = message.get("params") or {}, message.get("method")
    turn, run = p.get("turn") or {}, p.get("run") or {}
    return (UNPARSEABLE in message or "error" in message and method is None
            or method == "error" and p.get("threadId") in (None, root)
            or root is not None and p.get("threadId") == root and (
                method == "turn/completed" and (turn.get("status") != "completed" or bool(turn.get("error")))
                or method == "hook/completed" and run.get("status") != "completed"))


def shutdown_native_issues(record: dict) -> list[str]:
    """Reconcile captured failures, allowing only evidenced stop-correlated interruption."""
    shutdown, experiment = record.get("shutdown") or {}, record.get("experiment") or {}
    failures = shutdown.get("native_failures") or []
    unresolved = shutdown.get("unresolved_at_shutdown") or {}
    root, active = unresolved.get("thread_id"), unresolved.get("root_active_turn")
    decision = record.get("controlled_stop_decision") or experiment.get("controlled_stop_decision")
    term = shutdown.get("termination") or {}
    controlled = type(decision) is int and decision > 0 and (term.get("method"), term.get("exit_code")) in (
        ("stdin_eof", 0), ("terminated", -signal.SIGTERM), ("killed", -signal.SIGKILL))
    expected = []
    for failure in failures:
        message = failure.get("message") or {}
        p = message.get("params") or {}
        turn = p.get("turn") or {}
        expected.append(controlled and failure.get("before_shutdown") is False
            and isinstance(root, str) and bool(root) and root == experiment.get("thread_id") == p.get("threadId")
            and isinstance(active, str) and bool(active) and turn.get("id") == active
            and message.get("method") == "turn/completed" and turn.get("status") == "interrupted"
            and not turn.get("error") and "error" not in message)
    issues = [key for key in ("native_error_before_shutdown", "unanswered_server_requests_before_shutdown",
                              "unanswered_server_requests_after_shutdown", "capture_error") if shutdown.get(key)]
    if failures and not all(expected) or shutdown.get("native_error_after_shutdown") and not (failures and all(expected)):
        issues.append("native_error_after_shutdown")
    return issues


class NativeArrival(dict):
    """Wire payload with transport receipt provenance outside the native message."""

    def __init__(self, message, *, at, utc, sequence):
        super().__init__(message)
        self.at, self.utc, self.sequence = at, utc, sequence


class Transport(Protocol):
    def send(self, message: dict[str, Any]) -> None: ...
    def recv(self, timeout: float) -> dict[str, Any] | None: ...  # None = nothing within timeout
    def close(self) -> None: ...
    @property
    def ended(self) -> bool: ...  # True once the peer can deliver nothing more (EOF and nothing buffered)


def app_server_command(codex_bin: str = "codex") -> list[str]:
    """Strict-config stdio App Server, as in the historical collector."""
    return [codex_bin, "app-server", "--strict-config", "--listen", "stdio://"]


class StdioTransport(ProcessOwner):
    """Line-delimited JSON over a child process' stdio. The environment is explicit, never inherited wholesale.

    ``shutdown`` ends the session deliberately and reports *how*: ``already_exited`` (the peer ended on its
    own), ``stdin_eof`` (graceful: end of input, the process exited within the grace period), ``terminated``
    (SIGTERM after the grace period) or ``killed``. Output already produced is still delivered after a
    shutdown until EOF, so the caller can drain it into the capture.
    """

    def __init__(self, cmd: list[str], *, cwd: Path, env: dict[str, str], stderr_path: Path) -> None:
        fd = os.open(stderr_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        self._err = os.fdopen(fd, "wb")
        try:
            self._p = subprocess.Popen(cmd, cwd=cwd, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                       stderr=self._err, start_new_session=os.name == "posix")
        except BaseException:
            self._err.close()
            raise
        self._q: queue.Queue = queue.Queue()
        self.started_monotonic = time.monotonic()
        self.receipt_count = 0
        self.receipt_lock = threading.Lock()
        self._eof = threading.Event()
        self._read_error: Exception | None = None
        self._reader = threading.Thread(target=self._read, daemon=True)
        self._reader.start()

    def _read(self) -> None:
        try:
            for raw in self._p.stdout:  # type: ignore[union-attr]
                with self.receipt_lock:
                    at = time.monotonic()
                    from ..util import utc_now
                    utc = utc_now()
                    sequence = self.receipt_count + 1
                    try:
                        obj = json.loads(raw)
                    except ValueError:
                        obj = None
                    if not isinstance(obj, dict):
                        try:
                            obj = {UNPARSEABLE: raw.decode("utf-8")}
                        except UnicodeError:
                            obj = {UNPARSEABLE: raw.decode("utf-8", "replace"),
                                   UNPARSEABLE_BYTES: base64.b64encode(raw).decode("ascii")}
                    observer = getattr(self, "arrival_observer", None)
                    if observer is not None:
                        observer(obj, at, sequence)
                    self._q.put(NativeArrival(obj, at=at, utc=utc, sequence=sequence))
                    self.receipt_count = sequence
        except Exception as exc:
            self._read_error = exc
        finally:
            try:
                self._p.stdout.close()  # type: ignore[union-attr]
            except OSError as exc:
                self._read_error = self._read_error or exc
            self._eof.set()

    @property
    def pid(self) -> int:
        return self._p.pid

    def send(self, message: dict[str, Any], *, check_forward=None) -> None:
        try:
            if check_forward is not None and os.name == "posix":
                data = (json.dumps(message, ensure_ascii=False) + "\n").encode("utf-8")
                fd = self._p.stdin.fileno()
                os.set_blocking(fd, False)
                try:
                    while data:
                        check_forward()
                        if not select.select([], [fd], [], 0.2)[1]:
                            continue
                        try:
                            data = data[os.write(fd, data):]
                        except BlockingIOError:
                            continue
                    return
                finally:
                    os.set_blocking(fd, True)
            self._p.stdin.write((json.dumps(message, ensure_ascii=False) + "\n").encode("utf-8"))  # type: ignore[union-attr]
            self._p.stdin.flush()  # type: ignore[union-attr]
        except (BrokenPipeError, ValueError, OSError) as exc:
            raise EvalKitError(f"cannot send to the client process ({type(exc).__name__}); it may have exited") from exc

    def recv(self, timeout: float) -> dict[str, Any] | None:
        try:
            return self._q.get(timeout=timeout)
        except queue.Empty:
            if self.ended and self._read_error is not None:
                raise EvalKitError(f"client output read failed: {self._read_error}") from self._read_error
            return None

    @property
    def ended(self) -> bool:
        return self._eof.is_set() and self._q.empty()

    @property
    def stream_ended(self) -> bool:
        """Reader EOF is available before buffered receipts have been captured."""
        return self._eof.is_set()

    def readiness_evidence(self) -> dict:
        # Snapshot, never dequeue: the capture pump does not exist at readiness.
        with self._q.mutex:
            pending = [{"message": dict(msg), "native_received_monotonic": msg.at,
                        "native_received_utc": msg.utc, "native_arrival_sequence": msg.sequence}
                       for msg in self._q.queue]
        return {"stream_ended": self.stream_ended, "capture_drain_complete": False,
                "buffered_receipts": pending,
                "read_error": None if self._read_error is None else str(self._read_error)}

    def shutdown(self, grace_s: float = 30.0) -> dict[str, Any]:
        """End the process deliberately; returns the termination method and exit code (never silent)."""
        try:
            processes = self._processes()
            descendants, parents = [], {self._p.pid}
            while True:
                children = [p for p in processes if p["parent_pid"] in parents and p["pid"] not in parents]
                if not children:
                    break
                descendants.extend(children)
                parents.update(p["pid"] for p in children)
        except (OSError, ValueError, subprocess.SubprocessError, EvalKitError):
            descendants = None
        if self._p.poll() is not None:
            method = "already_exited"
        else:
            method = "stdin_eof"
            try:
                self._p.stdin.close()  # type: ignore[union-attr]
            except OSError:
                pass
            try:
                self._p.wait(timeout=grace_s)
            except subprocess.TimeoutExpired:
                method = "terminated"
                self._p.terminate()
                try:
                    self._p.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    method = "killed"
                    self._p.kill()
                    self._p.wait()
        child_exit = self._finish_process_group(descendants)
        return {"method": method, "exit_code": self._p.returncode, "grace_seconds": grace_s, **child_exit}

    def close(self) -> None:
        if self._p.poll() is None:
            self.shutdown(grace_s=10)
        self._reader.join(timeout=10)
        # The reader owns stdout. Closing it while a descendant still holds the pipe can block.
        try:
            self._p.stdin.close()  # type: ignore[union-attr]
        finally:
            self._err.close()


def require_live(authorization: dict[str, Any] | None, *, prepared: dict[str, Any]) -> None:
    """Gate for any live session. Offline code paths never call a real client without this passing."""
    a = authorization or {}
    if a.get("execute_live") is not True:
        raise EvalKitError("live execution requires authorization.execute_live=true (separately authorized operator action)")
    if a.get("isolation_attested") is not True:
        raise EvalKitError("live execution requires an isolation attestation (canary result) for this trial")
    if not a.get("authorized_by"):
        raise EvalKitError("live execution requires authorized_by (who authorized this live run)")
    if a.get("trial") and a["trial"] != prepared.get("condition"):
        raise EvalKitError("authorization names a different trial/condition than the prepared bundle")


def client_environment(client_home: Path, workspace: Path, *, extra: dict[str, str] | None = None) -> dict[str, str]:
    """Minimal explicit environment for the client process (no ambient credentials or machine paths)."""
    env = {"PATH": os.environ.get("PATH", ""), "HOME": str(client_home), "CODEX_HOME": str(client_home),
           "TMPDIR": str(workspace / ".tmp"), "LC_ALL": "C.UTF-8"}
    env.update(extra or {})
    return env


class OutcomeUnknown(EvalKitError):
    """A request was sent but no response arrived: it may or may not have taken effect. Never retried."""


def copy_credentials(source_file: Path, client_home: Path, *, existing_capture_paths: list[Path]) -> None:
    """Explicitly copy one credential file into the trial home — only if no capture exists yet; mode 0600.

    The source path is never recorded. Caller must remove it afterwards (``evidence.credential_residue``).
    """
    if any(p.exists() for p in existing_capture_paths):
        raise EvalKitError("capture already exists for this trial; refusing to place credentials (no write before existing-capture check)")
    target = client_home / "auth.json"
    client_home.mkdir(parents=True, exist_ok=True)
    fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(fd, "wb") as f, open(source_file, "rb") as src:
            shutil.copyfileobj(src, f)
    except BaseException:
        target.unlink(missing_ok=True)  # never leave a partial secret behind
        raise


def remove_credentials(client_home: Path) -> bool:
    p = client_home / "auth.json"
    if p.exists() or p.is_symlink():
        p.unlink()
        return True
    return False


class AppServerSession:
    """One persistent App Server connection recorded into a trial directory."""

    def __init__(self, transport: Transport, trial: Path, *, clock: Callable[[], float] = time.monotonic,
                 resume: bool = False, fsync: bool = True, request_timeout_s: float = 60.0, keep_inbox: bool = True,
                 native_activity: NativeActivity | None = None, stop_event: threading.Event | None = None) -> None:
        if resume:
            raise EvalKitError("resuming a live protocol capture requires a deliberate recovery procedure (not automatic)")
        self.t, self.trial = transport, Path(trial)
        self._clock = clock
        self.request_timeout_s = request_timeout_s
        self.activity, self._request_stop = native_activity, stop_event
        if self.activity is not None:
            self.activity.start(getattr(transport, "started_monotonic", clock()))
            if isinstance(transport, StdioTransport):
                transport.arrival_observer = self._observe_arrival
        self._keep_inbox = keep_inbox  # a collector that never pumps does not accumulate an unbounded in-memory queue
        kw = dict(clock=clock, fsync=fsync)
        capture = CaptureWriter if native_activity is None else OwnedCapture
        if native_activity is not None:
            kw["check_forward"] = self._input_capture_boundary
            kw["check_ready"] = self._capture_ready_boundary
        self.inp = capture(self.trial / "protocol-input.jsonl", kind="request", **kw)
        try:
            if native_activity is not None:
                kw["check_forward"] = lambda: check_stop(self._request_stop)
            self.out = capture(self.trial / "protocol-output.jsonl", kind="event", **kw)
        except BaseException as error:
            # Constructor cleanup must not replace the original readiness evidence.
            try:
                self.inp.close()
            except BaseException as cleanup_error:
                error.capture_cleanup_errors = getattr(error, "capture_cleanup_errors", [])
                error.capture_cleanup_errors.append({"operation": "input_close",
                    "error": f"{type(cleanup_error).__name__}: {str(cleanup_error)[:300]}"})
                abort = getattr(self.inp, "abort", None)
                if abort is not None:
                    try:
                        abort()
                    except BaseException as abort_error:
                        error.capture_cleanup_errors.append({"operation": "input_abort",
                            "error": f"{type(abort_error).__name__}: {str(abort_error)[:300]}"})
            if getattr(self.inp, "cleanup", None) is not None:
                error.capture_cleanup = getattr(error, "capture_cleanup", [])
                error.capture_cleanup.append({"kind": "request", "cleanup": self.inp.cleanup})
            raise
        self._id = 0
        self._send_lock = threading.Lock()
        self._state_lock = threading.RLock()
        self._responses: dict[Any, dict[str, Any]] = {}
        self._response_cv = threading.Condition(self._state_lock)
        self.inbox: queue.Queue = queue.Queue()  # notifications and server requests, in arrival order
        self.thread_id: str | None = None
        self._turns = events.TurnState()
        self.turn_starts: list[dict[str, Any]] = []
        self.unanswered_server_requests: dict[str, dict[str, Any]] = {}
        self._early: list[dict[str, Any]] = []
        self._seen: set = set()
        self.received = 0
        self.unparseable = 0
        self.transport_ended = threading.Event()
        self._stop_pump = threading.Event()
        self._capture_drained = False
        self.capture_error: str | None = None
        self._recorded_receipt = 0
        self._native_error: str | None = None
        self._native_failures = []
        self._pump = threading.Thread(target=self._pump_loop, daemon=True)
        self._pump.start()

    # -- recording (pump thread)
    def _pump_loop(self) -> None:
        try:
            while not self._stop_pump.is_set():
                msg = self.t.recv(0.2)
                if msg is None:
                    if self.t.ended:
                        self._capture_drained = True
                        return
                    continue
                self._record(msg)
        except Exception as exc:
            self._capture_failed(exc)
        finally:
            self.transport_ended.set()
            with self._response_cv:
                self._response_cv.notify_all()

    def _capture_failed(self, exc: Exception) -> None:
        with self._response_cv:
            if self.capture_error is None:
                self.capture_error = f"{type(exc).__name__}: {exc}"
            self.transport_ended.set()
            self._response_cv.notify_all()

    def _record(self, msg: dict[str, Any]) -> None:
        # Blocking capture owns a separate worker, never the live-state lock.
        arrival = {"native_received_monotonic": getattr(msg, "at", self._clock()),
                   "native_received_utc": getattr(msg, "utc", None),
                   "native_arrival_sequence": getattr(msg, "sequence", None),
                   "arrival_provenance": "transport_receipt" if isinstance(msg, NativeArrival) else "pump_observation"}
        if self.activity is not None and not isinstance(self.t, StdioTransport):
            self.activity.observe(msg, arrival["native_received_monotonic"],
                                  {"source": "protocol-output.jsonl", "line": self.out.records + 1})
        with self._state_lock:
            method, params = msg.get("method"), msg.get("params") or {}
            root = self.thread_id or (self.activity.root if self.activity is not None else None)
            if native_failed(msg, root):
                self._native_error = "Native request failed" if "error" in msg and method is None else "Native error or failed/interrupted terminal"
            if method in ("error", "turn/completed", "hook/completed") or "error" in msg or UNPARSEABLE in msg:
                self._native_failures.append({"message": dict(msg), **arrival})
            if "id" in msg and isinstance(method, str) and method and events.event_key(msg) not in self._seen:
                self.unanswered_server_requests[str(msg["id"])] = msg
        if UNPARSEABLE in msg:
            record = {"unparseable_line": msg[UNPARSEABLE]}
            if UNPARSEABLE_BYTES in msg:
                record["raw_bytes_base64"] = msg[UNPARSEABLE_BYTES]
            self.out.write_record({**arrival, **record})
        else:
            self.out.write_record({**arrival, "event": msg})
        with self._state_lock:
            if self._stop_pump.is_set():
                return  # shutdown already reported an incomplete capture
            self.received += 1
            if UNPARSEABLE in msg:
                self.unparseable += 1
                self._native_error = "Unparseable native protocol traffic"
                self._recorded_receipt = getattr(msg, "sequence", self._recorded_receipt)
                self._response_cv.notify_all()
                return
            self._recorded_receipt = getattr(msg, "sequence", self._recorded_receipt)
            self._response_cv.notify_all()
            method = msg.get("method")
            params = msg.get("params") if isinstance(msg.get("params"), dict) else {}
            turn = params.get("turn") or {}
            root = self.thread_id or (self.activity.root if self.activity is not None else None)
            if native_failed(msg, root):
                self._native_error = "Native error or failed/interrupted terminal"
            if type(msg.get("id")) is int and method is None:  # only integer ids are issued by this client
                if "error" in msg:
                    self._native_error = "Native request failed: " + json.dumps(msg["error"])[:300]
                self._responses[msg["id"]] = msg
                self._response_cv.notify_all()
                return
            if "id" in msg and isinstance(method, str) and method:
                key = events.event_key(msg)
                if key in self._seen:
                    return
                self._seen.add(key)
                self.unanswered_server_requests[str(msg["id"])] = msg
                if self._keep_inbox:
                    self.inbox.put(msg)
                return
            if self.thread_id is None and params.get("threadId"):
                self._early.append(msg)  # root/child cannot be told apart yet; applied once the thread id is known
            else:
                self._track(msg)
        if self._keep_inbox:
            self.inbox.put(msg)

    def _track(self, msg: dict[str, Any]) -> None:
        """Deterministic live-state tracking (caller holds the state lock). Duplicates are ignored."""
        key = events.event_key(msg)
        if key is not None:
            if key in self._seen:
                return
            self._seen.add(key)
        self._turns.track(msg, self.thread_id)

    def live_state(self) -> dict[str, Any]:
        """Deterministic view derived from the recorded protocol (not a model judgment)."""
        with self._state_lock:
            return {"thread_id": self.thread_id, "root_active_turn": self._turns.root_active,
                    "pending_child_threads": self._turns.pending_children(),
                    "unanswered_server_requests": sorted(self.unanswered_server_requests),
                    "messages_received": self.received, "unparseable_lines": self.unparseable,
                    "transport_ended": self.transport_ended.is_set(), "capture_error": self.capture_error,
                    "native_error": self._native_error}

    # -- low level
    def _observe_arrival(self, message, at, sequence):
        self.activity.observe(message, at, {"source": "protocol-output.jsonl", "native_arrival_sequence": sequence,
                                           "arrival_provenance": "transport_receipt"})

    def _capture_boundary(self):
        check_stop(self._request_stop)
        if self.activity is not None:
            # A received native arrival must be classified before silence is judged.
            with getattr(self.t, "receipt_lock", nullcontext()):
                self.activity.check()

    def _capture_ready_boundary(self):
        # Capture workers initialize before the lifecycle-state lock and pump exist.
        check_stop(self._request_stop)
        if getattr(self.t, "stream_ended", self.t.ended):
            error = OutcomeUnknown("Native transport ended during capture readiness; buffered receipts may be uncaptured")
            if isinstance(self.t, StdioTransport):
                error.capture_readiness = self.t.readiness_evidence()
            raise error
        self._capture_boundary()

    def _check_technical(self):
        """Non-I/O check; callers hold the state lock, never wait for capture here."""
        for failure in self._native_failures:
            if native_failed(failure["message"], self.thread_id):
                self._native_error = self._native_error or "Native error or failed/interrupted terminal"
        if self.capture_error or self._native_error or self.unanswered_server_requests:
            raise EvalKitError(self.capture_error or self._native_error or "Unanswered native server request")
        if self.transport_ended.is_set() or self.t.ended:
            raise OutcomeUnknown("Native transport ended; outstanding execution is not established")

    def _input_capture_boundary(self):
        check_stop(self._request_stop)
        with self._state_lock:
            self._check_technical()
        self._capture_boundary()

    def check_forward(self):
        """Capture an already-arrived fixed prefix before judging silence; never extend it for floods."""
        check_stop(self._request_stop)
        with self._response_cv:
            while True:
                lock = getattr(self.t, "receipt_lock", self._state_lock)
                with lock:
                    target = getattr(self.t, "receipt_count", self._recorded_receipt)
                    sampled = self._clock()
                while self._recorded_receipt < target and not self.transport_ended.is_set():
                    self._check_technical()
                    self._capture_boundary()
                    self._response_cv.wait(timeout=0.2)
                self._check_technical()
                if self.activity is None:
                    return
                self.activity.check(at=sampled)
                # A slow capture crossing the next boundary needs a fresh fixed prefix,
                # not an ever-extending drain that heartbeat floods could keep open.
                if self._clock() - self.activity.last < INACTIVITY_SECONDS:
                    return

    def _record_input(self, fields: dict[str, Any]) -> None:
        try:
            if isinstance(self.inp, OwnedCapture) and "send_failed" in fields:
                self.inp.write_record(fields, cleanup=True)
            else:
                self.inp.write_record(fields)
        except Exception as exc:
            self._capture_failed(exc)
            raise

    def _send(self, message: dict[str, Any], *, deadline: float | None = None,
              stop_event: threading.Event | None = None) -> None:
        with self._send_lock:
            if self.activity is not None:
                self.check_forward()
            if (deadline is not None and self._clock() >= deadline
                    or stop_event is not None and stop_event.is_set()):
                raise EvalKitError("Request stopped or budget exhausted before send")
            self._record_input({"request": message})  # the attempt is recorded before it is sent
            try:
                if self.activity is not None:
                    self.check_forward()
            except Exception as exc:
                self._record_input({"send_failed": {"id": message.get("id"), "method": message.get("method"),
                                                    "not_sent": True, "error": type(exc).__name__}})
                raise
            if (deadline is not None and self._clock() >= deadline
                    or stop_event is not None and stop_event.is_set()):
                self._record_input({"send_failed": {"id": message.get("id"), "method": message.get("method"),
                                                    "not_sent": True, "error": "Stopped or budget exhausted during capture"}})
                raise EvalKitError("Request stopped or budget exhausted during capture; not sent")
            try:
                if self.activity is not None:
                    self.activity.issued(message)
                if self.activity is not None and isinstance(self.t, StdioTransport):
                    self.t.send(message, check_forward=self.check_forward)
                else:
                    self.t.send(message)
            except Exception as exc:  # the capture states that the recorded attempt was not delivered
                self._record_input({"send_failed": {"id": message.get("id"), "method": message.get("method"),
                                                   "error": f"{type(exc).__name__}: {str(exc)[:200]}"}})
                raise

    def request(self, method: str, params: dict[str, Any], *, timeout: float | None = None,
                stop_event: threading.Event | None = None) -> dict[str, Any]:
        started = self._clock()
        timeout = None if self.activity is not None else self.request_timeout_s if timeout is None else timeout
        stop_event = stop_event or self._request_stop
        if timeout is not None and timeout <= 0 or stop_event is not None and stop_event.is_set():
            raise EvalKitError("Request stopped or budget exhausted before send")
        deadline = None if timeout is None else started + timeout
        with self._send_lock:
            self._id += 1
            rid = self._id
        if stop_event is not None and stop_event.is_set():
            raise EvalKitError("Request stopped before send")
        self._send({"id": rid, "method": method, "params": params}, deadline=deadline, stop_event=stop_event)
        with self._response_cv:
            while True:
                if self.activity is not None:
                    self.check_forward()
                if rid in self._responses:
                    break
                if stop_event is not None and stop_event.is_set():
                    raise OutcomeUnknown(f"caller stopped while waiting for {method}; the sent request may still take effect")
                left = 0.5 if deadline is None else deadline - self._clock()
                if left <= 0:
                    raise OutcomeUnknown(f"no response to {method} within {timeout}s (not retried); the request may still take effect")
                if self.transport_ended.is_set():
                    raise OutcomeUnknown(f"transport ended while waiting for {method}; whether it took effect is unknown")
                self._response_cv.wait(timeout=min(left, 0.5))
            msg = self._responses.pop(rid)
        if "error" in msg:
            raise EvalKitError(f"{method} failed: {json.dumps(msg['error'])[:300]}")
        return msg.get("result") or {}

    def notify(self, method: str, params: dict[str, Any] | None = None) -> None:
        self._send({"method": method, "params": params or {}}, stop_event=self._request_stop)

    # -- protocol steps
    def initialize(self) -> dict[str, Any]:
        r = self.request("initialize", {"clientInfo": {"name": CLIENT_NAME, "version": CLIENT_VERSION},
                                        "capabilities": {"experimentalApi": True}})
        self.notify("initialized")
        return r

    def config_read(self, cwd: Path) -> dict[str, Any]:
        return self.request("config/read", {"includeLayers": True, "cwd": str(cwd)})

    def thread_start(self, *, cwd: Path, model: str, approval_policy: str = "never",
                     recovery_hooks: dict[str, dict] | None = None,
                     experimental_raw_events: bool = False) -> dict[str, Any]:
        params = {"cwd": str(cwd), "model": model, "approvalPolicy": approval_policy, "ephemeral": False}
        if experimental_raw_events:
            params["experimentalRawEvents"] = True
        if recovery_hooks is not None:
            if (not recovery_hooks or any(not isinstance(key, str) or not key
                    or not isinstance(value, dict) or set(value) != {"enabled", "trusted_hash"}
                    or value["enabled"] is not True or not isinstance(value["trusted_hash"], str)
                    or not value["trusted_hash"] for key, value in recovery_hooks.items())):
                raise EvalKitError("Invalid narrow recovery Hook trust overlay")
            params["config"] = {"hooks.state": recovery_hooks}
        r = self.request("thread/start", params)
        tid = (r.get("thread") or {}).get("id")
        if not tid:
            raise EvalKitError("thread/start returned no thread id")
        with self._state_lock:
            self.thread_id = tid
            early, self._early = self._early, []
            for m in early:
                self._track(m)
        write_json(self.trial / "thread-start.json", r, exclusive=True, private=True)
        return r

    def turn_start(self, text: str, *, model: str, effort: str, initial: bool = False,
                   decision_seq: int | None = None, timeout: float | None = None,
                   stop_event: threading.Event | None = None) -> dict[str, Any]:
        """Start a root turn. Only the prepared initial prompt may start a turn without a decision record."""
        if self.thread_id is None:
            raise EvalKitError("no thread started")
        if not initial and decision_seq is None:
            raise EvalKitError("a non-initial turn needs the sequence number of its provenance-linked decision record")
        started_monotonic = self._clock()
        r = self.request("turn/start", {"threadId": self.thread_id, "input": [{"type": "text", "text": text}],
                                        "model": model, "effort": effort}, timeout=timeout, stop_event=stop_event)
        turn = (r.get("turn") or {}).get("id")
        self.turn_starts.append({"origin": "initial" if initial else "decision", "decision_seq": decision_seq, "turn": turn,
                                 "started_monotonic": started_monotonic})
        return r

    def interrupt(self, turn_id: str, *, decision_seq: int) -> dict[str, Any]:
        """Explicit interruption of one root turn; never automatic. Linked to its decision record."""
        if decision_seq is None:
            raise EvalKitError("an interruption needs its decision record")
        return self.request("turn/interrupt", {"threadId": self.thread_id, "turnId": turn_id})

    def answer_server_request(self, request_id: Any, result: dict[str, Any], *, decision_seq: int) -> None:
        """Answer an approval/input request only from a recorded decision (never by itself)."""
        key = str(request_id)
        with self._state_lock:
            if key not in self.unanswered_server_requests:
                raise EvalKitError("no such unanswered server request")
            if decision_seq is None:
                raise EvalKitError("answering a server request needs its decision record")
            req = self.unanswered_server_requests[key]
        self._send({"id": req["id"], "result": result})  # raises on failure: the request stays unanswered
        with self._state_lock:
            self.unanswered_server_requests.pop(key, None)

    def pump(self, *, deadline_s: float | None = None, stop_on: Callable[[dict[str, Any]], bool] | None = None,
             stop_event: threading.Event | None = None) -> dict[str, Any]:
        """Consume recorded traffic until ``stop_on`` is true for a message, the transport ends, or the deadline passes.

        Recording does not depend on this method: every message is already in the capture when it is seen here.
        """
        if deadline_s is None and self.activity is None:
            raise EvalKitError("An ordinary pump requires its finite observation deadline")
        end = None if self.activity is not None else self._clock() + deadline_s
        n = 0
        while end is None or self._clock() < end:
            if self.activity is not None:
                self.check_forward()
            if stop_event is not None and stop_event.is_set():
                return {"status": "stopped_by_caller", "messages": n}
            try:
                m = self.inbox.get(timeout=0.2 if end is None else min(0.2, max(0.0, end - self._clock())))
            except queue.Empty:
                if self.transport_ended.is_set() and self.inbox.empty():
                    return {"status": "transport_ended", "messages": n}
                continue
            n += 1
            if stop_on and stop_on(m):
                return {"status": "stopped", "messages": n, "message": m}
        return {"status": "deadline", "messages": n}

    def close(self, *, grace_s: float = 30.0) -> dict[str, Any]:
        """End the session, drain everything the peer still delivers into the capture, then close the capture.

        Idempotent: a second call returns the first call's result.
        """
        if getattr(self, "_closed_state", None) is not None:
            return self._closed_state
        with self._state_lock:
            state_before = self.live_state()
            failure_boundary = len(self._native_failures)
            with getattr(self.t, "receipt_lock", nullcontext()):
                receipt_boundary = getattr(self.t, "receipt_count", None)
        termination: dict[str, Any]
        shutdown = getattr(self.t, "shutdown", None)
        try:
            termination = shutdown(grace_s) if shutdown else {"method": "transport_close"}
        except Exception as exc:  # pragma: no cover - defensive: never lose the capture state
            termination = {"method": "shutdown_error", "error": f"{type(exc).__name__}: {exc}"}
        close_error = None
        if not shutdown:
            try:
                self.t.close()
            except Exception as exc:
                close_error = f"{type(exc).__name__}: {exc}"
        self._pump.join(timeout=30 if close_error is None else 0)
        drained = not self._pump.is_alive() and self._capture_drained and self.capture_error is None
        self._stop_pump.set()
        cleanup_errors = []

        def cleanup_failure(writer, operation, exc):
            cleanup_errors.append({"kind": writer.kind, "operation": operation,
                                   "error": f"{type(exc).__name__}: {str(exc)[:300]}"})
            cleanup_errors.extend({"kind": writer.kind, **detail}
                                  for detail in getattr(exc, "capture_cleanup_errors", []))

        if self._pump.is_alive() and isinstance(self.out, OwnedCapture):
            try:
                self.out.abort()
            except Exception as exc:
                cleanup_failure(self.out, "abort", exc)
            self._pump.join(timeout=5)
        if self._pump.is_alive():
            self.capture_error = self.capture_error or "Capture pump exit not established"
        if shutdown:
            try:
                self.t.close()
            except Exception as exc:
                close_error = f"{type(exc).__name__}: {exc}"
        def capture_state(writer):
            try:
                return writer.state()
            except Exception as exc:
                cleanup_failure(writer, "state", exc)
                return {"status": "incomplete", "records": writer.records}

        def before_shutdown(index, failure):
            sequence = failure.get("native_arrival_sequence")
            if index < failure_boundary:
                return True
            if type(sequence) is int and type(receipt_boundary) is int:
                return sequence <= receipt_boundary
            # Pump observation cannot attest a prior transport receipt.
            return False if failure.get("arrival_provenance") == "pump_observation" else None

        state = {"input": capture_state(self.inp), "output": capture_state(self.out), "termination": termination,
                         "capture_drain_complete": drained, "capture_error": self.capture_error, "transport_close_error": close_error,
                         "capture_error_before_cleanup": self.capture_error,
                         "native_error_before_shutdown": state_before["native_error"],
                         "unanswered_server_requests_before_shutdown": state_before["unanswered_server_requests"],
                         "native_error_after_shutdown": self._native_error,
                         "native_failures": [{**failure, "before_shutdown": before_shutdown(i, failure)}
                             for i, failure in enumerate(self._native_failures)
                             if native_failed(failure["message"], self.thread_id)],
                         "shutdown_receipt_boundary": receipt_boundary,
                         "unanswered_server_requests_after_shutdown": sorted(self.unanswered_server_requests),
                         "unresolved_at_shutdown": {
                             k: state_before[k] for k in ("thread_id", "root_active_turn", "pending_child_threads", "unanswered_server_requests")}}
        for writer in (self.inp, self.out):
            try:
                writer.close()
            except Exception as exc:
                cleanup_failure(writer, "close", exc)
                if isinstance(writer, OwnedCapture):
                    try:
                        writer.abort()
                    except Exception as abort_error:
                        cleanup_failure(writer, "abort", abort_error)
            if isinstance(writer, OwnedCapture):
                state.setdefault("capture_workers", []).append({"kind": writer.kind, **(writer.cleanup or {})})
                if not writer.cleanup or writer.cleanup.get("children_exit_verified") is not True:
                    self.capture_error = self.capture_error or "Capture worker exit not established"
        if cleanup_errors:
            state["capture_cleanup_errors"] = cleanup_errors
            self.capture_error = self.capture_error or "Capture cleanup: " + cleanup_errors[0]["error"]
        state["capture_error"] = self.capture_error
        state["capture_drain_complete"] = drained and self.capture_error is None
        self._closed_state = state
        return state


def is_root_terminal(root_thread: str | None) -> Callable[[dict[str, Any]], bool]:
    def f(m: dict[str, Any]) -> bool:
        if m.get("method") == "turn/completed":
            return root_thread is None or (m.get("params") or {}).get("threadId") == root_thread
        return "id" in m and "method" in m  # server request: material, needs a decision

    return f
