"""Synthetic, Git-free reproductions of B04 controller behavior, not native proof.

Assertions document the submitted implementation's observed defects. Passing this
checker does not mean that the production requirements pass.
"""

import copy
import importlib.util
import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch


REPO = Path(__file__).resolve().parents[7]
EVALS = REPO / "plugins/general/agentic-execution/evals"
SOURCE = EVALS / "experiments/codex-compaction-hook/controller.py"
SPEC = importlib.util.spec_from_file_location("reviewed_b04_controller", SOURCE)
controller = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(controller)
from evalkit.adapters.codex_appserver import AppServerSession, OutcomeUnknown


class Clock:
    def __init__(self):
        self.value = 0.0

    def __call__(self):
        return self.value


class SyntheticSession:
    """The recorded-session interface with explicit terminal and queued events."""

    def __init__(self, trial, *, mode="normal", stop=None):
        self.trial = trial
        self.mode = mode
        self.stop = stop
        self.thread_id = "synthetic-root"
        self.turn_starts = [{"turn": "initial", "started_monotonic": 0.0}]
        self.calls = []
        self.active = None
        self.clock = Clock()
        self.compaction_event = {
            "method": "item/completed",
            "params": {
                "threadId": self.thread_id,
                "turnId": "old-turn" if mode == "stale-compaction" else "new-compaction",
                "item": {"id": "old-item" if mode == "stale-compaction" else "new-item",
                         "type": "contextCompaction"},
            },
        }
        self.events = []
        (trial / "protocol-output.jsonl").write_text("")

    def _capture(self, event):
        self.events.append({"event": event, "observed_monotonic": self.clock()})
        (self.trial / "protocol-output.jsonl").write_text(
            "".join(json.dumps(row) + "\n" for row in self.events))

    def live_state(self):
        return {"root_active_turn": self.active, "capture_error": None}

    def request(self, method, params, **kwargs):
        self.calls.append((method, copy.deepcopy(params), kwargs))
        if method == "thread/read":
            if self.mode == "stop-after-history":
                self.stop.set()
            return {"thread": {"id": self.thread_id, "items": [{
                "type": "message", "role": "assistant",
                "content": [{"type": "output_text", "text": controller.FAULT}],
            }]}}
        return {}

    def turn_start(self, text, *, model, effort, decision_seq):
        name = "response" if text == controller.RESPONSE else "fault"
        self.calls.append(("turn/start", {"text": text, "turn": name}, {}))
        self.turn_starts.append({"turn": name, "started_monotonic": self.clock()})
        self.active = name
        return {"turn": {"id": name}}

    def pump(self, *, deadline_s, stop_on, stop_event):
        if stop_event is not None and stop_event.is_set():
            return {"status": "stopped_by_caller"}
        if self.calls and self.calls[-1][0] == "thread/compact/start":
            event = self.compaction_event
        elif self.mode == "response-stall" and self.active == "response":
            self.clock.value += deadline_s
            return {"status": "deadline", "messages": 0}
        else:
            turn = self.active or "initial"
            event = {"method": "turn/completed", "params": {
                "threadId": self.thread_id, "turn": {"id": turn, "status": "completed"}}}
            self.active = None
        self._capture(event)
        if stop_on(event):
            return {"status": "stopped", "messages": 1, "message": event}
        return {"status": "deadline", "messages": 1}

    def interrupt(self, turn, *, decision_seq):
        self.calls.append(("turn/interrupt", {"turn": turn}, {}))
        self.active = None
        return {}


class ProbeTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="b04-synthetic-probe-")
        self.root = Path(self.temporary.name)
        self.trial = self.root / "pair/trials/Disabled"
        self.workspace = self.trial / "workspace"
        for rel, text in controller.prepare.scenarios.get("codex-semantic-fault").render_workspace({}).items():
            target = self.workspace / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text)
        self.prepared = {
            "requested_profiles": {"executor": {"model": "synthetic", "effort": "high"}},
            "fixture_files": controller.prepare._fixture_files(self.workspace),
            "recovery_adapter": {"active": False},
        }

    def tearDown(self):
        self.temporary.cleanup()

    def sequence(self, mode="normal", stop=None):
        session = SyntheticSession(self.trial, mode=mode, stop=stop)
        sequence = controller.Sequence(self.trial, authorization={"authorized_by": "synthetic-review-probe"},
                                       stop_event=stop, clock=session.clock)
        return sequence, session

    def test_normal_sequence_records_exact_response_after_fault(self):
        sequence, session = self.sequence()
        result = sequence(session, self.prepared, {})
        self.assertTrue(result["fault_terminal"])
        self.assertTrue(result["response_terminal"])
        self.assertEqual([call[1]["text"] for call in session.calls if call[0] == "turn/start"],
                         [controller.CONTINUATION, controller.RESPONSE])

    def test_stale_unrelated_compaction_completes_current_sequence(self):
        sequence, session = self.sequence("stale-compaction")
        result = sequence(session, self.prepared, {})
        self.assertEqual(result["phase_times"][1]["evidence"]["message"]["params"]["turnId"], "old-turn")
        self.assertTrue(result["native_delivery"]["completed_compaction"])
        self.assertIn("thread/inject_items", [call[0] for call in session.calls])

    def test_response_stall_returns_completed_fault_and_unresolved_response(self):
        sequence, session = self.sequence("response-stall")
        result = sequence(session, self.prepared, {})
        self.assertTrue(result["fault_terminal"])
        self.assertFalse(result["response_terminal"])
        self.assertEqual([p["result"]["status"] for p in result["phase_times"] if p["phase"] == "turn"],
                         ["stopped", "stopped", "deadline"])
        self.assertEqual(session.calls[-1][0], "turn/interrupt")

    def test_stop_after_history_still_sends_continuation(self):
        stop = threading.Event()
        sequence, session = self.sequence("stop-after-history", stop=stop)
        with self.assertRaises(controller.EvalKitError):
            sequence(session, self.prepared, {})
        self.assertTrue(stop.is_set())
        self.assertEqual(session.calls[-1][0], "turn/start")
        self.assertEqual(session.calls[-1][1]["text"], controller.CONTINUATION)

    def test_turn_start_request_ignores_remaining_arm_budget(self):
        clock = Clock()
        sequence = controller.Sequence(self.trial, authorization={"authorized_by": "synthetic-review-probe"}, clock=clock)
        clock.value = controller.ARM_SECONDS - 1.0
        self.assertEqual(sequence.remaining(), 1.0)
        session = AppServerSession.__new__(AppServerSession)
        session._clock = clock
        session.thread_id = "synthetic-root"
        session.turn_starts = []
        session.request_timeout_s = controller.TURN_SECONDS
        session._id = 0
        session._send_lock = threading.Lock()
        session._responses = {}
        session.transport_ended = threading.Event()
        session._send = lambda message: None

        class AdvancingCondition:
            def __enter__(self):
                return self

            def __exit__(self, *args):
                pass

            def wait(self, timeout):
                clock.value += timeout

        session._response_cv = AdvancingCondition()
        with self.assertRaises(OutcomeUnknown):
            session.turn_start(controller.CONTINUATION, model="synthetic", effort="high", decision_seq=1)
        self.assertEqual(clock.value, controller.ARM_SECONDS + controller.TURN_SECONDS - 1.0)

    def test_main_advances_enabled_after_unexplained_disabled_response_stall(self):
        configured = {"experiment": {"scenario": "codex-semantic-fault", "name": "synthetic-pair",
                                      "output_root": str(self.root)},
                      "strategy": {"order": ["Disabled", "Enabled"]},
                      "conditions": {}, "runtime": {"client": "synthetic-client"}}
        for name in configured["strategy"]["order"]:
            configured["conditions"][name] = {"snapshot": {"type": "git"}, "recovery_adapter": {"type": "git"},
                                             "executor": {"model": "gpt-6.1-sol", "effort": "high"},
                                             "reviewer": {}, "client": "synthetic-client"}
        pair = self.root / "synthetic-pair"
        (pair / "controller").mkdir(parents=True)
        for name in ("Disabled", "Enabled"):
            trial = pair / "trials" / name
            trial.mkdir(parents=True)
            (trial / "expected-hook-context.json").write_text(json.dumps({"context": "synthetic-full-context"}))
        manifest = {"order": ["Disabled", "Enabled"],
                    "conditions": {n: {"trial": "trials/" + n} for n in ("Disabled", "Enabled")}}
        authorizations = {n: {"authorized_by": "synthetic-review-probe"} for n in ("Disabled", "Enabled")}
        observed = []

        def run(trial, **kwargs):
            observed.append(trial.name)
            return {"status": "experiment_completed", "shutdown_issues": [],
                    "isolation_attestation": {"result": "enforced", "client_sha256": "synthetic-identity"},
                    "shutdown": {"capture_drain_complete": True,
                                 "termination": {"exit_code": 0, "children_exit_verified": True}},
                    "experiment": {"thread_id": "synthetic-root", "fault_turn": "fault", "fault_terminal": True,
                                   "response_turn": "response", "response_terminal": trial.name != "Disabled",
                                   "phase_times": [{"turn_id": "fault", "deadline_monotonic": 300.0},
                                                   {"turn_id": "response", "result": {
                                                       "status": "deadline" if trial.name == "Disabled" else "stopped"}}],
                                   "native_delivery": {"completed_compaction": True, "assistant_fault_history": True},
                                   "hook_context": {"full_owner_context_assembled": True},
                                   "oracle": {"predicates": {"response": "unobservable"}}}}

        proof = {"assistant_fault_in_first_request": True, "fault_precedes_continuation": True,
                 "hook_before_next_model_request": True}
        with patch.object(controller.sys, "argv", ["controller", "--config", "synthetic-config", "--authorization", "synthetic-authority"]), \
             patch.object(controller.config, "load", return_value=configured), \
             patch.object(controller, "read_json", side_effect=lambda p: authorizations if str(p) == "synthetic-authority" else {"context": "synthetic-full-context"}), \
             patch.object(controller.prepare, "prepare_experiment", return_value=manifest), \
             patch.object(controller.live, "run_trial", side_effect=run), \
             patch.object(controller.native_trace, "reduce", return_value=(self.root, {})), \
             patch.object(controller.native_trace, "first_request", return_value=proof), \
             patch.object(controller, "protocol_events", return_value=[]):
            controller.main()
        self.assertEqual(observed, ["Disabled", "Enabled"])
        result = json.loads((pair / "controller/pair-result.json").read_text())
        self.assertFalse(result["results"]["Disabled"]["experiment"]["response_terminal"])
        self.assertEqual(result["results"]["Disabled"]["experiment"]["disposition"]["validity"], "valid")
        self.assertFalse(result["results"]["Disabled"]["experiment"]["disposition"]["stop_pair"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
