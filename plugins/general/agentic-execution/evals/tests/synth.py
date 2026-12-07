"""Synthetic native-session and protocol builders for offline tests (no real traces, no real clients)."""
from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

U = lambda **k: {"input_tokens": 100, "cached_input_tokens": 60, "cache_write_input_tokens": 0, "output_tokens": 10,
                 "reasoning_output_tokens": 4, "total_tokens": 110, **k}


def ts(n: float) -> str:
    s = int(n)
    return f"2030-01-01T00:{s // 60:02d}:{s % 60:02d}.{int(round((n - s) * 1000)):03d}Z"


class Session:
    """Builds one native session JSONL; every call appends one line at a given synthetic time."""

    def __init__(self, path: Path, context_id: str, *, parent: str | None = None, agent_path: str | None = None) -> None:
        self.path, self.t = Path(path), 0.0
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.lines: list[str] = []
        self.cum = U(input_tokens=0, cached_input_tokens=0, output_tokens=0, reasoning_output_tokens=0, total_tokens=0)
        payload = {"id": context_id, "cli_version": "9.9.9", "timestamp": ts(0)}
        if parent:
            payload["source"] = {"subagent": {"thread_spawn": {"parent_thread_id": parent, "agent_path": agent_path}}}
            payload["agent_path"] = agent_path
        self.add("session_meta", payload, 0)

    def add(self, kind: str, payload: dict, t: float, **extra) -> None:
        self.t = t
        self.lines.append(json.dumps({"timestamp": ts(t), "type": kind, "payload": payload, **extra}))

    def event(self, sub: str, t: float, **p) -> None:
        self.add("event_msg", {"type": sub, **p}, t)

    def turn_start(self, turn: str, t: float, model="model-a", effort="high") -> None:
        self.add("turn_context", {"turn_id": turn, "model": model, "effort": effort}, t)
        self.event("task_started", t, turn_id=turn)

    def turn_end(self, turn: str, t: float, *, final: str | None = "done", error=None) -> None:
        p = {"turn_id": turn, "duration_ms": 1000, "last_agent_message": final}
        if error:
            p["error"] = error
        self.event("task_complete", t, **p)

    def response(self, rid: str, turn: str, t: float, usage=None, cumulative=True) -> None:
        u = usage or U()
        self.add("token_usage_record", {"response_id": rid, "turn_id": turn, "usage": u}, t)
        if cumulative:
            for k in ("input_tokens", "cached_input_tokens", "output_tokens", "reasoning_output_tokens", "total_tokens"):
                self.cum[k] += u[k]
            self.event("token_count", t, info={"total_token_usage": dict(self.cum), "last_usage_includes_reasoning": True})

    def call(self, name: str, call_id: str, t: float, args: dict | None = None, out: dict | str | None = None, t_out: float | None = None) -> None:
        self.add("response_item", {"type": "function_call", "name": name, "call_id": call_id, "arguments": json.dumps(args or {})}, t)
        if out is not None or t_out is not None:
            self.add("response_item", {"type": "function_call_output", "call_id": call_id,
                                       "output": json.dumps(out) if not isinstance(out, str) else out}, t_out if t_out is not None else t)

    def compaction(self, t: float, response_id: str | None = None) -> None:
        self.add("compacted", {"compaction_response_id": response_id, "window_number": 1}, t)

    def raw(self, line: str) -> None:
        self.lines.append(line)

    def save(self, *, newline_tail: bool = True) -> Path:
        self.path.write_text("\n".join(self.lines) + ("\n" if newline_tail else ""), encoding="utf-8")
        return self.path


def trial_dir(root: Path) -> Path:
    (root / "client-home" / "sessions").mkdir(parents=True, exist_ok=True)
    return root


def write_protocol(trial: Path, outputs: list[dict], inputs: list[dict] | None = None) -> None:
    with (trial / "protocol-output.jsonl").open("w") as f:
        for i, ev in enumerate(outputs):
            f.write(json.dumps({"observed_monotonic": 100.0 + i, "event": ev}) + "\n")
    if inputs is not None:
        with (trial / "protocol-input.jsonl").open("w") as f:
            for i, rq in enumerate(inputs):
                f.write(json.dumps({"observed_monotonic": 100.0 + i, "request": rq}) + "\n")


def turn_completed(thread: str, turn: str, status="completed") -> dict:
    return {"method": "turn/completed", "params": {"threadId": thread, "turn": {"id": turn, "status": status}}}


def git(repo: Path, *args: str) -> str:
    env = {**os.environ, "GIT_AUTHOR_NAME": "T", "GIT_AUTHOR_EMAIL": "t@example.invalid", "GIT_COMMITTER_NAME": "T",
           "GIT_COMMITTER_EMAIL": "t@example.invalid", "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull}
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=True, env=env).stdout


def make_skill_repo(root: Path) -> Path:
    """A synthetic repo with a tiny Skill at the default path; one commit on branch main."""
    from evalkit import snapshot
    repo = root / "repo"
    skill = repo / snapshot.DEFAULT_SKILL_PATH
    (skill / "references").mkdir(parents=True)
    (skill / "SKILL.md").write_text("# Skill\nversion one\n")
    (skill / "references" / "a.md").write_text("reference a\n")
    subprocess.run(["git", "init", "-q", "-b", "main", str(repo)], check=True, env={**os.environ, "GIT_CONFIG_GLOBAL": os.devnull})
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "init")
    return repo
