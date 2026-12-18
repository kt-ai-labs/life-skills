"""Production current-artifact operations on fictional data."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
from common import storage, task_records

FIELDS = {"Time": "2026-12-04 12:00:00Z", "Time Basis": "captured"}
CURRENT = "### B01 | Fictional result\n\n- **Status:** Planning pending\n\n#### E01 | Produce result\n\n- **Status:** Not started\n\nFictional action.\n"
PLAN = "# Execution Plan\n\n## Current Batch\n\n" + CURRENT + "\n## Next Batch\n\nProvisional.\n\n## Remaining Overview\n\nLater obligations.\n"


class TaskRecordTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="task-record-tests-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        (self.root / "01-task").mkdir()
        (self.root / "03-execution").mkdir()
        self.request = self.root / "01-task/request.md"
        self.plan = self.root / "03-execution/execution-plan.md"
        self.plan.write_text(PLAN)

    def append(self, text="Literal `$VALUE` and $(example).\n", **kwargs):
        return task_records.append_request(self.root, "Human", "Requirement", text, FIELDS, **kwargs)

    def read(self, region=None):
        return task_records.execution_plan(self.root, "read", region)

    def set_current(self, text=CURRENT, token=None):
        return task_records.execution_plan(self.root, "set", "Current Batch", text,
                                           token or self.read("Current Batch")["record"]["version"])

    def command(self, script, *args, content="", expected=0):
        result = subprocess.run([sys.executable, "-B", str(SCRIPTS / script), str(self.root), *args],
                                input=content.encode(), capture_output=True)
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        self.assertFalse(result.stderr)
        return json.loads(result.stdout)

    def test_request_explicit_create_append_literal_fences_and_repeated_titles(self):
        content = "Fictional input.\n\n```markdown\n# Request\n## Human | Lookalike\n```\n"
        first = self.append(content, create=True)
        before = self.request.read_bytes()
        second = self.append(content)
        self.assertEqual(first["status"], "created")
        self.assertEqual(second["status"], "appended")
        self.assertTrue(self.request.read_bytes().startswith(before))
        self.assertIn(content, second["record"]["markdown"])
        self.assertTrue(second["verification"]["history_bytes_preserved"])
        self.assertEqual(second["record"]["locator"], "Human | Requirement")

    def test_request_missing_existing_partial_invalid_or_peer_content_never_overwritten(self):
        with self.assertRaises(FileNotFoundError):
            self.append()
        for data in (b"", b"# Request", b"# Other\n", b"# Request\n\n```\n"):
            self.request.write_bytes(data)
            with self.assertRaises(storage.RecordError):
                self.append()
            self.assertEqual(self.request.read_bytes(), data)
            with self.assertRaises(storage.RecordError):
                self.append(create=True)
            self.assertEqual(self.request.read_bytes(), data)
        self.request.write_text("# Request\n")
        for text in ("## Injected peer\n", "# Replaced root\n", "unterminated\n```\n"):
            with self.assertRaises(storage.RecordError):
                self.append(text)
            self.assertEqual(self.request.read_text(), "# Request\n")
        with self.assertRaises(storage.RecordError):
            task_records.append_request(self.root, "Reviewer", "Title", "Text.\n", FIELDS)

    def test_request_cli_preserves_literal_input_and_timestamp_provenance(self):
        result = self.command("request/append.py", "--speaker", "Executor", "--title", "Proposal", "--create",
                              "--time-kind", "historical", "--timestamp", "unknown", "--reason", "Unavailable",
                              content="Literal $VALUE .* and `code`.\n")
        self.assertIn("Time Basis:** historical", result["record"]["markdown"])
        self.assertIn("Literal $VALUE .*", self.request.read_text())
        before = self.request.read_bytes()
        self.command("request/append.py", "--speaker", "Human", "--title", "Bad #", "--time-kind", "now",
                     content="Text.\n", expected=1)
        self.assertEqual(self.request.read_bytes(), before)

    def test_execution_complete_region_status_and_no_authority_inference(self):
        result = self.read()
        self.assertEqual(result["record"]["markdown"], PLAN.rstrip("\n") + "\n")
        self.assertEqual(result["coverage"]["batches"][0]["id"], "B01")
        self.assertEqual(result["coverage"]["steps"][0]["batch"], "B01")
        self.assertEqual(result["coverage"]["steps"][0]["metadata"]["Status"], "Not started")
        self.assertEqual(result["coverage"]["review_acceptance"], "not_evaluated")
        self.assertEqual(result["coverage"]["missing_current_structure"], [])
        self.plan.write_text(PLAN.replace("- **Status:** Not started\n", ""))
        self.assertIn("E01/Status", self.read()["coverage"]["missing_current_structure"])

    def test_execution_localized_tokens_noop_and_unrelated_bytes(self):
        before = self.plan.read_bytes()
        self.assertEqual(self.set_current()["status"], "unchanged")
        token = self.read("Current Batch")["record"]["version"]
        next_region = self.read("Next Batch")["record"]
        task_records.execution_plan(self.root, "set", "Next Batch", "Changed later work.\n", next_region["version"])
        suffix = self.plan.read_bytes().split(b"\n## Next Batch", 1)[1]
        self.set_current(CURRENT.replace("Not started", "In Progress"), token)
        self.assertEqual(self.plan.read_bytes().split(b"\n## Next Batch", 1)[1], suffix)
        with self.assertRaises(storage.RecordError):
            self.set_current(CURRENT, token)
        self.assertNotEqual(self.plan.read_bytes(), before)

    def test_execution_ambiguous_duplicate_misplaced_or_multiple_current_rejected(self):
        variants = [PLAN + "\n# Other root\n", PLAN + "\n## Current Batch\n",
                    PLAN.replace("#### E01", "### E01"), PLAN.replace("B01 |", "B1 |"),
                    PLAN.replace("\n## Next Batch", "\n" + CURRENT + "\n## Next Batch"),
                    PLAN.replace("\n## Next Batch", "\n### B02 | Second\n\n## Next Batch"),
                    PLAN + "\n## Unrelated\n\n### B02 | Misplaced\n", PLAN + "\n####### E02 | Unsupported depth\n"]
        for value in variants:
            self.plan.write_text(value)
            with self.subTest(value=value), self.assertRaises(storage.RecordError):
                self.read()
        self.plan.write_text(PLAN)
        before = self.plan.read_bytes()
        with self.assertRaises(storage.RecordError):
            self.set_current(CURRENT + CURRENT)
        self.assertEqual(self.plan.read_bytes(), before)
        with self.assertRaises(storage.RecordError):
            task_records.execution_plan(self.root, "set", "Historical Batches", "Text.\n")

    def test_execution_cli_and_no_implicit_initialization(self):
        result = self.command("execution-plan/section.py", "read", "Current Batch")
        self.command("execution-plan/section.py", "set", "Current Batch", "--expected-version", result["record"]["version"],
                     content=CURRENT.replace("Not started", "Performed"))
        self.plan.unlink()
        self.command("execution-plan/section.py", "read", expected=1)
        self.assertFalse(self.plan.exists())

    def test_missing_current_steps_and_non_executable_horizons_are_disclosed(self):
        variants = {
            "current_without_steps": (PLAN.split("#### E01", 1)[0], ["B01/Step identity"]),
            "no_work": ("# Execution Plan\n\n## Current Batch\n\nNo executable work remains.\n",
                        ["Current Batch/identity"]),
            "next_only": ("# Execution Plan\n\n## Next Batch\n\n### B02 | Provisional\n",
                          ["Current Batch/identity"]),
            "historical_only": ("# Execution Plan\n\n## Historical Batches\n\n" + CURRENT,
                                ["Current Batch/identity"]),
        }
        for name, (content, missing) in variants.items():
            with self.subTest(name=name):
                self.plan.write_text(content)
                before = self.plan.read_bytes()
                self.assertEqual(self.read()["coverage"]["missing_current_structure"], missing)
                receipt = self.command("execution-plan/section.py", "read")
                self.assertEqual(receipt["coverage"]["missing_current_structure"], missing)
                self.assertEqual(self.plan.read_bytes(), before)

    def test_malformed_reserved_identities_are_rejected_without_writes(self):
        for prefix, title in (("B", "Fictional result"), ("E", "Produce result")):
            for malformed in (prefix + "01", prefix + "01suffix", prefix + "01|Title",
                              prefix + "01 |", prefix + "1 | Title", prefix + "00 | Title"):
                with self.subTest(malformed=malformed):
                    self.plan.write_text(PLAN.replace(prefix + "01 | " + title, malformed))
                    before = self.plan.read_bytes()
                    with self.assertRaises(storage.RecordError):
                        self.read()
                    self.command("execution-plan/section.py", "read", expected=1)
                    self.assertEqual(self.plan.read_bytes(), before)

    def test_visible_valid_current_next_history_and_fenced_identities(self):
        content = PLAN.replace("Provisional.", "### B02 | Provisional\n")
        content += ("\n## Historical Batches\n\n" +
                    CURRENT.replace("B01", "B03").replace("E01", "E03"))
        content += "\n```markdown\n### B01suffix\n#### E01\n```\n"
        self.plan.write_text(content)
        coverage = self.read()["coverage"]
        self.assertEqual([item["id"] for item in coverage["batches"]], ["B01", "B02", "B03"])
        self.assertEqual([item["id"] for item in coverage["steps"]], ["E01", "E03"])
        self.assertEqual(coverage["missing_current_structure"], [])

    def test_current_artifacts_actual_prettier_crlf_and_subsequent_operations(self):
        self.append(create=True)
        prettier = SCRIPTS.parents[5] / "node_modules/prettier/bin/prettier.cjs"
        for path in (self.request, self.plan):
            output = subprocess.run(["node", str(prettier), "--parser", "markdown", "--prose-wrap", "always",
                                     "--print-width", "35", "--end-of-line", "crlf"], input=path.read_bytes(),
                                    capture_output=True, check=True).stdout
            path.write_bytes(output)
        before = self.request.read_bytes()
        self.append()
        self.assertTrue(self.request.read_bytes().startswith(before))
        self.set_current(CURRENT.replace("Not started", "Performed"))
        for path in (self.request, self.plan):
            self.assertNotIn(b"\n", path.read_bytes().replace(b"\r\n", b""))

    def test_unsafe_and_uncertain_operations_preserve_actual_recovery_state(self):
        self.append(create=True)
        before = self.plan.read_bytes()
        with patch("common.storage.os.replace", side_effect=OSError("injected")), self.assertRaises(storage.RecordError) as error:
            self.set_current(CURRENT.replace("Not started", "Performed"))
        self.assertEqual(error.exception.write_state, "uncertain")
        self.assertEqual(self.plan.read_bytes(), before)
        original = storage.append
        def lose_receipt(snapshot, suffix):
            original(snapshot, suffix)
            raise storage.RecordError("lost receipt", write_state="uncertain")
        with patch("common.storage.append", side_effect=lose_receipt), self.assertRaises(storage.RecordError):
            self.append()
        self.assertEqual(self.request.read_text().count("## Human | Requirement"), 2)
        self.plan.chmod(0o400)
        with self.assertRaises(storage.RecordError):
            self.set_current(CURRENT.replace("Not started", "Performed"))
        self.assertEqual(self.plan.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
