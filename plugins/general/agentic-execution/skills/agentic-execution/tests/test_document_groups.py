"""Production Group operations with fictional documents; no agent evaluation."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
from common import context, documents, storage
from test_document_cli import BRIEF, PLAN


class DocumentGroupTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="group-tests-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        for kind in ("brief", "plan"):
            documents.initialize(self.root, kind, "fictional", "Grouped Task", checkpointing="git")

    def path(self, kind):
        return self.root / f"01-task/task-{kind}.md"

    def add_objectives(self, count=3):
        for number in range(1, count + 1):
            documents.objective(self.root, "brief", "add", title=f"Result {number}", content=BRIEF)
            documents.objective(self.root, "plan", "add", f"O{number:02d}", content=PLAN)

    def read(self, kind, identity=None):
        return documents.group(self.root, kind, "read", identity)["record"]

    def regroup(self, kind, items, token=None):
        return documents.group(self.root, kind, "regroup", content=json.dumps(items),
                               expected_version=token or self.read(kind)["version"])

    def grouped_pair(self):
        self.add_objectives()
        self.regroup("brief", [{"title": "Prepare", "objectives": ["O01", "O02"]},
                               {"title": "Conclude", "objectives": ["O03"]}])
        self.regroup("plan", [{"id": "G01", "objectives": ["O01", "O02"]},
                              {"id": "G02", "objectives": ["O03"]}])

    def command(self, kind, *args, content="", expected=0):
        result = subprocess.run([sys.executable, "-B", str(SCRIPTS / kind / "groups.py"),
                                 str(self.root), *args], input=content.encode(), capture_output=True)
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        self.assertFalse(result.stderr)
        return json.loads(result.stdout)

    def test_full_content_pair_and_global_objectives_share_existing_parser(self):
        self.grouped_pair()
        for kind in ("brief", "plan"):
            data = self.path(kind).read_bytes()
            doc, _, objectives, _, _ = documents.parse(data, kind)
            self.assertEqual(list(objectives), ["O01", "O02", "O03"])
            self.assertTrue(all(h.level == 4 for h in objectives.values()))
            coverage = documents.coverage(self.root, kind, data)
            self.assertEqual(coverage["counterpart"]["gaps"], [])
            self.assertEqual(coverage["groups"][0]["objectives"], ["O01", "O02"])
            self.assertEqual(coverage["authority"], "not_evaluated")
            self.assertEqual(documents.objective(self.root, kind, "read", "O03")["record"]["id"], "O03")

    def test_empty_group_is_draft_gap_and_no_cascade_or_retired_id_reuse(self):
        first = documents.group(self.root, "brief", "add", title="First")["record"]
        self.assertEqual(first["id"], "G01")
        self.assertIn("G01/Objectives", documents.coverage(self.root, "brief", self.path("brief").read_bytes())["missing_required_content"])
        documents.group(self.root, "brief", "delete", "G01", expected_version=first["version"])
        self.assertEqual(documents.group(self.root, "brief", "add", title="Second")["record"]["id"], "G02")
        objective = documents.objective(self.root, "brief", "add", title="Member", content=BRIEF.replace("####", "#####"), group_id="G02")["record"]
        before = self.path("brief").read_bytes()
        with self.assertRaises(storage.RecordError):
            documents.group(self.root, "brief", "delete", "G02", expected_version=self.read("brief", "G02")["version"])
        self.assertEqual(self.path("brief").read_bytes(), before)
        documents.objective(self.root, "brief", "delete", "O01", expected_version=objective["version"])
        documents.group(self.root, "brief", "delete", "G02", expected_version=self.read("brief", "G02")["version"])
        self.assertEqual(documents.objective(self.root, "brief", "add", title="Flat again", content=BRIEF)["record"]["id"], "O02")

    def test_group_add_never_silently_reorganizes_flat_objectives(self):
        self.add_objectives(1)
        for kind in ("brief", "plan"):
            before = self.path(kind).read_bytes()
            self.command(kind, "add", *([] if kind == "brief" else ["G01"]), "--title", "Hidden move", expected=1)
            self.assertEqual(self.path(kind).read_bytes(), before)

    def test_grouped_objective_add_and_addressed_updates_use_parent_levels(self):
        documents.group(self.root, "brief", "add", title="Results")
        self.command("plan", "add", "G01")
        for kind, text in (("brief", BRIEF), ("plan", PLAN)):
            args = [] if kind == "brief" else ["O01"]
            result = subprocess.run([sys.executable, "-B", str(SCRIPTS / kind / "objectives.py"), str(self.root),
                                     "add", *args, "--title", "Member", "--group", "G01"],
                                    input=text.replace("####", "#####").encode(), capture_output=True)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            unit = documents.objective(self.root, kind, "read", "O01", block="References")["record"]
            changed = documents.objective(self.root, kind, "update", "O01", block="References", content="- Revised fictional reference.\n", expected_version=unit["version"])
            self.assertTrue(changed["record"]["markdown"].startswith("##### References"))
            with self.assertRaises(storage.RecordError):
                documents.objective(self.root, kind, "add", title="No Group", content=text)
        self.assertEqual(documents.coverage(self.root, "plan", self.path("plan").read_bytes())["counterpart"]["gaps"], [])

    def test_group_rename_preserves_member_bytes_and_localized_objective_tokens(self):
        self.grouped_pair()
        objective = documents.objective(self.root, "brief", "read", "O01")["record"]
        group = self.read("brief", "G01")
        documents.group(self.root, "brief", "update", "G01", title="Preparation", expected_version=group["version"])
        self.assertEqual(documents.objective(self.root, "brief", "read", "O01")["record"], objective)
        coverage = documents.coverage(self.root, "plan", self.path("plan").read_bytes())
        self.assertIn("G01: exact Group name mismatch", coverage["counterpart"]["gaps"])
        self.command("plan", "update", "G01", "--title", "Wrong", "--expected-version", self.read("plan", "G01")["version"], expected=1)
        self.command("plan", "update", "G01", "--expected-version", self.read("plan", "G01")["version"])

    def test_regroup_preserves_complete_records_fences_and_unrelated_regions(self):
        self.add_objectives(2)
        unit = documents.objective(self.root, "brief", "read", "O01")["record"]
        text = BRIEF + "\n```markdown\n### G99 | Example\n#### O88 | Literal\n```\n"
        documents.objective(self.root, "brief", "update", "O01", content=text, expected_version=unit["version"])
        before = self.path("brief").read_bytes()
        old = documents.parse(before, "brief")[2]
        old_doc = documents.parse(before, "brief")[0]
        records = {i: old_doc.data[h.start:h.end] for i, h in old.items()}
        self.regroup("brief", [{"title": "Ordered", "objectives": ["O02", "O01"]}])
        after = self.path("brief").read_bytes()
        self.assertEqual(after.split(b"\n## References", 1)[1], before.split(b"\n## References", 1)[1])
        doc, _, objectives, _, _ = documents.parse(after, "brief")
        self.assertEqual(list(objectives), ["O02", "O01"])
        for identity, h in objectives.items():
            self.assertEqual(documents.shift_objective(doc, h, 3), records[identity])
        self.regroup("brief", [])
        self.assertEqual(list(documents.parse(self.path("brief").read_bytes(), "brief")[2]), ["O02", "O01"])
        self.assertEqual(documents.parse(self.path("brief").read_bytes(), "brief")[1]["Group ID High-Water Mark"], "1")

    def test_regroup_uses_whole_collection_token_but_not_unrelated_sections(self):
        self.grouped_pair()
        basis = self.read("brief")["version"]
        unit = documents.objective(self.root, "brief", "read", "O01", block="Obligation")["record"]
        documents.objective(self.root, "brief", "update", "O01", block="Obligation", content="Changed premise.\n", expected_version=unit["version"])
        before = self.path("brief").read_bytes()
        with self.assertRaises(storage.RecordError):
            self.regroup("brief", [], basis)
        self.assertEqual(self.path("brief").read_bytes(), before)
        basis = self.read("brief")["version"]
        unit = documents.section(self.root, "brief", "read", ["Intended Outcome"])["record"]
        documents.section(self.root, "brief", "set", ["Intended Outcome"], "Unrelated framing.\n", unit["version"])
        self.regroup("brief", [], basis)

    def test_invalid_complete_specifications_fail_before_writing(self):
        self.add_objectives(2)
        before = self.path("brief").read_bytes()
        bad = [{}, {"groups": []}, [{"title": "Missing", "objectives": ["O01"]}],
               [{"title": "Duplicate", "objectives": ["O01", "O01", "O02"]}],
               [{"id": "G01", "title": "Unallocated", "objectives": ["O01", "O02"]}],
               [{"title": "Unknown", "objectives": ["O01", "O99"]}],
               [{"title": "Bad #", "objectives": ["O01", "O02"]}],
               [{"title": "Typed", "objectives": [1, "O02"]}]]
        for value in bad:
            with self.subTest(value=value), self.assertRaises(storage.RecordError):
                self.regroup("brief", value)
            self.assertEqual(self.path("brief").read_bytes(), before)
        self.command("brief", "regroup", "--expected-version", self.read("brief")["version"],
                     content='[{"title":"A","title":"B","objectives":["O01","O02"]}]', expected=1)
        self.assertEqual(self.path("brief").read_bytes(), before)

    def test_mixed_nested_misplaced_missing_watermark_and_deeper_structures_rejected(self):
        self.grouped_pair()
        data = self.path("brief").read_bytes()
        variants = [data.replace(b"#### O02", b"### O02"),
                    data.replace(b"#### O02", b"#### G03"),
                    data.replace(b"#### O02", b"#### O01"),
                    data.replace(b"##### References", b"#### References", 1),
                    data.replace(b"- **Group ID High-Water Mark:** 2\n", b""),
                    data.replace(b"##### Obligation", b"####### Obligation", 1),
                    data + b"\n### G99 | Misplaced\n"]
        for value in variants:
            with self.subTest(value=value), self.assertRaises(storage.RecordError):
                documents.parse(value, "brief")

    def test_global_dependencies_cycles_and_cross_group_delete_blockers(self):
        self.grouped_pair()
        for identity, dependency in (("O01", "O03"), ("O03", "O01")):
            unit = documents.objective(self.root, "brief", "read", identity, block="Dependencies")["record"]
            documents.objective(self.root, "brief", "update", identity, block="Dependencies", content=f"- {dependency}: required.\n", expected_version=unit["version"])
        coverage = documents.coverage(self.root, "brief", self.path("brief").read_bytes())
        self.assertEqual(coverage["dependency_cycles"], [["O01", "O03", "O01"]])
        with self.assertRaises(storage.RecordError):
            documents.objective(self.root, "brief", "delete", "O01", expected_version=documents.objective(self.root, "brief", "read", "O01")["record"]["version"])
        unit = documents.objective(self.root, "brief", "read", "O01", block="Dependencies")["record"]
        documents.objective(self.root, "brief", "update", "O01", block="Dependencies", content="- O99: absent.\n", expected_version=unit["version"])
        self.assertEqual(documents.coverage(self.root, "brief", self.path("brief").read_bytes())["missing_local_dependencies"], ["O99"])

    def test_counterpart_order_and_membership_gaps_are_not_semantic_acceptance(self):
        self.grouped_pair()
        self.regroup("brief", [{"id": "G02", "objectives": ["O02"]},
                               {"id": "G01", "objectives": ["O03", "O01"]}])
        gaps = documents.coverage(self.root, "plan", self.path("plan").read_bytes())["counterpart"]["gaps"]
        self.assertIn("Group identity/order mismatch", gaps)
        self.assertIn("G01: ordered membership mismatch", gaps)
        before = self.path("plan").read_bytes()
        with self.assertRaises(storage.RecordError):
            self.regroup("plan", [{"id": "G01", "objectives": ["O01", "O02"]}, {"id": "G02", "objectives": ["O03"]}])
        self.assertEqual(self.path("plan").read_bytes(), before)

    def test_level_six_tools_crud_and_deeper_regroup_rejection(self):
        self.grouped_pair()
        tool = documents.tool(self.root, "add", title="Local calculation", content="Fictional bounded method.\n", objective_id="O01")["record"]
        self.assertTrue(tool["markdown"].startswith("###### TS001"))
        changed = documents.tool(self.root, "update", "TS001", content="Changed method.\n", expected_version=tool["version"])["record"]
        documents.tool(self.root, "delete", "TS001", expected_version=changed["version"])
        self.assertEqual(documents.tool(self.root, "add", title="Next", content="Bounded method.\n", objective_id="O03")["record"]["id"], "TS002")
        self.regroup("brief", [])
        self.regroup("plan", [])
        tool = documents.tool(self.root, "read", "TS002")["record"]
        documents.tool(self.root, "update", "TS002", content="Method.\n\n###### Additional detail\n\nLiteral.\n", expected_version=tool["version"])
        self.regroup("brief", [{"title": "All", "objectives": ["O01", "O02", "O03"]}])
        before = self.path("plan").read_bytes()
        with self.assertRaises(storage.RecordError):
            self.regroup("plan", [{"id": "G03", "objectives": ["O01", "O02", "O03"]}])
        self.assertEqual(self.path("plan").read_bytes(), before)

    def test_regroup_noop_and_uncertain_or_lost_receipt_preserve_recovery_basis(self):
        self.grouped_pair()
        items = [{"id": "G01", "objectives": ["O01", "O02"]}, {"id": "G02", "objectives": ["O03"]}]
        path = self.path("brief")
        path.write_bytes(path.read_bytes().replace(b"Status:** Draft", b"Status:** Approved"))
        before = path.read_bytes()
        self.assertEqual(self.regroup("brief", items)["status"], "unchanged")
        self.assertEqual(path.read_bytes(), before)
        with patch("common.storage.os.replace", side_effect=OSError("injected")):
            with self.assertRaises(storage.RecordError) as error:
                self.regroup("brief", [])
        self.assertEqual(error.exception.write_state, "uncertain")
        self.assertEqual(path.read_bytes(), before)
        original = storage.replace
        def lose_receipt(snapshot, after):
            original(snapshot, after)
            raise storage.RecordError("injected lost receipt", write_state="uncertain")
        with patch("common.storage.replace", side_effect=lose_receipt), self.assertRaises(storage.RecordError):
            self.regroup("brief", [])
        doc, fields, objectives, _, _ = documents.parse(path.read_bytes(), "brief")
        self.assertFalse(documents.groups(doc))
        self.assertEqual(fields["Group ID High-Water Mark"], "2")
        self.assertEqual(list(objectives), ["O01", "O02", "O03"])

    def test_only_heading_depth_changes_and_full_objective_updates_remain_addressed(self):
        self.add_objectives(1)
        path = self.path("brief")
        path.write_bytes(path.read_bytes().replace(b"### O01 | Result 1\n", b"  ### O01 | Result 1 ###\n"))
        old = documents.objective(self.root, "brief", "read", "O01")["record"]["markdown"].encode()
        self.regroup("brief", [{"title": "Results", "objectives": ["O01"]}])
        doc, _, objectives, _, _ = documents.parse(path.read_bytes(), "brief")
        self.assertEqual(documents.shift_objective(doc, objectives["O01"], 3), old)
        record = documents.objective(self.root, "brief", "read", "O01")["record"]
        updated = documents.objective(self.root, "brief", "update", "O01", title="Renamed", content=BRIEF.replace("####", "#####"), expected_version=record["version"])
        self.assertTrue(updated["record"]["markdown"].startswith("#### O01 | Renamed"))
        group = self.command("brief", "read", "G01")["record"]
        self.assertEqual(group["id"], "G01")

    def test_actual_prettier_lf_crlf_and_complete_context_preserve_group_contract(self):
        self.grouped_pair()
        documents.tool(self.root, "add", title="Local tool", content="Fictional scope.\n", objective_id="O01")
        prettier = SCRIPTS.parents[5] / "node_modules/prettier/bin/prettier.cjs"
        for newline in (b"\n", b"\r\n"):
            for kind in ("brief", "plan"):
                path = self.path(kind)
                before_doc = documents.parse(path.read_bytes(), kind)[0]
                headings = [(h.level, h.title) for h in before_doc.headings]
                output = subprocess.run(["node", str(prettier), "--parser", "markdown", "--prose-wrap", "always", "--print-width", "30"],
                                        input=path.read_bytes(), capture_output=True, check=True).stdout
                path.write_bytes(output.replace(b"\n", newline))
                doc = documents.parse(path.read_bytes(), kind)[0]
                self.assertEqual([(h.level, h.title) for h in doc.headings], headings)
                self.assertEqual(documents.coverage(self.root, kind, path.read_bytes())["counterpart"]["gaps"], [])
                self.assertEqual(context.context(self.root)["items"][kind]["markdown"].encode(), path.read_bytes())
                unit = documents.objective(self.root, kind, "read", "O01", block="References")["record"]
                documents.objective(self.root, kind, "update", "O01", block="References", content="- Formatted source.\n", expected_version=unit["version"])
                self.assertEqual(documents.parse(path.read_bytes(), kind)[0].newline, newline)


if __name__ == "__main__":
    unittest.main()
