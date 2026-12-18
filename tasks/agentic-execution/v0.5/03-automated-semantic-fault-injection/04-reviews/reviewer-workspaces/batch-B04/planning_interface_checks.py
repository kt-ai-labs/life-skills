"""Bounded source-only B04 Planning checks; no trial or native process is run."""

import argparse
import ast
import hashlib
import json
from pathlib import Path
import stat
import sys
import tomllib


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--private-workspace", type=Path, required=True)
    args = parser.parse_args()
    repo = args.repo.resolve()
    own_private = args.private_workspace.resolve()
    evals = repo / "plugins/general/agentic-execution/evals"
    sys.path.insert(0, str(evals))
    from evalkit.adapters import codex_config

    trial = own_private / "source-only-case/trials/disabled"
    workspace = trial / "workspace"
    component = workspace / ".agents/skills/agentic-execution"
    declaration = workspace / ".codex/hooks.json"
    controller = trial.parent.parent

    def rules(*, readable=(), protected=()):
        text = codex_config.render_client_config(
            executor={"model": "synthetic-profile", "effort": "high"},
            isolation={"readable_paths": list(map(str, readable)),
                       "protected_paths": list(map(str, protected)), "network": False},
            features={}, workspace=workspace, controller_owned=[str(controller)],
        )
        return tomllib.loads(text)["permissions"]["trial"]["filesystem"]

    base = rules()
    with_read = rules(readable=(component, declaration))
    with_protection = rules(protected=(component, declaration))
    checks = {
        "denied_controller_ancestor_and_reopened_workspace": (
            base[str(controller)] == "none" and base[str(workspace)] == "write"
        ),
        "read_grants_below_denied_ancestor_are_suppressed": (
            str(component) not in with_read and str(declaration) not in with_read
        ),
        "protected_paths_are_none_not_read_only": (
            with_protection[str(component)] == "none"
            and with_protection[str(declaration)] == "none"
        ),
        "ordinary_default_config_unchanged_by_suppressed_read_grants": base == with_read,
    }
    assert all(checks.values()), checks

    names = {
        "evalkit/prepare.py": ("_prepare_into",),
        "evalkit/live.py": ("run_trial",),
        "evalkit/adapters/codex_appserver.py": ("__init__", "thread_start", "shutdown"),
        "evalkit/adapters/codex_config.py": ("render_client_config",),
        "evalkit/snapshot.py": ("install",),
    }
    sources = {}
    interfaces = {}
    for relative, selected in names.items():
        path = evals / relative
        data = path.read_bytes()
        sources[relative] = {
            "sha256": hashlib.sha256(data).hexdigest(),
            "bytes": len(data),
            "mode": oct(stat.S_IMODE(path.stat().st_mode)),
        }
        tree = ast.parse(data, filename=relative)
        interfaces[relative] = [
            {"name": node.name, "line": node.lineno,
             "arguments": [arg.arg for arg in (*node.args.posonlyargs, *node.args.args,
                                                *node.args.kwonlyargs)]}
            for node in ast.walk(tree)
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name in selected
        ]
    print(json.dumps({
        "scope": "current source interfaces and pure renderer only",
        "native_client_or_trial_executed": False,
        "checks": checks,
        "source_identity": sources,
        "interfaces": interfaces,
        "limit": "These checks do not establish native enforcement, future implementation or Planning acceptance.",
    }, indent=2))


if __name__ == "__main__":
    main()
