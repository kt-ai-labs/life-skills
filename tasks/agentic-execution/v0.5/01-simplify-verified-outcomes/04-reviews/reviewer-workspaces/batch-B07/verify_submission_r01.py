"""Read-only exact-input checks for B07 Planning; run from repository root."""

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
SNAPSHOT = "91b9885a362ce62de30bb0b7d5134893e2f155f0"
GOVERNING = "99bc92ff02bd5da78ea4dcb134dd99d0cef0df83"
DEFINITION = "66886eceb0e97aa525d64504e5467b360b63afd7"
AUDITED = "66aa4ff29d67179e78ef671e53c5f70164f074f3"
HISTORY = {
    "B01": ("5f50289a1072c894a9bd8da08effa759ae0f8bf6", "444b5f2153e9603f9696a787b7f50cdd478151e4"),
    "B02": ("cc31e2111ea1f9257dbf5db708f07ff72be53db3", "6066ac705f0a87eaa741361beb83653b649fd267"),
    "B03": ("143d4d159c397804899b12302594cc6967e9bade", "9a45346d2bb9028b8838031f2f74421d56ff5d5c"),
    "B04": ("562148cd5f79eaaec2d06f80d3c0657235528142", "8d120913b7a539007f508be557f88556765ca3ec"),
    "B05": ("84e51a42ccf66cc9ebf4770abb67caa117699395", "68e7d29ca2080163c87d6170b2b747806b55006e"),
}


def git(*args):
    result = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, check=False)
    if result.returncode:
        raise AssertionError("A required local Git read failed")
    return result.stdout


def blob(revision, path):
    return git("show", f"{revision}:{path.as_posix()}")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def tree(revision, prefix):
    entries = {}
    for entry in git("ls-tree", "-r", "-z", revision, "--", prefix.as_posix()).split(b"\0"):
        if not entry:
            continue
        header, path = entry.split(b"\t", 1)
        mode, kind, identity = header.decode().split()
        assert kind == "blob" and mode in ("100644", "100755"), "Nonregular package input"
        relative = Path(path.decode()).relative_to(prefix)
        entries[relative] = identity
    return entries


def verify_tree(revision, prefix, destination):
    expected = tree(revision, prefix)
    actual = {
        path.relative_to(ROOT / destination)
        for path in (ROOT / destination).rglob("*")
        if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".pyc"
    }
    assert actual == set(expected), "Package file inventory differs from its revision"
    for relative, identity in expected.items():
        path = ROOT / destination / relative
        assert not path.is_symlink(), "Linked package input"
        data = path.read_bytes()
        actual_blob = hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()
        assert actual_blob == identity, f"Package input differs: {relative.as_posix()}"
    return {"files": len(expected), "tree": git("rev-parse", f"{revision}:{prefix.as_posix()}").decode().strip()}


def manifest(path, revision=None):
    data = (ROOT / path).read_bytes()
    entries = {}
    for line in data.decode().splitlines():
        identity, name = line.split(maxsplit=1)
        assert re.fullmatch(r"[0-9a-f]{64}", identity), "Invalid source-manifest digest"
        relative = Path(name)
        assert not relative.is_absolute() and ".." not in relative.parts, "Nonportable manifest path"
        assert relative not in entries, "Duplicate manifest input"
        content = blob(revision, relative) if revision else (ROOT / relative).read_bytes()
        assert digest(content) == identity, f"Manifest input differs: {relative.as_posix()}"
        entries[relative] = identity
    return {"files": len(entries), "sha256": digest(data)}, set(entries)


def main():
    assert git("rev-parse", "HEAD").decode().strip() == SNAPSHOT, "Submitted HEAD changed"
    governing = verify_tree(GOVERNING, SOURCE, INSTALLED)
    candidate = verify_tree(SNAPSHOT, SOURCE, SOURCE)
    assert governing["files"] == 99 and candidate["files"] == 115, "Unexpected complete package inventory"
    for revision in (AUDITED, *HISTORY["B05"]):
        assert git("rev-parse", f"{revision}:{SOURCE.as_posix()}").decode().strip() == candidate["tree"], "Candidate changed since B05/B06"

    sys.dont_write_bytecode = True
    sys.path.insert(0, str(ROOT / INSTALLED / "scripts"))
    from common import records
    from common.markdown import Markdown, metadata

    prefixes = {}
    for kind, filename, count in (
        ("human", "human-decisions.md", 28),
        ("agentic", "agentic-decisions.md", 19),
        ("ledger", "task-ledger.md", 127),
        ("risk", "risk-tripwires.md", 3),
    ):
        submitted_doc, submitted, _ = records.parse(blob(SNAPSHOT, TASK / filename), kind)
        live_doc, live, _ = records.parse((ROOT / TASK / filename).read_bytes(), kind)
        assert len(submitted) == count, "Unexpected submitted history prefix"
        for identity, item in submitted.items():
            assert live_doc.record(live[identity].heading) == submitted_doc.record(item.heading), "Submitted event changed"
        extra = sorted(set(live) - set(submitted))
        assert extra == (["LE128"] if kind == "ledger" else []), "Unexpected post-submission record"
        prefixes[kind] = {"submitted_records": count, "unchanged": True, "later_records": extra}

    primary = [Path("01-task") / name for name in ("request.md", "task-brief.md", "task-plan.md")]
    primary += [Path("03-execution/execution-plan.md"), Path("05-results/evidence/B06/README.md")]
    primary += [Path("04-reviews/02-execution/batches") / name for name in ("B06-planning-r01.md", "B06-execution-r01.md")]
    primary += [Path("04-reviews/01-discovery/final-task-definition/C05-final-task-definition-r01.md")]
    for relative in primary:
        assert (ROOT / TASK / relative).read_bytes() == blob(SNAPSHOT, TASK / relative), "Frozen primary input changed"

    for name in ("task-brief.md", "task-plan.md"):
        path = TASK / "01-task" / name
        old, current = Markdown(blob(DEFINITION, path)), Markdown(blob(SNAPSHOT, path))
        old_start = next(h.start for h in old.headings if h.level == 2)
        current_start = next(h.start for h in current.headings if h.level == 2)
        filing = current.section("Effective C05 Acceptance", 2)
        assert old.data[old_start:].rstrip() == current.data[current_start:filing.start].rstrip(), "Effective definition substance changed"
        old_header = metadata(old.data[old.headings[0].body_start:old_start].decode())[0]
        current_header = metadata(current.data[current.headings[0].body_start:current_start].decode())[0]
        for field in ("Status", "Last Updated"):
            old_header.pop(field)
            current_header.pop(field)
        assert old_header == current_header, "Definition identity/allocation changed"
    assert blob(DEFINITION, TASK / "risk-tripwires.md") == blob(SNAPSHOT, TASK / "risk-tripwires.md"), "Governing risk changed"

    historical = {}
    for batch, (execution, checkpoint) in HISTORY.items():
        git("merge-base", "--is-ancestor", checkpoint, SNAPSHOT)
        base = TASK / "05-results/evidence" / batch
        verified_manifest, _ = manifest(base / "source-inputs.sha256", execution)
        files = [base / "source-inputs.sha256", base / "README.md", TASK / "04-reviews/02-execution/batches" / f"{batch}-execution-r01.md"]
        if batch == "B05":
            files.append(base / "repository-inputs.sha256")
        for path in files:
            assert (ROOT / path).read_bytes() == blob(checkpoint, path) == blob(SNAPSHOT, path), "Historical evidence changed"
        historical[batch] = {"source_inputs": verified_manifest["files"], "checkpoint_ancestor": True, "evidence_unchanged": True}
    source_manifest, source_paths = manifest(TASK / "05-results/evidence/B05/source-inputs.sha256")
    repository_manifest, _ = manifest(TASK / "05-results/evidence/B05/repository-inputs.sha256")
    assert source_paths == {SOURCE / relative for relative in tree(SNAPSHOT, SOURCE)}, "Current manifest is incomplete"

    operational = {relative for relative in tree(GOVERNING, SOURCE) if relative.suffix == ".md" and relative.parts[:2] != ("references", "examples")}
    current_operational = {relative for relative in tree(SNAPSHOT, SOURCE) if relative.suffix == ".md" and relative.parts[:2] != ("references", "examples")}
    assert operational == current_operational and len(operational) == 38, "Operational measurement scope changed"
    baseline_bytes = sum(len(blob(GOVERNING, SOURCE / path)) for path in operational)
    candidate_bytes = sum(len((ROOT / SOURCE / path).read_bytes()) for path in operational)
    entrypoint_bytes = len((ROOT / SOURCE / "SKILL.md").read_bytes())
    assert entrypoint_bytes <= 9000 and candidate_bytes <= baseline_bytes, "Source criterion not met"

    companion = TASK / "private-evidence/reviewer-workspaces/batch-B07"
    ignored = subprocess.run(["git", "check-ignore", "-q", "--no-index", str(companion / "synthetic-probe.tmp")], cwd=ROOT, capture_output=True)
    assert ignored.returncode == 0 and not ignored.stderr, "Assigned companion is not excluded"
    assert not git("ls-files", "--", companion.as_posix()), "Assigned companion has indexed content"
    assert not git("diff", "--cached", "--name-only", "--", companion.as_posix()), "Assigned companion has staged content"
    assert (ROOT / companion).is_dir() and not (ROOT / companion).is_symlink(), "Assigned companion is unavailable"
    assert not git("diff", "--name-only", "--", SOURCE.as_posix(), *(str(TASK / p) for p in primary)), "Frozen source/primary bytes changed"
    print(json.dumps({
        "round": "B07-planning-r01", "snapshot": SNAPSHOT,
        "governing": governing, "candidate": candidate, "histories": prefixes,
        "frozen_primary_files": len(primary), "definition": "C05 substance unchanged; acceptance filing only",
        "history": historical, "current_source_manifest": source_manifest,
        "current_repository_manifest": repository_manifest,
        "source_criteria": {"operational_paths": 38, "baseline_bytes": baseline_bytes, "candidate_bytes": candidate_bytes, "entrypoint_bytes": entrypoint_bytes},
        "assigned_companion": "excluded; no indexed/staged content",
        "limits": "Local identity/prefix/preservation facts only; no remote certification, full regression, corrected-source acceptance, full audit or empirical evaluation.",
    }, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
