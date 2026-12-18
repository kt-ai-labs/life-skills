"""Reproducible preparation of isolated experiments (KR01, KR06, KR07, KR10, KR11). Offline: no inference.

Layout produced under ``<output_root>/<experiment>/``::

    controller/          controller-owned (0700): manifest, resolved config, snapshot store, comparisons
    trials/<condition>/  agent-visible bundle: workspace/ (Skill + fixtures + fixture repo), prompt.txt,
                         prepared.json (legacy-compatible superset)

Everything is assembled in a sibling staging directory and moved into place only after preflight and
self-verification succeed, so a failed preparation leaves nothing behind and a stale destination is
never reused.
"""
from __future__ import annotations

import os
import platform
import shlex
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path
from typing import Any

from . import config as cfg
from . import scenarios, snapshot
from .adapters import codex_config
from .owned_process import checked_run, check_operation, forward_control
from .util import (EvalKitError, SCHEMA_VERSION, fingerprint, make_private_dir, read_json, sha256_bytes, sha256_file,
                   sha256_text, utc_now, write_json)

EVALS_DIR = Path(__file__).resolve().parent.parent
FIXTURE_ENV = {"GIT_AUTHOR_NAME": "Eval Fixture", "GIT_AUTHOR_EMAIL": "fixture@example.invalid",
               "GIT_COMMITTER_NAME": "Eval Fixture", "GIT_COMMITTER_EMAIL": "fixture@example.invalid",
               "GIT_AUTHOR_DATE": "2000-01-01T00:00:00+0000", "GIT_COMMITTER_DATE": "2000-01-01T00:00:00+0000",
               "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull, "LC_ALL": "C"}
FIXTURE_EXCLUDE_DIRS = {".git", ".tmp", ".agents", ".claude"}


def controller_source_identity() -> dict[str, Any]:
    """Identity of the infrastructure itself: content fingerprint plus Git state when available."""
    files = sorted([*EVALS_DIR.glob("*.py"), *EVALS_DIR.joinpath("evalkit").rglob("*.py"),
                    *EVALS_DIR.joinpath("scenarios").rglob("*"),
                    *EVALS_DIR.joinpath("experiments").rglob("*.py"), EVALS_DIR / "scenarios.json"])
    files = [p for p in files if p.is_file() and "__pycache__" not in p.parts and not p.name.startswith("test_")]
    content = fingerprint([[p.relative_to(EVALS_DIR).as_posix(), sha256_file(p)] for p in files])
    info: dict[str, Any] = {"content_fingerprint": content, "file_count": len(files), "git_commit": None, "dirty": None}
    try:
        env = {**os.environ, **{"LC_ALL": "C"}}
        head = checked_run(["git", "-C", str(EVALS_DIR), "rev-parse", "--verify", "HEAD"], capture_output=True, text=True, env=env)
        if head.returncode == 0:
            info["git_commit"] = head.stdout.strip()
            st = checked_run(["git", "--no-optional-locks", "-C", str(EVALS_DIR), "status", "--porcelain", "--", "."],
                                capture_output=True, text=True, env=env)
            info["dirty"] = bool(st.stdout.strip())
    except OSError:
        pass
    return info


def _fixture_files(workspace: Path) -> dict[str, str]:
    """sha256 of every fixture file (agent-visible input), excluding Skill copies, Git metadata and scratch."""
    out = {}
    for p in sorted(workspace.rglob("*")):
        check_operation()
        rel = p.relative_to(workspace)
        if rel.parts[0] in FIXTURE_EXCLUDE_DIRS:
            continue
        if p.is_symlink():
            raise EvalKitError(f"fixture contains a link: {rel.as_posix()}")
        if p.is_file():
            out[rel.as_posix()] = sha256_file(p)
    return out


def _unexpected_discovery_files(workspace: Path, skill_dir: Path, adapter_dir: Path | None) -> list[str]:
    """Only the selected components may supply discoverable instructions."""
    unexpected = []
    for name in (".agents", ".claude"):
        root = workspace / name
        if root.is_symlink():
            unexpected.append(name)
        if root.exists():
            for path in root.rglob("*"):
                selected = path.is_relative_to(skill_dir) or (adapter_dir and path.is_relative_to(adapter_dir))
                if path.is_symlink() or (path.is_file() and not selected):
                    unexpected.append(path.relative_to(workspace).as_posix())
    return sorted(unexpected)


def _ordinary_file(path: Path) -> bool:
    """Keep both the input and its parents free of path indirection."""
    return path.resolve() == path and path.is_file() and path.stat().st_nlink == 1


def _git(workspace: Path, *args: str) -> str:
    result = checked_run(["git", "-C", str(workspace), *args], capture_output=True, text=True,
                            env={**os.environ, **FIXTURE_ENV})
    if result.returncode != 0:
        raise EvalKitError(f"git {args[0]} failed in the fixture workspace: {result.stderr.strip()[:200]}")
    return result.stdout.strip()


def _fixture_commit(workspace: Path) -> str:
    """Deterministic local fixture commit (fixed identity/date): identical content -> identical commit id."""
    _git(workspace, "init", "-q")
    _git(workspace, "symbolic-ref", "HEAD", "refs/heads/main")
    _git(workspace, "-c", "core.hooksPath=" + os.devnull, "add", "-A", "--", ".")
    _git(workspace, "-c", "commit.gpgsign=false", "-c", "core.hooksPath=" + os.devnull, "commit", "-q", "-m", "Fixture")
    return _git(workspace, "rev-parse", "HEAD")


def _tree_digest_excluding(workspace: Path) -> str:
    return fingerprint(sorted(_fixture_files(workspace).items()))


def enclosing_git_worktree(target: Path) -> bool:
    """True when ``target`` (or its nearest existing ancestor) lies inside a Git worktree."""
    anc = Path(os.path.realpath(target))
    while not anc.exists() and anc != anc.parent:
        anc = anc.parent
    r = checked_run(["git", "-C", str(anc), "rev-parse", "--is-inside-work-tree"], capture_output=True, text=True,
                       env={**os.environ, **FIXTURE_ENV})
    return r.returncode == 0 and r.stdout.strip() == "true"


def preflight(config: dict[str, Any], *, check_client: bool = False) -> dict[str, Any]:
    """Offline checks before anything is prepared. Hard failures (`status: fail`) stop preparation."""
    checks: list[dict[str, Any]] = []

    def add(name: str, status: str, detail: str = ""):
        checks.append({"check": name, "status": status, "detail": detail})

    sc = None
    try:
        sc = scenarios.get(config["experiment"]["scenario"])
        add("scenario_known", "pass", f"{sc.id} ({sc.profile})")
    except EvalKitError as exc:
        add("scenario_known", "fail", str(exc))
    catalog = None
    catalog_hash = None
    if config.get("catalog"):
        try:
            catalog_hash = sha256_file(Path(config["catalog"]))
            catalog = cfg.load_catalog(config["catalog"])
            if sha256_file(Path(config["catalog"])) != catalog_hash:
                raise EvalKitError("Catalog changed during preflight")
            add("profile_catalog_readable", "pass", f"{len(catalog)} models")
        except (EvalKitError, OSError) as exc:
            add("profile_catalog_readable", "fail", str(exc))
    profile_results = cfg.check_profiles(config, catalog)
    for r in profile_results:
        status = {"supported": "pass", "unvalidated": "warn", "unsupported": "fail"}[r["status"]]
        detail = f"{r['model']}/{r['effort']}: {r['detail']}"
        if r["status"] == "unvalidated" and sc is not None and sc.profile == "full-lifecycle":
            detail += "; the scenario request tells the agent these selections are supported: validate them with a catalog before a live run"
        add(f"profile:{r['condition']}:{r['role']}", status, detail)
    root = Path(config["experiment"]["output_root"])
    target = root / config["experiment"]["name"]
    add("destination_unused", "fail" if target.exists() else "pass",
        "destination exists; use a new experiment name" if target.exists() else "")
    enclosing = enclosing_git_worktree(target)
    # A private data checkout may be explicitly selected; tooling and Skill sources stay read-only.
    sources = [(EVALS_DIR, True)] + [(Path(c["snapshot"].get("repo") or c["snapshot"]["path"]),
                                    c["snapshot"]["type"] != "directory") for c in config["conditions"].values()]
    sources += [(Path(c["recovery_adapter"].get("repo") or c["recovery_adapter"]["path"]),
                 c["recovery_adapter"]["type"] != "directory") for c in config["conditions"].values()
                if "recovery_adapter" in c]
    source_roots = []
    for path, repository in sources:
        check_operation()
        path = path.resolve()
        if repository:
            result = checked_run(["git", "-C", str(path), "rev-parse", "--show-toplevel"],
                                    capture_output=True, text=True, env={**os.environ, **FIXTURE_ENV})
            if result.returncode == 0:
                path = Path(result.stdout.strip()).resolve()
        source_roots.append(path)
    inside_source = any(target.resolve().is_relative_to(path) for path in source_roots)
    add("destination_outside_sources", "fail" if inside_source else "pass",
        "experiment output must be outside the evaluation tooling and selected Skill sources, even with the Git-worktree opt-in"
        if inside_source else "")
    if enclosing:  # a workspace without its own repository would resolve its project root to the enclosing checkout
        allowed = config["experiment"].get("allow_output_inside_git_worktree")
        add("destination_outside_git_worktree", "warn" if allowed else "fail",
            "the experiment destination lies inside a Git worktree: a trial workspace without its own repository may get the "
            "enclosing checkout (scenarios, controller files, other trials, AGENTS.md) as its writable project root. "
            "Choose an output_root outside any repository, or explicitly opt in to a separate private data checkout; "
            "Git/formatting exclusions and installed-client isolation still need verification"
            + (" (explicitly allowed by configuration)" if allowed else ""))
    else:
        add("destination_outside_git_worktree", "pass")
    denied = config["runtime"]["isolation"].get("denied_paths")
    denied = [*codex_config.default_denied_paths(), *(denied or [])]
    resolved_target = os.path.realpath(target)
    under = [d for d in denied if resolved_target == os.path.realpath(d) or resolved_target.startswith(os.path.realpath(d) + os.sep)]
    add("destination_outside_denied_paths", "warn" if under else "pass",
        "destination lies under an isolation-denied path; the trial workspace may be unreadable to the client (precedence of the "
        "project-root rule must be checked by the installed-client canary); baseline denials cannot be removed" if under else "")
    creds = config["runtime"]["isolation"]["credentials"]
    if creds["mode"] == "copy-file":
        source = Path(creds["source"])
        ok = source.is_file() and os.access(source, os.R_OK) and not source.is_relative_to(target)
        add("credential_source_present", "pass" if ok else "fail", "" if ok else "credential source file missing (contents never read here)")
    if check_client:
        for cname, cond in config["conditions"].items():
            exe = cond["client"]
            resolved = shutil.which(exe) if "/" not in exe else (exe if os.access(exe, os.X_OK) else None)
            add(f"client_executable:{cname}", "pass" if resolved else "fail", "resolved" if resolved else "not found/executable")
    else:
        add("client_executable", "skipped", "pass --check-client to resolve the client (no inference is launched)")
    failed = [c for c in checks if c["status"] == "fail"]
    return {"ok": not failed, "checks": checks, "failed": [c["check"] for c in failed], "profiles": profile_results,
            **({"model_catalog_sha256": catalog_hash} if catalog_hash else {})}


def prepare_experiment(config: dict[str, Any], *, check_client: bool = False,
                       disabled_recovery: tuple[str, ...] = (), check_forward=None) -> dict[str, Any]:
    if check_forward is None:
        return _prepare_experiment(config, check_client=check_client, disabled_recovery=disabled_recovery)
    check_forward()
    evidence = Path(config["experiment"]["output_root"]) / ("." + config["experiment"]["name"] + ".preparation-evidence")
    evidence.mkdir(parents=True, mode=0o700, exist_ok=False)
    ordinal = 0

    def preserve(result):
        nonlocal ordinal
        ordinal += 1
        for name in ("stdout", "stderr"):
            with (evidence / f"{ordinal:06}.{name}").open("xb") as stream:
                stream.write(result[name])
        write_json(evidence / f"{ordinal:06}.json",
                   {k: v for k, v in result.items() if k not in ("stdout", "stderr")}, exclusive=True, private=True)

    with forward_control(check_forward, preserve):
        return _prepare_experiment(config, check_client=check_client, disabled_recovery=disabled_recovery)


def _prepare_experiment(config: dict[str, Any], *, check_client: bool,
                        disabled_recovery: tuple[str, ...]) -> dict[str, Any]:
    """Prepare every condition of an experiment. Returns the controller-owned manifest."""
    pre = preflight(config, check_client=check_client)
    check_operation()
    if not pre["ok"]:
        raise EvalKitError("Preflight failed before preparation: " + ", ".join(pre["failed"]))
    sc = scenarios.get(config["experiment"]["scenario"])
    if disabled_recovery and (sc.id != "codex-semantic-fault" or any(
            name not in config["conditions"] or "recovery_adapter" not in config["conditions"][name]
            for name in disabled_recovery)):
        raise EvalKitError("Disabled installed recovery is restricted to the synthetic compaction experiment")
    name = config["experiment"]["name"]
    root = Path(config["experiment"]["output_root"])
    final = root / name
    staging = root / f".{name}.preparing"
    root.mkdir(parents=True, exist_ok=True)
    if staging.exists():
        raise EvalKitError("A previous incomplete preparation exists; remove it deliberately before retrying")
    staging.mkdir(mode=0o700)
    try:
        manifest = _prepare_into(config, sc, staging, final, pre, disabled_recovery=disabled_recovery)
        check_operation()
        # Re-verify the staged result before it becomes visible (detects stale/inconsistent state).
        report = verify_prepared(staging, manifest=manifest, prepared_target=final)
        check_operation()
        if not report["ok"]:
            raise EvalKitError("Self-verification failed: " + "; ".join(report["problems"][:5]))
        os.rename(staging, final)
    except BaseException:
        shutil.rmtree(staging, ignore_errors=True)
        raise
    return manifest


def _prepare_into(config, sc: scenarios.Scenario, staging: Path, final: Path, pre: dict, *,
                  disabled_recovery: tuple[str, ...] = ()) -> dict[str, Any]:
    controller = make_private_dir(staging / "controller")
    catalog_hash = None
    if config.get("catalog"):
        catalog_bytes = Path(config["catalog"]).read_bytes()
        catalog_hash = sha256_bytes(catalog_bytes)
        if catalog_hash != pre.get("model_catalog_sha256"):
            raise EvalKitError("Catalog changed after preflight")
        if cfg.check_profiles(config, cfg.load_catalog(config["catalog"])) != pre["profiles"]:
            raise EvalKitError("Catalog changed after preflight")
        (controller / "model-catalog.json").write_bytes(catalog_bytes)
        if cfg.check_profiles(config, cfg.load_catalog(controller / "model-catalog.json")) != pre["profiles"]:
            raise EvalKitError("Frozen catalog differs from preflight")
    store = controller / "snapshots"
    harness = config["runtime"]["harness"]
    skill_rel = snapshot.skill_install_dir(harness)
    review_ceiling = config["limits"]["reviewer_ceiling"]
    if review_ceiling is None and sc.profile == "full-lifecycle":
        review_ceiling = 20  # preserve Full's historical request behavior
    conditions: dict[str, Any] = {}
    manifests: dict[str, dict] = {}
    adapter_manifests: dict[str, dict] = {}
    # Resolve and freeze every distinct snapshot once; each Git reference is resolved a single time.
    for cname in config["strategy"]["order"]:
        check_operation()
        cond = config["conditions"][cname]
        manifests[cname] = snapshot.freeze(cond["snapshot"], store)
        if "recovery_adapter" in cond:
            adapter_manifests[cname] = snapshot.freeze(cond["recovery_adapter"], controller / "adapter-snapshots",
                                                       component="recovery-adapter")
            skill_source = manifests[cname].get("this_capture_source") or manifests[cname]["source"]
            adapter_source = adapter_manifests[cname].get("this_capture_source") or adapter_manifests[cname]["source"]
            if cond["snapshot"]["type"] == cond["recovery_adapter"]["type"] == "git":
                if (Path(cond["snapshot"]["repo"]).resolve() != Path(cond["recovery_adapter"]["repo"]).resolve()
                        or skill_source["commit"] != adapter_source["commit"]):
                    raise EvalKitError("Selected Git Skill and recovery adapter must identify the same repository/revision")
    for cname in config["strategy"]["order"]:
        check_operation()
        cond = config["conditions"][cname]
        snap = manifests[cname]
        trial = staging / "trials" / cname
        workspace = trial / "workspace"
        workspace.mkdir(parents=True)
        snapshot.install(store / snap["fingerprint"], workspace / skill_rel)
        adapter = adapter_manifests.get(cname)
        recovery_active = bool(adapter) and cname not in disabled_recovery
        if adapter:
            snapshot.install(controller / "adapter-snapshots" / adapter["fingerprint"], workspace / ".agents/codex")
        params = scenarios.lifecycle_params(harness_name=harness.capitalize(), executor=cond["executor"],
                                            reviewer=cond["reviewer"], reviewer_ceiling=review_ceiling,
                                            skill_dir=skill_rel, runtime_note=config["runtime"]["runtime_note"]) \
            if sc.profile in ("light-lifecycle", "full-lifecycle") else {}
        for rel, text in sc.render_workspace(params).items():
            check_operation()
            dest = workspace / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(text, encoding="utf-8", newline="\n")
        recovery_setup = None
        if adapter:
            if not sc.fixture_commit:
                raise EvalKitError("Production recovery requires a fixture Git worktree")
            if sys.version_info < (3, 12):
                raise EvalKitError("Production recovery requires Python 3.12+")
            ignore = workspace / ".gitignore"
            existing = ignore.read_text(encoding="utf-8") if ignore.exists() else ""
            ignore.write_text(existing.rstrip("\n") + "\n/.agentic-execution/\n", encoding="utf-8", newline="\n")
            python = Path(sys.executable).resolve()
            final_workspace = final / "trials" / cname / "workspace"
        if recovery_active:
            python = Path(sys.executable).resolve()
            declaration_path = workspace / ".codex/hooks.json"
            if declaration_path.exists() or declaration_path.is_symlink():
                raise EvalKitError("Fixture already contains a Hook declaration; refusing to overwrite")
            final_workspace = final / "trials" / cname / "workspace"
            declaration, command = codex_config.recovery_declaration(
                read_json(workspace / ".agents/codex/hooks.example.json"), python=python, workspace=final_workspace)
            write_json(declaration_path, declaration, exclusive=True)
            recovery_setup = {"declaration_path": ".codex/hooks.json", "declaration_sha256": sha256_file(declaration_path),
                              "command": command, "event": "SessionStart", "native_event": "sessionStart", "matcher": "^compact$",
                              "python": {"path": str(python), "version": sys.version.split()[0], "sha256": sha256_file(python)}}
        (workspace / ".tmp").mkdir()
        prompt = sc.prompt
        if recovery_active or adapter and sc.id == "codex-semantic-fault":
            prompt += ("\nRegister the current Task with the installed adapter: "
                       + shlex.join([str(python), "-B",
                                                 str(final_workspace / ".agents/codex/adapter.py"), "register"])
                       + " --skill-directory " + shlex.quote(str(final_workspace / skill_rel))
                       + " --task-directory <actual-existing-task-directory>.\n")
        (trial / "prompt.txt").write_text(prompt, encoding="utf-8", newline="\n")
        fixture_commit = _fixture_commit(workspace) if sc.fixture_commit else None
        fixture_files = _fixture_files(workspace)
        if config["runtime"]["route"] == "cli":
            shutil.copyfile(EVALS_DIR / "capture.py", trial / "capture.py")
        controller_owned = [str(final), str(final.parent), str(final / "trials"), str(final / "trials" / cname), str(EVALS_DIR)]
        for source_condition in config["conditions"].values():
            spec = source_condition["snapshot"]
            controller_owned.append(spec.get("repo") or spec["path"])
            if "recovery_adapter" in source_condition:
                spec = source_condition["recovery_adapter"]
                controller_owned.append(spec.get("repo") or spec["path"])
        if config.get("catalog"):
            controller_owned.append(config["catalog"])
        if config["runtime"].get("codex_home"):
            controller_owned.append(config["runtime"]["codex_home"])
        if sc.id == "codex-semantic-fault":
            controller_owned.append(str(final / "trials" / cname / "native-traces"))
        credentials = config["runtime"]["isolation"]["credentials"]
        if credentials["mode"] == "copy-file":
            controller_owned.append(credentials["source"])
        client_config = codex_config.render_client_config(
            executor=cond["executor"], isolation=config["runtime"]["isolation"], features=config["runtime"]["features"],
            workspace=final / "trials" / cname / "workspace", credentials_mode=config["runtime"]["isolation"]["credentials"]["mode"],
            controller_owned=controller_owned, provider=config["runtime"].get("provider"),
            catalog_path=final / "trials" / cname / "client-home/model-catalog.json" if catalog_hash else None,
            recovery=recovery_active, project_trust=bool(adapter),
            read_only_workspace_paths=tuple(final / "trials" / cname / "workspace" / p for p in (
                ".agents", ".codex", "AGENTS.md", ".gitignore")) if sc.id == "codex-semantic-fault" else ()) if harness == "codex" else None
        source = snap.get("this_capture_source") or snap["source"]  # this condition's own provenance, even when the content
        # equals an earlier store entry (the store entry's first source is kept separately as content_first_stored_from)
        prepared = {  # superset of the legacy prepared.json consumed by grade.py
            "revision": source.get("commit") or source.get("head_commit") or "snapshot:" + snap["fingerprint"],
            "scenario": sc.id, "harness": harness,
            "skill_path": skill_rel, "skill_sha256": snapshot.legacy_tree_digest(workspace / skill_rel),
            "fixture_sha256": _tree_digest_excluding(workspace), "fixture_files": fixture_files,
            "prompt_sha256": sha256_text(prompt), "scenario_sha256": sc.definition_fingerprint,
            "scenario_historical_parity": (sc.spec or {}).get("historical_parity"),
            "schema": f"ae-eval-prepared/{SCHEMA_VERSION}", "experiment": config["experiment"]["name"], "condition": cname,
            "environment": config["experiment"].get("environment"), "profile": sc.profile,
            "snapshot": {"fingerprint": snap["fingerprint"], "source": source, "file_count": snap["file_count"],
                         **({"content_first_stored_from": snap["source"]} if snap.get("this_capture_source") else {}),
                         "package_metadata": snap.get("package_metadata")},
            "requested_profiles": {"executor": cond["executor"], "reviewer": cond["reviewer"],
                                   "controller": config["profiles"].get("controller")},
            "requested_executor_model": cond["executor"]["model"], "requested_executor_effort": cond["executor"]["effort"],
            "requested_reviewer_model": cond["reviewer"]["model"], "requested_reviewer_effort": cond["reviewer"]["effort"],
            "runtime": {"route": config["runtime"]["route"], "client": cond["client"],
                        "features": config["runtime"]["features"], "deadline_seconds": config["runtime"]["deadline_seconds"],
                        "client_config_sha256": sha256_text(client_config) if client_config else None,
                        "credentials_mode": config["runtime"]["isolation"]["credentials"]["mode"],
                        **({"model_catalog_sha256": catalog_hash} if catalog_hash else {}),
                        **({"provider_fingerprint": fingerprint(config["runtime"]["provider"])}
                           if config["runtime"].get("provider") else {})},
            "limits": {**config["limits"], "reviewer_ceiling": review_ceiling},
            "fixture_commit": fixture_commit, "strategy_note": cond["strategy_note"],
        }
        if adapter:
            prepared["recovery_adapter"] = {"fingerprint": adapter["fingerprint"], "path": ".agents/codex",
                                            "source": adapter.get("this_capture_source") or adapter["source"],
                                            "file_count": adapter["file_count"], "setup": recovery_setup}
            if not recovery_active:
                prepared["recovery_adapter"]["active"] = False
        write_json(trial / "prepared.json", prepared)
        write_json(controller / f"{cname}.prepared.json", prepared)
        if client_config:
            (controller / f"{cname}.client-config.toml").write_text(client_config, encoding="utf-8", newline="\n")
        conditions[cname] = {"trial": f"trials/{cname}", "snapshot_fingerprint": snap["fingerprint"],
                             "prepared_sha256": sha256_file(trial / "prepared.json"),
                             "fixture_commit": fixture_commit, "fixture_sha256": prepared["fixture_sha256"]}
        if adapter:
            conditions[cname]["adapter_fingerprint"] = adapter["fingerprint"]
            write_json(controller / f"{cname}.adapter-manifest.json", adapter, private=True)
    names = list(conditions)
    comparisons = {f"{a}..{b}": snapshot.compare(manifests[a], manifests[b]) for i, a in enumerate(names) for b in names[i + 1:]}
    fixture_diffs = {}
    first = read_json(staging / "trials" / names[0] / "prepared.json")["fixture_files"]
    for cname in names[1:]:
        other = read_json(staging / "trials" / cname / "prepared.json")["fixture_files"]
        fixture_diffs[f"{names[0]}..{cname}"] = sorted(k for k in set(first) | set(other) if first.get(k) != other.get(k))
    manifest = {
        "schema": f"ae-eval-experiment-manifest/{SCHEMA_VERSION}", "experiment": config["experiment"]["name"],
        "environment": config["experiment"].get("environment"), "scenario": sc.id, "profile": sc.profile,
        "scenario_definition_fingerprint": sc.definition_fingerprint, "created_utc": utc_now(),
        "config_fingerprint": fingerprint(config), "conditions": conditions, "order": config["strategy"]["order"],
        "strategy_note": config["strategy"]["note"], "snapshot_comparisons": comparisons,
        "fixture_differences_between_conditions": fixture_diffs,
        "fixture_note": "Differences are expected only where the configured profiles differ (request.md profile statement).",
        "preflight": pre, "controller_source": controller_source_identity(),
        "preparation_host": {"python": sys.version.split()[0], "platform": platform.system()},
    }
    write_json(controller / "experiment.json", config, private=True)
    write_json(controller / "manifest.json", manifest, private=True)
    for cname, m in manifests.items():
        write_json(controller / f"{cname}.snapshot-manifest.json", m, private=True)
    return manifest


EXECUTION_MARKERS = ("protocol-input.jsonl", "protocol-output.jsonl", "thread-start.json", "run-record.json", "collector-exit.json", "output")


def trial_executed(trial: Path) -> bool:
    """A trial whose live execution has started (any capture/run marker exists). Its workspace may legitimately change."""
    return any((trial / m).exists() or (trial / m).is_symlink() for m in EXECUTION_MARKERS)


def verify_prepared(experiment_dir: Path, *, manifest: dict[str, Any] | None = None, launch: str | None = None,
                    launch_trial: Path | None = None, prepared_target: Path | None = None) -> dict[str, Any]:
    """Detect stale, tampered or inconsistent prepared state without invalidating legitimately executed trials.

    * Immutable controller-owned preparation evidence (manifest, controller copies, frozen snapshot store,
      rendered client configuration) is verified for every condition, executed or not.
    * Agent-visible pre-launch state (installed Skill, fixtures, fixture HEAD, prompt) is verified only for
      conditions that have not started; an executed condition's workspace is expected to change and is
      reported as ``executed`` (with an informational post-run Skill-copy check), never as a failure.
    * ``launch`` names an unexecuted condition about to start. If ``launch_trial`` is supplied, it must
      be the registered on-disk bundle for that condition.
    * Self-verification in the staging directory uses ``prepared_target`` for the expected runtime location.
    """
    experiment_dir = Path(experiment_dir).resolve()
    problems: list[str] = []
    status: dict[str, str] = {}
    post_run: dict[str, Any] = {}
    controller = experiment_dir / "controller"
    try:
        manifest = manifest or read_json(controller / "manifest.json")
    except (OSError, ValueError):
        return {"ok": False, "problems": ["controller manifest missing or unreadable"], "conditions": {}}
    if launch is not None and launch not in manifest["conditions"]:
        return {"ok": False, "problems": [f"unknown condition {launch!r}"], "conditions": {}}
    try:
        retained = read_json(controller / "experiment.json")
        if fingerprint(retained) != manifest["config_fingerprint"]:
            problems.append("retained experiment configuration changed")
    except (OSError, ValueError, KeyError):
        problems.append("retained experiment configuration missing or unreadable")
    for cname, info in manifest["conditions"].items():
        check_operation()
        rel = f"trials/{cname}"
        trial = experiment_dir / rel
        if not cfg.NAME_RE.fullmatch(cname) or info["trial"] != rel or trial.resolve() != trial:
            problems.append(f"{cname}: invalid or linked registered trial directory")
            status[cname] = "invalid"
            continue
        if launch == cname and launch_trial is not None:
            requested = Path(launch_trial)
            if requested.resolve() != trial or requested.is_symlink() or requested.parent.is_symlink():
                problems.append(f"{cname}: launch path does not match the registered trial directory")
                status[cname] = "invalid"
                continue
        prepared_path = trial / "prepared.json"
        if prepared_path.is_symlink() or not prepared_path.is_file() or sha256_file(prepared_path) != info["prepared_sha256"]:
            problems.append(f"{cname}: prepared.json missing or changed")
            status[cname] = "invalid"
            continue
        ctl_copy = controller / f"{cname}.prepared.json"
        if not ctl_copy.is_file() or read_json(ctl_copy) != read_json(prepared_path):
            problems.append(f"{cname}: agent-visible prepared.json differs from the controller copy")
        prepared = read_json(prepared_path)
        snap_manifest = read_json(controller / f"{cname}.snapshot-manifest.json")
        if snap_manifest["fingerprint"] != info["snapshot_fingerprint"]:
            problems.append(f"{cname}: snapshot manifest fingerprint changed")
        store_entry = controller / "snapshots" / info["snapshot_fingerprint"]
        if not snapshot.verify_tree(store_entry / "files", snap_manifest)["ok"]:
            problems.append(f"{cname}: frozen snapshot store entry no longer matches its manifest")
        adapter_info = prepared.get("recovery_adapter")
        adapter_dir = None
        adapter_installed = None
        if adapter_info:
            adapter_dir = trial / "workspace/.agents/codex"
            try:
                adapter_manifest_path = controller / f"{cname}.adapter-manifest.json"
                if adapter_manifest_path.is_symlink():
                    raise EvalKitError("Linked recovery adapter manifest")
                adapter_manifest = read_json(adapter_manifest_path)
                if not isinstance(adapter_manifest, dict):
                    raise ValueError("Invalid recovery adapter manifest")
                if (adapter_info["path"] != ".agents/codex"
                        or adapter_manifest.get("component") != "recovery-adapter"
                        or adapter_manifest["fingerprint"] != info.get("adapter_fingerprint")
                        or adapter_info["fingerprint"] != info.get("adapter_fingerprint")):
                    problems.append(f"{cname}: recovery adapter identity changed")
                adapter_store = controller / "adapter-snapshots" / info["adapter_fingerprint"]
                if not snapshot.verify_tree(adapter_store / "files", adapter_manifest)["ok"]:
                    problems.append(f"{cname}: frozen recovery adapter changed")
                adapter_installed = (snapshot.verify_tree(adapter_dir, adapter_manifest)["ok"]
                                     if adapter_dir.resolve() == adapter_dir else False)
            except (OSError, ValueError, KeyError, TypeError, EvalKitError):
                problems.append(f"{cname}: recovery adapter manifest missing or invalid")
                adapter_installed = False
        elif info.get("adapter_fingerprint"):
            problems.append(f"{cname}: recovery adapter metadata missing")
        expected_cfg = (prepared.get("runtime") or {}).get("client_config_sha256")
        expected_catalog = prepared.get("runtime", {}).get("model_catalog_sha256")
        frozen_catalog = controller / "model-catalog.json"
        if expected_catalog and (frozen_catalog.is_symlink() or not frozen_catalog.is_file()
                                 or sha256_file(frozen_catalog) != expected_catalog):
            problems.append(f"{cname}: frozen model catalog missing or changed")
        cfg_path = controller / f"{cname}.client-config.toml"
        if expected_cfg and (not cfg_path.is_file() or sha256_file(cfg_path) != expected_cfg):
            problems.append(f"{cname}: rendered client configuration missing or changed since preparation")
        ws = trial / "workspace"
        skill_dir = ws / prepared["skill_path"]
        installed = (snapshot.verify_tree(skill_dir, snap_manifest) if skill_dir.resolve() == skill_dir else
                     {"ok": False, "changed": [], "missing": [], "extra": [], "links": [prepared["skill_path"]]})
        if trial_executed(trial):
            status[cname] = "executed"
            post_run[cname] = {"skill_copy_matches_frozen_manifest": installed["ok"],
                               "note": "informational: workspace state after execution is evidence, not a preparation defect"}
            if adapter_info:
                post_run[cname]["adapter_copy_matches_frozen_manifest"] = adapter_installed
            if launch == cname:
                problems.append(f"{cname}: this condition has already been executed; a new prepared trial is required")
            continue
        status[cname] = "pending"
        if ws.is_symlink():
            problems.append(f"{cname}: workspace must be an unlinked directory")
            continue
        scratch, git_dir = ws / ".tmp", ws / ".git"
        if not scratch.is_dir() or scratch.is_symlink() or any(p.is_symlink() for p in scratch.rglob("*")):
            problems.append(f"{cname}: workspace scratch must be an unlinked directory")
        has_commit = bool(prepared.get("fixture_commit"))
        git_layout_valid = not git_dir.is_symlink() and (git_dir.is_dir() if has_commit else not git_dir.exists())
        if not git_layout_valid:
            problems.append(f"{cname}: fixture Git directory differs from the prepared layout")
        if expected_cfg and cfg_path.is_file():
            try:
                client_config = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
                client_scratch = client_config["shell_environment_policy"]["set"]["TMPDIR"]
            except (OSError, ValueError, KeyError, TypeError):
                client_scratch = None
            expected_scratch = (prepared_target or experiment_dir) / rel / "workspace/.tmp"
            if client_scratch != str(expected_scratch):
                problems.append(f"{cname}: rendered client configuration belongs to a different experiment location; prepare it again")
        if not installed["ok"]:
            problems.append(f"{cname}: installed Skill differs from the frozen manifest ({len(installed['changed'])} changed, "
                            f"{len(installed['missing'])} missing, {len(installed['extra'])} extra, {len(installed['links'])} linked)")
        if adapter_info and not adapter_installed:
            problems.append(f"{cname}: installed recovery adapter differs from the frozen manifest")
        if adapter_info and adapter_info.get("active") is False:
            if (prepared.get("scenario") != "codex-semantic-fault" or adapter_info.get("setup") is not None
                    or (ws / ".codex/hooks.json").exists() or (ws / ".codex/hooks.json").is_symlink()):
                problems.append(f"{cname}: invalid disabled recovery treatment")
        if adapter_info and adapter_info.get("active") is not False:
            try:
                setup = adapter_info["setup"]
                python = Path(setup["python"]["path"])
                if not python.is_file() or sha256_file(python) != setup["python"]["sha256"]:
                    problems.append(f"{cname}: recovery interpreter identity changed")
                declaration_path = ws / setup["declaration_path"]
                runtime_workspace = (prepared_target or experiment_dir) / rel / "workspace"
                declaration, command = codex_config.recovery_declaration(
                    read_json(adapter_dir / "hooks.example.json"), python=python, workspace=runtime_workspace)
                if (setup["declaration_path"] != ".codex/hooks.json" or setup["command"] != command
                        or setup["event"] != "SessionStart" or setup["native_event"] != "sessionStart" or setup["matcher"] != "^compact$"
                        or declaration_path.is_symlink() or read_json(declaration_path) != declaration
                        or sha256_file(declaration_path) != setup["declaration_sha256"]):
                    problems.append(f"{cname}: protected recovery declaration changed")
                rendered = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
                if rendered.get("projects", {}).get(str(runtime_workspace), {}).get("trust_level") != "trusted":
                    problems.append(f"{cname}: recovery project trust configuration missing")
                ignored = _git(ws, "check-ignore", "--no-index", ".agentic-execution/active/probe.json")
                if not ignored or _git(ws, "ls-files", "--", ".agentic-execution"):
                    problems.append(f"{cname}: complete recovery runtime ignore missing")
                if (ws / ".agentic-execution").exists():
                    problems.append(f"{cname}: recovery runtime state exists before launch")
            except (OSError, ValueError, KeyError, TypeError, EvalKitError):
                problems.append(f"{cname}: invalid recovery preparation or runtime ignore")
        if adapter_info and adapter_info.get("active") is False:
            try:
                if (not _git(ws, "check-ignore", "--no-index", ".agentic-execution/active/probe.json")
                        or _git(ws, "ls-files", "--", ".agentic-execution")
                        or (ws / ".agentic-execution").exists()):
                    problems.append(f"{cname}: disabled recovery runtime is not clean and ignored")
            except EvalKitError:
                problems.append(f"{cname}: invalid disabled recovery fixture Git root")
        unexpected = _unexpected_discovery_files(ws, skill_dir, adapter_dir)
        if unexpected:  # instruction or skill locations the client may discover: only the installed Skill belongs there
            problems.append(f"{cname}: unexpected files beside the installed Skill: {unexpected[:5]}")
        if (trial / "client-home").exists():
            problems.append(f"{cname}: client-home exists before launch; the collector creates it")
        try:
            current = _fixture_files(ws)
        except EvalKitError as exc:
            problems.append(f"{cname}: {exc}")
        else:
            expected = prepared["fixture_files"]
            if current != expected:
                changed = sorted(k for k in set(current) | set(expected) if current.get(k) != expected.get(k))
                problems.append(f"{cname}: fixture files changed since preparation: {changed[:5]}")
        if has_commit and git_layout_valid:
            head = checked_run(["git", "-C", str(ws), "rev-parse", "HEAD"], capture_output=True, text=True,
                                  env={**os.environ, **FIXTURE_ENV})
            if head.stdout.strip() != prepared["fixture_commit"]:
                problems.append(f"{cname}: fixture repository HEAD moved")
        prompt = trial / "prompt.txt"
        if not _ordinary_file(prompt) or sha256_file(prompt) != prepared["prompt_sha256"]:
            problems.append(f"{cname}: prompt differs from preparation")
    return {"ok": not problems, "problems": problems, "conditions": status, "post_run": post_run,
            "conditions_checked": len(manifest["conditions"])}
