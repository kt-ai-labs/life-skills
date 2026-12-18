"""Byte/mode-verified isolated model-free B02 tests; never invokes a native model."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys


def inventory(root):
    rows = {}
    for path in sorted(root.rglob("*")):
        if "__pycache__" in path.parts or path.suffix in (".pyc", ".pyo"):
            continue
        if path.is_symlink():
            raise ValueError("Verification source contains a link")
        if path.is_file():
            rows[path.relative_to(root).as_posix()] = {
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                "executable": bool(path.stat().st_mode & 0o100)}
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--attempt", required=True)
    parser.add_argument("--suite", choices=("component", "full", "adapter", "skill"), required=True)
    args = parser.parse_args()
    if not args.attempt.isalnum():
        raise ValueError("Attempt identity must be alphanumeric")
    task = Path(__file__).resolve().parent.parent
    plugin = task.parents[3] / "plugins/general/agentic-execution"
    private = task / "private-evidence/execution-workspaces/B02"
    run = private / args.attempt
    run.mkdir(parents=True, exist_ok=False)
    copied = run / "source"
    before = {}
    for rel in ("evals", "skills/agentic-execution", "codex"):
        before[rel] = inventory(plugin / rel)
        shutil.copytree(plugin / rel, copied / rel, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo"))
        if inventory(copied / rel) != before[rel]:
            raise ValueError("Verification copy mismatch")
    scratch = run / "tmp"
    scratch.mkdir()
    env = dict(os.environ, TMPDIR=str(scratch), GIT_CEILING_DIRECTORIES=str(private), PYTHONDONTWRITEBYTECODE="1")
    for key in ("AE_REPLAY_CONFIG", "PYTHONPATH"):
        env.pop(key, None)
    if args.suite == "component":
        command = [sys.executable, "-B", "-m", "unittest", "tests.test_recovery_adapter", "tests.test_snapshot", "-v"]
    elif args.suite == "adapter":
        command = [sys.executable, "-B", "-m", "unittest", "discover", "-s", str(copied / "codex"), "-v"]
    elif args.suite == "skill":
        # These tests deliberately locate the existing repository-local Prettier.
        command = [sys.executable, "-B", "-m", "unittest", "discover", "-s", str(plugin / "skills/agentic-execution/tests"), "-v"]
    else:
        command = [sys.executable, "-B", "-m", "unittest", "discover", "-s", ".", "-p", "test_*.py", "-v"]
    cwd = copied if args.suite in ("adapter", "skill") else copied / "evals"
    if args.suite == "skill":
        cwd = plugin
    with (run / "tests.txt").open("xb") as output:
        result = subprocess.run(command, cwd=cwd, env=env, stdout=output, stderr=subprocess.STDOUT)
    checks = [{"command": command, "cwd": str(cwd), "exit": result.returncode}]
    if args.suite == "full":
        command = [sys.executable, "-B", "-m", "unittest",
                   "tests.test_replay_compat.LegacyCompatibilityTests.test_legacy_scenarios_and_files_are_not_modified", "-v"]
        with (run / "historical.txt").open("xb") as output:
            result = subprocess.run(command, cwd=plugin / "evals", env=env, stdout=output, stderr=subprocess.STDOUT)
        checks.append({"command": command, "cwd": str(plugin / "evals"), "exit": result.returncode})
        command = [sys.executable, "-B", "-m", "unittest", "discover", "-s", str(copied / "codex"), "-v"]
        with (run / "adapter.txt").open("xb") as output:
            result = subprocess.run(command, cwd=copied, env=env, stdout=output, stderr=subprocess.STDOUT)
        checks.append({"command": command, "cwd": str(copied), "exit": result.returncode})
    unchanged = all(inventory(plugin / rel) == rows == inventory(copied / rel) for rel, rows in before.items())
    record = {"source": str(plugin), "copy": str(copied), "inventory": before, "checks": checks,
              "source_and_copy_unchanged": unchanged, "python": sys.version, "git_ceiling": str(private),
              "runner_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    with (run / "verification.json").open("x") as output:
        json.dump(record, output, indent=2)
        output.write("\n")
    print(json.dumps({"checks": checks, "source_and_copy_unchanged": unchanged}))
    return max([check["exit"] for check in checks] + [0 if unchanged else 2])


if __name__ == "__main__":
    raise SystemExit(main())
