"""Read-only B03 Planning evidence; no tests, clients or experiments are run."""

import ast
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tomllib
from urllib.parse import unquote, urlsplit

ROOT = Path.cwd()
TASK = Path("tasks/agentic-execution/v0.5/03-automated-semantic-fault-injection")
GOV = "d44a1c30475d112080214dd79984431fdc96cc86"
INSTALLED = ".agents/skills/agentic-execution"
PACKAGE = "plugins/general/agentic-execution"
SKILL = PACKAGE + "/skills/agentic-execution"
SNAPSHOT = "995f3e94b89824dd24d14ffe0493902c504d9eaa"
DEFINITION = "630efd1022f04f804d0c65f3bab78f264e90daae"
CHECKPOINT = "e796aa5bd1af383bd8cf8fdf2fdf4402f26d5b38"
PRIVATE = TASK / "private-evidence/reviewer-workspaces/batch-B03"
# Target-source parsers are read-only inputs, not this Task's governing writers.
sys.path.insert(0, str(ROOT / SKILL / "scripts"))
from common.markdown import Markdown
from common.preflight import anchors

ENV = {**os.environ, "GIT_OPTIONAL_LOCKS": "0", "GIT_TERMINAL_PROMPT": "0"}


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, env=ENV,
                          capture_output=True, check=True).stdout


def sha(data):
    return hashlib.sha256(data).hexdigest()


def blob(revision, path):
    return git("show", revision + ":" + str(path))


def inventory(revision, path):
    entries, issues = {}, []
    for entry in git("ls-tree", "-r", "-z", revision, "--", str(path)).split(b"\0"):
        if not entry:
            continue
        metadata, name = entry.split(b"\t", 1)
        mode, kind, identity = metadata.decode().split()
        name = name.decode()
        target = ROOT / name
        info = target.lstat()
        if kind != "blob" or not stat.S_ISREG(info.st_mode):
            issues.append({"path": name, "reason": "not an ordinary Git blob/file"})
            continue
        data = target.read_bytes()
        actual = hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()
        executable = bool(info.st_mode & 0o111)
        if actual != identity or executable != (mode == "100755"):
            issues.append({"path": name, "reason": "bytes or executable mode differ"})
        entries[name] = {"sha256": sha(data), "git_blob": identity,
                         "executable": executable, "bytes": len(data)}
    extras = git("ls-files", "--others", "--exclude-standard", "--", str(path)).decode().splitlines()
    return {"revision": revision, "files": entries, "issues": issues, "untracked": extras}


result = {"scope": "B03 Planning source/static checks only; no execution acceptance",
          "python": sys.version, "snapshot": git("rev-parse", "995f3e9^{commit}").decode().strip(),
          "governing_tree": git("rev-parse", GOV + ":" + INSTALLED).decode().strip(),
          "inventories": {}, "integrity_issues": []}
assert result["snapshot"] == SNAPSHOT
assert result["governing_tree"] == "dfee4345d640ec0247e38d2acbcd51b4377d7012"
for path in (INSTALLED, SKILL, PACKAGE + "/codex", PACKAGE + "/evals", "experiments/codex-compaction-hook"):
    item = inventory(GOV if path == INSTALLED else SNAPSHOT, path)
    result["inventories"][path] = item
    result["integrity_issues"].extend(item["issues"])
    result["integrity_issues"].extend({"path": name, "reason": "untracked source"} for name in item["untracked"])

result["definition_diff"] = git("diff", "--unified=0", DEFINITION, SNAPSHOT, "--",
    str(TASK / "01-task/task-brief.md"), str(TASK / "01-task/task-plan.md")).decode()
result["risk_unchanged"] = blob(DEFINITION, TASK / "risk-tripwires.md") == blob(SNAPSHOT, TASK / "risk-tripwires.md") == (ROOT / TASK / "risk-tripwires.md").read_bytes()
result["b02_preserved_ancestry"] = subprocess.run(["git", "merge-base", "--is-ancestor", CHECKPOINT, SNAPSHOT], env=ENV).returncode == 0
result["b02_source_interval_diff"] = git("diff", "--name-only", "f65cd5ec3db26a53805b8fb8b76ea3d502c7d259", SNAPSHOT, "--", SKILL, PACKAGE + "/codex", PACKAGE + "/evals", "experiments/codex-compaction-hook").decode().splitlines()
result["task_working_diff"] = git("diff", "--name-only", SNAPSHOT, "--", str(TASK)).decode().splitlines()
for path in result["task_working_diff"]:
    if path != str(TASK / "task-ledger.md") and not path.startswith(str(TASK / "04-reviews/reviewer-workspaces/batch-B03") + "/"):
        result["integrity_issues"].append({"path": path, "reason": "unexpected reviewed Task change"})

frozen = blob(SNAPSHOT, TASK / "task-ledger.md").split(b"## Events\n", 1)[1]
live = (ROOT / TASK / "task-ledger.md").read_bytes().split(b"## Events\n", 1)[1]
result["submitted_ledger_prefix"] = {"preserved": live.startswith(frozen),
    "sha256": sha(frozen), "submitted_ids": re.findall(r"^### (LE\d+) \|", frozen.decode(), re.M),
    "live_ids": re.findall(r"^### (LE\d+) \|", live.decode(), re.M)}
result["private_ignore"] = git("check-ignore", "-v", "--", str(PRIVATE)).decode().strip()
result["tracked_private"] = git("ls-files", "--", str(TASK / "private-evidence")).decode().splitlines()
result["original_unused"] = not (ROOT / TASK / "04-reviews/02-execution/batches/B03-planning-r01.md").exists()

manifests = [PACKAGE + "/plugin.json", PACKAGE + "/.claude-plugin/plugin.json"]
markets = [".agents/plugins/marketplace.json", ".claude-plugin/marketplace.json"]
result["packages"] = {path: json.loads((ROOT / path).read_text()) for path in manifests}
result["registrations"] = {path: next(item for item in json.loads((ROOT / path).read_text())["plugins"] if item["name"] == "agentic-execution") for path in markets}
result["python_project"] = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]
result["node_project"] = json.loads((ROOT / "package.json").read_text())
import yaml
result["metadata"] = yaml.safe_load((ROOT / SKILL / "agents/openai.yaml").read_text())
result["validator_dependency_available"] = yaml.__version__
result["local_prettier_present"] = (ROOT / "node_modules/prettier/bin/prettier.cjs").is_file()

sources = [ROOT / SKILL / "SKILL.md", *sorted((ROOT / SKILL / "references").rglob("*.md")),
    ROOT / "README.md", ROOT / "docs/agentic-execution/README.md",
    ROOT / "docs/agentic-execution/v0.5/workflow.md", ROOT / "docs/agentic-execution/product-backlog.md",
    ROOT / PACKAGE / "evals/README.md", ROOT / PACKAGE / "evals/INFRASTRUCTURE.md",
    ROOT / PACKAGE / "evals/REVIEW-RECOVERY.md", ROOT / PACKAGE / "codex/README.md",
    ROOT / TASK / "03-execution/execution-plan.md", ROOT / TASK / "01-task/task-brief.md",
    ROOT / TASK / "01-task/task-plan.md", *sorted((ROOT / TASK / "02-context").rglob("*.md"))]
links = {"sources": [], "checked": 0, "issues": [], "unsupported_sources": [], "public_private_targets": []}
for source in sources:
    name = source.relative_to(ROOT).as_posix()
    links["sources"].append({"path": name, "sha256": sha(source.read_bytes())})
    try:
        doc = Markdown(source.read_bytes())
    except ValueError as exc:
        links["unsupported_sources"].append({"path": name, "reason": str(exc)})
        continue
    for _, line in doc.visible_lines:
        for match in re.finditer(r"\]\((?:<([^>]+)>|([^()\s]+))\)", line):
            destination = match[1] or match[2]
            url = urlsplit(destination)
            if url.scheme or url.netloc:
                continue
            target = (source.parent / unquote(url.path)).resolve() if url.path else source
            links["checked"] += 1
            issue = None
            if not target.exists():
                issue = "missing local target"
            elif url.fragment and target.suffix == ".md":
                try:
                    if unquote(url.fragment) not in anchors(Markdown(target.read_bytes())):
                        issue = "unresolved local fragment"
                except ValueError:
                    issue = "fragment parser unsupported"
            if issue:
                links["issues"].append({"source": name, "destination": destination, "reason": issue})
            if not name.startswith(str(TASK)) and ("private-evidence" in destination or "/tasks/" in str(target)):
                links["public_private_targets"].append({"source": name, "destination": destination})
result["baseline_local_links"] = links
result["source_declared_tests"] = {}
for item in result["inventories"].values():
    for name in item["files"]:
        if not Path(name).name.startswith("test_") or not name.endswith(".py") or name.startswith(INSTALLED):
            continue
        tree = ast.parse((ROOT / name).read_bytes(), filename=name)
        result["source_declared_tests"][name] = [node.name for node in ast.walk(tree) if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test_")]
assert result["risk_unchanged"] and result["b02_preserved_ancestry"]
assert not result["b02_source_interval_diff"] and not result["tracked_private"]
assert result["submitted_ledger_prefix"]["preserved"] and result["original_unused"]
assert result["submitted_ledger_prefix"]["submitted_ids"] == [f"LE{number:03d}" for number in range(1, 104)]
with (ROOT / PRIVATE / "source-checks-r02.json").open("x", encoding="utf-8") as stream:
    json.dump(result, stream, indent=2)
    stream.write("\n")
print(json.dumps({"artifact": str(PRIVATE / "source-checks-r02.json"),
    "integrity_issues": result["integrity_issues"], "inventory_counts": {path: len(item["files"]) for path, item in result["inventories"].items()},
    "link_issues": links["issues"], "unsupported_link_sources": links["unsupported_sources"],
    "public_private_targets": links["public_private_targets"], "tests_run": False}))
sys.exit(bool(result["integrity_issues"]))
