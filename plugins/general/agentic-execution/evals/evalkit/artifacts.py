"""Artifact growth and conservative direct-read exposure (KR04, "Context and artifacts").

Definitions follow the independent trace research. Reads are a **conservative static subset**: only
direct reader commands (`cat`, `sed`, `head`, `tail`, `rg`, `wc`, `stat`, `ls`) with literal path
arguments are counted. `git show`, Python reads, globs and dynamic paths are *unobserved*, not absent.
A repeated path is **not** automatically redundant: it counts as an unchanged repeat only when the
version identity is established (immutable pinned Skill file, or full exposed content equal to the final
file). Mechanical counts are not semantic assessments of waste or necessity.
"""
from __future__ import annotations

import json
import os
import re
import shlex
import subprocess
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from .util import EvalKitError, is_regular_unlinked, read_jsonl, sha256_bytes, source_path

CMD = re.compile(r'\bcmd\s*:\s*("(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|`[^`]*`)')
READERS = {"cat": "complete-attempt", "sed": "partial-attempt", "head": "partial-attempt", "tail": "partial-attempt",
           "rg": "search", "wc": "metadata", "stat": "metadata", "ls": "metadata"}
SKILL_PREFIXES = (".agents/skills/agentic-execution/", ".claude/skills/agentic-execution/")
LIMITATION = ("Conservative static direct-reader subset; excludes git show, Python reads, glob/dynamic paths; "
              "repeated paths without identified version are not unchanged-read evidence.")


def _git(workspace: Path, *args: str) -> str:
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(LC_ALL="C", GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_SYSTEM=os.devnull, GIT_NO_LAZY_FETCH="1", GIT_OPTIONAL_LOCKS="0")
    return subprocess.run(["git", f"--git-dir={workspace / '.git'}", *args], capture_output=True, text=True,
                          check=True, env=env).stdout


def artifact_growth(workspace: Path, *, roots: tuple[str, ...] = ("task",), solution: str = "solution") -> list[dict[str, Any]]:
    """Per-commit tree sizes (all commits, retained ordinals) of Task records and deliverables.

    An agent-writable repository that Git cannot read as expected (no commits, unreadable configuration,
    unexpected tree entries) is reported as an ``EvalKitError``, never as a crash."""
    try:
        return _artifact_growth(workspace, roots=roots, solution=solution)
    except (subprocess.CalledProcessError, ValueError, IndexError) as exc:
        raise EvalKitError(f"artifact growth unavailable: {type(exc).__name__}") from exc


def _artifact_growth(workspace: Path, *, roots: tuple[str, ...], solution: str) -> list[dict[str, Any]]:
    workspace = Path(workspace).absolute()
    git_dir = source_path(workspace, ".git", directory=True)
    if git_dir is None or any(p.is_symlink() for p in git_dir.rglob("*")):
        raise EvalKitError("artifact growth needs an unlinked workspace Git directory")
    if any((git_dir / p).exists() for p in ("commondir", "objects/info/alternates", "objects/info/http-alternates")):
        raise EvalKitError("artifact growth does not follow external Git object stores")
    config = source_path(git_dir, "config")
    if config is not None and re.search(r"^\s*\[\s*include(?:if\b|\s*\])", config.read_text(encoding="utf-8"), re.I | re.M):
        raise EvalKitError("artifact growth does not follow Git configuration includes")
    commits = _git(workspace, "rev-list", "--reverse", "HEAD").split()
    out = []
    for ordinal, commit in enumerate(commits, 1):
        listing = _git(workspace, "ls-tree", "-r", "-l", commit, "--", *roots, solution).splitlines()
        cats: dict[str, dict[str, int]] = defaultdict(lambda: {"files": 0, "bytes": 0})
        for line in listing:
            left, path = line.split("\t", 1)
            size = int(left.split()[3])
            cat = ("reviews" if "/04-reviews/" in path else "ledger" if path.endswith("task-ledger.md")
                   else "solution" if path.startswith(solution + "/") else "other-task")
            cats[cat]["files"] += 1
            cats[cat]["bytes"] += size
        out.append({"retained_commit_ordinal": ordinal, "commit": commit, "categories": dict(cats),
                    "total_bytes": sum(c["bytes"] for c in cats.values())})
    return out


def _texts(value: Any) -> str:
    if isinstance(value, str):
        try:
            return _texts(json.loads(value))
        except (ValueError, TypeError):
            return value
    if isinstance(value, list):
        return "\n".join(_texts(x) for x in value)
    if isinstance(value, dict):
        return "\n".join(_texts(value[k]) for k in ("text", "output", "value", "content") if k in value)
    return ""


def _commands(arg: Any) -> list[str]:
    if not isinstance(arg, str):
        return []
    found = []
    for m in CMD.finditer(arg):
        x = m.group(1)
        if x.startswith('"'):
            try:
                found.append(json.loads(x))
            except ValueError:
                pass
        elif x.startswith("'"):
            found.append(x[1:-1].replace("\\'", "'"))
        else:
            found.append(x[1:-1])
    return found


def direct_reads(session: Path, workspace: Path, *, context: str, role: str) -> list[dict[str, Any]]:
    """Streaming extraction of conservative direct reads for one native context."""
    pending: dict[str, tuple[str, list[str], int]] = {}
    reads: list[dict[str, Any]] = []
    if not is_regular_unlinked(session):
        raise EvalKitError("direct-read trace must be a regular, unlinked file")
    for row in read_jsonl(session):
        if row.error:
            continue
        e = row.obj
        p = e.get("payload") if isinstance(e.get("payload"), dict) else {}
        kind, sub = e.get("type"), p.get("type")
        if kind == "response_item" and sub in ("function_call", "custom_tool_call") and p.get("name") == "exec":
            cmds = _commands(p.get("arguments", p.get("input", "")))
            if cmds:
                pending[p.get("call_id")] = (e.get("timestamp"), cmds, row.line)
        elif kind == "response_item" and sub in ("function_call_output", "custom_tool_call_output"):
            hit = pending.pop(p.get("call_id"), None)
            if not hit:
                continue
            ts, cmds, line = hit
            exposure = _texts(p.get("output"))
            for cmd in cmds:
                before = cmd.split("<<")[0]  # heredoc bodies are not command segments
                for segment in re.split(r"&&|\|\||[;\n|]", before):
                    try:
                        tok = shlex.split(segment)
                    except ValueError:
                        continue
                    if not tok or tok[0] not in READERS:
                        continue
                    for arg in tok[1:]:
                        if arg.startswith("-") or not any(x in arg for x in (".md", ".json", ".py")):
                            continue
                        path = arg
                        if Path(path).is_absolute():
                            if "/workspace/" not in path:
                                continue
                            path = path.split("/workspace/", 1)[1]
                        if "$" in path or "*" in path:
                            continue
                        try:
                            target = source_path(workspace, Path(path).as_posix())
                        except EvalKitError:
                            continue
                        if target is None:
                            continue
                        data = target.read_bytes()
                        full = data.decode(errors="replace").strip() in exposure
                        version, basis = None, "unknown-live-version"
                        if path.startswith(SKILL_PREFIXES):
                            version, basis = sha256_bytes(data), "pinned-Skill-path-final-content"
                        elif full:
                            version, basis = sha256_bytes(data), "full-final-content-present-in-tool-result"
                        reads.append({"context": context, "role": role, "timestamp": ts, "path": path, "reader": tok[0],
                                      "read_kind": READERS[tok[0]],
                                      "content_exposure": "complete-final-file-confirmed" if full else "partial-or-unestablished",
                                      "version_sha256": version, "version_basis": basis,
                                      "final_file_bytes_reference_only": len(data), "line": line})
    return reads


def read_summary(reads: list[dict[str, Any]]) -> dict[str, Any]:
    known = [r for r in reads if r["version_sha256"]]
    full = [r for r in reads if r["content_exposure"] == "complete-final-file-confirmed"]
    key = lambda r: (r["context"], r["path"], r["version_sha256"])
    return {"observable_direct_path_reads": len(reads), "by_kind": dict(Counter(r["read_kind"] for r in reads)),
            "unique_paths": len({r["path"] for r in reads}), "version_identified_occurrences": len(known),
            "actor_path_version_repeats": len(known) - len({key(r) for r in known}),
            "complete_confirmed_exposures": len(full),
            "complete_confirmed_bytes_with_repeats": sum(r["final_file_bytes_reference_only"] for r in full),
            "limitation": LIMITATION}
