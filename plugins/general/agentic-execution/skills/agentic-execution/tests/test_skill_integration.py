"""Current fictional formats, documented literal input and CLI integration."""

import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from urllib.parse import unquote, urlsplit

SKILL = Path(__file__).resolve().parents[1]
SCRIPTS = SKILL / "scripts"
EXAMPLES = SKILL / "references/examples/synthetic-forecasting"
sys.path.insert(0, str(SCRIPTS))
from common import context, documents, records


class SkillIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="skill integration ")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        (self.root / "01-task").mkdir()
        # Materialize fixture content without copying workstation file metadata.
        for name in ("task-brief.md", "task-plan.md"):
            (self.root / "01-task" / name).write_bytes((EXAMPLES / name).read_bytes())
        for name in ("agentic-decisions.md", "risk-tripwires.md"):
            (self.root / name).write_bytes((EXAMPLES / name).read_bytes())

    def command(self, script, *args, content=""):
        process = subprocess.run([sys.executable, str(SCRIPTS / script), str(self.root), *args],
                                 input=content.encode(), capture_output=True, cwd=self.root)
        self.assertEqual(process.returncode, 0, process.stdout + process.stderr)
        self.assertFalse(process.stderr)
        return json.loads(process.stdout)

    def test_published_fictional_examples_have_complete_structural_coverage(self):
        for kind in ("brief", "plan"):
            data = (self.root / f"01-task/task-{kind}.md").read_bytes()
            coverage = documents.coverage(self.root, kind, data)
            self.assertEqual(coverage["missing_required_content"], [])
            self.assertEqual(coverage["missing_local_dependencies"], [])
            self.assertEqual(coverage["counterpart"]["gaps"], [])
            self.assertEqual(coverage["dependency_cycles"], [])
            self.assertEqual([(group["id"], group["objectives"]) for group in coverage["groups"]],
                             [("G01", ["O01", "O02"]), ("G02", ["O03"])])
            self.assertEqual(coverage["authority"], "not_evaluated")
        self.assertEqual(records.read(self.root, "agentic", all_records=True)["coverage"]["total_records"], 2)
        self.assertEqual(records.read(self.root, "risk", all_records=True)["coverage"]["total_records"], 1)

    def test_electricity_document_excerpts_match_current_crud_contract(self):
        text = (SKILL / "references/examples/de-stromwechsel.md").read_text()
        brief = text.split("# Task Brief\n", 1)[1].split("# Task Plan\n", 1)[0]
        plan = text.split("# Task Plan\n", 1)[1].split("## Lifecycle notes\n", 1)[0]
        (self.root / "01-task/task-brief.md").write_text("# Task Brief\n" + brief)
        (self.root / "01-task/task-plan.md").write_text("# Task Plan\n" + plan)
        for kind in ("brief", "plan"):
            coverage = documents.coverage(self.root, kind, (self.root / f"01-task/task-{kind}.md").read_bytes())
            self.assertEqual(coverage["missing_required_content"], [])
            self.assertEqual(coverage["counterpart"]["gaps"], [])

    def test_example_followup_mutations_survive_actual_prettier_and_crlf(self):
        prettier = SKILL.parents[4] / "node_modules/prettier/bin/prettier.cjs"
        for path in self.root.rglob("*.md"):
            process = subprocess.run(["node", str(prettier), "--parser", "markdown", "--prose-wrap", "always", "--print-width", "30"],
                                     input=path.read_bytes(), capture_output=True, check=True)
            path.write_bytes(process.stdout.replace(b"\n", b"\r\n"))
        before = self.command("brief/objectives.py", "read", "O02")["record"]["markdown"]
        unit = self.command("brief/objectives.py", "read", "O01", "--section", "Obligation")["record"]
        self.command("brief/objectives.py", "update", "O01", "--section", "Obligation", "--expected-version", unit["version"],
                     content="Preserve a reproducible fictional evaluation dataset and protocol.\n")
        self.assertEqual(self.command("brief/objectives.py", "read", "O02")["record"]["markdown"], before)
        unit = self.command("plan/tools.py", "read", "TS002")["record"]
        self.command("plan/tools.py", "update", "TS002", "--expected-version", unit["version"], content="Proposed scoped synthetic use; no installation authority.\n")
        risk = self.command("risk-tripwires/read.py", "RT001")["records"][0]
        self.command("risk-tripwires/update.py", "RT001", "--title", risk["title"], "--scope", "O01/O02/O03", "--status", "proposed",
                     "--expected-version", risk["version"], content="#### Risk\n\nFictional invalid comparison.\n\n#### Trigger\n\nIncompatible input set.\n\n#### Response\n\nStop affected work within authority.\n")
        for path in self.root.rglob("*.md"):
            self.assertNotIn(b"\n", path.read_bytes().replace(b"\r\n", b""))

    @unittest.skipUnless(sys.platform == "darwin", "actual macOS shell test; Windows route not verified")
    def test_documented_quoted_heredoc_runs_in_actual_zsh_without_content_files(self):
        text = (SKILL / "references/record-helpers/collections.md").read_text()
        command = re.search(r"```sh\n(.*?)\n```", text, re.S).group(1)
        command = command.replace('python "<governing-skill-root>', f'"{sys.executable}" "{SKILL}').replace("<task-dir>", str(self.root))
        process = subprocess.run(["/bin/zsh", "-f", "-c", command], capture_output=True, cwd=self.root)
        self.assertEqual(process.returncode, 0, process.stdout + process.stderr)
        receipt = json.loads(process.stdout)
        self.assertEqual(receipt["record"]["id"], "AD003")
        self.assertIn("`$VALUE`, `$(example)`", receipt["record"]["markdown"])
        self.assertTrue(receipt["verification"]["history_bytes_preserved"])
        self.assertEqual(set(p.name for p in self.root.iterdir()), {"01-task", "agentic-decisions.md", "risk-tripwires.md"})

    def test_context_receipts_and_pointer_history_do_not_require_git_or_state_copies(self):
        pointer = "- **Phase:** Definition\n- **Focus:** fictional Objective drafting\n- **Next:** independent Definition review when ready\n"
        records.initialize(self.root, "ledger", pointer)
        first = self.command("ledger/append.py", "--title", "Synthetic draft prepared", "--time-kind", "now", content="Fictional draft only; no actual approval.\n")
        changed = self.command("ledger/pointer-set.py", content=pointer.replace("when ready", "after remaining checks"))
        self.assertTrue(changed["verification"]["history_bytes_preserved"])
        self.assertIn(first["record"]["markdown"], (self.root / "task-ledger.md").read_text())
        result = context.context(self.root)
        self.assertEqual(result["coverage"], "complete")
        self.assertFalse(result["atomic_snapshot"])
        self.assertEqual(result["authority"], "not_evaluated")
        self.assertFalse((self.root / ".git").exists())

    def test_review_original_survives_later_dispositions_and_new_round(self):
        directory = self.root / "04-reviews/02-execution/batches"
        directory.mkdir(parents=True)
        original = directory / "B01-planning-r01.md"
        second = directory / "B01-planning-r02.md"
        submitted = {path: path.read_bytes() for path in self.root.rglob("*.md")}
        records.initialize(self.root, "ledger", "- **Phase:** Execution\n- **Focus:** fictional planning review\n- **Next:** dispatch when ready\n")
        intent = self.command("ledger/append.py", "--title", "Synthetic review intent", "--time-kind", "now",
                              content="Fictional B01 planning r01; assigned 04-reviews/02-execution/batches/B01-planning-r01.md. Not invoked.\n")
        self.assertFalse(original.exists())
        content = (SKILL / "references/examples/review-response.md").read_bytes()
        written = subprocess.run([sys.executable, str(SCRIPTS / "review/write.py"), str(original)],
                                 input=content, capture_output=True, cwd=self.root, check=True)
        self.assertTrue(json.loads(written.stdout)["verification"]["read_back_matched"])
        modified = original.stat().st_mtime_ns
        disposition = self.command("ledger/append.py", "--title", "Synthetic later disposition", "--time-kind", "now",
                                   content="Fictional file-preservation simulation only; no actual independent invocation or acceptance. Original at 04-reviews/02-execution/batches/B01-planning-r01.md.\n")
        self.assertEqual((intent["record"]["id"], disposition["record"]["id"]), ("LE001", "LE002"))
        rewrite = subprocess.run([sys.executable, str(SCRIPTS / "review/write.py"), str(original)],
                                 input=b"Do not overwrite.\n", capture_output=True, cwd=self.root)
        self.assertEqual(rewrite.returncode, 1)
        self.assertEqual(json.loads(rewrite.stdout)["error"]["write_state"], "not_written")
        subprocess.run([sys.executable, str(SCRIPTS / "review/write.py"), str(second)],
                       input=content, capture_output=True, cwd=self.root, check=True)
        self.assertEqual(original.read_bytes(), content)
        self.assertEqual(original.stat().st_mtime_ns, modified)
        self.assertEqual(set(directory.iterdir()), {original, second})
        for path, data in submitted.items():
            self.assertEqual(path.read_bytes(), data)

    def test_superseded_never_invoked_review_has_no_fictional_response(self):
        response = self.root / "04-reviews/D00-initial-r01.md"
        response.parent.mkdir()
        records.initialize(self.root, "ledger", "- **Phase:** Definition\n- **Focus:** fictional pending review\n- **Next:** reconcile changed fixture\n")
        self.command("ledger/append.py", "--title", "Synthetic pending intent", "--time-kind", "now",
                     content="Fictional D00 r01 intent, response 04-reviews/D00-initial-r01.md; not invoked.\n")
        self.command("ledger/append.py", "--title", "Synthetic supersession", "--time-kind", "now",
                     content="Fictional D00 r01 superseded, never invoked; r02 is a proposed replacement, not dispatched.\n")
        self.assertFalse(response.exists())
        self.assertEqual(list(response.parent.iterdir()), [])
        history = self.command("ledger/read.py", "--all")
        self.assertEqual([record["id"] for record in history["records"]], ["LE001", "LE002"])

    def test_original_remains_retrievable_when_stdout_receipt_is_lost(self):
        response = self.root / "fictional-review.md"
        content = (SKILL / "references/examples/review-response.md").read_bytes()
        process = subprocess.run([sys.executable, str(SCRIPTS / "review/write.py"), str(response)],
                                 input=content, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, cwd=self.root)
        self.assertEqual(process.returncode, 0, process.stderr)
        retrieved = subprocess.run([sys.executable, "-c", "import pathlib,sys; sys.stdout.buffer.write(pathlib.Path(sys.argv[1]).read_bytes())", str(response)],
                                   capture_output=True, check=True, cwd=self.root)
        self.assertEqual(retrieved.stdout, content)
        self.assertFalse((self.root / ".git").exists())
        self.assertFalse((self.root / "review-envelope.md").exists())

    def test_operational_local_links_and_heading_fragments_resolve(self):
        def visible(text):
            fence = None
            lines = []
            for line in text.splitlines():
                marker = re.match(r"^\s*(`{3,}|~{3,})", line)
                if marker:
                    if fence is None:
                        fence = marker[1][0]
                    elif fence == marker[1][0]:
                        fence = None
                elif fence is None:
                    lines.append(line)
            return "\n".join(lines)

        def anchors(text):
            used, result = {}, set()
            for title in re.findall(r"^#{1,6} (.*)$", visible(text), re.M):
                slug = re.sub(r"[^\w\s-]", "", title.lower()).replace(" ", "-")
                count = used.get(slug, 0)
                used[slug] = count + 1
                result.add(slug + (f"-{count}" if count else ""))
            return result

        development = [SKILL.parents[4] / "README.md",
                       *sorted((SKILL.parents[4] / "docs/agentic-execution").rglob("*.md")),
                       SKILL.parents[1] / "evals/README.md", SKILL.parents[1] / "evals/REVIEW-RECOVERY.md"]
        # Distributed copies need only their self-contained operational links.
        for source in [SKILL / "SKILL.md", *sorted((SKILL / "references").rglob("*.md")),
                       *(path for path in development if path.is_file())]:
            for destination in re.findall(r"\]\(([^)]+)\)", visible(source.read_text())):
                link = urlsplit(destination)
                if link.scheme or destination.startswith("<"):
                    continue
                target = source.parent / unquote(link.path) if link.path else source
                with self.subTest(source=source, destination=destination):
                    self.assertTrue(target.exists(), destination)
                    if link.fragment and target.suffix == ".md":
                        self.assertIn(unquote(link.fragment), anchors(target.read_text()))

    def test_compact_entrypoint_retains_routes_to_governing_owners(self):
        """Static disclosure/size checks, not semantic or client verification."""
        data = (SKILL / "SKILL.md").read_bytes()
        self.assertLessEqual(len(data), 9000)
        text = data.decode()
        for owner in ("start-and-resume", "state-and-recovery", "task-definition",
                      "discovery", "execution-planning", "execution", "human-approvals",
                      "consumer-policies", "reviewers", "review-submission",
                      "review-protocol", "reviewer-workspaces", "record-helpers",
                      "task-artifacts", "task-ledger", "evidence-and-checkpoints",
                      "timestamp-policy", "waiting-and-continuation", "final-acceptance"):
            with self.subTest(owner=owner):
                self.assertIn(f"references/{owner}.md", text)
        self.assertIn("references/discovery.md#re-entry", text)
        self.assertIn("references/reviewer-workspaces.md#recover-and-reuse", text)
        self.assertIn("Final Human Acceptance", text)

    def test_aggregate_operational_source_stays_within_pinned_baseline(self):
        """Byte criterion only; no token, context-retention or efficiency claim."""
        paths = [path for path in SKILL.rglob("*.md")
                 if not path.relative_to(SKILL).as_posix().startswith("references/examples/")]
        self.assertEqual(len(paths), 38)
        self.assertLessEqual(sum(len(path.read_bytes()) for path in paths), 274269)

    def test_repository_package_and_backlog_have_one_current_owner(self):
        """Repository-only coherence; installed standalone copies need no product docs."""
        root = SKILL.parents[4]
        backlog = root / "docs/agentic-execution/product-backlog.md"
        if not backlog.is_file():
            self.skipTest("product documentation not part of a standalone installation")
        text = backlog.read_text()
        identities = {int(value) for value in re.findall(r"\bP(\d{2})\b", text)}
        for first, last in re.findall(r"\bP(\d{2})-P(\d{2})\b", text):
            identities.update(range(int(first), int(last) + 1))
        self.assertEqual(set(range(38)) - identities, set(), "missing proposal identities")
        self.assertIn("No original A10/A12 report is reconstructed", text)
        self.assertIn("P16 Final Human Acceptance", text)
        self.assertIn("P16 lightweight correction extension", text)
        for version in ("0.3", "0.4", "0.5"):
            index = (root / f"docs/agentic-execution/v{version}/proposal.md").read_text()
            self.assertIn("../product-backlog.md", index)
            self.assertNotIn("- Candidate checks", index)
        version = "0.5.0"
        for path in (SKILL.parents[1] / "plugin.json",
                     SKILL.parents[1] / ".claude-plugin/plugin.json"):
            package = json.loads(path.read_text())
            self.assertEqual(package["name"], "agentic-execution")
            self.assertEqual(package["version"], version)
        for path in (root / ".agents/plugins/marketplace.json",
                     root / ".claude-plugin/marketplace.json"):
            registration = next(entry for entry in json.loads(path.read_text())["plugins"]
                                if entry["name"] == "agentic-execution")
            source = registration["source"]
            self.assertEqual(source["path"] if isinstance(source, dict) else source,
                             "./plugins/general/agentic-execution")
        releases = [line for line in (SKILL / "SKILL.md").read_text().splitlines()
                    if line.startswith("Package release:")]
        self.assertEqual(releases, [f"Package release: `{version}`."])
        self.assertTrue((SKILL / "LICENSE").is_file())

    def test_necessity_cues_reference_one_shared_test(self):
        """Check instruction ownership; an independent audit assesses meaning."""
        target = "review-protocol.md#work-necessity-and-proportionality"
        owners = ("discovery", "task-definition", "execution-planning", "execution",
                  "changes-and-corrections", "final-acceptance")
        for owner in owners:
            with self.subTest(owner=owner):
                self.assertIn(target, (SKILL / f"references/{owner}.md").read_text())
        protocol = (SKILL / "references/review-protocol.md").read_text()
        question = "what concrete requirement would remain unsatisfied if this work were omitted?"
        self.assertEqual(protocol.count(question), 1)
        for phrase in ("per-trivial-action", "self-imposed", "primary evidence",
                       "justified preventive controls", "diagnostic/Low",
                       "invalid criterion", "human obligations", "reserved decisions"):
            with self.subTest(boundary=phrase):
                self.assertIn(phrase, protocol)
        self.assertIn(target, (SKILL / "references/examples/review-response.md").read_text())

    def test_new_discovery_titles_have_one_existing_owner(self):
        """Owning instruction only, not observed agent title compliance."""
        text = (SKILL / "references/discovery.md").read_text()
        self.assertIn("# DNN | Meaningful title", text)
        self.assertIn("same ID/title pair in queue presentations", text)
        self.assertIn("Preserve historical identities and reports", text)

    def test_confidentiality_storage_and_posture_have_existing_instruction_owners(self):
        """Source routing is not observed actor adherence or a semantic privacy proof."""
        artifact = (SKILL / "references/task-artifacts.md").read_text()
        start = (SKILL / "references/start-and-resume.md").read_text()
        evidence = (SKILL / "references/evidence-and-checkpoints.md").read_text()
        for value in ("Confidentiality by Default", "Private or Temporary Storage Setup",
                      "05-results/private-evidence/", "**Yes:**", "**No:**", "**Other:**",
                      "no second confirmation", "no Git backup or remote recovery",
                      "complete permitted material direction", "grants and denials",
                      "neutral reference/disposition", "before staging", "one immutable original"):
            with self.subTest(artifact=value):
                self.assertIn(value, artifact)
        for value in ("Initial Repository Posture", "**Private:**", "**Public:**", "**Unknown:**",
                      "actual repository identity", "no remote", "ambiguous destinations",
                      "without polling", "No separate acceptance gate"):
            with self.subTest(start=value):
                self.assertIn(value, start)
        for value in ("entire Task Directory", "all non-ignored Task files/changes",
                      "before the commit", "unrelated working changes", "force-add"):
            with self.subTest(evidence=value):
                self.assertIn(value, evidence)
        for owner in ("review-protocol", "review-submission", "reviewer-workspaces",
                      "human-approvals", "agentic-decisions", "observability", "consumer-policies"):
            with self.subTest(owner=owner):
                self.assertIn("task-artifacts.md#confidentiality-by-default",
                              (SKILL / f"references/{owner}.md").read_text())

    def test_conditional_adoption_preserves_existing_authority_and_affected_gates(self):
        """Instruction boundaries, not semantic compatibility or offer usefulness."""
        text = (SKILL / "references/recovery/adoption.md").read_text()
        for value in ("meaningfully benefit remaining work", "original completion is adequate",
                      "Do not poll", "unchanged rejected", "Release labels alone",
                      "Pending attempt records leave original authority intact",
                      "Before changing authoritative Task state", "Incompatibility is legitimate",
                      "before the effective switch", "explicitly authorized safe fallback",
                      "without redundant confirmation", "isolated authorized location",
                      "Never roll back", "Pre-switch original authority remains",
                      "after an effective switch", "not retroactive requirements"):
            with self.subTest(boundary=value):
                self.assertIn(value, text)
        self.assertIn("conditional-opportunity-and-authority",
                      (SKILL / "references/start-and-resume.md").read_text())
        self.assertIn("conditional-opportunity-and-authority",
                      (SKILL / "references/consumer-policies.md").read_text())


if __name__ == "__main__":
    unittest.main()
