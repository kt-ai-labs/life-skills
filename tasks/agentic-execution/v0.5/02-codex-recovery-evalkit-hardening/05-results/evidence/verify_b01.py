"""Run one offline assurance suite with all generated output in Task-private storage."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

TASK = Path(__file__).resolve().parents[2]
REPO = Path(__file__).resolve().parents[6]
PLUGIN = REPO / "plugins/general/agentic-execution"
SKILL = PLUGIN / "skills/agentic-execution"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("suite", choices=("skill", "evalkit", "adapter", "experiment"))
    args = parser.parse_args()
    workspace = TASK / "private-evidence/execution-workspaces/B01"
    workspace.mkdir(parents=True, exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix=args.suite + "-", dir=workspace))
    tmp = run / "tmp"
    tmp.mkdir()
    env = {**os.environ, "TMPDIR": str(tmp), "GIT_CEILING_DIRECTORIES": str(workspace),
           "PYTHONDONTWRITEBYTECODE": "1"}
    env.pop("AE_REPLAY_CONFIG", None)
    cwd = REPO
    if args.suite == "experiment":
        source = REPO / "experiments/codex-compaction-hook"
        copy = run / "experiment"
        copy.mkdir()
        for path in source.glob("*.py"):
            shutil.copyfile(path, copy / path.name)
            assert path.read_bytes() == (copy / path.name).read_bytes()
        (copy / "private-evidence").mkdir()
        command = [sys.executable, "-B", str(copy / "test_experiment.py"), "-v"]
    else:
        source = {"skill": SKILL, "evalkit": PLUGIN / "evals", "adapter": PLUGIN / "codex"}[args.suite]
        cwd = source if args.suite == "evalkit" else REPO
        if args.suite == "evalkit":
            tooling = run / "tooling"
            copied_plugin = tooling / "plugins/general/agentic-execution"
            shutil.copytree(PLUGIN, copied_plugin,
                            ignore=shutil.ignore_patterns("private-evidence", "__pycache__", "*.pyc", ".git"))
            subprocess.run(["git", "init", "-q", str(tooling)], env=env, check=True)
            source = PLUGIN
            cwd = copied_plugin / "evals"
        start = "." if args.suite == "evalkit" else str(source / "tests" if args.suite == "skill" else source)
        command = [sys.executable, "-B", "-m", "unittest", "discover", "-s", start, "-p", "test_*.py", "-v"]
    paths = []
    for directory, directories, filenames in os.walk(source):
        directories[:] = sorted(name for name in directories if name not in ("private-evidence", "__pycache__", ".git"))
        paths.extend(Path(directory) / name for name in sorted(filenames) if Path(name).suffix != ".pyc")
    identity = {str(path.relative_to(REPO)): hashlib.sha256(path.read_bytes()).hexdigest() for path in paths}
    if args.suite == "evalkit":
        for relative, digest in identity.items():
            assert hashlib.sha256((tooling / relative).read_bytes()).hexdigest() == digest
    (run / "intent.json").write_text(json.dumps({"command": command, "cwd": str(cwd), "source_sha256": identity}, indent=2) + "\n")
    with (run / "stdout.txt").open("xb") as out, (run / "stderr.txt").open("xb") as err:
        result = subprocess.run(command, cwd=cwd, env=env, stdout=out, stderr=err, timeout=600)
    record = {"suite": args.suite, "command": command, "cwd": str(cwd), "returncode": result.returncode,
              "source_sha256": identity, "output": str(run), "preserved_replay": "disabled; no unrelated evidence access"}
    (run / "result.json").write_text(json.dumps(record, indent=2) + "\n")
    print(json.dumps({key: record[key] for key in ("suite", "returncode", "output")}))
    lines = (run / "stderr.txt").read_text().splitlines()
    print("\n".join(lines[-12:]))
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(main())
