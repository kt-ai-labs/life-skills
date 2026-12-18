"""Independent B02 source/evidence checks and bounded model-free regressions."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import signal
import stat
import subprocess
import sys
import time


SNAPSHOT = "f65cd5ec3db26a53805b8fb8b76ea3d502c7d259"
TASK_REL = Path("tasks/agentic-execution/v0.5/03-automated-semantic-fault-injection")
PARTS = ("evals", "skills/agentic-execution", "codex")
ATTEMPTS = ("component01", "preparation01", "full01", "adapter01", "full02",
            "skill01", "skill02", "component03", "full03", "skill03")
CURRENT_RECORD_HASHES = {
    "component03": "36866f1912e2a06413e1b801e8a7f7ee42314a629b743c9c201b498d68d9ebc8",
    "full03": "fdfea14ea494eb563bda5a7af756e320203efe738bc19d6e3f63339cc2e167cb",
    "skill03": "3007d1b2232eab5bde6ea74f3f7bbafbf8b49c39e620f8b148262e676bd4a837",
}


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def utc() -> str:
    return datetime.now(timezone.utc).isoformat()


def inventory(root: Path) -> dict:
    rows = {}
    for path in sorted(root.rglob("*")):
        if "__pycache__" in path.parts or path.suffix in (".pyc", ".pyo"):
            continue
        info = path.lstat()
        if stat.S_ISDIR(info.st_mode):
            continue
        if not stat.S_ISREG(info.st_mode) or path.resolve() != path:
            raise ValueError("Nonordinary source/copy entry: " + str(path))
        rows[path.relative_to(root).as_posix()] = {
            "sha256": digest(path), "executable": bool(info.st_mode & stat.S_IXUSR)}
    return rows


def git(root: Path, *args: str, data: bytes | None = None) -> bytes:
    return subprocess.run(["git", "--no-optional-locks", "-C", str(root), *args],
                          input=data, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          check=True).stdout


def snapshot_inventory(root: Path, relative: Path) -> dict:
    listing = git(root, "ls-tree", "-r", "-z", "--full-tree", SNAPSHOT, "--", str(relative))
    entries = []
    for entry in filter(None, listing.split(b"\0")):
        meta, name = entry.split(b"\t", 1)
        mode, kind, oid = meta.decode().split()
        if kind != "blob" or mode not in ("100644", "100755"):
            raise ValueError("Unsupported committed entry")
        rel = Path(os.fsdecode(name)).relative_to(relative).as_posix()
        entries.append((rel, mode, oid))
    contents = io.BytesIO(git(root, "cat-file", "--batch",
                             data=("\n".join(oid for _, _, oid in entries) + "\n").encode()))
    rows = {}
    for rel, mode, oid in entries:
        returned, kind, length = contents.readline().decode().split()
        if returned != oid or kind != "blob":
            raise ValueError("Unexpected Git object response")
        blob = contents.read(int(length))
        if len(blob) != int(length) or contents.read(1) != b"\n":
            raise ValueError("Incomplete Git object response")
        rows[rel] = {"sha256": hashlib.sha256(blob).hexdigest(), "executable": mode == "100755"}
    if contents.read():
        raise ValueError("Unexpected trailing object bytes")
    return rows


def save(path: Path, obj: dict) -> None:
    with path.open("x", encoding="utf-8") as output:
        json.dump(obj, output, indent=2)
        output.write("\n")


def test_summary(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    counts = re.findall(r"^Ran (\d+) tests? in ([0-9.]+)s$", text, re.MULTILINE)
    results = re.findall(r"^(OK(?: \([^\n]+\))?|FAILED \([^\n]+\))$", text, re.MULTILINE)
    return {"path": str(path), "bytes": path.stat().st_size, "sha256": digest(path),
            "counts": counts, "results": results,
            "skips": [line for line in text.splitlines()
                      if "... skipped " in line or line.startswith("skipped ")],
            "tail": text.splitlines()[-12:]}


def retained_evidence(task: Path, current: dict) -> tuple[dict, bool]:
    results = {}
    ok = True
    primary = task / "private-evidence/execution-workspaces/B02"
    for attempt in ATTEMPTS:
        directory = primary / attempt
        path = directory / "verification.json"
        record = json.loads(path.read_text(encoding="utf-8"))
        actual = {part: inventory(directory / "source" / part) for part in PARTS}
        runner = directory / "verify_b02.py"
        if not runner.exists():
            runner = task / "03-execution/verify_b02.py"
        names = ("tests.txt", "historical.txt", "adapter.txt")[:len(record["checks"])]
        checks = [{**check, "output": test_summary(directory / name)}
                  for check, name in zip(record["checks"], names, strict=True)]
        matches = actual == record["inventory"]
        recorded_runner_hash = record.get("runner_sha256")
        observed_runner_hash = digest(runner) if runner.exists() else None
        runner_matches = (observed_runner_hash == recorded_runner_hash
                          if recorded_runner_hash is not None else None)
        row = {"verification_sha256": digest(path), "checks": checks,
               "retained_copy_matches_record": matches,
               "retained_runner_matches_record": runner_matches,
               "recorded_runner_sha256": recorded_runner_hash,
               "observed_runner_sha256": observed_runner_hash,
               "runner_hash_limit": (None if recorded_runner_hash is not None else
                                     "Historical record did not capture a runner hash; none is inferred."),
               "recorded_source_and_copy_unchanged": record["source_and_copy_unchanged"],
               "inventory": actual, "matches_current_source": record["inventory"] == current,
               "recorded_python": record["python"]}
        ok = ok and matches and runner_matches is not False and record["source_and_copy_unchanged"]
        if attempt in CURRENT_RECORD_HASHES:
            row["submitted_record_hash_matches"] = digest(path) == CURRENT_RECORD_HASHES[attempt]
            ok = ok and row["submitted_record_hash_matches"] and row["matches_current_source"]
            ok = ok and runner_matches is True
            ok = ok and all(check["exit"] == 0 and len(check["output"]["results"]) == 1
                            and check["output"]["results"][0].startswith("OK") for check in checks)
        results[attempt] = row
    return results, ok


def environment(run: Path, private: Path) -> dict:
    for name in ("tmp", "home"):
        (run / name).mkdir(mode=0o700)
    return {"PATH": os.environ.get("PATH", ""), "HOME": str(run / "home"),
            "TMPDIR": str(run / "tmp"), "LC_ALL": "C", "PYTHONDONTWRITEBYTECODE": "1",
            "GIT_CEILING_DIRECTORIES": str(private), "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_CONFIG_SYSTEM": os.devnull, "GIT_TERMINAL_PROMPT": "0"}


def run_test(run: Path, label: str, command: list[str], cwd: Path, env: dict) -> dict:
    launched = utc()
    started = time.monotonic()
    with (run / (label + ".txt")).open("xb") as output:
        process = subprocess.Popen(command, cwd=cwd, env=env, stdout=output,
                                   stderr=subprocess.STDOUT, start_new_session=True)
        save(run / (label + ".launch.json"), {"command": command, "cwd": str(cwd),
             "pid": process.pid, "process_group": process.pid, "launched_utc": launched})
        timed_out = False
        try:
            code = process.wait(timeout=600)
        except subprocess.TimeoutExpired:
            timed_out = True
            os.killpg(process.pid, signal.SIGTERM)
            try:
                code = process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL)
                code = process.wait()
    return {"command": command, "cwd": str(cwd), "pid": process.pid, "exit": code,
            "timed_out": timed_out, "started_utc": launched, "finished_utc": utc(),
            "elapsed_seconds": time.monotonic() - started,
            "output": test_summary(run / (label + ".txt"))}


def regression(run: Path, plugin: Path, private: Path, current: dict) -> tuple[dict, bool]:
    copied = run / "source"
    for part in PARTS:
        shutil.copytree(plugin / part, copied / part,
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo"))
    copy_before = {part: inventory(copied / part) for part in PARTS}
    if copy_before != current:
        raise ValueError("Independent regression copy does not match source")
    env = environment(run, private)
    prefix = [sys.executable, "-B", "-m", "unittest"]
    cases = (
        ("evalkit", [*prefix, "discover", "-s", ".", "-p", "test_*.py", "-v"], copied / "evals"),
        ("historical", [*prefix, "tests.test_replay_compat.LegacyCompatibilityTests."
                        "test_legacy_scenarios_and_files_are_not_modified", "-v"], plugin / "evals"),
        ("adapter", [*prefix, "discover", "-s", str(copied / "codex"), "-v"], copied),
        ("skill", [*prefix, "discover", "-s", str(plugin / "skills/agentic-execution/tests"), "-v"], plugin),
    )
    checks = []
    for label, command, cwd in cases:
        check = run_test(run, label, command, cwd, env)
        checks.append(check)
        save(run / (label + ".result.json"), check)
    unchanged = all(inventory(plugin / part) == current[part] == inventory(copied / part) for part in PARTS)
    ok = unchanged and all(check["exit"] == 0 and not check["timed_out"] for check in checks)
    return {"copy": str(copied), "copy_before_inventory": copy_before,
            "checks": checks, "source_and_copy_unchanged": unchanged,
            "environment": env}, ok


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--attempt", required=True)
    parser.add_argument("--kind", choices=("evidence", "regression"), required=True)
    args = parser.parse_args()
    if not re.fullmatch(r"[a-z][a-z0-9]{0,31}", args.attempt):
        raise ValueError("Invalid independent attempt identity")
    os.umask(0o077)
    root = Path.cwd().resolve()
    if git(root, "rev-parse", "--show-toplevel").decode().strip() != str(root):
        raise ValueError("Invoke from the repository root")
    task = root / TASK_REL
    private = task / "private-evidence/reviewer-workspaces/batch-B02-reviewer-03"
    if private.resolve() != private or not private.is_dir():
        raise ValueError("Assigned private workspace must already exist and be ordinary")
    run = private / args.attempt
    run.mkdir(mode=0o700, exist_ok=False)
    plugin = root / "plugins/general/agentic-execution"
    current = {part: inventory(plugin / part) for part in PARTS}
    committed = {part: snapshot_inventory(root, plugin.relative_to(root) / part) for part in PARTS}
    if current != committed:
        save(run / "result.json", {"snapshot": SNAPSHOT, "source_matches_snapshot": False,
                                  "current_inventory": current, "committed_inventory": committed})
        return 2
    save(run / "started.json", {"snapshot": SNAPSHOT, "kind": args.kind, "started_utc": utc(),
                                "runner_sha256": digest(Path(__file__)), "source_inventory": current})
    if args.kind == "evidence":
        detail, ok = retained_evidence(task, current)
    else:
        detail, ok = regression(run, plugin, private, current)
    unchanged = {part: inventory(plugin / part) for part in PARTS} == current
    result = {"snapshot": SNAPSHOT, "kind": args.kind, "python": sys.version,
              "runner_sha256": digest(Path(__file__)), "source_matches_snapshot": True,
              "source_unchanged": unchanged, "source_inventory": current,
              "details": detail, "ok": ok and unchanged, "finished_utc": utc()}
    save(run / "result.json", result)
    print(json.dumps({"kind": args.kind, "ok": result["ok"], "result": str(run / "result.json"),
                      "sha256": digest(run / "result.json")}))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
