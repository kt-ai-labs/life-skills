"""Run unchanged EvalKit tests with isolated Git discovery in Task-private storage."""

import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys


def inventory(root):
    files = {}
    for path in sorted(root.rglob("*")):
        if "__pycache__" in path.parts or path.suffix == ".pyc":
            continue
        if path.is_symlink():
            raise ValueError("Verification source must not contain links")
        if path.is_file():
            files[path.relative_to(root).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return files


def main():
    task = Path(__file__).resolve().parent.parent
    repo = task.parents[3]
    source = repo / "plugins/general/agentic-execution/evals"
    private = task / "private-evidence/execution-workspaces/B01"
    copy = private / "verification-source-r03/evals"
    if copy.exists():
        raise ValueError("Verification destination already exists; retain the earlier attempt")
    original = inventory(source)
    shutil.copytree(source, copy, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    if inventory(copy) != original:
        raise ValueError("Verification copy differs from source")
    skill = source.parent / "skills/agentic-execution"
    skill_copy = copy.parent / "skills/agentic-execution"
    skill_original = inventory(skill)
    shutil.copytree(skill, skill_copy, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    if inventory(skill_copy) != skill_original:
        raise ValueError("Sibling Skill verification copy differs from source")
    scratch = private / "isolated-test-tmp-r03"
    scratch.mkdir()
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", TMPDIR=str(scratch),
               GIT_CEILING_DIRECTORIES=str(private))
    env.pop("AE_REPLAY_CONFIG", None)
    env.pop("PYTHONPATH", None)
    command = [sys.executable, "-B", "-m", "unittest", "discover", "-s", ".", "-p", "test_*.py", "-v"]
    with (private / "evalkit-full-r03.txt").open("xb") as output:
        result = subprocess.run(command, cwd=copy, env=env, stdout=output, stderr=subprocess.STDOUT)
    # The copied suite cannot compare historical Git files; run that check against the actual checkout.
    legacy_command = [sys.executable, "-B", "-m", "unittest",
                      "tests.test_replay_compat.LegacyCompatibilityTests.test_legacy_scenarios_and_files_are_not_modified", "-v"]
    with (private / "legacy-git-r03.txt").open("xb") as output:
        legacy = subprocess.run(legacy_command, cwd=source, env=env, stdout=output, stderr=subprocess.STDOUT)
    unchanged = (inventory(source) == original and inventory(copy) == original
                 and inventory(skill) == skill_original and inventory(skill_copy) == skill_original)
    record = {"source": str(source), "copy": str(copy), "file_sha256": original,
              "command": command, "cwd": str(copy), "git_ceiling": str(private),
              "skill_source": str(skill), "skill_copy": str(skill_copy), "skill_file_sha256": skill_original,
              "legacy_command": legacy_command, "legacy_cwd": str(source), "legacy_exit_code": legacy.returncode,
              "exit_code": result.returncode, "source_and_copy_unchanged": unchanged}
    with (private / "verification-r03.json").open("x") as output:
        json.dump(record, output, indent=2)
        output.write("\n")
    print(json.dumps({"tests_exit_code": result.returncode, "legacy_exit_code": legacy.returncode, "files": len(original),
                      "source_and_copy_unchanged": unchanged}))
    return (result.returncode or legacy.returncode) if unchanged else 2


if __name__ == "__main__":
    raise SystemExit(main())
