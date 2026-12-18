"""Literal complete-record retrieval, never semantic authority resolution."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
from common import records, storage

FIELDS = {"Time": "2026-12-04 12:00:00Z", "Time Basis": "captured"}
POINTER = "- **Phase:** Definition\n- **Focus:** Fictional filter\n- **Next:** Read records\n"


class RecordFilterTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="record-filter-tests-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        records.initialize(self.root, "ledger", POINTER)
        self.first = records.add(self.root, "ledger", "Literal .* [x]", "Body $VALUE.\n\n```markdown\n### LE999 | Fenced match\n```\n", FIELDS)["record"]
        records.add(self.root, "ledger", "Other", "Body without the literal.\n", FIELDS)
        records.add(self.root, "ledger", "Literal .* [x]", "Body $VALUE.\n", FIELDS)

    def test_literal_title_body_metadata_fence_and_case_sensitivity(self):
        for literal, ids in ((".* [x]", ["LE001", "LE003"]), ("$VALUE", ["LE001", "LE003"]),
                             (FIELDS["Time"], ["LE001", "LE002", "LE003"]), ("Fenced match", ["LE001"]),
                             ("$value", []), (".*regex", [])):
            with self.subTest(literal=literal):
                result = records.read(self.root, "ledger", contains=literal)
                self.assertEqual([item["id"] for item in result["records"]], ids)
                self.assertEqual(result["coverage"]["matched_records"], len(ids))
        self.assertEqual(records.read(self.root, "ledger", contains="Fenced match")["records"][0], self.first)

    def test_limit_after_filtering_compact_and_explicit_omissions(self):
        result = records.read(self.root, "ledger", contains=".*", limit=1)
        self.assertEqual(result["records"], [self.first])
        self.assertEqual(result["coverage"], {"total_records": 3, "selected_records": 1,
                                             "matched_records": 2, "omitted_matches": 1, "full_collection": False})
        compact = records.read(self.root, "ledger", contains=".*", listing=True)
        self.assertEqual([item["id"] for item in compact["records"]], ["LE001", "LE003"])
        self.assertNotIn("markdown", compact["records"][0])
        self.assertEqual(compact["records"][0]["metadata"], FIELDS)
        self.assertFalse(compact["coverage"]["full_collection"])
        self.assertEqual(records.read(self.root, "ledger", contains="absent", limit=1)["records"], [])

    def test_invalid_combinations_and_limits_fail_without_partial_results(self):
        for arguments in ({"contains": ""}, {"contains": ".*", "all_records": True},
                          {"contains": ".*", "identities": ("LE001",)}, {"contains": ".*", "last": 1},
                          {"contains": ".*", "only_pointer": True}, {"contains": ".*", "limit": 0},
                          {"contains": ".*", "limit": -1}, {"contains": ".*", "limit": True},
                          {"all_records": True, "limit": 1}):
            with self.subTest(arguments=arguments), self.assertRaises(storage.RecordError):
                records.read(self.root, "ledger", **arguments)

    def test_cli_selection_and_old_selectors_remain_available(self):
        def command(*args, expected=0):
            result = subprocess.run([sys.executable, "-B", str(SCRIPTS / "ledger/read.py"), str(self.root), *args], capture_output=True)
            self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
            self.assertFalse(result.stderr)
            return json.loads(result.stdout)
        result = command("--contains", ".*", "--list", "--limit", "1")
        self.assertEqual(result["records"][0]["id"], "LE001")
        self.assertEqual(result["coverage"]["omitted_matches"], 1)
        self.assertEqual(len(command("--all")["records"]), 3)
        self.assertEqual(command("--last", "1")["records"][0]["id"], "LE003")
        self.assertEqual([item["id"] for item in command("LE003", "LE001")["records"]], ["LE001", "LE003"])
        command("--pointer", "--contains", ".*", expected=1)
        command("--list", "--limit", "1", expected=1)

    def test_malformed_later_history_is_never_filtered_away(self):
        path = self.root / "task-ledger.md"
        path.write_bytes(path.read_bytes()[:-1])
        with self.assertRaises(storage.RecordError):
            records.read(self.root, "ledger", contains="Fenced match", limit=1)

    def test_literal_full_records_survive_actual_prettier_crlf(self):
        path = self.root / "task-ledger.md"
        prettier = SCRIPTS.parents[5] / "node_modules/prettier/bin/prettier.cjs"
        output = subprocess.run(["node", str(prettier), "--parser", "markdown", "--prose-wrap", "always", "--print-width", "35",
                                 "--end-of-line", "crlf"], input=path.read_bytes(), capture_output=True, check=True).stdout
        path.write_bytes(output)
        all_records = records.read(self.root, "ledger", all_records=True)["records"]
        result = records.read(self.root, "ledger", contains="Fenced match")["records"][0]
        self.assertEqual(result, all_records[0])
        self.assertIn("\r\n", result["markdown"])


if __name__ == "__main__":
    unittest.main()
