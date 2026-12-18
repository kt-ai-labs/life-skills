"""Independent B03 implementation checks; no comparative evaluation or Task writes."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

WORKSPACE = Path(__file__).resolve().parent
TASK = WORKSPACE.parents[2]
REPO = WORKSPACE.parents[6]
SOURCE = REPO / "plugins/general/agentic-execution/skills/agentic-execution"
SCRIPTS = SOURCE / "scripts"
SNAPSHOT = "143d4d159c397804899b12302594cc6967e9bade"
PLANNING = "4de56d7a1c85a422c1a3f30e59181b7c290f924c"
GOVERNING = "99bc92ff02bd5da78ea4dcb134dd99d0cef0df83"
FIXTURES = WORKSPACE / "execution-r01-fixtures"
FACTS = {}

os.environ.update(PYTHONDONTWRITEBYTECODE="1", NODE_DISABLE_COMPILE_CACHE="1")
FIXTURES.mkdir(exist_ok=True)
for variable in ("TMPDIR", "TMP", "TEMP", "XDG_CACHE_HOME"):
    os.environ[variable] = str(FIXTURES)
tempfile.tempdir = str(FIXTURES)
sys.path[:0] = [str(SCRIPTS), str(SOURCE / "tests")]
from common import documents, records, storage, task_records

FIELDS = {"Time": "2026-12-01 12:00:00Z", "Time Basis": "captured"}
POINTER = "- **Phase:** Definition\n- **Focus:** Fictional fixture\n- **Next:** Read fixture\n"
CURRENT = "### B02 | Current fictional work\n\n- **Status:** Planning pending\n\n#### E02 | Current Step\n\n- **Status:** Not started\n\nFictional action.\n"
PLAN = ("# Execution Plan\n\n## Governing Basis\n\nFictional basis only.\n\n## Current Batch\n\n" + CURRENT
        + "\n## Historical Batches\n\n### B01 | Preserved fictional work\n\n- **Status:** Accepted\n\n"
        + "#### E01 | Preserved Step\n\n- **Status:** Accepted\n\nHistorical literal bytes.  \n"
        + "\n## Next Batch\n\n### B03 | Provisional future\n\nNo assigned Steps.\n"
        + "\n## Remaining Overview\n\nLater obligations, not acceptance.\n")


def git(*arguments):
    return subprocess.run(["git", "--no-optional-locks", *arguments], cwd=REPO,
                          capture_output=True, check=True).stdout


def retained_tree(revision, relative):
    entries = {}
    for entry in git("ls-tree", "-rz", "--full-tree", revision, "--", relative).split(b"\0"):
        if entry:
            header, path = entry.split(b"\t", 1)
            mode, kind, identity = header.split()
            if kind != b"blob" or mode not in (b"100644", b"100755"):
                raise AssertionError("unexpected retained source entry")
            data = (REPO / path.decode()).read_bytes()
            actual = hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()
            if actual != identity.decode():
                raise AssertionError("source does not match retained version: " + path.decode())
            entries[path.decode()] = hashlib.sha256(data).hexdigest()
    return entries


class IndependentEdges(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="independent-b03-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        (self.root / "01-task").mkdir()
        (self.root / "03-execution").mkdir()
        self.request = self.root / "01-task/request.md"
        self.plan = self.root / "03-execution/execution-plan.md"
        self.plan.write_text(PLAN)

    def read(self, region=None):
        return task_records.execution_plan(self.root, "read", region)

    def set_current(self, content, token):
        return task_records.execution_plan(self.root, "set", "Current Batch", content, token)

    def command(self, script, *args, content=b"", code=0):
        process = subprocess.run([sys.executable, "-B", str(SCRIPTS / script), str(self.root), *args],
                                 input=content, capture_output=True, cwd=self.root)
        self.assertEqual(process.returncode, code, process.stdout + process.stderr)
        self.assertEqual(process.stderr, b"")
        return json.loads(process.stdout)

    def test_source_manifest_and_exact_submitted_identity(self):
        source_relative = str(SOURCE.relative_to(REPO))
        source = retained_tree(SNAPSHOT, source_relative)
        installed = retained_tree(GOVERNING, ".agents/skills/agentic-execution")
        manifest = TASK / "05-results/evidence/B03/source-inputs.sha256"
        paths = []
        for line in manifest.read_text().splitlines():
            expected, relative = line.split("  ", 1)
            self.assertEqual(hashlib.sha256((REPO / relative).read_bytes()).hexdigest(), expected)
            paths.append(relative)
        changed = git("diff", "--name-only", PLANNING, SNAPSHOT, "--", source_relative).decode().splitlines()
        self.assertEqual(set(paths), set(changed))
        self.assertEqual(len(paths), 13)
        markdown = sorted(p for p in source if p.endswith(".md"))
        operational = [p for p in markdown if "/references/examples/" not in p]
        baseline = sum(len(git("show", GOVERNING + ":" + p)) for p in operational)
        current = sum((REPO / p).stat().st_size for p in operational)
        FACTS["identity"] = {"canonical_files": len(source), "installed_files": len(installed),
                             "changed_manifest_files": len(paths), "source_sha256": source}
        FACTS["size"] = {"entrypoint": (SOURCE / "SKILL.md").stat().st_size,
                         "operational_files": len(operational), "operational_bytes": current,
                         "B05_operational_bytes": baseline, "open_excess": current - baseline,
                         "all_markdown_files": len(markdown),
                         "all_markdown_bytes": sum((REPO / p).stat().st_size for p in markdown)}
        self.assertEqual((len(operational), len(markdown), current, baseline), (38, 48, 278990, 274269))
        self.assertEqual(hashlib.sha256((WORKSPACE / "planning-r01-checks.json").read_bytes()).hexdigest(),
                         "cc04848f2284d93aa5e82a93c9a9e309a04a53d87d333ce0190c4171496a5da6")

    def test_actual_plan_and_submitted_histories_remain_exact(self):
        result = task_records.execution_plan(TASK, "read")
        self.assertEqual(result["record"]["markdown"].encode(), (TASK / "03-execution/execution-plan.md").read_bytes())
        self.assertEqual([item["id"] for item in result["coverage"]["batches"]], ["B03", "B02", "B01", "B04"])
        self.assertEqual([item["id"] for item in result["coverage"]["steps"] if item["batch"] == "B03"],
                         ["E07", "E08", "E09"])
        self.assertEqual(result["coverage"]["missing_current_structure"], [])
        for name in ("authority", "semantic_completeness", "review_acceptance"):
            self.assertEqual(result["coverage"][name], "not_evaluated")
        counts = {}
        for kind, expected in (("human", 20), ("agentic", 13), ("ledger", 84), ("risk", 3)):
            relative = str((TASK / records.spec(kind)[3]).relative_to(REPO))
            submitted, before, _ = records.parse(git("show", SNAPSHOT + ":" + relative), kind)
            live, after, _ = records.parse((REPO / relative).read_bytes(), kind)
            self.assertEqual(len(before), expected)
            for identity, item in before.items():
                self.assertEqual(submitted.record(item.heading), live.record(after[identity].heading))
            counts[kind] = {"submitted": len(before), "live": len(after)}
        FACTS["actual_plan"] = result["coverage"]
        FACTS["prefixes"] = counts

    def test_request_literal_history_newlines_time_and_validation(self):
        content = "Literal $VALUE, $(example), .* [x], `code`, and \u00e9.  \n\n```markdown\n# Request\n## Human | Fenced peer\n```\n"
        for newline in (b"\n", b"\r\n"):
            before = b"# Request\n\n## Initial Request\n\nExisting history.  \n".replace(b"\n", newline)
            self.request.write_bytes(before)
            result = task_records.append_request(self.root, "Human", "Repeated", content, FIELDS)
            self.assertTrue(self.request.read_bytes().startswith(before))
            self.assertIn(content.encode().replace(b"\n", newline), result["record"]["markdown"].encode())
            self.assertEqual(result["record"]["locator"], "Human | Repeated")
            task_records.append_request(self.root, "Human", "Repeated", content, FIELDS)
            frozen = self.request.read_bytes()
            for invalid in ("## Peer\n", "<!-- hidden -->\n", "```\npartial\n", "bare\rreturn\n"):
                with self.subTest(invalid=invalid), self.assertRaises(storage.RecordError):
                    task_records.append_request(self.root, "Human", "Invalid", invalid, FIELDS)
                self.assertEqual(self.request.read_bytes(), frozen)
            with self.assertRaises(storage.RecordError):
                task_records.append_request(self.root, "Human", "Repeated", content, FIELDS, create=True)
            with self.assertRaises(storage.RecordError):
                task_records.append_request(self.root, "Human", "Time", content,
                                            {"Time": "unknown", "Time Basis": "captured"})
            self.assertEqual(self.request.read_bytes(), frozen)

    def test_execution_region_tokens_noop_and_historical_preservation(self):
        token = self.read("Current Batch")["record"]["version"]
        before = self.plan.read_bytes()
        history = self.read("Historical Batches")["record"]
        future = self.read("Next Batch")["record"]
        task_records.execution_plan(self.root, "set", "Next Batch", "### B03 | Changed future\n\nProvisional.\n", future["version"])
        self.assertEqual(self.read("Current Batch")["record"]["version"], token)
        suffix = self.plan.read_bytes().split(b"\n## Historical Batches", 1)[1]
        result = self.set_current(CURRENT.replace("Not started", "Performed"), token)
        self.assertEqual(result["status"], "updated")
        self.assertEqual(self.plan.read_bytes().split(b"\n## Historical Batches", 1)[1], suffix)
        self.assertEqual(self.read("Historical Batches")["record"], history)
        frozen = self.plan.read_bytes()
        with patch("common.storage.replace") as replacement:
            self.assertEqual(self.set_current(CURRENT.replace("Not started", "Performed"), result["record"]["version"])["status"], "unchanged")
            replacement.assert_not_called()
        with self.assertRaises(storage.RecordError) as error:
            self.set_current(CURRENT, token)
        self.assertEqual(error.exception.code, "stale_version")
        with self.assertRaises(storage.RecordError):
            task_records.execution_plan(self.root, "set", "Historical Batches", "Changed history.\n", history["version"])
        self.assertEqual(self.plan.read_bytes(), frozen)
        self.assertNotEqual(frozen, before)

    def test_execution_fences_drafts_and_invalid_structure(self):
        fence = "\n```markdown\n# Execution Plan\n### B02 | Duplicate lookalike\n####### E99 | Fenced depth\n```\n"
        self.plan.write_text(PLAN.replace("Fictional action.\n", "Fictional action.\n" + fence))
        self.assertEqual(len(self.read()["coverage"]["steps"]), 2)
        variants = [PLAN + "\n# Other\n", PLAN + "\n## current batch\n", PLAN.replace("B02 |", "B002 |"),
                    PLAN.replace("#### E02", "### E02"), PLAN.replace("### B02", "#### B02"),
                    PLAN.replace("Fictional action.\n", "Fictional action.\n\n#### E02 | Duplicate\n"),
                    PLAN.replace("\n## Historical Batches", "\n### B04 | Second current\n\n## Historical Batches"),
                    PLAN + "\n### B99 | Outside allowed region\n", PLAN + "\n####### E99 | Unsupported\n",
                    PLAN.replace("- **Status:** Not started", "- **Status:** Not started\n- **Status:** Duplicate"),
                    PLAN + "\n```\n", "\n" + PLAN]
        for value in variants:
            self.plan.write_text(value)
            with self.subTest(value=value), self.assertRaises(storage.RecordError):
                self.read()
        self.plan.write_text(PLAN.replace("- **Status:** Planning pending\n", "").replace("- **Status:** Not started\n", ""))
        coverage = self.read()["coverage"]
        self.assertEqual(coverage["missing_current_structure"], ["B02/Status", "E02/Status"])
        self.assertEqual(coverage["review_acceptance"], "not_evaluated")

    def test_unsafe_and_conflicting_writes_preserve_targets(self):
        self.request.write_text("# Request\n")
        for target, operation in ((self.request, lambda mapping: task_records.append_request(self.root, "Human", "Fixture", "Text.\n", FIELDS, mapping)),
                                  (self.plan, lambda mapping: task_records.execution_plan(self.root, "set", "Current Batch", CURRENT, "wrong", mapping))):
            before = target.read_bytes()
            alias = self.root / "linked.md"
            alias.symlink_to(target)
            with self.assertRaises(storage.RecordError) as error:
                operation(alias)
            self.assertEqual(error.exception.code, "unsafe_target")
            alias.unlink()
            os.link(target, alias)
            with self.assertRaises(storage.RecordError):
                operation(alias)
            alias.unlink()
            self.assertEqual(target.read_bytes(), before)
        token = self.read("Current Batch")["record"]["version"]
        replace = storage.replace
        def competing_change(snapshot, after):
            snapshot.path.write_bytes(snapshot.data + b"\n")
            replace(snapshot, after)
        with patch("common.storage.replace", side_effect=competing_change), self.assertRaises(storage.RecordError) as error:
            self.set_current(CURRENT.replace("Not started", "Performed"), token)
        self.assertEqual((error.exception.code, error.exception.write_state), ("conflict", "not_written"))
        self.assertNotIn(b"Status:** Performed", self.plan.read_bytes())
        self.plan.chmod(0o400)
        with self.assertRaises(storage.RecordError) as error:
            self.set_current(CURRENT.replace("Not started", "Performed"), token)
        self.assertEqual(error.exception.write_state, "not_written")
        self.plan.chmod(0o600)

    def test_uncertain_request_and_plan_receipts_require_actual_reconciliation(self):
        self.request.write_text("# Request\n")
        with patch("common.storage.os.fsync", side_effect=OSError("fictional lost append receipt")) as sync:
            with self.assertRaises(storage.RecordError) as error:
                task_records.append_request(self.root, "Human", "Fixture", "Text.\n", FIELDS)
        self.assertEqual(error.exception.write_state, "uncertain")
        self.assertEqual(sync.call_count, 1)
        parsed = task_records.parse(self.request.read_bytes(), "Request")
        self.assertEqual(len(documents.children(parsed, parsed.headings[0])), 1)
        token = self.read("Current Batch")["record"]["version"]
        replace = os.replace
        def publish_then_lose_receipt(source, target):
            replace(source, target)
            raise OSError("fictional lost replacement receipt")
        with patch("common.storage.os.replace", side_effect=publish_then_lose_receipt) as operation:
            with self.assertRaises(storage.RecordError) as error:
                self.set_current(CURRENT.replace("Not started", "Performed"), token)
        self.assertEqual(error.exception.write_state, "uncertain")
        self.assertEqual(operation.call_count, 1)
        self.assertIn(b"Status:** Performed", self.plan.read_bytes())
        self.assertNotEqual(self.read("Current Batch")["record"]["version"], token)
        self.assertEqual(list(self.plan.parent.glob(".ae-*")), [])

    def test_filter_primary_collections_exact_full_compact_and_malformed_history(self):
        shapes = {
            "ledger": (FIELDS, "Fictional literal .* [x].\n", POINTER, None),
            "human": ({**FIELDS, "Actor": "Human", "Scope": "Fictional", "Disposition": "fixture only"},
                      "#### Decision\n\nFictional literal .* [x].\n\n#### Basis\n\nNo real authority.\n", "", None),
            "agentic": ({**FIELDS, "Phase": "Fictional", "Scope": "Fictional"},
                        "#### Decision\n\nFictional literal .* [x].\n\n#### Rationale\n\nFixture only.\n", "", None),
            "risk": ({"Scope": "Fictional", "Status": "Fixture"},
                     "#### Risk\n\nFictional literal .* [x].\n\n#### Trigger\n\nFixture.\n\n#### Response\n\nFixture.\n", "", None),
            "review": ({**FIELDS, "Round": "B99-planning-r01", "Submitted Versions": "Fictional"},
                       "Fictional literal .* [x].\n", "- **Assignment:** Fixture only\n- **Round:** B99-planning-r01\n- **Submitted Versions:** Fictional\n- **Focus:** Fixture\n- **Next:** Read fixture\n",
                       {"Task": "fictional fixture only", "Role": "combined-execution-batch", "Scope": "B99",
                        "Lineage": "reviewer-01", "Skill Revision": GOVERNING})}
        for kind, (fields, semantic, pointer, identity) in shapes.items():
            root = self.root / ("fixture-" + kind)
            root.mkdir()
            records.initialize(root, kind, pointer, identity=identity)
            for title in ("Wanted", "Other", "Wanted"):
                records.add(root, kind, title, semantic, fields)
            complete = records.read(root, kind, all_records=True)["records"]
            selected = records.read(root, kind, contains="Wanted", limit=1)
            self.assertEqual(selected["records"], complete[:1])
            self.assertEqual(selected["coverage"], {"total_records": 3, "selected_records": 1,
                                                   "matched_records": 2, "omitted_matches": 1, "full_collection": False})
            compact = records.read(root, kind, contains="Wanted", listing=True)
            self.assertEqual(compact["records"], [{k: v for k, v in item.items() if k != "markdown"} for item in (complete[0], complete[2])])
            self.assertTrue(records.read(root, kind, contains=".* [x]")["coverage"]["full_collection"])
            self.assertEqual(records.read(root, kind, contains="wanted")["coverage"]["matched_records"], 0)
            path = root / records.spec(kind)[3]
            path.write_bytes(path.read_bytes().replace(b"\n", b"\r\n"))
            self.assertEqual(records.read(root, kind, contains="Wanted")["records"],
                             [item for item in records.read(root, kind, all_records=True)["records"] if item["title"] == "Wanted"])
            path.write_bytes(path.read_bytes()[:-2])
            with self.assertRaises(storage.RecordError):
                records.read(root, kind, contains="Wanted", limit=1)

    def test_actual_cli_literal_mappings_and_error_states(self):
        mapping = self.root / "request with space.md"
        content = b"Literal $VALUE, $(example), .* [x], and `code`.\n"
        result = self.command("request/append.py", "--path", str(mapping), "--speaker", "Human", "--title", "Mapped fixture", "--create",
                              "--time-kind", "historical", "--timestamp", "unknown", "--reason", "Fictional unavailable time", content=content)
        self.assertEqual(result["status"], "created")
        self.assertIn(content, mapping.read_bytes())
        self.assertIn("Time Basis:** historical", result["record"]["markdown"])
        frozen = mapping.read_bytes()
        error = self.command("request/append.py", "--path", str(mapping), "--speaker", "Human", "--title", "Invalid #", "--time-kind", "now", content=content, code=1)
        self.assertEqual(error["error"]["write_state"], "not_written")
        self.assertEqual(mapping.read_bytes(), frozen)
        region = self.command("execution-plan/section.py", "read", "Current Batch")["record"]
        error = self.command("execution-plan/section.py", "set", "Current Batch", "--expected-version", "stale", content=CURRENT.encode(), code=1)
        self.assertEqual(error["error"]["code"], "stale_version")
        self.assertEqual(self.read("Current Batch")["record"], region)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--attempt", default="a01", choices=("a01", "a02", "a03"))
    args = parser.parse_args()
    log_path = WORKSPACE / ("execution-r01-" + args.attempt + "-tests.log")
    result_path = WORKSPACE / ("execution-r01-" + args.attempt + "-checks.json")
    loader = unittest.defaultTestLoader
    regressions = loader.loadTestsFromNames([
        "test_task_records", "test_record_filter", "test_record_cli",
        "test_skill_integration.SkillIntegrationTests.test_operational_local_links_and_heading_fragments_resolve"])
    edges = loader.loadTestsFromTestCase(IndependentEdges)
    counts = {"affected_regressions": regressions.countTestCases(), "independent_edges": edges.countTestCases()}
    started = time.monotonic()
    with log_path.open("x", encoding="utf-8") as log:
        result = unittest.TextTestRunner(stream=log, verbosity=2).run(unittest.TestSuite([regressions, edges]))
        log.flush()
        os.fsync(log.fileno())
    summary = {"status": "passed" if result.wasSuccessful() else "failed", "submission": SNAPSHOT,
               "governing_revision": GOVERNING, "test_counts": counts, "tests_run": result.testsRun,
               "failures": len(result.failures), "errors": len(result.errors),
               "skipped": [{"test": str(test), "reason": reason} for test, reason in result.skipped],
               "elapsed_seconds": round(time.monotonic() - started, 3), "facts": FACTS,
               "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
               "test_log_sha256": hashlib.sha256(log_path.read_bytes()).hexdigest(),
               "limits": ["Ordinary source/regression and synthetic fixtures only; no comparative evaluation",
                          "No independent full-194-test, native-backend, remote or other-platform certification",
                          "No Task/source/governing/earlier-original mutation or later-scope acceptance"]}
    data = (json.dumps(summary, indent=2, sort_keys=True) + "\n").encode()
    with result_path.open("xb") as output:
        output.write(data)
        output.flush()
        os.fsync(output.fileno())
    if result_path.read_bytes() != data:
        raise AssertionError("result read-back mismatch")
    print(json.dumps({key: summary[key] for key in ("status", "test_counts", "tests_run", "failures", "errors", "skipped", "elapsed_seconds")}))
    print("results=" + str(result_path.relative_to(REPO)))
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(main())
