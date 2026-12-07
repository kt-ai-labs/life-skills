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
import json
import os
import queue
import shutil
import subprocess
import threading
import time
from pathlib import Path
from typing import Any, Callable, Protocol

from .. import events
from ..evidence import CaptureWriter
from ..util import EvalKitError, write_json

CLIENT_NAME = "ae-evalkit"
CLIENT_VERSION = "2"
UNPARSEABLE = "_unparseable_line"
UNPARSEABLE_BYTES = "_unparseable_bytes"


class Transport(Protocol):
    def send(self, message: dict[str, Any]) -> None: ...
    def recv(self, timeout: float) -> dict[str, Any] | None: ...  # None = nothing within timeout
    def close(self) -> None: ...
    @property
    def ended(self) -> bool: ...  # True once the peer can deliver nothing more (EOF and nothing buffered)


def app_server_command(codex_bin: str = "codex") -> list[str]:
    """Strict-config stdio App Server, as in the historical collector."""
    return [codex_bin, "app-server", "--strict-config", "--listen", "stdio://"]


class StdioTransport:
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
            self._p = subprocess.Popen(cmd, cwd=cwd, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=self._err)
        except BaseException:
            self._err.close()
            raise
        self._q: queue.Queue = queue.Queue()
        self._eof = threading.Event()
        self._read_error: Exception | None = None
        self._reader = threading.Thread(target=self._read, daemon=True)
        self._reader.start()

    def _read(self) -> None:
        try:
            for raw in self._p.stdout:  # type: ignore[union-attr]
                try:
                    obj = json.loads(raw)
                except ValueError:
                    obj = None
                if isinstance(obj, dict):
                    self._q.put(obj)
                else:
                    try:
                        self._q.put({UNPARSEABLE: raw.decode("utf-8")})
                    except UnicodeError:
                        self._q.put({UNPARSEABLE: raw.decode("utf-8", "replace"),
                                     UNPARSEABLE_BYTES: base64.b64encode(raw).decode("ascii")})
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

    def send(self, message: dict[str, Any]) -> None:
        try:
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

    def shutdown(self, grace_s: float = 30.0) -> dict[str, Any]:
        """End the process deliberately; returns the termination method and exit code (never silent)."""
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
        return {"method": method, "exit_code": self._p.returncode, "grace_seconds": grace_s}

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
                 resume: bool = False, fsync: bool = True, request_timeout_s: float = 60.0, keep_inbox: bool = True) -> None:
        if resume:
            raise EvalKitError("resuming a live protocol capture requires a deliberate recovery procedure (not automatic)")
        self.t, self.trial = transport, Path(trial)
        self._clock = clock
        self.request_timeout_s = request_timeout_s
        self._keep_inbox = keep_inbox  # a collector that never pumps does not accumulate an unbounded in-memory queue
        kw = dict(clock=clock, fsync=fsync)
        self.inp = CaptureWriter(self.trial / "protocol-input.jsonl", kind="request", **kw)
        try:
            self.out = CaptureWriter(self.trial / "protocol-output.jsonl", kind="event", **kw)
        except BaseException:
            self.inp.close()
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
        with self._state_lock:
            if self._stop_pump.is_set():
                return  # shutdown already reported an incomplete capture
            self.received += 1
            if UNPARSEABLE in msg:
                self.unparseable += 1
                record = {"unparseable_line": msg[UNPARSEABLE]}
                if UNPARSEABLE_BYTES in msg:
                    record["raw_bytes_base64"] = msg[UNPARSEABLE_BYTES]
                self.out.write_record(record)
                return
            self.out.write(msg)
            method = msg.get("method")
            params = msg.get("params") if isinstance(msg.get("params"), dict) else {}
            if type(msg.get("id")) is int and method is None:  # only integer ids are issued by this client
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
                    "transport_ended": self.transport_ended.is_set(), "capture_error": self.capture_error}

    # -- low level
    def _record_input(self, fields: dict[str, Any]) -> None:
        try:
            self.inp.write_record(fields)
        except Exception as exc:
            self._capture_failed(exc)
            raise

    def _send(self, message: dict[str, Any]) -> None:
        with self._send_lock:
            self._record_input({"request": message})  # the attempt is recorded before it is sent
            try:
                self.t.send(message)
            except Exception as exc:  # the capture states that the recorded attempt was not delivered
                self._record_input({"send_failed": {"id": message.get("id"), "method": message.get("method"),
                                                   "error": f"{type(exc).__name__}: {str(exc)[:200]}"}})
                raise

    def request(self, method: str, params: dict[str, Any], *, timeout: float | None = None) -> dict[str, Any]:
        timeout = self.request_timeout_s if timeout is None else timeout
        with self._send_lock:
            self._id += 1
            rid = self._id
        self._send({"id": rid, "method": method, "params": params})
        deadline = self._clock() + timeout
        with self._response_cv:
            while rid not in self._responses:
                left = deadline - self._clock()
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
        self._send({"method": method, "params": params or {}})

    # -- protocol steps
    def initialize(self) -> dict[str, Any]:
        r = self.request("initialize", {"clientInfo": {"name": CLIENT_NAME, "version": CLIENT_VERSION},
                                        "capabilities": {"experimentalApi": True}})
        self.notify("initialized")
        return r

    def config_read(self, cwd: Path) -> dict[str, Any]:
        return self.request("config/read", {"includeLayers": True, "cwd": str(cwd)})

    def thread_start(self, *, cwd: Path, model: str, approval_policy: str = "never") -> dict[str, Any]:
        r = self.request("thread/start", {"cwd": str(cwd), "model": model, "approvalPolicy": approval_policy, "ephemeral": False})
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
                   decision_seq: int | None = None) -> dict[str, Any]:
        """Start a root turn. Only the prepared initial prompt may start a turn without a decision record."""
        if self.thread_id is None:
            raise EvalKitError("no thread started")
        if not initial and decision_seq is None:
            raise EvalKitError("a non-initial turn needs the sequence number of its provenance-linked decision record")
        r = self.request("turn/start", {"threadId": self.thread_id, "input": [{"type": "text", "text": text}],
                                        "model": model, "effort": effort})
        turn = (r.get("turn") or {}).get("id")
        self.turn_starts.append({"origin": "initial" if initial else "decision", "decision_seq": decision_seq, "turn": turn})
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

    def pump(self, *, deadline_s: float, stop_on: Callable[[dict[str, Any]], bool] | None = None) -> dict[str, Any]:
        """Consume recorded traffic until ``stop_on`` is true for a message, the transport ends, or the deadline passes.

        Recording does not depend on this method: every message is already in the capture when it is seen here.
        """
        end = self._clock() + deadline_s
        n = 0
        while self._clock() < end:
            try:
                m = self.inbox.get(timeout=min(0.2, max(0.0, end - self._clock())))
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
        state_before = self.live_state()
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
        if shutdown:
            try:
                self.t.close()
            except Exception as exc:
                close_error = f"{type(exc).__name__}: {exc}"
        with self._state_lock:
            try:
                state = {"input": self.inp.state(), "output": self.out.state(), "termination": termination,
                         "capture_drain_complete": drained, "capture_error": self.capture_error, "transport_close_error": close_error,
                         "unresolved_at_shutdown": {
                             k: state_before[k] for k in ("root_active_turn", "pending_child_threads", "unanswered_server_requests")}}
            finally:
                try:
                    self.inp.close()
                finally:
                    self.out.close()
        self._closed_state = state
        return state


def is_root_terminal(root_thread: str | None) -> Callable[[dict[str, Any]], bool]:
    def f(m: dict[str, Any]) -> bool:
        if m.get("method") == "turn/completed":
            return root_thread is None or (m.get("params") or {}).get("threadId") == root_thread
        return "id" in m and "method" in m  # server request: material, needs a decision

    return f
