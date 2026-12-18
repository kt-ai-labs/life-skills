"""Root-only Codex pointers and current Task context; no lifecycle inference."""

import argparse
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/agentic-execution/scripts"
sys.path.insert(0, str(SCRIPTS))
from common import context, records, storage, task_records

CONTEXT_BYTES = 131072
INPUT_BYTES = 65536
SESSION_RE = re.compile(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}")
FIELDS = {"session_id", "role", "skill_directory", "task_directory"}
FAILURE = (
    "Agentic Execution persisted Task context could not be safely restored. "
    "The native compaction summary is contextual information and may contain "
    "errors or omissions. Apply the governing Skill and its existing Recovery "
    "instructions to reconcile the current Task state."
)


def git(root, *args, check=True):
    result = subprocess.run(
        ["git", "--no-optional-locks", "-C", str(root), *args],
        capture_output=True, env={**os.environ, "GIT_TERMINAL_PROMPT": "0"},
    )
    if check and result.returncode:
        raise ValueError("Project Git operation failed")
    return result


def project_root(cwd):
    return Path(os.fsdecode(git(cwd, "rev-parse", "--show-toplevel").stdout).strip()).resolve(strict=True)


def session_id(value):
    if not isinstance(value, str) or not SESSION_RE.fullmatch(value):
        raise ValueError("Invalid native session identifier")
    return value


def ordinary_path(path, *, directory=False, missing=False):
    path = Path(path).absolute()
    for parent in reversed((path, *path.parents)):
        try:
            info = parent.lstat()
        except FileNotFoundError:
            if missing:
                continue
            raise
        if stat.S_ISLNK(info.st_mode):
            raise ValueError("Linked paths are unsupported")
        if parent != path or directory:
            if not stat.S_ISDIR(info.st_mode):
                raise ValueError("Expected an ordinary directory")
        elif not storage.ordinary(info):
            raise ValueError("Expected an ordinary file")
    return path.resolve(strict=not missing)


def pointer_path(root, identity):
    return root / ".agentic-execution/active" / (session_id(identity) + ".json")


def register(skill_directory, task_directory):
    identity = session_id(os.environ.get("CODEX_SESSION_ID"))
    if session_id(os.environ.get("CODEX_THREAD_ID")) != identity:
        raise ValueError("Only the Root Executor can register")
    root = project_root(Path.cwd())
    skill = ordinary_path(skill_directory, directory=True)
    task = ordinary_path(task_directory, directory=True)
    ordinary_path(skill / "SKILL.md")
    value = {"session_id": identity, "role": "root_executor",
             "skill_directory": str(skill), "task_directory": str(task)}
    path = pointer_path(root, identity)
    if git(root, "check-ignore", "-q", "--", ".agentic-execution/", check=False).returncode != 0:
        raise ValueError("The entire runtime directory must be Git-ignored")
    if git(root, "ls-files", "-z", "--", ".agentic-execution/").stdout:
        raise ValueError("Runtime storage must not be tracked")
    ordinary_path(path.parent, directory=True, missing=True)
    path.parent.mkdir(parents=True, exist_ok=True)
    ordinary_path(path, missing=True)
    data = (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()
    if path.exists() and storage.load(path).data == data:
        return
    fd, name = tempfile.mkstemp(prefix=".registration-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        ordinary_path(path, missing=True)
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)


def assemble(registration):
    skill = ordinary_path(registration["skill_directory"], directory=True)
    task = ordinary_path(registration["task_directory"], directory=True)
    paths = [skill / "SKILL.md", skill / "references/state-and-recovery.md",
             task / "01-task/task-brief.md", task / "01-task/task-plan.md",
             task / "task-ledger.md", task / "human-decisions.md"]
    execution = task / "03-execution/execution-plan.md"
    ordinary_path(execution.parent, directory=True, missing=True)
    has_execution = execution.exists() or execution.is_symlink()
    if has_execution:
        paths.append(execution)
    snapshots = [storage.load(ordinary_path(path)) for path in paths]
    # Reuse owner readers, then check that their source basis did not change.
    working = context.context(task)
    if working["coverage"] != "complete":
        raise ValueError("Incomplete current Task context")
    human = records.read(task, "human", effective=True)
    projection = human["coverage"]
    if projection["excluded"] or projection["warnings"]:
        human = records.read(task, "human", all_records=True)
    chunks = [
        "# Agentic Execution: Persisted Context\n\n"
        "The native compaction summary is contextual information and may contain "
        "errors or omissions. The persisted Task artifacts and registered governing "
        "Skill restored below are distinct from that summary. Apply the governing "
        "Skill and its existing Recovery instructions to reconcile the current "
        "Task state.\n",
        "## Registered Governing Skill: SKILL.md\n\n" + snapshots[0].data.decode("utf-8"),
        "## Registered Governing Recovery\n\n" + snapshots[1].data.decode("utf-8"),
    ]
    for key in ("brief", "plan", "pointer"):
        item = working["items"][key]
        chunks.append("## Current persisted " + item["artifact"] + "\n\n" + item["markdown"])
    if has_execution:
        doc = task_records.parse(snapshots[-1].data, "Execution Plan")
        if any(h.level == 2 and h.title == "Current Batch" for h in doc.headings):
            current = task_records.execution_plan(task, "read", region="Current Batch")
            chunks.append("## Current Batch\n\n" + current["record"]["markdown"])
    chunks.append("## Persisted Human Decisions\n\n" +
                  "\n".join(item["markdown"] for item in human["records"]))
    for snapshot in snapshots:
        storage.check(snapshot)
    if has_execution != execution.exists():
        raise ValueError("Current Batch source changed")
    result = "\n\n".join(chunks)
    if len(result.encode("utf-8")) > CONTEXT_BYTES:
        raise ValueError("Context exceeds non-truncating boundary")
    return result


def restore(event):
    if event.get("hook_event_name") != "SessionStart" or event.get("source") != "compact":
        return None
    if "agent_id" in event or "agent_type" in event:
        return None
    identity = session_id(event.get("session_id"))
    path = pointer_path(project_root(event["cwd"]), identity)
    ordinary_path(path, missing=True)
    if not path.exists():
        return None
    snapshot = storage.load(path)
    registration = json.loads(snapshot.data)
    if (not isinstance(registration, dict) or set(registration) != FIELDS
            or registration["session_id"] != identity or registration["role"] != "root_executor"
            or any(not isinstance(registration[key], str) or not Path(registration[key]).is_absolute()
                   for key in ("skill_directory", "task_directory"))):
        raise ValueError("Invalid Root registration")
    value = assemble(registration)
    storage.check(snapshot)
    return {"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": value}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="operation", required=True)
    command = sub.add_parser("register")
    command.add_argument("--skill-directory", type=Path, required=True)
    command.add_argument("--task-directory", type=Path, required=True)
    sub.add_parser("restore")
    args = parser.parse_args()
    try:
        if args.operation == "register":
            register(args.skill_directory, args.task_directory)
        else:
            data = sys.stdin.buffer.read(INPUT_BYTES + 1)
            if len(data) > INPUT_BYTES:
                raise ValueError("Oversized hook payload")
            event = json.loads(data)
            if not isinstance(event, dict):
                raise ValueError("Expected hook object")
            response = restore(event)
            if response is not None:
                print(json.dumps(response))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        if args.operation == "restore":
            print(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": FAILURE}}))
        else:
            print("Root registration failed: " + type(exc).__name__, file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
