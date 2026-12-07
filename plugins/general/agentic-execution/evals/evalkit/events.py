"""Event identity, source references and material-event classification shared by analysis and supervision.

Normalized records keep schema/source versions, an immutable source reference (alias, line, byte) and
leave unknown things unknown. Nothing here interprets semantic acceptance.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

NATIVE_SCHEMA = "codex-native-session/1"
PROTOCOL_SCHEMA = "codex-app-server-protocol/1"
NORMALIZED_SCHEMA = "ae-eval-event/1"

# Protocol notifications that carry no new decision-relevant information for a waiting controller.
# They are *counted* (liveness-only returns are a measured limitation), never used to wake a model.
LIVENESS_PREFIXES = ("item/agentMessage/", "item/reasoning/", "item/commandExecution/outputDelta",
                     "item/fileChange/outputDelta", "item/plan/", "thread/tokenUsage/", "account/rateLimits/",
                     "thread/status/", "thread/readState/", "mcpServer/", "turn/diff/", "turn/plan/",
                     "turn/moderationMetadata", "remoteControl/", "account/updated", "warning")


def source_ref(alias: str, line: int, byte: int) -> dict[str, Any]:
    return {"source": alias, "line": line, "byte": byte}


def _object(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


@dataclass
class TurnState:
    """Active root and pending child turns derived from observed protocol notifications."""

    root_active: str | None = None
    children: dict[str, dict[str, Any]] = field(default_factory=dict)
    ended: set[str] = field(default_factory=set)

    def track(self, event: dict[str, Any], root_thread: str | None) -> None:
        method = event.get("method")
        params = _object(event.get("params"))
        thread = params.get("threadId")
        if not isinstance(thread, str) or not thread or root_thread is None:
            return
        is_root = thread == root_thread
        if method == "thread/status/changed" and not is_root:
            status = params.get("status")
            child = self.children.setdefault(thread, {"open": [], "status": None})
            child["status"] = status.get("type") if isinstance(status, dict) else status
        elif method in ("turn/started", "turn/completed"):
            turn = _object(params.get("turn")).get("id")
            if not isinstance(turn, str) or not turn:
                return
            key = f"{thread}|{turn}"
            if method == "turn/completed":
                self.ended.add(key)
                if is_root:
                    if self.root_active == turn:
                        self.root_active = None
                elif thread in self.children:
                    child = self.children[thread]
                    if turn in child["open"]:
                        child["open"].remove(turn)
            elif key not in self.ended:
                if is_root:
                    self.root_active = turn
                else:
                    child = self.children.setdefault(thread, {"open": [], "status": None})
                    if turn not in child["open"]:
                        child["open"].append(turn)

    def pending_children(self) -> list[str]:
        return sorted(thread for thread, child in self.children.items() if child["open"] or child["status"] == "active")


def event_key(event: dict[str, Any]) -> tuple | None:
    """Stable identity for de-duplication of protocol events; None when no identity can be derived."""
    method = event.get("method")
    if not isinstance(method, str):
        return None
    params = _object(event.get("params"))
    if "id" in event and method:  # server request
        return ("request", str(event["id"]), method)
    if method in ("turn/completed", "turn/started"):
        turn = _object(params.get("turn"))
        thread_id, turn_id = params.get("threadId"), turn.get("id")
        if not isinstance(thread_id, str) or not isinstance(turn_id, str):
            return None
        if method == "turn/completed":  # a conflicting terminal is not a duplicate
            status = turn.get("status")
            return (method, thread_id, turn_id, status) if isinstance(status, str) else None
        return (method, thread_id, turn_id)
    if method == "item/completed":
        thread_id, item_id = params.get("threadId"), _object(params.get("item")).get("id")
        if isinstance(thread_id, str) and isinstance(item_id, str):
            return (method, thread_id, item_id)
    if method == "error":
        thread_id, turn_id = params.get("threadId"), params.get("turnId")
        if isinstance(thread_id, (str, type(None))) and isinstance(turn_id, (str, type(None))):
            return (method, thread_id, turn_id, repr(sorted(_object(params.get("error")).items()))[:200])
    return None


def classify_protocol_event(event: dict[str, Any], *, root_thread: str | None, child_completion_material: bool = False) -> dict[str, Any]:
    """Classify one App Server event as material or liveness-only.

    Material: root turn terminal; any server request (human input/approval); an ``error`` notification;
    optionally a child turn terminal. Everything else is liveness-only (or `other`, unknown stays unknown).
    """
    method = event.get("method")
    params = _object(event.get("params"))
    if "id" in event and isinstance(method, str) and method:
        return {"class": "material", "reason": "server_request", "method": method}
    if method == "turn/completed":
        thread = params.get("threadId")
        turn = _object(params.get("turn"))
        if root_thread is None or thread == root_thread:
            return {"class": "material", "reason": "root_turn_terminal", "status": turn.get("status"),
                    "error_code": _object(turn.get("error")).get("codexErrorInfo")}
        if child_completion_material:
            return {"class": "material", "reason": "child_turn_terminal", "status": turn.get("status")}
        return {"class": "child_terminal", "reason": "child_turn_terminal", "status": turn.get("status")}
    if method == "error":
        return {"class": "material", "reason": "error_notification"}
    if isinstance(method, str) and method.startswith(LIVENESS_PREFIXES):
        return {"class": "liveness_only", "reason": method}
    if method in ("turn/started", "item/started", "item/completed", "thread/started"):
        return {"class": "liveness_only", "reason": method}
    if method is None:
        return {"class": "response", "reason": "rpc_response"}
    return {"class": "other", "reason": method}
