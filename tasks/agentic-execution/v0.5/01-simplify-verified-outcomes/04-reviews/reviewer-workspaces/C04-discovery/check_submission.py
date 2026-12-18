"""Read-only C04 submission checks; no fixtures, lifecycle writes or evaluation."""

import hashlib
import json
from pathlib import Path
import subprocess
import sys

WORKSPACE = Path(__file__).resolve().parent
TASK = WORKSPACE.parents[2]
REPO = WORKSPACE.parents[6]
TASK_PATH = TASK.relative_to(REPO).as_posix()
SNAPSHOT = "c90913b445f015e2c7b7e1ead51138d028bf0713"
GOVERNING = "99bc92ff02bd5da78ea4dcb134dd99d0cef0df83"
C03 = "87cf4a7d5d94129b5fdbede54663e2eb483d285a"
CHECKPOINT = "9a45346d2bb9028b8838031f2f74421d56ff5d5c"
CANONICAL = "plugins/general/agentic-execution/skills/agentic-execution"
INSTALLED = ".agents/skills/agentic-execution"
sys.path.insert(0, str(REPO / INSTALLED / "scripts"))
from common import documents, records


def git(*arguments):
    return subprocess.run(
        ["git", "--no-optional-locks", *arguments],
        cwd=REPO, check=True, capture_output=True,
    ).stdout


def frozen(relative):
    return git("show", f"{SNAPSHOT}:{TASK_PATH}/{relative}")


def main():
    facts = {"snapshot": SNAPSHOT, "governing": GOVERNING}
    trees = git("rev-parse", f"{GOVERNING}:{CANONICAL}",
                f"{SNAPSHOT}:{INSTALLED}", f"{SNAPSHOT}:{CANONICAL}").decode().splitlines()
    assert trees[0] == trees[1]
    git("diff", "--exit-code", SNAPSHOT, "--", INSTALLED, CANONICAL, "AGENTS.md")
    git("diff", "--exit-code", CHECKPOINT, SNAPSHOT, "--", INSTALLED, CANONICAL,
        f"{TASK_PATH}/04-reviews", f"{TASK_PATH}/05-results")
    facts["trees"] = {"governing_and_installed": trees[0], "candidate": trees[2]}

    expected = {"O01": [], "O02": ["O01"], "O03": ["O01", "O02"],
                "O04": ["O01", "O02", "O03"]}
    facts["documents"] = {}
    # Coverage reads the counterpart from disk: establish its frozen bytes first.
    for kind in ("brief", "plan"):
        relative = f"01-task/task-{kind}.md"
        assert (TASK / relative).read_bytes() == frozen(relative)
    for kind in ("brief", "plan"):
        data = frozen(f"01-task/task-{kind}.md")
        doc, fields, objectives, _, _ = documents.parse(data, kind)
        coverage = documents.coverage(TASK, kind, data)
        dependencies = {key: sorted(value) for key, value in
                        documents.local_dependencies(doc, objectives).items()}
        assert dependencies == expected
        assert coverage["missing_required_content"] == []
        assert coverage["missing_local_dependencies"] == []
        assert coverage["counterpart"]["status"] == "read"
        assert coverage["counterpart"]["gaps"] == []
        facts["documents"][kind] = {
            "status": fields["Status"], "dependencies": dependencies,
            "coverage": coverage,
        }

    facts["histories"] = {}
    for kind, count in (("human", 21), ("agentic", 14), ("ledger", 87), ("risk", 3)):
        relative = records.spec(kind)[3]
        submitted = frozen(relative)
        live = (TASK / relative).read_bytes()
        submitted_doc, submitted_records, _ = records.parse(submitted, kind)
        live_doc, live_records, _ = records.parse(live, kind)
        marker = records.spec(kind)[2]
        submitted_history = submitted[submitted_doc.section(marker, 2).start:]
        live_history = live[live_doc.section(marker, 2).start:]
        assert len(submitted_records) == count
        assert live_history.startswith(submitted_history)
        if kind == "risk":
            assert live == submitted
        facts["histories"][kind] = {"submitted": count, "live": len(live_records),
                                  "submitted_history_bytes_preserved": True}

    for relative in ("01-task/request.md", "02-context/index.md",
                     "02-context/D00-initial-discovery/plan.md",
                     "02-context/D00-initial-discovery/C04-storage-orientation.md",
                     "03-execution/execution-plan.md"):
        assert (TASK / relative).read_bytes() == frozen(relative)
    git("diff", "--exit-code", C03, SNAPSHOT, "--", f"{TASK_PATH}/risk-tripwires.md",
        f":(glob){TASK_PATH}/02-context/D[0-9][0-9]-*/README.md")
    facts["retained_reports_and_risks_unchanged_from_C03"] = True

    evidence = "04-reviews/reviewer-workspaces/batch-B03/"
    hashes = {
        "check_execution_r01.py": "ba4ca621d6e7b6b241efb4a17afdf075d3ff4a41bef9ac0bafd949edef7af14e",
        "execution-r01-a02-tests.log": "dbd22ec72db3471fce02149a928297fe0a86589c5dd87793602a6e607091df6e",
        "execution-r01-a02-checks.json": "36a11767f4291a0b869d9bf2a33a6e14aa7f14064f31a8d2af6344681c89730a",
    }
    for relative, expected_hash in hashes.items():
        assert hashlib.sha256(frozen(evidence + relative)).hexdigest() == expected_hash
    result = json.loads(frozen(evidence + "execution-r01-a02-checks.json"))
    assert result["status"] == "passed" and result["tests_run"] == 56
    assert result["failures"] == result["errors"] == 0 and result["skipped"] == []
    facts["retained_B03_evidence"] = {"sha256": hashes, "reported_tests": 56,
                                      "tests_rerun_in_C04": False}
    facts["checker_sha256"] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    print(json.dumps({"status": "passed", "facts": facts,
                      "limits": ["Structural and retained-byte checks, not semantic acceptance",
                                 "No other private evidence, remote/backend checks or evaluation"]},
                     indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
