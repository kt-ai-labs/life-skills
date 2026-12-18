"""Run only reviewed, model-free and Git-mutation-free B03 checks privately."""

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys

from source_checks import PRIVATE, ROOT, SKILL_REL, digest, inventory


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--attempt", required=True)
    args = parser.parse_args()
    if not args.attempt.isalnum():
        raise ValueError("Attempt must be an alphanumeric new private directory")
    run = PRIVATE / args.attempt
    run.mkdir(mode=0o700)
    scratch = run / "tmp"
    scratch.mkdir(mode=0o700)
    skill = ROOT / SKILL_REL
    before = inventory(skill)
    env = dict(os.environ, TMPDIR=str(scratch), PYTHONDONTWRITEBYTECODE="1")
    for key in ("PYTHONPATH", "AE_REPLAY_CONFIG"):
        env.pop(key, None)
    python = [sys.executable, "-B"]
    jobs = [
        ("records", python + ["-m", "unittest", "discover", "-s", str(skill / "tests"),
                             "-p", "test_discovery_records.py", "-v"]),
        ("integration", python + ["-m", "unittest", "discover", "-s", str(skill / "tests"),
                                 "-p", "test_skill_integration.py", "-v"]),
        ("validator", python + [str(Path.home() / ".codex/skills/.system/skill-creator/scripts/quick_validate.py"),
                               str(skill)]),
    ]
    checks = []
    for name, command in jobs:
        output = run / (name + ".txt")
        with output.open("xb") as stream:
            result = subprocess.run(command, cwd=ROOT, env=env, stdout=stream, stderr=subprocess.STDOUT)
        text = output.read_text()
        match = re.search(r"^Ran (\d+) tests? in ([\d.]+)s$", text, re.M)
        checks.append({"name": name, "command": command, "cwd": str(ROOT), "exit": result.returncode,
                       "count": int(match[1]) if match else None,
                       "duration_seconds": float(match[2]) if match else None,
                       "output_sha256": digest(output), "terminal": text.splitlines()[-8:]})
    after = inventory(skill)
    record = {"checks": checks, "source_unchanged": before == after,
              "source_inventory": before, "python": sys.version,
              "reviewer_script_sha256": digest(Path(__file__)),
              "inventory_script_sha256": digest(Path(__file__).with_name("source_checks.py"))}
    path = run / "checks.json"
    with path.open("x") as stream:
        json.dump(record, stream, indent=2)
        stream.write("\n")
    print(json.dumps({"checks": [{key: value for key, value in row.items() if key != "terminal"}
                                  for row in checks], "source_unchanged": before == after,
                      "record_sha256": digest(path)}))
    return max([item["exit"] for item in checks] + [0 if before == after else 2])


if __name__ == "__main__":
    sys.exit(main())
