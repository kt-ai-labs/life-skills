"""B02 Planning checks; synthetic writes stay in the assigned workspace."""

import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from urllib.parse import unquote, urlsplit

REPO = Path.cwd().resolve()
TASK = REPO / "tasks/agentic-execution/v0.5/01-simplify-verified-outcomes"
WORKSPACE = Path(__file__).resolve().parent
SKILL = REPO / "plugins/general/agentic-execution/skills/agentic-execution"
SNAPSHOT = "98ea4e32b690374eb19c176004808c91f961978f"
GOVERNING = "99bc92ff02bd5da78ea4dcb134dd99d0cef0df83"
DEFINITION = "87cf4a7d5d94129b5fdbede54663e2eb483d285a"
CHECKPOINT = "444b5f2153e9603f9696a787b7f50cdd478151e4"
assert WORKSPACE == TASK / "04-reviews/reviewer-workspaces/batch-B02"
sys.path.insert(0, str(SKILL / "scripts"))
from common import context, documents, records, storage
from common.markdown import Markdown, heading_line

os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
os.environ["GIT_OPTIONAL_LOCKS"] = "0"
os.environ["TMPDIR"] = str(WORKSPACE)
tempfile.tempdir = str(WORKSPACE)


def git(*args):
    return subprocess.check_output(["git", *args], cwd=REPO)


def blob(revision, path):
    return git("show", f"{revision}:{path.relative_to(REPO).as_posix()}")


def tree(revision, path):
    return git("rev-parse", f"{revision}:{path.relative_to(REPO).as_posix()}").decode().strip()


def check_identity():
    assert git("rev-parse", "HEAD").decode().strip() == SNAPSHOT
    canonical_tree = tree(SNAPSHOT, SKILL)
    assert canonical_tree == tree(CHECKPOINT, SKILL) == tree(DEFINITION, SKILL)
    installed = REPO / ".agents/skills/agentic-execution"
    assert tree(SNAPSHOT, installed) == tree(GOVERNING, SKILL)
    source_files = 0
    for row in git("ls-tree", "-r", "-z", SNAPSHOT, "--", str(SKILL.relative_to(REPO))).split(b"\0"):
        if not row:
            continue
        metadata, name = row.split(b"\t", 1)
        _, kind, oid = metadata.split()
        path = REPO / name.decode()
        assert kind == b"blob" and path.is_file() and not path.is_symlink()
        assert path.read_bytes() == git("cat-file", "blob", oid.decode())
        source_files += 1
    histories, later = {}, []
    for kind, name, count in (("human", "human-decisions.md", 20),
                              ("agentic", "agentic-decisions.md", 13),
                              ("ledger", "task-ledger.md", 71),
                              ("risk", "risk-tripwires.md", 3)):
        path = TASK / name
        submitted, expected, _ = records.parse(blob(SNAPSHOT, path), kind)
        live, actual, _ = records.parse(path.read_bytes(), kind)
        assert len(expected) == count
        for identity, item in expected.items():
            assert submitted.record(item.heading) == live.record(actual[identity].heading)
        if kind == "ledger":
            later = sorted(actual.keys() - expected.keys())
            assert later == ["LE072"]
            pointer = submitted.record(submitted.section("Current Recovery Pointer", 2))
            assert "Prepared not invoked" in pointer and "LE071" in pointer
        else:
            assert path.read_bytes() == blob(SNAPSHOT, path)
        histories[kind] = count
    region_count, graph = 0, {}
    for kind in ("brief", "plan"):
        path = TASK / f"01-task/task-{kind}.md"
        data = path.read_bytes()
        assert data == blob(SNAPSHOT, path)
        parsed = documents.parse(data, kind)
        assert len(parsed) == 5
        doc, fields, objectives, _, _ = parsed
        old = documents.parse(blob(DEFINITION, path), kind)[0]
        for section in documents.children(old, old.headings[0]):
            assert old.record(section) == doc.record(doc.section(section.title, 2))
            region_count += 1
        assert fields["Status"] == "Approved"
        assert list(objectives) == ["O01", "O02", "O03", "O04"]
        coverage = documents.coverage(TASK, kind, data)
        assert not coverage["missing_required_content"]
        assert not coverage["missing_local_dependencies"]
        assert not coverage["counterpart"]["gaps"]
        dependencies = documents.local_dependencies(doc, objectives)
        if graph:
            assert dependencies == graph
        graph = dependencies
    pending = set(graph)
    while pending:
        ready = {identity for identity in pending if not graph[identity] & pending}
        assert ready
        pending -= ready
    assert blob(DEFINITION, TASK / "risk-tripwires.md") == blob(SNAPSHOT, TASK / "risk-tripwires.md")
    preserved = [TASK / "03-execution/execution-plan.md"]
    preserved += [TASK / f"02-context/{name}/README.md" for name in (
        "D13-revised-architecture", "D14-structural-objective-grouping",
        "D15-work-necessity", "D16-conditional-adoption")]
    preserved += [TASK / f"04-reviews/{name}" for name in (
        "01-discovery/batch/C03-readiness-r01.md",
        "01-discovery/final-task-definition/C03-final-task-definition-r01.md",
        "02-execution/batches/B01-planning-r01.md",
        "02-execution/batches/B01-planning-r02.md",
        "02-execution/batches/B01-execution-r01.md")]
    for path in preserved:
        assert path.read_bytes() == blob(SNAPSHOT, path)
        if "B01-" in path.name:
            assert blob(CHECKPOINT, path) == blob(SNAPSHOT, path)
    manifest = TASK / "05-results/evidence/B01/source-inputs.sha256"
    rows = manifest.read_text().splitlines()
    assert len(rows) == 12
    for row in rows:
        expected, name = row.split(maxsplit=1)
        assert hashlib.sha256((REPO / name).read_bytes()).hexdigest() == expected
    for name in ("README.md", "source-inputs.sha256"):
        path = manifest.parent / name
        assert path.read_bytes() == blob(CHECKPOINT, path) == blob(SNAPSHOT, path)
    return {"canonical_tree": canonical_tree, "governing_tree": tree(GOVERNING, SKILL),
            "canonical_files": source_files, "submitted_histories": histories,
            "later_events": later, "definition_sections_preserved": region_count,
            "objective_graph": {key: sorted(value) for key, value in graph.items()},
            "prerequisite_artifacts": len(preserved), "B01_manifest_files": len(rows)}


def check_baseline_tests():
    selections = {
        "test_document_cli.py": ("DocumentCliTests", (
            "test_objective_all_crud_and_highest_and_all_deletions_do_not_reuse_ids",
            "test_dependency_delete_blocks_without_cascading_or_scanning_references",
            "test_plan_uses_brief_id_exact_name_and_reports_unsynchronized_drafts",
            "test_addressed_update_preserves_other_objectives_and_region_tokens",
            "test_tools_all_crud_and_shared_vs_objective_scope_and_retired_ids",
            "test_invalid_input_ambiguous_boundaries_and_stale_versions_never_write",
            "test_prettier_crlf_literals_and_following_operations",
            "test_uncertain_replacement_returns_candidate_and_does_not_retry",
            "test_all_receipt_validation_precedes_writing")),
        "test_skill_integration.py": ("SkillIntegrationTests", (
            "test_published_fictional_examples_have_complete_structural_coverage",
            "test_electricity_document_excerpts_match_current_crud_contract",
            "test_context_receipts_and_pointer_history_do_not_require_git_or_state_copies")),
        "test_storage.py": ("StorageTests", (
            "test_permissions_and_fsync_precede_atomic_publication",
            "test_acl_mismatch_is_not_written_and_changes_are_conflicts",
            "test_replacement_failure_is_uncertain_without_retry")),
    }
    suite = unittest.TestSuite()
    for filename, (class_name, names) in selections.items():
        spec = importlib.util.spec_from_file_location("b02_" + filename[:-3], SKILL / "tests" / filename)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        suite.addTests(getattr(module, class_name)(name) for name in names)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    assert result.wasSuccessful()
    return {"run": result.testsRun, "failures": len(result.failures),
            "errors": len(result.errors), "skipped": len(result.skipped)}


def check_format_and_context():
    counts = {"grouped_parser_rejections": 0, "formatted_documents": 0, "exact_context_reads": 0}
    fixtures = {}
    for kind in ("brief", "plan"):
        data = (SKILL / f"references/examples/synthetic-forecasting/task-{kind}.md").read_bytes()
        doc = documents.parse(data, kind)[0]
        collection = doc.section("Objectives", 2)
        edits = []
        for heading in doc.headings:
            if collection.body_start <= heading.start < collection.stop:
                prefix = ""
                if heading.title.startswith("O01 |"):
                    prefix = "### G01 | Data and Protocol\n\n"
                elif heading.title.startswith("O02 |"):
                    prefix = "### G02 | Forecasts and Assessment\n\n"
                edits.append((heading.start, heading.body_start,
                              (prefix + heading_line(heading.level + 1, heading.title)).encode()))
        for start, stop, replacement in reversed(edits):
            data = data[:start] + replacement + data[stop:]
        if kind == "brief":
            data = data.replace(b"- **Objective ID High-Water Mark:** 3\n",
                                b"- **Objective ID High-Water Mark:** 3\n- **Group ID High-Water Mark:** 2\n")
        fixtures[kind] = data
    fence = Markdown(b"# Probe\n\n```markdown\n### G99 | Lookalike\n#### O99 | Lookalike\n```\n\n###### Visible\n\n####### Unsupported depth\n")
    assert [(h.level, h.title) for h in fence.headings] == [(1, "Probe"), (6, "Visible")]
    assert any(line == "####### Unsupported depth" for _, line in fence.visible_lines)
    with tempfile.TemporaryDirectory(prefix="format-fixture-", dir=WORKSPACE) as temporary:
        root = Path(temporary)
        (root / "01-task").mkdir()
        for newline in (b"\n", b"\r\n"):
            for kind, original in fixtures.items():
                data = original.replace(b"\n", newline)
                doc = Markdown(data)
                expected = [(h.level, h.title) for h in doc.headings]
                try:
                    documents.parse(data, kind)
                except storage.RecordError as error:
                    assert error.code == "invalid_structure"
                    counts["grouped_parser_rejections"] += 1
                else:
                    raise AssertionError("current production parser unexpectedly accepts Groups")
                region = doc.section("Objectives", 2)
                token = documents.unit(doc, region)["version"]
                changed = Markdown(data.replace(b"Create a reproducible", b"Create another reproducible", 1)
                                   if kind == "brief" else data.replace(b"Generate 365", b"Generate 366", 1))
                assert documents.unit(changed, changed.section("Objectives", 2))["version"] != token
                outside = Markdown(data + newline + b"## Unrelated Fixture Section" + newline + newline + b"Synthetic." + newline)
                assert documents.unit(outside, outside.section("Objectives", 2))["version"] == token
                formatted = subprocess.run(
                    ["node", str(REPO / "node_modules/prettier/bin/prettier.cjs"), "--parser", "markdown",
                     "--prose-wrap", "always", "--print-width", "30"], input=data,
                    capture_output=True, check=True, cwd=WORKSPACE).stdout.replace(b"\n", newline)
                assert [(h.level, h.title) for h in Markdown(formatted).headings] == expected
                counts["formatted_documents"] += 1
                for value in (data, formatted):
                    (root / f"01-task/task-{kind}.md").write_bytes(value)
                    output = context.context(root, ledger=TASK / "task-ledger.md")["items"][kind]
                    assert output["status"] == "read" and output["markdown"].encode() == value
                    counts["exact_context_reads"] += 1
    return counts


def check_links():
    def visible(text):
        fence, lines = None, []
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

    sources = [TASK / "01-task/task-brief.md", TASK / "01-task/task-plan.md",
               TASK / "03-execution/execution-plan.md"]
    sources += [SKILL / f"references/{name}.md" for name in (
        "task-artifacts", "task-definition", "consumer-policies", "record-helpers/documents",
        "record-helpers/context", "examples/README", "examples/composed-consumer")]
    count = 0
    for source in sources:
        for destination in re.findall(r"\]\(([^)]+)\)", visible(source.read_text())):
            link = urlsplit(destination)
            if link.scheme or destination.startswith("<"):
                continue
            target = source.parent / unquote(link.path) if link.path else source
            assert "private-evidence" not in target.parts
            assert target.exists(), (source, destination)
            if link.fragment and target.suffix == ".md":
                assert unquote(link.fragment) in anchors(target.read_text()), (source, destination)
            count += 1
    return {"source_files": len(sources), "local_links": count}


if __name__ == "__main__":
    result = {"snapshot": SNAPSHOT, "identity": check_identity(),
              "baseline_tests": check_baseline_tests(), "format_only_probe": check_format_and_context(),
              "links": check_links(), "scope": "Planning evidence only; no B02 implementation or empirical claim"}
    result["script_sha256"] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    print(json.dumps(result, sort_keys=True))
