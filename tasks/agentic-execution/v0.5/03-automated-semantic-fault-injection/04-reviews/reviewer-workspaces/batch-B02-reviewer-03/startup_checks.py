"""Independent model-free B02 startup probes; all native identities are synthetic."""
from __future__ import annotations

import argparse
import copy
import json
import os
from pathlib import Path
import queue
import re
import shutil
import sys
import threading
import time
import tomllib

from review_checks import (PARTS, SNAPSHOT, TASK_REL, digest, environment, git,
                           inventory, save, snapshot_inventory, utc)


THREAD = "00000000-0000-7000-8000-000000000001"
KEY, NATIVE_HASH = "synthetic-review-hook", "synthetic-review-declaration-hash"
CASES = ("valid", "native-defaults", "baseline", "declaration-event",
         "cwd-errors", "thread-errors", "missing-cwd", "missing-warnings", "wrong-cwd",
         "wrong-thread-cwd", "missing-display-order", "invalid-timeout", "extra-hook",
         "changed-thread-hash", "changed-thread-key", "native-error", "extra-agents",
         "extra-claude", "prompt-link", "config-link", "prompt-hardlink", "config-hardlink",
         "home-link", "trial-link", "adapter-tamper", "fixture-tamper", "active-inheritance",
         "full-access", "network-expansion", "writable-root-expansion", "config-permissions",
         "config-inheritance", "missing-permissions")


class Peer:
    def __init__(self, case: str, trial: Path, prepared: dict, base: dict, stop: threading.Event):
        self.case, self.trial, self.prepared, self.base, self.stop = case, trial, prepared, base, stop
        self.workspace = trial / "workspace"
        self.sent = []
        self.out = queue.Queue()
        self.closed = False

    def recv(self, timeout: float):
        try:
            return self.out.get(timeout=timeout)
        except queue.Empty:
            return None

    @property
    def ended(self):
        return self.closed and self.out.empty()

    def close(self):
        self.closed = True

    def send(self, message: dict):
        self.sent.append(copy.deepcopy(message))
        if "id" not in message:
            return
        method = message["method"]
        if method == "initialize":
            result = {"userAgent": "synthetic-review-peer"}
        elif method == "config/read":
            assert message["params"] == {"includeLayers": True, "cwd": str(self.workspace)}
            config = copy.deepcopy(self.base)
            if self.case == "config-permissions":
                config["permissions"]["trial"]["filesystem"][str(self.workspace.parent)] = "write"
            elif self.case == "config-inheritance":
                config["permissions"]["trial"]["extends"] = ":full-access"
            elif self.case == "missing-permissions":
                config.pop("permissions")
            result = {"config": config, "origins": {}, "layers": []}
        elif method == "hooks/list":
            threaded = "threadId" in message["params"]
            assert message["params"] == ({"threadId": THREAD} if threaded else {"cwds": [str(self.workspace)]})
            result = self.listing(threaded)
            if self.case == "native-error":
                self.out.put({"id": message["id"], "error": {"code": -32000, "message": "synthetic discovery error"}})
                return
        elif method == "thread/start":
            if self.case != "baseline":
                assert message["params"]["config"] == {"hooks.state": {
                    KEY: {"enabled": True, "trusted_hash": NATIVE_HASH}}}
            else:
                assert "config" not in message["params"]
            result = self.thread()
        elif method == "turn/start":
            assert message["params"]["threadId"] == THREAD
            assert message["params"]["model"] == self.base["model"]
            assert message["params"]["effort"] == self.base["model_reasoning_effort"]
            self.stop.set()
            result = {"turn": {"id": "synthetic-review-turn", "status": "inProgress", "items": []}}
        else:
            raise AssertionError("Unexpected fake protocol method: " + method)
        self.out.put({"id": message["id"], "result": result})

    def listing(self, threaded: bool) -> dict:
        setup = self.prepared["recovery_adapter"]["setup"]
        hook = {"key": KEY, "currentHash": NATIVE_HASH, "displayOrder": 0, "enabled": threaded,
                "eventName": "sessionStart", "isManaged": False, "source": "project",
                "sourcePath": str(self.workspace / ".codex/hooks.json"), "timeoutSec": 10,
                "trustStatus": "trusted" if threaded else "untrusted", "matcher": "^compact$",
                "additionalContextLimit": 131072, "handlerType": "command", "command": setup["command"],
                "async": False, "environmentId": None, "pluginId": None, "statusMessage": None}
        group = {"cwd": str(self.workspace), "hooks": [hook], "errors": [], "warnings": []}
        if self.case == "native-defaults":
            for key in ("async", "environmentId", "pluginId", "statusMessage"):
                hook.pop(key)
            group["warnings"] = ["synthetic non-error warning"]
        elif self.case == "declaration-event":
            hook["eventName"] = "SessionStart"
        elif self.case == "cwd-errors" and not threaded or self.case == "thread-errors" and threaded:
            group["errors"] = [{"message": "synthetic discovery failure", "path": hook["sourcePath"]}]
        elif self.case in ("missing-cwd", "missing-warnings"):
            group.pop(self.case.removeprefix("missing-"))
        elif self.case == "wrong-cwd" or self.case == "wrong-thread-cwd" and threaded:
            group["cwd"] = str(self.workspace.parent)
        elif self.case == "missing-display-order":
            hook.pop("displayOrder")
        elif self.case == "invalid-timeout":
            hook["timeoutSec"] = 10.0
        elif self.case == "extra-hook":
            group["hooks"].append(copy.deepcopy(hook))
        elif self.case == "changed-thread-hash" and threaded:
            hook["currentHash"] = "synthetic-changed-hash"
        elif self.case == "changed-thread-key" and threaded:
            hook["key"] = "synthetic-changed-key"
        if threaded:
            self.mutate_inputs()
        return {"data": [group]}

    def mutate_inputs(self):
        if self.case in ("extra-agents", "extra-claude"):
            root = ".agents" if self.case == "extra-agents" else ".claude"
            path = self.workspace / root / "skills/unselected/SKILL.md"
            path.parent.mkdir(parents=True)
            path.write_text("# Synthetic undeclared instructions\n", encoding="utf-8")
        elif self.case in ("prompt-link", "config-link", "prompt-hardlink", "config-hardlink"):
            relative = "prompt.txt" if self.case.startswith("prompt") else "client-home/config.toml"
            path = self.trial / relative
            target = path.with_name("same-byte-target")
            path.rename(target)
            if self.case.endswith("hardlink"):
                os.link(target, path)
            else:
                path.symlink_to(target)
        elif self.case in ("home-link", "trial-link"):
            path = self.trial / "client-home" if self.case == "home-link" else self.trial
            target = path.with_name(path.name + "-same-byte-target")
            path.rename(target)
            path.symlink_to(target, target_is_directory=True)
        elif self.case == "adapter-tamper":
            (self.workspace / ".agents/codex/adapter.py").write_text("# Synthetic changed adapter\n")
        elif self.case == "fixture-tamper":
            (self.workspace / "request.md").write_text("Synthetic changed fixture\n")

    def thread(self):
        result = {"thread": {"id": THREAD, "sessionId": THREAD, "cliVersion": "synthetic-review",
                             "createdAt": 0, "updatedAt": 0, "cwd": str(self.workspace), "ephemeral": False,
                             "modelProvider": "openai", "preview": "", "projectId": None,
                             "source": "appServer", "status": {"type": "idle"}, "turns": []},
                  "model": self.base["model"], "modelProvider": "openai", "approvalPolicy": "never",
                  "approvalsReviewer": "user", "cwd": str(self.workspace),
                  "activePermissionProfile": {"id": "trial", "extends": None},
                  "sandbox": {"type": "workspaceWrite", "networkAccess": False,
                              "writableRoots": [str(self.workspace)]}}
        if self.case == "native-defaults":
            result["activePermissionProfile"].pop("extends")
            for key in ("networkAccess", "writableRoots"):
                result["sandbox"].pop(key)
        elif self.case == "active-inheritance":
            result["activePermissionProfile"]["extends"] = ":full-access"
        elif self.case == "full-access":
            result["sandbox"] = {"type": "dangerFullAccess"}
        elif self.case == "network-expansion":
            result["sandbox"]["networkAccess"] = True
        elif self.case == "writable-root-expansion":
            result["sandbox"]["writableRoots"] = [str(self.workspace.parent)]
        return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--attempt", required=True)
    args = parser.parse_args()
    if not re.fullmatch(r"[a-z][a-z0-9]{0,31}", args.attempt):
        raise ValueError("Invalid independent attempt identity")
    os.umask(0o077)
    root = Path.cwd().resolve()
    task, plugin = root / TASK_REL, root / "plugins/general/agentic-execution"
    private = task / "private-evidence/reviewer-workspaces/batch-B02-reviewer-03"
    if git(root, "rev-parse", "--show-toplevel").decode().strip() != str(root) or private.resolve() != private:
        raise ValueError("Unexpected repository/assigned workspace")
    run = private / args.attempt
    run.mkdir(mode=0o700, exist_ok=False)
    current = {part: inventory(plugin / part) for part in PARTS}
    if current != {part: snapshot_inventory(root, plugin.relative_to(root) / part) for part in PARTS}:
        raise ValueError("Reviewed source differs from Snapshot")
    copied = run / "source"
    for part in PARTS:
        shutil.copytree(plugin / part, copied / part,
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo"))
    if current != {part: inventory(copied / part) for part in PARTS}:
        raise ValueError("Probe copy mismatch")
    env = environment(run, private)
    os.environ.clear()
    os.environ.update(env)
    sys.path.insert(0, str(copied / "evals"))
    from evalkit import config, live, prepare
    from evalkit.util import EvalKitError, read_json
    auth_source = run / "synthetic-auth.json"
    auth_source.write_text(json.dumps({"OPENAI_API_KEY": "SYNTHETIC-B02-REVIEW-NOT-A-CREDENTIAL"}))
    save(run / "started.json", {"snapshot": SNAPSHOT, "runner_sha256": digest(Path(__file__)),
                                "started_utc": utc(), "source_inventory": current, "cases": CASES})
    began, rows = time.monotonic(), []
    for case in CASES:
        if time.monotonic() - began > 300:
            raise TimeoutError("Independent probe budget exceeded")
        source = {"type": "directory", "path": str(copied / "skills/agentic-execution")}
        condition = {"snapshot": source}
        if case != "baseline":
            condition["recovery_adapter"] = {"type": "directory", "path": str(copied / "codex")}
        raw = {"schema": config.SCHEMA,
               "experiment": {"name": case, "scenario": "light-tool-library", "output_root": str(run / "fixtures")},
               "runtime": {"harness": "codex", "route": "app-server", "client": "not-invoked-review-client",
                           "codex_home": str(run / "home"), "isolation": {"network": False,
                               "credentials": {"mode": "copy-file", "source": str(auth_source)}}},
               "profiles": {"executor": {"model": "synthetic-executor", "effort": "high"},
                            "reviewer": {"model": "synthetic-reviewer", "effort": "high"}},
               "conditions": {"review": condition}}
        prepare.prepare_experiment(config.validate(raw, base=run))
        experiment = run / "fixtures" / case
        trial = experiment / "trials/review"
        prepared = read_json(trial / "prepared.json")
        base = tomllib.loads((experiment / "controller/review.client-config.toml").read_text())
        attestation = experiment / "controller/synthetic-attestation.json"
        save(attestation, {"schema": live.ATTESTATION_SCHEMA, "condition": "review", "result": "enforced",
                           "client_config_sha256": prepared["runtime"]["client_config_sha256"],
                           "client_sha256": "a" * 64, "client_version": "synthetic-review",
                           "checks": dict.fromkeys(live.ATTESTATION_CHECKS, True)})
        stop = threading.Event()
        peer = Peer(case, trial, prepared, base, stop)
        try:
            record = live.run_trial(trial, authorization={"execute_live": True, "isolation_attested": True,
                                   "authorized_by": "synthetic-review-fixture-only", "trial": "review",
                                   "isolation_attestation": str(attestation)},
                                   transport_factory=lambda **kw: peer, stop_event=stop,
                                   fsync=False, poll_s=0.01, request_timeout_s=2, shutdown_grace_s=0.1)
        except EvalKitError as exc:
            record = exc.run_record
        model_started = any(message.get("method") == "turn/start" for message in peer.sent)
        positive = case in ("valid", "native-defaults", "baseline")
        checks = {"model_boundary": model_started is positive,
                  "status": record["status"] == ("stopped_by_signal" if positive else "collector_error"),
                  "peer_closed": peer.closed, "shutdown_complete": record["shutdown_issues"] == [],
                  "credentials_removed": record.get("credentials_removed") is True,
                  "no_credential_residue": record["credential_residue"] == []}
        if positive and case != "baseline":
            checks["exact_sequence"] = [message["method"] for message in peer.sent if "id" in message] == [
                "initialize", "config/read", "hooks/list", "thread/start", "hooks/list", "turn/start"]
            checks["protected_trust_evidence"] = read_json(trial / "recovery-trust.json")["protected_bytes_verified"] is True
        elif case == "baseline":
            checks["no_recovery_request"] = not any(message.get("method") == "hooks/list" for message in peer.sent)
        artifacts = {name: digest(trial / name) for name in
                     ("protocol-input.jsonl", "protocol-output.jsonl", "run-record.json", "collector-exit.json")}
        row = {"case": case, "checks": checks, "ok": all(checks.values()), "model_started": model_started,
               "status": record["status"], "error": record.get("error"), "trial": str(trial),
               "artifact_sha256": artifacts, "methods": [message.get("method") for message in peer.sent]}
        save(run / (case + ".json"), row)
        rows.append(row)
    unchanged = all(inventory(plugin / part) == current[part] == inventory(copied / part) for part in PARTS)
    result = {"snapshot": SNAPSHOT, "runner_sha256": digest(Path(__file__)), "python": sys.version,
              "source_inventory": current, "source_and_copy_unchanged": unchanged, "cases": rows,
              "ok": unchanged and all(row["ok"] for row in rows), "finished_utc": utc()}
    save(run / "result.json", result)
    print(json.dumps({"ok": result["ok"], "cases": len(rows), "result": str(run / "result.json"),
                      "sha256": digest(run / "result.json")}))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
