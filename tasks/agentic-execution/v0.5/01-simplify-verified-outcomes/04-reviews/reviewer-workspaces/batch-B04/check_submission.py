"""Read-only B04 Planning identity checks; no tests, fixtures or file writes."""

import hashlib
import json
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[7]
TASK = "tasks/agentic-execution/v0.5/01-simplify-verified-outcomes"
SOURCE = "plugins/general/agentic-execution/skills/agentic-execution"
INSTALLED = ".agents/skills/agentic-execution"
SNAPSHOT = "b348ecaefdcbe2b276059d72b0ca33656a52d0ed"
GOVERNING = "99bc92ff02bd5da78ea4dcb134dd99d0cef0df83"
C04 = "7679d62d5b365aeb729ab93d2e173720856bce49"
BATCHES = (
    ("B01", "5f50289a1072c894a9bd8da08effa759ae0f8bf6", "444b5f2153e9603f9696a787b7f50cdd478151e4"),
    ("B02", "cc31e2111ea1f9257dbf5db708f07ff72be53db3", "6066ac705f0a87eaa741361beb83653b649fd267"),
    ("B03", "143d4d159c397804899b12302594cc6967e9bade", "9a45346d2bb9028b8838031f2f74421d56ff5d5c"),
)


def git(*args):
    return subprocess.check_output(("git", *args), cwd=ROOT)


def blob(revision, path):
    return git("show", f"{revision}:{path}")


def paths(revision, root):
    return git("ls-tree", "-r", "--name-only", revision, "--", root).decode().splitlines()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def main():
    assert git("rev-parse", "HEAD").decode().strip() == SNAPSHOT
    sys.path.insert(0, str(ROOT / INSTALLED / "scripts"))
    from common import documents, records

    canonical = paths(SNAPSHOT, SOURCE)
    for path in canonical:
        assert (ROOT / path).read_bytes() == blob(SNAPSHOT, path), path
    assert not git("ls-files", "--others", "--exclude-standard", "--", SOURCE)

    governing = paths(GOVERNING, SOURCE)
    for path in governing:
        installed = INSTALLED + path[len(SOURCE):]
        assert (ROOT / installed).read_bytes() == blob(GOVERNING, path), installed
    actual_installed = {
        str(p.relative_to(ROOT / INSTALLED))
        for p in (ROOT / INSTALLED).rglob("*")
        if p.is_file() and "__pycache__" not in p.parts
    }
    assert actual_installed == {p[len(SOURCE) + 1:] for p in governing}

    histories = {}
    for kind, filename, expected in (
        ("human", "human-decisions.md", 23),
        ("agentic", "agentic-decisions.md", 15),
        ("risk", "risk-tripwires.md", 3),
        ("ledger", "task-ledger.md", 92),
    ):
        path = f"{TASK}/{filename}"
        submitted = blob(SNAPSHOT, path)
        live = (ROOT / path).read_bytes()
        submitted_doc, submitted_records, _ = records.parse(submitted, kind)
        live_doc, live_records, _ = records.parse(live, kind)
        assert len(submitted_records) == expected
        for identity, record in submitted_records.items():
            assert submitted_doc.record(record.heading) == live_doc.record(live_records[identity].heading)
        if kind != "ledger":
            assert live == submitted, path
        else:
            assert list(live_records)[expected:] == ["LE093"]
        histories[kind] = {"submitted_records": expected, "prefix_preserved": True}
        if kind == "risk":
            histories[kind]["versions"] = {
                identity: records.result_record(submitted_doc, record, True)["version"]
                for identity, record in submitted_records.items()
            }

    for kind in ("brief", "plan"):
        path = f"{TASK}/01-task/task-{kind}.md"
        old_doc, _, old_objectives, _, _ = documents.parse(blob(C04, path), kind)
        new_doc, _, new_objectives, _, _ = documents.parse(blob(SNAPSHOT, path), kind)
        assert list(old_objectives) == list(new_objectives) == ["O01", "O02", "O03", "O04"]
        for identity in old_objectives:
            assert old_doc.record(old_objectives[identity]) == new_doc.record(new_objectives[identity])
    assert blob(SNAPSHOT, f"{TASK}/01-task/request.md").startswith(blob(C04, f"{TASK}/01-task/request.md"))
    assert blob(C04, f"{TASK}/risk-tripwires.md") == blob(SNAPSHOT, f"{TASK}/risk-tripwires.md")

    prerequisites = []
    for batch, reviewed, checkpoint in BATCHES:
        git("merge-base", "--is-ancestor", checkpoint, SNAPSHOT)
        tree = git("rev-parse", f"{reviewed}:{SOURCE}").decode().strip()
        assert tree == git("rev-parse", f"{checkpoint}:{SOURCE}").decode().strip()
        manifest = f"{TASK}/05-results/evidence/{batch}/source-inputs.sha256"
        entries = blob(checkpoint, manifest).decode().splitlines()
        assert (ROOT / manifest).read_bytes() == blob(checkpoint, manifest)
        for line in entries:
            checksum, path = line.split("  ", 1)
            assert path.startswith(SOURCE + "/")
            assert digest(blob(reviewed, path)) == digest(blob(checkpoint, path)) == checksum
            if batch == "B03":
                assert digest((ROOT / path).read_bytes()) == checksum
        original = f"{TASK}/04-reviews/02-execution/batches/{batch}-execution-r01.md"
        evidence = f"{TASK}/05-results/evidence/{batch}/README.md"
        for path in (original, evidence):
            assert (ROOT / path).read_bytes() == blob(checkpoint, path)
        prerequisites.append({"batch": batch, "checkpoint": checkpoint, "tree": tree,
                              "manifest_entries": len(entries), "original_sha256": digest(blob(checkpoint, original))})
    assert not git("diff", "--name-only", BATCHES[-1][2], SNAPSHOT, "--", SOURCE)

    md = [path for path in canonical if path.endswith(".md")]
    baseline_md = [path for path in governing if path.endswith(".md")]
    assert md == baseline_md
    operational = [path for path in md if not path.startswith(SOURCE + "/references/examples/")]
    current_size = sum(len(blob(SNAPSHOT, path)) for path in operational)
    baseline_size = sum(len(blob(GOVERNING, path)) for path in operational)
    changed = git("diff", "--name-only", SNAPSHOT, "--", TASK, SOURCE).decode().splitlines()
    assert changed == [f"{TASK}/task-ledger.md"], changed
    print(json.dumps({
        "status": "passed", "snapshot": SNAPSHOT, "governing": GOVERNING,
        "canonical_files_matched": len(canonical), "installed_files_matched": len(governing),
        "histories": histories, "c04_objective_bodies_unchanged": True,
        "prerequisites": prerequisites, "canonical_unchanged_since_B03": True,
        "sizes": {"entrypoint": len(blob(SNAPSHOT, f"{SOURCE}/SKILL.md")),
                  "baseline_entrypoint": len(blob(GOVERNING, f"{SOURCE}/SKILL.md")),
                  "operational_files": len(operational), "current_operational": current_size,
                  "baseline_operational": baseline_size, "open_excess": current_size - baseline_size,
                  "all_markdown_files": len(md)},
        "tracked_live_changes": changed, "tests_executed": False,
        "fixtures_created": False, "file_writes": False,
    }, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
