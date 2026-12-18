"""Effective Skill snapshots: capture, fingerprint, freeze, install, verify and compare (KR10, KR11).

A snapshot identifies the *effective contents* of a Skill (path, sha256, executable bit of every
file), not a Git SHA or a version label. Git provenance and dirty state are recorded separately.
Sources are never modified: committed content is read with Git plumbing (no checkout), uncommitted
content is read from the working tree, and no commit/stash is needed.
"""
from __future__ import annotations

import fnmatch
import json
import os
import shutil
import stat
import subprocess
from pathlib import Path
from typing import Any
from .owned_process import checked_run, check_operation

from .util import (COMMIT_RE, EvalKitError, SCHEMA_VERSION, fingerprint, read_json, safe_relpath, sha256_bytes,
                   sha256_file, utc_now, write_json)

DEFAULT_SKILL_PATH = "plugins/general/agentic-execution/skills/agentic-execution"
DEFAULT_ADAPTER_PATH = "plugins/general/agentic-execution/codex"
COMPONENTS = {"skill": (DEFAULT_SKILL_PATH, "SKILL.md"),
              "recovery-adapter": (DEFAULT_ADAPTER_PATH, "adapter.py")}
# Never part of a Skill's effective content; recorded in the manifest so the rule is auditable.
DEFAULT_EXCLUDES = (".DS_Store", "__pycache__", "*.pyc", "*.pyo", ".git", ".gitignore-local", "*.swp")
HARNESS_SKILL_DIRS = {"codex": ".agents/skills", "claude": ".claude/skills"}  # supported discovery locations
SKILL_NAME = "agentic-execution"
GIT_ENV = {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull, "GIT_TERMINAL_PROMPT": "0",
           "LC_ALL": "C"}


def _git(repo: Path, *args: str, check: bool = True, text: bool = True) -> subprocess.CompletedProcess:
    env = {**os.environ, **GIT_ENV}
    result = checked_run(["git", "--no-optional-locks", "-C", str(repo), *args], capture_output=True, text=text, env=env)
    if check and result.returncode != 0:
        detail = result.stderr if text else result.stderr.decode(errors="replace")
        raise EvalKitError(f"git {' '.join(args[:2])} failed: {detail.strip()[:300]}")
    return result


def _excluded(relative: str, excludes: tuple[str, ...]) -> bool:
    return any(fnmatch.fnmatch(part, pattern) for part in relative.split("/") for pattern in excludes)


def _is_executable(mode: int) -> bool:
    return bool(mode & stat.S_IXUSR)


def _file_record(relative: str, data: bytes, executable: bool) -> dict[str, Any]:
    return {"path": relative, "size": len(data), "sha256": sha256_bytes(data), "executable": executable}


def content_fingerprint(files: list[dict[str, Any]]) -> str:
    """Identity of effective content: independent of timestamps, provenance and source kind."""
    return fingerprint([[f["path"], f["sha256"], bool(f["executable"])] for f in sorted(files, key=lambda f: f["path"])])


def legacy_tree_digest(root: Path) -> str:
    """Byte-compatible with the legacy run.digest() (kept so prepared.json stays grade.py-compatible)."""
    import hashlib

    h = hashlib.sha256()
    for p in sorted(root.rglob("*")):
        if p.is_symlink():
            raise EvalKitError(f"Unexpected link: {p.name}")
        if p.is_file():
            h.update(p.relative_to(root).as_posix().encode() + b"\0")
            h.update(hashlib.sha256(p.read_bytes()).digest())
    return h.hexdigest()


# ----------------------------------------------------------------------------- capture

def _capture_git(repo: Path, ref: str, skill_path: str, excludes) -> tuple[dict[str, bytes], dict[str, bool], dict]:
    resolved = _git(repo, "rev-parse", "--verify", "--quiet", ref + "^{commit}", check=False)
    commit = resolved.stdout.strip()
    if resolved.returncode != 0 or not COMMIT_RE.fullmatch(commit):
        raise EvalKitError(f"Cannot resolve Git reference to a commit: {ref!r}")
    listing = _git(repo, "ls-tree", "-r", "-z", "--full-tree", commit, "--", skill_path, text=False).stdout
    contents, modes = {}, {}
    prefix = skill_path.rstrip("/") + "/"
    for entry in filter(None, listing.split(b"\0")):
        check_operation()
        meta, name = entry.split(b"\t", 1)
        mode, kind, oid = meta.decode().split()
        path = name.decode()
        if kind != "blob" or mode in ("120000", "160000"):
            raise EvalKitError(f"Unsupported Skill entry (symlink/submodule): {path}")
        relative = path[len(prefix):]
        if _excluded(relative, excludes):
            continue
        blob = _git(repo, "cat-file", "blob", oid, text=False).stdout
        contents[safe_relpath(relative)] = blob
        modes[relative] = mode == "100755"
    if not contents:
        raise EvalKitError(f"No Skill files at {skill_path!r} in {ref!r}")
    provenance = {"type": "git", "requested_ref": ref, "commit": commit, "dirty": False,
                  "note": "Committed content read with Git plumbing; the working tree was not consulted."}
    return contents, modes, provenance


def _git_visible_files(repo: Path, skill_path: str) -> tuple[list[str], dict]:
    """Tracked plus untracked-not-ignored files below skill_path (the git-visible working set)."""
    out = _git(repo, "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", skill_path, text=False).stdout
    names = sorted({n.decode() for n in out.split(b"\0") if n})
    head = _git(repo, "rev-parse", "--verify", "--quiet", "HEAD^{commit}", check=False).stdout.strip() or None
    status = _git(repo, "status", "--porcelain=v1", "-z", "--untracked-files=all", "--", skill_path, text=False).stdout
    changes = []
    items = [s for s in status.split(b"\0") if s]
    i = 0
    while i < len(items):
        code, path = items[i][:2].decode(), items[i][3:].decode()
        if code[0] in "RC":  # rename/copy carries a second path entry
            i += 1
        changes.append({"status": code.strip() or code, "path": path})
        i += 1
    branch = _git(repo, "symbolic-ref", "--quiet", "--short", "HEAD", check=False).stdout.strip() or None
    return names, {"head_commit": head, "branch": branch, "dirty": bool(changes), "changes": changes}


def _capture_worktree(repo: Path, skill_path: str, excludes):
    repo = repo.resolve()
    root = repo / skill_path
    if not root.is_dir():
        raise EvalKitError(f"Skill directory not found in working tree: {skill_path}")
    names, git_info = _git_visible_files(repo, skill_path)
    prefix = skill_path.rstrip("/") + "/"
    ignored = _git(repo, "ls-files", "-z", "--others", "--ignored", "--exclude-standard", "--", skill_path,
                   text=False).stdout
    ignored_skipped = sorted(n.decode()[len(prefix):] for n in ignored.split(b"\0") if n)

    def read_all():
        data, modes, stats = {}, {}, {}
        for name in names:
            check_operation()
            relative = name[len(prefix):]
            if _excluded(relative, excludes):
                continue
            p = repo / name
            try:
                info = p.lstat()
            except FileNotFoundError:
                continue  # tracked file deleted in the working tree: a deletion is effective content
            if not stat.S_ISREG(info.st_mode) or p.resolve() != p:
                raise EvalKitError(f"Unsupported Skill entry (symlink/special file): {name}")
            data[safe_relpath(relative)] = p.read_bytes()
            modes[relative] = _is_executable(info.st_mode)
            stats[relative] = (info.st_size, info.st_mtime_ns)
        return data, modes, stats

    first = read_all()
    second_names, _ = _git_visible_files(repo, skill_path)
    second = read_all()
    if second_names != names or first != second:
        raise EvalKitError("Skill source changed during capture; refusing an inconsistent snapshot")
    if not first[0]:
        raise EvalKitError(f"No Skill files at {skill_path!r} in the working tree")
    provenance = {"type": "worktree", "dirty_scope": skill_path, **git_info,
                  "ignored_files_not_captured": ignored_skipped,
                  "note": "Effective working-tree content of git-visible files; no commit, stash or checkout was needed."}
    return first[0], first[1], provenance


def _confidential_name(name: str) -> bool:
    name = name.casefold()
    return (name in {"private-evidence", ".auth", ".env", "auth.json", "credentials.json",
                     "cookies.json", "auth-state.json"}
            or name.startswith(".env.") or name.endswith(".auth-state.json")
            or (name.endswith(".json") and name.startswith(("storage-state", "storage_state", "storagestate"))))


def _directory_inventory(path: Path, excludes) -> dict[str, os.stat_result]:
    """Validate all eligible names/types before any selected contents are read."""
    if _confidential_name(path.name):
        raise EvalKitError("Directory source contains a recognized confidential artifact")
    inventory = {}

    def visit(directory):
        for p in sorted(directory.iterdir()):
            relative = p.relative_to(path).as_posix()
            if _confidential_name(p.name):
                raise EvalKitError("Directory source contains a recognized confidential artifact")
            if _excluded(relative, excludes):
                continue
            info = p.lstat()
            if stat.S_ISDIR(info.st_mode):
                visit(p)
            elif not stat.S_ISREG(info.st_mode) or p.resolve() != p:
                raise EvalKitError("Unsupported directory Skill entry (symlink/special file)")
            else:
                inventory[safe_relpath(relative)] = info

    visit(path)
    return inventory


def _validate_directory_ignores(path: Path, names) -> None:
    # This directory-only query honors global/info/nested excludes; _git intentionally does not.
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "LC_ALL": "C"}
    command = ["git", "--no-optional-locks", "-C", str(path)]
    try:
        discovery = checked_run([*command, "rev-parse", "--is-inside-work-tree"],
                                   capture_output=True, env=env)
        if discovery.returncode:
            if discovery.returncode == 128 and discovery.stderr.startswith(b"fatal: not a git repository"):
                return
            raise EvalKitError("Cannot establish directory source Git ignore boundary")
        if discovery.stdout.strip() == b"false":
            return
        if discovery.stdout.strip() != b"true":
            raise EvalKitError("Unexpected directory source Git discovery result")
        candidates = b"".join(os.fsencode(path / name) + b"\0" for name in sorted(names))
        ignored = checked_run([*command, "check-ignore", "-z", "--stdin"],
                                 input=candidates, capture_output=True, env=env)
    except OSError as exc:
        raise EvalKitError("Native Git is required for directory ignore validation") from exc
    if ignored.returncode not in (0, 1) or ignored.stderr:
        raise EvalKitError("Cannot validate directory source Git ignores")
    if ignored.stdout:
        raise EvalKitError("Directory source contains Git-ignored capture candidates")
    if ignored.returncode != 1:
        raise EvalKitError("Unexpected directory source Git ignore result")


def _capture_directory(path: Path, excludes):
    if path.is_symlink() or not path.is_dir():
        raise EvalKitError("Skill directory does not exist or is linked")
    path = path.resolve()

    def inventory():
        selected = _directory_inventory(path, excludes)
        _validate_directory_ignores(path, selected)
        return selected

    def read_all(selected):
        data, modes, stats = {}, {}, {}
        for relative, original in sorted(selected.items()):
            p = path / relative
            info = p.lstat()
            if (not stat.S_ISREG(info.st_mode) or p.resolve() != p or not os.path.samestat(original, info)
                    or (info.st_mode, info.st_size, info.st_mtime_ns)
                    != (original.st_mode, original.st_size, original.st_mtime_ns)):
                raise EvalKitError("Skill source changed during capture; refusing an inconsistent snapshot")
            data[relative] = p.read_bytes()
            modes[relative] = _is_executable(info.st_mode)
            stats[relative] = (info.st_size, info.st_mtime_ns)
        return data, modes, stats

    selected = inventory()
    first = read_all(selected)
    second_selected = inventory()
    def signatures(items):
        return {name: (info.st_dev, info.st_ino, info.st_mode, info.st_size, info.st_mtime_ns)
                for name, info in items.items()}

    if signatures(selected) != signatures(second_selected):
        raise EvalKitError("Skill source changed during capture; refusing an inconsistent snapshot")
    second = read_all(second_selected)
    if first != second:
        raise EvalKitError("Skill source changed during capture; refusing an inconsistent snapshot")
    if not first[0]:
        raise EvalKitError("Skill directory is empty")
    return first[0], first[1], {"type": "directory", "dirty": None, "note": "Complete local directory; no Git provenance."}


def _package_metadata(repo: Path | None, skill_path: str, ref: str | None) -> dict | None:
    """Plugin-level label/licence evidence (not installed, not part of content identity)."""
    plugin_rel = "/".join(skill_path.split("/")[:-2] + ["plugin.json"]) if skill_path.count("/") >= 2 else None
    if repo is None or plugin_rel is None:
        return None
    try:
        if ref is None:
            raw = (repo / plugin_rel).read_bytes()
        else:
            raw = _git(repo, "show", f"{ref}:{plugin_rel}", text=False).stdout
        meta = json.loads(raw)
        return {"path": plugin_rel, "sha256": sha256_bytes(raw), "declared_version": meta.get("version"),
                "license": meta.get("license")}
    except (OSError, ValueError, EvalKitError):
        return None


def capture(source: dict[str, Any], *, excludes: tuple[str, ...] = DEFAULT_EXCLUDES,
            component: str = "skill") -> dict[str, Any]:
    """Capture a selected Skill or production adapter using one content mechanism.

    source: {"type": "git", "repo": PATH, "ref": REV} | {"type": "worktree", "repo": PATH} |
            {"type": "directory", "path": PATH}; optional "skill_path" (repository-relative).
    """
    if component not in COMPONENTS:
        raise EvalKitError("Unsupported snapshot component")
    default_path, entrypoint = COMPONENTS[component]
    kind = source.get("type")
    skill_path = safe_relpath(source.get("skill_path", default_path)) if kind != "directory" else None
    package = None
    if kind == "git":
        repo = Path(source["repo"])
        contents, modes, prov = _capture_git(repo, str(source["ref"]), skill_path, excludes)
        package = _package_metadata(repo, skill_path, prov["commit"])
    elif kind == "worktree":
        repo = Path(source["repo"])
        contents, modes, prov = _capture_worktree(repo, skill_path, excludes)
        package = _package_metadata(repo, skill_path, None)
    elif kind == "directory":
        contents, modes, prov = _capture_directory(Path(source["path"]), excludes)
    else:
        raise EvalKitError(f"Unknown snapshot source type: {kind!r}")
    if entrypoint not in contents:
        raise EvalKitError(f"A {component} snapshot must contain its {entrypoint} entrypoint")
    files = [_file_record(p, contents[p], modes.get(p, False)) for p in sorted(contents)]
    manifest = {"schema": f"ae-eval-skill-snapshot/{SCHEMA_VERSION}", "fingerprint": content_fingerprint(files),
                "source": prov, "skill_path": skill_path, "excludes": list(excludes), "files": files,
                "file_count": len(files), "total_bytes": sum(f["size"] for f in files),
                "package_metadata": package, "captured_utc": utc_now()}
    if component != "skill":
        manifest.update(schema=f"ae-eval-recovery-adapter-snapshot/{SCHEMA_VERSION}",
                        component=component, entrypoint=entrypoint, component_path=manifest.pop("skill_path"))
    return {"manifest": manifest, "contents": contents}


# ----------------------------------------------------------------------------- store / install / verify

def freeze(source: dict[str, Any], store: Path, *, excludes: tuple[str, ...] = DEFAULT_EXCLUDES,
           component: str = "skill") -> dict[str, Any]:
    """Capture and persist an immutable copy under `store/<fingerprint>/`. Idempotent for equal content."""
    check_operation()
    captured = capture(source, excludes=excludes, component=component)
    check_operation()
    manifest, contents = captured["manifest"], captured["contents"]
    target = store / manifest["fingerprint"]
    files_dir = target / "files"
    manifest_path = target / "manifest.json"
    if manifest_path.exists():
        existing = read_json(manifest_path)
        problems = verify_tree(files_dir, existing)
        if (problems["ok"] and existing["fingerprint"] == manifest["fingerprint"]
                and existing.get("component", "skill") == component):
            # content is shared; provenance (source and package metadata) belongs to this capture
            return {**existing, "reused_existing_store_entry": True, "this_capture_source": manifest["source"],
                    "package_metadata": manifest["package_metadata"],
                    "content_first_stored_package_metadata": existing.get("package_metadata")}
        raise EvalKitError("Existing snapshot store entry is inconsistent; refusing to overwrite")
    files_dir.mkdir(parents=True, exist_ok=False)
    for relative, data in contents.items():
        check_operation()
        dest = files_dir / relative
        dest.parent.mkdir(parents=True, exist_ok=True)
        with dest.open("xb") as f:
            f.write(data)
        os.chmod(dest, 0o755 if next(x for x in manifest["files"] if x["path"] == relative)["executable"] else 0o644)
    write_json(manifest_path, manifest, exclusive=True)
    for p in files_dir.rglob("*"):  # files read-only (defense in depth, not a security boundary)
        if p.is_file():
            os.chmod(p, p.stat().st_mode & ~0o222)
    problems = verify_tree(files_dir, manifest)
    if not problems["ok"]:
        raise EvalKitError("Frozen snapshot failed self-verification")
    return manifest


def verify_tree(root: Path, manifest: dict[str, Any]) -> dict[str, Any]:
    """Check an actual copy against a frozen manifest: missing, changed, extra, links, mode."""
    expected = {f["path"]: f for f in manifest["files"]}
    component = manifest.get("component", "skill")
    entrypoint = COMPONENTS.get(component, (None, None))[1]
    fingerprint_matches = (entrypoint in expected and manifest.get("entrypoint", entrypoint) == entrypoint
                           and len(expected) == len(manifest["files"])
                           and content_fingerprint(manifest["files"]) == manifest["fingerprint"])
    missing, changed, extra, links = [], [], [], []
    seen = set()
    if root.is_symlink() or not root.is_dir():
        return {"ok": False, "missing": sorted(expected), "changed": [], "extra": [], "links": [], "checked": 0,
                "fingerprint_matches": fingerprint_matches}
    for p in sorted(root.rglob("*")):
        check_operation()
        relative = p.relative_to(root).as_posix()
        if p.is_symlink():
            links.append(relative)
        elif p.is_file():
            seen.add(relative)
            if relative not in expected:
                extra.append(relative)
            else:
                rec = expected[relative]
                if sha256_file(p) != rec["sha256"] or p.stat().st_size != rec["size"]:
                    changed.append(relative)
                elif _is_executable(p.stat().st_mode) != bool(rec["executable"]):
                    changed.append(relative + " (mode)")
    missing = sorted(set(expected) - seen)
    ok = fingerprint_matches and not (missing or changed or extra or links)
    return {"ok": ok, "missing": missing, "changed": changed, "extra": extra, "links": links, "checked": len(seen),
            "fingerprint_matches": fingerprint_matches}


def install(store_entry: Path, dest: Path) -> dict[str, Any]:
    """Copy a frozen snapshot to `dest` (a new directory) and verify the copy against its manifest."""
    check_operation()
    manifest = read_json(store_entry / "manifest.json")
    if verify_tree(store_entry / "files", manifest)["ok"] is not True:
        raise EvalKitError("Frozen snapshot store entry no longer matches its manifest")
    if dest.exists():
        raise EvalKitError("Install destination already exists")
    for rec in manifest["files"]:
        check_operation()
        target = dest / rec["path"]
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(store_entry / "files" / rec["path"], target)
        os.chmod(target, 0o755 if rec["executable"] else 0o644)
    result = verify_tree(dest, manifest)
    if not result["ok"]:
        raise EvalKitError("Installed Skill copy does not match the frozen manifest")
    return manifest


def skill_install_dir(harness: str) -> str:
    try:
        return f"{HARNESS_SKILL_DIRS[harness]}/{SKILL_NAME}"
    except KeyError:
        raise EvalKitError(f"Unsupported harness for Skill discovery: {harness!r}") from None


# ----------------------------------------------------------------------------- comparison

def compare(a: dict[str, Any], b: dict[str, Any]) -> dict[str, Any]:
    """Content-level comparison of two manifests (added/removed/changed), with provenance kept apart."""
    fa = {f["path"]: f for f in a["files"]}
    fb = {f["path"]: f for f in b["files"]}
    added = sorted(set(fb) - set(fa))
    removed = sorted(set(fa) - set(fb))
    changed = sorted(p for p in set(fa) & set(fb) if fa[p]["sha256"] != fb[p]["sha256"])
    mode_only = sorted(p for p in set(fa) & set(fb) if fa[p]["sha256"] == fb[p]["sha256"] and fa[p]["executable"] != fb[p]["executable"])
    def prov(m):
        s = m.get("this_capture_source") or m["source"]  # a reused store entry keeps this capture's own provenance
        return {"type": s.get("type"), "commit": s.get("commit") or s.get("head_commit"), "dirty": s.get("dirty"),
                "declared_version": (m.get("package_metadata") or {}).get("declared_version")}
    return {"identical_content": a["fingerprint"] == b["fingerprint"],
            "baseline_fingerprint": a["fingerprint"], "candidate_fingerprint": b["fingerprint"],
            "added": [{"path": p, "bytes": fb[p]["size"]} for p in added],
            "removed": [{"path": p, "bytes": fa[p]["size"]} for p in removed],
            "changed": [{"path": p, "bytes_before": fa[p]["size"], "bytes_after": fb[p]["size"]} for p in changed],
            "mode_changed": mode_only,
            "unchanged": len(set(fa) & set(fb)) - len(changed) - len(mode_only),
            "provenance": {"baseline": prov(a), "candidate": prov(b)},
            "note": "Content identity is the file-level fingerprint; version labels and Git SHAs are provenance only."}
