"""Experiment configuration: portable, neutral and validated before any inference (KR06, KR07, KR10).

Configuration is TOML (or JSON). Nothing about a machine, account, binary location or model ID is
hardcoded in the infrastructure; arms are arbitrary named *conditions*, each selecting a Skill snapshot
source and optionally overriding the Executor/Reviewer/Controller profile or runtime options.
Relative paths resolve against the configuration file's directory.
"""
from __future__ import annotations

import ipaddress
import json
import math
import os
import re
import tomllib
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from .util import EvalKitError

SCHEMA = "ae-eval-experiment/1"
NAME_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")
FEATURE_RE = re.compile(r"[A-Za-z0-9_-]+")
HARNESSES = ("codex", "claude")
ROUTES = ("app-server", "cli")
CREDENTIAL_MODES = ("none", "copy-file")
PROVIDER_FIELDS = {"name": str, "base_url": str, "wire_api": str, "requires_openai_auth": bool,
                   "supports_websockets": bool, "request_max_retries": int, "stream_max_retries": int,
                   "stream_idle_timeout_ms": int}


def _provider_endpoint(endpoint: str) -> None:
    error = "Provider endpoint must be HTTPS or strict loopback HTTP, without credentials, query or fragment; authority and port must be valid"
    # urlsplit normalizes some whitespace and tolerates empty delimiters and bracket suffixes.
    if any(c.isspace() or ord(c) < 32 or ord(c) == 127 for c in endpoint) or any(c in endpoint for c in "\\?#"):
        raise EvalKitError(error)
    try:
        url = urlsplit(endpoint)
        host = url.hostname
        if url.scheme not in ("https", "http") or not host or any(c in url.netloc for c in "@%"):
            raise ValueError
        if url.netloc.startswith("["):
            end = url.netloc.index("]")
            ip = ipaddress.IPv6Address(host)
            suffix = url.netloc[end + 1:]
            if suffix and not re.fullmatch(r":[0-9]+", suffix):
                raise ValueError
        else:
            if any(c in url.netloc for c in "[]") or url.netloc.count(":") > 1:
                raise ValueError
            if ":" in url.netloc and not re.fullmatch(r"[0-9]+", url.netloc.rsplit(":", 1)[1]):
                raise ValueError
            try:
                ip = ipaddress.IPv4Address(host)
            except ipaddress.AddressValueError:
                ip = None
        if url.port is not None and not 1 <= url.port <= 65535:
            raise ValueError
        local = host == "localhost" or ip is not None and (
            ip.is_loopback if ip.version == 4 else ip == ipaddress.IPv6Address("::1"))
        if url.scheme == "http" and not local:
            raise ValueError
    except ValueError:
        raise EvalKitError(error) from None


def _codex_import(raw: dict, base: Path) -> dict:
    """Select only a provider and optional catalog; never retain the user's full configuration."""
    out = {}
    if not any(k in raw for k in ("codex_home", "provider", "catalog_from_codex")):
        return out
    if "codex_home" in raw:
        _require(raw, "codex_home", str, "runtime")
    home = Path(_resolve(base, raw.get("codex_home", os.environ.get("CODEX_HOME") or str(Path.home() / ".codex")))).resolve()
    out["codex_home"] = str(home)
    imported = {}
    provider = raw.get("provider")
    from_catalog = raw.get("catalog_from_codex", False)
    if type(from_catalog) is not bool:
        raise EvalKitError("runtime.catalog_from_codex must be a boolean")
    if provider is not None:
        _only(provider, {"id", "settings"}, "runtime.provider")
    if from_catalog or (provider is not None and "settings" not in provider):
        try:
            imported = tomllib.loads((home / "config.toml").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            raise EvalKitError("Cannot import selected Codex configuration") from None
    if provider is not None:
        pid = _require(provider, "id", str, "runtime.provider")
        if not NAME_RE.fullmatch(pid):
            raise EvalKitError("runtime.provider.id must be a short identifier")
        settings = provider.get("settings", imported.get("model_providers", {}).get(pid))
        if settings is None and pid == "openai":
            settings = {}
        _only(settings, set(PROVIDER_FIELDS), "selected provider settings (environment/header authentication is unsupported)")
        for key, value in settings.items():
            if type(value) is not PROVIDER_FIELDS[key]:
                raise EvalKitError(f"Invalid selected provider setting type: {key}")
            if type(value) is int and value < 0:
                raise EvalKitError(f"Selected provider setting must be nonnegative: {key}")
        if "base_url" in settings:
            _provider_endpoint(settings["base_url"])
        if settings.get("wire_api", "responses") != "responses":
            raise EvalKitError("Only the Codex responses wire API is supported")
        out["provider"] = {"id": pid, "settings": dict(settings)}
    if from_catalog:
        source = imported.get("model_catalog_json")
        if not isinstance(source, str) or not source:
            raise EvalKitError("Selected Codex configuration has no model_catalog_json")
        out["imported_catalog"] = _resolve(home, source)
    return out


def load(path: Path) -> dict[str, Any]:
    path = Path(path)
    try:
        if path.suffix == ".json":
            raw = json.loads(path.read_text(encoding="utf-8"))
        else:
            raw = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise EvalKitError(f"Cannot read configuration: {exc}") from exc
    return validate(raw, base=path.resolve().parent)


def _require(table: dict, key: str, kind: type, where: str):
    if key not in table or not isinstance(table[key], kind) or (kind is str and not table[key].strip()):
        raise EvalKitError(f"Configuration {where}.{key} is required ({kind.__name__})")
    return table[key]


def _only(table: Any, allowed: set[str], where: str) -> None:
    """Never silently ignore a configuration key (a misspelt option would otherwise change nothing)."""
    location = where or "the top level"
    if not isinstance(table, dict):
        raise EvalKitError(f"Configuration {location} must be a table")
    unknown = sorted(set(table) - allowed)
    if unknown:
        raise EvalKitError(f"Unsupported option(s) in {location}: {', '.join(unknown)}")


def _profile(raw: Any, where: str) -> dict[str, str]:
    if not isinstance(raw, dict):
        raise EvalKitError(f"Configuration {where} must be a table with model and effort")
    _only(raw, {"model", "effort", "label"}, where)
    out = {"model": _require(raw, "model", str, where), "effort": _require(raw, "effort", str, where)}
    if "label" in raw:
        out["label"] = _require(raw, "label", str, where)
    return out


def _resolve(base: Path, value: str) -> str:
    p = Path(value).expanduser()
    return str(p if p.is_absolute() else (base / p).resolve())


def _client(base: Path, value: Any, where: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise EvalKitError(f"Configuration {where} must name an executable or its path")
    return _resolve(base, value) if "/" in value or value.startswith("~") else value


def _isolation_paths(isolation: dict, key: str, base: Path) -> list[str]:
    paths = isolation.get(key, [])
    if not isinstance(paths, list) or not all(isinstance(p, str) and p.strip() for p in paths):
        raise EvalKitError(f"runtime.isolation.{key} must be an array of paths")
    return [_resolve(base, p) for p in paths]


def _source(raw: Any, base: Path, where: str, *, adapter: bool = False) -> dict[str, Any]:
    if not isinstance(raw, dict):
        raise EvalKitError(f"Configuration {where} must be a table")
    path_key = "adapter_path" if adapter else "skill_path"
    _only(raw, {"type", "repo", "ref", "path", path_key}, where)
    kind = raw.get("type")
    out: dict[str, Any] = {"type": kind}
    if kind == "git":
        out["repo"] = _resolve(base, _require(raw, "repo", str, where))
        out["ref"] = _require(raw, "ref", str, where)
    elif kind == "worktree":
        out["repo"] = _resolve(base, _require(raw, "repo", str, where))
    elif kind == "directory":
        out["path"] = _resolve(base, _require(raw, "path", str, where))
    else:
        raise EvalKitError(f"Configuration {where}.type must be git, worktree or directory")
    if path_key in raw:
        out["skill_path"] = _require(raw, path_key, str, where)
    return out


def validate(raw: dict[str, Any], *, base: Path) -> dict[str, Any]:
    """Return a normalized experiment configuration or raise EvalKitError."""
    _only(raw, {"schema", "experiment", "runtime", "profiles", "limits", "conditions", "strategy", "catalog"}, "")
    if raw.get("schema") != SCHEMA:
        raise EvalKitError(f"Configuration schema must be {SCHEMA!r}")
    exp = _require(raw, "experiment", dict, "")
    _only(exp, {"name", "scenario", "environment", "output_root", "allow_output_inside_git_worktree", "description"}, "experiment")
    if "allow_output_inside_git_worktree" in exp and type(exp["allow_output_inside_git_worktree"]) is not bool:
        raise EvalKitError("experiment.allow_output_inside_git_worktree must be a boolean")
    name = _require(exp, "name", str, "experiment")
    if not NAME_RE.fullmatch(name):
        raise EvalKitError("experiment.name must be a short file-safe identifier")
    runtime_raw = _require(raw, "runtime", dict, "")
    harness = _require(runtime_raw, "harness", str, "runtime")
    if harness not in HARNESSES:
        raise EvalKitError(f"runtime.harness must be one of {HARNESSES}")
    route = runtime_raw.get("route", "app-server" if harness == "codex" else "cli")
    if route not in ROUTES:
        raise EvalKitError(f"runtime.route must be one of {ROUTES}")
    _only(runtime_raw, {"harness", "route", "client", "features", "deadline_seconds", "runtime_note", "isolation",
                        "codex_home", "provider", "catalog_from_codex"}, "runtime")
    selected = _codex_import(runtime_raw, base)
    if selected and harness != "codex":
        raise EvalKitError("Codex provider/home/catalog options require the codex harness")
    if route == "app-server" and harness != "codex":
        raise EvalKitError("The app-server route is only supported by the codex adapter")
    isolation = runtime_raw.get("isolation", {})
    _only(isolation, {"readable_paths", "writable_paths", "protected_paths", "denied_paths", "network", "credentials"},
          "runtime.isolation")
    network = isolation.get("network", False)
    if not isinstance(network, bool):
        raise EvalKitError("runtime.isolation.network must be a boolean")
    features = runtime_raw.get("features", {})
    if not isinstance(features, dict) or not all(FEATURE_RE.fullmatch(k) and isinstance(v, bool) for k, v in features.items()):
        raise EvalKitError("runtime.features must be a table of named boolean flags")
    creds = isolation.get("credentials", {"mode": "none"})
    _only(creds, {"mode", "source"}, "runtime.isolation.credentials")
    if creds.get("mode") not in CREDENTIAL_MODES:
        raise EvalKitError(f"runtime.isolation.credentials.mode must be one of {CREDENTIAL_MODES}")
    if creds["mode"] == "none" and "source" in creds:
        raise EvalKitError("Credential source requires copy-file mode")
    if creds["mode"] == "copy-file":
        home = Path(selected.get("codex_home") or os.environ.get("CODEX_HOME") or Path.home() / ".codex").expanduser().resolve()
        selected.setdefault("codex_home", str(home))
        source = _resolve(base, _require(creds, "source", str, "runtime.isolation.credentials")) if "source" in creds else str(home / "auth.json")
        creds = {"mode": "copy-file", "source": str(Path(source).resolve())}
    if selected.get("provider", {}).get("settings", {}).get("requires_openai_auth") and creds["mode"] != "copy-file":
        raise EvalKitError("Selected provider requires file authentication: select copy-file explicitly")
    runtime = {
        **{k: v for k, v in selected.items() if k != "imported_catalog"},
        "harness": harness, "route": route,
        "client": _client(base, runtime_raw.get("client", harness), "runtime.client"),
        "features": features.copy(),
        "deadline_seconds": runtime_raw.get("deadline_seconds"),
        "runtime_note": runtime_raw.get("runtime_note", "Use actual host tools and the governing Skill to choose waiting and continuation."),
        "isolation": {
            "readable_paths": _isolation_paths(isolation, "readable_paths", base),
            "writable_paths": _isolation_paths(isolation, "writable_paths", base),
            "protected_paths": _isolation_paths(isolation, "protected_paths", base),
            "denied_paths": _isolation_paths(isolation, "denied_paths", base) if "denied_paths" in isolation else None,
            "network": network,
            "credentials": creds,
        },
    }
    deadline = runtime["deadline_seconds"]
    if deadline is not None and (type(deadline) not in (int, float) or deadline <= 0
                                 or (isinstance(deadline, float) and not math.isfinite(deadline))):
        raise EvalKitError("runtime.deadline_seconds must be a finite positive number")
    profiles_raw = _require(raw, "profiles", dict, "")
    _only(profiles_raw, {"executor", "reviewer", "controller"}, "profiles")
    profiles = {"executor": _profile(profiles_raw.get("executor"), "profiles.executor"),
                "reviewer": _profile(profiles_raw.get("reviewer"), "profiles.reviewer")}
    if "controller" in profiles_raw:  # observable evidence only; never launched by this infrastructure
        ctl = profiles_raw["controller"]
        _only(ctl, {"model", "effort", "label"}, "profiles.controller")
        profiles["controller"] = {k: str(v) for k, v in ctl.items() if k in ("model", "effort", "label")}
    limits = raw.get("limits", {})
    _only(limits, {"reviewer_ceiling"}, "limits")
    ceiling = limits.get("reviewer_ceiling")
    if "reviewer_ceiling" in limits and (type(ceiling) is not int or not 1 <= ceiling <= 98):
        raise EvalKitError("limits.reviewer_ceiling must be an integer from 1 to 98 (the lifecycle request names the next ordinal)")
    conditions_raw = _require(raw, "conditions", dict, "")
    if not conditions_raw:
        raise EvalKitError("At least one condition is required")
    conditions = {}
    for cname, c in conditions_raw.items():
        if not NAME_RE.fullmatch(cname):
            raise EvalKitError(f"Condition name is not file-safe: {cname!r}")
        if not isinstance(c, dict):
            raise EvalKitError(f"conditions.{cname} must be a table")
        _only(c, {"snapshot", "recovery_adapter", "executor", "reviewer", "strategy_note", "client"}, f"conditions.{cname}")
        cond = {"snapshot": _source(c.get("snapshot"), base, f"conditions.{cname}.snapshot")}
        if "recovery_adapter" in c:
            if harness != "codex" or route != "app-server":
                raise EvalKitError("recovery_adapter requires the Codex app-server route")
            cond["recovery_adapter"] = _source(c["recovery_adapter"], base,
                                                f"conditions.{cname}.recovery_adapter", adapter=True)
        for role in ("executor", "reviewer"):
            cond[role] = _profile(c[role], f"conditions.{cname}.{role}") if role in c else dict(profiles[role])
        cond["strategy_note"] = str(c.get("strategy_note", ""))
        cond["client"] = _client(base, c.get("client", runtime["client"]), f"conditions.{cname}.client")
        conditions[cname] = cond
    _only(raw.get("strategy", {}), {"order", "catalog", "note"}, "strategy")
    order = raw.get("strategy", {}).get("order", list(conditions))
    if sorted(order) != sorted(conditions):
        raise EvalKitError("strategy.order must list every condition exactly once")
    catalog = raw.get("strategy", {}).get("catalog") or raw.get("catalog")
    if catalog and selected.get("imported_catalog"):
        raise EvalKitError("Select either an explicit catalog or catalog_from_codex, not both")
    return {
        "schema": SCHEMA,
        "experiment": {"name": name, "scenario": _require(exp, "scenario", str, "experiment"),
                       "environment": exp.get("environment"),  # neutral, local-only label
                       "output_root": str(Path(_resolve(base, _require(exp, "output_root", str, "experiment"))).resolve()),  # canonical: rendered paths and checks agree
                       "allow_output_inside_git_worktree": exp.get("allow_output_inside_git_worktree") is True,
                       "description": exp.get("description", "")},
        "runtime": runtime, "profiles": profiles, "limits": {"reviewer_ceiling": ceiling},
        "conditions": conditions, "strategy": {"order": list(order), "note": raw.get("strategy", {}).get("note", "")},
        "catalog": _resolve(base, catalog) if catalog else selected.get("imported_catalog"),
    }


# ----------------------------------------------------------------------------- profile catalog

def load_catalog(path: str | Path) -> dict[str, set[str]]:
    """Parse a supported-profile catalog {"models": [{"slug", "supported_reasoning_levels": [...]}]}."""
    try:
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise EvalKitError(f"Cannot read profile catalog: {exc}") from exc
    items = raw if isinstance(raw, list) else raw.get("models", raw.get("data")) if isinstance(raw, dict) else None
    if not isinstance(items, list):
        raise EvalKitError("Profile catalog has no model list")
    catalog: dict[str, set[str]] = {}
    for m in items:
        slug = m.get("slug") or m.get("model") or m.get("id")
        levels = m.get("supported_reasoning_levels") or m.get("supportedReasoningEfforts") or []
        efforts = {(lv.get("effort") or lv.get("reasoningEffort")) if isinstance(lv, dict) else lv for lv in levels}
        if slug:
            catalog[slug] = {e for e in efforts if e}
    return catalog


def check_profiles(config: dict[str, Any], catalog: dict[str, set[str]] | None) -> list[dict[str, Any]]:
    """Validate requested profiles against a catalog; without one they are *unvalidated*, never assumed."""
    results = []
    for cname, cond in config["conditions"].items():
        for role in ("executor", "reviewer"):
            p = cond[role]
            if catalog is None:
                status, detail = "unvalidated", "no catalog supplied"
            elif p["model"] not in catalog:
                status, detail = "unsupported", f"model not in catalog: {p['model']}"
            elif p["effort"] not in catalog[p["model"]]:
                status, detail = "unsupported", f"effort {p['effort']!r} not supported by {p['model']}"
            else:
                status, detail = "supported", "listed in catalog"
            results.append({"condition": cname, "role": role, "model": p["model"], "effort": p["effort"],
                            "status": status, "detail": detail})
    return results
