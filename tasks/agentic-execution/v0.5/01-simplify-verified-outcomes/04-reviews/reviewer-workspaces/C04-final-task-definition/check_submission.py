"""Read-only C04 definition checks; no evaluation, fixtures or Git mutations."""

import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from graphlib import TopologicalSorter
from urllib.parse import unquote, urlsplit

WORKSPACE = Path(__file__).resolve().parent
TASK = WORKSPACE.parents[2]
REPO = WORKSPACE.parents[6]
GOVERNING = "99bc92ff02bd5da78ea4dcb134dd99d0cef0df83"
SNAPSHOT = "7679d62d5b365aeb729ab93d2e173720856bce49"
READINESS = "c90913b445f015e2c7b7e1ead51138d028bf0713"
C03 = "87cf4a7d5d94129b5fdbede54663e2eb483d285a"
B03 = "9a45346d2bb9028b8838031f2f74421d56ff5d5c"
INSTALLED = ".agents/skills/agentic-execution"
CANONICAL = "plugins/general/agentic-execution/skills/agentic-execution"
COMPANION = TASK / "private-evidence/reviewer-workspaces/C04-final-task-definition"

sys.dont_write_bytecode = True
sys.path.insert(0, str(REPO / INSTALLED / "scripts"))
from common import documents, records
from common.markdown import Markdown


def git(*arguments):
    return subprocess.run(
        ["git", "--no-optional-locks", *arguments], cwd=REPO,
        check=True, capture_output=True,
    ).stdout


def relative(path):
    return str(path.relative_to(REPO))


def blob(revision, path):
    return git("cat-file", "blob", revision + ":" + relative(path))


def tree(revision, path):
    return git("rev-parse", revision + ":" + path).decode().strip()


def entries(revision, path):
    result = {}
    for entry in git("ls-tree", "-rz", "--full-tree", revision, "--", path).split(b"\0"):
        if entry:
            header, name = entry.split(b"\t", 1)
            mode, kind, identity = header.split()
            assert kind == b"blob" and mode in (b"100644", b"100755"), name
            result[name.decode()] = identity.decode()
    return result


def verify_live_tree(revision, path):
    retained = entries(revision, path)
    for name, expected in retained.items():
        actual = REPO / name
        assert not actual.is_symlink(), name
        data = actual.read_bytes()
        identity = hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()
        assert identity == expected, name
    return retained


def main():
    assert git("rev-parse", "HEAD").decode().strip() == SNAPSHOT
    assert tree(GOVERNING, CANONICAL) == tree(SNAPSHOT, INSTALLED)
    installed = verify_live_tree(SNAPSHOT, INSTALLED)
    canonical = verify_live_tree(SNAPSHOT, CANONICAL)
    assert tree(B03, CANONICAL) == tree(SNAPSHOT, CANONICAL)
    assert (REPO / "AGENTS.md").read_bytes() == blob(SNAPSHOT, REPO / "AGENTS.md")

    names = [
        "01-task/task-brief.md", "01-task/task-plan.md", "01-task/request.md",
        "human-decisions.md", "agentic-decisions.md", "risk-tripwires.md",
        "02-context/index.md", "02-context/D00-initial-discovery/plan.md",
        "02-context/D00-initial-discovery/C04-storage-orientation.md",
        "03-execution/execution-plan.md",
        "04-reviews/01-discovery/batch/C04-D00-initial-r01.md",
        "04-reviews/01-discovery/final-task-definition/C03-final-task-definition-r01.md",
    ]
    for name in names:
        path = TASK / name
        assert path.read_bytes() == blob(SNAPSHOT, path), name
    for name in names[:10]:
        path = TASK / name
        assert blob(READINESS, path) == blob(SNAPSHOT, path), name

    retained_context = entries(C03, relative(TASK / "02-context"))
    unchanged_context = [name for name in retained_context
                         if not name.endswith(("/index.md", "/plan.md"))]
    for name in unchanged_context + [relative(TASK / "risk-tripwires.md")]:
        path = REPO / name
        assert blob(C03, path) == blob(SNAPSHOT, path), name
        assert path.read_bytes() == blob(SNAPSHOT, path), name

    documents_checked, dependencies = {}, None
    for kind in ("brief", "plan"):
        path = TASK / f"01-task/task-{kind}.md"
        data = blob(SNAPSHOT, path)
        doc, fields, objectives, _, _ = documents.parse(data, kind)
        old_doc, _, old_objectives, _, _ = documents.parse(blob(C03, path), kind)
        assert list(objectives) == list(old_objectives) == ["O01", "O02", "O03", "O04"]
        for identity, heading in objectives.items():
            assert doc.record(heading) == old_doc.record(old_objectives[identity]), identity
        coverage = documents.coverage(TASK, kind, data)
        assert not coverage["missing_required_content"], coverage
        assert not coverage["missing_local_dependencies"], coverage
        assert coverage["counterpart"]["status"] == "read", coverage
        assert not coverage["counterpart"]["gaps"], coverage
        current_dependencies = documents.local_dependencies(doc, objectives)
        assert set(TopologicalSorter(current_dependencies).static_order()) == set(objectives)
        if dependencies is not None:
            assert dependencies == current_dependencies
        dependencies = current_dependencies
        documents_checked[kind] = {"status": fields["Status"], "coverage": coverage}

    prefixes = {}
    for kind, count in (("human", 21), ("agentic", 14), ("ledger", 89), ("risk", 3)):
        path = TASK / records.spec(kind)[3]
        submitted, before, _ = records.parse(blob(SNAPSHOT, path), kind)
        live, after, _ = records.parse(path.read_bytes(), kind)
        assert len(before) == count
        for identity, item in before.items():
            assert submitted.record(item.heading) == live.record(after[identity].heading), identity
        prefixes[kind] = {"submitted": len(before), "live": len(after)}

    manifest = TASK / "05-results/evidence/B03/source-inputs.sha256"
    manifest_paths = []
    for line in manifest.read_text().splitlines():
        expected, name = line.split("  ", 1)
        path = REPO / name
        assert name.startswith(CANONICAL + "/"), name
        assert hashlib.sha256(path.read_bytes()).hexdigest() == expected, name
        assert path.read_bytes() == blob(B03, path), name
        manifest_paths.append(name)
    assert len(manifest_paths) == 13

    b03_workspace = TASK / "04-reviews/reviewer-workspaces/batch-B03"
    b03_hashes = {
        "check_execution_r01.py": "ba4ca621d6e7b6b241efb4a17afdf075d3ff4a41bef9ac0bafd949edef7af14e",
        "execution-r01-a02-tests.log": "dbd22ec72db3471fce02149a928297fe0a86589c5dd87793602a6e607091df6e",
        "execution-r01-a02-checks.json": "36a11767f4291a0b869d9bf2a33a6e14aa7f14064f31a8d2af6344681c89730a",
    }
    b03_paths = [manifest, TASK / "05-results/evidence/B03/README.md",
                 TASK / "04-reviews/02-execution/batches/B03-execution-r01.md"]
    for name, expected in b03_hashes.items():
        path = b03_workspace / name
        assert hashlib.sha256(path.read_bytes()).hexdigest() == expected, name
        b03_paths.append(path)
    for path in b03_paths:
        assert path.read_bytes() == blob(B03, path), relative(path)
    result = json.loads((b03_workspace / "execution-r01-a02-checks.json").read_bytes())
    assert (result["status"], result["tests_run"], result["failures"], result["errors"],
            result["skipped"]) == ("passed", 56, 0, 0, [])
    assert sum(result["test_counts"].values()) == 56
    log = (b03_workspace / "execution-r01-a02-tests.log").read_text()
    assert "Ran 56 tests in 9.155s\n\nOK\n" in log

    link_counts = {"ordinary_checked": 0, "private_not_accessed": 0, "external_not_fetched": 0}
    link_sources = [TASK / name for name in names[:10]] + [
        TASK / "02-context/D12-layout-format/README.md",
        TASK / "02-context/D13-revised-architecture/README.md",
        TASK / "02-context/D16-conditional-adoption/README.md",
    ]
    for source in link_sources:
        visible = "\n".join(line for _, line in Markdown(source.read_bytes()).visible_lines)
        for destination in re.findall(r"\]\(([^)]+)\)", visible):
            link = urlsplit(destination)
            if link.scheme or link.netloc:
                link_counts["external_not_fetched"] += 1
                continue
            target = Path(os.path.normpath(source.parent / unquote(link.path))) if link.path else source
            if "private-evidence" in target.parts:
                link_counts["private_not_accessed"] += 1
                continue
            assert target.is_relative_to(REPO), destination
            assert target.exists(), (relative(source), destination)
            if link.fragment and target.suffix == ".md":
                anchors = {re.sub(r"[^\w\- ]", "", h.title.lower()).replace(" ", "-")
                           for h in Markdown(target.read_bytes()).headings}
                assert unquote(link.fragment) in anchors, (relative(source), destination)
            link_counts["ordinary_checked"] += 1

    exclusion = git("check-ignore", "-v", relative(COMPANION)).decode().strip()
    assert not git("ls-files", "--stage", "--", relative(COMPANION))
    assert not git("diff", "--check", SNAPSHOT, "--", relative(TASK))
    scoped_status = git("status", "--porcelain=v1", "--untracked-files=all", "--", relative(TASK)).decode().splitlines()
    for line in scoped_status:
        name = line[3:]
        assert name == relative(TASK / "task-ledger.md") or name.startswith(relative(WORKSPACE) + "/"), line

    operational = [name for name in canonical if name.endswith(".md")
                   and "/references/examples/" not in name]
    current_bytes = sum(len(blob(SNAPSHOT, REPO / name)) for name in operational)
    baseline_bytes = sum(len(blob(GOVERNING, REPO / name)) for name in operational)
    summary = {
        "status": "passed", "snapshot": SNAPSHOT, "governing_revision": GOVERNING,
        "installed_files": len(installed), "canonical_files": len(canonical),
        "installed_tree": tree(SNAPSHOT, INSTALLED), "candidate_tree": tree(SNAPSHOT, CANONICAL),
        "frozen_primary_files": len(names), "readiness_primary_files_unchanged": 10,
        "retained_context_files_unchanged": len(unchanged_context),
        "documents": documents_checked,
        "dependencies": {key: sorted(value) for key, value in dependencies.items()},
        "prefixes": prefixes, "B03_manifest_files": len(manifest_paths),
        "B03_retained_test_count": result["tests_run"], "B03_tests_rerun": False,
        "B03_retained_evidence_hashes": b03_hashes, "links": link_counts,
        "own_companion_exclusion": exclusion, "own_companion_index_entries": 0,
        "scoped_status": scoped_status,
        "size": {"entrypoint": len(blob(SNAPSHOT, REPO / CANONICAL / "SKILL.md")),
                 "operational_files": len(operational), "operational_bytes": current_bytes,
                 "B05_operational_bytes": baseline_bytes, "open_excess": current_bytes - baseline_bytes},
        "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "limits": ["Mechanical identity/structure/retention checks only; no gate verdict or authority grant",
                   "No remote/backend certification or other private evidence access",
                   "No implementation regression, evaluation, fixtures, source changes or Git mutations"],
    }
    print(json.dumps(summary, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
