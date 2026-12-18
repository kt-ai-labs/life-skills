"""Read-only identity and prerequisite checks for B06-planning-r01.

Run from the repository root with the existing Python interpreter and -B.
This verifies mechanical evidence applicability, not audit or gate acceptance.
"""

import ast
import hashlib
import json
from pathlib import Path
import subprocess
import sys


ROOT = Path.cwd()
TASK = "tasks/agentic-execution/v0.5/01-simplify-verified-outcomes"
SKILL = "plugins/general/agentic-execution/skills/agentic-execution"
INSTALLED = ".agents/skills/agentic-execution"
SNAPSHOT = "e6bc152402fe58b20f9a18e6b1f0c0fcf706cc6e"
GOVERNING = "99bc92ff02bd5da78ea4dcb134dd99d0cef0df83"
B05_SNAPSHOT = "84e51a42ccf66cc9ebf4770abb67caa117699395"
B05_CHECKPOINT = "68e7d29ca2080163c87d6170b2b747806b55006e"
C05_SNAPSHOT = "66886eceb0e97aa525d64504e5467b360b63afd7"
HISTORY = {
    "B01": ("5f50289a1072c894a9bd8da08effa759ae0f8bf6", "444b5f2153e9603f9696a787b7f50cdd478151e4", "772d94f2676c8cc7013e22f48afe083b47a154d8"),
    "B02": ("cc31e2111ea1f9257dbf5db708f07ff72be53db3", "6066ac705f0a87eaa741361beb83653b649fd267", "98ea4e32b690374eb19c176004808c91f961978f"),
    "B03": ("143d4d159c397804899b12302594cc6967e9bade", "9a45346d2bb9028b8838031f2f74421d56ff5d5c", "4de56d7a1c85a422c1a3f30e59181b7c290f924c"),
    "B04": ("562148cd5f79eaaec2d06f80d3c0657235528142", "8d120913b7a539007f508be557f88556765ca3ec", "b348ecaefdcbe2b276059d72b0ca33656a52d0ed"),
}

sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / INSTALLED / "scripts"))
from common import documents, records  # noqa: E402
from common.markdown import Markdown, metadata  # noqa: E402


def git(*arguments):
    return subprocess.run(
        ["git", *arguments], cwd=ROOT, check=True, stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    ).stdout


def blob(revision, path):
    return git("show", f"{revision}:{path}")


def paths(revision, prefix):
    return {p.decode() for p in git("ls-tree", "-rz", "--name-only", revision, "--", prefix).split(b"\0") if p}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def unchanged(path, *revisions):
    data = (ROOT / path).read_bytes()
    for revision in revisions:
        require(data == blob(revision, path), f"Changed input: {path} at {revision}")
    return data


def manifest(path, revision):
    data = unchanged(path, SNAPSHOT, B05_CHECKPOINT, revision) if revision == B05_SNAPSHOT else unchanged(path, SNAPSHOT)
    entries = [line.split(maxsplit=1) for line in data.decode().splitlines()]
    require(len(entries) == len({path for _, path in entries}), f"Duplicate manifest entry: {path}")
    for expected, source in entries:
        require(digest(blob(revision, source)) == expected, f"Historical manifest mismatch: {source}")
        if revision == B05_SNAPSHOT:
            require(digest(unchanged(source, SNAPSHOT, revision, B05_CHECKPOINT)) == expected, f"Live manifest mismatch: {source}")
    return entries, digest(data)


def main():
    result = {"scope": "B06-planning-r01", "snapshot": SNAPSHOT, "governing": GOVERNING}
    candidate = paths(SNAPSHOT, SKILL)
    source_entries, source_digest = manifest(f"{TASK}/05-results/evidence/B05/source-inputs.sha256", B05_SNAPSHOT)
    repository_entries, repository_digest = manifest(f"{TASK}/05-results/evidence/B05/repository-inputs.sha256", B05_SNAPSHOT)
    require(len(candidate) == len(source_entries) == 115, "Canonical input count differs")
    require({path for _, path in source_entries} == candidate, "Source manifest is not the complete canonical tree")
    require(len(repository_entries) == 10, "Repository input count differs")
    tree = git("rev-parse", f"{SNAPSHOT}:{SKILL}").decode().strip()
    require(tree == git("rev-parse", f"{B05_SNAPSHOT}:{SKILL}").decode().strip(), "Candidate tree changed since B05")
    result["candidate"] = {"tree": tree, "canonical_inputs": 115, "repository_inputs": 10,
                           "source_manifest_sha256": source_digest, "repository_manifest_sha256": repository_digest}

    installed = paths(GOVERNING, INSTALLED)
    require(len(installed) == 99 and installed == paths(SNAPSHOT, INSTALLED), "Installed governing inventory differs")
    for path in installed:
        unchanged(path, GOVERNING, SNAPSHOT)
    result["installed_governing_files"] = len(installed)

    frozen = ["01-task/task-brief.md", "01-task/task-plan.md", "01-task/request.md",
              "human-decisions.md", "agentic-decisions.md", "risk-tripwires.md", "03-execution/execution-plan.md"]
    for path in frozen:
        unchanged(f"{TASK}/{path}", SNAPSHOT)
    histories = {}
    for kind, path, count in [("human", "human-decisions.md", 28), ("agentic", "agentic-decisions.md", 18),
                              ("risk", "risk-tripwires.md", 3), ("ledger", "task-ledger.md", 121)]:
        submitted = blob(SNAPSHOT, f"{TASK}/{path}")
        submitted_doc, submitted_records, _ = records.parse(submitted, kind)
        live_doc, live_records, _ = records.parse((ROOT / TASK / path).read_bytes(), kind)
        require(len(submitted_records) == count, f"Submitted history count differs: {kind}")
        for identity, record in submitted_records.items():
            require(submitted_doc.record(record.heading) == live_doc.record(live_records[identity].heading), f"Changed submitted record: {identity}")
        if kind == "ledger":
            start = submitted_doc.section("Events", 2).start
            live_start = live_doc.section("Events", 2).start
            require(live_doc.data[live_start:].startswith(submitted[start:]), "Submitted Ledger event bytes changed")
        histories[kind] = {"submitted": count, "live": len(live_records)}
    unchanged(f"{TASK}/risk-tripwires.md", C05_SNAPSHOT)
    result["histories"] = histories

    paired = {}
    for kind in ("brief", "plan"):
        data = blob(SNAPSHOT, f"{TASK}/01-task/task-{kind}.md")
        coverage = documents.coverage(ROOT / TASK, kind, data)
        require(not coverage["missing_required_content"] and not coverage["missing_local_dependencies"] and
                coverage["counterpart"]["status"] == "read" and not coverage["counterpart"]["gaps"], f"Definition coverage gap: {kind}")
        doc, _, objectives, tools, _ = documents.parse(data, kind)
        require(list(objectives) == ["O01", "O02", "O03", "O04"], f"Objective identity mismatch: {kind}")
        paired[kind] = {"dependencies": {i: sorted(v) for i, v in documents.local_dependencies(doc, objectives).items()}, "tools": list(tools)}
    result["definition_structure"] = paired

    plan_doc = Markdown(blob(SNAPSHOT, f"{TASK}/03-execution/execution-plan.md"))
    current = plan_doc.section("Current Batch", 2)
    current_headings = [h for h in plan_doc.headings if current.body_start <= h.start < current.stop]
    require([h.title for h in current_headings if h.level == 3] == ["B06 | Consolidated Complete-Skill Audit and Candidate Preservation"], "Current Batch differs")
    steps = [h for h in current_headings if h.level == 4]
    require([h.title for h in steps] == ["E18 | Establish Complete Audited Candidate Readiness"], "Current Step differs")
    fields, _ = metadata(plan_doc.content(steps[0]))
    require({"Status", "Inputs", "Action", "Correction", "Completion", "Evidence", "Mapping"} <= fields.keys(), "E18 field missing")
    require(fields["Status"].startswith("Not started"), "E18 incorrectly claims execution")
    result["current"] = {"batch": "B06", "steps": ["E18"], "required_step_fields": "present"}

    historical = {}
    for batch, (reviewed, checkpoint, planning) in HISTORY.items():
        git("merge-base", "--is-ancestor", checkpoint, SNAPSHOT)
        entries, _ = manifest(f"{TASK}/05-results/evidence/{batch}/source-inputs.sha256", reviewed)
        changes = {p.decode() for p in git("diff", "--name-only", "-z", planning, reviewed, "--", SKILL).split(b"\0") if p}
        require(changes == {path for _, path in entries}, f"Historical changed-set mismatch: {batch}")
        for suffix in (f"05-results/evidence/{batch}/README.md", f"05-results/evidence/{batch}/source-inputs.sha256",
                       f"04-reviews/02-execution/batches/{batch}-execution-r01.md"):
            unchanged(f"{TASK}/{suffix}", checkpoint, SNAPSHOT)
        historical[batch] = len(entries)
    git("merge-base", "--is-ancestor", B05_CHECKPOINT, SNAPSHOT)
    for suffix in ("04-reviews/02-execution/batches/B05-execution-r01.md", "05-results/evidence/B05/README.md",
                   "04-reviews/reviewer-workspaces/batch-B05/execution-r01-verification.md"):
        unchanged(f"{TASK}/{suffix}", B05_CHECKPOINT, SNAPSHOT)
    result["historical_manifest_entries"] = historical
    result["accepted_preservation_inputs"] = "unchanged; all five checkpoints are ancestors"

    def operational(revision):
        return {path.removeprefix(SKILL + "/"): path for path in paths(revision, SKILL)
                if path.endswith(".md") and not path.startswith(SKILL + "/references/examples/")}

    baseline, actual = operational(GOVERNING), operational(SNAPSHOT)
    require(baseline.keys() == actual.keys() and len(actual) == 38, "Operational measurement path scope differs")
    baseline_bytes = sum(len(blob(GOVERNING, path)) for path in baseline.values())
    actual_bytes = sum(len(blob(SNAPSHOT, path)) for path in actual.values())
    entrypoint_bytes = len(blob(SNAPSHOT, SKILL + "/SKILL.md"))
    require((baseline_bytes, actual_bytes, entrypoint_bytes) == (274269, 272888, 8976), "Source criteria identity differs")
    result["source_bytes"] = {"paths": 38, "baseline": baseline_bytes, "candidate": actual_bytes, "entrypoint": entrypoint_bytes}

    for path in ("package.json", "package-lock.json", "pyproject.toml", ".prettierignore"):
        unchanged(path, SNAPSHOT, B05_SNAPSHOT)
    for path in ("plugins/general/agentic-execution/plugin.json", "plugins/general/agentic-execution/.claude-plugin/plugin.json"):
        item = json.loads(blob(SNAPSHOT, path))
        require(item["name"] == "agentic-execution" and item["version"] == "0.5.0" and item["license"] == "MIT", f"Package identity mismatch: {path}")
    for path in (".agents/plugins/marketplace.json", ".claude-plugin/marketplace.json"):
        item = json.loads(blob(SNAPSHOT, path))
        require(len([p for p in item["plugins"] if p["name"] == "agentic-execution"]) == 1, f"Registration mismatch: {path}")
    test_counts = {}
    for path in sorted(candidate):
        if path.startswith(SKILL + "/tests/test_") and path.endswith(".py"):
            tree = ast.parse(blob(SNAPSHOT, path))
            test_counts[Path(path).name] = sum(isinstance(node, ast.FunctionDef) and node.name.startswith("test_") for node in ast.walk(tree))
    result["test_source_inventory"] = {"methods": sum(test_counts.values()), "modules": test_counts, "not_runtime_execution": True}
    result["tools"] = {"python": sys.version.split()[0], "node": subprocess.run(["node", "--version"], check=True, capture_output=True, text=True).stdout.strip(),
                       "prettier": json.loads((ROOT / "node_modules/prettier/package.json").read_text())["version"]}
    result["limits"] = "Mechanical applicability only; no regression, empirical evaluation, remote query, Git mutation or implementation/audit acceptance."
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
