"""Read-only B06 Planning r02 input and preserved-evidence applicability.

Run from the repository root with the existing interpreter and -B.
No regression, fixture, semantic full audit, remote query or Git mutation.
"""

import ast
from collections import Counter
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys


ROOT = Path.cwd()
TASK = Path("tasks/agentic-execution/v0.5/01-simplify-verified-outcomes")
SOURCE = Path("plugins/general/agentic-execution/skills/agentic-execution")
INSTALLED = Path(".agents/skills/agentic-execution")
SNAPSHOT = "2f8105df750d85699488523f9a77ac0ae28e77c0"
GOVERNING = "99bc92ff02bd5da78ea4dcb134dd99d0cef0df83"
PRIOR_B06 = "66aa4ff29d67179e78ef671e53c5f70164f074f3"
B07_REVIEWED = "2eecb0e24615305662a555074e47c4a2580f2d48"
B07_PRESERVED = "73839a11e23428b0eb5fded2758136b14c969e2f"
CANDIDATE_TREE = "afdc6e2f8294cb8aed5a1b94d092320cee24bb0c"
HISTORY = {
    "B01": "444b5f2153e9603f9696a787b7f50cdd478151e4",
    "B02": "6066ac705f0a87eaa741361beb83653b649fd267",
    "B03": "9a45346d2bb9028b8838031f2f74421d56ff5d5c",
    "B04": "8d120913b7a539007f508be557f88556765ca3ec",
    "B05": "68e7d29ca2080163c87d6170b2b747806b55006e",
}
CHANGED = {
    SOURCE / "scripts/common/task_records.py",
    SOURCE / "references/discovery.md",
    *(SOURCE / "tests" / name for name in
      ("test_task_records.py", "test_preflight.py", "test_skill_integration.py")),
}
REPOSITORY_INPUTS = {
    Path("README.md"), Path("docs/agentic-execution/README.md"),
    Path("docs/agentic-execution/product-backlog.md"),
    *(Path(f"docs/agentic-execution/v{version}/proposal.md") for version in ("0.3", "0.4", "0.5")),
    Path("plugins/general/agentic-execution/plugin.json"),
    Path("plugins/general/agentic-execution/.claude-plugin/plugin.json"),
    Path(".agents/plugins/marketplace.json"), Path(".claude-plugin/marketplace.json"),
}

sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / INSTALLED / "scripts"))
from common import documents, records  # noqa: E402
from common.markdown import Markdown, metadata  # noqa: E402


def git(*args):
    return subprocess.run(["git", "--no-optional-locks", *map(str, args)], cwd=ROOT,
                          check=True, capture_output=True).stdout


@lru_cache(maxsize=None)
def blob(revision, path):
    return git("show", f"{revision}:{path.as_posix()}")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def unchanged(path, *revisions):
    data = (ROOT / path).read_bytes()
    assert all(data == blob(revision, path) for revision in revisions), path.as_posix()
    return data


def paths(revision, prefix):
    result = set()
    for entry in git("ls-tree", "-rz", revision, "--", prefix).split(b"\0"):
        if entry:
            header, name = entry.split(b"\t", 1)
            mode, kind, _ = header.split()
            assert kind == b"blob" and mode in (b"100644", b"100755"), "Nonregular input"
            result.add(Path(name.decode()))
    return result


def manifest(path, scope, expected_digest):
    data = unchanged(path, B07_REVIEWED, B07_PRESERVED, SNAPSHOT)
    assert digest(data) == expected_digest, "Manifest identity differs"
    entries = {}
    for line in data.decode().splitlines():
        identity, name = line.split(maxsplit=1)
        source = Path(name)
        assert re.fullmatch(r"[0-9a-f]{64}", identity), "Invalid manifest digest"
        assert not source.is_absolute() and ".." not in source.parts, "Unsafe manifest path"
        assert source not in entries and not (ROOT / source).is_symlink(), "Duplicate/linked input"
        assert digest(unchanged(source, SNAPSHOT)) == identity, source.as_posix()
        entries[source] = identity
    assert set(entries) == scope, "Manifest does not cover complete input scope"
    return {"inputs": len(entries), "sha256": digest(data)}


def log(path, count, seconds, modules, expected_digest):
    data = unchanged(path, B07_PRESERVED, SNAPSHOT)
    assert digest(data) == expected_digest, "Preserved regression log differs"
    defined = set()
    for module in modules:
        for node in ast.parse(blob(SNAPSHOT, SOURCE / "tests" / (module + ".py"))).body:
            if isinstance(node, ast.ClassDef):
                for method in node.body:
                    if isinstance(method, (ast.FunctionDef, ast.AsyncFunctionDef)) and method.name.startswith("test_"):
                        defined.add(f"{module}.{node.name}.{method.name}")
    text = data.decode()
    starts = list(re.finditer(r"^test_\w+ \((test_\w+\.\w+\.test_\w+)\)", text, re.M))
    outcomes = {}
    for index, start in enumerate(starts):
        block = text[start.start():starts[index + 1].start() if index + 1 < len(starts) else len(text)]
        found = re.findall(r"\.\.\. (ok|skipped '[^'\n]*')$", block, re.M)
        assert start[1] not in outcomes and len(found) == 1, "Duplicate/incomplete test outcome"
        outcomes[start[1]] = found[0]
    assert set(outcomes) == defined and len(defined) == count, "Logged source-test identities differ"
    skipped = {name: value for name, value in outcomes.items() if value != "ok"}
    if count == 226:
        assert skipped == {"test_storage.NativeLinuxAclTests.test_extended_acl_is_not_lost_on_replace":
                           "skipped 'requires native Linux POSIX ACLs'"}, "Unexpected exclusion"
        ending = "OK (skipped=1)"
    else:
        assert not skipped, "Unexpected independent affected-suite exclusion"
        ending = "OK"
    assert f"Ran {count} tests in {seconds}s\n\n{ending}\n" in text, "Completion summary missing"
    return {"tests": count, "seconds": seconds, "modules": len(modules), "result": ending,
            "sha256": digest(data), "new_run": False}


def boundaries():
    path = TASK / "04-reviews/reviewer-workspaces/batch-B07/boundary-results-r01.json"
    data = unchanged(path, B07_PRESERVED, SNAPSHOT)
    assert digest(data) == "d63f211ebec8c8867b7451ce27c7494c9a324ab6c559d2fa2f43e2f4df63e889"
    result = json.loads(data)
    assert result["snapshot"] == B07_REVIEWED and result["candidate_tree"] == CANDIDATE_TREE
    assert result["canonical_unchanged"] is True
    for name, identity in result["source_sha256"].items():
        assert digest(blob(SNAPSHOT, SOURCE / "scripts" / name)) == identity, "Boundary source changed"
    discovery = result["discovery"]
    assert discovery["cue_sha256"] == digest(blob(SNAPSHOT, SOURCE / "references/discovery.md"))
    assert discovery["new_report_and_matching_queue_titles"] and discovery["historical_exclusion_explicit"]
    reads, sets = result["read_cases"], result["set_cases"]
    assert len(reads) == 110 and len(sets) == 10
    assert Counter(row["newlines"] for row in reads) == {"LF": 55, "CRLF": 55}
    assert Counter(row["newlines"] for row in sets) == {"LF": 5, "CRLF": 5}
    assert len({(row["case"], row["newlines"]) for row in reads}) == 110
    assert len({(row["case"], row["newlines"]) for row in sets}) == 10
    checked = {"default_execution_absent", "explicit_valid_mapping", "valid_current",
               "valid_current_provisional_next", "valid_current_history", "fenced_malformed_lookalikes",
               "tilde_fenced_malformed_lookalikes", "nonidentity_subheading"}
    partial = {"explicit_execution_absent", "no_work_current", "no_work_without_horizons",
               "provisional_next_only", "historical_only", "missing_batch_status", "missing_step_status"}
    for row in reads:
        assert row["api_cli_agree"] and row["all_fixture_bytes_unchanged"]
        name = row["case"]
        expected = 0 if name in checked else 2 if name in partial or name.startswith(("current_without_step", "missing_step_")) else 1
        assert row["preflight_exit"] == expected
        assert row["preflight_status"] == {0: "checked", 1: "invalid", 2: "partial"}[expected]
        if name.startswith("current_without_step"):
            assert row["missing_current_structure"] == ["B01/Step identity"]
            assert row["steps"] == (["E03"] if name == "current_without_step_next_has_step" else [])
    for row in sets:
        assert row["all_fixture_bytes_unchanged"]
        if row["case"] == "valid_no_op":
            assert row["api_cli_agree"] and row["cli_exit"] == 0 and row["status"] == "unchanged"
        else:
            assert row["api_cli_reject"] and row["cli_exit"] == 1 and row["write_state"] == "not_written"
    return {"reads": 110, "updates": 10, "all_cases_reconciled": True, "sha256": digest(data), "new_run": False}


def main():
    candidate = paths(SNAPSHOT, SOURCE)
    assert len(candidate) == 115
    actual = {p for p in (ROOT / SOURCE).rglob("*") if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc"}
    assert {p.relative_to(ROOT) for p in actual} == candidate, "Live canonical inventory differs"
    for revision in (SNAPSHOT, B07_REVIEWED, B07_PRESERVED):
        assert git("rev-parse", f"{revision}:{SOURCE}").decode().strip() == CANDIDATE_TREE
    changes = {Path(p.decode()) for p in git("diff", "--name-only", "-z", PRIOR_B06, SNAPSHOT, "--", SOURCE).split(b"\0") if p}
    assert changes == CHANGED, "Correction delta differs"
    governing = paths(GOVERNING, INSTALLED)
    assert len(governing) == 99 and governing == paths(SNAPSHOT, INSTALLED)
    for path in governing:
        unchanged(path, GOVERNING, SNAPSHOT)
    live_governing = {p.relative_to(ROOT) for p in (ROOT / INSTALLED).rglob("*")
                      if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc"}
    assert live_governing == governing, "Governing inventory differs"

    evidence = TASK / "05-results/evidence/B07"
    source_manifest = manifest(evidence / "source-inputs.sha256", candidate,
                               "4cb4ca23ff03074233da73fa214cf974daa61a19d7a35c2f41b4e55a5402b272")
    repository_manifest = manifest(evidence / "repository-inputs.sha256", REPOSITORY_INPUTS,
                                   "97ade80af92a726f92fcdcee780db4b473984160017963600c6983ed871220bd")
    for path in REPOSITORY_INPUTS:
        unchanged(path, PRIOR_B06, B07_REVIEWED, B07_PRESERVED, SNAPSHOT)
    for name in ("01-task/task-brief.md", "01-task/task-plan.md", "01-task/request.md", "human-decisions.md", "risk-tripwires.md"):
        unchanged(TASK / name, PRIOR_B06, SNAPSHOT)
    unchanged(TASK / "03-execution/execution-plan.md", SNAPSHOT)
    histories = {}
    for kind, filename, count in (("human", "human-decisions.md", 28), ("agentic", "agentic-decisions.md", 19),
                                  ("ledger", "task-ledger.md", 134), ("risk", "risk-tripwires.md", 3)):
        submitted_doc, submitted, _ = records.parse(blob(SNAPSHOT, TASK / filename), kind)
        live_doc, live, _ = records.parse((ROOT / TASK / filename).read_bytes(), kind)
        prior_doc, prior, _ = records.parse(blob(PRIOR_B06, TASK / filename), kind)
        assert len(submitted) == count
        for identity, item in submitted.items():
            assert submitted_doc.record(item.heading) == live_doc.record(live[identity].heading), identity
        for identity, item in prior.items():
            assert prior_doc.record(item.heading) == submitted_doc.record(submitted[identity].heading), identity
        if kind == "ledger":
            start, live_start = submitted_doc.section("Events", 2).start, live_doc.section("Events", 2).start
            assert live_doc.data[live_start:].startswith(submitted_doc.data[start:]), "Submitted event prefix changed"
        extra = sorted(set(live) - set(submitted))
        assert extra == (["LE135"] if kind == "ledger" else []), "Unexpected later history"
        histories[kind] = {"submitted": count, "live": len(live), "prior_prefix_unchanged": True, "later": extra}

    paired = {}
    for kind in ("brief", "plan"):
        data = blob(SNAPSHOT, TASK / f"01-task/task-{kind}.md")
        coverage = documents.coverage(ROOT / TASK, kind, data)
        assert not coverage["missing_required_content"] and not coverage["missing_local_dependencies"]
        assert coverage["counterpart"]["status"] == "read" and not coverage["counterpart"]["gaps"]
        doc, _, objectives, tools, _ = documents.parse(data, kind)
        assert list(objectives) == ["O01", "O02", "O03", "O04"]
        paired[kind] = {"dependencies": {identity: sorted(value) for identity, value in documents.local_dependencies(doc, objectives).items()},
                        "tools": list(tools)}
    doc = Markdown(blob(SNAPSHOT, TASK / "03-execution/execution-plan.md"))
    current = doc.section("Current Batch", 2)
    headings = [h for h in doc.headings if current.body_start <= h.start < current.stop]
    assert [h.title for h in headings if h.level == 3] == ["B06 | Consolidated Complete-Skill Audit and Candidate Preservation"]
    steps = [h for h in headings if h.level == 4]
    assert [h.title for h in steps] == ["E18 | Establish Complete Audited Candidate Readiness"]
    fields, _ = metadata(doc.content(steps[0]))
    assert {"Status", "Inputs", "Action", "Correction", "Completion", "Evidence", "Mapping"} <= fields.keys()
    assert fields["Status"].startswith("Restored, awaiting renewed Planning")

    retained = {}
    for batch, revision in {**HISTORY, "B07": B07_PRESERVED}.items():
        git("merge-base", "--is-ancestor", revision, SNAPSHOT)
        primary = paths(revision, TASK / f"05-results/evidence/{batch}")
        primary.add(TASK / f"04-reviews/02-execution/batches/{batch}-execution-r01.md")
        for path in primary:
            unchanged(path, revision, SNAPSHOT)
        retained[batch] = {"preservation": revision, "primary_files_unchanged": len(primary)}
    for path, identity in {
        TASK / "04-reviews/02-execution/batches/B06-planning-r01.md": "abfc289f83da4d41e64c0a1230df2287c4b1c73fd65824c4aa8099dc2e270530",
        TASK / "04-reviews/02-execution/batches/B06-execution-r01.md": "4360fb6ece3823ec7da3c06d05b30ae8bd58cebb2de8fdaf92aefbb2d8b25004",
    }.items():
        assert digest(unchanged(path, SNAPSHOT)) == identity, "Earlier original changed"
    unchanged(TASK / "05-results/evidence/B06/README.md", PRIOR_B06, SNAPSHOT)
    unchanged(TASK / "04-reviews/01-discovery/final-task-definition/C05-final-task-definition-r01.md", PRIOR_B06, SNAPSHOT)
    b07_original = unchanged(TASK / "04-reviews/02-execution/batches/B07-execution-r01.md", B07_PRESERVED, SNAPSHOT)

    operational = {p.relative_to(SOURCE) for p in candidate if p.suffix == ".md" and not p.is_relative_to(SOURCE / "references/examples")}
    baseline = {p.relative_to(SOURCE) for p in paths(GOVERNING, SOURCE) if p.suffix == ".md" and not p.is_relative_to(SOURCE / "references/examples")}
    assert operational == baseline and len(operational) == 38
    sizes = (sum(len(blob(GOVERNING, SOURCE / p)) for p in baseline),
             sum(len(blob(SNAPSHOT, SOURCE / p)) for p in operational), len(blob(SNAPSHOT, SOURCE / "SKILL.md")))
    assert sizes == (274269, 273031, 8976)
    for name in ("package.json", "package-lock.json", "pyproject.toml", ".prettierignore"):
        unchanged(Path(name), PRIOR_B06, SNAPSHOT)
    companion = TASK / "private-evidence/reviewer-workspaces/batch-B06"
    assert (ROOT / companion).is_dir() and not (ROOT / companion).is_symlink()
    git("check-ignore", "-q", "--no-index", companion / "fictional-planning-r02.tmp")
    assert not git("ls-files", "--", companion) and not git("diff", "--cached", "--name-only", "--", companion)
    modules = sorted(p.stem for p in candidate if p.parent == SOURCE / "tests" and p.name.startswith("test_") and p.suffix == ".py")
    full = log(evidence / "regression.txt", 226, "42.606", modules,
               "e0c44b9ea2955e4b7bbe05f5186077afd83289074b7d65afa7d337756485d18b")
    affected = log(TASK / "04-reviews/reviewer-workspaces/batch-B07/affected-regression-r01.txt", 37, "13.362",
                   ["test_task_records", "test_preflight", "test_skill_integration"],
                   "dc19e949286c2a6dfd43c909bcf12e1e63a45ec7665fa425d33dc82f05b33d17")
    print(json.dumps({"round": "B06-planning-r02", "snapshot": SNAPSHOT, "candidate_tree": CANDIDATE_TREE,
                      "canonical_manifest": source_manifest, "repository_manifest": repository_manifest,
                      "changed_canonical_inputs": sorted(p.relative_to(SOURCE).as_posix() for p in changes),
                      "governing_files_unchanged": 99, "histories": histories, "definition_structure": paired,
                      "current": {"batch": "B06", "steps": ["E18"], "status": fields["Status"]},
                      "retained_primary_evidence": retained, "B07_original_sha256": digest(b07_original),
                      "full_executor_regression": full, "independent_affected_regression": affected,
                      "independent_boundaries": boundaries(), "source_bytes": {"paths": 38, "baseline": sizes[0], "candidate": sizes[1], "entrypoint": sizes[2]},
                      "runtime": {"python": sys.version.split()[0], "node": subprocess.run(["node", "--version"], check=True, capture_output=True, text=True).stdout.strip(),
                                  "prettier": json.loads((ROOT / "node_modules/prettier/package.json").read_text())["version"]},
                      "limits": "Read-only mechanical applicability, not new regression, fixtures, complete re-audit, behavior/efficiency, remote certification, Git mutation or any gate acceptance."},
                     indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
