"""Independent B02 implementation checks; all writes stay in this workspace."""

import hashlib
import importlib
import io
import itertools
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[7]
TASK = REPO / "tasks/agentic-execution/v0.5/01-simplify-verified-outcomes"
WORKSPACE = Path(__file__).resolve().parent
SKILL = REPO / "plugins/general/agentic-execution/skills/agentic-execution"
SNAPSHOT = "cc31e2111ea1f9257dbf5db708f07ff72be53db3"
PLANNING = "98ea4e32b690374eb19c176004808c91f961978f"
GOVERNING = "99bc92ff02bd5da78ea4dcb134dd99d0cef0df83"
assert WORKSPACE == TASK / "04-reviews/reviewer-workspaces/batch-B02"
sys.dont_write_bytecode = True
os.environ.update(PYTHONDONTWRITEBYTECODE="1", GIT_OPTIONAL_LOCKS="0",
                  NODE_DISABLE_COMPILE_CACHE="1", TMPDIR=str(WORKSPACE))
os.environ.pop("NODE_COMPILE_CACHE", None)
tempfile.tempdir = str(WORKSPACE)
sys.path[:0] = [str(SKILL / "scripts"), str(SKILL / "tests")]
from common import context, documents, records, storage


def git(*args):
    return subprocess.check_output(["git", *args], cwd=REPO)


def blob(revision, path):
    return git("show", f"{revision}:{path.relative_to(REPO).as_posix()}")


def tree(revision, path):
    return git("rev-parse", f"{revision}:{path.relative_to(REPO).as_posix()}").decode().strip()


def files_at(revision, path):
    result = {}
    for row in git("ls-tree", "-r", "-z", revision, "--", path.relative_to(REPO).as_posix()).split(b"\0"):
        if row:
            metadata, name = row.split(b"\t", 1)
            mode, kind, identity = metadata.split()
            assert kind == b"blob" and mode in (b"100644", b"100755")
            result[REPO / name.decode()] = git("cat-file", "blob", identity.decode())
    return result


def check_identity():
    assert git("rev-parse", "HEAD").decode().strip() == SNAPSHOT
    canonical = files_at(SNAPSHOT, SKILL)
    for path, data in canonical.items():
        assert path.is_file() and not path.is_symlink() and path.read_bytes() == data
    installed = REPO / ".agents/skills/agentic-execution"
    original = files_at(GOVERNING, SKILL)
    for path, data in original.items():
        target = installed / path.relative_to(SKILL)
        assert target.is_file() and not target.is_symlink() and target.read_bytes() == data
    assert tree(SNAPSHOT, installed) == tree(GOVERNING, SKILL)
    manifest = TASK / "05-results/evidence/B02/source-inputs.sha256"
    assert manifest.read_bytes() == blob(SNAPSHOT, manifest)
    entries = {}
    for row in manifest.read_text().splitlines():
        digest, name = row.split(maxsplit=1)
        path = REPO / name
        assert path in canonical and hashlib.sha256(canonical[path]).hexdigest() == digest
        entries[name] = digest
    changed = set(git("diff", "--name-only", PLANNING, SNAPSHOT, "--",
                      SKILL.relative_to(REPO).as_posix()).decode().splitlines())
    assert len(entries) == 13 and changed == entries.keys()
    histories, later = {}, []
    for kind, name, count in (("human", "human-decisions.md", 20),
                              ("agentic", "agentic-decisions.md", 13),
                              ("ledger", "task-ledger.md", 76),
                              ("risk", "risk-tripwires.md", 3)):
        path = TASK / name
        submitted, expected, _ = records.parse(blob(SNAPSHOT, path), kind)
        live, actual, _ = records.parse(path.read_bytes(), kind)
        assert len(expected) == count
        for identity, item in expected.items():
            assert submitted.record(item.heading) == live.record(actual[identity].heading)
        if kind == "ledger":
            older, previous, _ = records.parse(blob(PLANNING, path), kind)
            for identity, item in previous.items():
                assert older.record(item.heading) == submitted.record(expected[identity].heading)
            later = sorted(actual.keys() - expected.keys())
            pointer = submitted.record(submitted.section("Current Recovery Pointer", 2))
            assert "LE076" in pointer
        else:
            assert path.read_bytes() == blob(SNAPSHOT, path) == blob(PLANNING, path)
        histories[kind] = count
    for kind in ("brief", "plan"):
        path = TASK / f"01-task/task-{kind}.md"
        assert path.read_bytes() == blob(SNAPSHOT, path) == blob(PLANNING, path)
        parsed = documents.parse(path.read_bytes(), kind)
        assert len(parsed) == 5 and list(parsed[2]) == ["O01", "O02", "O03", "O04"]
        coverage = documents.coverage(TASK, kind, path.read_bytes())
        assert not coverage["groups"] and not coverage["dependency_cycles"]
        assert not coverage["missing_required_content"] and not coverage["counterpart"]["gaps"]
    original_path = TASK / "04-reviews/02-execution/batches/B02-planning-r01.md"
    assert original_path.read_bytes() == blob(SNAPSHOT, original_path)
    assert hashlib.sha256(original_path.read_bytes()).hexdigest() == "359639172c8d20d38f4f49f292c7c01204187f62dca43c254120b984f4642274"
    for name in ("README.md", "source-inputs.sha256"):
        path = TASK / "05-results/evidence/B02" / name
        assert path.read_bytes() == blob(SNAPSHOT, path)
    sizes = {}
    for label, revision in (("B05", GOVERNING), ("B02", SNAPSHOT)):
        source = files_at(revision, SKILL)
        markdown = {p: d for p, d in source.items() if p.suffix == ".md"}
        operational = {p: d for p, d in markdown.items()
                       if not p.is_relative_to(SKILL / "references/examples")}
        sizes[label] = {"entrypoint": len(source[SKILL / "SKILL.md"]),
                        "operational_files": len(operational),
                        "operational_bytes": sum(map(len, operational.values())),
                        "all_markdown_files": len(markdown),
                        "all_markdown_bytes": sum(map(len, markdown.values()))}
    assert sizes["B02"]["operational_bytes"] == 275323
    assert sizes["B05"]["operational_bytes"] == 274269
    example_records = 0
    for kind in ("brief", "plan"):
        path = SKILL / f"references/examples/synthetic-forecasting/task-{kind}.md"
        current = documents.parse(path.read_bytes(), kind)
        old = documents.parse(blob(PLANNING, path), kind)
        for identity, heading in current[2].items():
            old_heading = old[2][identity]
            assert documents.shift_objective(current[0], heading, 3) == old[0].data[old_heading.start:old_heading.end]
            example_records += 1
    return {"canonical_tree": tree(SNAPSHOT, SKILL), "canonical_files": len(canonical),
            "governing_tree": tree(GOVERNING, SKILL), "installed_files": len(original),
            "manifest": entries, "histories": histories, "later_events": later,
            "example_records_preserved": example_records, "sizes": sizes}


class IndependentEdges(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="independent-B02-", dir=WORKSPACE)
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        (self.root / "01-task").mkdir()
        for kind in ("brief", "plan"):
            self.path(kind).write_bytes((SKILL / f"references/examples/synthetic-forecasting/task-{kind}.md").read_bytes())

    def path(self, kind):
        return self.root / f"01-task/task-{kind}.md"

    def regroup(self, kind, value, token=None):
        basis = documents.group(self.root, kind, "read")["record"]["version"]
        return documents.group(self.root, kind, "regroup", content=json.dumps(value),
                               expected_version=token or basis)

    def test_crlf_literal_records_survive_group_flat_group_roundtrip(self):
        before, suffixes = {}, {}
        for kind in ("brief", "plan"):
            path = self.path(kind)
            data = path.read_bytes().replace(b"#### O01 |", b"  ####\tO01 |", 1)
            data += b"\n## Unrelated Source Region\n\nLiteral `$INPUT` and references.\n"
            data = data.replace(b"\n", b"\r\n")
            path.write_bytes(data)
            parsed = documents.parse(data, kind)
            before[kind] = {i: documents.shift_objective(parsed[0], h, 3) for i, h in parsed[2].items()}
            suffixes[kind] = data[data.index(b"\r\n## References"):]
        for kind in ("brief", "plan"):
            path = self.path(kind)
            self.regroup(kind, [])
            current = documents.parse(path.read_bytes(), kind)
            self.assertEqual({i: documents.shift_objective(current[0], h, 3) for i, h in current[2].items()}, before[kind])
            self.assertEqual(path.read_bytes()[path.read_bytes().index(b"\r\n## References"):], suffixes[kind])
        for kind in ("brief", "plan"):
            path = self.path(kind)
            if kind == "brief":
                self.regroup(kind, [{"title": "Complete results", "objectives": ["O03", "O01", "O02"]}])
            else:
                self.regroup(kind, [{"id": "G03", "objectives": ["O03", "O01", "O02"]}])
            current = documents.parse(path.read_bytes(), kind)
            self.assertEqual({i: documents.shift_objective(current[0], h, 3) for i, h in current[2].items()}, before[kind])
            self.assertEqual(context.context(self.root)["items"][kind]["markdown"].encode(), path.read_bytes())

    def test_invalid_late_json_entry_never_persists_allocated_group_or_partial_move(self):
        before = self.path("brief").read_bytes()
        value = [{"title": "New allocation", "objectives": ["O01"]},
                 {"title": "Invalid final member", "objectives": ["O02", "O99"]}]
        with self.assertRaises(storage.RecordError):
            self.regroup("brief", value)
        self.assertEqual(self.path("brief").read_bytes(), before)
        result = self.regroup("brief", [{"title": "Valid allocation", "objectives": ["O01", "O02", "O03"]}])
        self.assertEqual(result["coverage"]["groups"][0]["id"], "G03")

    def test_title_change_invalidates_whole_collection_not_member_token(self):
        basis = documents.group(self.root, "brief", "read")["record"]["version"]
        member = documents.objective(self.root, "brief", "read", "O01")["record"]
        group = documents.group(self.root, "brief", "read", "G01")["record"]
        documents.group(self.root, "brief", "update", "G01", title="Revised preparation", expected_version=group["version"])
        before = self.path("brief").read_bytes()
        with self.assertRaises(storage.RecordError):
            self.regroup("brief", [], basis)
        self.assertEqual(self.path("brief").read_bytes(), before)
        self.assertEqual(documents.objective(self.root, "brief", "read", "O01")["record"], member)

    def test_pair_writes_are_separate_and_wrong_membership_cannot_silently_sync(self):
        before = self.path("plan").read_bytes()
        self.regroup("brief", [{"id": "G02", "objectives": ["O01"]},
                               {"id": "G01", "objectives": ["O02", "O03"]}])
        self.assertEqual(self.path("plan").read_bytes(), before)
        gaps = documents.coverage(self.root, "plan", before)["counterpart"]["gaps"]
        self.assertIn("Group identity/order mismatch", gaps)
        with self.assertRaises(storage.RecordError):
            self.regroup("plan", [{"id": "G01", "objectives": ["O01", "O02"]},
                                  {"id": "G02", "objectives": ["O03"]}])
        self.assertEqual(self.path("plan").read_bytes(), before)
        self.regroup("plan", [{"id": "G02", "objectives": ["O01"]},
                              {"id": "G01", "objectives": ["O02", "O03"]}])
        self.assertFalse(documents.coverage(self.root, "plan", self.path("plan").read_bytes())["counterpart"]["gaps"])

    def test_flat_mode_retains_retired_groups_and_rejects_reuse(self):
        self.regroup("brief", [])
        before = self.path("brief").read_bytes()
        with self.assertRaises(storage.RecordError):
            self.regroup("brief", [{"id": "G01", "objectives": ["O01", "O02", "O03"]}])
        self.assertEqual(self.path("brief").read_bytes(), before)
        self.assertEqual(documents.parse(before, "brief")[1]["Group ID High-Water Mark"], "2")

    def test_cycle_witnesses_match_independent_acyclicity_for_all_three_node_graphs(self):
        ids = ("O01", "O02", "O03")
        edges = list(itertools.product(ids, repeat=2))
        for mask in range(1 << len(edges)):
            graph = {identity: set() for identity in ids}
            for index, (source, target) in enumerate(edges):
                if mask & (1 << index):
                    graph[source].add(target)
            remaining = set(ids)
            while remaining:
                ready = {identity for identity in remaining if not graph[identity] & remaining}
                if not ready:
                    break
                remaining -= ready
            witnesses = documents.dependency_cycles(graph)
            self.assertEqual(bool(witnesses), bool(remaining), (mask, graph, witnesses))
            for witness in witnesses:
                self.assertEqual(witness[0], witness[-1])
                self.assertTrue(all(target in graph[source] for source, target in zip(witness, witness[1:])))


def run_tests(mode):
    suite = unittest.TestSuite()
    if mode == "regression":
        for name in ("test_document_groups", "test_document_cli", "test_skill_integration"):
            suite.addTests(unittest.defaultTestLoader.loadTestsFromModule(importlib.import_module(name)))
    else:
        suite.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(IndependentEdges))
    output = io.StringIO()
    result = unittest.TextTestRunner(stream=output, verbosity=2).run(suite)
    log = output.getvalue()
    print(log, end="")
    with (WORKSPACE / f"{mode}-execution-r01.log").open("x") as target:
        target.write(log)
    return {"tests": result.testsRun, "failures": len(result.failures), "errors": len(result.errors),
            "skips": [(test.id(), reason) for test, reason in result.skipped],
            "success": result.wasSuccessful()}, result.wasSuccessful()


if __name__ == "__main__":
    mode = sys.argv[1]
    assert mode in ("identity", "regression", "edges")
    result, success = (check_identity(), True) if mode == "identity" else run_tests(mode)
    report = {"mode": mode, "snapshot": SNAPSHOT, "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              "python": sys.version, "result": result,
              "scope": "Independent B02 implementation checks only; no Git writes, network or empirical evaluation"}
    with (WORKSPACE / f"{mode}-execution-r01.json").open("x") as target:
        json.dump(report, target, indent=2, sort_keys=True)
        target.write("\n")
    print(json.dumps(report, sort_keys=True))
    sys.exit(0 if success else 1)
