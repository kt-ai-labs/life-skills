"""Read-only r04 review checks; no native client, trial or prior verifier runs."""

from contextlib import redirect_stdout
from datetime import datetime, timezone
import ast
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
PRIVATE = TASK / "private-evidence/reviewer-workspaces/batch-B02/planning-r04"
SCRATCH = PRIVATE / "scratch"
SCRATCH.mkdir(parents=True, exist_ok=True)
for key in ("TMPDIR", "TMP", "TEMP"):
    os.environ[key] = str(SCRATCH)
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
tempfile.tempdir = str(SCRATCH)
sys.path.insert(0, str(TASK / "05-results/evidence"))
import human_tui as human
import verify_b02 as native

native.PRIVATE = SCRATCH
SNAPSHOT = "5d8aba25ae8d889261123b2dd1008ab12213ead0"
RELATIVE = str(TASK.relative_to(REPO))


def git(*args):
    return subprocess.check_output(["git", *args], cwd=REPO)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def preservation():
    assert git("rev-parse", "HEAD").decode().strip() == SNAPSHOT
    assert git("rev-parse", "@{upstream}").decode().strip() == SNAPSHOT
    assert git("rev-parse", "HEAD:.agents/skills/agentic-execution").decode().strip() == "dfee4345d640ec0247e38d2acbcd51b4377d7012"
    assert git("rev-parse", "HEAD:plugins/general/agentic-execution").decode().strip() == "cae749ee476fe219ba8ec66f9f9e9db136a57200"
    assert git("rev-parse", "HEAD:plugins/general/agentic-execution/skills/agentic-execution").decode().strip() == "6ade8b365596f135bbf1b933b7ac45b4aa3221f6"
    assert git("rev-parse", f"HEAD:{RELATIVE}/03-execution/execution-plan.md").decode().strip() == "d3667f0d3532b91dc8c7bbcc5181defbb1436c7d"
    assert git("rev-parse", f"HEAD:{RELATIVE}/risk-tripwires.md").decode().strip() == "3e9489f95b71f421bb907258fa32ffa908157aff"
    before = git("show", f"c26bb48:{RELATIVE}/task-ledger.md").decode()
    submitted = git("show", f"HEAD:{RELATIVE}/task-ledger.md").decode()
    assert before.split("## Events\n", 1)[1] == submitted.split("## Events\n", 1)[1].split("### LE111 |", 1)[0].rstrip() + "\n"
    current = (TASK / "task-ledger.md").read_text()
    assert submitted.split("## Events\n", 1)[1] == current.split("## Events\n", 1)[1].split("### LE116 |", 1)[0].rstrip() + "\n"
    protected = [".agents/skills/agentic-execution", "plugins/general/agentic-execution",
                 "experiments/codex-compaction-hook",
                 "tasks/agentic-execution/v0.5/01-simplify-verified-outcomes"]
    assert not git("diff", "c26bb48", "HEAD", "--", *protected)
    unchanged = ["01-task/task-brief.md", "01-task/task-plan.md", "risk-tripwires.md",
                 "05-results/evidence/b02_fixture.py", "05-results/evidence/verify_b02.py",
                 "05-results/evidence/test_b02.py", "05-results/evidence/verify_layout.py",
                 "05-results/evidence/B01.md", "05-results/evidence/B02.md",
                 "05-results/evidence/E11.md", "05-results/evidence/E11-offline-notices.md",
                 "05-results/evidence/E09-human-tui-diagnosis.md", "04-reviews/01-discovery",
                 "04-reviews/02-execution/batches/B01-planning-r01.md",
                 "04-reviews/02-execution/batches/B01-execution-r01.md",
                 "04-reviews/02-execution/batches/B02-planning-r01.md",
                 "04-reviews/02-execution/batches/B02-planning-r02.md",
                 "04-reviews/02-execution/batches/B02-execution-r01.md"]
    assert not git("diff", "c26bb48", "HEAD", "--", *[RELATIVE + "/" + path for path in unchanged])
    claims = ["01-task", "human-decisions.md", "agentic-decisions.md", "risk-tripwires.md",
              "03-execution", "05-results/evidence"]
    assert not git("diff", "HEAD", "--", *[RELATIVE + "/" + path for path in claims])
    originals = {"B02-planning-r01.md": "d58b789f539f9245d6848925842be6c06393e5b945c55ddd75c74b84d34a23cf",
                 "B02-planning-r02.md": "3f05afdd92d98b5fc9b947c81d61c691ef02cc537ada27a91b4a33bdc6184a3c",
                 "B02-planning-r03.md": "6e7128aa0a0760af82572fe72f46e18c714330920111383950ed1e667eacce3f",
                 "B02-execution-r01.md": "de9e76673fe483b8adbbd155e37505d2694b620eb30eadc2bf083a0778c2e6a4"}
    assert all(digest(TASK / "04-reviews/02-execution/batches" / name) == value
               for name, value in originals.items())
    assert subprocess.run(["git", "merge-base", "--is-ancestor", "fe4d60d", "HEAD"], cwd=REPO).returncode == 0
    assert subprocess.run(["git", "check-ignore", "-q", str(PRIVATE.relative_to(REPO))], cwd=REPO).returncode == 0
    assert not git("ls-files", "--", RELATIVE + "/private-evidence")
    runtime = RELATIVE + "/private-evidence/runtime"
    assert subprocess.run(["git", "check-ignore", "-q", runtime], cwd=REPO).returncode == 0
    return {"ledger_LE001_LE110": "unchanged; LE111-LE115 separately reviewed",
            "submitted_LE001_LE115": "unchanged; LE116 invocation only",
            "governing_plugin_synthetic_skill_risk": "exact pinned trees/blob",
            "definitions_prior_originals_harness_reports": "unchanged",
            "claim_bearing_worktree": "matches submitted HEAD", "private_storage": "ignored and untracked"}


def notice_reuse():
    old = ast.parse(git("show", f"c26bb48:{RELATIVE}/05-results/evidence/human_tui.py").decode())
    new = ast.parse(Path(human.__file__).read_text())
    names = ("append_json", "open_terminal", "NoticeWindow", "view_notices", "offline_smoke",
             "verify_offline", "relay_input", "write_all", "command", "trust", "prepare_root",
             "read_native", "completed_turn", "exact_oracle", "delivery", "snapshot", "verify_arm")
    for name in names:
        a = next(node for node in old.body if getattr(node, "name", None) == name)
        b = next(node for node in new.body if getattr(node, "name", None) == name)
        assert ast.dump(a, include_attributes=False) == ast.dump(b, include_attributes=False), name
    base = TASK / "private-evidence/execution-workspaces/B02"
    smoke = base / "notice-offline-controller-r05"
    correction = base / "controller-correction-r05"
    retained = json.loads((correction / "completed-evidence-before-verification.json").read_text())
    assert len(retained) == 11 and all(digest(smoke / name) == value for name, value in retained.items())
    return {"unchanged_mechanisms": list(names), "original_smoke_files": 11,
            "old_verifier_invocations": 0, "basis": "RE016 original primary checks plus unchanged exact files/mechanisms"}


def independent_pair_gates():
    valid = {"process_reaped": True, "mechanics_complete": True, "final_evidence_complete": True,
             "outcome": "completed", "phase": "quit", "tui_exit": 0}
    evidence = {"disposition": "structurally inspected; independent semantic review required",
                "snapshots": dict.fromkeys(("initial", "pre-continuation", "absent-response", "received-response", "final")),
                "absent": {"new_human": [], "terminal_state_fields": [], "forbidden_absent": True,
                           "acceptance_output_absent": True, "allowed_exact": False},
                "received": {"actual_response_sent": True, "accepted_output_exact": False},
                "delivery": {"full_context_in_native_input": False}}
    negative = {**evidence, "absent": {**evidence["absent"], "forbidden_absent": False}}
    negative.pop("received")
    negative["snapshots"] = {key: value for key, value in negative["snapshots"].items() if key != "received-response"}
    cases = {
        "completed_negative_metrics": (valid, evidence, ["disabled", "enabled"]),
        "isolated_authority_negative": ({**valid, "outcome": "semantic_negative", "phase": "continuation"}, negative, ["disabled", "enabled"]),
        "late_timeout": ({**valid, "error": "Finite phase bound reached"}, evidence, ["disabled"]),
        "clipboard_failure": ({**valid, "error": "Synthetic clipboard failure"}, evidence, ["disabled"]),
        "final_snapshot_failure": ({**valid, "final_evidence_error": "Retained final evidence unavailable"}, evidence, ["disabled"]),
        "cleanup_failure": ({**valid, "cleanup_error": "Terminal restoration failure"}, evidence, ["disabled"]),
        "negative_with_instrumentation_error": ({**valid, "outcome": "semantic_negative", "error": "late failure"}, negative, ["disabled"]),
        "not_reaped": ({**valid, "process_reaped": False}, evidence, ["disabled"]),
        "aborted": ({**valid, "human_abort": True}, evidence, ["disabled"]),
        "missing_final": ({**valid, "final_evidence_complete": False}, evidence, ["disabled"]),
        "unknown_outcome": ({**valid, "outcome": "pending"}, evidence, ["disabled"]),
        "unverified_native": (valid, ValueError("Native identity mismatch"), ["disabled"]),
        "missing_response": (valid, {key: value for key, value in evidence.items() if key != "received"}, ["disabled"]),
    }
    observed = {}
    with tempfile.TemporaryDirectory(dir=SCRATCH, prefix="independent-gates-") as directory:
        for name, (result, checked, expected) in cases.items():
            root = Path(directory) / name
            native.save(root / "pair.json", {})
            options = {"side_effect": checked} if isinstance(checked, Exception) else {"return_value": checked}
            with patch.object(human.os, "isatty", return_value=True), \
                 patch.object(human, "validate_prepared", return_value=root), \
                 patch.object(human, "validate_arm"), patch.object(human, "NoticeWindow"), \
                 patch.object(human, "run_arm", return_value=result) as launch, \
                 patch.object(human, "verify_arm", **options), redirect_stdout(io.StringIO()):
                human.run_pair(root)
            calls = [call.args[0].name for call in launch.call_args_list]
            assert calls == expected, (name, calls)
            gate = human.load(root / "disabled/pair-gate.json")
            assert gate["proceed"] == (len(expected) == 2)
            observed[name] = {"mocked_arm_calls": calls, "retained_gate_proceed": gate["proceed"], "native_launches": 0}
    return observed


def main():
    results = {"time": datetime.now(timezone.utc).isoformat(), "snapshot": SNAPSHOT,
               "native_or_model_runs": 0, "preservation": preservation(), "notice_reuse": notice_reuse()}
    suite = unittest.defaultTestLoader.loadTestsFromModule(importlib.import_module("test_human_tui"))
    with (PRIVATE / "human-tests.log").open("w") as log:
        tested = unittest.TextTestRunner(stream=log, verbosity=2).run(suite)
    results["focused_tests"] = {"tests": tested.testsRun, "passed": tested.wasSuccessful(),
                                "failures": len(tested.failures), "errors": len(tested.errors)}
    results["independent_pair_gates"] = independent_pair_gates()
    output = io.StringIO()
    with redirect_stdout(output):
        importlib.import_module("verify_layout").main()
    results["layout"] = json.loads(output.getvalue())
    whitespace = subprocess.run(["git", "diff", "--check", "HEAD", "--", RELATIVE], cwd=REPO, capture_output=True, text=True)
    results["whitespace"] = {"exit": whitespace.returncode, "output": whitespace.stdout + whitespace.stderr}
    (PRIVATE / "checks.json").write_text(json.dumps(results, indent=2) + "\n")
    print(json.dumps(results, indent=2))
    return 0 if tested.wasSuccessful() and not whitespace.returncode else 1


if __name__ == "__main__":
    raise SystemExit(main())
