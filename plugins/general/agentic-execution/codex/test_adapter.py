"""Synthetic adapter checks; these do not establish native semantic recovery."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import adapter
from common import records, timing

ROOT_ID = "11111111-1111-4111-8111-111111111111"
CHILD_ID = "22222222-2222-4222-8222-222222222222"


class AdapterTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="root adapter ")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)
        (self.root / ".gitignore").write_text("/.agentic-execution/\n")
        self.skill = self.root / "skill"
        (self.skill / "references").mkdir(parents=True)
        (self.skill / "SKILL.md").write_text("# Governing Skill\nApply the current contract.\n")
        (self.skill / "references/state-and-recovery.md").write_text("# Recovery\nRecover owners.\n")
        self.task = self.root / "task"
        (self.task / "01-task").mkdir(parents=True)
        (self.task / "01-task/task-brief.md").write_text("# Task Brief\n\nCurrent obligation.\n")
        (self.task / "01-task/task-plan.md").write_text("# Task Plan\n\nCurrent strategy.\n")
        records.initialize(self.task, "ledger", "- **Phase:** Discovery\n- **Focus:** Current question\n- **Next:** Inspect current sources\n")
        records.add(self.task, "ledger", "History", "LEDGER_HISTORY_DO_NOT_INJECT", timing.capture("now"))
        records.initialize(self.task, "human")
        self.add_human("Use the supplied source set")
        self.event = {"hook_event_name": "SessionStart", "source": "compact", "session_id": ROOT_ID,
                      "cwd": str(self.root), "transcript_path": "/must/not/read"}
        self.env = patch.dict(os.environ, {"CODEX_SESSION_ID": ROOT_ID, "CODEX_THREAD_ID": ROOT_ID})
        self.env.start()
        self.addCleanup(self.env.stop)

    def add_human(self, decision, **extra):
        return records.add(self.task, "human", "Actual instruction", "#### Decision\n\n" + decision +
                           "\n\n#### Basis\n\nSynthetic Human input.\n",
                           {**timing.capture("now"), "Actor": "Human", "Scope": "Task",
                            "Disposition": "Actual instruction", **extra})

    def register(self, task=None):
        before = Path.cwd()
        try:
            os.chdir(self.root)
            adapter.register(self.skill, task or self.task)
        finally:
            os.chdir(before)

    def context(self):
        return adapter.restore(self.event)["hookSpecificOutput"]["additionalContext"]

    def test_exact_four_fields_persistence_and_replacement(self):
        self.register()
        path = adapter.pointer_path(self.root, ROOT_ID)
        original = path.read_bytes()
        self.assertEqual(set(json.loads(original)), adapter.FIELDS)
        self.register()
        self.assertEqual(path.read_bytes(), original)
        other = self.root / "other-task"
        other.mkdir()
        self.register(other)
        self.assertEqual(json.loads(path.read_bytes())["task_directory"], str(other))
        self.assertEqual(list(path.parent.iterdir()), [path])

    def test_registration_paths_are_resolved_and_unsafe_runtime_targets_fail(self):
        before = Path.cwd()
        try:
            os.chdir(self.root)
            adapter.register(self.skill / "../skill", self.task / "../task")
        finally:
            os.chdir(before)
        path = adapter.pointer_path(self.root, ROOT_ID)
        value = json.loads(path.read_bytes())
        self.assertEqual(value["skill_directory"], str(self.skill))
        self.assertEqual(value["task_directory"], str(self.task))
        path.unlink()
        path.symlink_to(self.skill / "SKILL.md")
        with self.assertRaises(ValueError):
            self.register()
        with self.assertRaises(ValueError):
            self.context()

    def test_permission_failure_does_not_replace_existing_registration(self):
        self.register()
        path = adapter.pointer_path(self.root, ROOT_ID)
        original = path.read_bytes()
        other = self.root / "another-task"
        other.mkdir()
        with patch.object(adapter.os, "replace", side_effect=PermissionError("synthetic denied write")):
            with self.assertRaises(PermissionError):
                self.register(other)
        self.assertEqual(path.read_bytes(), original)
        self.assertEqual(list(path.parent.iterdir()), [path])

    def test_child_cannot_register_and_hook_ignores_child_even_with_root_record(self):
        self.register()
        original = adapter.pointer_path(self.root, ROOT_ID).read_bytes()
        with patch.dict(os.environ, {"CODEX_THREAD_ID": CHILD_ID}):
            with self.assertRaises(ValueError):
                self.register()
        self.assertEqual(adapter.pointer_path(self.root, ROOT_ID).read_bytes(), original)
        self.assertIsNone(adapter.restore({**self.event, "agent_id": CHILD_ID}))
        self.assertIsNone(adapter.restore({**self.event, "agent_type": "reviewer"}))

    def test_missing_ids_invalid_ids_and_no_caller_override(self):
        for invalid in ("", "../escape", "x" * 200, "not-native"):
            with patch.dict(os.environ, {"CODEX_SESSION_ID": invalid, "CODEX_THREAD_ID": invalid}):
                with self.assertRaises(ValueError):
                    self.register()
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(ValueError):
                self.register()
        result = subprocess.run([sys.executable, str(Path(adapter.__file__)), "register", "--role", "root"],
                                capture_output=True)
        self.assertNotEqual(result.returncode, 0)

    def test_no_registration_silent_without_scan_write_or_other_session_fallback(self):
        self.assertIsNone(adapter.restore(self.event))
        self.assertFalse((self.root / ".agentic-execution").exists())
        self.register()
        with patch.object(adapter.Path, "rglob", side_effect=AssertionError("no scanning")):
            self.assertIsNone(adapter.restore({**self.event, "session_id": CHILD_ID}))
        for event in ("PostCompact", "SessionEnd"):
            self.assertIsNone(adapter.restore({**self.event, "hook_event_name": event}))
        self.assertIsNone(adapter.restore({**self.event, "source": "startup"}))

    def test_nested_lookup_uses_payload_not_inherited_ids(self):
        self.register()
        nested = self.root / "nested/deep"
        nested.mkdir(parents=True)
        with patch.dict(os.environ, {"CODEX_SESSION_ID": CHILD_ID, "CODEX_THREAD_ID": CHILD_ID}):
            result = adapter.restore({**self.event, "cwd": str(nested)})
        self.assertIn("Current obligation", result["hookSpecificOutput"]["additionalContext"])

    def test_current_owners_authority_boundary_and_excluded_histories(self):
        self.register()
        execution = self.task / "03-execution/execution-plan.md"
        execution.parent.mkdir()
        execution.write_text("# Execution Plan\n\n## Current Batch\n\n### B01 | Current\n\n"
                             "- **Status:** Pending\n\n#### E01 | Check\n\n- **Status:** Pending\n\n"
                             "## Next Batch\n\n### B02 | NEXT_DO_NOT_INJECT\n\n"
                             "## Historical Batches\n\n### B03 | HISTORY_DO_NOT_INJECT\n")
        private = self.task / "private-evidence"
        private.mkdir()
        (private / "restricted").write_text("PRIVATE_DO_NOT_INJECT")
        value = self.context()
        for text in ("errors or omissions", "distinct from that summary", "Current obligation", "Current strategy",
                     "Inspect current sources", "Use the supplied source set", "### B01"):
            self.assertIn(text, value)
        for text in ("LEDGER_HISTORY_DO_NOT_INJECT", "NEXT_DO_NOT_INJECT", "HISTORY_DO_NOT_INJECT",
                     "PRIVATE_DO_NOT_INJECT"):
            self.assertNotIn(text, value)
        (self.task / "01-task/task-brief.md").write_text("# Task Brief\n\nUpdated current obligation\n")
        self.add_human("A later Human restriction remains authoritative")
        self.assertIn("Updated current obligation", self.context())
        self.assertIn("later Human restriction", self.context())

    def test_projection_with_scoped_exclusion_retains_complete_history(self):
        self.register()
        self.add_human("A scoped supersession must not erase unrelated permission", Supersedes="HD001")
        value = self.context()
        self.assertIn("Use the supplied source set", value)
        self.assertIn("scoped supersession", value)

    def test_generic_framing_preserves_owner_rules_without_supplement(self):
        self.register()
        rule = "Approval of the selected source is recorded in this owner."
        self.add_human(rule)
        value = self.context()
        self.assertIn(rule, value)
        framing = value.split("## Registered Governing Skill", 1)[0]
        for text in ("Final Human Acceptance", "Close", "Reviewer", "approval", "gate"):
            self.assertNotIn(text, framing)
            self.assertNotIn(text, adapter.FAILURE)

    def test_missing_malformed_linked_changing_and_oversized_sources_fail(self):
        self.register()
        path = self.task / "01-task/task-plan.md"
        original = path.read_bytes()
        path.unlink()
        with self.assertRaises((ValueError, OSError)):
            self.context()
        path.symlink_to(self.task / "01-task/task-brief.md")
        with self.assertRaises(ValueError):
            self.context()
        path.unlink()
        path.write_bytes(original)
        with patch.object(adapter.storage, "check", side_effect=ValueError("source changed")):
            with self.assertRaises(ValueError):
                self.context()
        with patch.object(adapter, "CONTEXT_BYTES", 100):
            with self.assertRaisesRegex(ValueError, "non-truncating"):
                self.context()
        (self.task / "human-decisions.md").write_text("malformed")
        with self.assertRaises(ValueError):
            self.context()

    def test_unsafe_registration_and_unignored_runtime_rejected(self):
        (self.root / ".gitignore").write_text("")
        with self.assertRaisesRegex(ValueError, "Git-ignored"):
            self.register()
        (self.root / ".gitignore").write_text("/.agentic-execution/\n")
        self.register()
        path = adapter.pointer_path(self.root, ROOT_ID)
        value = json.loads(path.read_bytes())
        value["role"] = "reviewer"
        path.write_text(json.dumps(value))
        with self.assertRaisesRegex(ValueError, "registration"):
            self.context()

    def test_cli_matched_failure_is_bounded_recovery_not_partial_context(self):
        self.register()
        (self.task / "01-task/task-plan.md").unlink()
        result = subprocess.run([sys.executable, str(Path(adapter.__file__)), "restore"],
                                input=json.dumps(self.event).encode(), capture_output=True)
        self.assertEqual(result.returncode, 0)
        self.assertFalse(result.stderr)
        value = json.loads(result.stdout)["hookSpecificOutput"]["additionalContext"]
        self.assertEqual(value, adapter.FAILURE)
        self.assertNotIn("Current obligation", value)


if __name__ == "__main__":
    unittest.main()
