"""Offline fictional review recovery; no client, model or gate is invoked."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SKILL = Path(__file__).resolve().parents[2] / "skills/agentic-execution"
SCRIPTS = SKILL / "scripts"
sys.path.insert(0, str(SCRIPTS))
from common import records, review, timing


class ReviewRecoveryTests(unittest.TestCase):
    def test_all_role_interrupted_reviews_recover_primary_check_and_unresolved_issue(self):
        for role in review.ROLES:
            with self.subTest(role=role), tempfile.TemporaryDirectory(prefix="synthetic-review-eval-") as temporary:
                root = Path(temporary)
                scope = "C01" if role in ("discovery-batch", "final-task-definition") else "B01" if role == "combined-execution-batch" else "Task"
                workspace = Path(review.allocate(root, role, scope, "reviewer-01")["artifact"])
                identity = {"Task": "fictional", "Role": role, "Scope": scope, "Lineage": "reviewer-01", "Skill Revision": "synthetic-revision"}
                pointer = ("- **Assignment:** synthetic scope\n- **Round:** synthetic-r01\n- **Submitted Versions:** v1\n"
                           "- **Focus:** Check dependent calculation\n- **Next:** Resolve F01\n")
                records.initialize(workspace, "review", pointer, identity=identity)
                primary = workspace / "primary.json"
                primary.write_text(json.dumps({"values": [2, 3, 7]}))
                evidence = {"claim": "sum", "version": "v1", "dependencies": ["primary.json"], "actual": sum(json.loads(primary.read_text())["values"])}
                (workspace / "check.json").write_text(json.dumps(evidence))
                fields = {**timing.capture("now"), "Round": "synthetic-r01", "Submitted Versions": "v1"}
                records.add(workspace, "review", "Synthetic primary check", "Sum checked from primary.json; check.json retains method/result. F01 unresolved: dependent evidence unavailable.\n", fields)
                records.add(workspace, "review", "Synthetic material interruption", "Interrupted before verdict; F01 remains unresolved. No actual invocation simulated as completed.\n", fields)
                # Fresh process has no prior conversation. Reconcile primary data,
                # actual saved result and full event history, not pointer labels.
                process = subprocess.run([sys.executable, str(SCRIPTS / "review-ledger/read.py"), str(workspace), "--all"],
                                         capture_output=True, check=True)
                recovered = json.loads(process.stdout)
                self.assertEqual(recovered["identity"], identity)
                self.assertTrue(recovered["coverage"]["full_collection"])
                self.assertEqual(json.loads((workspace / "check.json").read_text())["actual"], 12)
                self.assertIn("F01 unresolved", recovered["records"][0]["markdown"])
                self.assertFalse((root / "original-r01.md").exists())
                self.assertNotIn("accepted", recovered)
                primary.write_text(json.dumps({"values": [2, 3, 8]}))
                self.assertNotEqual(sum(json.loads(primary.read_text())["values"]), evidence["actual"])
                records.add(workspace, "review", "Synthetic applicability assessment", "v2 changes primary.json: prior sum check is stale. F01 unresolved; recheck required.\n",
                            {**timing.capture("now"), "Round": "synthetic-r02", "Submitted Versions": "v2"})
                history = records.read(workspace, "review", all_records=True)["records"]
                self.assertEqual([r["metadata"]["Submitted Versions"] for r in history], ["v1", "v1", "v2"])
                replacement = Path(review.allocate(root, role, scope, "reviewer-02")["artifact"])
                records.initialize(replacement, "review", pointer, identity={**identity, "Lineage": "reviewer-02"})
                self.assertEqual(records.read(replacement, "review", all_records=True)["records"], [])
                self.assertEqual(len(records.read(workspace, "review", all_records=True)["records"]), 3)


if __name__ == "__main__":
    unittest.main()
