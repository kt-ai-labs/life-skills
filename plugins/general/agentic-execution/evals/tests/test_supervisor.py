import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from evalkit import supervisor
from tests.synth import turn_completed

ROOT = "root-1"


class Clock:
    def __init__(self):
        self.t = 0.0
        self.sleeps = []

    def now(self):
        return self.t

    def sleep(self, s):
        self.sleeps.append(s)
        self.t += s


class SupervisorTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)
        self.cap, self.state, self.audit = self.d / "out.jsonl", self.d / "state.json", self.d / "audit.jsonl"
        self.clock = Clock()

    def tearDown(self):
        self.tmp.cleanup()

    def append(self, *events, partial: str = ""):
        with self.cap.open("a") as f:
            for e in events:
                f.write(json.dumps({"observed_monotonic": 1.0, "event": e}) + "\n")
            f.write(partial)

    def wait(self, **kw):
        kw.setdefault("deadline_s", 10)
        return supervisor.wait_for_material(self.cap, self.state, root_thread=ROOT, audit_path=self.audit,
                                            clock=self.clock.now, sleep=self.clock.sleep, **kw)

    def test_liveness_only_traffic_never_wakes(self):
        self.append(*[{"method": "item/agentMessage/delta", "params": {}}] * 50)
        r = self.wait(deadline_s=5)
        self.assertEqual(r["status"], "deadline")
        self.assertEqual(r["counters"]["liveness_only"], 50)
        self.assertEqual(r["counters"]["material_returned"], 0)

    def test_deadline_bounds_the_backlog_and_preserves_unread_events(self):
        self.append(*[{"method": "item/agentMessage/delta"}] * 5, turn_completed(ROOT, "t1"))
        read_new = supervisor._read_new

        def growing_backlog(capture, cursor):
            for record in read_new(capture, cursor):
                self.clock.t += 0.5
                yield record

        with patch.object(supervisor, "_read_new", side_effect=growing_backlog):
            result = self.wait(deadline_s=1)
        self.assertEqual(result["status"], "deadline")
        self.assertEqual(result["counters"]["liveness_only"], 1)
        result = self.wait()
        self.assertEqual(result["event"]["event_key"][2], "t1")
        self.assertEqual(result["counters"]["liveness_only"], 5)

    def test_returns_on_root_terminal_and_continues_after(self):
        self.append({"method": "item/agentMessage/delta"}, turn_completed(ROOT, "t1"), {"method": "item/agentMessage/delta"}, turn_completed(ROOT, "t2"))
        r1 = self.wait()
        self.assertEqual((r1["status"], r1["event"]["class"]["reason"]), ("material", "root_turn_terminal"))
        r2 = self.wait()  # cursor persisted: next material event, not the first again
        self.assertEqual(r2["event"]["event_key"][2], "t2")
        self.assertEqual(self.wait(deadline_s=2)["status"], "deadline")

    def test_duplicates_returned_once_and_late_flagged(self):
        self.append(turn_completed(ROOT, "t1"), turn_completed(ROOT, "t1"))
        first = self.wait()
        self.assertEqual(first["status"], "material")
        self.assertFalse(first["event"]["late_or_out_of_order"])
        r = self.wait(deadline_s=2)
        self.assertEqual(r["status"], "deadline")
        self.assertEqual(r["counters"]["duplicates"], 1)
        self.append(turn_completed(ROOT, "t1", status="failed"))  # a conflicting terminal for an already returned turn
        late = self.wait()
        self.assertEqual(late["status"], "material")
        self.assertTrue(late["event"]["late_or_out_of_order"])

    def test_root_terminal_held_while_children_pending_then_continuation(self):
        started = lambda thread, turn: {"method": "turn/started", "params": {"threadId": thread, "turn": {"id": turn}}}
        self.append(started(ROOT, "t1"), started("child-1", "c1"), turn_completed(ROOT, "t1"))
        r = self.wait(deadline_s=3, hold_while_children_pending=True)
        self.assertEqual(r["status"], "deadline")  # held, not returned: the observation of a continuation is not ended
        self.assertEqual(r["pending_child_threads"], ["child-1"])
        self.assertEqual(r["held_root_terminals"][0]["turn"], "t1")
        self.append(turn_completed("child-1", "c1"), started(ROOT, "t2"), turn_completed(ROOT, "t2"))
        r = self.wait(hold_while_children_pending=True)
        self.assertEqual(r["event"]["event_key"][2], "t2")
        self.assertEqual([h["turn"] for h in r["event"]["held_root_terminals_before"]], ["t1"])
        self.assertEqual(r["pending_child_threads"], [])
        self.assertEqual(sum(1 for l in self.audit.read_text().splitlines() if '"root_terminal_held"' in l), 1)
        # without holding, the same root terminal returns at once (the earlier, ending behavior stays available)
        self.append(started(ROOT, "t3"), started("child-2", "c2"), turn_completed(ROOT, "t3"))
        r = self.wait()
        self.assertEqual((r["event"]["event_key"][2], r["pending_child_threads"]), ("t3", ["child-2"]))

    def test_held_terminal_released_when_children_finish_without_a_continuation(self):
        started = lambda thread, turn: {"method": "turn/started", "params": {"threadId": thread, "turn": {"id": turn}}}
        self.append(started(ROOT, "t1"), started("child-1", "c1"), turn_completed(ROOT, "t1"))
        r = self.wait(deadline_s=3, hold_while_children_pending=True, hold_release_s=1)
        self.assertEqual(r["status"], "deadline")  # never released while a child is pending
        self.append(turn_completed("child-1", "c1"))  # the child finishes; no continuation follows
        r = self.wait(deadline_s=30, hold_while_children_pending=True, hold_release_s=2)
        self.assertEqual(r["status"], "held_released")
        self.assertEqual([h["turn"] for h in r["released_root_terminals"]], ["t1"])
        self.assertEqual(r["held_root_terminals"], [])
        r = self.wait(deadline_s=1, hold_while_children_pending=True, hold_release_s=0.5)
        self.assertEqual(r["status"], "deadline")  # released once: not reported again
        # a replayed start of an ended turn neither re-activates the root nor counts twice
        self.append(started(ROOT, "t1"), started("child-1", "c1"))
        r = self.wait(deadline_s=1)
        self.assertEqual((r["root_turn_active"], r["pending_child_threads"]), (None, []))
        self.assertGreaterEqual(r["counters"]["duplicates"], 2)

    def test_failed_root_terminal_is_never_held(self):
        started = lambda thread, turn: {"method": "turn/started", "params": {"threadId": thread, "turn": {"id": turn}}}
        self.append(started(ROOT, "t1"), started("child-1", "c1"), turn_completed(ROOT, "t1", status="failed"))
        r = self.wait(hold_while_children_pending=True)
        self.assertEqual(r["event"]["class"].get("status"), "failed")

    def test_child_terminal_not_material_unless_configured(self):
        self.append(turn_completed("child-1", "k1"))
        r = self.wait(deadline_s=2)
        self.assertEqual((r["status"], r["counters"]["child_terminals"]), ("deadline", 1))
        self.state.unlink()
        r = self.wait(child_completion_material=True)
        self.assertEqual(r["event"]["class"]["reason"], "child_turn_terminal")

    def test_server_request_and_error_are_material(self):
        self.append({"id": 7, "method": "item/tool/requestUserInput", "params": {}})
        self.assertEqual(self.wait()["event"]["class"]["reason"], "server_request")
        self.append({"method": "error", "params": {"threadId": ROOT, "turnId": "t1", "error": {"message": "x"}}})
        self.assertEqual(self.wait()["event"]["class"]["reason"], "error_notification")

    def test_truncated_tail_waits_for_completion_and_malformed_is_counted(self):
        self.append({"method": "x/liveness"}, partial='{"observed_monotonic": 1, "event": {"method": "turn/comp')
        r = self.wait(deadline_s=2)
        self.assertEqual(r["status"], "deadline")  # incomplete line not consumed
        with self.cap.open("a") as f:
            f.write('leted", "params": {"threadId": "root-1", "turn": {"id": "t9", "status": "completed"}}}}\n')
            f.write("not json\n")
        r = self.wait()
        self.assertEqual(r["event"]["event_key"][2], "t9")
        r = self.wait(deadline_s=1)
        self.assertEqual(r["counters"]["malformed"], 1)  # complete garbage line: counted once, never silently skipped
        self.assertEqual(supervisor.Cursor(self.state).malformed, 1)

    def test_capture_end_cancel_and_missing_file(self):
        marker = self.d / "ended"
        self.assertEqual(self.wait(deadline_s=1)["status"], "deadline")  # capture absent: not an end
        marker.write_text("")
        self.assertEqual(self.wait(ended_marker=marker)["status"], "capture_ended")
        self.state.unlink(missing_ok=True)
        self.append({"method": "item/agentMessage/delta"})
        self.assertEqual(self.wait(cancel=lambda: True)["status"], "cancelled")

    def test_material_flushed_before_end_marker_is_not_lost(self):
        marker = self.d / "ended"
        self.append(turn_completed(ROOT, "t1"))
        marker.write_text("")
        self.assertEqual(self.wait(ended_marker=marker)["status"], "material")
        self.assertEqual(self.wait(ended_marker=marker)["status"], "capture_ended")

    def test_audit_trail_records_every_return(self):
        self.append(turn_completed(ROOT, "t1"))
        self.wait()
        self.wait(deadline_s=1)
        ops = [json.loads(l)["op"] for l in self.audit.read_text().splitlines()]
        self.assertEqual(ops, ["wait_start", "wait_return", "wait_start", "wait_return"])

    def test_unsupported_state_schema(self):
        self.state.write_text(json.dumps({"schema": "other"}))
        from evalkit.util import EvalKitError
        with self.assertRaises(EvalKitError):
            self.wait()


if __name__ == "__main__":
    unittest.main()
