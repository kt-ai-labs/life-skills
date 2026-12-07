"""Run one explicitly authorized native CLI session in an isolated environment."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import time


def command(harness, model, effort):
    if harness == "codex":
        return ["codex", "exec", "--json", "--sandbox", "workspace-write", "--skip-git-repo-check",
                "-m", model, "-c", "model_reasoning_effort=" + json.dumps(effort), "-"]
    return ["claude", "-p", "--verbose", "--output-format", "stream-json", "--model", model,
            "--effort", effort, "--permission-mode", "acceptEdits", "--setting-sources", "project",
            "--strict-mcp-config", "--mcp-config", '{"mcpServers":{}}', "--no-session-persistence"]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--model", required=True)
    p.add_argument("--effort", required=True)
    p.add_argument("--timeout", type=int, default=1800)
    p.add_argument("--execute-isolated", action="store_true", help="Authorize inference and attest isolated runtime; see README")
    a = p.parse_args()
    if not a.execute_isolated or a.timeout <= 0:
        p.error("Explicit isolated-run authorization and positive timeout required")
    root = Path(__file__).resolve().parent
    meta = json.loads((root / "prepared.json").read_text())
    prompt = (root / "prompt.txt").read_bytes()
    if hashlib.sha256(prompt).hexdigest() != meta["prompt_sha256"]:
        raise ValueError("Prompt differs from prepared bundle")
    cmd = command(meta["harness"], a.model, a.effort)
    out = root / "output"
    out.mkdir(mode=0o700, exist_ok=False)
    ws = root / "workspace"
    record = {**meta, "requested_model": a.model, "requested_effort": a.effort,
              "effective_model": None, "effective_effort": None, "mode": "noninteractive", "command": cmd,
              "operator_isolation_attestation": True, "status": "not_started"}
    try:
        record["client_version"] = subprocess.check_output([cmd[0], "--version"], cwd=ws, text=True, timeout=30).strip()
        help_cmd = [cmd[0], "exec", "--help"] if meta["harness"] == "codex" else [cmd[0], "--help"]
        help_text = subprocess.check_output(help_cmd, cwd=ws, text=True, timeout=30)
        for flag in (v for v in cmd[1:] if v.startswith("--")):
            if flag not in help_text:
                raise ValueError("Unsupported CLI flag: " + flag)
        (out / "client-help.txt").write_text(help_text, encoding="utf-8")
        start = time.monotonic()
        record["status"] = "running"
        try:
            with (out / "trace.jsonl").open("xb") as stdout, (out / "stderr.txt").open("xb") as stderr:
                completed = subprocess.run(cmd, input=prompt, cwd=ws, stdout=stdout, stderr=stderr, timeout=a.timeout)
            record.update(status="exited", exit_code=completed.returncode)
        except subprocess.TimeoutExpired:
            record["status"] = "timed_out"
        finally:
            record["elapsed_seconds"] = time.monotonic() - start
    finally:
        (out / "run.json").write_text(json.dumps(record, indent=2), encoding="utf-8")
    if record.get("exit_code") != 0:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
