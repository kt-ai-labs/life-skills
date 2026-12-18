"""Continuous meaningful-native inactivity, separate from supervision and semantics."""

from __future__ import annotations

import hashlib
import json
import threading
import time

from .util import EvalKitError

INACTIVITY_SECONDS = 1800.0


class InactivityFailure(EvalKitError):
    """The arm had no qualifying native progress; its cause is not inferred."""


class CallerStopped(EvalKitError):
    """Pair-wide cancellation, never an inactivity or semantic result."""


def check_stop(stop_event):
    if stop_event is not None and stop_event.is_set():
        raise CallerStopped("Experimental work stopped by the authorized caller")


def identity(value):
    return isinstance(value, str) and bool(value) and not any(c.isspace() or ord(c) < 32 for c in value)


class NativeActivity:
    """One arm history; only persisted native arrivals advance its clock."""

    def __init__(self, *, clock=time.monotonic):
        self.clock = clock
        self.anchor = self.last = self.boundary = None
        self.last_ref = None
        self.root = None
        self.threads = set()
        self.turns = set()
        self.requests = {}
        self.seen = set()
        self._lock = threading.RLock()

    def start(self, at):
        with self._lock:
            if self.anchor is not None:
                raise EvalKitError("Native activity history cannot be restarted")
            self.anchor = self.last = at

    def issued(self, message):
        with self._lock:
            if type(message.get("id")) is int and isinstance(message.get("method"), str):
                self.requests[message["id"]] = (message["method"], message.get("params") or {})

    def _qualifies(self, message):
        method = message.get("method")
        p = message.get("params") or {}
        if not isinstance(p, dict):
            return False
        if method is None:
            request = self.requests.pop(message.get("id"), None)
            if request is None or "error" in message or not isinstance(message.get("result"), dict):
                return False
            name, sent = request
            result = message["result"]
            if name == "thread/start":
                thread = result.get("thread") or {}
                if not identity(thread.get("id")):
                    return False
                self.root = thread["id"]
                self.threads.add(self.root)
                return True
            if name == "initialize":
                return bool(result)
            if sent.get("threadId") not in self.threads:
                return False
            if name == "turn/start":
                turn = result.get("turn") or {}
                if identity(turn.get("id")):
                    self.turns.add((sent["threadId"], turn["id"]))
                    return True
            return name in ("thread/compact/start", "thread/inject_items")
        thread = p.get("threadId")
        if thread not in self.threads:
            return False
        turn = p.get("turn") or {}
        tid = p.get("turnId") or turn.get("id")
        if method == "turn/started" and identity(tid):
            self.turns.add((thread, tid))
            return True
        if (thread, tid) not in self.turns:
            return False
        if method == "turn/completed":
            return identity(turn.get("id")) and turn.get("status") == "completed"
        item = p.get("item") or {}
        if method in ("item/started", "item/completed") and identity(item.get("id")):
            if item.get("type") == "collabAgentToolCall":
                self.threads.update(t for t in item.get("receiverThreadIds", []) if identity(t))
            return item.get("type") in ("userMessage", "agentMessage", "reasoning", "commandExecution",
                "fileChange", "mcpToolCall", "dynamicToolCall", "collabAgentToolCall", "webSearch",
                "imageView", "imageGeneration", "contextCompaction", "hookPrompt", "plan")
        if method in ("hook/started", "hook/completed"):
            run = p.get("run") or {}
            return identity(run.get("id")) and isinstance(run.get("eventName"), str)
        return (method in ("item/agentMessage/delta", "item/reasoning/textDelta",
                           "item/reasoning/summaryTextDelta", "item/commandExecution/outputDelta",
                           "item/fileChange/outputDelta") and identity(p.get("itemId"))
                and isinstance(p.get("delta"), str) and bool(p["delta"].strip()))

    def observe(self, message, at, reference):
        with self._lock:
            if self.anchor is None or at < self.anchor:
                raise EvalKitError("Native arrival lacks a valid launch anchor")
            # Test the preceding gap first: late output cannot revive expired work.
            if self.boundary is None and at - self.last >= INACTIVITY_SECONDS:
                self.boundary = self.last + INACTIVITY_SECONDS
            method, p = message.get("method"), message.get("params") or {}
            if method in ("turn/started", "turn/completed", "item/started", "item/completed", "hook/started", "hook/completed"):
                obj = p.get("turn") or p.get("item") or p.get("run") or {}
                key = (method, p.get("threadId"), p.get("turnId"), obj.get("id"))
            elif method is None:
                key = ("response", message.get("id"))
            else:
                # Distinct delta arrivals may carry the same text. Only a proven
                # native arrival identity, not content equality, is a duplicate.
                key = ("arrival", json.dumps(reference, sort_keys=True))
            digest = hashlib.sha256(json.dumps(key, sort_keys=True).encode()).hexdigest()
            if self.boundary is not None or digest in self.seen:
                return
            self.seen.add(digest)
            if self._qualifies(message):
                if at < self.last:
                    raise EvalKitError("Native activity arrived out of order")
                self.last, self.last_ref = at, reference

    def check(self, *, at=None):
        with self._lock:
            now = self.clock() if at is None else at
            if self.anchor is not None and self.boundary is None and now - self.last >= INACTIVITY_SECONDS:
                self.boundary = self.last + INACTIVITY_SECONDS
            if self.boundary is not None:
                raise InactivityFailure("1800 seconds of continuous meaningful-native inactivity")

    def state(self):
        with self._lock:
            return {"limit_seconds": INACTIVITY_SECONDS, "native_launch_monotonic": self.anchor,
                    "anchor_kind": "native_launch_no_activity_yet" if self.last_ref is None else "meaningful_native_activity",
                    "last_meaningful_monotonic": self.last, "last_meaningful_capture": self.last_ref,
                    "inactivity_boundary_monotonic": self.boundary,
                    "overall_durations": "unrestricted"}
