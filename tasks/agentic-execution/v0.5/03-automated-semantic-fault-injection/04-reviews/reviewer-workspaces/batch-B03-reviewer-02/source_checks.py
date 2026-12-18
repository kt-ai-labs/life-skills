"""Independent read-only B03 source/evidence checks; no Executor runner imports."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[7]
TASK_REL = "tasks/agentic-execution/v0.5/03-automated-semantic-fault-injection"
TASK = ROOT / TASK_REL
PRIVATE = TASK / "private-evidence/reviewer-workspaces/batch-B03-reviewer-02"
PLUGIN_REL = "plugins/general/agentic-execution"
SKILL_REL = PLUGIN_REL + "/skills/agentic-execution"
PIN = "d44a1c30475d112080214dd79984431fdc96cc86"
SNAPSHOT = "8f887d5c5d65e4f2ae2e6d92f94058f2dc8fc790"
DEFINITION = "630efd1022f04f804d0c65f3bab78f264e90daae"


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True).stdout


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inventory(root, *, flat=False):
    result = {}
    paths = root.iterdir() if flat else root.rglob("*")
    for path in sorted(paths):
        relative = path.relative_to(root)
        if "__pycache__" in relative.parts or path.suffix in (".pyc", ".pyo"):
            continue
        if path.name == ".env" or path.name.startswith(".env."):
            raise ValueError("Credential file is outside review access")
        if flat and path.name == "private-evidence":
            continue
        if path.is_symlink():
            raise ValueError(f"Unexpected linked review input: {relative}")
        if path.is_file():
            result[relative.as_posix()] = {
                "sha256": digest(path),
                "executable": bool(path.stat().st_mode & 0o100),
            }
        elif flat:
            raise ValueError(f"Unexpected nonprivate old-experiment directory: {relative}")
    return result


def tree(version, prefix):
    result = {}
    for row in git("ls-tree", "-rz", "--full-tree", version, "--", prefix).split(b"\0"):
        if not row:
            continue
        metadata, name = row.split(b"\t", 1)
        mode, kind, object_id = metadata.decode().split()
        if kind != "blob" or mode not in ("100644", "100755"):
            raise ValueError(f"Unsupported submitted object: {name.decode()}")
        name = name.decode()
        data = git("cat-file", "blob", object_id)
        result[name[len(prefix) + 1:]] = {
            "sha256": hashlib.sha256(data).hexdigest(),
            "executable": mode == "100755",
        }
    return result


def identity():
    installed = ".agents/skills/agentic-execution"
    installed_current = inventory(ROOT / installed)
    installed_pin = tree(PIN, installed)
    canonical_current = inventory(ROOT / SKILL_REL)
    canonical_snapshot = tree(SNAPSHOT, SKILL_REL)
    submitted = tree(SNAPSHOT, TASK_REL)
    differences = []
    for relative, expected in submitted.items():
        path = TASK / relative
        actual = {"sha256": digest(path), "executable": bool(path.stat().st_mode & 0o100)}
        if actual != expected:
            differences.append(relative)
    old_ledger = git("show", f"{SNAPSHOT}:{TASK_REL}/task-ledger.md")
    current_ledger = (TASK / "task-ledger.md").read_bytes()
    old_events = old_ledger.split(b"## Events\n", 1)[1]
    current_events = current_ledger.split(b"## Events\n", 1)[1]
    definition_changes = {}
    for name in ("task-brief.md", "task-plan.md"):
        original = git("show", f"{DEFINITION}:{TASK_REL}/01-task/{name}").decode()
        current = (TASK / "01-task" / name).read_text()
        definition_changes[name] = {
            "body_equal": original.split("\n## ", 1)[1] == current.split("\n## ", 1)[1],
            "header_only_changes": original != current,
        }
    risk_equal = (TASK / "risk-tripwires.md").read_bytes() == git(
        "show", f"{DEFINITION}:{TASK_REL}/risk-tripwires.md")
    checkpoint = "e796aa5bd1af383bd8cf8fdf2fdf4402f26d5b38"
    ancestry = subprocess.run(["git", "merge-base", "--is-ancestor", checkpoint, SNAPSHOT],
                              cwd=ROOT).returncode == 0
    b02_diff = git("diff", "--name-only", "f65cd5ec3db26a53805b8fb8b76ea3d502c7d259",
                   SNAPSHOT, "--", PLUGIN_REL + "/evals", PLUGIN_REL + "/codex",
                   "experiments/codex-compaction-hook").decode().splitlines()
    private_relative = PRIVATE.relative_to(ROOT).as_posix()
    ignored = subprocess.run(["git", "check-ignore", "-q", private_relative],
                             cwd=ROOT).returncode == 0
    tracked_private = git("ls-files", "--", TASK_REL + "/private-evidence").decode().splitlines()
    original_absent = not (TASK / "04-reviews/02-execution/batches/B03-execution-r01.md").exists()
    checks = {
        "installed_matches_pin": installed_current == installed_pin,
        "installed_tree_exact": git("rev-parse", f"{PIN}:{installed}").decode().strip()
        == "dfee4345d640ec0247e38d2acbcd51b4377d7012",
        "canonical_matches_snapshot": canonical_current == canonical_snapshot,
        "submitted_differences_only_later_ledger": differences == ["task-ledger.md"],
        "submitted_ledger_event_prefix_preserved": current_events.startswith(old_events),
        "definition_bodies_equal": all(value["body_equal"] for value in definition_changes.values()),
        "risks_equal": risk_equal,
        "b02_checkpoint_ancestor": ancestry,
        "b02_executables_unchanged": not b02_diff,
        "private_ignored_untracked": ignored and not tracked_private,
        "assigned_original_unused": original_absent,
    }
    return {"checks": checks, "installed": installed_current, "canonical": canonical_current,
            "submitted_task": submitted, "submitted_differences": differences,
            "definition": definition_changes, "b02_diff": b02_diff,
            "private_tracked": tracked_private}


def evidence():
    source_roots = {
        "evals": ROOT / PLUGIN_REL / "evals",
        "skills/agentic-execution": ROOT / SKILL_REL,
        "codex": ROOT / PLUGIN_REL / "codex",
        "old-experiment": ROOT / "experiments/codex-compaction-hook",
    }
    current = {name: inventory(path, flat=name == "old-experiment")
               for name, path in source_roots.items()}
    final_hashes = {
        "static02": "8aa97960b93304c32871142caac1be28df0410829af787c435d9ba46afb6f6c8",
        "skill02": "0c7bbee7891df4d3abb080980efc227d830e303d959b9e77d97213e92e013295",
        "full02": "113d5bff412d923ad6d70be87be065ef0a26146fafcd86ca1b140ada00366bae",
    }
    expected_counts = {"static02": {"integration": 16}, "skill02": {"skill": 238},
                       "full02": {"evalkit": 212, "historical": 1, "adapter": 12, "experiment": 7}}
    attempts = {}
    checks = {}
    for attempt in ("focused01", "static01", "skill01", "full01", "static02", "skill02", "full02"):
        base = TASK / "private-evidence/execution-workspaces/B03" / attempt
        record_path = base / "verification.json"
        record = json.loads(record_path.read_text())
        copies = {name: inventory(base / "source" / name) for name in source_roots}
        output = {}
        for item in record["checks"]:
            path = base / (item["name"] + ".txt")
            text = path.read_text()
            match = re.search(r"^Ran (\d+) tests? in ([\d.]+)s$", text, re.M)
            output[item["name"]] = {
                "sha256": digest(path), "exit": item["exit"],
                "count": int(match[1]) if match else None,
                "duration_seconds": float(match[2]) if match else None,
                "terminal": text.splitlines()[-8:],
                "skips": [line for line in text.splitlines() if "... skipped " in line],
            }
        copy_equal = all(record["inventory"][name] == copies[name] for name in source_roots)
        current_equal = record["inventory"] == current
        document_equal = all(digest(ROOT / name) == expected
                             for name, expected in record["documentation"].items())
        runner_equal = record["runner_sha256"] == digest(TASK / "03-execution/verify_b03.py")
        helper_equal = record["inventory_helper_sha256"] == digest(TASK / "03-execution/verify_b02.py")
        attempts[attempt] = {"verification_sha256": digest(record_path),
                             "copy_matches_retained_inventory": copy_equal,
                             "current_matches_retained_inventory": current_equal,
                             "current_documents_match": document_equal,
                             "runner_matches": runner_equal, "inventory_helper_matches": helper_equal,
                             "declared_checks": record["checks"], "outputs": output,
                             "source_counts": {name: len(rows) for name, rows in record["inventory"].items()},
                             "python": record["python"]}
        if attempt in final_hashes:
            counts_equal = all(output[name]["count"] == count
                               for name, count in expected_counts[attempt].items())
            checks[attempt] = (digest(record_path) == final_hashes[attempt] and copy_equal and current_equal
                               and document_equal and runner_equal and helper_equal and counts_equal
                               and all(item["exit"] == 0 for item in record["checks"])
                               and record["source_and_copy_unchanged"] and record["documentation_unchanged"])
    checks["initial_size_failures_retained"] = (
        attempts["skill01"]["outputs"]["skill"]["exit"] == 1
        and attempts["static01"]["outputs"]["integration"]["exit"] == 1)
    return {"checks": checks, "attempts": attempts, "current": current}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("kind", choices=("identity", "evidence"))
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    output = Path(args.output).resolve()
    if output.parent != PRIVATE or output.suffix != ".json":
        raise ValueError("Output must be a new JSON file in assigned private workspace")
    result = identity() if args.kind == "identity" else evidence()
    result["reviewer_script_sha256"] = digest(Path(__file__))
    with output.open("x") as stream:
        json.dump(result, stream, indent=2)
        stream.write("\n")
    print(json.dumps({"checks": result["checks"], "output_sha256": digest(output),
                      "script_sha256": result["reviewer_script_sha256"]}))
    return 0 if all(result["checks"].values()) else 1


if __name__ == "__main__":
    sys.exit(main())
