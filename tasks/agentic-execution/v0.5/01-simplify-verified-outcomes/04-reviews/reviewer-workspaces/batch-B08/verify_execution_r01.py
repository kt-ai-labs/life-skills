"""B08 current-source identity, production boundaries and affected regression.

Run from the repository root with the existing Python interpreter and -B.
Only assigned synthetic temporary storage and new owned evidence are written.
The retained full regression is checked, not rerun or relabelled as independent.
"""

import argparse
import ast
from collections import Counter
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

import verify_planning_r01 as planning


ROOT = planning.ROOT
TASK = planning.TASK
SOURCE = planning.SOURCE
INSTALLED = planning.INSTALLED
WORKSPACE = planning.WORKSPACE
PRIVATE = planning.PRIVATE
GOVERNING = planning.GOVERNING
C05 = planning.C05
SNAPSHOT = "5da2b6179b93ad23638beaf5ed6a1b57be48e7ed"
CANDIDATE = "95327e9159ae138e1fb5a9d3fc5a4328c4bdcaa3"
ROUND = "B08-execution-r01"
MODULES = ("test_document_cli", "test_document_groups", "test_preflight",
           "test_record_surface", "test_skill_integration", "test_storage")
digest = planning.digest
git = planning.git
blob = planning.blob
tree = planning.tree


def definitions(modules):
    identities = set()
    for module in modules:
        parsed = ast.parse((ROOT / SOURCE / "tests" / (module + ".py")).read_bytes())
        for node in parsed.body:
            if isinstance(node, ast.ClassDef):
                for method in node.body:
                    if isinstance(method, (ast.FunctionDef, ast.AsyncFunctionDef)) and method.name.startswith("test_"):
                        identities.add(f"{module}.{node.name}.{method.name}")
    return identities


def regression(data, modules, expected_count=None, expected_seconds=None):
    text = data.decode("utf-8")
    starts = list(re.finditer(r"^test_\w+ \((test_\w+\.\w+\.test_\w+)\)", text, re.M))
    outcomes = {}
    for index, start in enumerate(starts):
        stop = starts[index + 1].start() if index + 1 < len(starts) else len(text)
        matches = re.findall(r"\.\.\. (ok|skipped '[^'\n]*')$", text[start.start():stop], re.M)
        assert len(matches) == 1 and start[1] not in outcomes, "Incomplete or duplicate regression outcome"
        outcomes[start[1]] = matches[0]
    assert set(outcomes) == definitions(modules), "Regression inventory differs from current definitions"
    skipped = {identity: value for identity, value in outcomes.items() if value != "ok"}
    assert skipped == {"test_storage.NativeLinuxAclTests.test_extended_acl_is_not_lost_on_replace":
                       "skipped 'requires native Linux POSIX ACLs'"}, "Unexpected skipped coverage"
    ending = re.search(r"\nRan ([0-9]+) tests in ([0-9.]+)s\n\nOK \(skipped=1\)\n$", text)
    assert ending and int(ending[1]) == len(outcomes), "Missing successful complete regression summary"
    if expected_count is not None:
        assert len(outcomes) == expected_count, "Unexpected retained test count"
    if expected_seconds is not None:
        assert ending[2] == expected_seconds, "Unexpected retained duration"
    return {"tests": len(outcomes), "seconds": ending[2], "result": "OK", "skipped": skipped,
            "module_counts": dict(sorted(Counter(name.split(".")[0] for name in outcomes).items())),
            "sha256": digest(data), "current_inventory_exact": True}


def manifest(path, expected):
    data = (ROOT / path).read_bytes()
    assert data == blob(SNAPSHOT, path), "Submitted manifest changed"
    entries = {}
    for line in data.decode("utf-8").splitlines():
        identity, name = line.split(maxsplit=1)
        relative = Path(name)
        assert re.fullmatch(r"[0-9a-f]{64}", identity), "Invalid checksum"
        assert not relative.is_absolute() and ".." not in relative.parts, "Nonportable manifest target"
        assert relative not in entries, "Duplicate manifest target"
        assert digest((ROOT / relative).read_bytes()) == digest(blob(SNAPSHOT, relative)) == identity, relative.as_posix()
        entries[relative] = identity
    assert set(entries) == expected, "Incomplete manifest scope"
    return {"files": len(entries), "sha256": digest(data), "submitted_live_exact": True}


def identities():
    assert git("rev-parse", "HEAD").decode().strip() == SNAPSHOT, "Unexpected current commit"
    planning.exclusion()
    governing = planning.package(GOVERNING, INSTALLED)
    candidate = planning.package(SNAPSHOT, SOURCE)
    assert governing["files"] == 99 and candidate == {"files": 115, "tree": CANDIDATE}
    before, after = tree(planning.SNAPSHOT, SOURCE), tree(SNAPSHOT, SOURCE)
    assert before.keys() == after.keys(), "Canonical inventory changed"
    changed = {path for path in after if before[path] != after[path]}
    assert changed == {Path("scripts/common/documents.py"), Path("tests/test_document_cli.py"),
                       Path("tests/test_preflight.py")}, "Correction exceeds accepted source scope"

    sys.path.insert(0, str(ROOT / INSTALLED / "scripts"))
    from common import documents, records
    from common.markdown import Markdown, metadata

    histories = {}
    for kind, name, count in (("human", "human-decisions.md", 29), ("agentic", "agentic-decisions.md", 20),
                              ("ledger", "task-ledger.md", 146), ("risk", "risk-tripwires.md", 3)):
        submitted_doc, submitted, _ = records.parse(blob(SNAPSHOT, TASK / name), kind)
        live_doc, live, _ = records.parse((ROOT / TASK / name).read_bytes(), kind)
        assert len(submitted) == count, "Unexpected submitted history length"
        for identity, item in submitted.items():
            assert submitted_doc.record(item.heading) == live_doc.record(live[identity].heading), "Submitted history changed"
        extra = sorted(set(live) - set(submitted))
        assert extra == (["LE147"] if kind == "ledger" else []), "Unexpected later history"
        if kind != "ledger":
            assert blob(planning.SNAPSHOT, TASK / name) == blob(SNAPSHOT, TASK / name), "Governing decisions changed"
        histories[kind] = {"records": count, "exact_prefix": True, "later_records": extra}

    frozen = 0
    for relative in tree(SNAPSHOT, TASK):
        assert "private-evidence" not in relative.parts, "Ignored storage is in submitted tree"
        if relative in (Path("task-ledger.md"), Path("04-reviews/reviewer-workspaces/batch-B08/review-ledger.md")):
            continue
        assert blob(SNAPSHOT, TASK / relative) == (ROOT / TASK / relative).read_bytes(), relative.as_posix()
        frozen += 1
    for batch, checkpoint in planning.CHECKPOINTS.items():
        git("merge-base", "--is-ancestor", checkpoint, SNAPSHOT)
        original = TASK / f"04-reviews/02-execution/batches/{batch}-execution-r01.md"
        assert blob(checkpoint, original) == blob(SNAPSHOT, original), "Prior original changed"
        for relative in tree(checkpoint, TASK / f"05-results/evidence/{batch}"):
            path = TASK / f"05-results/evidence/{batch}" / relative
            assert blob(checkpoint, path) == blob(SNAPSHOT, path), "Prior evidence changed"
    original = TASK / "04-reviews/02-execution/batches/B08-planning-r01.md"
    assert digest(blob(SNAPSHOT, original)) == "026af50b31572c2812ab417f42bb33203d55f101c4d69bb49044d40a4175d383"
    assert digest((ROOT / WORKSPACE / "verify_planning_r01.py").read_bytes()) == "2748e70ffb219ac67cfbe4c5b19da9270a9e8d37a98c7dd10eb1b159f39055a4"
    assert digest((ROOT / WORKSPACE / "verification-r01.json").read_bytes()) == "aa0c43f9ea156789caaf489b8740ced3671c9b7300f7e0c4f32ad1ba95db445b"

    for kind in ("brief", "plan"):
        path = TASK / f"01-task/task-{kind}.md"
        assert blob(planning.SNAPSHOT, path) == blob(SNAPSHOT, path), "Effective definition changed"
        accepted = documents.parse(blob(C05, path), kind)
        actual = documents.parse(blob(SNAPSHOT, path), kind)
        assert list(actual[2]) == ["O01", "O02", "O03", "O04"]
        for index in (2, 3):
            for identity, heading in accepted[index].items():
                assert accepted[0].record(heading) == actual[0].record(actual[index][identity])
        assert documents.local_dependencies(actual[0], actual[2]) == {
            "O01": set(), "O02": {"O01"}, "O03": {"O01", "O02"}, "O04": {"O01", "O02", "O03"}}

    execution = Markdown(blob(SNAPSHOT, TASK / "03-execution/execution-plan.md"))
    current = execution.section("Current Batch", 2)
    selected = [h for h in execution.headings if current.body_start <= h.start < current.stop]
    assert [h.title.split(" | ")[0] for h in selected] == ["B08", "E21", "E22"]
    for heading in selected:
        fields, _ = metadata(execution.content(heading))
        assert fields["Status"].startswith("[Whole Planning accepted]" if heading.level == 3 else "Performed" if "E21" in heading.title else "Verification performed")
        if heading.level == 4:
            assert all(fields.get(name) for name in ("Inputs", "Action", "Completion", "Evidence", "Mapping"))

    evidence = TASK / "05-results/evidence/B08"
    canonical = manifest(evidence / "source-inputs.sha256", {SOURCE / path for path in after})
    prior_repository = blob(planning.SNAPSHOT, TASK / "05-results/evidence/B07/repository-inputs.sha256")
    assert prior_repository == (ROOT / evidence / "repository-inputs.sha256").read_bytes()
    repository_paths = {Path(line.split(maxsplit=1)[1]) for line in prior_repository.decode().splitlines()}
    repository = manifest(evidence / "repository-inputs.sha256", repository_paths)
    assert canonical["files"] == 115 and repository["files"] == 10
    log_path = evidence / "regression.txt"
    log = (ROOT / log_path).read_bytes()
    assert log == blob(SNAPSHOT, log_path), "Submitted regression changed"
    modules = sorted(path.stem for path in (ROOT / SOURCE / "tests").glob("test_*.py"))
    assert len(modules) == 15
    full = regression(log, modules, 229, "52.934")
    full["attribution"] = "Actual retained Executor full run; independently checked, not rerun"
    assert canonical["sha256"] == "fb58bf7ded09836a37cecc3f43ba781cf5e17ea0b8c7ba2f48ed48ce469da523"
    assert repository["sha256"] == "97ade80af92a726f92fcdcee780db4b473984160017963600c6983ed871220bd"
    assert full["sha256"] == "b9dcee8af0ece369bf2fab9536718dd9a9220cd11435d70d87a8e8917302afb0"
    operational = {path for path in tree(GOVERNING, SOURCE) if path.suffix == ".md"
                   and path.parts[:2] != ("references", "examples")}
    assert operational == {path for path in after if path.suffix == ".md" and path.parts[:2] != ("references", "examples")}
    baseline_bytes = sum(len(blob(GOVERNING, SOURCE / path)) for path in operational)
    current_bytes = sum(len((ROOT / SOURCE / path).read_bytes()) for path in operational)
    entrypoint = len((ROOT / SOURCE / "SKILL.md").read_bytes())
    assert (len(operational), baseline_bytes, current_bytes, entrypoint) == (38, 274269, 273031, 8976)
    git("diff", "--check", planning.SNAPSHOT, SNAPSHOT, "--", SOURCE.as_posix(), TASK.as_posix())
    return {"governing": governing, "candidate": candidate, "changed_canonical_paths": sorted(path.as_posix() for path in changed),
            "histories": histories, "frozen_task_files": frozen, "preserved_checkpoints": planning.CHECKPOINTS,
            "canonical_manifest": canonical, "repository_manifest": repository, "full_regression": full,
            "current": ["B08", "E21", "E22"], "prior_planning_retained_exact": True,
            "source_criteria": {"paths": 38, "baseline_bytes": baseline_bytes, "candidate_bytes": current_bytes,
                                "entrypoint_bytes": entrypoint}}


def environment(directory):
    return dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONPYCACHEPREFIX=str(directory / "unused-bytecode"),
                PYTHONPATH=os.pathsep.join(str(ROOT / SOURCE / name) for name in ("tests", "scripts")),
                NODE_DISABLE_COMPILE_CACHE="1", TMPDIR=str(directory))


def boundaries():
    planning.exclusion()
    before_source = planning.package(SNAPSHOT, SOURCE)
    sys.path.insert(0, str(ROOT / SOURCE / "scripts"))
    sys.path.insert(0, str(ROOT / SOURCE / "tests"))
    from common import context, documents, preflight, records, storage
    from test_document_cli import BRIEF, PLAN
    from test_profiles import DEFAULTS

    rows, retrieval = [], []
    with tempfile.TemporaryDirectory(dir=ROOT / PRIVATE, prefix="execution-boundaries-r01-") as temporary:
        directory = Path(temporary)
        env = environment(directory)

        def command(root, script, arguments=(), content=""):
            process = subprocess.run([sys.executable, "-B", str(ROOT / SOURCE / "scripts" / script),
                                      str(root), *arguments], input=content.encode(), capture_output=True,
                                     cwd=ROOT, env=env, timeout=20)
            assert not process.stderr, "Unexpected production CLI stderr"
            return process.returncode, json.loads(process.stdout)

        def files(root):
            return {path: (path.read_bytes(), path.stat().st_mode & 0o777) for path in root.rglob("*") if path.is_file()}

        def restore(saved):
            for path, (data, _) in saved.items():
                path.write_bytes(data)

        cases = (("bare_objective", "brief", "### O02", False),
                 ("suffix_objective", "brief", "### O02suffix", False),
                 ("bare_group", "brief", "### G01", False), ("suffix_group", "brief", "### G01suffix", False),
                 ("bare_tool", "plan", "### TS001", False), ("suffix_tool", "plan", "### TS001suffix", False),
                 ("canonical_objective", "brief", "### O02 | Second", False),
                 ("canonical_group", "brief", "### G01 | Related", False),
                 ("canonical_tool", "plan", "### TS001 | Tool", False),
                 ("ordinary_heading", "brief", "### Notes for O02", True),
                 ("fenced_headings", "plan", "```markdown\n### O02\n### G01suffix\n### TS001\n```", True))
        for layout in ("flat", "grouped"):
            for newline in (b"\n", b"\r\n"):
                root = directory / (layout + ("-lf" if newline == b"\n" else "-crlf"))
                root.mkdir()
                for kind in ("brief", "plan"):
                    documents.initialize(root, kind, "fictional", "Fictional", checkpointing="git")
                for kind, name, text in (("brief", "framing", "Fictional problem.\n"),
                                         ("brief", "Intended Outcome", "Fictional result.\n"),
                                         ("plan", "Overall strategy", "Verify a fictional result.\n"),
                                         ("plan", "Reviewer Profiles", DEFAULTS),
                                         *((kind, "References", "### Authoritative\n\nSynthetic source.\n\n### Context\n\nSynthetic context.\n")
                                           for kind in ("brief", "plan"))):
                    unit = documents.section(root, kind, "read", [name])["record"]
                    documents.section(root, kind, "set", [name], text, unit["version"])
                documents.objective(root, "brief", "add", title="Result", content=BRIEF)
                documents.objective(root, "plan", "add", "O01", content=PLAN)
                if layout == "grouped":
                    for kind, items in (("brief", [{"title": "Related", "objectives": ["O01"]}]),
                                        ("plan", [{"id": "G01", "objectives": ["O01"]}])):
                        unit = documents.group(root, kind, "read")["record"]
                        documents.group(root, kind, "regroup", content=json.dumps(items), expected_version=unit["version"])
                (root / "01-task/request.md").write_bytes(b"# Request\n")
                records.initialize(root, "human")
                records.initialize(root, "agentic")
                records.initialize(root, "ledger", "- **Phase:** Definition\n- **Focus:** Fictional\n- **Next:** Review\n")
                for path in root.rglob("*"):
                    if path.is_file():
                        path.write_bytes(path.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", newline))
                baseline = files(root)
                assert preflight.check(root)["exit_code"] == 0
                actual_context = context.context(root)
                code, public_context = command(root, "task/context.py")
                assert code == 0 and actual_context == public_context and actual_context["coverage"] == "complete"
                for kind in ("brief", "plan"):
                    assert actual_context["items"][kind]["markdown"].encode() == baseline[root / f"01-task/task-{kind}.md"][0]
                assert files(root) == baseline
                retrieval.append({"layout": layout, "newline": "LF" if newline == b"\n" else "CRLF",
                                  "complete_original_bytes": True, "api_cli_agree": True, "all_files_modes_unchanged": True})

                for name, kind, heading, valid in cases:
                    content = heading + "\n\nFictional detail.\n"
                    row = {"case": name, "kind": kind, "layout": layout, "newline": "LF" if newline == b"\n" else "CRLF"}
                    for interface in ("api", "cli"):
                        restore(baseline)
                        if interface == "api":
                            try:
                                receipt = documents.section(root, kind, "set", ["Notes"], content)
                                code = 0
                            except storage.RecordError as error:
                                code, receipt = 1, {"error": {"code": error.code, "write_state": error.write_state}}
                        else:
                            code, receipt = command(root, f"{kind}/section.py", ("set", "Notes"), content)
                        if not valid:
                            assert code == 1 and receipt["error"]["code"] == "invalid_structure"
                            assert receipt["error"]["write_state"] == "not_written" and files(root) == baseline
                            row[interface] = {"exit": 1, "code": "invalid_structure", "write_state": "not_written",
                                              "all_files_modes_unchanged": True}
                        else:
                            assert code == 0 and receipt["status"] == "updated"
                            saved = files(root)
                            parsed = documents.parse((root / f"01-task/task-{kind}.md").read_bytes(), kind)
                            assert parsed[0].newline == newline and list(parsed[2]) == ["O01"]
                            original = documents.section(root, kind, "read", ["Notes"])["record"]["markdown"]
                            read_code, public = command(root, f"{kind}/section.py", ("read", "Notes"))
                            assert read_code == 0, "Valid Notes public read failed"
                            assert public["record"]["markdown"] == original, "Notes API and public CLI disagree"
                            literal_heading = heading.encode().replace(b"\n", newline).decode()
                            assert literal_heading in original, "Notes literal content differs at actual newline encoding"
                            assert files(root) == saved
                            row[interface] = {"exit": 0, "status": "updated", "literal_notes_retrieved": True,
                                              "all_read_files_modes_unchanged": True}

                    # Seed an existing malformed document separately from mutation rejection.
                    restore(baseline)
                    path = root / f"01-task/task-{kind}.md"
                    path.write_bytes(path.read_bytes() + ("\n## Notes\n\n" + content).encode().replace(b"\n", newline))
                    seeded = files(root)
                    for operation in (lambda: documents.parse(path.read_bytes(), kind),
                                      lambda: documents.coverage(root, kind, path.read_bytes())):
                        try:
                            operation()
                        except storage.RecordError as error:
                            assert not valid and error.code == "invalid_structure"
                        else:
                            assert valid, "Malformed identity escaped direct structural validation"
                    actual = preflight.check(root)
                    code, public = command(root, "task/check.py")
                    assert actual == public and code == (0 if valid else 1)
                    assert actual["status"] == ("checked" if valid else "invalid")
                    assert files(root) == seeded, "Structural read changed fixture content or mode"
                    row["seeded"] = {"direct_parse_coverage_expected": True, "api_cli_agree": True,
                                     "status": actual["status"], "exit": code, "all_files_modes_unchanged": True}
                    rows.append(row)
    assert planning.package(SNAPSHOT, SOURCE) == before_source
    planning.exclusion()
    assert len(rows) == 44 and len(retrieval) == 4
    return {"cases": rows, "malformed_forms_rejected": 24, "canonical_misplaced_rejected": 12, "valid_controls": 8,
            "complete_context_controls": retrieval, "candidate_unchanged": True,
            "method": "Current production direct parse/coverage, document API/public CLI and seeded preflight API/public CLI"}


def affected_regression():
    planning.exclusion()
    with tempfile.TemporaryDirectory(dir=ROOT / PRIVATE, prefix="execution-regression-r01-") as temporary:
        directory = Path(temporary)
        process = subprocess.run([sys.executable, "-B", "-m", "unittest", "-v", *MODULES],
                                 cwd=ROOT, env=environment(directory), capture_output=True, timeout=180)
        data = process.stderr + process.stdout
        data = data.replace(str(directory).encode(), b"<assigned-temporary>").replace(str(ROOT).encode(), b"<repository>")
        path = ROOT / WORKSPACE / "affected-regression-execution-r01.txt"
        with path.open("xb") as output:
            output.write(data)
        assert path.read_bytes() == data, "Affected regression evidence read-back mismatch"
        assert process.returncode == 0, "Affected regression failed; retained owned log identifies results"
        result = regression(data, MODULES)
        result.update(exit_code=process.returncode, attribution="Actual independent current-source affected run",
                      artifact=path.name, fixture_storage="Assigned ignored companion; disposable fixture root removed")
    planning.exclusion()
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--boundaries", action="store_true")
    args = parser.parse_args()
    sys.dont_write_bytecode = True
    if args.boundaries:
        print(json.dumps(boundaries(), sort_keys=True))
        return
    result = {"round": ROUND, "snapshot": SNAPSHOT, "candidate_tree": CANDIDATE, "inputs": identities()}
    process = subprocess.run([sys.executable, "-B", str(Path(__file__).resolve()), "--boundaries"],
                             cwd=ROOT, capture_output=True, timeout=120,
                             env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
    if process.returncode != 0 or process.stderr:
        print(process.stderr.decode().replace(str(ROOT), "<repository>"), file=sys.stderr)
        raise AssertionError("Current boundary checker did not complete")
    result["boundaries"] = json.loads(process.stdout)
    result["affected_regression"] = affected_regression()
    assert planning.package(SNAPSHOT, SOURCE) == result["inputs"]["candidate"]
    planning.exclusion()
    result["limits"] = "Current synthetic and affected implementation evidence; not remote, full-audit, agent/evaluation or future preservation acceptance"
    content = (json.dumps(result, indent=2, sort_keys=True) + "\n").encode()
    path = ROOT / WORKSPACE / "execution-verification-r01.json"
    with path.open("xb") as output:
        output.write(content)
    assert path.read_bytes() == content, "Execution evidence read-back mismatch"
    print(json.dumps({"status": "completed", "round": ROUND, "artifact": path.name, "sha256": digest(content),
                      "inputs": result["inputs"], "boundaries": {key: value for key, value in result["boundaries"].items() if key != "cases"},
                      "affected_regression": result["affected_regression"]}, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
