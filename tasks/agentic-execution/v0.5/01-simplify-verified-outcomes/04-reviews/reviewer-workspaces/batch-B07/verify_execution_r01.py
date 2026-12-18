"""B07 Execution input/evidence checks and bounded affected-suite reproduction."""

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


ROOT = Path.cwd()
TASK = Path("tasks/agentic-execution/v0.5/01-simplify-verified-outcomes")
SOURCE = Path("plugins/general/agentic-execution/skills/agentic-execution")
INSTALLED = Path(".agents/skills/agentic-execution")
WORKSPACE = TASK / "04-reviews/reviewer-workspaces/batch-B07"
COMPANION = TASK / "private-evidence/reviewer-workspaces/batch-B07"
SNAPSHOT = "2eecb0e24615305662a555074e47c4a2580f2d48"
PLANNING = "91b9885a362ce62de30bb0b7d5134893e2f155f0"
GOVERNING = "99bc92ff02bd5da78ea4dcb134dd99d0cef0df83"
CHANGED = {
    Path("scripts/common/task_records.py"),
    Path("references/discovery.md"),
    Path("tests/test_task_records.py"),
    Path("tests/test_preflight.py"),
    Path("tests/test_skill_integration.py"),
}
REPOSITORY_INPUTS = {
    Path("README.md"),
    Path("docs/agentic-execution/README.md"),
    Path("docs/agentic-execution/product-backlog.md"),
    *(Path(f"docs/agentic-execution/v{version}/proposal.md") for version in ("0.3", "0.4", "0.5")),
    Path("plugins/general/agentic-execution/plugin.json"),
    Path("plugins/general/agentic-execution/.claude-plugin/plugin.json"),
    Path(".agents/plugins/marketplace.json"),
    Path(".claude-plugin/marketplace.json"),
}
OLD_HASHES = {
    WORKSPACE / "verify_submission_r01.py": "67f989a5f2acb2f747e8041b7bb890b953bb83f7ae6d353a96de6bcae05681b0",
    WORKSPACE / "verify_boundaries_r01.py": "e316aa3214c3be477bf20ed553646e7836febddbeca78734c8b9e8319888110a",
    TASK / "04-reviews/02-execution/batches/B07-planning-r01.md": "760ec2be6b0763fd6f8491f18b7b9fa8df5516b7b91d3904dce032e884467d17",
}


def git(*args):
    process = subprocess.run(["git", "--no-optional-locks", *args], cwd=ROOT, capture_output=True)
    assert process.returncode == 0, "Required local read-only Git operation failed"
    return process.stdout


def blob(revision, path):
    return git("show", f"{revision}:{path.as_posix()}")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def tree(revision, prefix):
    result = {}
    for entry in git("ls-tree", "-r", "-z", revision, "--", prefix.as_posix()).split(b"\0"):
        if not entry:
            continue
        header, path = entry.split(b"\t", 1)
        mode, kind, identity = header.decode().split()
        assert kind == "blob" and mode in ("100644", "100755"), "Nonregular package input"
        result[Path(path.decode()).relative_to(prefix)] = identity
    return result


def verify_tree(revision, prefix, destination):
    expected = tree(revision, prefix)
    actual = {p.relative_to(ROOT / destination) for p in (ROOT / destination).rglob("*")
              if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc"}
    assert actual == set(expected), "Package inventory changed"
    for relative, identity in expected.items():
        path = ROOT / destination / relative
        assert not path.is_symlink(), "Linked package input"
        data = path.read_bytes()
        assert hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest() == identity, relative.as_posix()
    return {"files": len(expected), "tree": git("rev-parse", f"{revision}:{prefix.as_posix()}").decode().strip()}


def companion_check():
    path = ROOT / COMPANION
    assert path.is_dir() and not path.is_symlink(), "Assigned companion unavailable"
    check = subprocess.run(["git", "--no-optional-locks", "check-ignore", "-q", "--no-index",
                            str(COMPANION / "fictional-r01.tmp")], cwd=ROOT, capture_output=True)
    assert check.returncode == 0 and not check.stderr, "Assigned companion not excluded"
    assert not git("ls-files", "--", COMPANION.as_posix()), "Assigned companion indexed"
    assert not git("diff", "--cached", "--name-only", "--", COMPANION.as_posix()), "Assigned companion staged"


def manifest(path, expected):
    data = (ROOT / path).read_bytes()
    assert data == blob(SNAPSHOT, path), "Submitted manifest changed"
    entries = {}
    for line in data.decode().splitlines():
        identity, name = line.split(maxsplit=1)
        relative = Path(name)
        assert re.fullmatch(r"[0-9a-f]{64}", identity), "Invalid manifest digest"
        assert not relative.is_absolute() and ".." not in relative.parts, "Nonportable manifest path"
        assert relative not in entries, "Duplicate manifest entry"
        assert digest((ROOT / relative).read_bytes()) == digest(blob(SNAPSHOT, relative)) == identity, relative.as_posix()
        entries[relative] = identity
    assert set(entries) == expected, "Incomplete or changed manifest scope"
    return {"files": len(entries), "sha256": digest(data)}


def full_log():
    path = TASK / "05-results/evidence/B07/regression.txt"
    data = (ROOT / path).read_bytes()
    assert data == blob(SNAPSHOT, path), "Submitted regression log changed"
    assert digest(data) == "e0c44b9ea2955e4b7bbe05f5186077afd83289074b7d65afa7d337756485d18b", "Regression identity differs"
    text = data.decode()
    starts = list(re.finditer(r"^test_\w+ \((test_\w+\.\w+\.test_\w+)\)", text, re.M))
    outcomes = {}
    for index, start in enumerate(starts):
        block = text[start.start():starts[index + 1].start() if index + 1 < len(starts) else len(text)]
        assert start[1] not in outcomes, "Duplicate regression test identity"
        matches = re.findall(r"\.\.\. (ok|skipped '[^'\n]*')$", block, re.M)
        assert len(matches) == 1, "Incomplete or failed test result"
        outcomes[start[1]] = matches[0]
    defined = set()
    modules = sorted((ROOT / SOURCE / "tests").glob("test_*.py"))
    for module in modules:
        for node in ast.parse(module.read_bytes()).body:
            if isinstance(node, ast.ClassDef):
                for method in node.body:
                    if isinstance(method, (ast.FunctionDef, ast.AsyncFunctionDef)) and method.name.startswith("test_"):
                        defined.add(f"{module.stem}.{node.name}.{method.name}")
    assert set(outcomes) == defined and len(defined) == 226 and len(modules) == 15, "Full-suite inventory not covered"
    skipped = {name: value for name, value in outcomes.items() if value != "ok"}
    assert skipped == {"test_storage.NativeLinuxAclTests.test_extended_acl_is_not_lost_on_replace":
                       "skipped 'requires native Linux POSIX ACLs'"}, "Unexpected platform exclusion"
    assert re.search(r"^Ran 226 tests in 42\.606s\n\nOK \(skipped=1\)\n$", text, re.M), "Full completion summary missing"
    return {"tests": len(outcomes), "modules": len(modules), "seconds": "42.606", "result": "OK",
            "skipped": skipped, "sha256": digest(data), "attribution": "Preserved Executor run; not an independent rerun"}


def inputs():
    assert git("rev-parse", "HEAD").decode().strip() == SNAPSHOT, "Submitted HEAD changed"
    companion_check()
    governing = verify_tree(GOVERNING, SOURCE, INSTALLED)
    candidate = verify_tree(SNAPSHOT, SOURCE, SOURCE)
    assert governing["files"] == 99 and candidate["files"] == 115
    old, new = tree(PLANNING, SOURCE), tree(SNAPSHOT, SOURCE)
    assert old.keys() == new.keys(), "Canonical input paths changed"
    assert {path for path in new if old[path] != new[path]} == CHANGED, "Canonical delta differs"
    for path, identity in OLD_HASHES.items():
        assert digest((ROOT / path).read_bytes()) == identity, "Own historical artifact changed"
        assert (ROOT / path).read_bytes() == blob(SNAPSHOT, path), "Own historical artifact not submitted"

    sys.dont_write_bytecode = True
    sys.pycache_prefix = str(ROOT / COMPANION / "execution-inputs-bytecode-r01")
    assert not Path(sys.pycache_prefix).exists(), "Input checker requires an unused bytecode prefix"
    sys.path.insert(0, str(ROOT / INSTALLED / "scripts"))
    from common import records
    from common.markdown import Markdown, metadata

    histories = {}
    for kind, filename, count in (("human", "human-decisions.md", 28), ("agentic", "agentic-decisions.md", 19),
                                  ("ledger", "task-ledger.md", 131), ("risk", "risk-tripwires.md", 3)):
        submitted_doc, submitted, _ = records.parse(blob(SNAPSHOT, TASK / filename), kind)
        live_doc, live, _ = records.parse((ROOT / TASK / filename).read_bytes(), kind)
        old_doc, old_items, _ = records.parse(blob(PLANNING, TASK / filename), kind)
        assert len(submitted) == count
        for identity, item in submitted.items():
            assert live_doc.record(live[identity].heading) == submitted_doc.record(item.heading), "Submitted history changed"
        for identity, item in old_items.items():
            assert old_doc.record(item.heading) == submitted_doc.record(submitted[identity].heading), "Historical prefix changed"
        extra = sorted(set(live) - set(submitted))
        assert extra == (["LE132"] if kind == "ledger" else []), "Unexpected later history"
        histories[kind] = {"records": count, "exact_prefix": True, "later_records": extra}

    frozen = []
    for directory in ("01-task", "02-context", "04-reviews/01-discovery", "04-reviews/02-execution/batches",
                      "05-results/evidence/B01", "05-results/evidence/B02", "05-results/evidence/B03",
                      "05-results/evidence/B04", "05-results/evidence/B05", "05-results/evidence/B06"):
        for relative in tree(PLANNING, TASK / directory):
            path = TASK / directory / relative
            assert blob(PLANNING, path) == blob(SNAPSHOT, path) == (ROOT / path).read_bytes(), "Primary historical input changed"
            frozen.append(path)
    plan_path = TASK / "03-execution/execution-plan.md"
    before, after = Markdown(blob(PLANNING, plan_path)), Markdown(blob(SNAPSHOT, plan_path))
    assert (ROOT / plan_path).read_bytes() == after.data, "Execution Plan not frozen"
    assert [(h.level, h.title) for h in before.headings] == [(h.level, h.title) for h in after.headings]
    replacements = []
    statuses = {}
    for identity, level in (("B07", 3), ("E19", 4), ("E20", 4)):
        old_heading = next(h for h in before.headings if h.level == level and h.title.startswith(identity + " | "))
        new_heading = next(h for h in after.headings if h.level == level and h.title == old_heading.title)
        old_fields, _ = metadata(before.content(old_heading))
        new_fields, _ = metadata(after.content(new_heading))
        old_status, new_status = old_fields.pop("Status"), new_fields.pop("Status")
        assert old_fields == new_fields, "Executable scope or prerequisites changed"
        old_line = ("- **Status:** " + old_status).encode()
        new_line = ("- **Status:** " + new_status).encode()
        start = after.data.index(new_line, new_heading.body_start, new_heading.stop)
        replacements.append((start, start + len(new_line), old_line))
        statuses[identity] = new_status
    restored = after.data
    for start, stop, replacement in sorted(replacements, reverse=True):
        restored = restored[:start] + replacement + restored[stop:]
    assert restored == before.data, "Execution Plan delta is not status-only"

    evidence = TASK / "05-results/evidence/B07"
    assert (ROOT / evidence / "README.md").read_bytes() == blob(SNAPSHOT, evidence / "README.md")
    source_manifest = manifest(evidence / "source-inputs.sha256", {SOURCE / path for path in new})
    repository_manifest = manifest(evidence / "repository-inputs.sha256", REPOSITORY_INPUTS)
    assert source_manifest["sha256"] == "4cb4ca23ff03074233da73fa214cf974daa61a19d7a35c2f41b4e55a5402b272"
    assert repository_manifest["sha256"] == "97ade80af92a726f92fcdcee780db4b473984160017963600c6983ed871220bd"
    for path in REPOSITORY_INPUTS:
        assert blob(PLANNING, path) == blob(SNAPSHOT, path), "Repository dependency changed"
    operational = {p for p in tree(GOVERNING, SOURCE) if p.suffix == ".md" and p.parts[:2] != ("references", "examples")}
    assert operational == {p for p in new if p.suffix == ".md" and p.parts[:2] != ("references", "examples")}
    baseline = sum(len(blob(GOVERNING, SOURCE / p)) for p in operational)
    current = sum(len((ROOT / SOURCE / p).read_bytes()) for p in operational)
    entrypoint = len((ROOT / SOURCE / "SKILL.md").read_bytes())
    assert (len(operational), baseline, current, entrypoint) == (38, 274269, 273031, 8976)
    assert current <= baseline and entrypoint <= 9000
    companion_check()
    assert not git("diff", "--name-only", "--", SOURCE.as_posix(), INSTALLED.as_posix(), plan_path.as_posix(),
                   *(path.as_posix() for path in frozen), *(path.as_posix() for path in REPOSITORY_INPUTS))
    return {"round": "B07-execution-r01", "snapshot": SNAPSHOT, "governing": governing, "candidate": candidate,
            "changed_canonical_files": sorted(p.as_posix() for p in CHANGED), "histories": histories,
            "unchanged_primary_files": len(frozen), "execution_plan_delta": "Three status fields only",
            "statuses": statuses, "old_own_artifacts": "Exact submitted hashes preserved; not rerun",
            "canonical_manifest": source_manifest, "repository_manifest": repository_manifest,
            "full_regression": full_log(), "source_criteria": {"paths": 38, "baseline_bytes": baseline,
            "candidate_bytes": current, "entrypoint_bytes": entrypoint}, "companion": "Excluded and not indexed/staged",
            "limits": "Local identity/evidence binding only; no remote certificate, full independent suite, full B06 audit or empirical evaluation"}


def affected_suites():
    assert git("rev-parse", "HEAD").decode().strip() == SNAPSHOT
    companion_check()
    candidate = verify_tree(SNAPSHOT, SOURCE, SOURCE)
    with tempfile.TemporaryDirectory(prefix="execution-regression-r01-", dir=ROOT / COMPANION) as directory:
        environment = dict(os.environ, TMPDIR=directory, PYTHONDONTWRITEBYTECODE="1",
                           PYTHONPYCACHEPREFIX=str(Path(directory) / "fresh-bytecode"), NODE_DISABLE_COMPILE_CACHE="1",
                           PYTHONPATH=str(ROOT / SOURCE / "tests"))
        arguments = [sys.executable, "-B", "-m", "unittest", "-v",
                     "test_task_records", "test_preflight", "test_skill_integration"]
        process = subprocess.run(arguments, cwd=ROOT, env=environment, capture_output=True, timeout=240)
        output = process.stdout + process.stderr
        if process.returncode:
            with (ROOT / COMPANION / "affected-regression-failure-r01.txt").open("xb") as destination:
                destination.write(output)
            raise AssertionError("Affected suite failed; actual output retained only in assigned companion")
        text = output.decode()
        assert "Ran 37 tests in " in text and re.search(r"\nOK\n$", text), "Affected result incomplete or skipped"
        assert str(ROOT) not in text and str(COMPANION) not in text, "Nonportable success output"
        prettier = subprocess.run(["node", "node_modules/prettier/bin/prettier.cjs", "--check",
                                   str(SOURCE / "references/discovery.md")], cwd=ROOT, env=environment,
                                  capture_output=True, timeout=60)
        assert prettier.returncode == 0, "Local Discovery formatting check failed"
        assert git("diff", "--check", PLANNING, SNAPSHOT, "--", SOURCE.as_posix(),
                   str(TASK / "03-execution/execution-plan.md"), str(TASK / "05-results/evidence/B07")) == b""
    assert verify_tree(SNAPSHOT, SOURCE, SOURCE) == candidate, "Affected regression changed source"
    content = ("B07 Independent Affected Regression\nSnapshot: " + SNAPSHOT + "\nCanonical tree: " + candidate["tree"] +
               "\nCommand: .venv/bin/python -B -m unittest -v test_task_records test_preflight test_skill_integration\n"
               "Tests imported from the canonical tests directory; disposable fixtures/caches assigned and excluded.\n"
               "Not a full independent suite, full B06 audit or empirical evaluation.\n\n").encode() + output
    content += b"\nLocal read-only Discovery Prettier check:\n" + prettier.stdout + prettier.stderr
    content += b"\nScoped committed whitespace check: pass; canonical source unchanged after run.\n"
    path = ROOT / WORKSPACE / "affected-regression-r01.txt"
    with path.open("xb") as destination:
        destination.write(content)
    assert path.read_bytes() == content
    return {"round": "B07-execution-r01", "snapshot": SNAPSHOT, "tests": 37, "result": "OK", "skipped": 0,
            "seconds": re.search(r"Ran 37 tests in ([0-9.]+)s", text)[1], "process_exit": process.returncode,
            "prettier_exit": prettier.returncode, "canonical_unchanged": True,
            "artifact": (WORKSPACE / path.name).as_posix(), "sha256": digest(content),
            "limits": "Three affected non-Git suites only; full Executor run is separately bound to exact inputs"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-affected-suites", action="store_true")
    arguments = parser.parse_args()
    print(json.dumps(affected_suites() if arguments.run_affected_suites else inputs(), indent=2, sort_keys=True))
