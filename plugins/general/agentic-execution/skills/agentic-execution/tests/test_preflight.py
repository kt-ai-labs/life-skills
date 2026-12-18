"""Production preflight classification and no-write guarantees on fictional records."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
from common import documents, preflight, records, storage
from test_document_cli import BRIEF, PLAN
from test_profiles import DEFAULTS


class PreflightTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="preflight-regression-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        for kind in ("brief", "plan"):
            documents.initialize(self.root, kind, "fictional", "Fictional", checkpointing="git")
        (self.root / "01-task/request.md").write_text("# Request\n")
        records.initialize(self.root, "human")
        records.initialize(self.root, "agentic")
        records.initialize(self.root, "ledger", "- **Phase:** Definition\n- **Focus:** Fictional\n- **Next:** Review\n")

    def set(self, kind, name, content):
        region = documents.section(self.root, kind, "read", [name])["record"]
        documents.section(self.root, kind, "set", [name], content, expected_version=region["version"])

    def complete(self):
        self.set("brief", "framing", "Fictional problem.")
        self.set("brief", "Intended Outcome", "Fictional result.")
        self.set("plan", "Reviewer Profiles", DEFAULTS)
        self.set("plan", "Overall strategy", "Fictional strategy.")
        for kind, content in (("brief", BRIEF), ("plan", PLAN)):
            documents.objective(self.root, kind, "add", *( ["O01"] if kind == "plan" else []),
                                title="Result" if kind == "brief" else None, content=content)
            self.set(kind, "References", "### Authoritative\n\nSynthetic source.\n\n### Context\n\nSynthetic context.\n")

    def test_valid_draft_and_conditional_absence_are_distinct(self):
        result = preflight.check(self.root)
        self.assertEqual((result["status"], result["exit_code"]), ("partial", 2))
        self.assertTrue(any(item["state"] == "missing" for item in result["findings"]))
        self.assertTrue(any(item["state"] == "conditional_absent" for item in result["checked"]))
        self.complete()
        result = preflight.check(self.root)
        self.assertEqual((result["status"], result["exit_code"]), ("checked", 0), result)
        self.assertIn("authority and consent", result["not_evaluated"])

    def test_document_ownership_boundaries_match_public_cli_without_writes(self):
        self.complete()
        flat = {kind: (self.root / f"01-task/task-{kind}.md").read_bytes() for kind in ("brief", "plan")}
        for kind in ("brief", "plan"):
            token = documents.group(self.root, kind, "read")["record"]["version"]
            spec = [{"title": "Related", "objectives": ["O01"]}] if kind == "brief" else [{"id": "G01", "objectives": ["O01"]}]
            documents.group(self.root, kind, "regroup", content=json.dumps(spec), expected_version=token)
        grouped = {kind: (self.root / f"01-task/task-{kind}.md").read_bytes() for kind in ("brief", "plan")}
        cases = (("brief", "### O02", False), ("brief", "### O02suffix", False),
                 ("brief", "### G01", False), ("brief", "### G01suffix", False),
                 ("plan", "### TS001", False), ("plan", "### TS001suffix", False),
                 ("brief", "### O02 | Second", False), ("brief", "### G01 | Related", False),
                 ("plan", "### TS001 | Tool", False), ("brief", "### Notes for O02", True),
                 ("plan", "```markdown\n### O02\n### G01suffix\n### TS001\n```", True))
        for layout, baseline in (("flat", flat), ("grouped", grouped)):
            for newline in (b"\n", b"\r\n"):
                for kind, heading, valid in cases:
                    with self.subTest(layout=layout, newline=newline, heading=heading):
                        for owner, data in baseline.items():
                            (self.root / f"01-task/task-{owner}.md").write_bytes(data.replace(b"\n", newline))
                        path = self.root / f"01-task/task-{kind}.md"
                        path.write_bytes(path.read_bytes() + ("\n## Notes\n\n" + heading + "\n\nFictional detail.\n").encode().replace(b"\n", newline))
                        before = {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
                        if valid:
                            documents.parse(path.read_bytes(), kind)
                        else:
                            with self.assertRaises(storage.RecordError):
                                documents.parse(path.read_bytes(), kind)
                            with self.assertRaises(storage.RecordError):
                                documents.coverage(self.root, kind, path.read_bytes())
                        actual = preflight.check(self.root)
                        process = subprocess.run([sys.executable, "-B", str(SCRIPTS / "task/check.py"), str(self.root)], capture_output=True)
                        self.assertFalse(process.stderr)
                        self.assertEqual(json.loads(process.stdout), actual)
                        self.assertEqual(process.returncode, 0 if valid else 1)
                        self.assertEqual(actual["status"], "checked" if valid else "invalid")
                        self.assertEqual(before, {p: p.read_bytes() for p in before})

    def test_selected_anchor_and_mapped_reference_gaps(self):
        self.complete()
        self.set("brief", "Intended Outcome", "[Plan](task-plan.md#not-an-anchor)")
        self.assertEqual(preflight.check(self.root)["exit_code"], 1)
        self.set("brief", "Intended Outcome", "[Other](unselected.md)")
        result = preflight.check(self.root)
        self.assertEqual(result["exit_code"], 2)
        self.assertTrue(result["unsupported"])
        result = preflight.check(self.root, {"human": "missing.md"})
        self.assertTrue(any(item["state"] == "missing" and item["artifact"] == "human" for item in result["findings"]))

    def test_pointer_and_dependency_corruption_is_detected(self):
        self.complete()
        records.set_pointer(self.root, "- **Phase:** Definition\n- **Focus:** [Plan](01-task/task-plan.md#nope)\n- **Next:** Review\n")
        self.assertEqual(preflight.check(self.root)["exit_code"], 1)
        brief = self.root / "01-task/task-brief.md"
        brief.write_bytes(brief.read_bytes().replace(b"Result", b"Changed Result"))
        self.assertTrue(any("exact name mismatch" in str(item["reason"]) for item in preflight.check(self.root)["findings"]))

    def test_group_correspondence_and_global_dependency_cycles(self):
        self.complete()
        documents.objective(self.root, "brief", "add", title="Second", content=BRIEF)
        documents.objective(self.root, "plan", "add", "O02", content=PLAN)
        for kind in ("brief", "plan"):
            token = documents.group(self.root, kind, "read")["record"]["version"]
            group = [{"title": "Related", "objectives": ["O01", "O02"]}] if kind == "brief" else [{"id": "G01", "objectives": ["O01", "O02"]}]
            documents.group(self.root, kind, "regroup", content=json.dumps(group), expected_version=token)
        self.assertEqual(preflight.check(self.root)["exit_code"], 0)
        path = self.root / "01-task/task-brief.md"
        data = path.read_bytes()
        data = data.replace(b"##### Dependencies\n\n- None.", b"##### Dependencies\n\n- O02", 1)
        first, rest = data.split(b"#### O02", 1)
        data = first + b"#### O02" + rest.replace(b"##### Dependencies\n\n- None.", b"##### Dependencies\n\n- O01", 1)
        path.write_bytes(data)
        self.assertTrue(any("dependency_cycles" in str(item["reason"]) for item in preflight.check(self.root)["findings"]))

    def test_structural_witnesses_and_unreadable_do_not_claim_success(self):
        self.complete()
        path = self.root / "human-decisions.md"
        result = preflight.check(self.root, witnesses={"artifacts": {"human-decisions.md": storage.digest(path.read_bytes())},
                                                      "dispatch": {"gate": "Discovery Batch", "harness": "Codex", "model": "Sol", "effort": "max"}})
        self.assertEqual(result["exit_code"], 0)
        self.assertEqual(preflight.check(self.root, witnesses={"artifacts": {"human-decisions.md": "0" * 64}})["exit_code"], 1)
        with patch.object(storage, "load", side_effect=PermissionError):
            result = preflight.check(self.root)
        self.assertEqual(result["exit_code"], 1)
        self.assertTrue(all(item["state"] == "unreadable" for item in result["findings"]))

    def test_review_identity_submission_and_original_prose_boundaries(self):
        self.complete()
        workspace = self.root / "reviewer"
        workspace.mkdir()
        identity = {"Task": "fictional", "Role": "combined-execution-batch", "Scope": "B01", "Lineage": "reviewer-01", "Skill Revision": "synthetic"}
        records.initialize(workspace, "review", "- **Assignment:** Fictional\n- **Round:** B01-planning-r01\n- **Submitted Versions:** synthetic\n- **Focus:** Check\n- **Next:** Review\n", identity=identity)
        result = preflight.check(self.root, {"review": "reviewer/review-ledger.md"},
                                 {"review_identity": identity, "review_submission": "synthetic"})
        self.assertEqual(result["exit_code"], 0)
        mismatch = preflight.check(self.root, {"review": "reviewer/review-ledger.md"}, {"review_submission": "other"})
        self.assertEqual(mismatch["exit_code"], 1)
        (self.root / "original.md").write_text("# Original\n\nAccepted, fictional prose only.\n")
        result = preflight.check(self.root, {"original": "original.md"})
        self.assertEqual(result["exit_code"], 2)
        self.assertTrue(any(item["artifact"] == "original" for item in result["unsupported"]))

    def test_execution_mapping_and_required_fields_use_current_parser(self):
        self.complete()
        path = self.root / "03-execution/execution-plan.md"
        path.parent.mkdir()
        content = "# Execution Plan\n\n## Current Batch\n\n### B01 | Fictional\n\n- **Status:** Planned\n- **Objectives:** O99\n\n#### E01 | Fictional\n\n- **Status:** Pending\n"
        path.write_text(content)
        result = preflight.check(self.root)
        self.assertEqual(result["exit_code"], 1)
        self.assertTrue(any("O99" in str(item) for item in result["findings"]))
        self.assertTrue(any("E01/Inputs" in str(item) for item in result["findings"]))

    def test_no_write_and_real_cli_exit_codes(self):
        self.complete()
        before = {path: path.read_bytes() for path in self.root.rglob("*") if path.is_file()}
        for _ in range(2):
            result = subprocess.run([sys.executable, "-B", str(SCRIPTS / "task/check.py"), str(self.root)], capture_output=True)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertEqual(json.loads(result.stdout)["status"], "checked")
        self.assertEqual(before, {path: path.read_bytes() for path in self.root.rglob("*") if path.is_file()})
        for witnesses in ([], {"unknown": {}}, {"artifacts": []}, {"dispatch": {"model": "Sol"}}):
            with self.subTest(witnesses=witnesses), self.assertRaises(storage.RecordError):
                preflight.check(self.root, witnesses=witnesses)

    def test_current_identity_boundaries_match_public_cli_without_writes(self):
        self.complete()
        path = self.root / "03-execution/execution-plan.md"
        path.parent.mkdir()
        current = ("# Execution Plan\n\n## Current Batch\n\n### B01 | Fictional\n\n"
                   "- **Status:** Planned\n- **Objectives:** O01\n\n#### E01 | Fictional\n\n"
                   "- **Status:** Pending\n- **Inputs:** Available\n- **Action:** Produce result\n"
                   "- **Completion:** Checked\n- **Evidence:** Result\n- **Mapping:** O01\n")
        cases = {
            "valid": (current, 0, None),
            "missing_step": (current.split("#### E01", 1)[0], 2, "B01/Step identity"),
            "bare_step": (current.replace("E01 | Fictional", "E01"), 1, "invalid E identity"),
            "malformed_step": (current.replace("E01 | Fictional", "E01suffix"), 1, "invalid E identity"),
            "bare_batch": (current.replace("B01 | Fictional", "B01"), 1, "invalid B identity"),
            "malformed_batch": (current.replace("B01 | Fictional", "B01suffix"), 1, "invalid B identity"),
            "no_work": ("# Execution Plan\n\n## Current Batch\n\nNo work remains.\n", 2, "Current Batch/identity"),
            "next_only": ("# Execution Plan\n\n## Next Batch\n\n### B02 | Provisional\n", 2, "Current Batch/identity"),
            "historical_only": (current.replace("Current Batch", "Historical Batches"), 2, "Current Batch/identity"),
            "missing_status": (current.replace("- **Status:** Pending\n", ""), 2, "E01/Status"),
            "fenced": (current + "\n```markdown\n### B01suffix\n#### E01\n```\n", 0, None),
        }
        for name, (content, code, reason) in cases.items():
            with self.subTest(name=name):
                path.write_text(content)
                before = {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
                actual = preflight.check(self.root)
                result = subprocess.run([sys.executable, "-B", str(SCRIPTS / "task/check.py"), str(self.root)],
                                        capture_output=True, check=False)
                receipt = json.loads(result.stdout)
                self.assertFalse(result.stderr)
                self.assertEqual((actual["exit_code"], result.returncode), (code, code), actual)
                self.assertEqual(receipt, actual)
                if reason:
                    self.assertIn(reason, str(actual["findings"]))
                self.assertEqual(before, {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()})


if __name__ == "__main__":
    unittest.main()
