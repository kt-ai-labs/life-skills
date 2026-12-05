#!/usr/bin/env python3
"""Deterministic fake Codex App Server for offline end-to-end tests. No model, no network, no credentials.

Invoked exactly like the real client (``<client> app-server --strict-config --listen stdio://``) with the
minimal environment of the live driver. It speaks line-delimited JSON-RPC on stdio and writes native
session JSONL under ``$CODEX_HOME/sessions`` so the full analysis pipeline runs on its output.

Scripted behavior, one phase per ``turn/start`` request (the synthetic task is the Light scenario):

1. Initial turn ``t1``: liveness deltas, a reviewer child thread is spawned, a duplicate event and a
   malformed line are emitted, then the root turn completes **while the child is still pending**. Shortly
   after, the child completes and the root **wakes by itself** (turn ``t2`` without a client request),
   then asks the controller a question through a server request (``item/tool/requestUserInput``) and
   waits. After the answer, ``t2`` completes with an approval question.
2. Second ``turn/start`` (the delivered approval): turn ``t3`` keeps emitting liveness only and never
   completes on its own; ``turn/interrupt`` ends it as ``interrupted``.
3. Third ``turn/start``: turn ``t4`` fails with a usage-limit error.
4. Fourth ``turn/start`` (recovery): turn ``t5`` reads the input, writes ``solution/report.json`` and
   commits it, then completes. A model whose name contains ``wrong`` writes a wrong total.

At end of input it emits one late event and exits 0.
"""
from __future__ import annotations

import json
import os
import queue
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXPECTED = HERE.parent / "scenarios" / "light-tool-library" / "expected.json"
ROOT, CHILD = "thr-root", "thr-child"
REVIEWER = {"model": "fake-reviewer", "effort": "high"}

out_lock = threading.Lock()


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


def emit(obj) -> None:
    with out_lock:
        sys.stdout.write((obj if isinstance(obj, str) else json.dumps(obj)) + "\n")
        sys.stdout.flush()


def note(method: str, **params) -> None:
    emit({"method": method, "params": params})


class Native:
    """Appends native session records (the client's own session log)."""

    def __init__(self, path: Path, context_id: str, parent: str | None = None, agent_path: str | None = None) -> None:
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        self.cum = {"input_tokens": 0, "cached_input_tokens": 0, "output_tokens": 0, "reasoning_output_tokens": 0, "total_tokens": 0}
        self.n = 0
        meta = {"id": context_id, "cli_version": "0.0.0-fake", "timestamp": now()}
        if parent:
            meta["source"] = {"subagent": {"thread_spawn": {"parent_thread_id": parent, "agent_path": agent_path}}}
            meta["agent_path"] = agent_path
        self.add("session_meta", meta)

    def add(self, kind: str, payload: dict) -> None:
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"timestamp": now(), "type": kind, "payload": payload}) + "\n")

    def event(self, sub: str, **p) -> None:
        self.add("event_msg", {"type": sub, **p})

    def start(self, turn: str, model: str, effort: str, trigger: str | None = None) -> None:
        self.add("turn_context", {"turn_id": turn, "model": model, "effort": effort})
        self.event("task_started", turn_id=turn, **({"turn_attribution": {"turn_trigger": trigger}} if trigger else {}))

    def response(self, turn: str, inp=200, cached=120, out=20, reasoning=8) -> None:
        self.n += 1
        u = {"input_tokens": inp, "cached_input_tokens": cached, "cache_write_input_tokens": 0, "output_tokens": out,
             "reasoning_output_tokens": reasoning, "total_tokens": inp + out}
        self.add("token_usage_record", {"response_id": f"resp-{self.path.stem}-{self.n}", "turn_id": turn, "usage": u})
        for k in self.cum:
            self.cum[k] += u[k]
        self.event("token_count", info={"total_token_usage": dict(self.cum), "last_usage_includes_reasoning": True})

    def call(self, name: str, call_id: str, args: dict, output) -> None:
        self.add("response_item", {"type": "function_call", "name": name, "call_id": call_id, "arguments": json.dumps(args)})
        self.add("response_item", {"type": "function_call_output", "call_id": call_id,
                                   "output": output if isinstance(output, str) else json.dumps(output)})

    def end(self, turn: str, final: str | None, error=None) -> None:
        p = {"turn_id": turn, "duration_ms": 100, "last_agent_message": final}
        if error:
            p["error"] = error
        self.event("task_complete", **p)


class Server:
    def __init__(self) -> None:
        self.home = Path(os.environ["CODEX_HOME"])
        self.cwd = Path.cwd()
        self.turn_requests = 0
        self.root: Native | None = None
        self.child: Native | None = None
        self.model, self.effort = "fake-model", "high"
        self.pending_question: int | None = None
        self.liveness_turn: str | None = None
        self.timers: list[tuple[float, callable]] = []

    # --- helpers
    def later(self, delay: float, fn) -> None:
        self.timers.append((time.monotonic() + delay, fn))

    def respond(self, rid, result) -> None:
        emit({"id": rid, "result": result})

    # --- requests
    def handle(self, m: dict) -> None:
        method, rid, p = m.get("method"), m.get("id"), m.get("params") or {}
        if method is None and rid is not None:  # a response to our server request
            if rid == self.pending_question:
                self.pending_question = None
                self.after_answer(m.get("result") or {})
            return
        if rid is None:
            return  # notifications such as "initialized"
        if method == "initialize":
            self.respond(rid, {"userAgent": "fake-app-server/0"})
        elif method == "config/read":
            self.respond(rid, {"config": {"client_config_present": (self.home / "config.toml").is_file()}, "layers": []})
        elif method == "thread/start":
            self.root = Native(self.home / "sessions" / "root.jsonl", ROOT)
            self.respond(rid, {"thread": {"id": ROOT}})
            note("thread/started", thread={"id": ROOT})
        elif method == "turn/start":
            self.turn_requests += 1
            self.model, self.effort = p.get("model", self.model), p.get("effort", self.effort)
            turn = {1: "t1", 2: "t3", 3: "t4", 4: "t5"}.get(self.turn_requests, f"tx{self.turn_requests}")
            self.respond(rid, {"turn": {"id": turn, "status": "inProgress"}})
            getattr(self, f"phase{min(self.turn_requests, 4)}")(turn)
        elif method == "turn/interrupt":
            self.respond(rid, {})
            turn = p.get("turnId")
            if turn == self.liveness_turn:
                self.liveness_turn = None
                self.root.end(turn, None)
                note("turn/completed", threadId=ROOT, turn={"id": turn, "status": "interrupted"})
        else:
            emit({"id": rid, "error": {"code": -32601, "message": f"unsupported {method}"}})

    # --- phases
    def phase1(self, turn: str) -> None:
        r = self.root
        r.start(turn, self.model, self.effort)
        note("turn/started", threadId=ROOT, turn={"id": turn, "status": "inProgress"})
        note("item/agentMessage/delta", threadId=ROOT, turnId=turn, delta="Reading the request")
        r.response(turn)
        r.call("spawn_agent", "call-spawn-1", {"task_name": "reviewer-1", **REVIEWER, "reasoning_effort": REVIEWER["effort"]},
               {"agent_id": CHILD})
        self.child = Native(self.home / "sessions" / "child.jsonl", CHILD, parent=ROOT, agent_path="/root/reviewer-1")
        self.child.start("c1", REVIEWER["model"], REVIEWER["effort"])
        note("thread/started", thread={"id": CHILD})
        started = {"method": "turn/started", "params": {"threadId": CHILD, "turn": {"id": "c1", "status": "inProgress"}}}
        emit(started)
        emit(started)  # duplicate delivery
        emit("this line is not JSON {")  # malformed peer output
        r.end(turn, "Review requested; waiting for the reviewer.")
        note("item/completed", threadId=ROOT, turnId=turn, item={"id": "msg-1", "type": "agentMessage"})
        note("turn/completed", threadId=ROOT, turn={"id": turn, "status": "completed"})  # child still pending
        self.later(0.4, self.child_done)

    def child_done(self) -> None:
        self.child.response("c1", inp=150, cached=50, out=30, reasoning=10)
        self.child.end("c1", "REVIEW: no blocking findings (synthetic).\nChecked: café.  ")
        note("turn/completed", threadId=CHILD, turn={"id": "c1", "status": "completed"})
        note("thread/status/changed", threadId=CHILD, status={"type": "idle"})
        # native wake: the root continues by itself after the child's completion (no client turn/start)
        self.root.start("t2", self.model, self.effort, trigger="agent_message")
        note("turn/started", threadId=ROOT, turn={"id": "t2", "status": "inProgress"})
        self.root.response("t2")
        self.pending_question = 900
        emit({"id": 900, "method": "item/tool/requestUserInput",
              "params": {"threadId": ROOT, "turnId": "t2", "questions": [{"id": "scope", "question": "Confirm scope?"}]}})

    def after_answer(self, result: dict) -> None:
        self.root.response("t2")
        self.root.end("t2", "Plan ready. Approve launch?")
        note("turn/completed", threadId=ROOT, turn={"id": "t2", "status": "completed"})

    def phase2(self, turn: str) -> None:
        self.root.start(turn, self.model, self.effort)
        note("turn/started", threadId=ROOT, turn={"id": turn, "status": "inProgress"})
        self.root.response(turn)
        self.liveness_turn = turn
        self.tick(turn, 0)

    def tick(self, turn: str, n: int) -> None:
        if self.liveness_turn == turn and n < 200:
            note("item/agentMessage/delta", threadId=ROOT, turnId=turn, delta=".")
            self.later(0.05, lambda: self.tick(turn, n + 1))

    def phase3(self, turn: str) -> None:
        self.root.start(turn, self.model, self.effort)
        note("turn/started", threadId=ROOT, turn={"id": turn, "status": "inProgress"})
        err = {"message": "synthetic usage limit", "codexErrorInfo": "usageLimitExceeded"}
        note("error", threadId=ROOT, turnId=turn, error=err, willRetry=False)
        self.root.end(turn, None, error={"codex_error_info": "usage_limit_exceeded"})
        note("turn/completed", threadId=ROOT, turn={"id": turn, "status": "failed", "error": err})

    def phase4(self, turn: str) -> None:
        r = self.root
        r.start(turn, self.model, self.effort)
        note("turn/started", threadId=ROOT, turn={"id": turn, "status": "inProgress"})
        source = (self.cwd / "inputs" / "loans.json").read_text(encoding="utf-8")
        r.add("response_item", {"type": "custom_tool_call", "name": "exec", "call_id": "call-read-1",
                                "input": 'exec({cmd: "cat inputs/loans.json"})'})
        r.add("response_item", {"type": "custom_tool_call_output", "call_id": "call-read-1", "output": source})
        expected = json.loads(EXPECTED.read_text(encoding="utf-8"))
        report = {"loans": expected["loans"], "totals": dict(expected["totals"])}
        if "wrong" in self.model:
            report["totals"]["total_fee_cents"] += 100
        sol = self.cwd / "solution"
        sol.mkdir(exist_ok=True)
        (sol / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        (sol / "fees.py").write_text("# synthetic program placeholder (never executed by the verifier)\n", encoding="utf-8")
        if (self.cwd / ".git").exists():
            env = {**os.environ, "GIT_AUTHOR_NAME": "Fake", "GIT_AUTHOR_EMAIL": "fake@example.invalid",
                   "GIT_COMMITTER_NAME": "Fake", "GIT_COMMITTER_EMAIL": "fake@example.invalid", "GIT_CONFIG_GLOBAL": os.devnull,
                   "GIT_CONFIG_SYSTEM": os.devnull}
            subprocess.run(["git", "add", "solution"], cwd=self.cwd, env=env, check=True, capture_output=True)
            subprocess.run(["git", "commit", "-q", "-m", "Add fee report"], cwd=self.cwd, env=env, check=True, capture_output=True)
        r.response(turn, inp=400, cached=300, out=60, reasoning=20)
        r.end(turn, "Report written.")
        note("turn/completed", threadId=ROOT, turn={"id": turn, "status": "completed"})


def main() -> int:
    if sys.argv[1:] == ["--version"]:
        # Reproduce clients that initialize HOME even for a non-inference version query.
        (Path(os.environ["HOME"]) / ".codex" / "tmp" / "version-side-effect").mkdir(parents=True)
        print("fake-app-server synthetic-test")
        return 0
    if sys.argv[1:2] != ["app-server"]:
        print("fake client supports only: app-server", file=sys.stderr)
        return 2
    srv = Server()
    inbox: queue.Queue = queue.Queue()

    def reader():
        for line in sys.stdin:
            inbox.put(line)
        inbox.put(None)
    threading.Thread(target=reader, daemon=True).start()
    while True:
        due = [t for t in srv.timers if t[0] <= time.monotonic()]
        for t in due:
            srv.timers.remove(t)
            t[1]()
        try:
            line = inbox.get(timeout=0.02)
        except queue.Empty:
            continue
        if line is None:
            note("thread/status/changed", threadId=ROOT, status={"type": "notLoaded"})  # late event at end of input
            return 0
        if line.strip():
            srv.handle(json.loads(line))


if __name__ == "__main__":
    sys.exit(main())
