"""Owned process containment and cancellable untimed helper execution."""

import os
import signal
import subprocess
import tempfile
import time
from contextlib import contextmanager
from contextvars import ContextVar

from .util import EvalKitError

_control = ContextVar("owned_preparation_control", default=None)


@contextmanager
def forward_control(check, preserve):
    """Optional caller cancellation within the existing preparation/snapshot owners."""
    token = _control.set((check, preserve))
    try:
        check()
        yield
        check()
    finally:
        _control.reset(token)


def check_operation():
    control = _control.get()
    if control is not None:
        control[0]()


def checked_run(command, **kwargs):
    control = _control.get()
    if control is None:
        return subprocess.run(command, **kwargs)
    text, data = kwargs.pop("text", False), kwargs.pop("input", None)
    kwargs.pop("capture_output", None)
    result = run_owned(command, cwd=kwargs.pop("cwd", None), env=kwargs.pop("env", None),
                       input=data.encode() if isinstance(data, str) else data,
                       check_forward=control[0], preserve=control[1], check_exit=False)
    if kwargs:
        raise EvalKitError("Unsupported controlled preparation subprocess settings")
    return subprocess.CompletedProcess(command, result["exit_code"],
        result["stdout"].decode() if text else result["stdout"],
        result["stderr"].decode() if text else result["stderr"])


class ProcessOwner:
    def _processes(self):
        if os.name != "posix":
            raise EvalKitError("Native process-group exit evidence is unavailable on this host")
        result = subprocess.run(["ps", "-axo", "pid=,ppid=,pgid=,stat=,lstart="], capture_output=True,
                                text=True, timeout=5, check=True)
        members = []
        for line in result.stdout.splitlines():
            pid, parent, group, status, started = line.split(maxsplit=4)
            members.append({"pid": int(pid), "parent_pid": int(parent), "group": int(group),
                            "status": status, "started": started})
        return members

    def descendants(self):
        processes, descendants, parents = self._processes(), [], {self._p.pid}
        while True:
            children = [p for p in processes if p["parent_pid"] in parents and p["pid"] not in parents]
            if not children:
                return descendants
            descendants.extend(children)
            parents.update(p["pid"] for p in children)

    def _finish_process_group(self, observed_descendants):
        try:
            processes = self._processes()
            before = [p for p in processes if p["group"] == self._p.pid]
            identities = {(p["pid"], p["started"]) for p in observed_descendants or []}

            def owned(processes):
                return [p for p in processes if not p["status"].startswith("Z") and (
                    p["group"] == self._p.pid or (p["pid"], p["started"]) in identities)]

            live_members, signals = owned(processes), []
            for sig, seconds in ((signal.SIGTERM, 5.0), (signal.SIGKILL, 5.0)):
                if not live_members:
                    break
                try:
                    os.killpg(self._p.pid, sig)
                    signals.append(sig.name)
                except ProcessLookupError:
                    pass
                for child in live_members:
                    if child["group"] != self._p.pid:
                        try:
                            os.kill(child["pid"], sig)
                        except ProcessLookupError:
                            pass
                deadline = time.monotonic() + seconds
                while live_members and time.monotonic() < deadline:
                    time.sleep(0.05)
                    live_members = owned(self._processes())
            after = [p for p in self._processes() if p["group"] == self._p.pid
                     or (p["pid"], p["started"]) in identities]
            return {"process_group": self._p.pid, "children_before_cleanup": before,
                    "children_after_cleanup": after, "observed_descendants": observed_descendants,
                    "child_cleanup_signals": signals,
                    "children_exit_verified": observed_descendants is not None
                    and not any(not p["status"].startswith("Z") for p in after),
                    "child_evidence_scope": "isolated process group and identity-matched descendants observed before shutdown; previously escaped unobserved processes are not certified"}
        except (OSError, ValueError, subprocess.SubprocessError, EvalKitError) as exc:
            if os.name == "posix":
                try:
                    os.killpg(self._p.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
            return {"children_exit_verified": False, "child_exit_evidence_error": type(exc).__name__}


def run_owned(command, *, cwd, check_forward, env=None, preserve=None, input=None, check_exit=True):
    """No speed expiry; safe-boundary cancellation, drained output and actual owned exit."""
    check_forward()
    owner = ProcessOwner()
    error = None
    with tempfile.TemporaryFile() as stdout, tempfile.TemporaryFile() as stderr, tempfile.TemporaryFile() as stdin:
        if input is not None:
            stdin.write(input)
            stdin.seek(0)
        owner._p = subprocess.Popen(command, cwd=cwd, env=env,
            stdin=subprocess.DEVNULL if input is None else stdin,
            stdout=stdout, stderr=stderr, start_new_session=os.name == "posix")
        try:
            while owner._p.poll() is None:
                check_forward()
                try:
                    owner._p.wait(timeout=0.2)
                except subprocess.TimeoutExpired:
                    pass
            check_forward()
        except BaseException as exc:
            error = exc
        try:
            descendants = owner.descendants()
        except (OSError, ValueError, subprocess.SubprocessError, EvalKitError):
            descendants = None
        cleanup = owner._finish_process_group(descendants)
        if owner._p.poll() is None:
            owner._p.kill()
        owner._p.wait()
        stdout.seek(0)
        stderr.seek(0)
        result = {"command": command, "exit_code": owner._p.returncode, "stdout": stdout.read(),
                  "stderr": stderr.read(), "cleanup": cleanup, "stopped": type(error).__name__ if error else None}
    if preserve is not None:
        preserve(result)
    if cleanup.get("children_exit_verified") is not True:
        raise EvalKitError("Owned helper cleanup evidence missing") from error
    if error is not None:
        raise error
    if check_exit and result["exit_code"] != 0:
        raise EvalKitError("Owned helper failed; partial output and exit retained")
    return result
