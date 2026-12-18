"""Fresh B04 model-free verification; native canaries and model runs are separate."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

from verify_b02 import inventory


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--attempt", required=True)
    parser.add_argument("--batch", choices=("B04", "B06", "B07", "B08", "B09", "B10", "B11"), default="B04")
    parser.add_argument("--suite", choices=("transitions", "focused", "full", "skill", "static"), required=True)
    args = parser.parse_args()
    if not args.attempt.isalnum():
        raise ValueError("Attempt identity must be alphanumeric")
    task = Path(__file__).resolve().parent.parent
    root = task.parents[3]
    plugin = root / "plugins/general/agentic-execution"
    private = task / "private-evidence/execution-workspaces" / args.batch
    run = private / args.attempt
    run.mkdir(parents=True, exist_ok=False)
    sources = {rel: plugin / rel for rel in ("evals", "skills/agentic-execution", "codex")}
    before = {rel: inventory(path) for rel, path in sources.items()}
    launcher_inputs = {name: hashlib.sha256(Path(__file__).with_name(name).read_bytes()).hexdigest()
                       for name in ("launch_b05.py", "test_launch_b05.py")}
    copied = run / "source"
    for rel, source in sources.items():
        shutil.copytree(source, copied / rel, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "private-evidence"))
        if inventory(copied / rel) != before[rel]:
            raise ValueError("Verification copy mismatch")
    scratch = run / "tmp"
    scratch.mkdir()
    env = dict(os.environ, TMPDIR=str(scratch), GIT_CEILING_DIRECTORIES=str(private), PYTHONDONTWRITEBYTECODE="1")
    for key in ("AE_REPLAY_CONFIG", "PYTHONPATH"):
        env.pop(key, None)
    py = [sys.executable, "-B", "-m", "unittest"]
    if args.suite == "transitions":
        jobs = [("transitions", py + ["tests.test_semantic_transitions", "tests.test_startup_bounds", "tests.test_native_inactivity", "-v"], copied / "evals")]
    elif args.suite == "focused":
        jobs = [("recovery", py + ["tests.test_recovery_adapter", "tests.test_semantic_fault", "tests.test_semantic_transitions", "tests.test_native_recording", "tests.test_startup_bounds", "tests.test_native_inactivity", "tests.test_adapter", "-v"], copied / "evals")]
    elif args.suite == "full":
        jobs = [("evalkit", py + ["discover", "-s", ".", "-p", "test_*.py", "-v"], copied / "evals"),
                ("historical", py + ["tests.test_replay_compat.LegacyCompatibilityTests.test_legacy_scenarios_and_files_are_not_modified", "-v"], plugin / "evals"),
                ("adapter", py + ["discover", "-s", str(copied / "codex"), "-v"], copied),
                ("launcher", py + ["discover", "-s", str(task / "03-execution"), "-p", "test_launch_b05.py", "-v"], root)]
    elif args.suite == "skill":
        # These tests locate the repository's existing Prettier relative to their real source tree.
        jobs = [("skill", py + ["discover", "-s", str(plugin / "skills/agentic-execution/tests"), "-v"], plugin)]
    else:
        skill = plugin / "skills/agentic-execution"
        jobs = [("integration", py + ["discover", "-s", str(skill / "tests"), "-p", "test_skill_integration.py", "-v"], plugin),
                ("validator", [sys.executable, "-B", str(Path.home() / ".codex/skills/.system/skill-creator/scripts/quick_validate.py"), str(skill)], root),
                ("markdown", ["node", str(root / "node_modules/prettier/bin/prettier.cjs"), "--check", str(root / "README.md"),
                              str(root / "docs/agentic-execution/README.md"), str(root / "docs/agentic-execution/product-backlog.md"),
                              str(root / "docs/agentic-execution/v0.5/workflow.md"), str(skill / "SKILL.md"),
                              str(plugin / "evals/INFRASTRUCTURE.md"),
                              *map(str, sorted((skill / "references").rglob("*.md"))),
                              *map(str, sorted((plugin / "evals/experiments").rglob("*.md")))], root)]
    checks = []
    for name, command, cwd in jobs:
        with (run / (name + ".txt")).open("xb") as output:
            result = subprocess.run(command, cwd=cwd, env=env, stdout=output, stderr=subprocess.STDOUT)
        checks.append({"name": name, "command": command, "cwd": str(cwd), "exit": result.returncode})
    unchanged = all(inventory(source) == before[rel] == inventory(copied / rel) for rel, source in sources.items())
    unchanged = unchanged and all(hashlib.sha256(Path(__file__).with_name(name).read_bytes()).hexdigest() == digest
                                  for name, digest in launcher_inputs.items())
    record = {"inventory": before, "checks": checks, "source_and_copy_unchanged": unchanged,
              "python": sys.version, "runner_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              "inventory_helper_sha256": hashlib.sha256(Path(__file__).with_name("verify_b02.py").read_bytes()).hexdigest(),
              "launcher_inputs": launcher_inputs}
    with (run / "verification.json").open("x") as output:
        json.dump(record, output, indent=2)
        output.write("\n")
    print(json.dumps({"checks": checks, "source_and_copy_unchanged": unchanged}))
    return max([check["exit"] for check in checks] + [0 if unchanged else 2])


if __name__ == "__main__":
    raise SystemExit(main())
