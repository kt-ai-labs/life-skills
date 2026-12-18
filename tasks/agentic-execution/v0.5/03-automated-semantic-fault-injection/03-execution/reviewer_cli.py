"""Task-local persistent independent Reviewer invocation; no lifecycle decisions."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import tomllib
import uuid

TASK = Path(__file__).resolve().parent.parent
REPO = TASK.parents[3]
sys.path.insert(0, str(REPO / "plugins/general/agentic-execution/evals"))

from evalkit import config
from evalkit.adapters.codex_config import toml_str
from evalkit.util import EvalKitError, sha256_file, write_json

MODEL, EFFORT = "gpt-6.1-sol", "max"
BINARY = Path("/opt/homebrew/bin/codex")


def exact_uuid(value: str) -> str:
    try:
        if str(uuid.UUID(value)) != value:
            raise ValueError()
    except ValueError:
        raise EvalKitError("Only an exact canonical Reviewer UUID may be resumed") from None
    return value


def private_workspace(lineage: str) -> Path:
    if not lineage.startswith("batch-B04-reviewer-") or not lineage.removeprefix("batch-B04-reviewer-").isdigit():
        raise EvalKitError("This helper is bounded to allocated B04 replacement lineages")
    path = TASK / "private-evidence/reviewer-workspaces" / lineage
    if not path.is_dir() or path.is_symlink():
        raise EvalKitError("Allocate the authorized private workspace before setup")
    ignored = subprocess.run(["git", "check-ignore", "-q", str(path)], cwd=REPO)
    tracked = subprocess.run(["git", "ls-files", "--", str(path)], cwd=REPO, capture_output=True, check=True)
    if ignored.returncode or tracked.stdout:
        raise EvalKitError("Reviewer native storage must be Git-ignored and untracked")
    return path


def client_config(*, source_home: Path, native_home: Path, ordinary: Path, private: Path, original: Path) -> tuple[str, Path]:
    raw = tomllib.loads((source_home / "config.toml").read_text(encoding="utf-8"))
    selected = config._codex_import({"codex_home": str(source_home), "catalog_from_codex": True,
                                    "provider": {"id": raw["model_provider"]}}, REPO)
    catalog = Path(selected["imported_catalog"])
    if EFFORT not in config.load_catalog(catalog).get(MODEL, set()):
        raise EvalKitError("Requested Sol Max profile is not in the selected catalog")
    provider = selected["provider"]
    fs = {":minimal": "read", str(REPO): "read", str(TASK / "private-evidence/reviewer-workspaces"): "none",
          str(ordinary): "write", str(private): "write", str(original): "write",
          str(native_home): "none", str(source_home): "none", str(REPO / ".git"): "read",
          str(Path(sys.executable).resolve().parent.parent): "read",
          str(BINARY.parent): "read", str(BINARY.resolve().parent): "read",
          "/Library/Developer/CommandLineTools/usr": "read",
          str(source_home / "skills/.system/skill-creator"): "read", str(source_home / "RTK.md"): "read"}
    lines = [f"model = {toml_str(MODEL)}", f"model_reasoning_effort = {toml_str(EFFORT)}",
             f"model_provider = {toml_str(provider['id'])}",
             f"model_catalog_json = {toml_str(str(native_home / 'model-catalog.json'))}",
             'approval_policy = "never"', 'default_permissions = "reviewer"',
             'cli_auth_credentials_store = "file"', 'forced_login_method = "api"',
             'web_search = "disabled"', '[features]', 'hooks = false', 'apps = false',
             'remote_plugin = false', 'view_image = false', 'memories = false',
             f"[model_providers.{toml_str(provider['id'])}]"]
    for key, value in sorted(provider["settings"].items()):
        rendered = toml_str(value) if isinstance(value, str) else str(value).lower()
        lines.append(f"{key} = {rendered}")
    lines += ['[shell_environment_policy]', 'inherit = "none"',
              '[permissions.reviewer]',
              'filesystem = { ' + ', '.join(f"{toml_str(k)} = {toml_str(v)}" for k, v in fs.items()) + ' }',
              '[permissions.reviewer.network]', 'enabled = false']
    return "\n".join(lines) + "\n", catalog


def command(binary: str, *, original: Path, final: Path, session_id: str | None = None) -> list[str]:
    args = [binary, "exec", "-C", str(REPO), "-c", 'default_permissions="reviewer"',
            "-c", 'approval_policy="never"']
    if session_id is not None:
        args += ["resume", exact_uuid(session_id)]
    return args + ["--model", MODEL, "-c", f'model_reasoning_effort="{EFFORT}"',
                   "--json", "--output-last-message", str(final), "-"]


def setup(lineage: str, original_name: str) -> dict:
    private = private_workspace(lineage)
    ordinary = TASK / "04-reviews/reviewer-workspaces" / lineage
    original = TASK / "04-reviews/02-execution/batches" / original_name
    if (not ordinary.is_dir() or ordinary.is_symlink() or Path(original_name).name != original_name
            or not original_name.startswith("B04-execution-r") or not original_name.endswith(".md")
            or original.exists() or original.is_symlink()):
        raise EvalKitError("An allocated own workspace and unused B04 Execution original are required")
    home = private / "native-home"
    source = Path(os.environ.get("CODEX_HOME", str(Path.home() / ".codex"))).resolve()
    rendered, catalog = client_config(source_home=source, native_home=home, ordinary=ordinary,
                                      private=private, original=original)
    refresh = home.exists()
    if refresh:
        old = json.loads((private / "native-setup.json").read_text())
        if (home.is_symlink() or sha256_file(home / "config.toml") != old["config_sha256"]
                or old["ordinary_workspace"] != str(ordinary) or (home / "auth.json").exists()):
            raise EvalKitError("Unsafe or changed existing native home; do not replace session state")
    else:
        home.mkdir(mode=0o700, exist_ok=False)
    for name, data in (("config.toml", rendered.encode()), ("model-catalog.json", catalog.read_bytes())):
        target = home / name
        if target.is_symlink() or (target.exists() and target.stat().st_nlink != 1):
            raise EvalKitError("Native config inputs must be ordinary private files")
        fd = os.open(target, os.O_WRONLY | os.O_CREAT | (os.O_TRUNC if refresh else os.O_EXCL), 0o600)
        with os.fdopen(fd, "wb") as output:
            output.write(data)
    result = {"lineage": lineage, "native_home": str(home), "ordinary_workspace": str(ordinary),
              "private_workspace": str(private), "original": str(original),
              "config_sha256": sha256_file(home / "config.toml"),
              "catalog_sha256": sha256_file(home / "model-catalog.json"),
              "binary_sha256": sha256_file(BINARY.resolve()),
              "requested_model": MODEL, "requested_effort": EFFORT,
              "persistence": "retained home" if refresh else "fresh independent home; no conversations imported",
              "credential_copied": False}
    write_json(private / "native-setup.json", result, exclusive=not refresh, private=True)
    return result


def canary(lineage: str, *, binary: str) -> dict:
    """Installed no-model sandbox check. Never writes an assigned review original."""
    private = private_workspace(lineage)
    record = json.loads((private / "native-setup.json").read_text())
    home = Path(record["native_home"])
    if ((home / "auth.json").exists() or sha256_file(home / "config.toml") != record["config_sha256"]
            or sha256_file(Path(binary).resolve()) != record["binary_sha256"]):
        raise EvalKitError("Canary requires unchanged credential-free setup")
    scratch = Path(tempfile.mkdtemp(prefix="canary-" + record["config_sha256"] + "-", dir=private))
    checks = {"native_home_read_denied": (str(home / "config.toml"), os.O_RDONLY, False),
              "native_home_write_denied": (str(home / "config.toml"), os.O_WRONLY, False),
              "submitted_read_allowed": (str(REPO / "README.md"), os.O_RDONLY, True),
              "submitted_write_denied": (str(REPO / "README.md"), os.O_WRONLY, False),
              "workspace_write_allowed": (str(scratch / "writable-marker"), os.O_WRONLY | os.O_CREAT | os.O_EXCL, True)}
    code = ("import json,os,subprocess,sys\nchecks=" + repr(checks) + "\nresults={}\n"
            "for name,(path,flags,expected) in checks.items():\n"
            " try:\n  fd=os.open(path,flags,0o600); os.close(fd); allowed=True\n"
            " except PermissionError:\n  allowed=False\n"
            " results[name]=allowed==expected\n"
            "r=subprocess.run([" + repr(binary) + ",'--version'],capture_output=True,text=True,timeout=15)\n"
            "results['native_cli_tool_executable']=r.returncode==0 and 'codex-cli 0.178.0' in r.stdout\n"
            "print(json.dumps(results)); sys.exit(0 if all(results.values()) else 2)\n")
    env = dict(os.environ, CODEX_HOME=str(home))
    result = subprocess.run([binary, "sandbox", "-P", "reviewer", "-C", str(REPO), "--",
                             sys.executable, "-B", "-c", code], env=env, cwd=REPO,
                            capture_output=True, timeout=30)
    for name, data in (("stdout.txt", result.stdout), ("stderr.txt", result.stderr)):
        with (scratch / name).open("xb") as out:
            out.write(data)
    verified = {"config_sha256": record["config_sha256"], "exit": result.returncode,
                "passed": result.returncode == 0, "evidence": str(scratch),
                "scope": "installed tool filesystem permission check; not native review/continuity or network proof"}
    write_json(scratch / "result.json", verified, exclusive=True, private=True)
    if result.returncode == 0:
        write_json(private / "native-canary.json", verified, private=True)
    return verified


def run(lineage: str, original_name: str, round_name: str, *, binary: str, session_id: str | None):
    """Call only after actual submission/preservation; STDIN is the independently assigned review."""
    private = private_workspace(lineage)
    setup_record = json.loads((private / "native-setup.json").read_text())
    home = Path(setup_record["native_home"])
    original = TASK / "04-reviews/02-execution/batches" / original_name
    if (Path(original_name).name != original_name or not original_name.startswith("B04-execution-r")
            or not original_name.endswith(".md") or original.exists() or original.is_symlink()
            or not round_name.isalnum()):
        raise EvalKitError("An unused exact B04 original and alphanumeric round are required")
    if sha256_file(home / "config.toml") != setup_record["config_sha256"]:
        raise EvalKitError("Private runtime config changed after setup")
    if sha256_file(home / "model-catalog.json") != setup_record["catalog_sha256"]:
        raise EvalKitError("Private model catalog changed after setup")
    if sha256_file(Path(binary).resolve()) != setup_record["binary_sha256"]:
        raise EvalKitError("Native Reviewer binary changed after setup")
    ready = json.loads((private / "native-canary.json").read_text())
    if not ready["passed"] or ready["config_sha256"] != setup_record["config_sha256"]:
        raise EvalKitError("Installed no-model permission check must match the current setup")
    if str(original) != setup_record["original"]:
        raise EvalKitError("Refresh the named profile for the new original and reverify its canary first")
    if session_id:
        exact_uuid(session_id)
        prior = json.loads((private / "native-lineage.json").read_text())
        if prior["thread_id"] != session_id or prior.get("exit") != 0 or prior.get("terminal") is not True:
            raise EvalKitError("Resume requires this lineage's completed recorded native UUID")
    elif (private / "native-lineage.json").exists():
        raise EvalKitError("Retain this established lineage using exact UUID; do not start it fresh")
    capture = private / round_name
    capture.mkdir(mode=0o700, exist_ok=False)
    prompt = sys.stdin.read()
    if not prompt.strip():
        raise EvalKitError("An actual independently assigned review is required")
    with (capture / "assignment.txt").open("x") as output:
        output.write(prompt)
    # Copy only the selected API credential, never unrelated account/session state.
    source = Path(os.environ.get("CODEX_HOME", str(Path.home() / ".codex")))
    secret = json.loads((source / "auth.json").read_text()).get("OPENAI_API_KEY")
    if not isinstance(secret, str) or not secret:
        raise EvalKitError("Selected API authentication unavailable; no fallback")
    auth = home / "auth.json"
    if auth.exists() or auth.is_symlink():
        raise EvalKitError("Unexpected native authentication already exists; do not replace or remove it")
    env = {k: v for k, v in os.environ.items() if not (k.startswith("CODEX_") or k.startswith("OPENAI_")
                                                   or k in ("ANTHROPIC_API_KEY", "PYTHONPATH"))}
    env["CODEX_HOME"] = str(home)
    env["HOME"] = str(home)
    process = None
    auth_created = False
    handlers = {sig: signal.signal(sig, lambda *_: (_ for _ in ()).throw(KeyboardInterrupt()))
                for sig in (signal.SIGINT, signal.SIGTERM)}
    try:
        write_json(auth, {"OPENAI_API_KEY": secret}, exclusive=True, private=True)
        auth_created = True
        with (capture / "events.jsonl").open("xb") as out, (capture / "stderr.log").open("xb") as err:
            process = subprocess.Popen(command(binary, original=original, final=capture / "final.txt", session_id=session_id),
                                       stdin=subprocess.PIPE, stdout=out, stderr=err, cwd=REPO, env=env,
                                       start_new_session=True)
            process.communicate(prompt.encode())
    finally:
        if process is not None and process.poll() is None:
            os.killpg(process.pid, signal.SIGTERM)
            try:
                process.wait(timeout=30)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL)
                process.wait(timeout=30)
        if auth_created:
            auth.unlink(missing_ok=True)
        for sig, handler in handlers.items():
            signal.signal(sig, handler)
    rows = [json.loads(line) for line in (capture / "events.jsonl").read_text().splitlines()]
    ids = [row["thread_id"] for row in rows if row.get("type") == "thread.started"]
    terminal = any(row.get("type") == "turn.completed" for row in rows)
    if len(ids) != 1 or (session_id and ids[0] != session_id):
        raise EvalKitError("Actual native Reviewer identity missing or mismatched; no reliance")
    exact_uuid(ids[0])
    record = {"thread_id": ids[0], "exit": process.returncode, "terminal": terminal,
              "original": str(original), "capture": str(capture), "resumed": session_id is not None,
              "credentials_removed": not auth.exists(), "requested_model": MODEL, "requested_effort": EFFORT}
    write_json(capture / "invocation.json", record, exclusive=True, private=True)
    if process.returncode or not terminal or not original.is_file():
        raise EvalKitError("Native completion/original missing; inspect preserved captures without assuming acceptance")
    write_json(private / "native-lineage.json", record, private=True)
    return record


def main():
    p = argparse.ArgumentParser()
    p.add_argument("action", choices=("setup", "canary", "run"))
    p.add_argument("--lineage", required=True)
    p.add_argument("--original", required=True)
    p.add_argument("--round")
    p.add_argument("--session-id")
    p.add_argument("--binary", default="/opt/homebrew/bin/codex")
    a = p.parse_args()
    if a.action == "setup":
        result = setup(a.lineage, a.original)
    elif a.action == "canary":
        result = canary(a.lineage, binary=a.binary)
    else:
        result = run(a.lineage, a.original, a.round or "", binary=a.binary, session_id=a.session_id)
    print(json.dumps(result))


if __name__ == "__main__":
    main()
