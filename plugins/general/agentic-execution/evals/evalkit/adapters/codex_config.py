"""Isolated Codex client configuration, rendered from neutral runtime configuration.

Nothing here knows a machine, account, binary location or model ID: every path and profile comes from
the experiment configuration. Rendering is pure (no files written) so it can be hashed and verified
before inference.
"""
from __future__ import annotations

import json
import os
import shlex
import tempfile
from pathlib import Path
from typing import Any

from ..util import EvalKitError

DISABLED_FEATURES = ("apps", "remote_plugin", "view_image")


def recovery_declaration(template: dict, *, python: Path, workspace: Path) -> tuple[dict, str]:
    """Render only the selected production compact hook, not arbitrary declarations."""
    try:
        groups = template["hooks"]["SessionStart"]
        group = groups[0]
        hook = group["hooks"][0]
        if (set(template) != {"hooks"} or set(template["hooks"]) != {"SessionStart"}
                or len(groups) != 1 or set(group) != {"matcher", "hooks"}
                or group["matcher"] != "^compact$" or len(group["hooks"]) != 1
                or set(hook) != {"type", "command", "timeout", "additionalContextLimit"}
                or hook["type"] != "command" or hook["timeout"] != 10
                or hook["additionalContextLimit"] != 131072):
            raise ValueError("unexpected production declaration")
    except (KeyError, IndexError, TypeError, ValueError) as exc:
        raise EvalKitError("Unsupported selected production recovery declaration") from exc
    command = shlex.join([str(python), "-B", str(workspace / ".agents/codex/adapter.py"), "restore"])
    declaration = {"hooks": {"SessionStart": [{"matcher": "^compact$", "hooks": [
        {**hook, "command": command}]}]}}
    return declaration, command


def toml_str(value: str) -> str:
    # TOML accepts literal Unicode, but rejects the surrogate escapes JSON uses for non-BMP characters.
    return json.dumps(value, ensure_ascii=False).replace("\x7f", "\\u007f")


def default_denied_paths() -> list[str]:
    """System temporary locations hidden from the evaluated agent (controller scratch lives there)."""
    cands = {"/tmp", "/private/tmp", os.path.realpath(tempfile.gettempdir())}
    return sorted(p for p in cands if os.path.isdir(p))


def render_client_config(*, executor: dict[str, str], isolation: dict[str, Any], features: dict[str, Any],
                         workspace: Path, credentials_mode: str = "none", controller_owned: list[str] | None = None,
                         provider: dict | None = None, catalog_path: Path | None = None,
                         recovery: bool = False, project_trust: bool = False,
                         read_only_workspace_paths: tuple[Path, ...] = ()) -> str:
    """Render config.toml for one isolated trial. Permission profile name is fixed to `trial`.

    ``controller_owned`` (the experiment's controller directory and the other conditions' trial directories)
    and the configured ``protected_paths`` are denied (`none`) and take precedence over any configured
    readable/writable path. Whether the installed client enforces these rules (and their precedence) is
    an isolation-canary question for live acceptance; rendering them is not evidence of enforcement.
    """
    fs: dict[str, str] = {":minimal": "read", ":project_roots": "write"}
    denials = [*default_denied_paths(), *(isolation.get("denied_paths") or []),
               *(controller_owned or []), *isolation.get("protected_paths", [])]
    for p in isolation.get("readable_paths", []):
        if not any(Path(p).resolve().is_relative_to(Path(d).resolve()) for d in denials):
            fs[p] = "read"
    for p in isolation.get("writable_paths", []):
        if not any(Path(p).resolve().is_relative_to(Path(d).resolve()) for d in denials):
            fs[p] = "write"
    for p in denials:
        fs[p] = "none"
        fs[os.path.realpath(p)] = "none"
    # Reopen only the fixture workspace inside otherwise denied experiment/temp ancestors.
    for p in (workspace, workspace / ".git", workspace / ".tmp"):
        if any(p.resolve().is_relative_to(Path(d).resolve()) for d in isolation.get("protected_paths", [])):
            raise EvalKitError("Protected path conflicts with required workspace access")
        fs[str(p)] = "write"
    for p in read_only_workspace_paths:
        p = Path(p)
        if (p.resolve() == workspace.resolve() or not p.resolve().is_relative_to(workspace.resolve())
                or (workspace / ".tmp").resolve().is_relative_to(p.resolve())
                or (workspace / ".agentic-execution").resolve().is_relative_to(p.resolve())):
            raise EvalKitError("Read-only experimental inputs must be inside the writable fixture without blocking runtime state")
        fs[str(p)] = "read"
        fs[str(p.resolve())] = "read"
    lines = [f"model = {toml_str(executor['model'])}",
             f"model_reasoning_effort = {toml_str(executor['effort'])}",
             'approval_policy = "never"', 'default_permissions = "trial"']
    if credentials_mode == "copy-file":
        lines.append('cli_auth_credentials_store = "file"')
    if catalog_path is not None:
        lines.append(f"model_catalog_json = {toml_str(str(catalog_path))}")
    lines.append('web_search = "disabled"')
    if provider is not None:
        lines.append(f"model_provider = {toml_str(provider['id'])}")
        if provider["settings"]:
            lines.append(f"[model_providers.{toml_str(provider['id'])}]")
            for name, value in sorted(provider["settings"].items()):
                rendered = toml_str(value) if isinstance(value, str) else str(value).lower()
                lines.append(f"{name} = {rendered}")
    if any(features.get(name, False) for name in DISABLED_FEATURES):
        raise EvalKitError("Isolated Codex trials require apps, remote_plugin and view_image to be disabled")
    flags = {**features, **dict.fromkeys(DISABLED_FEATURES, False)}
    if recovery:
        if features.get("hooks") is False:
            raise EvalKitError("Selected recovery adapter requires native hooks")
        flags["hooks"] = True
    lines += ["[features]"]
    for name, enabled in sorted(flags.items()):
        lines.append(f"{name} = {'true' if enabled else 'false'}")
    if recovery or project_trust:
        lines += [f"[projects.{toml_str(str(workspace))}]", 'trust_level = "trusted"']
    lines += ["[shell_environment_policy]", 'inherit = "core"', "[shell_environment_policy.set]",
              f"TMPDIR = {toml_str(str(workspace / '.tmp'))}",
              "[permissions.trial]",
              "filesystem = { " + ", ".join(f"{toml_str(k)} = {toml_str(v)}" for k, v in fs.items()) + " }",
              "[permissions.trial.network]", f"enabled = {'true' if isolation.get('network') else 'false'}"]
    return "\n".join(lines) + "\n"
