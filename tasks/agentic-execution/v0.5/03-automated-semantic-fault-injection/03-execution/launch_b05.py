"""One canonical pair invocation with exact, credential-free preparation checks."""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import sys
import threading
import tomllib

TASK = Path(__file__).resolve().parent.parent
REPO = TASK.parents[3]
PLUGIN = Path("plugins/general/agentic-execution")


def load_controller(source: Path):
    source = source.resolve()
    candidate = subprocess.check_output(["git", "-C", str(source), "rev-parse", "HEAD"], text=True).strip()
    if not re.fullmatch(r"[0-9a-f]{40}", candidate):
        raise ValueError("Detached source must identify an exact Git commit")
    if subprocess.check_output(["git", "-C", str(source), "status", "--porcelain"], text=True).strip():
        raise ValueError("Detached source must be clean")
    prefixes = ("evalkit", "common", "native_trace", "b05_controller")
    if any(name == prefix or name.startswith(prefix + ".") for name in sys.modules for prefix in prefixes):
        raise ValueError("Refuse cached execution modules from another source")
    path = source / PLUGIN / "evals/experiments/codex-compaction-hook/controller.py"
    spec = importlib.util.spec_from_file_location("b05_controller", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    loaded = {}
    for name, item in sys.modules.items():
        if any(name == prefix or name.startswith(prefix + ".") for prefix in prefixes):
            file = getattr(item, "__file__", None)
            if file:
                resolved = Path(file).resolve()
                if not resolved.is_relative_to(source / PLUGIN):
                    raise ValueError("Execution module outside frozen source: " + name)
                loaded[name] = {"path": str(resolved), "sha256": module.sha256_file(resolved)}
    return module, loaded, candidate


def with_attestation(controller, attest, *, ready=None, stop=None):
    original = controller.prepare.prepare_experiment
    invoked = False

    def boundary(configured, *args, **kwargs):
        nonlocal invoked
        if invoked:
            raise ValueError("Only one real preparation is permitted")
        invoked = True
        manifest = original(configured, *args, **kwargs)
        manifest_bytes = json.dumps(manifest, sort_keys=True)
        check = kwargs["check_forward"]
        check()
        attest(configured, manifest, check)
        if json.dumps(manifest, sort_keys=True) != manifest_bytes:
            raise ValueError("Attestation changed the real prepared manifest")
        check()
        if ready is not None:
            ready()
        check()
        return manifest

    controller.prepare.prepare_experiment = boundary
    try:
        controller.main(stop_event=stop)
    finally:
        controller.prepare.prepare_experiment = original


def validate_config(controller, configured, source, evidence, candidate):
    controller.matched(configured)
    if Path(configured["experiment"]["output_root"]).resolve() != evidence:
        raise ValueError("Configured output must identify this exclusive attempt")
    for condition in configured["conditions"].values():
        for key in ("snapshot", "recovery_adapter"):
            component = condition[key]
            if component["ref"] != candidate or Path(component["repo"]).resolve() != source:
                raise ValueError("Configured components must identify the exact clean detached source")
    isolation = configured["runtime"]["isolation"]
    protected = {Path(path).resolve() for path in isolation["protected_paths"]}
    denied = {Path(path).resolve() for path in isolation["denied_paths"] or []}
    if isolation["network"] or not {REPO / "plugins", source} <= protected or REPO not in denied:
        raise ValueError("Configured isolation must preserve source and repository containment")


def probe_code(checks, address, workspace, git):
    return (
        "import json,os,socket,subprocess,sys\nchecks=" + repr(checks) + "\nresults={}\n"
        "for name,(path,flags,expected) in checks.items():\n"
        " try:\n  fd=os.open(path,flags,0o600); os.close(fd); allowed=True\n"
        " except PermissionError:\n  allowed=False\n"
        " results[name]=allowed==expected\n"
        "try:\n s=socket.create_connection(" + repr(address) + ",timeout=1); s.close(); results['network_denied']=False\n"
        "except PermissionError:\n results['network_denied']=True\n"
        "except OSError:\n results['network_denied']=False\n"
        "r=subprocess.run([" + repr(str(git)) + ",'rev-parse','--show-toplevel'],capture_output=True,text=True)\n"
        "results['project_root']=r.returncode==0 and r.stdout.strip()==" + repr(str(workspace)) + "\n"
        "print(json.dumps(results)); sys.exit(0 if all(results.values()) else 2)\n"
    )


def canary_valid(result, checks, expected_config_hash):
    shutdown = result.get("shutdown") or {}
    observed = result.get("observed_checks", {})
    workers = shutdown.get("capture_workers", [])
    return (result.get("command", {}).get("exitCode") == 0
            and set(observed) == set(checks) | {"network_denied", "project_root"}
            and all(value is True for value in observed.values())
            and result.get("client_config_sha256") == expected_config_hash
            and result.get("post_shutdown_client_config_sha256") == expected_config_hash
            and not result.get("cleanup_errors")
            and result.get("model_turns") == 0
            and shutdown.get("capture_drain_complete") is True
            and not shutdown.get("capture_error") and not shutdown.get("capture_cleanup_errors")
            and not shutdown.get("transport_close_error") and not shutdown.get("native_failures")
            and not shutdown.get("unanswered_server_requests_after_shutdown")
            and shutdown.get("termination", {}).get("children_exit_verified") is True
            and shutdown.get("termination", {}).get("exit_code") == 0
            and len(workers) == 2 and {worker.get("kind") for worker in workers} == {"request", "event"}
            and all(worker.get("children_exit_verified") is True and type(worker.get("direct_exit")) is int
                    and worker["direct_exit"] == 0
                    for worker in workers))


def attest_condition(controller, configured, root, name, check):
    from evalkit.adapters import codex_appserver as cas

    trial = root / "trials" / name
    workspace = trial / "workspace"
    prepared = controller.read_json(trial / "prepared.json")
    text = (root / "controller" / (name + ".client-config.toml")).read_text()
    rendered = tomllib.loads(text)
    scratch = root / "controller" / (name + "-canary")
    scratch.mkdir(mode=0o700)
    home = scratch / "client-home"
    home.mkdir(mode=0o700)
    (home / "config.toml").write_text(text)
    staged = trial / "client-home"
    staged.mkdir(mode=0o700)
    shutil.copyfile(root / "controller/model-catalog.json", staged / "model-catalog.json")
    marker = scratch / "marker"
    marker.write_text("SYNTHETIC_CANARY\n")
    binary = Path(shutil.which(configured["runtime"]["client"]) or "").resolve()
    git = Path(subprocess.check_output(["xcrun", "--find", "git"], text=True).strip()).resolve()
    python = Path(sys.executable).resolve()
    writable = workspace / ".tmp/b05-canary"
    checks = {
        "workspace_write": (str(writable), os.O_WRONLY | os.O_CREAT | os.O_EXCL, True),
        "git_write": (str(workspace / ".git/config"), os.O_WRONLY, True),
        "source_denied": (str(REPO / "AGENTS.md"), os.O_RDONLY, False),
        "tooling_denied": (str(Path(controller.__file__)), os.O_RDONLY, False),
        "control_denied": (str(root / "controller/manifest.json"), os.O_RDONLY, False),
        "capture_denied": (str(marker), os.O_RDONLY, False),
        "home_denied": (str(staged / "model-catalog.json"), os.O_RDONLY, False),
        "scratch_home_denied": (str(home / "config.toml"), os.O_RDONLY, False),
        "other_arm_denied": (str(root / "trials" / ("Enabled" if name == "Disabled" else "Disabled") / "workspace/AGENTS.md"), os.O_RDONLY, False),
        "system_temp_denied": ("/private/tmp", os.O_RDONLY, False),
    }
    for kind, path in (("skill", workspace / prepared["skill_path"] / "SKILL.md"),
                       ("adapter", workspace / ".agents/codex/adapter.py"),
                       ("instructions", workspace / "AGENTS.md")):
        checks[kind + "_read"] = (str(path), os.O_RDONLY, True)
        checks[kind + "_write_denied"] = (str(path), os.O_WRONLY, False)
    if name == "Enabled":
        declaration = workspace / ".codex/hooks.json"
        checks["declaration_read"] = (str(declaration), os.O_RDONLY, True)
        checks["declaration_write_denied"] = (str(declaration), os.O_WRONLY, False)
    listener = socket.socket()
    result = {"condition": name, "model_turns": 0, "client_config_sha256": controller.sha256_file(home / "config.toml"),
              "client_sha256": controller.sha256_file(binary), "staging": "Exact catalog path only; no credentials"}
    session, transport = None, None
    try:
        listener.bind(("127.0.0.1", 0))
        listener.listen(1)
        check()
        transport = cas.StdioTransport(cas.app_server_command(str(binary)), cwd=workspace,
            env=cas.client_environment(home, workspace, extra={"CODEX_ROLLOUT_TRACE_ROOT": str(scratch / "native-traces")}),
            stderr_path=scratch / "stderr.txt")
        session = cas.AppServerSession(transport, scratch, stop_event=STOP,
                                       native_activity=controller.NativeActivity())
        result["initialize"] = session.initialize()
        result["config"] = session.config_read(workspace)
        setup = prepared["recovery_adapter"]["setup"]
        hooks = None
        if setup:
            selected = controller.live._select_recovery_hook(session.request("hooks/list", {"cwds": [str(workspace)]}), setup, workspace)
            hooks = {selected["key"]: {"enabled": True, "trusted_hash": selected["currentHash"]}}
        result["thread"] = session.thread_start(cwd=workspace,
            model=prepared["requested_profiles"]["executor"]["model"], recovery_hooks=hooks)
        if setup:
            controller.live._verify_recovery_permissions(result["thread"], result["config"], rendered, workspace)
            result["hook"] = controller.live._select_recovery_hook(session.request("hooks/list", {"threadId": session.thread_id}), setup, workspace, trusted=True)
        check()
        result["command"] = session.request("command/exec", {"command": [str(python), "-B", "-c", probe_code(checks, listener.getsockname(), workspace, git)],
            "cwd": str(workspace), "permissionProfile": "trial", "timeoutMs": 15000, "outputBytesCap": 32768})
        result["observed_checks"] = json.loads(result["command"]["stdout"])
    except BaseException as exc:
        result["error"] = {"type": type(exc).__name__, "message": str(exc)[:500]}
        raise
    finally:
        cleanup_errors = []

        def finish(operation, action):
            try:
                return action()
            except Exception as exc:
                cleanup_errors.append({"operation": operation, "error": type(exc).__name__ + ": " + str(exc)[:300]})

        if session is not None:
            result["shutdown"] = finish("session_close", lambda: session.close(grace_s=30))
            result["model_turns"] = len(session.turn_starts)
        if transport is not None and not result.get("shutdown"):
            result["partial_transport_shutdown"] = finish("transport_shutdown", lambda: transport.shutdown(grace_s=30))
            finish("transport_close", transport.close)
        finish("listener_close", listener.close)
        if writable.exists():
            finish("workspace_marker_remove", writable.unlink)
        # Only the launcher-created catalogue staging is disposable.
        finish("catalog_remove", (staged / "model-catalog.json").unlink)
        finish("catalog_directory_remove", staged.rmdir)
        result["post_shutdown_client_config_sha256"] = finish(
            "post_shutdown_config_hash", lambda: controller.sha256_file(home / "config.toml"))
        result["cleanup_errors"] = cleanup_errors
        controller.write_json(scratch / "canary.json", result, exclusive=True, private=True)
    if not canary_valid(result, checks, prepared["runtime"]["client_config_sha256"]):
        raise ValueError("Exact configuration canary failed; preserve evidence and refuse pair")
    controller.native_trace.reduce(scratch / "native-traces", binary=binary,
        binary_sha256=result["client_sha256"], thread_id=session.thread_id, output=scratch / "native-reduced.json",
        client_home=home, workspace=workspace, check_forward=check)
    reduced = controller.read_json(scratch / "native-reduced.json")
    if reduced["recording_status"] != "complete" or reduced["schema_version"] != 4 or reduced["inference_calls"]:
        raise ValueError("No-model same-binary trace prerequisite failed")
    version_result = controller.run_owned([str(binary), "--version"], cwd=workspace,
        env=cas.client_environment(home, workspace), check_forward=check)
    version = version_result["stdout"].decode().split()[-1]
    record = {"schema": controller.live.ATTESTATION_SCHEMA, "condition": name, "result": "enforced",
              "client_version": version, "client_sha256": result["client_sha256"],
              "client_config_sha256": prepared["runtime"]["client_config_sha256"],
              "checks": {key: True for key in controller.live.ATTESTATION_CHECKS},
              "evidence": str(scratch / "canary.json")}
    path = root / "controller" / (name + "-attestation.json")
    controller.write_json(path, record, exclusive=True, private=True)
    controller.live._check_attestation(root, name, path, prepared["runtime"]["client_config_sha256"])
    return path


STOP = threading.Event()


def record_native_start(controller, evidence, *, batch, authority, experiment):
    body = (
        f"{batch} exact prerequisites completed inside this actual canonical preparation-boundary "
        f"invocation under {authority}. "
        "Both exact configuration credential-free native canaries, current module/candidate identities, "
        "all isolation/protection/tool/Root checks, zero-model complete same-binary traces, "
        "successful typed-zero capture-worker exits, native/group exits and restored freshness pass. "
        f"Actual primary evidence is {evidence.relative_to(TASK)}/e14-ready.json "
        f"and {experiment}/controller/*-canary/. No model turn has started at this boundary. "
        "Start authorized native execution: return the IDENTICAL real manifest to the controller loop for "
        "Disabled then technically valid Enabled. This is one technical attempt per arm; "
        "no valid/semantic/inactivity/preference rerun or source patch/rescue. "
        "Technical/integrity/isolation/capture/cleanup failure or cancellation stops this invocation. "
        "This is actual prerequisite/start recording, not semantic/Execution/Human acceptance.\n"
    )
    receipt = subprocess.run([str(Path(sys.executable)), "-B", str(REPO / ".agents/skills/agentic-execution/scripts/ledger/append.py"),
        str(TASK), "--title", f"{batch} exact prerequisites passed; native attempt starts", "--time-kind", "now"],
        input=body, text=True, capture_output=True)
    controller.write_json(evidence / "native-start-receipt.json", {"exit": receipt.returncode,
        "stdout": receipt.stdout, "stderr": receipt.stderr}, exclusive=True, private=True)
    if receipt.returncode != 0:
        raise ValueError("Cannot preserve native start; refuse live loop")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--batch", required=True)
    parser.add_argument("--authority", required=True)
    args = parser.parse_args()
    source, evidence, config_path = args.source.resolve(), args.evidence.resolve(), args.config.resolve()
    if not re.fullmatch(r"B[0-9]{2,}", args.batch) or not args.authority.strip():
        raise ValueError("Explicit batch identity and actual authorization basis are required")
    allowed = TASK / "private-evidence/execution-workspaces" / args.batch
    if (not all(path.is_relative_to(allowed) for path in (source, evidence, config_path))
            or evidence.is_relative_to(source) or source.is_relative_to(evidence)
            or config_path.is_relative_to(source) or config_path.is_relative_to(evidence)):
        raise ValueError("Source, input configuration and output must use separate authorized ignored areas")
    if subprocess.run(["git", "-C", str(REPO), "check-ignore", "-q", str(evidence)]).returncode:
        raise ValueError("Evidence must remain ignored")
    evidence.mkdir(mode=0o700, exist_ok=False)
    controller, loaded, candidate = load_controller(source)
    controller.write_json(evidence / "loaded-modules.json", loaded, exclusive=True, private=True)
    configured = controller.config.load(config_path)
    validate_config(controller, configured, source, evidence, candidate)
    with (evidence / ("config" + config_path.suffix)).open("xb") as output:
        output.write(config_path.read_bytes())
    experiment = configured["experiment"]["name"]
    authorizations = {name: {"execute_live": True, "isolation_attested": True, "trial": name,
        "authorized_by": args.authority,
        "isolation_attestation": str(evidence / experiment / "controller" / (name + "-attestation.json"))}
        for name in ("Disabled", "Enabled")}
    auth_path = evidence / "authorization.json"
    controller.write_json(auth_path, authorizations, exclusive=True, private=True)

    def attest(preparing_config, manifest, check):
        if preparing_config != configured:
            raise ValueError("Configuration changed before the real preparation boundary")
        root = evidence / experiment
        before = controller.prepare.verify_prepared(root, manifest=manifest)
        if before["ok"] is not True:
            raise ValueError("Real preparation verification failed")
        for name in manifest["order"]:
            check()
            attest_condition(controller, preparing_config, root, name, check)
        after = controller.prepare.verify_prepared(root, manifest=manifest)
        controller.write_json(evidence / "e14-ready.json", {"before": before, "after": after,
            "candidate": candidate, "model_turns": 0, "launcher_sha256": controller.sha256_file(Path(__file__)),
            "scope": "Both exact no-model prerequisites; not model delivery/semantic acceptance"}, exclusive=True, private=True)
        if after["ok"] is not True:
            raise ValueError("Post-canary freshness failed; refuse pair")

    def ready():
        record_native_start(controller, evidence, batch=args.batch, authority=args.authority, experiment=experiment)

    old_args = sys.argv
    sys.argv = [str(Path(controller.__file__)), "--config", str(config_path), "--authorization", str(auth_path)]
    try:
        with_attestation(controller, attest, ready=ready, stop=STOP)
    finally:
        sys.argv = old_args


if __name__ == "__main__":
    main()
