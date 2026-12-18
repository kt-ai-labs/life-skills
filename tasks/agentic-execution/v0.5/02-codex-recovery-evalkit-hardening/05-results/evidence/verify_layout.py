"""Focused private candidate packaging, reference and preservation checks."""

import json
import os
from pathlib import Path
import re
import subprocess
from urllib.parse import unquote, urlsplit

TASK = Path(__file__).resolve().parents[2]
REPO = Path(__file__).resolve().parents[6]
PLUGIN = REPO / "plugins/general/agentic-execution"


def main():
    for path in (PLUGIN / "plugin.json", PLUGIN / ".claude-plugin/plugin.json"):
        package = json.loads(path.read_text())
        assert package["name"] == "agentic-execution" and package["version"] == "0.5.0"
    for path in (REPO / ".agents/plugins/marketplace.json", REPO / ".claude-plugin/marketplace.json"):
        entry = next(item for item in json.loads(path.read_text())["plugins"] if item["name"] == "agentic-execution")
        source = entry["source"]
        assert (source["path"] if isinstance(source, dict) else source) == "./plugins/general/agentic-execution"
    declaration = json.loads((PLUGIN / "codex/hooks.example.json").read_text())["hooks"]
    assert list(declaration) == ["SessionStart"]
    group, = declaration["SessionStart"]
    hook, = group["hooks"]
    assert group["matcher"] == "^compact$" and hook["additionalContextLimit"] == 131072
    assert hook["type"] == "command" and hook["command"].endswith("adapter.py restore")
    assert (PLUGIN / "skills/agentic-execution/LICENSE").is_file()
    checked = 0
    for root in (TASK, PLUGIN / "codex"):
        for directory, directories, files in os.walk(root):
            directories[:] = [name for name in directories if name not in ("private-evidence", "__pycache__", ".git")]
            for name in files:
                path = Path(directory) / name
                if path.suffix != ".md":
                    continue
                for destination in re.findall(r"\]\(([^)]+)\)", path.read_text()):
                    link = urlsplit(destination.strip("<>"))
                    if link.scheme or not link.path:
                        continue
                    assert (path.parent / unquote(link.path)).exists(), (path, destination)
                    checked += 1
    protected = [".agents/skills/agentic-execution", "experiments/codex-compaction-hook",
                 "tasks/agentic-execution/v0.5/01-simplify-verified-outcomes"]
    changed = subprocess.check_output(["git", "diff", "7d14f7186cc8ccff0f55cc01e5de2fbf5003a2ed", "--", *protected], cwd=REPO)
    assert not changed, "Protected governing/history/experiment source changed"
    for path in (REPO / ".agents/skills/playwright-cli", REPO / ".claude/skills/playwright-cli"):
        assert not path.exists()
    print(json.dumps({"packaging": "passed", "local_link_targets": checked,
                      "protected_inputs": "unchanged", "repository_local_playwright": "absent",
                      "public_release_audit": "not performed; publication unauthorized"}))


if __name__ == "__main__":
    main()
