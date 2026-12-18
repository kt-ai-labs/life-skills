"""Explicit recorded relationships never establish actual authority or scope."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
from common import records, storage

FIELDS = {"Time": "2026-12-04 12:00:00Z", "Time Basis": "captured", "Actor": "Human",
          "Scope": "Fictional scope", "Disposition": "Recorded"}
CONTENT = "#### Decision\n\nFictional conditional choice.\n\n#### Basis\n\nSynthetic input.\n"


class DecisionRelationshipTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="decision-relationships-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        records.initialize(self.root, "human")

    def add(self, **links):
        return records.add(self.root, "human", "Fictional choice", CONTENT, {**FIELDS, **links})["record"]

    def view(self, **args):
        return records.read(self.root, "human", effective=True, **args)

    def test_chain_and_revocation_have_explicit_witnesses_and_original_bytes(self):
        first = self.add()
        before = (self.root / "human-decisions.md").read_bytes()
        self.add(Supersedes="HD001")
        self.add(Supersedes="HD002")
        result = self.view()
        self.assertEqual([i["id"] for i in result["records"]], ["HD003"])
        self.assertEqual([i["id"] for i in result["coverage"]["excluded"]], ["HD001", "HD002"])
        self.assertEqual(result["coverage"]["excluded"][0]["witnesses"][0]["id"], "HD002")
        self.add(Revokes="HD003")
        self.assertEqual([i["id"] for i in self.view()["records"]], ["HD004"])
        self.assertTrue((self.root / "human-decisions.md").read_bytes().startswith(before))
        self.assertEqual(records.read(self.root, "human", identities=("HD001",))["records"][0], first)

    def test_competing_replacements_remain_visible_until_explicit_resolution(self):
        self.add()
        self.add(Supersedes="HD001")
        self.add(Supersedes="HD001")
        self.assertEqual([i["id"] for i in self.view()["records"]], ["HD001", "HD002", "HD003"])
        self.assertEqual(self.view()["coverage"]["warnings"][0]["kind"], "competing_replacements")
        self.add(Supersedes="HD002, HD003")
        self.assertEqual([i["id"] for i in self.view()["records"]], ["HD004"])
        self.assertEqual(self.view()["coverage"]["warnings"], [])

    def test_refinement_conflict_legacy_and_conditions_are_not_omitted(self):
        self.add()
        self.add(Refines="HD001")
        self.add(**{"Conflicts With": "HD002"})
        result = self.view(listing=True)
        self.assertEqual([i["id"] for i in result["records"]], ["HD001", "HD002", "HD003"])
        self.assertNotIn("markdown", result["records"][0])
        self.assertEqual(result["coverage"]["undeclared_relationship_ids"], ["HD001"])
        self.assertEqual(result["coverage"]["authority"], "not_evaluated")
        self.add(Supersedes="HD002, HD003")
        self.assertEqual(self.view()["coverage"]["warnings"], [])
        self.assertEqual([i["id"] for i in self.view()["records"]], ["HD001", "HD004"])

    def test_invalid_links_fail_before_any_append(self):
        self.add()
        path = self.root / "human-decisions.md"
        original = path.read_bytes()
        for links in ({"Supersedes": "HD999"}, {"Supersedes": "HD002"}, {"Supersedes": "HD001 HD001"},
                      {"Supersedes": "HD001", "Revokes": "HD001"}, {"Supersedes": "HD01"},
                      {"supersedes": "HD001"}, {"Superseded By": "HD001"}, {"Refines": ""}):
            with self.subTest(links=links), self.assertRaises(storage.RecordError):
                self.add(**links)
            self.assertEqual(path.read_bytes(), original)

    def test_all_source_is_checked_and_selector_conflicts_fail(self):
        self.add()
        for args in ({"all_records": True}, {"contains": "choice"}, {"limit": 1}, {"identities": ("HD001",)}):
            with self.subTest(args=args), self.assertRaises(storage.RecordError):
                self.view(**args)
        with self.assertRaises(storage.RecordError):
            records.read(self.root, "agentic", effective=True)
        path = self.root / "human-decisions.md"
        path.write_bytes(path.read_bytes()[:-1])
        with self.assertRaises(storage.RecordError):
            self.view()

    def test_cli_and_actual_prettier_crlf_keep_complete_history(self):
        self.add()
        command = [sys.executable, "-B", str(SCRIPTS / "human-decisions/append.py"), str(self.root),
                   "--title", "Replacement", "--actor", "Human", "--scope", "Fictional scope", "--disposition",
                   "Recorded", "--time-kind", "now", "--supersedes", "HD001"]
        subprocess.run(command, input=CONTENT.encode(), capture_output=True, check=True)
        path = self.root / "human-decisions.md"
        prettier = SCRIPTS.parents[5] / "node_modules/prettier/bin/prettier.cjs"
        formatted = subprocess.run(["node", str(prettier), "--parser", "markdown", "--print-width", "30",
                                    "--prose-wrap", "always", "--end-of-line", "crlf"], input=path.read_bytes(),
                                   capture_output=True, check=True).stdout
        path.write_bytes(formatted)
        result = subprocess.run([sys.executable, "-B", str(SCRIPTS / "human-decisions/read.py"), str(self.root),
                                 "--recorded-effective", "--list"], capture_output=True, check=True)
        self.assertEqual(json.loads(result.stdout)["records"][0]["id"], "HD002")
        self.assertEqual(len(records.read(self.root, "human", all_records=True)["records"]), 2)
        self.assertIn("\r\n", self.view()["records"][0]["markdown"])


if __name__ == "__main__":
    unittest.main()
