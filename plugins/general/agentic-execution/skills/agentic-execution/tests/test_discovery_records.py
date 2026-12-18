"""Fictional lifecycle records: mechanics, not agent compliance or gate authority.

Each case states an independently assessable contract situation. The existing
writers preserve it; they deliberately do not decide whether a review is valid.
The complete instruction/record audit must assess those semantic dispositions.
"""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SKILL = Path(__file__).resolve().parents[1]
SCRIPTS = SKILL / "scripts"
sys.path.insert(0, str(SCRIPTS))
from common import context, records, review, timing


class DiscoveryRecordTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="fictional-discovery-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        (self.root / "01-task").mkdir()
        for name in ("task-brief.md", "task-plan.md"):
            (self.root / "01-task" / name).write_bytes(
                (SKILL / "references/examples/synthetic-forecasting" / name).read_bytes())
        self.queue = self.root / "02-context/D00-initial-discovery/plan.md"
        self.queue.parent.mkdir(parents=True)
        (self.queue.parent / "README.md").write_text(
            "# D00 | Fictional orientation\n\nQuestion: inspect synthetic forecast input.\n\n"
            "Scope: planning only. Findings: schema source is available; protocol choices remain drafts.\n\n"
            "Evidence: ../schema.json. Limits: no actual model, review or approval.\n")
        (self.queue.parent.parent / "schema.json").write_text(
            json.dumps({"fictional": True, "columns": ["date", "visitor_count"], "count_type": "integer"}) + "\n")
        (self.queue.parent.parent / "index.md").write_text(
            "# Fictional Context\n\n[D00](D00-initial-discovery/README.md): source available, no approval.\n")
        self.original_root = self.root / "04-reviews/01-discovery/batch"
        self.original_root.mkdir(parents=True)
        self.workspaces = self.root / "04-reviews/reviewer-workspaces"
        self.workspaces.mkdir()
        records.initialize(self.root, "ledger", self.pointer("Complete DB00 review"))
        self.discovery = self.workspace("discovery-batch", "C01", "reviewer-01", "C01-DB00-r01", "fictional-v1")

    def pointer(self, next_action):
        return ("- **Phase:** Definition\n- **Focus:** Fictional Discovery\n"
                f"- **Next:** {next_action}\n")

    def workspace(self, role, cycle, lineage, round_id, version):
        path = Path(review.allocate(self.workspaces, role, cycle, lineage)["artifact"])
        pointer = ("- **Assignment:** fictional record case, not native invocation\n"
                   f"- **Round:** {round_id}\n- **Submitted Versions:** {version}\n"
                   "- **Focus:** Check primary fictional evidence\n- **Next:** Assess stated gaps\n")
        records.initialize(path, "review", pointer, identity={
            "Task": "fictional", "Role": role, "Scope": cycle, "Lineage": lineage,
            "Skill Revision": "fictional-pinned-contract"})
        return path

    def event(self, content, workspace=None, round_id="C01-DB00-r01", version="fictional-v1"):
        metadata = timing.capture("now")
        if workspace:
            metadata.update({"Round": round_id, "Submitted Versions": version})
        return records.add(workspace or self.root, "review" if workspace else "ledger",
                           "Fictional record case", content + "\n", metadata)

    def original(self, round_id, decision, scope, version="fictional-v1"):
        path = self.original_root / (round_id + ".md")
        content = (f"# Fictional {round_id}\n\nNot an actual independent review.\n\n"
                   f"## Scope\n\n{scope}\n\nVersion: {version}.\n\n"
                   f"## Decision\n\n{decision}\n")
        process = subprocess.run([sys.executable, str(SCRIPTS / "review/write.py"), str(path)],
                                 input=content.encode(), capture_output=True, cwd=self.root)
        self.assertEqual(process.returncode, 0, process.stdout + process.stderr)
        receipt = json.loads(process.stdout)
        self.assertTrue(receipt["verification"]["read_back_matched"])
        self.assertEqual(path.read_text(), content)
        return path, path.read_bytes()

    def report(self, assignment, question, finding):
        directory = self.queue.parent.parent / (assignment + "-fixture")
        directory.mkdir()
        path = directory / "README.md"
        path.write_text(f"# {assignment} | Fictional primary check\n\nQuestion: {question}\n\n"
                        f"Finding: {finding}\n\nEvidence: ../schema.json, synthetic only.\n")
        with (self.queue.parent.parent / "index.md").open("a") as index:
            index.write(f"\n[{assignment}]({directory.name}/README.md): {finding}\n")
        return path

    def test_d00_only_final_batch_and_distinct_final_definition_records(self):
        self.queue.write_text("# Fictional Discovery Plan\n\n## C01 DB00\n\n"
                              "Members: D00 only, completed orientation. Drafts and primary inputs suffice.\n"
                              "Next: no necessary Assignments; request Discovery Complete.\n")
        decision = "Current Batch Accepted and Discovery Complete"
        original, original_bytes = self.original("C01-DB00-r01", decision,
            "Actual fictional D00 report and evidence suffice; all five readiness criteria explicitly assessed.")
        self.event(f"Simulation only: {decision}, {original.name}; fresh Final Definition remains next.")
        final = self.workspace("final-task-definition", "C01", "reviewer-01", "C01-final-r01", "fictional-v1")
        self.assertNotEqual(final, self.discovery)
        result = context.context(self.root)
        self.assertEqual(result["authority"], "not_evaluated")
        self.assertEqual(original.read_bytes(), original_bytes)
        self.assertFalse((self.root / "03-execution").exists())
        self.assertFalse((self.root / "human-decisions.md").exists())

    def test_multiple_batches_and_changed_next_scope_preserve_corrections(self):
        self.queue.write_text("# Fictional Discovery Plan\n\n## C01 DB00\n\n"
                              "Members: D00 only, completed. Proposed DB01: D01 data shape.\n\n"
                              "## Proposed DB01\n\nD01: inspect synthetic schema; primary evidence and completion explicit.\n")
        first, data = self.original("C01-DB00-r01", "Corrections Required",
            "Proposed D01 requires unspecified source; no DB01 execution. F01 Medium: identify source.")
        self.event("F01 unresolved; next scope not approved", self.discovery)
        second, _ = self.original("C01-DB00-r02", "Current Batch Accepted and Next Batch Approved",
            "F01 closed on primary schema fixture; approve revised DB01 D01 data shape only. Readiness gap: format evidence.",
            "fictional-v2")
        self.event("F01 closed; only revised DB01 approved, later DB02 provisional", self.discovery,
                   "C01-DB00-r02", "fictional-v2")
        self.report("D01", "What format does the fictional input use?", "date and integer visitor_count")
        third, _ = self.original("C01-DB01-r01", "Current Batch Accepted and Discovery Complete",
            "D01 completed and indexed; synthetic schema supports all five readiness criteria.", "fictional-v3")
        history = records.read(self.discovery, "review", all_records=True)["records"]
        self.assertEqual([row["metadata"]["Submitted Versions"] for row in history], ["fictional-v1", "fictional-v2"])
        self.assertEqual(first.read_bytes(), data)
        self.assertEqual({p.name for p in self.original_root.iterdir()}, {first.name, second.name, third.name})

    def test_missing_evidence_and_empty_batch_are_not_promoted_by_helpers(self):
        for case in ("DB01 D01 has no primary schema evidence; required question remains unresolved",
                     "C02 empty DB00 has no D00 work; old acceptance alone cannot establish changed-scope sufficiency"):
            with self.subTest(case=case):
                receipt = self.event("Fictional unmet condition: " + case)
                self.assertNotIn("acceptance", receipt)
                self.assertNotIn("authority", receipt)
        path, _ = self.original("C01-DB01-r01", "Corrections Required",
            "F02 High: missing required primary evidence. A generic Accepted label would not supply it.")
        self.assertIn("missing required primary evidence", path.read_text())
        self.assertFalse((self.root / "03-execution").exists())

    def test_interrupted_pending_review_retains_identity_without_completion(self):
        round_id = "C01-DB01-r01"
        self.event(f"Fictional pending intent {round_id}; handle synthetic-17, source fictional-v2. Not completed.")
        self.event("Fictional check A persisted; F03 unresolved; interrupted before original", self.discovery,
                   round_id, "fictional-v2")
        before = (self.discovery / "review-ledger.md").read_bytes()
        recovered = records.read(self.discovery, "review", all_records=True)
        self.assertIn("F03 unresolved", recovered["records"][0]["markdown"])
        self.assertEqual(recovered["identity"]["Lineage"], "reviewer-01")
        self.assertFalse((self.original_root / (round_id + ".md")).exists())
        self.event("Retained fictional context recovered primary check A; F03 remains open", self.discovery,
                   round_id, "fictional-v2")
        self.assertTrue((self.discovery / "review-ledger.md").read_bytes().startswith(before))

    def test_replacement_has_fresh_checks_and_original_history_survives(self):
        original, original_bytes = self.original("C01-DB00-r01", "Current Batch Accepted and Next Batch Approved",
            "D00 complete; approve DB01 D01 format inspection only.")
        self.event("Fictional prior invocation ended; context lost; valid DB00 decision retained")
        replacement = self.workspace("discovery-batch", "C01", "reviewer-02", "C01-DB01-r01", "fictional-v2")
        self.assertEqual(records.read(replacement, "review", all_records=True)["records"], [])
        self.event("Fresh primary schema check, not inherited predecessor notes", replacement,
                   "C01-DB01-r01", "fictional-v2")
        self.assertEqual(records.read(replacement, "review", all_records=True)["records"][0]["id"], "RE001")
        self.assertEqual(original.read_bytes(), original_bytes)

    def test_no_new_assignment_reentry_records_fresh_sufficiency_and_approval_impact(self):
        self.report("D01", "What format does the fictional input use?", "date and integer visitor_count")
        original, data = self.original("C01-DB01-r01", "Current Batch Accepted and Discovery Complete",
            "Nonempty D01 schema evidence and completed-Batch decisions retained at fictional-v1.")
        self.queue.write_text("# Fictional Discovery Plan\n\n## C02 Re-entry\n\n"
            "No new Assignments. Retained D01 schema fixture and C01 DB01 original suffice for revised output labeling; "
            "data format unchanged. Compatibility limit: no new platform capability established.\n")
        self.event("C02 retained primary findings applicable; fresh Final sufficiency/readiness/approval-impact pending")
        final = self.workspace("final-task-definition", "C02", "reviewer-01", "C02-final-r01", "fictional-v2")
        self.event("Fresh fictional primary reassessment: all five readiness criteria; Discovery accounting, evidence "
                   "applicability/sufficiency and necessity. Sufficient/no-new-Discovery. Brief and Plan approval impact "
                   "separately waived, no reserved decision waived; required continued authority still separate.",
                   final, "C02-final-r01", "fictional-v2")
        self.assertFalse((self.workspaces / "C02-discovery").exists())
        self.assertFalse((self.original_root / "C02-DB00-r01.md").exists())
        self.assertEqual(original.read_bytes(), data)
        self.assertEqual(context.context(self.root)["authority"], "not_evaluated")

    def test_new_primary_question_requires_nonempty_reentry_discovery(self):
        self.event("C02 proposed new platform; retained evidence has no native capability proof. "
                   "Fresh Final assessment requires actual D02 investigation, not empty DB00 or self-waiver.")
        self.queue.write_text("# Fictional Discovery Plan\n\n## C02 DB02\n\n"
            "D02: inspect new synthetic capability fixture; required primary result and completion condition. "
            "Only changed necessary question; no repeated D00.\n")
        work = self.workspace("discovery-batch", "C02", "reviewer-01", "C02-DB02-r01", "fictional-v3")
        self.report("D02", "Does the synthetic capability fixture contain the required count type?",
                    "integer count_type present; fixture evidence only, no installed-client claim")
        self.event("Fictional D02 report indexed; actual nonempty completed scope, new primary evidence", work,
                   "C02-DB02-r01", "fictional-v3")
        self.original("C02-DB02-r01", "Current Batch Accepted and Discovery Complete",
            "D02 primary capability fixture resolves the question; all readiness criteria assessed. "
            "Fresh Final Definition and required authority remain.", "fictional-v3")
        self.assertFalse((self.original_root / "C02-DB00-r01.md").exists())

    def test_warning_and_no_warning_preserve_ordinary_owner_boundaries(self):
        first = self.event("Ordinary fictional check persisted; no warning, no special operation", self.discovery)
        task_before = (self.root / "task-ledger.md").read_bytes()
        identity = records.read(self.discovery, "review", only_pointer=True)["identity"]
        self.event("Actually stipulated synthetic context warning: unresolved F04, source fictional-v1, "
                   "pending original C01-DB00-r01; preserve own check/evidence/next action only", self.discovery)
        self.assertEqual((self.root / "task-ledger.md").read_bytes(), task_before)
        self.assertEqual(records.read(self.discovery, "review", only_pointer=True)["identity"], identity)
        self.assertIn(first["record"]["markdown"], (self.discovery / "review-ledger.md").read_text())
        self.assertFalse((self.root / "warning-state.json").exists())
        self.assertEqual(list(self.discovery.iterdir()), [self.discovery / "review-ledger.md"])

    def test_capped_wait_recovery_and_real_blocker_need_no_efficiency_gate(self):
        before = (self.discovery / "review-ledger.md").read_bytes()
        self.event("Fictional native handle synthetic-17 still pending after capped wait; re-enter supported waiting. "
                   "No new consent, duplicate invocation, suspension or efficiency proof; no completion inference.")
        self.event("Fictional required primary evidence inaccessible; block only affected review. Human pause, "
                   "authority and actual resource limit remain applicable; no fabricated acceptance.")
        history = records.read(self.root, "ledger", all_records=True)["records"]
        self.assertEqual(len(history), 2)
        self.assertEqual(list(self.original_root.iterdir()), [])
        self.assertFalse((self.root / "human-decisions.md").exists())
        self.assertEqual((self.discovery / "review-ledger.md").read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
