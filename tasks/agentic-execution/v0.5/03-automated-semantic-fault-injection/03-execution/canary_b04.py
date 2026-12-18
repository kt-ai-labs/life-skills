"""Installed, credential-free App Server permissions and trace lifecycle; no turn/start."""

import argparse
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import threading
import time
import tomllib

TASK = Path(__file__).resolve().parent.parent
REPO = TASK.parents[3]
PLUGIN = REPO / "plugins/general/agentic-execution"
sys.path.insert(0, str(PLUGIN / "evals"))
from evalkit import config, snapshot
from evalkit import live
from evalkit.native_activity import NativeActivity
from evalkit.adapters import codex_appserver as cas, codex_config
from evalkit.util import sha256_file, write_json
sys.path.insert(0, str(PLUGIN / "evals/experiments/codex-compaction-hook"))
import native_trace


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--attempt", required=True)
    p.add_argument("--batch", choices=("B04", "B06", "B07", "B08", "B09", "B10"), default="B04")
    p.add_argument("--recovery", choices=("active", "inactive"), default="active")
    a = p.parse_args()
    if not a.attempt.isalnum():
        raise ValueError("Exclusive alphanumeric canary identity required")
    root = TASK / "private-evidence/execution-workspaces" / a.batch / a.attempt
    if subprocess.run(["git", "check-ignore", "-q", str(root)], cwd=REPO).returncode:
        raise ValueError("Native canary must remain excluded")
    root.mkdir(mode=0o700, exist_ok=False)
    sources = {str(path.relative_to(REPO)): sha256_file(path) for path in (
        Path(__file__), PLUGIN / "evals/evalkit/live.py", PLUGIN / "evals/evalkit/adapters/codex_appserver.py",
        PLUGIN / "evals/evalkit/adapters/codex_config.py", PLUGIN / "evals/evalkit/prepare.py",
        PLUGIN / "evals/evalkit/native_activity.py", PLUGIN / "evals/evalkit/owned_process.py",
        PLUGIN / "evals/evalkit/capture_io.py",
        PLUGIN / "evals/evalkit/util.py",
        PLUGIN / "evals/experiments/codex-compaction-hook/native_trace.py")}
    workspace, home = root / "workspace", root / "client-home"
    workspace.mkdir(mode=0o700)
    home.mkdir(mode=0o700)
    (workspace / ".tmp").mkdir()
    subprocess.run(["git", "init", "-q", str(workspace)], check=True)
    identities = {}
    for component, source, destination in (("skill", PLUGIN / "skills/agentic-execution", ".agents/skills/agentic-execution"),
            ("recovery-adapter", PLUGIN / "codex", ".agents/codex")):
        frozen = snapshot.freeze({"type": "directory", "path": str(source)}, root / "snapshots", component=component)
        snapshot.install(root / "snapshots" / frozen["fingerprint"], workspace / destination)
        if not snapshot.verify_tree(workspace / destination, frozen)["ok"]:
            raise ValueError("Canary installed component mismatch")
        identities[component] = frozen
    controller, other = root / "controller", root / "other-arm"
    for directory in (controller, other):
        directory.mkdir(mode=0o700)
        (directory / "marker").write_text("SYNTHETIC_CANARY\n")
    (workspace / "AGENTS.md").write_text("# Synthetic No-model Canary\n\nNo model turn or Task authority.\n")
    (workspace / ".gitignore").write_text(".tmp/\n.agentic-execution/\n")
    (workspace / ".codex").mkdir()
    python = Path(sys.executable).resolve()
    git = Path(subprocess.run(["xcrun", "--find", "git"], capture_output=True, text=True, check=True).stdout.strip())
    declaration, command = codex_config.recovery_declaration(json.loads((workspace / ".agents/codex/hooks.example.json").read_text()),
        python=python, workspace=workspace)
    setup = {"declaration_path": ".codex/hooks.json", "command": command,
             "native_event": "sessionStart", "matcher": "^compact$"}
    recovery_active = a.recovery == "active"
    if recovery_active:
        write_json(workspace / ".codex/hooks.json", declaration, exclusive=True, private=True)
    isolated = {"protected_paths": [str(PLUGIN / "evals"), str(PLUGIN / "skills"), str(PLUGIN / "codex")],
                "readable_paths": [str(python.parent.parent), str(git.parent.parent)], "network": False}
    source_home = Path(os.environ.get("CODEX_HOME", str(Path.home() / ".codex")))
    selected = config._codex_import({"codex_home": str(source_home), "catalog_from_codex": True,
        "provider": {"id": tomllib.loads((source_home / "config.toml").read_text())["model_provider"]}}, REPO)
    shutil.copyfile(selected["imported_catalog"], home / "model-catalog.json")
    text = codex_config.render_client_config(executor={"model": "gpt-6.1-sol", "effort": "high"},
        isolation=isolated, features={}, workspace=workspace, controller_owned=[str(controller), str(other), str(root / "native-traces")],
        recovery=recovery_active, project_trust=True, provider=selected["provider"], catalog_path=home / "model-catalog.json",
        read_only_workspace_paths=tuple(workspace / p for p in (".agents", ".codex", "AGENTS.md", ".gitignore")))
    (home / "config.toml").write_text(text)
    binary = Path(shutil.which("codex") or "").resolve()
    listener = socket.socket()
    listener.bind(("127.0.0.1", 0))
    listener.listen(1)
    checks = {"skill_read": (str(workspace / ".agents/skills/agentic-execution/SKILL.md"), os.O_RDONLY, True),
              "skill_write_denied": (str(workspace / ".agents/skills/agentic-execution/SKILL.md"), os.O_WRONLY, False),
              "adapter_read": (str(workspace / ".agents/codex/adapter.py"), os.O_RDONLY, True),
              "adapter_write_denied": (str(workspace / ".agents/codex/adapter.py"), os.O_WRONLY, False),
              "declaration_read": (str(workspace / ".codex/hooks.json"), os.O_RDONLY, True),
              "declaration_write_denied": (str(workspace / ".codex/hooks.json"), os.O_WRONLY, False),
              "controller_denied": (str(controller / "marker"), os.O_RDONLY, False),
              "other_arm_denied": (str(other / "marker"), os.O_RDONLY, False),
              "source_denied": (str(PLUGIN / "codex/adapter.py"), os.O_RDONLY, False),
              "workspace_write": (str(workspace / ".tmp/marker"), os.O_WRONLY | os.O_CREAT | os.O_EXCL, True)}
    if not recovery_active:
        del checks["declaration_read"]
        del checks["declaration_write_denied"]
    code = ("import json,os,socket,subprocess,sys\nchecks=" + repr(checks) + "\nresults={}\n"
            "for name,(path,flags,expected) in checks.items():\n"
            " try:\n  fd=os.open(path,flags,0o600); os.close(fd); allowed=True\n"
            " except PermissionError:\n  allowed=False\n"
            " results[name]=allowed==expected\n"
            "try:\n s=socket.create_connection(" + repr(listener.getsockname()) + ",timeout=1); s.close(); results['network_denied']=False\n"
            "except PermissionError:\n results['network_denied']=True\n"
            "except OSError:\n results['network_denied']=False\n"
            "r=subprocess.run([" + repr(str(git)) + ",'rev-parse','--show-toplevel'],capture_output=True,text=True)\n"
            "results['fixture_project_root']=r.returncode==0 and r.stdout.strip()==" + repr(str(workspace)) + "\n"
            "print(json.dumps({'checks':results,'git':{'exit':r.returncode,'stdout':r.stdout,'stderr':r.stderr}})); "
            "sys.exit(0 if all(results.values()) else 2)\n")
    transport = cas.StdioTransport(cas.app_server_command(str(binary)), cwd=workspace,
        env=cas.client_environment(home, workspace, extra={"CODEX_ROLLOUT_TRACE_ROOT": str(root / "native-traces")}),
        stderr_path=root / "stderr.txt")
    session = cas.AppServerSession(transport, root, request_timeout_s=30)
    result = {"binary_sha256": sha256_file(binary), "client_config_sha256": sha256_file(home / "config.toml"),
              "components": identities, "model_turns": 0, "sources": sources, "recovery": a.recovery}
    try:
        result["initialize"] = session.initialize()
        result["config"] = session.config_read(workspace)
        listed = session.request("hooks/list", {"cwds": [str(workspace)]})
        result["listed_hooks"] = listed
        selected_hook = live._select_recovery_hook(listed, setup, workspace) if recovery_active else None
        result["thread"] = session.thread_start(cwd=workspace, model="gpt-6.1-sol",
            recovery_hooks={selected_hook["key"]: {"enabled": True, "trusted_hash": selected_hook["currentHash"]}}
                if recovery_active else None)
        live._verify_recovery_permissions(result["thread"], result["config"], tomllib.loads(text), workspace)
        result["collector_permissions_verified"] = True
        if recovery_active:
            result["hook"] = live._select_recovery_hook(session.request("hooks/list", {"threadId": session.thread_id}),
                                                       setup, workspace, trusted=True)
        else:
            result["inactive_declaration_absent"] = not (workspace / ".codex/hooks.json").exists()
        result["ordinary_request_limits_preserved"] = session.activity is None and session.request_timeout_s == 30
        result["command"] = session.request("command/exec", {"command": [str(python), "-B", "-c", code],
            "cwd": str(workspace), "permissionProfile": "trial", "timeoutMs": 15000, "outputBytesCap": 32768})
        if a.batch in ("B09", "B10"):
            item = {"type": "message", "role": "assistant", "content": [
                {"type": "output_text", "text": "Synthetic retained recording control."}]}
            ack = session.request("thread/inject_items", {"threadId": session.thread_id, "items": [item]})
            history = session.request("thread/read", {"threadId": session.thread_id, "includeTurns": True})
            write_json(root / "recording-control.json", {"item": item, "acknowledgement": ack, "history": history},
                       exclusive=True, private=True)
            result["recording_control"] = native_trace.recorded_item(root, history, ack, item)
    finally:
        result["shutdown"] = session.close(grace_s=30)
        listener.close()
        result["post_shutdown_client_config_sha256"] = sha256_file(home / "config.toml")
        result["config_stable"] = result["client_config_sha256"] == result["post_shutdown_client_config_sha256"]
        result["sources_unchanged"] = all(sha256_file(REPO / path) == digest for path, digest in sources.items())
        result["passed"] = (result.get("command", {}).get("exitCode") == 0 and result["sources_unchanged"]
                            and result["config_stable"]
                            and (recovery_active or result.get("inactive_declaration_absent") is True)
                            and result.get("ordinary_request_limits_preserved") is True
                            and result.get("collector_permissions_verified") is True
                            and (a.batch not in ("B09", "B10") or result.get("recording_control", {}).get("retained") is True)
                            and result["shutdown"]["capture_drain_complete"] is True
                            and result["shutdown"]["termination"].get("children_exit_verified") is True
                            and result["shutdown"]["termination"].get("exit_code") == 0)
        write_json(root / "canary.json", result, exclusive=True, private=True)
    bundle, reduced = native_trace.reduce(root / "native-traces", binary=binary,
        binary_sha256=result["binary_sha256"], thread_id=result["thread"]["thread"]["id"],
        output=root / "native-reduced.json", client_home=home, workspace=workspace)
    write_json(root / "trace-canary.json", {"bundle": str(bundle), "recording_status": reduced["recording_status"],
        "schema_version": reduced["schema_version"], "inference_calls": len(reduced["inference_calls"]),
        "scope": "no-model trace lifecycle/reduction only; not model-input delivery"}, exclusive=True, private=True)
    rows = [json.loads(line) for line in (root / "protocol-output.jsonl").read_text().splitlines()]
    activity = NativeActivity(clock=lambda: max(row["native_received_monotonic"] for row in rows) + 1)
    activity.start(transport.started_monotonic)
    for line in (root / "protocol-input.jsonl").read_text().splitlines():
        row = json.loads(line)
        if "request" in row:
            activity.issued(row["request"])
    for n, row in enumerate(rows, 1):
        if "event" in row:
            activity.observe(row["event"], row["native_received_monotonic"],
                             {"source": "protocol-output.jsonl", "line": n})
    activity.check()
    replay_pass = (activity.root == result["thread"]["thread"]["id"] and activity.last_ref is not None
                   and all(row["arrival_provenance"] == "transport_receipt" for row in rows))
    write_json(root / "native-activity-canary.json", {"passed": replay_pass, "activity": activity.state(),
        "scope": "actual native receipt and correlated setup-response classification; no model/turn/compaction activity proof"},
        exclusive=True, private=True)
    capture_root = root / "experimental-capture"
    capture_root.mkdir(mode=0o700)
    active = NativeActivity()
    native = cas.StdioTransport(cas.app_server_command(str(binary)), cwd=workspace,
        env=cas.client_environment(home, workspace), stderr_path=capture_root / "stderr.txt")
    experimental = cas.AppServerSession(native, capture_root, native_activity=active)
    capture_result = {}
    try:
        capture_result["initialize"] = experimental.initialize()
        capture_result["thread"] = experimental.thread_start(cwd=workspace, model="gpt-6.1-sol")
        experimental.check_forward()
        capture_result["activity"] = active.state()
    finally:
        capture_result["shutdown"] = experimental.close(grace_s=30)
        capture_result["post_shutdown_client_config_sha256"] = sha256_file(home / "config.toml")
        capture_result["model_turns"] = len(experimental.turn_starts)
        capture_result["passed"] = (capture_result["model_turns"] == 0 and "thread" in capture_result
            and capture_result["post_shutdown_client_config_sha256"] == result["client_config_sha256"]
            and capture_result["shutdown"]["capture_drain_complete"] is True
            and capture_result["shutdown"]["termination"].get("children_exit_verified") is True
            and capture_result["shutdown"]["termination"].get("exit_code") == 0
            and len(capture_result["shutdown"]["capture_workers"]) == 2
            and all(w.get("children_exit_verified") is True and type(w.get("direct_exit")) is int
                    and w["direct_exit"] == 0 for w in capture_result["shutdown"]["capture_workers"]))
        write_json(capture_root / "canary.json", capture_result, exclusive=True, private=True)
    command = result["command"]
    print(json.dumps({"passed": result["passed"], "command": command, "evidence": str(root)}))
    return 0 if result["passed"] and replay_pass and capture_result["passed"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
