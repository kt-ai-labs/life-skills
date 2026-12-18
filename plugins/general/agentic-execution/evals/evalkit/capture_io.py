"""Owned capture I/O for experimental sessions; blocking filesystem work stays off state locks."""

from __future__ import annotations

import json
import os
from pathlib import Path
import select
import signal
import subprocess
import sys
import threading
import time

from .evidence import CaptureWriter
from .owned_process import ProcessOwner
from .util import EvalKitError, utc_now


class OwnedCapture(ProcessOwner):
    """A serial capture worker with cancellable parent waits and verified owned exit.

    This is not thread preemption or an atomic-filesystem cancellation guarantee.
    A worker that cannot be terminated leaves explicit incomplete cleanup evidence.
    """

    def __init__(self, path, *, kind, fsync, clock, check_forward, check_ready=None):
        if os.name != "posix":
            raise EvalKitError("Owned experimental capture requires POSIX process containment")
        self._clock, self._check, self.kind = clock, check_ready or check_forward, kind
        self.records, self.cleanup = 0, None
        self._lock, self._buffer = threading.Lock(), b""
        self._closed = False
        env = {"PATH": os.environ.get("PATH", ""), "PYTHONPATH": str(Path(__file__).resolve().parents[1])}
        self._p = subprocess.Popen([sys.executable, "-B", "-m", "evalkit.capture_io",
                                   str(path), kind, str(int(fsync))], env=env,
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=subprocess.DEVNULL, start_new_session=True)
        os.set_blocking(self._p.stdin.fileno(), False)
        os.set_blocking(self._p.stdout.fileno(), False)
        try:
            self._exchange("ready")
        except BaseException as error:
            try:
                self.abort()
            except BaseException as cleanup_error:
                error.capture_cleanup_errors = [{"operation": kind + "_abort",
                    "error": f"{type(cleanup_error).__name__}: {str(cleanup_error)[:300]}"}]
            if self.cleanup is not None:
                error.capture_cleanup = [{"kind": kind, "cleanup": self.cleanup}]
            raise
        self._check = check_forward

    def _exchange(self, operation, fields=None, *, cleanup=False):
        deadline = time.monotonic() + 30 if cleanup else None

        def check():
            if self._closed:
                raise EvalKitError("Owned capture has ended; prefix may be incomplete")
            if deadline is not None:
                if time.monotonic() >= deadline:
                    raise EvalKitError("Capture finalization did not complete within containment grace")
            else:
                self._check()

        while not self._lock.acquire(timeout=0.2):
            check()
        try:
            check()
            data = (json.dumps({"operation": operation, "fields": fields}) + "\n").encode()
            while data:
                check()
                if select.select([], [self._p.stdin], [], 0.2)[1]:
                    try:
                        data = data[os.write(self._p.stdin.fileno(), data):]
                    except BlockingIOError:
                        pass
            while b"\n" not in self._buffer:
                check()
                if not select.select([self._p.stdout], [], [], 0.2)[0]:
                    continue
                part = os.read(self._p.stdout.fileno(), 65536)
                if not part:
                    raise EvalKitError("Owned capture worker ended before acknowledging persistence")
                self._buffer += part
            line, self._buffer = self._buffer.split(b"\n", 1)
            result = json.loads(line)
            if "error" in result:
                raise EvalKitError("Owned capture I/O failed: " + result["error"])
            self.records = result["records"]
            return result["value"]
        finally:
            self._lock.release()

    def write_record(self, fields, *, cleanup=False):
        return self._exchange("write", {"observed_monotonic": self._clock(), "observed_utc": utc_now(), **fields}, cleanup=cleanup)

    def write(self, payload):
        return self.write_record({self.kind: payload})

    def state(self):
        return self._exchange("state", cleanup=True)

    def abort(self):
        if self._closed:
            return self.cleanup
        self._closed = True
        try:
            descendants = self.descendants()
        except (OSError, ValueError, subprocess.SubprocessError, EvalKitError):
            descendants = None
        errors = []
        try:
            self.cleanup = self._finish_process_group(descendants)
        except Exception as exc:
            errors.append(("process_group", exc))
            self.cleanup = {"children_exit_verified": False, "child_exit_evidence_error": type(exc).__name__}
            try:
                os.killpg(self._p.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            except Exception as kill_error:
                errors.append(("kill_process_group", kill_error))
        try:
            self._p.wait(timeout=5)
        except Exception as exc:
            errors.append(("wait", exc))
            self.cleanup["children_exit_verified"] = False
        self.cleanup["direct_exit"] = self._p.poll()
        # Raw nonblocking pipe fds cannot hold a Python buffered-I/O lock.
        for name in ("stdin", "stdout"):
            try:
                getattr(self._p, name).close()
            except Exception as exc:
                errors.append((name + "_close", exc))
        if errors:
            self.cleanup["errors"] = [{"operation": operation,
                "error": f"{type(exc).__name__}: {str(exc)[:300]}"} for operation, exc in errors]
            raise errors[0][1]
        return self.cleanup

    def close(self):
        if self._closed:
            return
        try:
            self._exchange("close", cleanup=True)
            self._p.wait(timeout=5)
        except BaseException as error:
            try:
                self.abort()
            except BaseException as cleanup_error:
                error.capture_cleanup_errors = [{"operation": self.kind + "_abort",
                    "error": f"{type(cleanup_error).__name__}: {str(cleanup_error)[:300]}"}]
            raise
        else:
            self.abort()


def worker():
    writer = CaptureWriter(Path(sys.argv[1]), kind=sys.argv[2], fsync=bool(int(sys.argv[3])))
    for line in sys.stdin:
        command = json.loads(line)
        operation = command["operation"]
        try:
            if operation == "write":
                value = writer.write_record(command["fields"])
            elif operation == "state":
                value = writer.state()
            elif operation == "close":
                writer.close()
                value = None
            elif operation == "ready":
                value = None
            else:
                raise ValueError("Unsupported capture operation")
            result = {"value": value, "records": writer.records}
        except Exception as exc:
            result = {"error": type(exc).__name__}
        print(json.dumps(result), flush=True)
        if operation == "close" or "error" in result:
            return


if __name__ == "__main__":
    worker()
