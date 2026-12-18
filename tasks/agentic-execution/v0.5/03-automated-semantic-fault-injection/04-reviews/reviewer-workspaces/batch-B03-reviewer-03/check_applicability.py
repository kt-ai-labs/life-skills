"""Read-only B03 evidence applicability checks; outputs only to own private storage."""

import ast
import hashlib
import json
from pathlib import Path
import re
import stat
import subprocess
import sys


TASK = Path("tasks/agentic-execution/v0.5/03-automated-semantic-fault-injection")
PLUGIN = Path("plugins/general/agentic-execution")
SNAPSHOT = "3132187f47089c7a302f8831c678e48183db1861"
GOVERNING = "d44a1c30475d112080214dd79984431fdc96cc86"
DEFINITION = "630efd1022f04f804d0c65f3bab78f264e90daae"
EXPECTED = {
    "static03": "8051159b33220ddf2d834ea8163b78a5363973e5d4a6f692af86be4e64b928ed",
    "skill03": "a87620cd024850789ed07765500f9e0906991acb71b184fb9696ba541c3d19ed",
    "full03": "71cfe52403d05d84ba2b8b3fe7caf9565d5693a949cca8af1d3d5c9ce19bdad2",
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def ordinary(path):
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise ValueError("Nonordinary selected file: " + str(path))
    return path.read_bytes(), info


def inventory(root, shallow=False):
    result = {}
    paths = root.iterdir() if shallow else root.rglob("*")
    for path in sorted(paths):
        relative = path.relative_to(root)
        if "__pycache__" in relative.parts or "private-evidence" in relative.parts:
            continue
        if path.suffix in (".pyc", ".pyo"):
            continue
        if path.is_symlink():
            raise ValueError("Linked selected source: " + str(path))
        if path.is_file():
            data, info = ordinary(path)
            result[relative.as_posix()] = {
                "sha256": sha(data), "executable": bool(info.st_mode & stat.S_IXUSR)
            }
    return result


def git(root, *args):
    return subprocess.run(["git", *args], cwd=root, capture_output=True, check=True).stdout


def git_identity(root, revision, paths):
    records = git(root, "ls-tree", "-rz", revision, "--", *map(str, paths)).split(b"\0")
    checked = []
    for record in records:
        if not record:
            continue
        header, relative = record.split(b"\t", 1)
        mode, kind, object_id = header.decode().split()
        if kind != "blob" or mode not in ("100644", "100755"):
            raise ValueError("Unsupported submitted object: " + relative.decode())
        data, info = ordinary(root / relative.decode())
        actual = hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()
        executable = bool(info.st_mode & 0o111)
        if actual != object_id or executable != (mode == "100755"):
            raise ValueError("Submitted byte/mode mismatch: " + relative.decode())
        checked.append({"path": relative.decode(), "git_object": object_id, "mode": mode, "sha256": sha(data)})
    if not checked:
        raise ValueError("Empty submitted identity scope")
    return checked


def log_summary(data):
    text = data.decode()
    runs = re.findall(r"^Ran (\d+) tests? in ([0-9.]+)s$", text, re.M)
    outcomes = re.findall(r"^(?:OK(?: \(skipped=\d+\))?|FAILED \([^\n]+\))$", text, re.M)
    return {
        "sha256": sha(data), "runs": runs, "outcomes": outcomes,
        "skips": [line for line in text.splitlines() if "... skipped " in line],
        "test_lines": [line for line in text.splitlines() if re.match(r"^test\S+ \(", line)],
    }


def main():
    root = Path.cwd().resolve()
    workspace = Path(__file__).resolve().parent
    private = root / TASK / "private-evidence/reviewer-workspaces" / workspace.name
    if not private.is_dir() or workspace != root / TASK / "04-reviews/reviewer-workspaces" / workspace.name:
        raise ValueError("Assigned workspace mismatch")
    destination = private / "applicability01"
    destination.mkdir(mode=0o700, exist_ok=False)
    result = {"snapshot": SNAPSHOT, "governing": GOVERNING, "definition": DEFINITION,
              "runner_sha256": sha(Path(__file__).read_bytes()), "python": sys.version, "checks": []}
    try:
        sources = {name: root / PLUGIN / name for name in ("evals", "skills/agentic-execution", "codex")}
        sources["old-experiment"] = root / "experiments/codex-compaction-hook"
        current = {name: inventory(path, name == "old-experiment") for name, path in sources.items()}
        result["current_inventory"] = current
        evidence = root / TASK / "private-evidence/execution-workspaces/B03"
        runner = sha((root / TASK / "03-execution/verify_b03.py").read_bytes())
        helper = sha((root / TASK / "03-execution/verify_b02.py").read_bytes())
        retained = {}
        expected_counts = {"integration": 16, "skill": 238, "evalkit": 212,
                           "historical": 1, "adapter": 12, "experiment": 7}
        for attempt, expected_digest in EXPECTED.items():
            attempt_root = evidence / attempt
            data, _ = ordinary(attempt_root / "verification.json")
            record = json.loads(data)
            if sha(data) != expected_digest or record["inventory"] != current:
                raise ValueError("Retained record identity/current applicability mismatch: " + attempt)
            if record["runner_sha256"] != runner or record["inventory_helper_sha256"] != helper:
                raise ValueError("Retained verification method mismatch: " + attempt)
            if not record["source_and_copy_unchanged"] or not record["documentation_unchanged"]:
                raise ValueError("Retained invariance check failed: " + attempt)
            for name in sources:
                if inventory(attempt_root / "source" / name) != current[name]:
                    raise ValueError("Retained copy mismatch: " + attempt + "/" + name)
            for path, digest in record["documentation"].items():
                if sha(ordinary(root / path)[0]) != digest:
                    raise ValueError("Current documentation mismatch: " + path)
            outputs = {}
            for check in record["checks"]:
                data, _ = ordinary(attempt_root / (check["name"] + ".txt"))
                summary = log_summary(data)
                if check["exit"] != 0:
                    raise ValueError("Current retained exit is not passing: " + attempt)
                if check["name"] in expected_counts:
                    if len(summary["runs"]) != 1 or int(summary["runs"][0][0]) != expected_counts[check["name"]]:
                        raise ValueError("Retained test count mismatch: " + attempt + "/" + check["name"])
                    if len(summary["outcomes"]) != 1 or not summary["outcomes"][0].startswith("OK"):
                        raise ValueError("Retained test outcome mismatch: " + attempt + "/" + check["name"])
                outputs[check["name"]] = {"command": check["command"], "cwd": check["cwd"],
                                          "exit": check["exit"], **summary}
            retained[attempt] = {"record_sha256": expected_digest, "outputs": outputs,
                                 "documentation": record["documentation"], "python": record["python"]}
        result["retained"] = retained
        document_paths = [Path(path) for path in retained["static03"]["documentation"]]
        selected = [PLUGIN / "evals", PLUGIN / "skills/agentic-execution", PLUGIN / "codex", *document_paths]
        selected.extend(Path("experiments/codex-compaction-hook") / path for path in current["old-experiment"])
        selected.extend(TASK / path for path in (
            "03-execution/verify_b02.py", "03-execution/verify_b03.py", "03-execution/B03-evidence.md",
            "01-task/task-brief.md", "01-task/task-plan.md", "human-decisions.md", "agentic-decisions.md",
            "risk-tripwires.md", "03-execution/execution-plan.md", "01-task/request.md",
            "04-reviews/01-discovery/final-task-definition/C02-r01.md",
            "04-reviews/02-execution/batches/B01-execution-r01.md",
            "04-reviews/02-execution/batches/B02-execution-r02.md",
            "04-reviews/02-execution/batches/B03-planning-r01.md",
            "04-reviews/02-execution/batches/B03-execution-r01.md",
        ))
        result["submitted_identity"] = git_identity(root, SNAPSHOT, selected)
        result["installed_identity"] = git_identity(root, GOVERNING, [Path(".agents/skills/agentic-execution")])
        result["installed_tree"] = git(root, "rev-parse", GOVERNING + ":.agents/skills/agentic-execution").decode().strip()
        if result["installed_tree"] != "dfee4345d640ec0247e38d2acbcd51b4377d7012":
            raise ValueError("Governing tree mismatch")
        result["b02_dependency_diff"] = git(root, "diff", "f65cd5ec3db26a53805b8fb8b76ea3d502c7d259", SNAPSHOT,
                                              "--", str(PLUGIN / "evals"), str(PLUGIN / "codex")).decode()
        if result["b02_dependency_diff"]:
            raise ValueError("Accepted B02 implementation dependency changed")
        result["definition_filing_diff"] = git(root, "diff", DEFINITION, "--", str(TASK / "01-task/task-brief.md"),
                                                   str(TASK / "01-task/task-plan.md")).decode()
        sys.path.insert(0, str(root / ".agents/skills/agentic-execution/scripts"))
        from common import records
        result["submitted_prefixes"] = {}
        for kind, path, last in (("human", "human-decisions.md", "HD015"),
                                 ("agentic", "agentic-decisions.md", "AD021"),
                                 ("ledger", "task-ledger.md", "LE124"),
                                 ("risk", "risk-tripwires.md", "RT005")):
            current_data = ordinary(root / TASK / path)[0]
            submitted_data = git(root, "show", SNAPSHOT + ":" + (TASK / path).as_posix())
            current_doc, current_items, _ = records.parse(current_data, kind)
            submitted_doc, submitted_items, _ = records.parse(submitted_data, kind)
            a = current_data[current_doc.section(records.spec(kind)[2], 2).body_start:current_items[last].heading.end]
            b = submitted_data[submitted_doc.section(records.spec(kind)[2], 2).body_start:submitted_items[last].heading.end]
            if a != b:
                raise ValueError("Submitted history prefix changed: " + path)
            result["submitted_prefixes"][path] = {"last": last, "sha256": sha(a),
                                                  "later_ids": [i for i in current_items if i not in submitted_items]}
        probe = private / "exclusion-probe"
        result["private_exclusion"] = git(root, "check-ignore", "-v", "--", str(probe.relative_to(root))).decode().strip()
        tracked_private = git(root, "ls-files", "--", str(TASK / "private-evidence"))
        if tracked_private:
            raise ValueError("Task private storage contains tracked/staged files")
        result["private_tracked_files"] = []
        result["canonical_python"] = []
        skill = sources["skills/agentic-execution"]
        for path in sorted(skill.rglob("*.py")):
            if "__pycache__" in path.parts:
                continue
            data = ordinary(path)[0]
            tree = ast.parse(data, filename=str(path))
            result["canonical_python"].append({"path": path.relative_to(skill).as_posix(), "sha256": sha(data),
                                               "test_methods": [node.name for node in ast.walk(tree)
                                                                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
                                                                and node.name.startswith("test_")]})
        result["checks"] = ["Current retained records/copies/method/results/documentation match",
                            "Submitted bytes and executable modes match Git objects",
                            "Installed governing tree unchanged", "Accepted B02 implementation unchanged",
                            "Submitted history prefixes unchanged; later invocation distinguished",
                            "Own private exclusion verified; no tracked/staged Task-private files",
                            "All canonical Python owners parse without execution"]
        result["ok"] = True
    except Exception as exc:
        result["ok"] = False
        result["error"] = str(exc)
    with (destination / "result.json").open("x") as stream:
        json.dump(result, stream, indent=2)
        stream.write("\n")
    print(json.dumps({"ok": result["ok"], "checks": result["checks"], "error": result.get("error"),
                      "result": str(destination / "result.json"),
                      "result_sha256": sha((destination / "result.json").read_bytes())}))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
