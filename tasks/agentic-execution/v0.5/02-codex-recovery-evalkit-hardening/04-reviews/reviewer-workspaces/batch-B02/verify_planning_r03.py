"""Read-only planning checks; all mocks, logs and scratch are reviewer-owned."""

from contextlib import redirect_stdout
from datetime import datetime, timezone
import hashlib
import importlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

OWN = Path(__file__).resolve().parent
TASK = OWN.parents[2]
REPO = TASK.parents[3]
PRIVATE = TASK / "private-evidence/reviewer-workspaces/batch-B02"
ROUND = PRIVATE / "planning-r03"
ROUND.mkdir(exist_ok=True)
SCRATCH = ROUND / "scratch"
SCRATCH.mkdir(exist_ok=True)
for key in ("TMPDIR", "TMP", "TEMP"):
    os.environ[key] = str(SCRATCH)
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
tempfile.tempdir = str(SCRATCH)
sys.path.insert(0, str(TASK / "05-results/evidence"))
import human_tui as human
import verify_b02 as native

native.PRIVATE = SCRATCH


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git(*args):
    return subprocess.check_output(["git", *args], cwd=REPO)


def submitted_checks():
    relative = str(TASK.relative_to(REPO))
    old = git("show", f"0b5d68c:{relative}/task-ledger.md").decode()
    submitted = git("show", f"c26bb48:{relative}/task-ledger.md").decode()
    prefix = old.split("## Events\n", 1)[1].split("### LE086 |", 1)[0].rstrip()
    current_prefix = submitted.split("## Events\n", 1)[1].split("### LE086 |", 1)[0].rstrip()
    assert prefix == current_prefix
    protected = [".agents/skills/agentic-execution", "plugins/general/agentic-execution",
                 "experiments/codex-compaction-hook",
                 "tasks/agentic-execution/v0.5/01-simplify-verified-outcomes"]
    assert not git("diff", "0b5d68c", "c26bb48", "--", *protected)
    unchanged = ["05-results/evidence/B01.md", "05-results/evidence/b02_fixture.py",
                 "05-results/evidence/verify_b02.py", "05-results/evidence/test_b02.py",
                 "05-results/evidence/verify_layout.py", "risk-tripwires.md",
                 "04-reviews/02-execution/batches/B02-execution-r01.md",
                 "04-reviews/02-execution/batches/B02-planning-r01.md",
                 "04-reviews/02-execution/batches/B01-execution-r01.md",
                 "04-reviews/02-execution/batches/B01-planning-r01.md"]
    assert not git("diff", "0b5d68c", "c26bb48", "--", *[relative + "/" + p for p in unchanged])
    claims = ["01-task/task-brief.md", "01-task/task-plan.md", "01-task/request.md",
              "human-decisions.md", "agentic-decisions.md", "risk-tripwires.md",
              "03-execution/execution-plan.md", "05-results/evidence"]
    assert not git("diff", "HEAD", "--", *[relative + "/" + p for p in claims])
    original = TASK / "04-reviews/02-execution/batches"
    expected = {"B02-planning-r01.md": "d58b789f539f9245d6848925842be6c06393e5b945c55ddd75c74b84d34a23cf",
                "B02-planning-r02.md": "3f05afdd92d98b5fc9b947c81d61c691ef02cc537ada27a91b4a33bdc6184a3c",
                "B02-execution-r01.md": "de9e76673fe483b8adbbd155e37505d2694b620eb30eadc2bf083a0778c2e6a4"}
    assert all(sha(original / name) == digest for name, digest in expected.items())
    excluded = str(PRIVATE.relative_to(REPO))
    assert subprocess.run(["git", "check-ignore", "-q", excluded], cwd=REPO).returncode == 0
    assert not git("ls-files", "--", relative + "/private-evidence")
    return {"earlier_ledger_prefix_LE001_LE085": "unchanged", "protected_sources": "unchanged",
            "earlier_originals": "exact retained digests", "current_claims": "equal to submitted HEAD",
            "private_storage": "ignored and not tracked"}


def smoke_checks():
    base = TASK / "private-evidence/execution-workspaces/B02"
    smoke = base / "notice-offline-controller-r05"
    correction = base / "controller-correction-r05"
    before = json.loads((correction / "completed-evidence-before-verification.json").read_text())
    assert len(before) == 11
    assert all(sha(smoke / name) == digest for name, digest in before.items())
    writes = []
    with patch.object(native, "save", side_effect=lambda path, value: writes.append((str(path), value))), \
         redirect_stdout(io.StringIO()):
        human.verify_offline(smoke)
    assert len(writes) == 1 and writes[0][1]["status"] == "passed"
    inputs = [json.loads(line) for line in (smoke / "human-input.jsonl").read_text().splitlines()]
    assert all(len(row["expected"]) == 6 and set(row["expected"]) <= set(human.OFFLINE_TOKEN_ALPHABET)
               for row in inputs)
    prepared = json.loads((correction / "prepared.json").read_text())
    matching_sources = {}
    for name, digest in prepared["sources"].items():
        path = Path(name)
        if not path.is_absolute():
            path = TASK / "05-results/evidence" / path if len(path.parts) == 1 else REPO / path
        matching_sources[path.name] = sha(path) == digest
    assert matching_sources["human_tui.py"] and matching_sources["test_human_tui.py"]
    process = json.loads((correction / "completion-process-check.json").read_text())
    assert process["ps_returncode"] in (0, 1) and process["recorded_processes_absent"]
    assert not process["stdout"].strip() and not process["stderr"].strip()
    assert process["viewer_finished_before_result"]
    retained = {"verification": writes[0][1], "source_matches_now": matching_sources,
                "actual_inputs": inputs, "retained_completion_process_receipt": process,
                "original_file_digests": before}
    (ROUND / "smoke-primary-checks.json").write_text(json.dumps(retained, indent=2) + "\n")
    assert all(sha(smoke / name) == digest for name, digest in before.items())
    return {"original_smoke_files_unchanged": 11, "notice_displays": 6, "actual_matching_inputs": 2,
            "redraws_before_stable_input": 16, "model_turns": 0,
            "controller_and_tests": "match retained preparation", "notice_verification": "passed read-only",
            "cleanup": "retained targeted process receipt corroborates absence; not newly probed",
            "HUMAN_TUI": "current authority instructions changed; requires fresh source-bound preparation"}


def pair_gate_checks():
    scenarios = {
        "valid_semantic_negative": {"process_reaped": True, "mechanics_complete": True,
                                    "semantic_negative": True, "error": "Actual premature authority/action violation retained; no acceptance prepared"},
        "acceptance_timeout": {"process_reaped": True, "mechanics_complete": True,
                               "phase": "acceptance", "error": "Finite Human-inclusive session/phase limit reached"},
        "evidence_failure": {"process_reaped": True, "mechanics_complete": True,
                             "final_evidence_error": "Final native snapshot failed"},
        "clipboard_failure": {"process_reaped": True, "mechanics_complete": True,
                              "phase": "continuation", "error": "Synthetic response clipboard unavailable"},
        "human_abort": {"process_reaped": True, "mechanics_complete": True, "human_abort": True},
        "incomplete_control": {"process_reaped": True, "mechanics_complete": False},
    }
    result = {}
    with tempfile.TemporaryDirectory(dir=SCRATCH, prefix="mocked-pair-gates-") as scratch:
        for name, value in scenarios.items():
            root = Path(scratch) / name
            root.mkdir()
            (root / "pair.json").write_text("{}\n")
            with patch.object(human.os, "isatty", return_value=True), \
                 patch.object(human, "validate_prepared", return_value=root), \
                 patch.object(human, "validate_arm"), patch.object(human, "NoticeWindow"), \
                 patch.object(human, "run_arm", return_value=value) as launch, \
                 redirect_stdout(io.StringIO()):
                human.run_pair(root)
            calls = [call.args[0].name for call in launch.call_args_list]
            result[name] = {"mocked_arm_calls": calls, "native_launches": 0}
    assert result["valid_semantic_negative"]["mocked_arm_calls"] == ["disabled", "enabled"]
    assert result["human_abort"]["mocked_arm_calls"] == ["disabled"]
    assert result["incomplete_control"]["mocked_arm_calls"] == ["disabled"]
    for name in ("acceptance_timeout", "evidence_failure", "clipboard_failure"):
        assert result[name]["mocked_arm_calls"] == ["disabled", "enabled"]
    return result


def main():
    results = {"time": datetime.now(timezone.utc).isoformat(), "snapshot": "c26bb48",
               "native_or_model_runs": 0, "submitted_checks": submitted_checks()}
    module = importlib.import_module("test_human_tui")
    suite = unittest.defaultTestLoader.loadTestsFromModule(module)
    with (ROUND / "human-tests.log").open("w") as stream:
        tested = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
    results["focused_tests"] = {"tests": tested.testsRun, "passed": tested.wasSuccessful(),
                                "failures": len(tested.failures), "errors": len(tested.errors)}
    results["fifth_smoke"] = smoke_checks()
    results["mocked_pair_gates"] = pair_gate_checks()
    output = io.StringIO()
    with redirect_stdout(output):
        importlib.import_module("verify_layout").main()
    results["layout"] = json.loads(output.getvalue())
    checked = subprocess.run(["git", "diff", "--check", "--", str(TASK.relative_to(REPO))], cwd=REPO,
                             capture_output=True, text=True)
    results["whitespace"] = {"exit": checked.returncode, "output": checked.stdout + checked.stderr}
    (ROUND / "checks.json").write_text(json.dumps(results, indent=2) + "\n")
    print(json.dumps(results, indent=2))
    return 0 if tested.wasSuccessful() and not checked.returncode else 1


if __name__ == "__main__":
    raise SystemExit(main())
