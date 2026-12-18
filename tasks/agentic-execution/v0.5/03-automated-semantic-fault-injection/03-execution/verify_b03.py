"""Fresh B03 model-free checks with retained byte/mode inventories; no inference."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

from verify_b02 import inventory


def experiment_inventory(root):
    rows = {}
    for path in sorted(root.iterdir()):
        if path.name in ("private-evidence", "__pycache__"):
            continue
        if path.is_symlink():
            raise ValueError("Verification source contains a link")
        if path.is_file():
            rows[path.name] = {"sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                               "executable": bool(path.stat().st_mode & 0o100)}
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--attempt", required=True)
    parser.add_argument("--suite", choices=("focused", "skill", "full", "static"), required=True)
    args = parser.parse_args()
    if not args.attempt.isalnum():
        raise ValueError("Attempt identity must be alphanumeric")
    task = Path(__file__).resolve().parent.parent
    root = task.parents[3]
    plugin = root / "plugins/general/agentic-execution"
    documentation = ["README.md", "docs/agentic-execution/README.md",
                     "docs/agentic-execution/product-backlog.md", "docs/agentic-execution/v0.5/workflow.md",
                     "plugins/general/agentic-execution/plugin.json",
                     "plugins/general/agentic-execution/.claude-plugin/plugin.json",
                     ".agents/plugins/marketplace.json", ".claude-plugin/marketplace.json"]
    document_bytes = {rel: hashlib.sha256((root / rel).read_bytes()).hexdigest() for rel in documentation}
    private = task / "private-evidence/execution-workspaces/B03"
    run = private / args.attempt
    run.mkdir(parents=True, exist_ok=False)
    copied = run / "source"
    sources = {rel: plugin / rel for rel in ("evals", "skills/agentic-execution", "codex")}
    sources["old-experiment"] = root / "experiments/codex-compaction-hook"
    before = {}
    for rel, source in sources.items():
        before[rel] = experiment_inventory(source) if rel == "old-experiment" else inventory(source)
        shutil.copytree(source, copied / rel,
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo", "private-evidence"))
        if inventory(copied / rel) != before[rel]:
            raise ValueError("Verification copy mismatch")
    scratch = run / "tmp"
    scratch.mkdir()
    env = dict(os.environ, TMPDIR=str(scratch), GIT_CEILING_DIRECTORIES=str(private),
               PYTHONDONTWRITEBYTECODE="1")
    for key in ("AE_REPLAY_CONFIG", "PYTHONPATH"):
        env.pop(key, None)
    py = [sys.executable, "-B", "-m", "unittest"]
    skill = plugin / "skills/agentic-execution"
    if args.suite == "focused":
        jobs = [("records", py + ["discover", "-s", str(skill / "tests"), "-p", "test_discovery_records.py", "-v"], plugin)]
    elif args.suite == "skill":
        jobs = [("skill", py + ["discover", "-s", str(skill / "tests"), "-v"], plugin)]
    elif args.suite == "full":
        jobs = [("evalkit", py + ["discover", "-s", ".", "-p", "test_*.py", "-v"], copied / "evals"),
                ("historical", py + ["tests.test_replay_compat.LegacyCompatibilityTests.test_legacy_scenarios_and_files_are_not_modified", "-v"], plugin / "evals"),
                ("adapter", py + ["discover", "-s", str(copied / "codex"), "-v"], copied),
                ("experiment", py + ["discover", "-s", ".", "-p", "test_experiment.py", "-v"], copied / "old-experiment")]
        (copied / "old-experiment/private-evidence").mkdir()
    else:
        jobs = [("integration", py + ["discover", "-s", str(skill / "tests"), "-p", "test_skill_integration.py", "-v"], plugin),
                ("validator", [sys.executable, "-B", str(Path.home() / ".codex/skills/.system/skill-creator/scripts/quick_validate.py"), str(skill)], root)]
        files = [root / "README.md", root / "docs/agentic-execution/product-backlog.md",
                 root / "docs/agentic-execution/v0.5/workflow.md", skill / "SKILL.md",
                 *sorted((skill / "references").rglob("*.md"))]
        jobs.append(("markdown", ["node", str(root / "node_modules/prettier/bin/prettier.cjs"), "--check", *map(str, files)], root))
    checks = []
    for name, command, cwd in jobs:
        with (run / (name + ".txt")).open("xb") as output:
            result = subprocess.run(command, cwd=cwd, env=env, stdout=output, stderr=subprocess.STDOUT)
        checks.append({"name": name, "command": command, "cwd": str(cwd), "exit": result.returncode})
    unchanged = True
    for rel, source in sources.items():
        current = experiment_inventory(source) if rel == "old-experiment" else inventory(source)
        copy_now = inventory(copied / rel)
        unchanged = unchanged and current == before[rel] == copy_now
    document_unchanged = all(hashlib.sha256((root / rel).read_bytes()).hexdigest() == sha
                             for rel, sha in document_bytes.items())
    record = {"inventory": before, "checks": checks, "source_and_copy_unchanged": unchanged,
              "documentation": document_bytes, "documentation_unchanged": document_unchanged,
              "python": sys.version, "runner_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              "inventory_helper_sha256": hashlib.sha256(Path(__file__).with_name("verify_b02.py").read_bytes()).hexdigest()}
    with (run / "verification.json").open("x") as output:
        json.dump(record, output, indent=2)
        output.write("\n")
    print(json.dumps({"checks": checks, "source_and_copy_unchanged": unchanged,
                      "documentation_unchanged": document_unchanged}))
    return max([check["exit"] for check in checks] + [0 if unchanged and document_unchanged else 2])


if __name__ == "__main__":
    raise SystemExit(main())
