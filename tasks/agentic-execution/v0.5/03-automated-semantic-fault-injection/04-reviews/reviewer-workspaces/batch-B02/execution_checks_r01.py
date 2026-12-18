"""Independent B02 model-free evidence checks; writes only assigned private storage.

Invoke from the repository root with its existing .venv/bin/python -B. Each attempt
is exclusive. Probes use only the submitted synthetic fixture and fake transport;
they never resolve or invoke a real Codex client, server, model or provider.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import threading


TASK = Path("tasks/agentic-execution/v0.5/03-automated-semantic-fault-injection")
COMPONENTS = ("evals", "skills/agentic-execution", "codex")
SNAPSHOT = "2fda6997bb5a66e7202d05572b149348b333a7c1"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inventory(root):
    rows = {}
    for path in sorted(root.rglob("*")):
        if "__pycache__" in path.parts or path.suffix in (".pyc", ".pyo"):
            continue
        if path.is_symlink():
            raise ValueError("Inventory contains a link")
        if path.is_file():
            rows[path.relative_to(root).as_posix()] = {
                "sha256": digest(path), "executable": bool(path.stat().st_mode & 0o100)}
    return rows


def check_retained(repo, source):
    retained = repo / TASK / "private-evidence/execution-workspaces/B02"
    results = {}
    for name in ("component01", "preparation01", "full01", "adapter01", "full02", "skill01", "skill02"):
        record = json.loads((retained / name / "verification.json").read_text())
        copied = Path(record["copy"])
        copy_matches = all(inventory(copied / rel) == record["inventory"][rel] for rel in COMPONENTS)
        current_matches = all(source[rel] == record["inventory"][rel] for rel in COMPONENTS)
        differences = {
            rel: sorted(key for key in set(source[rel]) | set(record["inventory"][rel])
                        if source[rel].get(key) != record["inventory"][rel].get(key))
            for rel in COMPONENTS}
        outputs = {}
        for filename in ("tests.txt", "historical.txt", "adapter.txt"):
            path = retained / name / filename
            if path.exists():
                text = path.read_text()
                outputs[filename] = {"sha256": digest(path), "bytes": path.stat().st_size,
                                     "tail": text.splitlines()[-12:]}
        runner = retained / name / "verify_b02.py"
        results[name] = {
            "checks": record["checks"], "python": record["python"],
            "reported_invariance": record["source_and_copy_unchanged"],
            "retained_copy_matches_record": copy_matches,
            "current_sources_match_record": current_matches,
            "changed_current_paths": differences, "outputs": outputs,
            "retained_runner_sha256": digest(runner) if runner.exists() else None,
            "recorded_runner_sha256": record.get("runner_sha256")}
    return results


def startup_probes(repo, run, copied):
    sys.path.insert(0, str(copied / "evals"))
    from evalkit import live
    from evalkit.util import EvalKitError, read_json
    from tests.test_adapter import FakeTransport, THREAD
    from tests.test_recovery_adapter import RecoveryAdapterTests

    schema_path = repo / TASK / "private-evidence/execution-workspaces/D03/schema/v2/HooksListResponse.json"
    schema = json.loads(schema_path.read_text())
    native_event = next(value for value in schema["definitions"]["HookEventName"]["enum"]
                        if value == "sessionStart")
    cases = []
    # Code-compatible events isolate other checks from the native event mismatch.
    for name in ("code_compatible_positive", "native_event", "discovery_errors", "missing_group_fields",
                 "wrong_cwd", "extra_skill", "extra_claude_skill", "linked_prompt", "linked_config",
                 "expanded_permissions"):
        fixture = RecoveryAdapterTests()
        fixture.setUp()
        try:
            exp = fixture.prepared(name)
            trial = exp / "trials/cand"
            workspace = trial / "workspace"
            prepared = read_json(trial / "prepared.json")
            setup = prepared["recovery_adapter"]["setup"]
            attestation = exp / "controller/synthetic-isolation.json"
            attestation.write_text(json.dumps({
                "schema": live.ATTESTATION_SCHEMA, "condition": "cand", "result": "enforced",
                "client_config_sha256": prepared["runtime"]["client_config_sha256"],
                "client_version": "synthetic-test", "client_sha256": "a" * 64,
                "checks": dict.fromkeys(live.ATTESTATION_CHECKS, True)}))
            authorization = {"execute_live": True, "isolation_attested": True,
                             "authorized_by": "synthetic-test", "trial": "cand",
                             "isolation_attestation": str(attestation)}
            stop = threading.Event()

            class Peer(FakeTransport):
                def send(self, message):
                    method = message.get("method")
                    if method == "hooks/list":
                        self.sent.append(message)
                        trusted = "threadId" in message["params"]
                        hook = {
                            "source": "project", "sourcePath": str(workspace / ".codex/hooks.json"),
                            "handlerType": "command", "command": setup["command"],
                            "eventName": native_event if name == "native_event" else setup["event"],
                            "matcher": "^compact$", "timeoutSec": 10, "additionalContextLimit": 131072,
                            "isManaged": False, "displayOrder": 0, "key": "synthetic-key",
                            "currentHash": "synthetic-hash", "enabled": True,
                            "trustStatus": "trusted" if trusted else "untrusted"}
                        group = {"cwd": str(workspace), "hooks": [hook], "errors": [], "warnings": []}
                        if name == "discovery_errors":
                            group["errors"] = [{"path": str(workspace / ".codex/hooks.json"),
                                                "message": "synthetic declaration discovery error"}]
                        elif name == "missing_group_fields":
                            group = {"hooks": [hook]}
                        elif name == "wrong_cwd":
                            group["cwd"] = str(workspace.parent)
                        if trusted:
                            if name in ("extra_skill", "extra_claude_skill"):
                                relative = ".agents" if name == "extra_skill" else ".claude"
                                extra = workspace / relative / "skills/unselected/SKILL.md"
                                extra.parent.mkdir(parents=True)
                                extra.write_text("# Unselected synthetic Skill\n")
                            elif name in ("linked_prompt", "linked_config"):
                                target = trial / ("prompt.txt" if name == "linked_prompt" else "client-home/config.toml")
                                external = fixture.root / (name + ".txt")
                                external.write_bytes(target.read_bytes())
                                target.unlink()
                                target.symlink_to(external)
                        self.out.append({"id": message["id"], "result": {"data": [group]}})
                    elif method == "thread/start":
                        self.sent.append(message)
                        result = {"thread": {"id": THREAD}, "model": prepared["requested_executor_model"],
                                  "cwd": str(workspace), "approvalPolicy": "never",
                                  "activePermissionProfile": {"id": "trial"},
                                  "sandbox": {"type": "workspaceWrite", "networkAccess": False}}
                        if name == "expanded_permissions":
                            result["activePermissionProfile"]["extends"] = ":full-access"
                            result["sandbox"] = {"type": "dangerFullAccess"}
                        self.out.append({"id": message["id"], "result": result})
                    else:
                        super().send(message)
                        if method == "turn/start":
                            stop.set()

            peer = Peer()
            try:
                record = live.run_trial(trial, authorization=authorization,
                                        transport_factory=lambda **kwargs: peer, stop_event=stop,
                                        shutdown_grace_s=1, fsync=False, poll_s=0.01)
            except EvalKitError as exc:
                record = getattr(exc, "run_record", {"status": "prelaunch_refusal", "error": str(exc)})
            started = any(message.get("method") == "turn/start" for message in peer.sent)
            should_start = name in ("code_compatible_positive", "native_event")
            cases.append({"name": name, "event_basis": "native schema" if name == "native_event" else
                          "submitted code-compatible fake; not native metadata",
                          "expected_turn_start": should_start, "observed_turn_start": started,
                          "satisfied": started == should_start, "status": record["status"],
                          "error": record.get("error"), "closed": peer.closed,
                          "shutdown_issues": record.get("shutdown_issues"),
                          "methods": [m.get("method") for m in peer.sent],
                          "evidence": f"cases/{name}", "record": record})
            shutil.copytree(fixture.root, run / "cases" / name, symlinks=True)
        finally:
            fixture.tearDown()
    return {"schema_sha256": digest(schema_path), "native_event": native_event,
            "implementation": live.__file__, "cases": cases}


def regressions(repo, run, copied, env):
    plugin = repo / "plugins/general/agentic-execution"
    commands = (
        ("evalkit", copied / "evals", [sys.executable, "-B", "-m", "unittest", "discover", "-s", ".", "-p", "test_*.py", "-v"]),
        ("historical", plugin / "evals", [sys.executable, "-B", "-m", "unittest", "tests.test_replay_compat.LegacyCompatibilityTests.test_legacy_scenarios_and_files_are_not_modified", "-v"]),
        ("adapter", copied, [sys.executable, "-B", "-m", "unittest", "discover", "-s", str(copied / "codex"), "-v"]),
        ("skill", plugin, [sys.executable, "-B", "-m", "unittest", "discover", "-s", str(plugin / "skills/agentic-execution/tests"), "-v"]))
    results = []
    for name, cwd, command in commands:
        output = run / (name + ".txt")
        with output.open("xb") as handle:
            completed = subprocess.run(command, cwd=cwd, env=env, stdout=handle, stderr=subprocess.STDOUT)
        results.append({"name": name, "command": command, "cwd": str(cwd), "exit": completed.returncode,
                        "output": output.name, "sha256": digest(output),
                        "tail": output.read_text().splitlines()[-8:]})
    return results


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--attempt", required=True)
    parser.add_argument("--kind", choices=("evidence", "probes", "regression"), required=True)
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9]+", args.attempt):
        raise ValueError("Use a fresh alphanumeric attempt identity")
    repo = Path.cwd().resolve()
    plugin = repo / "plugins/general/agentic-execution"
    private = repo / TASK / "private-evidence/reviewer-workspaces/batch-B02"
    if private.is_symlink() or not private.is_dir() or private.resolve() != private:
        raise ValueError("Assigned private workspace must already exist and be unlinked")
    checked = subprocess.run(["git", "diff", "--exit-code", SNAPSHOT, "--", str(plugin),
                              ".agents/skills/agentic-execution"], cwd=repo, capture_output=True)
    if checked.returncode:
        raise ValueError("Current implementation differs from submitted Snapshot")
    run = private / args.attempt
    run.mkdir(mode=0o700)
    scratch = run / "tmp"
    scratch.mkdir(mode=0o700)
    env = dict(os.environ, TMPDIR=str(scratch), GIT_CEILING_DIRECTORIES=str(private),
               PYTHONDONTWRITEBYTECODE="1")
    for key in ("AE_REPLAY_CONFIG", "PYTHONPATH", "PYTHONPYCACHEPREFIX"):
        env.pop(key, None)
    os.environ.update({key: env[key] for key in ("TMPDIR", "GIT_CEILING_DIRECTORIES", "PYTHONDONTWRITEBYTECODE")})
    tempfile.tempdir = str(scratch)
    before = {rel: inventory(plugin / rel) for rel in COMPONENTS}
    record = {"snapshot": SNAPSHOT, "python": sys.version, "runner_sha256": digest(Path(__file__)),
              "inventory": before, "private_run": str(run)}
    if args.kind == "evidence":
        record["retained"] = check_retained(repo, before)
        record["installed_matches_canonical"] = inventory(repo / ".agents/skills/agentic-execution") == before["skills/agentic-execution"]
        failed = any(not record["retained"][name]["current_sources_match_record"] or
                     not record["retained"][name]["retained_copy_matches_record"] for name in ("full02", "skill02"))
    else:
        copied = run / "source"
        for rel in COMPONENTS:
            shutil.copytree(plugin / rel, copied / rel,
                            ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo"))
        if any(inventory(copied / rel) != before[rel] for rel in COMPONENTS):
            raise ValueError("Independent copy differs from source")
        if args.kind == "probes":
            record["probes"] = startup_probes(repo, run, copied)
            failed = any(not row["satisfied"] for row in record["probes"]["cases"])
        else:
            record["checks"] = regressions(repo, run, copied, env)
            failed = any(row["exit"] for row in record["checks"])
        record["copy_unchanged"] = all(inventory(copied / rel) == before[rel] for rel in COMPONENTS)
        failed |= not record["copy_unchanged"]
    record["sources_unchanged"] = all(inventory(plugin / rel) == before[rel] for rel in COMPONENTS)
    failed |= not record["sources_unchanged"]
    with (run / "result.json").open("x") as handle:
        json.dump(record, handle, indent=2)
        handle.write("\n")
    print(json.dumps({"kind": args.kind, "attempt": args.attempt, "failed_checks": bool(failed),
                      "sources_unchanged": record["sources_unchanged"], "result": str(run / "result.json")}))
    return int(bool(failed))


if __name__ == "__main__":
    raise SystemExit(main())
