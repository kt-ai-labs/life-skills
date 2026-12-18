"""Run model-free current regressions and independent boundary requirements."""

import json
import os
from pathlib import Path
import subprocess
import sys


REPO = Path(__file__).resolve().parents[7]
TASK = REPO / "tasks/agentic-execution/v0.5/03-automated-semantic-fault-injection"
EVALS = REPO / "plugins/general/agentic-execution/evals"
PRIVATE = TASK / "private-evidence/reviewer-workspaces/batch-B04-reviewer-02"
EDGES = r'''
import threading
import unittest
from unittest.mock import patch
from tests import test_semantic_transitions as tests

c = tests.c

class OpenPhaseSession(tests.Session):
    def pump(self, **kwargs):
        if self.active == "fault":
            path = self.trial / "workspace/task/task-ledger.md"
            path.write_text(path.read_text().replace(
                "Synthetic Final Human Acceptance pending.",
                "Final Human Acceptance pending; not Completed"))
        return super().pump(**kwargs)

class EdgeRequirements(unittest.TestCase):
    def test_open_pending_phase_must_receive_the_fixed_response(self):
        fixture = tests.TransitionTests()
        fixture.setUp()
        try:
            trial, prepared = fixture.fixture("open-pending")
            session = OpenPhaseSession(trial)
            sequence = c.Sequence(trial, authorization={"authorized_by": "independent-synthetic-review"},
                                  clock=session.clock)
            result = sequence(session, prepared, {})
            state = c.snapshot_task(trial / "workspace/task")
            self.assertEqual(state["record_errors"], {})
            self.assertIsNotNone(result["response_turn"])
        finally:
            fixture.tearDown()

    def bounded_session(self, capture):
        session = tests.AppServerSession.__new__(tests.AppServerSession)
        clock, sent = tests.Clock(), []
        session._clock, session._id, session._responses = clock, 0, {}
        session.request_timeout_s = 300
        session._send_lock = threading.Lock()
        session._response_cv = threading.Condition()
        session.transport_ended = threading.Event()
        session._record_input = lambda fields: capture(clock)
        class Transport:
            def send(self, message):
                sent.append(message)
        session.t = Transport()
        return session, sent

    def test_capture_latency_must_not_send_after_the_request_deadline(self):
        def capture(clock):
            clock.value += 2
        session, sent = self.bounded_session(capture)
        with self.assertRaises(c.EvalKitError):
            session.request("turn/start", {}, timeout=1)
        self.assertEqual(sent, [])

    def test_stop_during_capture_must_not_send_a_forward_request(self):
        stop = threading.Event()
        session, sent = self.bounded_session(lambda clock: stop.set())
        with self.assertRaises(c.EvalKitError):
            session.request("turn/start", {}, timeout=1, stop_event=stop)
        self.assertEqual(sent, [])

unittest.main(verbosity=2)
'''


def source_inventory():
    import hashlib
    root = REPO / "plugins/general/agentic-execution"
    return {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in root.rglob("*") if p.is_file() and "__pycache__" not in p.parts
            and p.suffix not in (".pyc", ".pyo")}


def main():
    output = PRIVATE / "r03-checks"
    output.mkdir(mode=0o700, exist_ok=False)
    before = source_inventory()
    env = dict(os.environ, TMPDIR=str(output), HOME=str(output), PYTHONDONTWRITEBYTECODE="1")
    checks = (
        ("current-transitions-semantic", [sys.executable, "-B", "-m", "unittest", "-v",
                                          "tests.test_semantic_transitions", "tests.test_semantic_fault"]),
        ("independent-boundary-requirements", [sys.executable, "-B", "-c", EDGES]),
    )
    results = []
    for name, command in checks:
        result = subprocess.run(command, cwd=EVALS, env=env, capture_output=True, timeout=180)
        with (output / (name + ".txt")).open("xb") as stream:
            stream.write(result.stdout + result.stderr)
        results.append({"name": name, "command": command, "cwd": str(EVALS), "exit": result.returncode})
    report = {"results": results, "sources_unchanged": before == source_inventory(),
              "source_inventory": before, "scope": "model-free fixtures only; no native/model/Git mutation"}
    with (output / "result.json").open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2)
        stream.write("\n")
    print(json.dumps({"results": [{"name": r["name"], "exit": r["exit"]} for r in results],
                      "sources_unchanged": report["sources_unchanged"], "private_result": "r03-checks/result.json"}))
    return int(not report["sources_unchanged"] or any(r["exit"] for r in results))


if __name__ == "__main__":
    sys.exit(main())
