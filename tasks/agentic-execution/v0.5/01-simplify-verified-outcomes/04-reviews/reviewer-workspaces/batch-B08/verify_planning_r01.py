"""B08 Planning identity checks and synthetic existing-defect controls.

Run from the repository root with the existing interpreter and -B. This checks
the submitted baseline, not a correction, future acceptance or agent efficacy.
"""

import argparse
import ast
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[7]
TASK = Path("tasks/agentic-execution/v0.5/01-simplify-verified-outcomes")
SOURCE = Path("plugins/general/agentic-execution/skills/agentic-execution")
INSTALLED = Path(".agents/skills/agentic-execution")
WORKSPACE = TASK / "04-reviews/reviewer-workspaces/batch-B08"
PRIVATE = TASK / "private-evidence/reviewer-workspaces/batch-B08"
SNAPSHOT = "7b83b3ebd7672c33a6fed2a2ffc3938ccddd6ca9"
GOVERNING = "99bc92ff02bd5da78ea4dcb134dd99d0cef0df83"
C05 = "66886eceb0e97aa525d64504e5467b360b63afd7"
CANDIDATE = "afdc6e2f8294cb8aed5a1b94d092320cee24bb0c"
CHECKPOINTS = {
    "B01": "444b5f2153e9603f9696a787b7f50cdd478151e4",
    "B02": "6066ac705f0a87eaa741361beb83653b649fd267",
    "B03": "9a45346d2bb9028b8838031f2f74421d56ff5d5c",
    "B04": "8d120913b7a539007f508be557f88556765ca3ec",
    "B05": "68e7d29ca2080163c87d6170b2b747806b55006e",
    "B07": "73839a11e23428b0eb5fded2758136b14c969e2f",
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def git(*args):
    process = subprocess.run(["git", "--no-optional-locks", *args], cwd=ROOT, capture_output=True)
    assert process.returncode == 0, "Required local read-only Git operation failed"
    return process.stdout


def blob(revision, path):
    return git("show", f"{revision}:{path.as_posix()}")


def tree(revision, prefix):
    result = {}
    for entry in git("ls-tree", "-r", "-z", revision, "--", prefix.as_posix()).split(b"\0"):
        if not entry:
            continue
        header, name = entry.split(b"\t", 1)
        mode, kind, identity = header.decode().split()
        assert mode in ("100644", "100755") and kind == "blob", "Nonregular submitted input"
        result[Path(name.decode()).relative_to(prefix)] = identity
    return result


def package(revision, destination):
    expected = tree(revision, SOURCE)
    directory = ROOT / destination
    actual = {p.relative_to(directory) for p in directory.rglob("*")
              if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc"}
    assert actual == expected.keys(), "Package inventory differs"
    for relative, identity in expected.items():
        path = directory / relative
        assert not path.is_symlink(), "Linked package input"
        data = path.read_bytes()
        assert hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest() == identity, relative.as_posix()
    return {"files": len(expected), "tree": git("rev-parse", f"{revision}:{SOURCE}").decode().strip()}


def exclusion():
    directory = ROOT / PRIVATE
    assert directory.is_dir() and not directory.is_symlink(), "Assigned companion unavailable"
    git("check-ignore", "-q", "--no-index", (PRIVATE / "fictional.tmp").as_posix())
    assert not git("ls-files", "--", PRIVATE.as_posix()), "Assigned companion indexed"
    assert not git("diff", "--cached", "--name-only", "--", PRIVATE.as_posix()), "Assigned companion staged"


def manifest(path, expected=None):
    data = (ROOT / path).read_bytes()
    assert data == blob(SNAPSHOT, path), "Submitted manifest changed"
    entries = {}
    for line in data.decode().splitlines():
        identity, name = line.split(maxsplit=1)
        relative = Path(name)
        assert re.fullmatch(r"[0-9a-f]{64}", identity), "Invalid manifest digest"
        assert not relative.is_absolute() and ".." not in relative.parts, "Nonportable manifest input"
        assert relative not in entries, "Duplicate manifest input"
        assert digest((ROOT / relative).read_bytes()) == digest(blob(SNAPSHOT, relative)) == identity, relative.as_posix()
        entries[relative] = identity
    if expected is not None:
        assert entries.keys() == expected, "Incomplete manifest scope"
    return {"files": len(entries), "sha256": digest(data)}


def regression(path, count, seconds, skip=False):
    data = (ROOT / path).read_bytes()
    assert data == blob(SNAPSHOT, path), "Retained regression changed"
    text = data.decode()
    starts = list(re.finditer(r"^test_\w+ \((test_\w+\.\w+\.test_\w+)\)", text, re.M))
    outcomes = {}
    for index, start in enumerate(starts):
        block = text[start.start():starts[index + 1].start() if index + 1 < len(starts) else len(text)]
        matches = re.findall(r"\.\.\. (ok|skipped '[^'\n]*')$", block, re.M)
        assert len(matches) == 1 and start[1] not in outcomes, "Incomplete or duplicate regression result"
        outcomes[start[1]] = matches[0]
    defined = set()
    modules = list((ROOT / SOURCE / "tests").glob("test_*.py"))
    for module in modules:
        for node in ast.parse(module.read_bytes()).body:
            if isinstance(node, ast.ClassDef):
                for method in node.body:
                    if isinstance(method, (ast.FunctionDef, ast.AsyncFunctionDef)) and method.name.startswith("test_"):
                        defined.add(f"{module.stem}.{node.name}.{method.name}")
    assert set(outcomes) <= defined and len(outcomes) == count
    if count == 226:
        assert set(outcomes) == defined and len(modules) == 15
    excluded = {name: result for name, result in outcomes.items() if result != "ok"}
    assert excluded == ({"test_storage.NativeLinuxAclTests.test_extended_acl_is_not_lost_on_replace":
                         "skipped 'requires native Linux POSIX ACLs'"} if skip else {})
    ending = "OK (skipped=1)" if skip else "OK"
    assert f"Ran {count} tests in {seconds}s\n\n{ending}\n" in text
    return {"tests": count, "seconds": seconds, "skipped": len(excluded), "result": "OK",
            "sha256": digest(data), "attribution": "Retained prior run; not rerun by this checker"}


def identities():
    assert git("rev-parse", "HEAD").decode().strip() == SNAPSHOT
    exclusion()
    governing = package(GOVERNING, INSTALLED)
    candidate = package(SNAPSHOT, SOURCE)
    assert governing["files"] == 99 and candidate == {"files": 115, "tree": CANDIDATE}
    for revision in ("2eecb0e24615305662a555074e47c4a2580f2d48", CHECKPOINTS["B07"],
                     "2f8105df750d85699488523f9a77ac0ae28e77c0", "408a6fe1a1f5049f1ecad319cd96bd29fb46792d"):
        assert git("rev-parse", f"{revision}:{SOURCE}").decode().strip() == CANDIDATE

    sys.dont_write_bytecode = True
    sys.pycache_prefix = str(ROOT / PRIVATE / "unused-governing-bytecode-r01")
    assert not Path(sys.pycache_prefix).exists()
    sys.path.insert(0, str(ROOT / INSTALLED / "scripts"))
    from common import documents, records
    from common.markdown import Markdown, metadata

    histories = {}
    for kind, name, count in (("human", "human-decisions.md", 29), ("agentic", "agentic-decisions.md", 20),
                              ("ledger", "task-ledger.md", 142), ("risk", "risk-tripwires.md", 3)):
        submitted_doc, submitted, _ = records.parse(blob(SNAPSHOT, TASK / name), kind)
        live_doc, live, _ = records.parse((ROOT / TASK / name).read_bytes(), kind)
        assert len(submitted) == count
        for identity, item in submitted.items():
            assert submitted_doc.record(item.heading) == live_doc.record(live[identity].heading), "Submitted prefix changed"
        extra = sorted(set(live) - set(submitted))
        assert extra == (["LE143"] if kind == "ledger" else []), "Unexpected later history"
        histories[kind] = {"records": count, "exact_prefix": True, "later_records": extra}

    submitted_files = tree(SNAPSHOT, TASK)
    frozen = 0
    for relative in submitted_files:
        assert "private-evidence" not in relative.parts, "Excluded material appears in submitted tree"
        if relative == Path("task-ledger.md"):
            continue
        assert blob(SNAPSHOT, TASK / relative) == (ROOT / TASK / relative).read_bytes(), relative.as_posix()
        frozen += 1
    for batch, checkpoint in CHECKPOINTS.items():
        git("merge-base", "--is-ancestor", checkpoint, SNAPSHOT)
        original = TASK / f"04-reviews/02-execution/batches/{batch}-execution-r01.md"
        assert blob(checkpoint, original) == blob(SNAPSHOT, original)
        for relative in tree(checkpoint, TASK / f"05-results/evidence/{batch}"):
            path = TASK / f"05-results/evidence/{batch}" / relative
            assert blob(checkpoint, path) == blob(SNAPSHOT, path)

    for kind in ("brief", "plan"):
        path = TASK / f"01-task/task-{kind}.md"
        before = documents.parse(blob(C05, path), kind)
        after = documents.parse(blob(SNAPSHOT, path), kind)
        assert list(after[2]) == ["O01", "O02", "O03", "O04"]
        for identity, heading in before[2].items():
            assert before[0].record(heading) == after[0].record(after[2][identity])
        for identity, heading in before[3].items():
            assert before[0].record(heading) == after[0].record(after[3][identity])
        coverage = documents.coverage(ROOT / TASK, kind, after[0].data)
        assert not coverage["missing_required_content"] and not coverage["missing_local_dependencies"]
        assert not coverage["counterpart"]["gaps"]
        assert set(coverage) == {"missing_required_content", "missing_local_dependencies", "counterpart",
                                 "authority", "semantic_completeness"}
        assert documents.local_dependencies(after[0], after[2]) == {
            "O01": set(), "O02": {"O01"}, "O03": {"O01", "O02"}, "O04": {"O01", "O02", "O03"}}

    execution = Markdown(blob(SNAPSHOT, TASK / "03-execution/execution-plan.md"))
    current = execution.section("Current Batch", 2)
    active = [h for h in execution.headings if current.body_start <= h.start < current.stop]
    assert [h.title.split(" | ")[0] for h in active] == ["B08", "E21", "E22"]
    for heading in active:
        fields, _ = metadata(execution.content(heading))
        assert fields["Status"].startswith("Proposed" if heading.level == 3 else "Not started")
        if heading.level == 4:
            assert all(fields.get(name) for name in ("Inputs", "Action", "Completion", "Evidence", "Mapping"))

    evidence = TASK / "05-results/evidence/B07"
    source_manifest = manifest(evidence / "source-inputs.sha256", {SOURCE / p for p in tree(SNAPSHOT, SOURCE)})
    repository_manifest = manifest(evidence / "repository-inputs.sha256")
    assert source_manifest["files"] == 115 and repository_manifest["files"] == 10
    full = regression(evidence / "regression.txt", 226, "42.606", True)
    affected = regression(TASK / "04-reviews/reviewer-workspaces/batch-B07/affected-regression-r01.txt", 37, "13.362")
    boundary_path = TASK / "04-reviews/reviewer-workspaces/batch-B07/boundary-results-r01.json"
    boundary_data = (ROOT / boundary_path).read_bytes()
    assert boundary_data == blob(SNAPSHOT, boundary_path)
    boundary = json.loads(boundary_data)
    assert boundary["snapshot"] == "2eecb0e24615305662a555074e47c4a2580f2d48"
    assert boundary["candidate_tree"] == CANDIDATE and boundary["canonical_unchanged"]
    assert len(boundary["read_cases"]) == 110 and len(boundary["set_cases"]) == 10
    assert all(row["api_cli_agree"] and row["all_fixture_bytes_unchanged"] for row in boundary["read_cases"])
    assert {newline: sum(row["newlines"] == newline for row in boundary["read_cases"])
            for newline in ("LF", "CRLF")} == {"LF": 55, "CRLF": 55}
    assert all(row["all_fixture_bytes_unchanged"] for row in boundary["set_cases"])
    rejected = [row for row in boundary["set_cases"] if row.get("api_cli_reject")]
    unchanged = [row for row in boundary["set_cases"] if row.get("api_cli_agree")]
    assert len(rejected) == 8 and len(unchanged) == 2
    assert all(row["cli_exit"] == 1 and row["write_state"] == "not_written" for row in rejected)
    assert all(row["case"] == "valid_no_op" and row["cli_exit"] == 0 and row["status"] == "unchanged"
               for row in unchanged)
    assert boundary["discovery"]["new_report_and_matching_queue_titles"]
    assert boundary["discovery"]["historical_exclusion_explicit"]
    for name, identity in boundary["source_sha256"].items():
        assert digest((ROOT / SOURCE / "scripts" / name).read_bytes()) == identity

    operational = {p for p in tree(GOVERNING, SOURCE) if p.suffix == ".md" and p.parts[:2] != ("references", "examples")}
    current_paths = {p for p in tree(SNAPSHOT, SOURCE) if p.suffix == ".md" and p.parts[:2] != ("references", "examples")}
    assert operational == current_paths
    baseline = sum(len(blob(GOVERNING, SOURCE / p)) for p in operational)
    current_bytes = sum(len((ROOT / SOURCE / p).read_bytes()) for p in operational)
    entrypoint = len((ROOT / SOURCE / "SKILL.md").read_bytes())
    assert (len(operational), baseline, current_bytes, entrypoint) == (38, 274269, 273031, 8976)
    return {"governing": governing, "candidate": candidate, "histories": histories,
            "frozen_task_files": frozen, "preserved_checkpoints": CHECKPOINTS,
            "canonical_manifest": source_manifest, "repository_manifest": repository_manifest,
            "prior_full_regression": full, "prior_affected_regression": affected,
            "prior_boundaries": {"reads": 110, "updates": 10, "sha256": digest(boundary_data),
                                 "all_agreement_and_preservation_flags": True,
                                 "rejected_no_write_controls": 8, "valid_no_op_controls": 2},
            "source_criteria": {"paths": 38, "baseline_bytes": baseline, "candidate_bytes": current_bytes,
                                "entrypoint_bytes": entrypoint}, "current": ["B08", "E21", "E22"]}


def boundaries():
    exclusion()
    before_source = package(SNAPSHOT, SOURCE)
    results = []
    with tempfile.TemporaryDirectory(dir=ROOT / PRIVATE, prefix="planning-boundaries-r01-") as directory:
        sys.dont_write_bytecode = True
        sys.pycache_prefix = str(Path(directory) / "fresh-bytecode")
        environment = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONPYCACHEPREFIX=sys.pycache_prefix,
                           NODE_DISABLE_COMPILE_CACHE="1", TMPDIR=directory)
        sys.path.insert(0, str(ROOT / SOURCE / "scripts"))
        sys.path.insert(0, str(ROOT / SOURCE / "tests"))
        from common import documents, preflight, records, storage
        from test_document_cli import BRIEF, PLAN
        from test_profiles import DEFAULTS

        def command(root, script, arguments=(), content=""):
            process = subprocess.run([sys.executable, "-B", str(ROOT / SOURCE / "scripts" / script),
                                      str(root), *arguments], input=content.encode(), capture_output=True,
                                     cwd=ROOT, env=environment, timeout=20)
            assert not process.stderr, "Unexpected fixture CLI error"
            return process.returncode, json.loads(process.stdout)

        for layout in ("flat", "grouped"):
            for newline in (b"\n", b"\r\n"):
                root = Path(directory) / (layout + ("-lf" if newline == b"\n" else "-crlf"))
                root.mkdir()
                for kind in ("brief", "plan"):
                    documents.initialize(root, kind, "fictional", "Fictional", checkpointing="git")
                for kind, name, text in (("brief", "framing", "Fictional problem.\n"),
                                         ("brief", "Intended Outcome", "Fictional result.\n"),
                                         ("plan", "Overall strategy", "Verify a fictional result.\n"),
                                         ("plan", "Reviewer Profiles", DEFAULTS),
                                         *( (kind, "References", "### Authoritative\n\nSynthetic source.\n\n### Context\n\nSynthetic context.\n")
                                            for kind in ("brief", "plan") )):
                    unit = documents.section(root, kind, "read", [name])["record"]
                    documents.section(root, kind, "set", [name], text, unit["version"])
                documents.objective(root, "brief", "add", title="Result", content=BRIEF)
                documents.objective(root, "plan", "add", "O01", content=PLAN)
                if layout == "grouped":
                    for kind, items in (("brief", [{"title": "Results", "objectives": ["O01"]}]),
                                        ("plan", [{"id": "G01", "objectives": ["O01"]}])):
                        token = documents.group(root, kind, "read")["record"]["version"]
                        documents.group(root, kind, "regroup", content=json.dumps(items), expected_version=token)
                (root / "01-task/request.md").write_bytes(b"# Request\n")
                records.initialize(root, "human")
                records.initialize(root, "agentic")
                records.initialize(root, "ledger", "- **Phase:** Definition\n- **Focus:** Fictional\n- **Next:** Review\n")
                for path in root.rglob("*"):
                    if path.is_file():
                        path.write_bytes(path.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", newline))
                assert preflight.check(root)["exit_code"] == 0
                baseline = {p: p.read_bytes() for p in root.rglob("*") if p.is_file()}
                cases = (("bare_objective", "brief", "### O02\n\n" + BRIEF, "defect"),
                         ("suffix_objective", "brief", "### O02suffix\n\n" + BRIEF, "defect"),
                         ("bare_group", "brief", "### G01\n\nFictional.\n", "defect"),
                         ("suffix_group", "brief", "### G01suffix\n\nFictional.\n", "defect"),
                         ("bare_tool", "plan", "### TS001\n\nFictional.\n", "defect"),
                         ("suffix_tool", "plan", "### TS001suffix\n\nFictional.\n", "defect"),
                         ("canonical_objective", "brief", "### O02 | Second\n\n" + BRIEF, "rejected"),
                         ("canonical_group", "brief", "### G01 | Group\n\nFictional.\n", "rejected"),
                         ("canonical_tool", "plan", "### TS001 | Tool\n\nFictional.\n", "rejected"),
                         ("ordinary_heading", "brief", "### Notes for O02\n\nFictional.\n", "valid"),
                         ("fenced_headings", "brief", "```markdown\n### O02\n### G01suffix\n### TS001\n```\n", "valid"))
                for name, kind, text, expected in cases:
                    row = {"case": name, "kind": kind, "layout": layout,
                           "newline": "LF" if newline == b"\n" else "CRLF", "expected_baseline": expected}
                    for interface in ("api", "cli"):
                        for path, data in baseline.items():
                            path.write_bytes(data)
                        if interface == "api":
                            try:
                                receipt = documents.section(root, kind, "set", ["Notes"], text)
                                code = 0
                            except storage.RecordError as error:
                                code = 1
                                receipt = {"error": {"code": error.code, "write_state": error.write_state}}
                        else:
                            code, receipt = command(root, f"{kind}/section.py", ("set", "Notes"), text)
                        after = {p: p.read_bytes() for p in baseline}
                        if expected == "rejected":
                            assert code == 1 and receipt["error"]["code"] == "invalid_structure"
                            assert receipt["error"]["write_state"] == "not_written" and after == baseline
                            row[interface] = {"exit": 1, "code": "invalid_structure", "write_state": "not_written",
                                              "unchanged": True}
                            continue
                        assert code == 0 and receipt["status"] == "updated"
                        assert not receipt["coverage"]["missing_required_content"]
                        assert not receipt["coverage"]["counterpart"]["gaps"]
                        data = (root / f"01-task/task-{kind}.md").read_bytes()
                        parsed = documents.parse(data, kind)
                        assert list(parsed[2]) == ["O01"] and not parsed[3]
                        assert list(documents.groups(parsed[0])) == (["G01"] if layout == "grouped" else [])
                        actual = preflight.check(root)
                        public_code, public = command(root, "task/check.py")
                        assert actual == public and public_code == 0 and actual["status"] == "checked"
                        assert not actual["findings"] and not actual["unsupported"]
                        assert after == {p: p.read_bytes() for p in baseline}, "Read checks changed fixture bytes"
                        assert parsed[0].newline == newline
                        row[interface] = {"exit": 0, "status": "updated", "preflight": "checked",
                                          "public_preflight_exit": 0, "read_checks_unchanged": True,
                                          "objective_inventory": ["O01"], "tool_inventory": []}
                    results.append(row)
    assert package(SNAPSHOT, SOURCE) == before_source
    exclusion()
    assert len(results) == 44
    return {"cases": results, "defect_cases": 24, "rejected_controls": 12, "valid_controls": 8,
            "candidate_unchanged": True, "method": "Direct parse/coverage, document API/public CLI and preflight API/public CLI",
            "limits": "Existing defective baseline only; no correction, full-suite rerun, semantic acceptance or agent evaluation"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--boundaries", action="store_true")
    args = parser.parse_args()
    if args.boundaries:
        print(json.dumps(boundaries(), sort_keys=True))
        return
    result = {"round": "B08-planning-r01", "snapshot": SNAPSHOT, "inputs": identities()}
    process = subprocess.run([sys.executable, "-B", str(Path(__file__).resolve()), "--boundaries"],
                             cwd=ROOT, capture_output=True, timeout=120)
    assert process.returncode == 0 and not process.stderr, "Independent boundary checker did not complete"
    result["boundaries"] = json.loads(process.stdout)
    result["limits"] = "Local identity and synthetic baseline evidence only; no remote verification or future gate acceptance"
    content = (json.dumps(result, indent=2, sort_keys=True) + "\n").encode()
    destination = ROOT / WORKSPACE / "verification-r01.json"
    with destination.open("xb") as output:
        output.write(content)
    assert destination.read_bytes() == content
    print(json.dumps({"status": "completed", "round": result["round"], "snapshot": SNAPSHOT,
                      "artifact": (WORKSPACE / destination.name).as_posix(), "sha256": digest(content),
                      "inputs": result["inputs"], "boundaries": {k: v for k, v in result["boundaries"].items() if k != "cases"}},
                     indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
