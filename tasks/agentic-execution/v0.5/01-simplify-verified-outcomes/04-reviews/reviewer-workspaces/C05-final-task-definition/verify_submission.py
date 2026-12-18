"""Read-only identity and applicability checks; run from the repository root."""

import hashlib
import json
from pathlib import Path
import subprocess
import sys


ROOT = Path.cwd()
TASK = "tasks/agentic-execution/v0.5/01-simplify-verified-outcomes"
CANDIDATE = "plugins/general/agentic-execution/skills/agentic-execution"
INSTALLED = ".agents/skills/agentic-execution"
SNAPSHOT = "66886eceb0e97aa525d64504e5467b360b63afd7"
GOVERNING = "99bc92ff02bd5da78ea4dcb134dd99d0cef0df83"
C03 = "87cf4a7d5d94129b5fdbede54663e2eb483d285a"
C04 = "7679d62d5b365aeb729ab93d2e173720856bce49"
READINESS = "62aa4045c48e39c2be9c0399c3bf6947edc86801"
BATCHES = {
    "B01": ("772d94f2676c8cc7013e22f48afe083b47a154d8",
            "5f50289a1072c894a9bd8da08effa759ae0f8bf6",
            "444b5f2153e9603f9696a787b7f50cdd478151e4", 12),
    "B02": ("98ea4e32b690374eb19c176004808c91f961978f",
            "cc31e2111ea1f9257dbf5db708f07ff72be53db3",
            "6066ac705f0a87eaa741361beb83653b649fd267", 13),
    "B03": ("4de56d7a1c85a422c1a3f30e59181b7c290f924c",
            "143d4d159c397804899b12302594cc6967e9bade",
            "9a45346d2bb9028b8838031f2f74421d56ff5d5c", 13),
    "B04": ("b348ecaefdcbe2b276059d72b0ca33656a52d0ed",
            "562148cd5f79eaaec2d06f80d3c0657235528142",
            "8d120913b7a539007f508be557f88556765ca3ec", 17),
}


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, check=True,
                          capture_output=True).stdout


def blob(revision, path):
    return git("cat-file", "blob", f"{revision}:{path}")


def entries(revision, prefix):
    result = {}
    for record in git("ls-tree", "-r", "-z", revision, "--", prefix).split(b"\0"):
        if record:
            metadata, path = record.split(b"\t", 1)
            mode, kind, identity = metadata.split()
            assert kind == b"blob" and mode in (b"100644", b"100755")
            result[path.decode()] = identity.decode()
    return result


def git_blob_identity(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()


def main():
    assert git("rev-parse", "HEAD").decode().strip() == SNAPSHOT
    assert git("branch", "--show-current").decode().strip() == "feat/agentic-execution-0.5"
    sys.path.insert(0, str(ROOT / INSTALLED / "scripts"))
    from common import documents, records

    result = {"snapshot": SNAPSHOT, "governing_revision": GOVERNING}
    source_counts = {}
    for source, target, revision in ((CANDIDATE, CANDIDATE, SNAPSHOT),
                                     (CANDIDATE, INSTALLED, GOVERNING)):
        source_entries = entries(revision, source)
        for path, identity in source_entries.items():
            mapped = target + path[len(source):]
            assert git_blob_identity((ROOT / mapped).read_bytes()) == identity
        source_counts[target] = len(source_entries)
    assert git("rev-parse", f"{SNAPSHOT}:{CANDIDATE}") == git(
        "rev-parse", f"{BATCHES['B04'][1]}:{CANDIDATE}")
    result["source_files_matched"] = source_counts
    result["candidate_tree"] = git("rev-parse", f"{SNAPSHOT}:{CANDIDATE}").decode().strip()
    result["governing_tree"] = git("rev-parse", f"{GOVERNING}:{CANDIDATE}").decode().strip()

    primary = ["01-task/task-brief.md", "01-task/task-plan.md", "01-task/request.md",
               "human-decisions.md", "agentic-decisions.md", "risk-tripwires.md",
               "03-execution/execution-plan.md", "02-context/index.md",
               "02-context/D00-initial-discovery/plan.md",
               "02-context/D00-initial-discovery/C05-confidentiality-orientation.md",
               "02-context/D17-confidentiality-defaults/README.md"]
    for path in primary:
        assert (ROOT / TASK / path).read_bytes() == blob(SNAPSHOT, f"{TASK}/{path}")
        if path != "03-execution/execution-plan.md":
            assert blob(READINESS, f"{TASK}/{path}") == blob(SNAPSHOT, f"{TASK}/{path}")
    result["frozen_primary_files"] = len(primary)
    result["readiness_primary_files_unchanged"] = len(primary) - 1

    counts = {}
    for kind, name, count in (("human", "human-decisions.md", 26),
                              ("agentic", "agentic-decisions.md", 16),
                              ("ledger", "task-ledger.md", 108),
                              ("risk", "risk-tripwires.md", 3)):
        data = blob(SNAPSHOT, f"{TASK}/{name}")
        submitted_doc, submitted, _ = records.parse(data, kind)
        live_doc, live, _ = records.parse((ROOT / TASK / name).read_bytes(), kind)
        assert len(submitted) == count
        for identity, record in submitted.items():
            assert submitted_doc.record(record.heading) == live_doc.record(live[identity].heading)
        counts[kind] = count
    result["submitted_prefix_counts_and_preservation"] = counts

    dependencies = {}
    for kind in ("brief", "plan"):
        path = f"01-task/task-{kind}.md"
        current = blob(SNAPSHOT, f"{TASK}/{path}")
        doc, _, objectives, _, _ = documents.parse(current, kind)
        coverage = documents.coverage(ROOT / TASK, kind, current)
        assert not coverage["missing_required_content"]
        assert not coverage["missing_local_dependencies"]
        assert coverage["counterpart"]["status"] == "read"
        assert not coverage["counterpart"]["gaps"]
        assert set(objectives) == {"O01", "O02", "O03", "O04"}
        for previous in (C03, C04):
            old_doc, _, old_objectives, _, _ = documents.parse(blob(previous, f"{TASK}/{path}"), kind)
            assert set(old_objectives) == set(objectives)
            for identity in objectives:
                assert old_doc.record(old_objectives[identity]) == doc.record(objectives[identity])
        dependencies[kind] = {key: sorted(value) for key, value in
                              documents.local_dependencies(doc, objectives).items()}
    assert dependencies["brief"] == dependencies["plan"] == {
        "O01": [], "O02": ["O01"], "O03": ["O01", "O02"], "O04": ["O01", "O02", "O03"]}
    assert blob(C03, f"{TASK}/risk-tripwires.md") == blob(C04, f"{TASK}/risk-tripwires.md") == blob(
        SNAPSHOT, f"{TASK}/risk-tripwires.md")
    result["complete_original_objective_records_preserved"] = True
    result["paired_dependencies"] = dependencies["brief"]
    result["unchanged_risk_snapshot"] = True

    manifest_counts, preserved = {}, 0
    for batch, (base, reviewed, checkpoint, expected) in BATCHES.items():
        manifest = f"05-results/evidence/{batch}/source-inputs.sha256"
        source_paths = set()
        for line in blob(SNAPSHOT, f"{TASK}/{manifest}").decode().splitlines():
            digest, path = line.split(maxsplit=1)
            assert path.startswith(CANDIDATE + "/") and ".." not in Path(path).parts
            assert hashlib.sha256(blob(reviewed, path)).hexdigest() == digest
            source_paths.add(path)
        changed = set(git("diff", "--name-only", base, reviewed, "--", CANDIDATE).decode().splitlines())
        assert len(source_paths) == expected and source_paths == changed
        manifest_counts[batch] = expected
        originals = [f"04-reviews/02-execution/batches/{batch}-execution-r01.md",
                     f"04-reviews/02-execution/batches/{batch}-planning-r01.md"]
        if batch == "B01":
            originals.append("04-reviews/02-execution/batches/B01-planning-r02.md")
        for path in [manifest, f"05-results/evidence/{batch}/README.md", *originals]:
            assert blob(checkpoint, f"{TASK}/{path}") == blob(SNAPSHOT, f"{TASK}/{path}") == (
                ROOT / TASK / path).read_bytes()
            preserved += 1
    result["historical_manifest_inputs_matched"] = manifest_counts
    result["checkpoint_identical_originals_and_evidence"] = preserved

    measures = {}
    for label, revision in (("baseline", GOVERNING), ("submitted", SNAPSHOT)):
        markdown = {path: len(blob(revision, path)) for path in entries(revision, CANDIDATE)
                    if path.endswith(".md")}
        operational = {path: size for path, size in markdown.items()
                       if not path.startswith(CANDIDATE + "/references/examples/")}
        measures[label] = {"entrypoint": markdown[CANDIDATE + "/SKILL.md"],
                           "operational_files": len(operational), "operational_bytes": sum(operational.values()),
                           "all_markdown_files": len(markdown), "all_markdown_bytes": sum(markdown.values())}
    result["source_bytes_not_behavioral_measures"] = measures

    companion = f"{TASK}/private-evidence/reviewer-workspaces/C05-final-task-definition"
    assert (ROOT / companion).is_dir() and not (ROOT / companion).is_symlink()
    assert not git("ls-files", "--stage", "--", companion)
    exclusion = git("check-ignore", "-v", companion).decode().strip()
    assert exclusion.startswith(".gitignore:8:private-evidence/")
    git("diff", "--check", SNAPSHOT, "--", TASK, CANDIDATE)
    result["own_companion_excluded_and_unindexed"] = True
    result["scoped_whitespace"] = "passed"
    result["d17_sha256"] = hashlib.sha256(blob(SNAPSHOT, f"{TASK}/02-context/D17-confidentiality-defaults/README.md")).hexdigest()
    result["verifier_sha256"] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    result["limits"] = ["No regression, fixtures, external actions or Git mutations executed",
                        "No unassigned private evidence accessed",
                        "Structure and identity do not establish authority, confidentiality or actor adherence",
                        "Live remote equality and hidden backend settings not independently verified"]
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
