"""Read-only source/receipt identity checks for the assigned C03 Definition gate."""

import hashlib
import io
import json
from pathlib import Path
import subprocess
import tarfile


ROOT = Path(__file__).resolve().parents[7]
TASK = ROOT / "tasks/agentic-execution/v0.5/03-automated-semantic-fault-injection"
PLUGIN = ROOT / "plugins/general/agentic-execution"
GROUPS = ("evals", "skills/agentic-execution", "codex")
RUNNERS = tuple(TASK / "03-execution" / name for name in ("verify_b04.py", "verify_b02.py"))
SNAPSHOT = "1ffbf1775c8af3e24e9e81f5e02a62aebc602aa2"
B04_SNAPSHOT = "3e5afe379cafb3578c9e86cae17cec0bcf2902de"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def inventory(root):
    rows = {}
    for path in sorted(root.rglob("*")):
        if "__pycache__" in path.parts or path.suffix in (".pyc", ".pyo"):
            continue
        if path.is_symlink():
            raise ValueError("Linked source input")
        if path.is_file():
            rows[path.relative_to(root).as_posix()] = {
                "sha256": digest(path.read_bytes()),
                "executable": bool(path.stat().st_mode & 0o100),
            }
    return rows


def committed_files(revision):
    selected = [PLUGIN / group for group in GROUPS] + list(RUNNERS)
    result = subprocess.run(
        ["git", "--no-optional-locks", "archive", "--format=tar", revision, "--",
         *[path.relative_to(ROOT).as_posix() for path in selected]],
        cwd=ROOT, capture_output=True, check=True,
    )
    rows = {}
    # Inspect the archive in memory; never extract or execute submitted files.
    with tarfile.open(fileobj=io.BytesIO(result.stdout), mode="r:") as archive:
        for member in archive:
            if member.isdir():
                continue
            if not member.isfile() or member.name in rows:
                raise ValueError("Unsupported or duplicate committed input")
            rows[member.name] = {
                "sha256": digest(archive.extractfile(member).read()),
                "executable": bool(member.mode & 0o100),
            }
    return rows


def difference(expected, actual):
    return {
        "equal": expected == actual,
        "missing": sorted(expected.keys() - actual.keys()),
        "extra": sorted(actual.keys() - expected.keys()),
        "changed": sorted(key for key in expected.keys() & actual.keys()
                          if expected[key] != actual[key]),
    }


def receipt_basis(batch, attempt, revision, current):
    run = TASK / "private-evidence/execution-workspaces" / batch / attempt
    receipt = json.loads((run / "verification.json").read_text())
    committed = committed_files(revision)
    groups = {}
    for group in GROUPS:
        prefix = (PLUGIN / group).relative_to(ROOT).as_posix() + "/"
        selected = {name[len(prefix):]: value for name, value in committed.items()
                    if name.startswith(prefix)}
        expected = receipt["inventory"][group]
        groups[group] = {
            "files": len(expected),
            "committed": difference(expected, selected),
            "retained_copy": difference(expected, inventory(run / "source" / group)),
            "current": difference(expected, current[group]),
        }
    runner_checks = {}
    for path, field in zip(RUNNERS, ("runner_sha256", "inventory_helper_sha256")):
        runner_checks[path.name] = {
            "matches_committed": receipt[field] == committed[path.relative_to(ROOT).as_posix()]["sha256"],
            "matches_current": receipt[field] == digest(path.read_bytes()),
        }
    return {
        "batch": batch, "attempt": attempt, "revision": revision,
        "receipt_sha256": digest((run / "verification.json").read_bytes()),
        "reported_source_and_copy_unchanged": receipt["source_and_copy_unchanged"],
        "recorded_exits": {check["name"]: check["exit"] for check in receipt["checks"]},
        "groups": groups, "runner_checks": runner_checks,
    }


def main():
    current = {group: inventory(PLUGIN / group) for group in GROUPS}
    latest = receipt_basis("B06", "full04", SNAPSHOT, current)
    historical = receipt_basis("B04", "full05", B04_SNAPSHOT, current)
    required = [latest, historical]
    passed = all(
        item["reported_source_and_copy_unchanged"]
        and all(value == 0 for value in item["recorded_exits"].values())
        and all(group["committed"]["equal"] and group["retained_copy"]["equal"]
                for group in item["groups"].values())
        and all(check["matches_committed"] for check in item["runner_checks"].values())
        for item in required
    ) and all(group["current"]["equal"] for group in latest["groups"].values())
    report = {
        "scope": "Read-only identity and retained receipts; no suites, native actions or runtime efficacy proof",
        "snapshot": SNAPSHOT, "requirements_passed": passed,
        "latest": latest, "historical": historical,
    }
    data = (json.dumps(report, indent=2) + "\n").encode()
    target = Path(__file__).with_name("primary-basis.json")
    with target.open("xb") as stream:
        stream.write(data)
    if target.read_bytes() != data:
        raise ValueError("Own report read-back differs")
    print(json.dumps({"requirements_passed": passed, "artifact": target.name,
                      "sha256": digest(data), "bytes": len(data),
                      "current_files": sum(len(rows) for rows in current.values())}))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
