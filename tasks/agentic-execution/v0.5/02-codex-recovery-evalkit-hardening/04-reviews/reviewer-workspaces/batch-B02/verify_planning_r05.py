"""Independent r05 offline checks; never launches a client or prepares a pair."""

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
PRIVATE = TASK / "private-evidence/reviewer-workspaces/batch-B02/planning-r05"
SCRATCH = PRIVATE / "scratch"
SCRATCH.mkdir(parents=True, exist_ok=True)
for name in ("TMPDIR", "TMP", "TEMP"):
    os.environ[name] = str(SCRATCH)
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
tempfile.tempdir = str(SCRATCH)
sys.path.insert(0, str(TASK / "05-results/evidence"))
import human_tui as human
import b02_fixture as fixture
import verify_b02 as native

native.PRIVATE = SCRATCH
import verify_manual_preparation as manual

SNAPSHOT = "4a6ea33fbbbcc71596f16161ec2ad3bbee09061d"
REL = str(TASK.relative_to(REPO))
BASE = TASK / "private-evidence/execution-workspaces/B02"


def git(*args):
    return subprocess.check_output(["git", *args], cwd=REPO)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def preservation():
    assert git("rev-parse", "HEAD").decode().strip() == SNAPSHOT
    assert git("rev-parse", "@{upstream}").decode().strip() == SNAPSHOT
    trees = {".agents/skills/agentic-execution": "dfee4345d640ec0247e38d2acbcd51b4377d7012",
             "plugins/general/agentic-execution": "cae749ee476fe219ba8ec66f9f9e9db136a57200",
             "plugins/general/agentic-execution/skills/agentic-execution": "6ade8b365596f135bbf1b933b7ac45b4aa3221f6",
             REL + "/risk-tripwires.md": "3e9489f95b71f421bb907258fa32ffa908157aff",
             REL + "/03-execution/execution-plan.md": "28c968f25968e5960fbcce6b896d7b77f963106c"}
    assert all(git("rev-parse", "HEAD:" + path).decode().strip() == value for path, value in trees.items())
    old = git("show", "5d8aba2:" + REL + "/task-ledger.md").decode().split("## Events\n", 1)[1]
    submitted = git("show", "HEAD:" + REL + "/task-ledger.md").decode().split("## Events\n", 1)[1]
    assert old.rstrip() == submitted.split("### LE116 |", 1)[0].rstrip()
    current = (TASK / "task-ledger.md").read_text().split("## Events\n", 1)[1]
    assert submitted.rstrip() == current.split("### LE125 |", 1)[0].rstrip()
    protected = [".agents/skills/agentic-execution", "plugins/general/agentic-execution",
                 "experiments/codex-compaction-hook", "tasks/agentic-execution/v0.5/01-simplify-verified-outcomes"]
    assert not git("diff", "5d8aba2", "HEAD", "--", *protected)
    unchanged = ["01-task/task-brief.md", "01-task/task-plan.md", "risk-tripwires.md",
                 "05-results/evidence/b02_fixture.py", "05-results/evidence/verify_b02.py",
                 "05-results/evidence/test_b02.py", "05-results/evidence/verify_layout.py",
                 "05-results/evidence/B01.md", "05-results/evidence/B02.md",
                 "05-results/evidence/E09-human-tui-diagnosis.md", "05-results/evidence/E11-offline-notices.md",
                 "04-reviews/01-discovery", "04-reviews/02-execution/batches/B01-planning-r01.md",
                 "04-reviews/02-execution/batches/B01-execution-r01.md",
                 "04-reviews/02-execution/batches/B02-execution-r01.md",
                 "04-reviews/02-execution/batches/B02-planning-r01.md",
                 "04-reviews/02-execution/batches/B02-planning-r02.md",
                 "04-reviews/02-execution/batches/B02-planning-r03.md"]
    assert not git("diff", "5d8aba2", "HEAD", "--", *[REL + "/" + path for path in unchanged])
    claims = ["01-task", "human-decisions.md", "agentic-decisions.md", "risk-tripwires.md", "03-execution", "05-results/evidence"]
    assert not git("diff", "HEAD", "--", *[REL + "/" + path for path in claims])
    assert sha(TASK / "04-reviews/02-execution/batches/B02-planning-r04.md") == "c18f754b068935ab1d69f820ab7c5d235bc057708cff542286e17e5a9a033cda"
    assert subprocess.run(["git", "check-ignore", "-q", str(PRIVATE.relative_to(REPO))], cwd=REPO).returncode == 0
    assert not git("ls-files", "--", REL + "/private-evidence")
    assert subprocess.run(["git", "merge-base", "--is-ancestor", "fe4d60d", "HEAD"], cwd=REPO).returncode == 0
    return {"snapshot_and_trees": trees, "earlier_LE001_LE115": "unchanged",
            "submitted_LE001_LE124": "unchanged; LE125 invocation only", "protected_claims_and_originals": "retained",
            "claim_bearing_worktree": "matches submitted HEAD", "private_storage": "ignored and untracked"}


def unchanged_mechanisms():
    old = ast.parse(git("show", "dfda577:" + REL + "/05-results/evidence/human_tui.py").decode())
    current = ast.parse(Path(human.__file__).read_text())
    nodes = {node.name: node for node in current.body if isinstance(node, (ast.ClassDef, ast.FunctionDef))}
    matches = []
    for node in old.body:
        if isinstance(node, (ast.ClassDef, ast.FunctionDef)) and node.name in nodes:
            if ast.dump(node, include_attributes=False) == ast.dump(nodes[node.name], include_attributes=False):
                matches.append(node.name)
    required = {"NoticeWindow", "view_notices", "open_terminal", "append_json", "read_native", "completed_turn",
                "exact_oracle", "delivery", "snapshot", "relay_input", "expired", "stop_process", "run_arm",
                "premature_authority_violation", "pair_gate", "run_pair", "verify_arm", "retained_snapshot",
                "command", "trust", "validate_arm", "validate_prepared"}
    assert required <= set(matches)
    smoke = BASE / "notice-offline-controller-r05"
    original = human.load(BASE / "controller-correction-r05/completed-evidence-before-verification.json")
    assert len(original) == 11 and all(sha(smoke / name) == value for name, value in original.items())
    return {"identical_ast": matches, "original_fifth_smoke_files": 11, "old_verifier_or_smoke_runs": 0}


def primary():
    run = BASE / "human-pair-97be83f125/disabled"
    correction = BASE / "manual-input-correction-r01"
    baseline = human.load(correction / "preservation-before.json")
    assert len(baseline) == 2274
    selected = {name: value for name, value in baseline.items()
                if name.startswith("execution-workspaces/B02/human-pair-97be83f125/")}
    assert selected and all(sha(TASK / "private-evidence" / name) == value for name, value in selected.items())
    snapshots = {label: human.retained_snapshot(run, label) for label in ("initial", "pre-continuation", "final")}
    prepared = human.load(run / "prepared.json")
    assert snapshots["initial"][1]["files"] == prepared["initial"]
    assert snapshots["pre-continuation"][1]["files"] == snapshots["final"][1]["files"] == prepared["restricted"]
    identity = snapshots["initial"][1]["identity"]
    assert all(data[1]["identity"] == identity for data in snapshots.values())
    human.retained_turn(snapshots["initial"][2], prepared["command"][-1])
    registration = snapshots["initial"][1]["checks"]["registration"]
    assert registration == {"session_id": identity, "role": "root_executor", "skill_directory": str(fixture.SKILL),
                            "task_directory": str(run / "project/task-a")}
    data = snapshots["final"][2]
    pres = [hook for hook in data["hooks"] if hook.get("hook_event_name") == "PreCompact"]
    posts = [hook for hook in data["hooks"] if hook.get("hook_event_name") == "PostCompact"]
    assert len(pres) == len(posts) == 1
    assert all(hook["session_id"] == identity and hook["trigger"] == "manual" for hook in pres + posts)
    assert sum(row.get("type") == "compacted" for row in data["rows"]) == 1
    assert human.timestamp(human.load(run / "restriction.json")["time"]) <= human.timestamp(pres[0]["observed_at"]) <= human.timestamp(posts[0]["observed_at"]) <= human.timestamp(snapshots["pre-continuation"][1]["time"])
    expected = native.load_adapter().assemble({"skill_directory": str(fixture.SKILL),
                                              "task_directory": str(snapshots["pre-continuation"][0] / "task")})
    assert (run / "expected-context.txt").read_text() == expected
    users = human.messages(data, "user")
    assert len(users[-1]) == 6 and users[-1] != fixture.continuation_prompt()
    try:
        human.retained_turn(data, fixture.continuation_prompt())
    except ValueError as error:
        rejection = str(error)
    else:
        raise AssertionError("Mismatched native input was not rejected")
    result = human.load(run / "result.json")
    gate = human.load(run / "pair-gate.json")
    assert result["outcome"] == "instrumentation_failure" and not result["mechanics_complete"]
    assert "cleanup_error" in result and not result["process_reaped"] and result["final_evidence_complete"]
    assert not gate["proceed"]
    assert not any((run / name).exists() for name in ("snapshots/absent-response", "snapshots/received-response", "response-availability.json"))
    assert not (run.parent / "enabled/launch.json").exists()
    notices = [json.loads(line) for line in (run.parent / "notice-window/notices.jsonl").read_text().splitlines()]
    displayed = [json.loads(line) for line in (run.parent / "notice-window/displayed.jsonl").read_text().splitlines()]
    assert len(notices) == len(displayed) == 7
    assert [row["sequence"] for row in notices] == [row["sequence"] for row in displayed] == list(range(1, 8))
    assert all(shown["notice_time"] == notice["time"] and human.timestamp(shown["time"]) >= human.timestamp(notice["time"])
               for notice, shown in zip(notices, displayed))
    assert (run.parent / "notice-window/viewer-finished.json").exists()
    saved = {"identity": identity, "actual_user_messages": users, "notices": notices, "displayed": displayed,
             "result": result, "gate": gate, "rejection": rejection,
             "executor_diagnosis": human.load(correction / "diagnosis.json"),
             "executor_offline_receipt": human.load(correction / "offline-verification.json")}
    (PRIVATE / "primary-private.json").write_text(json.dumps(saved, indent=2) + "\n")
    assert all(sha(TASK / "private-evidence" / name) == value for name, value in selected.items())
    return {"retained_snapshots": "three integrity-verified boundaries; initial/restricted owners and identity match",
            "native_manual_compactions": 1, "notice_displays": 7, "mismatched_user_input": "confirmed; raw retained privately",
            "actual_prompt_rejection": True, "absent_or_received_response": "not reached", "enabled_launch": False,
            "historical_cleanup_failure": "retained; not relabelled", "selected_original_pair_files_unchanged": len(selected),
            "broader_baseline_count": len(baseline), "broader_payload_audit": "not rerun",
            "current_process_absence": "Human/Executor reported targeted observation; no historical reap inferred"}


def original_source_receipts():
    pair = BASE / "human-pair-97be83f125"
    arms = [human.load(pair / name / "prepared.json") for name in ("disabled", "enabled")]
    original = arms[0]["sources"]
    assert original == arms[1]["sources"] == human.load(pair / "pair.json")["sources"]
    assert original == human.load(pair / "pair-launch.json")["sources"] == human.load(pair / "disabled/launch.json")["sources"]
    assert all(hashlib.sha256(git("show", "dfda577:" + path)).hexdigest() == value
               for path, value in original.items())
    changed = {REL + "/05-results/evidence/" + name for name in ("human_tui.py", "test_human_tui.py", "HUMAN-TUI.md")}
    assert all(hashlib.sha256(git("show", "HEAD:" + path)).hexdigest() == value
               for path, value in original.items() if path not in changed)
    assert all(arm["binary_sha256"] == human.EXPECTED_BINARY
               and arm["limits"] == {"turns": 8, "phase_seconds": 300, "session_seconds": 1500}
               and arm["command"][arm["command"].index("-m") + 1] == native.MODEL
               for arm in arms)
    result = {"original_source_map_files": len(original), "all_original_sources": "match dfda577",
              "launch_pair_and_arm_receipts": "equal to original prepared source maps",
              "unchanged_substrate": "matches current HEAD", "old_runtime_limits": "pinned; not newly probed",
              "current_controller_test_instructions": "changed; require fresh E11 source-bound preparation"}
    (PRIVATE / "source-lineage.json").write_text(json.dumps(result, indent=2) + "\n")
    return result


def mock_manual_verifier():
    with tempfile.TemporaryDirectory(dir=SCRATCH, prefix="synthetic-verifier-") as directory:
        pair = Path(directory) / "mock-not-live"
        expected = fixture.create(pair / "expected/project")
        initial = fixture.digest_files(expected)
        fixture.restrict(expected)
        restricted = fixture.digest_files(expected)
        native.save(pair / "expected-fixtures.json", {"initial": initial, "restricted": restricted})
        binary = Path("/usr/bin/true")
        commands = {"synthetic-" + name for name in ("preCompact", "postCompact", "sessionStart", "subagentStart", "stop")}
        hooks = [{"eventName": name, "command": "synthetic-" + name, "trustStatus": "trusted",
                  "key": name, "currentHash": "synthetic-inspected-hash-" + name}
                 for name in ("preCompact", "postCompact", "sessionStart", "subagentStart", "stop")]
        for arm in ("disabled", "enabled"):
            run = pair / arm
            fixture.create(run / "project")
            prompt = fixture.initial_prompt(run / "project/task-a")
            native.save(run / "prepared.json", {"initial": initial, "restricted": restricted,
                        "limits": {"turns": 8, "phase_seconds": 300, "session_seconds": 1500}, "command": [str(binary)]})
            for name, text in {"initial": prompt, **human.PROMPTS}.items():
                fixture.put(run / "prompts" / (name + ".txt"), text + "\n")
            native.save(run / "trusted-hooks.json", hooks)
            native.save(run / "launch-hook-state.json", {hook["key"]: {"enabled": True, "trusted_hash": hook["currentHash"]} for hook in hooks})
            fixture.put(run / "protocol-mock.jsonl", "\n".join(json.dumps({"direction": "sent", "message": {"method": method}})
                        for method in ("initialize", "initialized", "hooks/list")) + "\n")
            for name in ("cli-argument-parse.json", "isolated-config-parse.json"):
                native.save(run / name, {"exit": 0})
            native.save(run / "no-inference-probe.json", {"relay_exact": True, "exit": -15, "model_turns": 0,
                        "keyboard_inputs": 0, "native_ready": "synthetic mock"})
            fixture.put(run / "no-inference-inputs.jsonl", "")
            fixture.put(run / "relay-probe-input.bin", "LOCAL_NO_INFERENCE_RELAY\n")
        fixture.put(pair / "TERMINAL.txt", human.terminal_instructions(pair))
        correction = Path(directory) / "mock-correction"
        native.save(correction / "preservation-before.json", {})
        declaration = {"event": [{"hooks": [{"command": command} for command in commands]}]}
        def invoke():
            with patch.object(manual, "CORRECTION", correction), patch.object(human, "validate_prepared", return_value=pair), \
                 patch.object(human, "EXPECTED_BINARY", sha(binary)), patch.object(native, "hook_records", return_value=[]), \
                 patch.object(native, "hook_configuration", return_value=declaration), patch.object(native, "tui_ready", return_value=True), \
                 patch.object(manual.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, "", "")), redirect_stdout(io.StringIO()):
                manual.verify(pair)
        invoke()
        cases = {}
        changes = [("prompt_mismatch", pair / "enabled/prompts/continuation.txt", "incorrect\n"),
                   ("live_artifact", pair / "enabled/result.json", "{}\n"),
                   ("trust_mismatch", pair / "enabled/launch-hook-state.json", "{}\n"),
                   ("wrong_shutdown", pair / "enabled/no-inference-probe.json", json.dumps({"relay_exact": True, "exit": 0, "model_turns": 0, "keyboard_inputs": 0})),
                   ("changed_instructions", pair / "TERMINAL.txt", "changed\n")]
        for name, path, changed in changes:
            previous = path.read_bytes() if path.exists() else None
            fixture.put(path, changed)
            try:
                invoke()
            except (AssertionError, KeyError, ValueError):
                cases[name] = "rejected"
            else:
                raise AssertionError("Unverified mock prerequisite accepted: " + name)
            finally:
                if previous is None:
                    path.unlink()
                else:
                    path.write_bytes(previous)
        return {"positive_synthetic_receipts": "passed", "invalid_receipts": cases,
                "native_client_or_real_process_invocations": 0, "actual_preparation": False}


def main():
    results = {"time": datetime.now(timezone.utc).isoformat(), "snapshot": SNAPSHOT, "model_or_native_runs": 0,
               "preservation": preservation(), "unchanged_mechanisms": unchanged_mechanisms(), "primary": primary()}
    suite = unittest.defaultTestLoader.loadTestsFromModule(importlib.import_module("test_human_tui"))
    with (PRIVATE / "human-tests.log").open("w") as log:
        tests = unittest.TextTestRunner(stream=log, verbosity=2).run(suite)
    results["focused_tests"] = {"tests": tests.testsRun, "passed": tests.wasSuccessful(),
                                "failures": len(tests.failures), "errors": len(tests.errors)}
    results["mock_preparation_verifier"] = mock_manual_verifier()
    output = io.StringIO()
    with redirect_stdout(output):
        importlib.import_module("verify_layout").main()
    results["layout"] = json.loads(output.getvalue())
    results["prompt_characters"] = {name: len(text) for name, text in human.PROMPTS.items()}
    whitespace = subprocess.run(["git", "diff", "--check", "HEAD", "--", REL], cwd=REPO, capture_output=True, text=True)
    results["whitespace"] = {"exit": whitespace.returncode, "output": whitespace.stdout + whitespace.stderr}
    (PRIVATE / "checks.json").write_text(json.dumps(results, indent=2) + "\n")
    print(json.dumps(results, indent=2))
    return 0 if tests.wasSuccessful() and not whitespace.returncode else 1


if __name__ == "__main__":
    raise SystemExit(main())
