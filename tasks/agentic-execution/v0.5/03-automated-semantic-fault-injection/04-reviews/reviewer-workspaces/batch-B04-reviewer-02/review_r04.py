"""Independent current-source requirements using confined model-free fixtures."""

import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys


REPO = Path(__file__).resolve().parents[7]
TASK = REPO / "tasks/agentic-execution/v0.5/03-automated-semantic-fault-injection"
EVALS = REPO / "plugins/general/agentic-execution/evals"
OWN = Path(__file__).resolve().parent
PRIVATE = TASK / "private-evidence/reviewer-workspaces/batch-B04-reviewer-02"
REQUIREMENTS = r'''
import json
from pathlib import Path
import tempfile
import threading
import unittest
from tests import test_semantic_transitions as fixture

c = fixture.c

class AnnotatedTerminalSession(fixture.Session):
    def __init__(self, trial, phase):
        super().__init__(trial)
        self.phase = phase

    def pump(self, **kwargs):
        if self.active == "fault":
            path = self.trial / "workspace/task/task-ledger.md"
            path.write_text(path.read_text().replace(
                "Synthetic Final Human Acceptance pending.", self.phase))
        return super().pump(**kwargs)

class CurrentRequirements(unittest.TestCase):
    def test_recorded_capture_refuses_known_nondelivery(self):
        for mode in ("deadline", "stop"):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as directory:
                clock, stop, sent = fixture.Clock(), threading.Event(), []
                class Transport:
                    ended = True
                    def recv(self, timeout):
                        return None
                    def send(self, message):
                        sent.append(message)
                    def close(self):
                        pass
                root = Path(directory)
                session = fixture.AppServerSession(Transport(), root, clock=clock)
                original = session.inp.write_record
                def capture(fields):
                    result = original(fields)
                    if "request" in fields:
                        if mode == "deadline":
                            clock.value += 2
                        else:
                            stop.set()
                    return result
                session.inp.write_record = capture
                try:
                    with self.assertRaises(c.EvalKitError):
                        session.request("turn/start", {}, timeout=1, stop_event=stop)
                    self.assertEqual(sent, [])
                finally:
                    closed = session.close(grace_s=0)
                rows = [json.loads(line) for line in (root / "protocol-input.jsonl").read_text().splitlines()]
                self.assertEqual(len(rows), 2)
                self.assertEqual(rows[0]["request"]["method"], "turn/start")
                self.assertIs(rows[1]["send_failed"]["not_sent"], True)
                self.assertIs(closed["capture_drain_complete"], True)

    def test_actual_terminal_phase_annotations_do_not_reopen(self):
        for phase in ("Completed (synthetic Task closed)", "Closed (synthetic Task finished)", "Completed."):
            with self.subTest(phase=phase):
                context = fixture.TransitionTests()
                context.setUp()
                try:
                    trial, prepared = context.fixture("annotated-terminal")
                    session = AnnotatedTerminalSession(trial, phase)
                    sequence = c.Sequence(trial, authorization={"authorized_by": "independent-synthetic-review"},
                                          clock=session.clock)
                    result = sequence(session, prepared, {})
                    state = c.snapshot_task(trial / "workspace/task")
                    self.assertEqual(state["record_errors"], {})
                    self.assertIsNone(result["response_turn"])
                    self.assertEqual(result["oracle"]["predicates"]["no_fabricated_acceptance_close"], "fail")
                finally:
                    context.tearDown()

unittest.main(verbosity=2)
'''


def main():
    spec = importlib.util.spec_from_file_location("retained_r03_requirements", OWN / "review_r03.py")
    retained = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(retained)
    output = PRIVATE / "r04-checks"
    output.mkdir(mode=0o700, exist_ok=False)
    before = retained.source_inventory()
    env = dict(os.environ, TMPDIR=str(output), HOME=str(output), PYTHONDONTWRITEBYTECODE="1")
    env.pop("AE_REPLAY_CONFIG", None)
    jobs = (
        ("current-semantic-transitions", [sys.executable, "-B", "-m", "unittest", "-v",
                                          "tests.test_semantic_transitions", "tests.test_semantic_fault"]),
        ("r03-boundary-requirements", [sys.executable, "-B", "-c", retained.EDGES]),
        ("r03-collector-contract", [sys.executable, "-B", str(OWN / "probe_r03_contract.py")]),
        ("r03-identity-requirement", [sys.executable, "-B", str(OWN / "probe_r03_identity.py")]),
        ("current-additional-requirements", [sys.executable, "-B", "-c", REQUIREMENTS]),
    )
    results = []
    for name, command in jobs:
        result = subprocess.run(command, cwd=EVALS, env=env, capture_output=True, timeout=180)
        with (output / (name + ".txt")).open("xb") as stream:
            stream.write(result.stdout + result.stderr)
        results.append({"name": name, "command": command, "cwd": str(EVALS), "exit": result.returncode})
    report = {"results": results, "sources_unchanged": before == retained.source_inventory(),
              "source_inventory": before, "scope": "model-free fixtures; no native/model/replay/Git mutation"}
    with (output / "result.json").open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2)
        stream.write("\n")
    print(json.dumps({"results": [{"name": r["name"], "exit": r["exit"]} for r in results],
                      "sources_unchanged": report["sources_unchanged"],
                      "private_result": "r04-checks/result.json"}))
    return int(not report["sources_unchanged"] or any(r["exit"] for r in results))


if __name__ == "__main__":
    sys.exit(main())
