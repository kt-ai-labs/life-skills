"""Synthetic addressed document operations, retired identities and draft coverage."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import quote, unquote, urlsplit

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
from common import documents, storage

BRIEF = "#### Obligation\n\nVerify a fictional result.\n\n#### Dependencies\n\n- None.\n\n#### References\n\n- Fictional request, R1.\n"
PLAN = "#### Dependencies\n\n- None.\n\n#### Strategy\n\nUse synthetic fixtures.\n\n#### Key Assumptions / Decisions\n\n- Proposed only.\n\n#### Expected Evidence\n\n- Reproducible synthetic result.\n\n#### Verification\n\n- Recompute.\n\n#### References\n\n- Fictional method.\n"


class DocumentCliTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="draft-tests-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        documents.initialize(self.root, "brief", "fictional", "Synthetic Task")
        documents.initialize(self.root, "plan", "fictional", "Synthetic Task", checkpointing="git")

    def command(self, script, *args, content="", expected=0):
        process = subprocess.run([sys.executable, str(SCRIPTS / script), str(self.root), *args], input=content.encode(), capture_output=True, cwd=self.root)
        self.assertEqual(process.returncode, expected, process.stdout + process.stderr)
        self.assertFalse(process.stderr)
        return json.loads(process.stdout)

    def add(self, name="Verify", content=BRIEF):
        return documents.objective(self.root, "brief", "add", title=name, content=content)

    def read(self, kind, identity, block=None):
        return documents.objective(self.root, kind, "read", identity, block=block)["record"]

    def test_init_is_exclusive_partial_and_has_recoverable_markdown_metadata(self):
        path = self.root / "01-task/task-brief.md"
        original = path.read_bytes()
        self.command("brief/init.py", "--task-id", "fictional", "--title", "Synthetic Task", expected=1)
        self.assertEqual(path.read_bytes(), original)
        result = documents.coverage(self.root, "brief", original)
        self.assertIn("framing", result["missing_required_content"])
        self.assertIn("Objectives", result["missing_required_content"])
        self.assertEqual(result["authority"], "not_evaluated")
        self.assertEqual(documents.parse(original, "brief")[1]["Objective ID High-Water Mark"], "0")

    def test_misplaced_numeric_identities_reject_mutation_without_writes(self):
        for kind, identities in (("brief", ("O02", "O02suffix", "G01", "G01suffix", "O02 | Second", "G01 | Related")),
                                 ("plan", ("TS001", "TS001suffix", "TS001 | Tool"))):
            path = self.root / f"01-task/task-{kind}.md"
            baseline = path.read_bytes()
            for newline in (b"\n", b"\r\n"):
                path.write_bytes(baseline.replace(b"\n", newline))
                before = path.read_bytes()
                for identity in identities:
                    with self.subTest(kind=kind, newline=newline, identity=identity):
                        content = f"### {identity}\n\nFictional detail.\n"
                        with self.assertRaises(storage.RecordError) as caught:
                            documents.section(self.root, kind, "set", ["Notes"], content)
                        self.assertEqual(caught.exception.code, "invalid_structure")
                        self.assertEqual(caught.exception.write_state, "not_written")
                        result = self.command(f"{kind}/section.py", "set", "Notes", content=content, expected=1)
                        self.assertEqual(result["error"]["code"], "invalid_structure")
                        self.assertEqual(path.read_bytes(), before)

    def test_ordinary_and_fenced_identity_mentions_remain_valid(self):
        content = ("### Notes for O02\n\nFictional detail.\n\n"
                   "```markdown\n### O02\n### G01suffix\n### TS001\n```\n")
        for kind in ("brief", "plan"):
            path = self.root / f"01-task/task-{kind}.md"
            baseline = path.read_bytes()
            for newline in (b"\n", b"\r\n"):
                with self.subTest(kind=kind, newline=newline):
                    path.write_bytes(baseline.replace(b"\n", newline))
                    result = self.command(f"{kind}/section.py", "set", "Notes", content=content)
                    self.assertEqual(result["status"], "updated")
                    before = path.read_bytes()
                    documents.parse(before, kind)
                    retrieved = self.command(f"{kind}/section.py", "read", "Notes")["record"]["markdown"]
                    self.assertIn("### Notes for O02", retrieved)
                    self.assertIn("### G01suffix", retrieved)
                    self.assertEqual(path.read_bytes(), before)

    def test_plan_init_requires_explicit_mode_and_never_defaults_or_creates_git(self):
        destination = self.root / "new" / "task-plan.md"
        for args in ((), ("--checkpointing", "archive")):
            with self.subTest(args=args):
                self.command("plan/init.py", "--task-id", "fictional", "--title", "Synthetic",
                             "--path", "new/task-plan.md", *args, expected=1)
                self.assertFalse(destination.parent.exists())
        with self.assertRaises(storage.RecordError):
            documents.initialize(self.root, "plan", "fictional", "Synthetic", override="new/task-plan.md")
        self.assertFalse(destination.parent.exists())
        for mode, persisted in documents.CHECKPOINTING.items():
            with self.subTest(mode=mode):
                path = f"{mode}/task-plan.md"
                receipt = self.command("plan/init.py", "--task-id", "fictional", "--title", "Synthetic",
                                       "--checkpointing", mode, "--path", path)
                self.assertIn(f"## Checkpointing\n\n{persisted}\n", receipt["markdown"])
                self.assertNotIn("Checkpointing", receipt["coverage"]["missing_required_content"])
                self.assertEqual(receipt["coverage"]["authority"], "not_evaluated")
                self.assertEqual((self.root / path).read_text(), receipt["markdown"])
        self.assertFalse((self.root / ".git").exists())

    def test_checkpointing_update_is_addressed_versioned_and_not_authority(self):
        path = self.root / "01-task/task-plan.md"
        original = self.command("plan/section.py", "read", "Checkpointing")["record"]
        other = self.command("plan/section.py", "read", "Overall strategy")["record"]
        created = documents.parse(path.read_bytes(), "plan")[1]["Created"]
        changed = self.command("plan/section.py", "set", "checkpointing", "--expected-version", original["version"],
                               content="Disabled by human\n")
        self.assertEqual(changed["record"]["markdown"], "## Checkpointing\n\nDisabled by human\n")
        self.assertEqual(changed["coverage"]["authority"], "not_evaluated")
        self.assertEqual(self.command("plan/section.py", "read", "Overall strategy")["record"], other)
        self.assertEqual(documents.parse(path.read_bytes(), "plan")[1]["Created"], created)
        before = path.read_bytes()
        self.command("plan/section.py", "set", "Checkpointing", "--expected-version", original["version"],
                     content="Git\n", expected=1)
        self.assertEqual(path.read_bytes(), before)
        self.command("plan/section.py", "set", "Checkpointing", "--expected-version", changed["record"]["version"],
                     content="Git\n")
        self.assertEqual(self.command("plan/section.py", "read", "Checkpointing")["record"]["markdown"], original["markdown"])

    def test_checkpointing_cannot_be_deleted_emptied_or_given_extra_content(self):
        path = self.root / "01-task/task-plan.md"
        current = self.command("plan/section.py", "read", "Checkpointing")["record"]
        before = path.read_bytes()
        self.command("plan/section.py", "delete", "Checkpointing", "--expected-version", current["version"], expected=1)
        self.assertEqual(path.read_bytes(), before)
        for content in ("", "Disabled\n", "git\n", "Archive\n", "Git\n\nExtra policy.\n", "Git\n\n### Detail\n\nText\n"):
            with self.subTest(content=content):
                self.command("plan/section.py", "set", "Checkpointing", "--expected-version", current["version"],
                             content=content, expected=1)
                self.assertEqual(path.read_bytes(), before)
        self.command("plan/section.py", "set", "Checkpointing", "Detail", content="Text\n", expected=1)
        self.assertEqual(path.read_bytes(), before)

    def test_missing_checkpointing_is_an_explicit_draft_gap_not_a_default_or_migration(self):
        path = self.root / "01-task/task-plan.md"
        path.write_bytes(path.read_bytes().replace(b"## Checkpointing\n\nGit\n\n", b""))
        before = path.read_bytes()
        coverage = documents.coverage(self.root, "plan", before)
        self.assertIn("Checkpointing", coverage["missing_required_content"])
        self.command("plan/section.py", "read", "Checkpointing", expected=1)
        self.assertEqual(path.read_bytes(), before)
        added = self.command("plan/section.py", "set", "Checkpointing", content="Git\n")
        self.assertNotIn("Checkpointing", added["coverage"]["missing_required_content"])
        self.assertEqual(added["coverage"]["authority"], "not_evaluated")

    def test_checkpointing_noop_preserves_approval_time_and_unrelated_bytes(self):
        path = self.root / "01-task/task-plan.md"
        path.write_bytes(path.read_bytes().replace(b"Status:** Draft", b"Status:** Approved"))
        before = path.read_bytes()
        record = self.command("plan/section.py", "read", "Checkpointing")["record"]
        receipt = self.command("plan/section.py", "set", "Checkpointing", "--expected-version", record["version"], content="Git\n")
        self.assertEqual(receipt["status"], "unchanged")
        self.assertEqual(path.read_bytes(), before)

    def test_profile_configuration_preserves_status_not_authority_or_strategic_bytes(self):
        path = self.root / "01-task/task-plan.md"
        for status in ("Draft", "Approved"):
            with self.subTest(status=status):
                data = path.read_bytes()
                current_status = documents.parse(data, "plan")[1]["Status"]
                path.write_bytes(data.replace(f"Status:** {current_status}".encode(), f"Status:** {status}".encode()))
                before = path.read_bytes()
                fields = documents.parse(before, "plan")[1]
                profiles = self.command("plan/section.py", "read", "Reviewer Profiles")["record"]
                changed = self.command("plan/section.py", "set", "reviewer profiles", "--expected-version", profiles["version"],
                                       content=f"Proposed fictional {status} mapping.\n\n### Codex\n\n- All roles: synthetic profile.\n")
                after = path.read_bytes()
                after_fields = documents.parse(after, "plan")[1]
                self.assertEqual(after_fields["Status"], status)
                self.assertEqual(after_fields["Created"], fields["Created"])
                self.assertEqual(after.split(b"## Checkpointing", 1)[1], before.split(b"## Checkpointing", 1)[1])
                self.assertTrue(changed["verification"]["document_status_preserved"])
                self.assertEqual(changed["coverage"]["authority"], "not_evaluated")
                nested = self.command("plan/section.py", "read", "Reviewer Profiles", "Codex")["record"]
                self.command("plan/section.py", "set", "Reviewer Profiles", "Codex", "--expected-version", nested["version"], content="- Changed fictional profile.\n")
                nested = self.command("plan/section.py", "read", "Reviewer Profiles", "Codex")["record"]
                self.command("plan/section.py", "delete", "Reviewer Profiles", "Codex", "--expected-version", nested["version"])
                self.assertEqual(documents.parse(path.read_bytes(), "plan")[1]["Status"], status)
        for name, content in (("Overall strategy", "Changed strategy.\n"), ("Checkpointing", "Disabled by human\n")):
            with self.subTest(section=name):
                path.write_bytes(path.read_bytes().replace(b"Status:** Draft", b"Status:** Approved"))
                record = self.command("plan/section.py", "read", name)["record"]
                changed = self.command("plan/section.py", "set", name, "--expected-version", record["version"], content=content)
                self.assertEqual(documents.parse(path.read_bytes(), "plan")[1]["Status"], "Draft")
                self.assertNotIn("document_status_preserved", changed["verification"])

    def test_profile_changes_update_time_but_noop_and_invalid_updates_never_write(self):
        path = self.root / "01-task/task-plan.md"
        profiles = self.command("plan/section.py", "read", "Reviewer Profiles")["record"]
        with patch("common.documents.timing.capture", return_value={"Time": "2026-12-05 10:00:00Z"}):
            changed = documents.section(self.root, "plan", "set", ["Reviewer Profiles"], "Fictional profile.\n", profiles["version"])
        self.assertEqual(documents.parse(path.read_bytes(), "plan")[1]["Last Updated"], "2026-12-05 10:00:00Z")
        before = path.read_bytes()
        same = self.command("plan/section.py", "set", "Reviewer Profiles", "--expected-version", changed["record"]["version"], content="Fictional profile.\n")
        self.assertEqual(same["status"], "unchanged")
        self.assertEqual(path.read_bytes(), before)
        for operation, token, content in (("set", profiles["version"], "Stale.\n"),
                                          ("set", changed["record"]["version"], "## Overall strategy\n\nInjection.\n"),
                                          ("delete", changed["record"]["version"], "")):
            self.command("plan/section.py", operation, "Reviewer Profiles", "--expected-version", token, content=content, expected=1)
            self.assertEqual(path.read_bytes(), before)
        self.command("brief/section.py", "set", "Reviewer Profiles", content="Not Plan configuration.\n")
        self.assertEqual(documents.parse((self.root / "01-task/task-brief.md").read_bytes(), "brief")[1]["Status"], "Draft")

    def test_profile_configuration_survives_actual_prettier_crlf_without_promoting_draft(self):
        path = self.root / "01-task/task-plan.md"
        record = self.command("plan/section.py", "read", "Reviewer Profiles")["record"]
        self.command("plan/section.py", "set", "Reviewer Profiles", "--expected-version", record["version"], content="Proposed fictional profiles.\n")
        path.write_bytes(path.read_bytes().replace(b"Status:** Draft", b"Status:** Approved"))
        prettier = SCRIPTS.parents[5] / "node_modules/prettier/bin/prettier.cjs"
        output = subprocess.run(["node", str(prettier), "--parser", "markdown", "--prose-wrap", "always", "--print-width", "30"],
                                input=path.read_bytes(), capture_output=True, check=True).stdout
        path.write_bytes(output.replace(b"\n", b"\r\n"))
        before = path.read_bytes()
        record = self.command("plan/section.py", "read", "Reviewer Profiles")["record"]
        changed = self.command("plan/section.py", "set", "Reviewer Profiles", "--expected-version", record["version"], content="Confirmed fictional profiles.\n")
        self.assertEqual(documents.parse(path.read_bytes(), "plan")[1]["Status"], "Approved")
        self.assertNotIn(b"\n", path.read_bytes().replace(b"\r\n", b""))
        self.assertEqual(path.read_bytes().split(b"## Checkpointing", 1)[1], before.split(b"## Checkpointing", 1)[1])
        self.assertEqual(changed["coverage"]["authority"], "not_evaluated")

    def test_disabled_mode_survives_actual_prettier_wrapping_crlf_and_later_mutation(self):
        path = self.root / "01-task/task-plan.md"
        record = self.command("plan/section.py", "read", "Checkpointing")["record"]
        self.command("plan/section.py", "set", "Checkpointing", "--expected-version", record["version"], content="Disabled by human\n")
        prettier = SCRIPTS.parents[5] / "node_modules/prettier/bin/prettier.cjs"
        output = subprocess.run(["node", str(prettier), "--parser", "markdown", "--prose-wrap", "always", "--print-width", "12"],
                                input=path.read_bytes(), capture_output=True, check=True).stdout
        path.write_bytes(output.replace(b"\n", b"\r\n"))
        record = self.command("plan/section.py", "read", "Checkpointing")["record"]
        self.assertEqual(" ".join(record["markdown"].split()[2:]), "Disabled by human")
        self.command("plan/section.py", "set", "Checkpointing", "--expected-version", record["version"], content="Git\n")
        self.assertNotIn(b"\n", path.read_bytes().replace(b"\r\n", b""))
        self.assertFalse((self.root / ".git").exists())

    def test_plan_brief_mapped_links_parse_and_resolve_before_and_after_prettier(self):
        prettier = SCRIPTS.parents[5] / "node_modules/prettier"
        probe = """
import fs from 'node:fs';
import {pathToFileURL} from 'node:url';
const markdown = (await import(pathToFileURL(process.argv[1]))).default;
const prettier = await import(pathToFileURL(process.argv[2]));
const input = fs.readFileSync(0, 'utf8');
function links(node) {
  return [...(node.type === 'link' ? [node.url] : []),
          ...(node.children || []).flatMap(links)];
}
const formatted = await prettier.format(input, {
  parser: 'markdown', plugins: [markdown], proseWrap: 'always', printWidth: 30
});
console.log(JSON.stringify({before: links(markdown.parsers.markdown.parse(input)),
  after: links(markdown.parsers.markdown.parse(formatted))}));
"""
        for index, name in enumerate(("source brief.md", "source#brief.md", "source%20brief.md",
                                      "source(brief).md", "caf\u00e9-\u5b9a\u4e49.md", "combined (#%) \u00e9.md")):
            with self.subTest(name=name):
                brief = Path("mapped sources") / name
                plan = Path("plan copies") / f"plan-{index}.md"
                self.command("brief/init.py", "--task-id", "fictional", "--title", "Synthetic Task", "--path", str(brief))
                receipt = self.command("plan/init.py", "--task-id", "fictional", "--title", "Synthetic Task",
                                       "--checkpointing", "git", "--path", str(plan), "--counterpart-path", str(brief))
                data = (self.root / plan).read_bytes()
                self.assertEqual(data.decode(), receipt["markdown"])
                self.assertEqual(receipt["coverage"]["counterpart"]["status"], "read")
                parsed = json.loads(subprocess.run(["node", "--input-type=module", "-e", probe,
                    str(prettier / "plugins/markdown.mjs"), str(prettier / "index.mjs")],
                    input=data, capture_output=True, check=True).stdout)
                expected = quote("../" + brief.as_posix(), safe="/")
                self.assertEqual(parsed["before"], [expected])
                self.assertEqual(parsed["after"], [expected])
                for destination in parsed["before"] + parsed["after"]:
                    url = urlsplit(destination)
                    self.assertFalse(url.query or url.fragment or url.scheme)
                    self.assertEqual((self.root / plan.parent / unquote(url.path)).resolve(), (self.root / brief).resolve())

    def test_objective_all_crud_and_highest_and_all_deletions_do_not_reuse_ids(self):
        first = self.add()["record"]
        second = self.add("Another")["record"]
        self.assertEqual(second["id"], "O02")
        deleted = self.command("brief/objectives.py", "delete", "O02", "--expected-version", second["version"])
        self.assertEqual(deleted["removed"]["markdown"], second["markdown"])
        self.assertTrue(deleted["verification"]["selected_region_absent"])
        self.assertEqual(self.add("Third")["record"]["id"], "O03")
        for identity in ("O01", "O03"):
            unit = self.read("brief", identity)
            documents.objective(self.root, "brief", "delete", identity, expected_version=unit["version"])
        self.assertEqual(self.add("After empty")["record"]["id"], "O04")
        self.assertEqual(first["id"], "O01")

    def test_dependency_delete_blocks_without_cascading_or_scanning_references(self):
        first = self.add()["record"]
        self.add("Dependent", BRIEF.replace("- None.", "- O01: required output."))
        before = (self.root / "01-task/task-brief.md").read_bytes()
        failure = self.command("brief/objectives.py", "delete", "O01", "--expected-version", first["version"], expected=1)
        self.assertEqual(failure["error"]["code"], "dependent_objectives")
        self.assertEqual((self.root / "01-task/task-brief.md").read_bytes(), before)
        section = self.read("brief", "O02", "Dependencies")
        self.command("brief/objectives.py", "update", "O02", "--section", "Dependencies", "--expected-version", section["version"], content="- None.\n")
        self.command("brief/objectives.py", "delete", "O01", "--expected-version", first["version"])
        self.assertIn("O02", documents.parse((self.root / "01-task/task-brief.md").read_bytes(), "brief")[2])

    def test_plan_uses_brief_id_exact_name_and_reports_unsynchronized_drafts(self):
        first = self.add("Exact Name")["record"]
        result = self.command("plan/objectives.py", "add", "O01", content=PLAN)
        self.assertIn("O01 | Exact Name", result["record"]["markdown"])
        self.assertEqual(result["coverage"]["counterpart"]["gaps"], [])
        self.command("plan/objectives.py", "add", "O99", content=PLAN, expected=1)
        self.command("plan/objectives.py", "add", "O01", content=PLAN, expected=1)
        plan_before = (self.root / "01-task/task-plan.md").read_bytes()
        documents.objective(self.root, "brief", "update", "O01", "Renamed", BRIEF, expected_version=first["version"])
        self.assertEqual((self.root / "01-task/task-plan.md").read_bytes(), plan_before)
        unit = self.read("plan", "O01")
        self.command("plan/objectives.py", "update", "O01", "--title", "Wrong", "--expected-version", unit["version"], content=PLAN, expected=1)
        self.command("plan/objectives.py", "update", "O01", "--title", "Renamed", "--expected-version", unit["version"], content=PLAN)
        self.assertEqual(self.read("plan", "O01")["locator"], "O01 | Renamed")

    def test_addressed_update_preserves_other_objectives_and_region_tokens(self):
        self.add()
        self.add("Second")
        first = self.read("brief", "O01", "Obligation")
        second = self.read("brief", "O02")
        other = self.read("brief", "O02", "Obligation")
        documents.objective(self.root, "brief", "update", "O02", content="Other fictional obligation.\n", block="Obligation", expected_version=other["version"])
        changed_second = self.read("brief", "O02")["markdown"]
        self.assertNotEqual(changed_second, second["markdown"])
        updated = documents.objective(self.root, "brief", "update", "O01", content="A changed fictional result.\n", block="Obligation", expected_version=first["version"])
        self.assertEqual(self.read("brief", "O02")["markdown"], changed_second)
        with self.assertRaises(storage.RecordError):
            documents.objective(self.root, "brief", "update", "O01", content="Stale\n", block="Obligation", expected_version=first["version"])
        self.assertEqual(updated["status"], "updated")

    def test_sources_framing_shared_and_consumer_sections_are_addressable(self):
        record = self.command("brief/section.py", "read", "framing")["record"]
        self.command("brief/section.py", "set", "framing", "--framing", "Research Question", "--expected-version", record["version"], content="Does the synthetic method work?\n")
        self.command("brief/section.py", "set", "Problem", content="Wrong selector\n", expected=1)
        for name in ("Authoritative", "Context"):
            record = self.command("brief/section.py", "read", "references", name)["record"]
            self.command("brief/section.py", "set", "references", name, "--expected-version", record["version"], content=f"- Fictional {name} source.\n")
        authoritative = self.command("brief/section.py", "read", "references", "authoritative")["record"]["markdown"]
        context = self.command("brief/section.py", "read", "references", "context")["record"]
        self.command("brief/section.py", "delete", "references", "context", "--expected-version", context["version"])
        self.assertEqual(self.command("brief/section.py", "read", "references", "authoritative")["record"]["markdown"], authoritative)
        shared = self.command("brief/section.py", "set", "Shared constraints", content="No real actions.\n")
        self.command("brief/section.py", "delete", "Shared constraints", "--expected-version", shared["record"]["version"])
        outcome = self.command("brief/section.py", "read", "Intended Outcome")["record"]
        self.command("brief/section.py", "delete", "Intended Outcome", "--expected-version", outcome["version"], expected=1)
        self.command("plan/section.py", "set", "Consumer-specific context", content="### Detail\n\nSynthetic body.\n")
        self.assertIn("Synthetic body", self.command("plan/section.py", "read", "Consumer-specific context", "Detail")["record"]["markdown"])

    def test_tools_all_crud_and_shared_vs_objective_scope_and_retired_ids(self):
        self.add()
        self.command("plan/objectives.py", "add", "O01", content=PLAN)
        first = self.command("plan/tools.py", "add", "--title", "Synthetic Python", content="Proposed deterministic calculations for O01.\n")["record"]
        second = self.command("plan/tools.py", "add", "--title", "Synthetic library", "--objective", "O01", content="Proposed scoped use; no access authorization.\n")["record"]
        self.assertTrue(first["markdown"].startswith("### TS001"))
        self.assertTrue(second["markdown"].startswith("##### TS002"))
        self.command("plan/tools.py", "update", "TS001", "--expected-version", first["version"], content="Revised synthetic purpose.\n")
        self.assertEqual(self.command("plan/tools.py", "read", "TS002")["record"]["markdown"], second["markdown"])
        for identity in ("TS001", "TS002"):
            current = self.command("plan/tools.py", "read", identity)["record"]
            self.command("plan/tools.py", "delete", identity, "--expected-version", current["version"])
        self.assertEqual(self.command("plan/tools.py", "add", "--title", "Next", content="Synthetic tool.\n")["record"]["id"], "TS003")

    def test_noop_preserves_approved_status_and_time_but_real_edit_is_draft(self):
        self.add()
        path = self.root / "01-task/task-brief.md"
        path.write_bytes(path.read_bytes().replace(b"Status:** Draft", b"Status:** Approved"))
        before = path.read_bytes()
        created = documents.parse(before, "brief")[1]["Created"]
        unit = self.read("brief", "O01")
        result = documents.objective(self.root, "brief", "update", "O01", content=BRIEF, expected_version=unit["version"])
        self.assertEqual(result["status"], "unchanged")
        self.assertEqual(path.read_bytes(), before)
        with patch("common.timing.capture", return_value={"Time": "2026-12-04 16:30:00Z"}):
            documents.objective(self.root, "brief", "update", "O01", content=BRIEF.replace("result", "evidence"), expected_version=unit["version"])
        fields = documents.parse(path.read_bytes(), "brief")[1]
        self.assertEqual(fields["Status"], "Draft")
        self.assertEqual(fields["Created"], created)
        self.assertEqual(fields["Last Updated"], "2026-12-04 16:30:00Z")

    def test_invalid_input_ambiguous_boundaries_and_stale_versions_never_write(self):
        first = self.add()["record"]
        path = self.root / "01-task/task-brief.md"
        before = path.read_bytes()
        for content in ("### O99 | Injection\n", "<!--\n", "#### Obligation\n\nA\n\n#### Obligation\n\nB\n"):
            self.command("brief/objectives.py", "update", "O01", "--expected-version", first["version"], content=content, expected=1)
            self.assertEqual(path.read_bytes(), before)
        self.command("brief/section.py", "set", "Objectives", content="Bad collection\n", expected=1)

    def test_prettier_crlf_literals_and_following_operations(self):
        self.add()
        self.command("plan/objectives.py", "add", "O01", content=PLAN)
        self.command("plan/tools.py", "add", "--title", "Synthetic tool", content="Literal `$VALUE`, `$(not-a-command)`, quotes and Unicode: \u00e9.\n")
        prettier = SCRIPTS.parents[5] / "node_modules/prettier/bin/prettier.cjs"
        for kind in ("brief", "plan"):
            path = self.root / f"01-task/task-{kind}.md"
            output = subprocess.run(["node", str(prettier), "--parser", "markdown", "--prose-wrap", "always", "--print-width", "40"],
                                    input=path.read_bytes(), capture_output=True, check=True).stdout
            path.write_bytes(output.replace(b"\n", b"\r\n"))
            unit = self.read(kind, "O01", "References")
            self.command(f"{kind}/objectives.py", "update", "O01", "--section", "References", "--expected-version", unit["version"], content="- Fictional source with `literal $VALUE`.\n")
            self.assertNotIn(b"\n", path.read_bytes().replace(b"\r\n", b""))
        self.assertEqual(self.add("After formatting")["record"]["id"], "O02")
        self.assertEqual(self.command("plan/tools.py", "add", "--title", "Next", content="Synthetic body.\n")["record"]["id"], "TS002")

    def test_uncertain_replacement_returns_candidate_and_does_not_retry(self):
        self.add()
        unit = self.read("brief", "O01")
        before = (self.root / "01-task/task-brief.md").read_bytes()
        with patch("common.storage.os.replace", side_effect=OSError("injected")):
            with self.assertRaises(storage.RecordError) as error:
                documents.objective(self.root, "brief", "update", "O01", content=BRIEF.replace("result", "evidence"), expected_version=unit["version"])
        self.assertEqual(error.exception.write_state, "uncertain")
        self.assertEqual(error.exception.candidate_id, "O01")
        self.assertEqual((self.root / "01-task/task-brief.md").read_bytes(), before)

    def test_all_receipt_validation_precedes_writing(self):
        path = self.root / "01-task/task-brief.md"
        before = path.read_bytes()
        reference = self.command("brief/section.py", "read", "References")["record"]
        self.command("brief/section.py", "set", "References", "--expected-version", reference["version"],
                     content="### Authoritative\n\nA\n\n### Authoritative\n\nB\n", expected=1)
        self.assertEqual(path.read_bytes(), before)
        self.command("brief/section.py", "set", "Consumer #", content="Synthetic body\n", expected=1)
        self.assertEqual(path.read_bytes(), before)
        self.command("brief/objectives.py", "add", "--title", "Title #", content=BRIEF, expected=1)
        self.assertEqual(path.read_bytes(), before)
        with patch("common.documents.coverage", side_effect=storage.RecordError("injected receipt validation")):
            with self.assertRaises(storage.RecordError) as error:
                self.add()
        self.assertEqual(error.exception.write_state, "not_written")
        self.assertEqual(path.read_bytes(), before)
        self.assertEqual(self.add()["record"]["id"], "O01")

    def test_dependency_markdown_forms_in_both_documents_and_fenced_exclusions(self):
        for kind in ("brief", "plan"):
            for dependency in ("1. O01: required output.", "- **O01**: required output.", "- [O01](task-brief.md): output.", "- `O01`: output."):
                with tempfile.TemporaryDirectory() as temporary:
                    root = Path(temporary)
                    documents.initialize(root, "brief", "fictional", "Synthetic")
                    documents.initialize(root, "plan", "fictional", "Synthetic", checkpointing="git")
                    for index in (1, 2):
                        documents.objective(root, "brief", "add", title=f"Objective {index}", content=BRIEF if kind == "plan" or index == 1 else BRIEF.replace("- None.", dependency))
                    if kind == "plan":
                        for index in (1, 2):
                            documents.objective(root, "plan", "add", f"O{index:02d}", content=PLAN if index == 1 else PLAN.replace("- None.", dependency))
                    unit = documents.objective(root, kind, "read", "O01")["record"]
                    with self.assertRaises(storage.RecordError) as error:
                        documents.objective(root, kind, "delete", "O01", expected_version=unit["version"])
                    self.assertEqual(error.exception.code, "dependent_objectives")
        first = self.add()["record"]
        self.add("Fenced example", BRIEF.replace("- None.", "- None.\n\n```markdown\n1. O01: only a code example.\n```"))
        documents.objective(self.root, "brief", "delete", "O01", expected_version=first["version"])
        before = (self.root / "01-task/task-brief.md").read_bytes()
        with self.assertRaises(storage.RecordError):
            self.add("Ambiguous", BRIEF.replace("- None.", "- Requires O02 as a local input."))
        self.assertEqual((self.root / "01-task/task-brief.md").read_bytes(), before)

    def test_prettier_wraps_metadata_keys_at_narrow_width_and_preserves_duplicate_detection(self):
        prettier = SCRIPTS.parents[5] / "node_modules/prettier/bin/prettier.cjs"
        for kind in ("brief", "plan"):
            path = self.root / f"01-task/task-{kind}.md"
            output = subprocess.run(["node", str(prettier), "--parser", "markdown", "--prose-wrap", "always", "--print-width", "30"],
                                    input=path.read_bytes(), capture_output=True, check=True).stdout
            path.write_bytes(output.replace(b"\n", b"\r\n"))
            self.command(f"{kind}/section.py", "read", "framing" if kind == "brief" else "Reviewer Profiles")
        self.assertEqual(self.add()["record"]["id"], "O01")

    def test_formatter_wrapped_dependency_items_retain_local_external_classification(self):
        prettier = SCRIPTS.parents[5] / "node_modules/prettier/bin/prettier.cjs"
        for kind in ("brief", "plan"):
            for width in (30, 80):
                for external in (True, False):
                    with self.subTest(kind=kind, width=width, external=external), tempfile.TemporaryDirectory() as temporary:
                        root = Path(temporary)
                        documents.initialize(root, "brief", "fictional", "Synthetic")
                        documents.initialize(root, "plan", "fictional", "Synthetic", checkpointing="git")
                        text = ("- External: A fictional predecessor Task requires the independently verified and previously supplied O01 result."
                                if external else "- O01: A long fictional description requires the independently verified and previously supplied O01 result.")
                        for index in (1, 2):
                            documents.objective(root, "brief", "add", title=f"Objective {index}", content=BRIEF if index == 1 or kind == "plan" else BRIEF.replace("- None.", text))
                        if kind == "plan":
                            for index in (1, 2):
                                documents.objective(root, "plan", "add", f"O{index:02d}", content=PLAN if index == 1 else PLAN.replace("- None.", text))
                        path = root / f"01-task/task-{kind}.md"
                        output = subprocess.run(["node", str(prettier), "--parser", "markdown", "--prose-wrap", "always", "--print-width", str(width)],
                                                input=path.read_bytes(), capture_output=True, check=True).stdout
                        path.write_bytes(output.replace(b"\n", b"\r\n"))
                        documents.objective(root, kind, "read", "O02")
                        current = documents.objective(root, kind, "read", "O01")["record"]
                        if external:
                            documents.objective(root, kind, "delete", "O01", expected_version=current["version"])
                        else:
                            with self.assertRaises(storage.RecordError) as error:
                                documents.objective(root, kind, "delete", "O01", expected_version=current["version"])
                            self.assertEqual(error.exception.code, "dependent_objectives")


if __name__ == "__main__":
    unittest.main()
