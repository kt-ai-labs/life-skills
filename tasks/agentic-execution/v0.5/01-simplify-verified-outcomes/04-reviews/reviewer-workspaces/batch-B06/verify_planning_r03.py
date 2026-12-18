"""Read-only B06 Planning r03 identity and retained-evidence applicability.

Run from the repository root with the existing interpreter and -B.
No fixtures, regression, complete semantic audit, remote query or Git mutation.
"""

import ast
from collections import Counter
import json
from pathlib import Path
import re
import subprocess
import sys

import verify_planning_r02 as previous


ROOT, TASK, SOURCE, INSTALLED = previous.ROOT, previous.TASK, previous.SOURCE, previous.INSTALLED
git, blob, digest, paths, unchanged = previous.git, previous.blob, previous.digest, previous.paths, previous.unchanged
SNAPSHOT = "b05243bb687c67f1dd0d62324ff2758b14d24fe0"
GOVERNING = previous.GOVERNING
C05 = "66886eceb0e97aa525d64504e5467b360b63afd7"
PRIOR_B06 = "408a6fe1a1f5049f1ecad319cd96bd29fb46792d"
B08_REVIEWED = "5da2b6179b93ad23638beaf5ed6a1b57be48e7ed"
B08_PRESERVED = "cee0f2ae2615279df6a3e869a357df2f7caba818"
CANDIDATE = "95327e9159ae138e1fb5a9d3fc5a4328c4bdcaa3"
WORKSPACE = TASK / "04-reviews/reviewer-workspaces/batch-B06"
B08_WORKSPACE = TASK / "04-reviews/reviewer-workspaces/batch-B08"
EVIDENCE = TASK / "05-results/evidence/B08"
CHECKPOINTS = {**previous.HISTORY, "B07": previous.B07_PRESERVED, "B08": B08_PRESERVED}

from common import documents, records
from common.markdown import Markdown, metadata


def manifest(path, expected, identity):
    data = unchanged(path, B08_REVIEWED, B08_PRESERVED, SNAPSHOT)
    assert digest(data) == identity, "Manifest identity changed"
    entries = {}
    for line in data.decode("utf-8").splitlines():
        checksum, name = line.split(maxsplit=1)
        target = Path(name)
        assert re.fullmatch(r"[0-9a-f]{64}", checksum), "Invalid manifest digest"
        assert not target.is_absolute() and ".." not in target.parts, "Nonportable manifest target"
        assert target not in entries and not (ROOT / target).is_symlink(), "Duplicate or linked input"
        assert digest(unchanged(target, B08_REVIEWED, B08_PRESERVED, SNAPSHOT)) == checksum, name
        entries[target] = checksum
    assert set(entries) == expected, "Manifest scope is incomplete"
    return {"files": len(entries), "sha256": digest(data), "new_run": False}


def regression(path, modules, count, seconds, identity):
    data = unchanged(path, B08_PRESERVED, SNAPSHOT)
    assert digest(data) == identity, "Retained log identity changed"
    defined = set()
    for module in modules:
        source = ast.parse(blob(SNAPSHOT, SOURCE / "tests" / (module + ".py")))
        for node in source.body:
            if isinstance(node, ast.ClassDef):
                for method in node.body:
                    if isinstance(method, (ast.FunctionDef, ast.AsyncFunctionDef)) and method.name.startswith("test_"):
                        defined.add(f"{module}.{node.name}.{method.name}")
    text = data.decode("utf-8")
    starts = list(re.finditer(r"^test_\w+ \((test_\w+\.\w+\.test_\w+)\)", text, re.M))
    outcomes = {}
    for index, start in enumerate(starts):
        stop = starts[index + 1].start() if index + 1 < len(starts) else len(text)
        result = re.findall(r"\.\.\. (ok|skipped '[^'\n]*')$", text[start.start():stop], re.M)
        assert len(result) == 1 and start[1] not in outcomes, "Incomplete or duplicate test result"
        outcomes[start[1]] = result[0]
    assert set(outcomes) == defined and len(defined) == count, "Current test inventory differs"
    skipped = {name: value for name, value in outcomes.items() if value != "ok"}
    assert skipped == {"test_storage.NativeLinuxAclTests.test_extended_acl_is_not_lost_on_replace":
                       "skipped 'requires native Linux POSIX ACLs'"}, "Unexpected excluded coverage"
    assert re.search(rf"\nRan {count} tests in {re.escape(seconds)}s\n\nOK \(skipped=1\)\n$", text)
    return {"tests": count, "seconds": seconds, "result": "OK", "skipped": skipped,
            "module_counts": dict(sorted(Counter(name.split(".")[0] for name in defined).items())),
            "sha256": digest(data), "new_run": False}


def boundary_evidence():
    path = B08_WORKSPACE / "execution-verification-r01.json"
    data = unchanged(path, B08_PRESERVED, SNAPSHOT)
    assert digest(data) == "1fc42a8c5a1430bb9c27ef4541878ad005309d9c4f91b37e0385df1ab5f26fa7"
    result = json.loads(data)
    assert (result["snapshot"], result["candidate_tree"], result["round"]) == (B08_REVIEWED, CANDIDATE, "B08-execution-r01")
    assert result["inputs"]["candidate"] == {"files": 115, "tree": CANDIDATE}
    check = result["boundaries"]
    assert check["candidate_unchanged"] and len(check["cases"]) == 44
    assert (check["malformed_forms_rejected"], check["canonical_misplaced_rejected"], check["valid_controls"]) == (24, 12, 8)
    combinations = {(row["case"], row["layout"], row["newline"]) for row in check["cases"]}
    names = {"bare_objective", "suffix_objective", "bare_group", "suffix_group", "bare_tool", "suffix_tool",
             "canonical_objective", "canonical_group", "canonical_tool", "ordinary_heading", "fenced_headings"}
    assert combinations == {(name, layout, newline) for name in names for layout in ("flat", "grouped") for newline in ("LF", "CRLF")}
    for row in check["cases"]:
        valid = row["case"] in {"ordinary_heading", "fenced_headings"}
        assert row["kind"] == ("plan" if row["case"] in {"bare_tool", "suffix_tool", "canonical_tool", "fenced_headings"} else "brief")
        for interface in ("api", "cli"):
            receipt = row[interface]
            assert receipt["exit"] == (0 if valid else 1)
            if valid:
                assert receipt["status"] == "updated" and receipt["literal_notes_retrieved"] and receipt["all_read_files_modes_unchanged"]
            else:
                assert receipt["code"] == "invalid_structure" and receipt["write_state"] == "not_written" and receipt["all_files_modes_unchanged"]
        seeded = row["seeded"]
        assert seeded["direct_parse_coverage_expected"] and seeded["api_cli_agree"] and seeded["all_files_modes_unchanged"]
        assert (seeded["status"], seeded["exit"]) == (("checked", 0) if valid else ("invalid", 1))
    contexts = check["complete_context_controls"]
    assert len(contexts) == 4 and {(row["layout"], row["newline"]) for row in contexts} == {
        (layout, newline) for layout in ("flat", "grouped") for newline in ("LF", "CRLF")}
    assert all(row["complete_original_bytes"] and row["api_cli_agree"] and row["all_files_modes_unchanged"] for row in contexts)
    method = unchanged(B08_WORKSPACE / "verify_execution_r01.py", B08_PRESERVED, SNAPSHOT)
    assert digest(method) == "a02d253d2c3486dba94741ca67a231a3dca4f49e8947e67865058a8ebeaee846"
    return {"cases": 44, "complete_context_controls": 4, "all_cases_reconciled": True,
            "sha256": digest(data), "method_sha256": digest(method), "new_run": False}


def main():
    assert git("rev-parse", "HEAD").decode().strip() == SNAPSHOT
    candidate = paths(SNAPSHOT, SOURCE)
    assert len(candidate) == 115
    live = {path.relative_to(ROOT) for path in (ROOT / SOURCE).rglob("*")
            if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".pyc"}
    assert live == candidate, "Live canonical inventory differs"
    for revision in (SNAPSHOT, B08_REVIEWED, B08_PRESERVED):
        assert git("rev-parse", f"{revision}:{SOURCE}").decode().strip() == CANDIDATE
    changed = {Path(name.decode()) for name in git("diff", "--name-only", "-z", PRIOR_B06, SNAPSHOT, "--", SOURCE).split(b"\0") if name}
    assert changed == {SOURCE / "scripts/common/documents.py", SOURCE / "tests/test_document_cli.py", SOURCE / "tests/test_preflight.py"}
    governing = paths(GOVERNING, INSTALLED)
    assert len(governing) == 99 and governing == paths(SNAPSHOT, INSTALLED)
    assert {path.relative_to(ROOT) for path in (ROOT / INSTALLED).rglob("*")
            if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".pyc"} == governing
    for path in governing:
        unchanged(path, GOVERNING, SNAPSHOT)
    source_manifest = manifest(EVIDENCE / "source-inputs.sha256", candidate, "fb58bf7ded09836a37cecc3f43ba781cf5e17ea0b8c7ba2f48ed48ce469da523")
    repository_manifest = manifest(EVIDENCE / "repository-inputs.sha256", previous.REPOSITORY_INPUTS,
                                   "97ade80af92a726f92fcdcee780db4b473984160017963600c6983ed871220bd")
    for path in previous.REPOSITORY_INPUTS:
        unchanged(path, PRIOR_B06, previous.B07_PRESERVED, B08_REVIEWED, B08_PRESERVED, SNAPSHOT)

    histories = {}
    for kind, filename, count in (("human", "human-decisions.md", 29), ("agentic", "agentic-decisions.md", 20),
                                  ("ledger", "task-ledger.md", 149), ("risk", "risk-tripwires.md", 3)):
        submitted_doc, submitted, _ = records.parse(blob(SNAPSHOT, TASK / filename), kind)
        live_doc, current, _ = records.parse((ROOT / TASK / filename).read_bytes(), kind)
        prior_doc, prior, _ = records.parse(blob(PRIOR_B06, TASK / filename), kind)
        assert len(submitted) == count
        for identity, item in submitted.items():
            assert submitted_doc.record(item.heading) == live_doc.record(current[identity].heading), identity
        for identity, item in prior.items():
            assert prior_doc.record(item.heading) == submitted_doc.record(submitted[identity].heading), identity
        later = sorted(set(current) - set(submitted))
        assert later == (["LE150"] if kind == "ledger" else [])
        if kind == "ledger":
            start = submitted_doc.section("Events", 2).start
            current_start = live_doc.section("Events", 2).start
            assert live_doc.data[current_start:].startswith(submitted_doc.data[start:])
        histories[kind] = {"records": count, "exact_prior_submitted_live_prefixes": True, "later": later}

    frozen = paths(SNAPSHOT, TASK) - {TASK / "task-ledger.md", WORKSPACE / "review-ledger.md"}
    assert not any("private-evidence" in path.relative_to(TASK).parts for path in frozen)
    for path in frozen:
        unchanged(path, SNAPSHOT)
    for name in ("01-task/task-brief.md", "01-task/task-plan.md", "01-task/request.md", "human-decisions.md", "risk-tripwires.md"):
        unchanged(TASK / name, PRIOR_B06, SNAPSHOT)
    paired = {}
    for kind in ("brief", "plan"):
        data = blob(SNAPSHOT, TASK / f"01-task/task-{kind}.md")
        coverage = documents.coverage(ROOT / TASK, kind, data)
        assert not coverage["missing_required_content"] and not coverage["missing_local_dependencies"] and not coverage["counterpart"]["gaps"]
        actual, accepted = documents.parse(data, kind), documents.parse(blob(C05, TASK / f"01-task/task-{kind}.md"), kind)
        assert list(actual[2]) == ["O01", "O02", "O03", "O04"]
        for index in (2, 3):
            for identity, heading in accepted[index].items():
                assert accepted[0].record(heading) == actual[0].record(actual[index][identity])
        paired[kind] = {"dependencies": {key: sorted(value) for key, value in documents.local_dependencies(actual[0], actual[2]).items()},
                        "tools": list(actual[3])}
    execution = Markdown(blob(SNAPSHOT, TASK / "03-execution/execution-plan.md"))
    current = execution.section("Current Batch", 2)
    headings = [h for h in execution.headings if current.body_start <= h.start < current.stop]
    assert [h.title for h in headings] == ["B06 | Consolidated Complete-Skill Audit and Candidate Preservation", "E18 | Establish Complete Audited Candidate Readiness"]
    fields, _ = metadata(execution.content(headings[1]))
    assert all(fields.get(name) for name in ("Status", "Inputs", "Action", "Correction", "Completion", "Evidence", "Mapping"))
    assert fields["Status"].startswith("Restored, awaiting renewed Planning r03")
    assert "95327e9159ae138e1fb5a9d3fc5a4328c4bdcaa3" in fields["Action"]
    assert "complete independent audit scope" in fields["Correction"]

    retained = {}
    for batch, checkpoint in CHECKPOINTS.items():
        git("merge-base", "--is-ancestor", checkpoint, SNAPSHOT)
        primary = paths(checkpoint, TASK / f"05-results/evidence/{batch}")
        primary.add(TASK / f"04-reviews/02-execution/batches/{batch}-execution-r01.md")
        for path in primary:
            unchanged(path, checkpoint, SNAPSHOT)
        retained[batch] = {"checkpoint": checkpoint, "primary_files_exact": len(primary)}
    prior_originals = {}
    for name, identity in {"B06-planning-r01.md": "abfc289f83da4d41e64c0a1230df2287c4b1c73fd65824c4aa8099dc2e270530",
                           "B06-execution-r01.md": "4360fb6ece3823ec7da3c06d05b30ae8bd58cebb2de8fdaf92aefbb2d8b25004",
                           "B06-planning-r02.md": "d1dfc07dc32ad3fc8e266a57182993193edf415752201399f2ac7d63038f4972",
                           "B06-execution-r02.md": "41eb150ae4daa492831e8c36f545186352f25d153baf960925686353cf474a64"}.items():
        assert digest(unchanged(TASK / "04-reviews/02-execution/batches" / name, SNAPSHOT)) == identity
        prior_originals[name] = identity
    for name in ("verify_execution_r01.py", "verify_planning_r01.py", "verification-r01.json", "execution-verification-r01.json", "affected-regression-execution-r01.txt", "review-ledger.md"):
        unchanged(B08_WORKSPACE / name, B08_PRESERVED, SNAPSHOT)

    operational = {path.relative_to(SOURCE) for path in candidate if path.suffix == ".md" and not path.is_relative_to(SOURCE / "references/examples")}
    baseline = {path.relative_to(SOURCE) for path in paths(GOVERNING, SOURCE) if path.suffix == ".md" and not path.is_relative_to(SOURCE / "references/examples")}
    assert operational == baseline and len(operational) == 38
    sizes = (sum(len(blob(GOVERNING, SOURCE / path)) for path in baseline),
             sum(len(blob(SNAPSHOT, SOURCE / path)) for path in operational), len(blob(SNAPSHOT, SOURCE / "SKILL.md")))
    assert sizes == (274269, 273031, 8976)
    for path in operational:
        assert blob(previous.B07_PRESERVED, SOURCE / path) == blob(SNAPSHOT, SOURCE / path)
    for name in ("package.json", "package-lock.json", "pyproject.toml", ".prettierignore"):
        unchanged(Path(name), PRIOR_B06, SNAPSHOT)
    companion = TASK / "private-evidence/reviewer-workspaces/batch-B06"
    assert (ROOT / companion).is_dir() and not (ROOT / companion).is_symlink()
    git("check-ignore", "-q", "--no-index", companion / "fictional-planning-r03.tmp")
    assert not git("ls-files", "--", TASK / "private-evidence")
    assert not git("diff", "--cached", "--name-only", "--", TASK / "private-evidence")
    modules = sorted(path.stem for path in candidate if path.parent == SOURCE / "tests" and path.name.startswith("test_") and path.suffix == ".py")
    assert len(modules) == 15
    full = regression(EVIDENCE / "regression.txt", modules, 229, "52.934", "b9dcee8af0ece369bf2fab9536718dd9a9220cd11435d70d87a8e8917302afb0")
    affected = regression(B08_WORKSPACE / "affected-regression-execution-r01.txt",
                          ("test_document_cli", "test_document_groups", "test_preflight", "test_record_surface", "test_skill_integration", "test_storage"),
                          111, "77.115", "30e15f442cdc9d5a09bbf5964f9f37b801af8eed7904a9f8ee9f1280a4400c4e")
    print(json.dumps({"round": "B06-planning-r03", "snapshot": SNAPSHOT, "candidate_tree": CANDIDATE,
                      "governing_files_exact": 99, "frozen_task_files_exact": len(frozen),
                      "source_manifest": source_manifest, "repository_manifest": repository_manifest,
                      "changed_candidate_paths": sorted(path.relative_to(SOURCE).as_posix() for path in changed),
                      "histories": histories, "paired_definition": paired, "current": {"batch": "B06", "steps": ["E18"], "status": fields["Status"]},
                      "retained_primary_evidence": retained, "prior_originals": prior_originals,
                      "B08_original_sha256": digest(blob(SNAPSHOT, TASK / "04-reviews/02-execution/batches/B08-execution-r01.md")),
                      "full_executor_regression": full, "independent_affected_regression": affected, "independent_boundaries": boundary_evidence(),
                      "source_criteria": {"paths": 38, "baseline_bytes": sizes[0], "candidate_bytes": sizes[1], "entrypoint_bytes": sizes[2]},
                      "runtime": {"python": sys.version.split()[0], "node": subprocess.run(["node", "--version"], check=True, capture_output=True, text=True).stdout.strip(),
                                  "prettier": json.loads((ROOT / "node_modules/prettier/package.json").read_text())["version"]},
                      "limits": "Read-only exact-input and retained-result applicability; not new tests, complete semantic audit, remote certification, Git mutation or any gate decision."},
                     indent=2, sort_keys=True))


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    main()
