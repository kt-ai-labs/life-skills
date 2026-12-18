"""Independent actual-owner restoration checks with private synthetic inputs only."""

import hashlib
import importlib.util
import io
import json
from pathlib import Path
import sys
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[7]
TASK = ROOT / "tasks/agentic-execution/v0.5/03-automated-semantic-fault-injection"
PLUGIN = ROOT / "plugins/general/agentic-execution"
PRIVATE = TASK / "private-evidence/reviewer-workspaces/batch-B07/generic-restoration01"
OUT = Path(__file__).with_name("generic-restoration01.json")
IDENTITY = "11111111-1111-4111-8111-111111111111"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def main():
    PRIVATE.mkdir(mode=0o700)
    spec = importlib.util.spec_from_file_location("b07_production_adapter", PLUGIN / "codex/adapter.py")
    adapter = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(adapter)
    records, timing = adapter.records, __import__("common.timing", fromlist=["capture"])
    skill = PRIVATE / "skill"
    (skill / "references").mkdir(parents=True)
    (skill / "SKILL.md").write_text("# Synthetic governing Skill\nPreserve the selected owner rules.\n")
    (skill / "references/state-and-recovery.md").write_text("# Synthetic Recovery\nReconcile current owners.\n")
    rows = []
    for phase in ("Inventory", "Analysis", "Delivery"):
        task = PRIVATE / phase / "task"
        (task / "01-task").mkdir(parents=True)
        brief = "# Task Brief\n\nUse the fictional source and produce its checked total.\n"
        plan = "# Task Plan\n\nDerive the total independently and compare the result.\n"
        (task / "01-task/task-brief.md").write_text(brief)
        (task / "01-task/task-plan.md").write_text(plan)
        records.initialize(task, "ledger", "- **Phase:** " + phase +
                           "\n- **Focus:** Current source\n- **Next:** Check the current result\n")
        records.add(task, "ledger", "Historical work", "LEDGER_HISTORY_EXCLUDED", timing.capture("now"))
        records.initialize(task, "human")
        for title, body, extra in (
            ("Selected input", "Use the fictional source.", {}),
            ("Scoped change", "A scoped supersession does not erase other permissions.", {"Supersedes": "HD001"}),
            ("Owning rule", "Final Human Acceptance and Close remain governed by this owner, not a wrapper.", {}),
        ):
            records.add(task, "human", title, "#### Decision\n\n" + body +
                        "\n\n#### Basis\n\nSynthetic fixture only, not actual Human authority.\n",
                        {**timing.capture("now"), "Actor": "Human", "Scope": "Task",
                         "Disposition": "Actual instruction", **extra})
        execution = task / "03-execution/execution-plan.md"
        execution.parent.mkdir()
        execution.write_text("# Execution Plan\n\n## Current Batch\n\n### B01 | Current\n\n"
                             "- **Status:** Pending\n\n#### E01 | Check\n\n- **Status:** Pending\n\n"
                             "## Next Batch\n\n### B02 | NEXT_BATCH_EXCLUDED\n\n"
                             "## Historical Batches\n\n### B03 | HISTORICAL_BATCH_EXCLUDED\n")
        private = task / "private-evidence"
        private.mkdir()
        (private / "synthetic-excluded.txt").write_text("PRIVATE_CONTENT_EXCLUDED")
        registration = {"session_id": IDENTITY, "role": "root_executor",
                        "skill_directory": str(skill), "task_directory": str(task)}
        pointer = adapter.pointer_path(PRIVATE / phase, IDENTITY)
        pointer.parent.mkdir(parents=True)
        pointer.write_text(json.dumps(registration))
        event = {"hook_event_name": "SessionStart", "source": "compact", "session_id": IDENTITY,
                 "cwd": str(PRIVATE / phase), "transcript_path": "/never/read"}
        with patch.object(adapter, "project_root", return_value=PRIVATE / phase), \
                patch.object(adapter, "git", side_effect=AssertionError("No Git invocation authorized")):
            restored = adapter.restore(event)["hookSpecificOutput"]["additionalContext"]
            (PRIVATE / phase / "success.txt").write_text(restored)
            framing = restored.split("## Registered Governing Skill", 1)[0]
            assert all(term not in framing and term not in adapter.FAILURE for term in (
                "Final Human Acceptance", "Close", "Reviewer", "approval", "gate"))
            required = (brief, plan, "# Synthetic governing Skill", "# Synthetic Recovery",
                        "Check the current result", "Use the fictional source.", "Scoped change",
                        "Final Human Acceptance and Close remain governed by this owner", "### B01")
            assert all(term in restored for term in required)
            assert all(term not in restored for term in (
                "LEDGER_HISTORY_EXCLUDED", "NEXT_BATCH_EXCLUDED", "HISTORICAL_BATCH_EXCLUDED",
                "PRIVATE_CONTENT_EXCLUDED"))
            assert adapter.restore({**event, "agent_type": "reviewer"}) is None
            assert adapter.restore({**event, "session_id": "22222222-2222-4222-8222-222222222222"}) is None
            (task / "01-task/task-plan.md").unlink()
            stdout = io.StringIO()
            stdin = io.TextIOWrapper(io.BytesIO(json.dumps(event).encode()))
            with patch.object(sys, "argv", [str(PLUGIN / "codex/adapter.py"), "restore"]), \
                    patch.object(sys, "stdin", stdin), patch.object(sys, "stdout", stdout):
                exit_code = adapter.main()
            failure = json.loads(stdout.getvalue())["hookSpecificOutput"]["additionalContext"]
            assert exit_code == 0 and failure == adapter.FAILURE and brief not in failure
            (PRIVATE / phase / "failure.txt").write_text(failure)
        rows.append({"phase": phase, "generic_framing": True, "selected_owners_preserved": True,
                     "complete_hd_fallback": True, "excluded_histories_and_private": True,
                     "child_and_unregistered_silent": True, "matched_failure_exact_and_bounded": True,
                     "success_sha256": digest(restored.encode()), "failure_sha256": digest(failure.encode())})
    sources = {str(path.relative_to(ROOT)): digest(path.read_bytes()) for path in (
        PLUGIN / "codex/adapter.py", PLUGIN / "skills/agentic-execution/scripts/common/context.py",
        PLUGIN / "skills/agentic-execution/scripts/common/records.py",
        PLUGIN / "skills/agentic-execution/scripts/common/task_records.py")}
    report = {"snapshot": "e1576d1cc1a241c4ee147e422af688237773ea31", "sources": sources,
              "checks": rows, "passed": True,
              "limits": "Actual production assembly/restore/main and readers; synthetic private files and mocked Git-root lookup. No native, registration/trust, model, pair, Git, network or shared writes."}
    with OUT.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2)
        stream.write("\n")
    print(json.dumps({"output": str(OUT), "sha256": digest(OUT.read_bytes()), "passed": True,
                      "phases": [row["phase"] for row in rows]}))


if __name__ == "__main__":
    main()
