"""Read-only exact-input and evidence-applicability checks for B06 Execution.

Run from the repository root with the existing interpreter and -B. The output
establishes mechanical identities, not semantic audit or gate acceptance.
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
SNAPSHOT = "66aa4ff29d67179e78ef671e53c5f70164f074f3"
GOVERNING = "99bc92ff02bd5da78ea4dcb134dd99d0cef0df83"
PLANNING = "e6bc152402fe58b20f9a18e6b1f0c0fcf706cc6e"
C05 = "66886eceb0e97aa525d64504e5467b360b63afd7"
HISTORY = {
    "B01": ("5f50289a1072c894a9bd8da08effa759ae0f8bf6", "444b5f2153e9603f9696a787b7f50cdd478151e4"),
    "B02": ("cc31e2111ea1f9257dbf5db708f07ff72be53db3", "6066ac705f0a87eaa741361beb83653b649fd267"),
    "B03": ("143d4d159c397804899b12302594cc6967e9bade", "9a45346d2bb9028b8838031f2f74421d56ff5d5c"),
    "B04": ("562148cd5f79eaaec2d06f80d3c0657235528142", "8d120913b7a539007f508be557f88556765ca3ec"),
    "B05": ("84e51a42ccf66cc9ebf4770abb67caa117699395", "68e7d29ca2080163c87d6170b2b747806b55006e"),
}

sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / INSTALLED / "scripts"))
from common import documents, records  # noqa: E402
from common.markdown import Markdown, metadata  # noqa: E402


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, check=True,
                          capture_output=True).stdout


def blob(revision, path):
    return git("show", f"{revision}:{path}")


def paths(revision, prefix):
    return {p.decode() for p in git("ls-tree", "-rz", "--name-only", revision,
                                   "--", prefix).split(b"\0") if p}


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


def main():
    result = {"round": "B06-execution-r01", "snapshot": SNAPSHOT,
              "governing": GOVERNING}
    for path in ("01-task/task-brief.md", "01-task/task-plan.md", "01-task/request.md",
                 "human-decisions.md", "agentic-decisions.md", "risk-tripwires.md"):
        unchanged(f"{TASK}/{path}", SNAPSHOT, PLANNING)
    unchanged(f"{TASK}/03-execution/execution-plan.md", SNAPSHOT)
    unchanged(f"{TASK}/05-results/evidence/B06/README.md", SNAPSHOT)
    histories = {}
    for kind, path, count in (("human", "human-decisions.md", 28),
                              ("agentic", "agentic-decisions.md", 18),
                              ("risk", "risk-tripwires.md", 3),
                              ("ledger", "task-ledger.md", 124)):
        submitted = blob(SNAPSHOT, f"{TASK}/{path}")
        doc, entries, _ = records.parse(submitted, kind)
        live, actual, _ = records.parse((ROOT / TASK / path).read_bytes(), kind)
        require(len(entries) == count, f"Wrong submitted {kind} count")
        for identity, entry in entries.items():
            require(doc.record(entry.heading) == live.record(actual[identity].heading),
                    f"Changed submitted record: {identity}")
        if kind == "ledger":
            require(live.data[live.section("Events", 2).start:].startswith(
                doc.data[doc.section("Events", 2).start:]), "Changed event prefix")
        histories[kind] = {"submitted": count, "live": len(actual)}
    unchanged(f"{TASK}/risk-tripwires.md", C05)
    result["histories"] = histories

    historical = {}
    for batch, (reviewed, checkpoint) in HISTORY.items():
        git("merge-base", "--is-ancestor", checkpoint, SNAPSHOT)
        manifest = f"{TASK}/05-results/evidence/{batch}/source-inputs.sha256"
        source = unchanged(manifest, SNAPSHOT, checkpoint, reviewed)
        entries = [line.split(maxsplit=1) for line in source.decode().splitlines()]
        require(len(entries) == len({p for _, p in entries}), "Duplicate manifest path")
        for expected, path in entries:
            require(digest(blob(reviewed, path)) == expected, f"Historical input: {path}")
            if batch == "B05":
                require(digest(unchanged(path, SNAPSHOT, checkpoint, reviewed)) == expected,
                        f"Current manifest input: {path}")
        for suffix in (f"05-results/evidence/{batch}/README.md",
                       f"04-reviews/02-execution/batches/{batch}-execution-r01.md"):
            unchanged(f"{TASK}/{suffix}", SNAPSHOT, checkpoint)
        historical[batch] = {"manifest_inputs": len(entries), "checkpoint": checkpoint}
    current_paths = paths(SNAPSHOT, SKILL)
    manifest_data = unchanged(f"{TASK}/05-results/evidence/B05/source-inputs.sha256",
                              SNAPSHOT, HISTORY["B05"][1])
    require({p for _, p in (line.split(maxsplit=1) for line in
                            manifest_data.decode().splitlines())} == current_paths,
            "Source manifest does not cover complete candidate")
    tree = git("rev-parse", f"{SNAPSHOT}:{SKILL}").decode().strip()
    require(tree == "bb1d03abdf9914cf6be053ffecacd0f16860cdef", "Candidate tree changed")
    result["candidate"] = {"tree": tree, "inputs": len(current_paths),
                           "manifest_sha256": digest(manifest_data)}
    repo_data = unchanged(f"{TASK}/05-results/evidence/B05/repository-inputs.sha256",
                          SNAPSHOT, *HISTORY["B05"])
    repo_entries = [line.split(maxsplit=1) for line in repo_data.decode().splitlines()]
    for expected, path in repo_entries:
        require(digest(unchanged(path, SNAPSHOT, *HISTORY["B05"])) == expected,
                f"Changed repository input: {path}")
    result["repository_manifest"] = {"inputs": len(repo_entries), "sha256": digest(repo_data)}
    result["historical_preservation"] = historical
    installed = paths(GOVERNING, INSTALLED)
    require(installed == paths(SNAPSHOT, INSTALLED), "Governing tree coverage changed")
    for path in installed:
        unchanged(path, GOVERNING, SNAPSHOT)
    result["installed_governing_inputs"] = len(installed)

    paired = {}
    for kind in ("brief", "plan"):
        data = blob(SNAPSHOT, f"{TASK}/01-task/task-{kind}.md")
        coverage = documents.coverage(ROOT / TASK, kind, data)
        require(not coverage["missing_required_content"] and not coverage["missing_local_dependencies"]
                and not coverage["counterpart"]["gaps"], f"Definition structure: {kind}")
        doc, _, objectives, tools, _ = documents.parse(data, kind)
        paired[kind] = {"objectives": list(objectives), "tools": list(tools),
                        "dependencies": {i: sorted(v) for i, v in
                                         documents.local_dependencies(doc, objectives).items()}}
    result["definition_structure"] = paired
    plan = Markdown(blob(SNAPSHOT, f"{TASK}/03-execution/execution-plan.md"))
    current = plan.section("Current Batch", 2)
    headings = [h for h in plan.headings if current.body_start <= h.start < current.stop]
    require([h.title for h in headings if h.level == 3] ==
            ["B06 | Consolidated Complete-Skill Audit and Candidate Preservation"], "Wrong Current")
    steps = [h for h in headings if h.level == 4]
    require([h.title for h in steps] == ["E18 | Establish Complete Audited Candidate Readiness"],
            "Wrong current Step")
    fields, _ = metadata(plan.content(steps[0]))
    require({"Status", "Inputs", "Action", "Correction", "Completion", "Evidence", "Mapping"}
            <= fields.keys(), "Missing E18 field")
    require("pending" in fields["Status"], "E18 claims audit acceptance")
    result["current_structure"] = {"batch": "B06", "step": "E18", "status": fields["Status"]}
    original = unchanged(f"{TASK}/04-reviews/02-execution/batches/B06-planning-r01.md", SNAPSHOT)
    require(digest(original) == "abfc289f83da4d41e64c0a1230df2287c4b1c73fd65824c4aa8099dc2e270530",
            "Planning original changed")
    independent = unchanged(f"{TASK}/04-reviews/reviewer-workspaces/batch-B05/execution-r01-verification.md",
                            SNAPSHOT, HISTORY["B05"][1])
    require(digest(independent) == "24ea8a1372967c136b8a4c7b043f305de133491bdc8ef859d2718652e4305017",
            "B05 independent evidence changed")
    result["preserved_originals"] = {"B06_planning_sha256": digest(original),
                                     "B05_independent_evidence_sha256": digest(independent)}
    measured = lambda revision: {p for p in paths(revision, SKILL) if p.endswith(".md")
                                 and not p.startswith(SKILL + "/references/examples/")}
    baseline = measured(GOVERNING)
    require(baseline == measured(SNAPSHOT) and len(baseline) == 38, "Metric scope changed")
    sizes = (sum(len(blob(GOVERNING, p)) for p in baseline),
             sum(len(blob(SNAPSHOT, p)) for p in baseline),
             len(blob(SNAPSHOT, SKILL + "/SKILL.md")))
    require(sizes == (274269, 272888, 8976), "Source byte criteria changed")
    result["source_bytes"] = {"paths": 38, "baseline": sizes[0],
                              "candidate": sizes[1], "entrypoint": sizes[2]}
    methods = 0
    modules = 0
    for path in current_paths:
        if path.startswith(SKILL + "/tests/test_") and path.endswith(".py"):
            modules += 1
            methods += sum(isinstance(n, ast.FunctionDef) and n.name.startswith("test_")
                           for n in ast.walk(ast.parse(blob(SNAPSHOT, path))))
    result["static_test_inventory"] = {"modules": modules, "methods": methods}
    result["limits"] = "Read-only mechanical checks; no test run, semantic verdict, remote query or Git mutation."
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
