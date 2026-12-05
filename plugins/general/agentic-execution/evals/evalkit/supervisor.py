"""Deterministic material-event supervision (KR02, KR04: waiting).

A model-driven Controller should not burn inference on liveness-only notifications. ``wait_for_material``
follows the protected App Server output capture *below* model reasoning and returns only when a
material event occurs, a deadline passes, the capture ends, or cancellation is requested. It is
deterministic, restartable (durable cursor) and auditable. It never starts or steers a session.

Semantics
* Material: root turn terminal, any server request (human input/approval), an error notification, and
  optionally child terminals (see ``events.classify_protocol_event``). Everything else is counted as
  liveness-only and never returned.
* Duplicates (same ``event_key``) and re-observed material events are returned once; late/out-of-order
  events are accepted and flagged when a root terminal for the same turn was already returned.
* A truncated final line (live writer) is not consumed until it is complete; malformed complete lines
  are counted and reported, never silently skipped.
* ``capture_ended`` means the collector declared the end (marker file) and no unread material remains;
  an absent marker never implies the run is finished.
* Pending work is tracked from the capture itself: child threads with an open turn (or last status
  ``active``) are *pending child operations*. Every result reports them. With ``hold_while_children_pending``
  a *successfully completed* root turn that ends while children are pending is **held** (recorded, audited,
  reported later) instead of returned, so the waiter does not end the observation of an automatic
  continuation; failed/interrupted root turns, errors and server requests are always returned. If no
  continuation arrives, the waiter returns at the deadline with the held turns and pending children: that
  is the measured capability limit, not a solved wake. With ``hold_release_s``, held turns are returned
  earlier (status ``held_released``) once no child is pending, no root turn is active and no new event has
  arrived for that many seconds.
* Deadlines are supervisory: returning at a deadline never interrupts, stops or changes the session.
"""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any, Callable

from . import events
from .util import EvalKitError, SCHEMA_VERSION, utc_now, write_json

STATE_SCHEMA = "ae-eval-supervisor-state/2"


class Cursor:
    """Durable read position + de-duplication state for one capture file."""

    def __init__(self, state_path: Path) -> None:
        self.path = Path(state_path)
        self.offset = 0
        self.line = 0
        self.seen: set[str] = set()
        self.returned_terminals: set[str] = set()
        self.liveness_only = 0
        self.material_returned = 0
        self.child_terminals = 0
        self.other = 0
        self.malformed = 0
        self.duplicates = 0
        self.turns = events.TurnState()
        self.held: list[dict[str, Any]] = []  # held root terminals not yet reported
        self.held_total = 0
        if self.path.exists():
            s = json.loads(self.path.read_text(encoding="utf-8"))
            if s.get("schema") != STATE_SCHEMA:
                raise EvalKitError("unsupported supervisor state schema")
            self.offset, self.line = s["offset"], s["line"]
            self.seen = set(s["seen"])
            self.returned_terminals = set(s["returned_terminals"])
            for k in ("liveness_only", "material_returned", "child_terminals", "other", "malformed", "duplicates", "held", "held_total"):
                setattr(self, k, s[k])
            self.turns = events.TurnState(s["root_active"], s["children"], set(s.get("ended", [])))

    def save(self) -> None:
        write_json(self.path, {"schema": STATE_SCHEMA, "offset": self.offset, "line": self.line, "seen": sorted(self.seen),
                               "returned_terminals": sorted(self.returned_terminals, key=str), "liveness_only": self.liveness_only,
                               "material_returned": self.material_returned, "child_terminals": self.child_terminals,
                               "other": self.other, "malformed": self.malformed, "duplicates": self.duplicates,
                               "children": self.turns.children, "root_active": self.turns.root_active, "held": self.held,
                               "held_total": self.held_total, "ended": sorted(self.turns.ended)}, private=True)

    def counters(self) -> dict[str, int]:
        return {k: getattr(self, k) for k in ("liveness_only", "material_returned", "child_terminals", "other", "malformed", "duplicates",
                                               "held_total")}

    def pending(self) -> dict[str, Any]:
        return {"pending_child_threads": self.turns.pending_children(), "root_turn_active": self.turns.root_active,
                "held_root_terminals": list(self.held)}


def _audit(path: Path | None, record: dict[str, Any]) -> None:
    if path is None:
        return
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "ab") as f:
        f.write((json.dumps({"utc": utc_now(), **record}, separators=(",", ":")) + "\n").encode())
        f.flush()


def _read_new(capture: Path, cursor: Cursor):
    """Yield (event_record, line_no, end_offset) for complete new lines; stops at an incomplete tail."""
    with open(capture, "rb") as f:
        f.seek(cursor.offset)
        pos = cursor.offset
        line = cursor.line
        while True:
            raw = f.readline()
            if not raw:
                return
            if not raw.endswith(b"\n"):
                return  # truncated tail from a live writer: wait for completion
            pos += len(raw)
            line += 1
            yield raw, line, pos


def wait_for_material(capture: Path, state_path: Path, *, root_thread: str | None, deadline_s: float,
                      poll_s: float = 1.0, child_completion_material: bool = False, hold_while_children_pending: bool = False,
                      hold_release_s: float | None = None, ended_marker: Path | None = None, cancel: Callable[[], bool] | None = None,
                      audit_path: Path | None = None, clock: Callable[[], float] = time.monotonic,
                      sleep: Callable[[float], None] = time.sleep) -> dict[str, Any]:
    """Block until a material event, deadline, capture end or cancellation. Returns a structured result."""
    cursor = Cursor(state_path)
    start = clock()
    _audit(audit_path, {"op": "wait_start", "offset": cursor.offset, "deadline_s": deadline_s, "child_material": child_completion_material,
                        "hold_while_children_pending": hold_while_children_pending})
    quiet_since: float | None = None

    def wait_end() -> dict[str, Any] | None:
        waited_s = clock() - start
        if cancel and cancel():
            return {"status": "cancelled"}
        if waited_s >= deadline_s:
            return {"status": "deadline", "waited_s": waited_s,
                    "note": "supervisory deadline only: the session was not interrupted or changed"}
        return None

    while True:
        material = None
        end = None
        if Path(capture).exists():
            for raw, line_no, end_offset in _read_new(Path(capture), cursor):
                end = wait_end()
                if end:
                    break  # leave this row for the next wait, even when liveness keeps arriving
                quiet_since = None
                cursor.offset, cursor.line = end_offset, line_no
                try:
                    rec = json.loads(raw)
                    ev = rec["event"] if isinstance(rec, dict) and "event" in rec else rec
                    if not isinstance(ev, dict):
                        raise ValueError
                except (ValueError, KeyError):
                    cursor.malformed += 1
                    continue
                cls = events.classify_protocol_event(ev, root_thread=root_thread, child_completion_material=child_completion_material)
                key = events.event_key(ev)
                skey = json.dumps(key, default=str) if key else None
                if skey and skey in cursor.seen:
                    cursor.duplicates += 1
                    continue
                if skey and (cls["class"] in ("material", "child_terminal") or key[0] == "turn/started"):
                    cursor.seen.add(skey)
                cursor.turns.track(ev, root_thread)
                if cls["class"] == "liveness_only":
                    cursor.liveness_only += 1
                elif cls["class"] == "child_terminal":
                    cursor.child_terminals += 1
                elif cls["class"] in ("other", "response"):
                    cursor.other += 1
                elif cls["class"] == "material":
                    params = ev.get("params") if isinstance(ev.get("params"), dict) else {}
                    turn = params["turn"].get("id") if isinstance(params.get("turn"), dict) else None
                    if not isinstance(turn, str):
                        turn = None
                    pending_children = cursor.turns.pending_children()
                    if (hold_while_children_pending and cls["reason"] == "root_turn_terminal" and cls.get("status") == "completed"
                            and pending_children):
                        held = {"turn": turn, "line": line_no, "pending_child_threads": pending_children}
                        cursor.held.append(held)
                        cursor.held_total += 1
                        _audit(audit_path, {"op": "root_terminal_held", "line": line_no, "pending_children": len(held["pending_child_threads"])})
                        continue
                    cursor.material_returned += 1
                    late = False
                    if cls["reason"] == "root_turn_terminal" and turn is not None:
                        late = turn in cursor.returned_terminals
                        cursor.returned_terminals.add(turn)
                    material = {"class": cls, "line": line_no, "offset_end": end_offset, "event_key": key, "late_or_out_of_order": late,
                                "observed_monotonic": rec.get("observed_monotonic") if isinstance(rec, dict) else None,
                                "held_root_terminals_before": list(cursor.held)}
                    cursor.held = []
                    break  # return at the first material event; the rest is read by the next wait
            cursor.save()
        if material:
            _audit(audit_path, {"op": "wait_return", "reason": "material", "line": material["line"], "class": material["class"]["reason"]})
            return {"status": "material", "event": material, "counters": cursor.counters(), **cursor.pending()}
        if end:
            _audit(audit_path, {"op": "wait_return", "reason": end["status"]})
            return {**end, "counters": cursor.counters(), **cursor.pending()}
        if hold_release_s is not None and cursor.held and not cursor.turns.pending_children() and not cursor.turns.root_active:
            if quiet_since is None:
                quiet_since = clock()
            elif clock() - quiet_since >= hold_release_s:  # children finished and no continuation followed
                released, cursor.held = list(cursor.held), []
                cursor.save()
                _audit(audit_path, {"op": "wait_return", "reason": "held_released", "held": len(released)})
                return {"status": "held_released", "released_root_terminals": released, "counters": cursor.counters(),
                        **cursor.pending(), "note": "no child pending, no root turn active and no new event for the release period"}
        else:
            quiet_since = None
        if ended_marker is not None and Path(ended_marker).exists():
            # re-read once more so records flushed before the marker are not missed
            more = any(True for _ in _read_new(Path(capture), cursor)) if Path(capture).exists() else False
            if not more:
                _audit(audit_path, {"op": "wait_return", "reason": "capture_ended"})
                return {"status": "capture_ended", "counters": cursor.counters(), **cursor.pending()}
            continue
        end = wait_end()
        if end:
            _audit(audit_path, {"op": "wait_return", "reason": end["status"]})
            return {**end, "counters": cursor.counters(), **cursor.pending()}
        sleep(min(poll_s, max(0.0, deadline_s - (clock() - start))))
