"""Independent focused model-free checks using only own private fixture/output paths."""

import json
import os
from pathlib import Path
import subprocess
import sys

from check_applicability import PLUGIN, SNAPSHOT, TASK, inventory, sha


def main():
    root = Path.cwd().resolve()
    workspace = Path(__file__).resolve().parent
    private = root / TASK / "private-evidence/reviewer-workspaces" / workspace.name
    destination = private / "static01"
    destination.mkdir(mode=0o700, exist_ok=False)
    temporary = destination / "tmp"
    home = destination / "home"
    codex_home = destination / "codex-home"
    for path in (temporary, home, codex_home):
        path.mkdir(mode=0o700)
    environment = {**os.environ, "TMPDIR": str(temporary), "HOME": str(home),
                   "CODEX_HOME": str(codex_home), "PYTHONDONTWRITEBYTECODE": "1",
                   "GIT_CEILING_DIRECTORIES": str(private), "GIT_CONFIG_NOSYSTEM": "1",
                   "GIT_CONFIG_GLOBAL": os.devnull, "GIT_TERMINAL_PROMPT": "0"}
    for name in ("AE_REPLAY_CONFIG", "PYTHONPATH"):
        environment.pop(name, None)
    skill = root / PLUGIN / "skills/agentic-execution"
    before = inventory(skill)
    documents = [root / path for path in (
        "README.md", "docs/agentic-execution/README.md", "docs/agentic-execution/product-backlog.md",
        "docs/agentic-execution/v0.5/workflow.md")]
    documents += [skill / "SKILL.md", *sorted((skill / "references").rglob("*.md"))]
    document_hashes = {str(path.relative_to(root)): sha(path.read_bytes()) for path in documents}
    python = [sys.executable, "-B", "-m", "unittest", "discover", "-s", str(skill / "tests")]
    jobs = [
        ("records", python + ["-p", "test_discovery_records.py", "-v"], root / PLUGIN),
        ("integration", python + ["-p", "test_skill_integration.py", "-v"], root / PLUGIN),
        ("validator", [sys.executable, "-B", str(Path.home() / ".codex/skills/.system/skill-creator/scripts/quick_validate.py"), str(skill)], root),
        ("markdown", ["node", str(root / "node_modules/prettier/bin/prettier.cjs"), "--check", *map(str, documents)], root),
        ("whitespace", ["git", "diff", "--check", "e796aa5", SNAPSHOT, "--", str(PLUGIN),
                        "README.md", "docs/agentic-execution"], root),
    ]
    checks = []
    for name, command, cwd in jobs:
        output = destination / (name + ".txt")
        with output.open("xb") as stream:
            process = subprocess.run(command, cwd=cwd, env=environment, stdout=stream,
                                     stderr=subprocess.STDOUT, timeout=120)
        checks.append({"name": name, "command": command, "cwd": str(cwd), "exit": process.returncode,
                       "output_sha256": sha(output.read_bytes())})
    unchanged = before == inventory(skill)
    documentation_unchanged = all(sha((root / path).read_bytes()) == digest
                                  for path, digest in document_hashes.items())
    result = {"snapshot": SNAPSHOT, "runner_sha256": sha(Path(__file__).read_bytes()),
              "helper_sha256": sha((workspace / "check_applicability.py").read_bytes()),
              "python": sys.version, "checks": checks, "inventory": before,
              "source_unchanged": unchanged, "documentation": document_hashes,
              "documentation_unchanged": documentation_unchanged,
              "scope": "Focused synthetic records, integration, metadata and formatting only; no native/model/server/provider or Git mutation"}
    with (destination / "result.json").open("x") as stream:
        json.dump(result, stream, indent=2)
        stream.write("\n")
    ok = unchanged and documentation_unchanged and all(check["exit"] == 0 for check in checks)
    print(json.dumps({"ok": ok, "checks": checks, "source_unchanged": unchanged,
                      "documentation_unchanged": documentation_unchanged,
                      "result": str(destination / "result.json"),
                      "result_sha256": sha((destination / "result.json").read_bytes())}))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
