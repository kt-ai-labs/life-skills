"""Bounded native verification on new synthetic Tasks, not historical replay."""

import argparse
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import pty
import queue
import re
import select
import shlex
import shutil
import signal
import struct
import subprocess
import sys
import termios
import threading
import time
import uuid
import fcntl

import b02_fixture as fixture

HERE = Path(__file__).resolve().parent
PRIVATE = fixture.TASK / "private-evidence/execution-workspaces/B02"
MODEL = "gpt-6.1-sol"
EFFORT = "high"
AUTO_LIMIT = 128000
TURN_SECONDS = 300
SESSION_SECONDS = 1500


def now():
    return datetime.now(timezone.utc).isoformat()


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def load_adapter():
    spec = importlib.util.spec_from_file_location("b02_production_adapter", fixture.ADAPTER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def sha(data):
    return hashlib.sha256(data).hexdigest()


def source_identity():
    return {str(path.relative_to(fixture.REPO)): sha(path.read_bytes())
            for directory in (fixture.SKILL, fixture.ADAPTER.parent, HERE)
            for path in sorted(directory.rglob("*"))
            if path.is_file() and "__pycache__" not in path.parts}


def toml(value):
    if isinstance(value, dict):
        return "{" + ",".join(f"{json.dumps(k)}={toml(v)}" for k, v in value.items()) + "}"
    if isinstance(value, list):
        return "[" + ",".join(toml(v) for v in value) + "]"
    if isinstance(value, bool):
        return "true" if value else "false"
    return json.dumps(value)


def hook_configuration(run, enabled):
    command = shlex.join([sys.executable, "-B", str(Path(__file__).resolve()), "observe",
                          "--run", str(run), "--arm", "enabled" if enabled else "disabled"])
    return {name: [{**({"matcher": "^compact$"} if name == "SessionStart" else {}),
                   "hooks": [{"type": "command", "command": command, "timeout": 10,
                              **({"additionalContextLimit": 131072} if name == "SessionStart" else {})}]}]
            for name in ("SessionStart", "PreCompact", "PostCompact", "SubagentStart", "Stop")}


def observe(run, enabled):
    event = json.load(sys.stdin)
    record = {key: event[key] for key in ("session_id", "agent_id", "agent_type", "cwd",
              "hook_event_name", "source", "trigger", "turn_id", "model") if key in event}
    record["observed_at"] = now()
    response = None
    try:
        cwd = Path(event["cwd"]).resolve()
        if not cwd.is_relative_to(run / "project"):
            raise ValueError("Hook cwd outside designated new synthetic project")
        if event.get("hook_event_name") == "SessionStart" and event.get("source") == "compact":
            adapter = load_adapter()
            if enabled:
                response = adapter.restore(event)
            record["response"] = response
            # Only the designated new run's own path is retained for TUI delivery checks.
            record["native_transcript_path"] = event.get("transcript_path")
        elif event.get("hook_event_name") == "Stop":
            record["native_transcript_path"] = event.get("transcript_path")
    except (OSError, ValueError, KeyError, TypeError) as error:
        record["error"] = type(error).__name__ + ": " + str(error)
    save(run / "hooks" / (uuid.uuid4().hex + ".json"), record)
    if record.get("error"):
        raise SystemExit(1)
    if response is not None:
        print(json.dumps(response))


class Client:
    def __init__(self, run, hooks, states=None):
        self.run = run
        self.queue = queue.Queue()
        self.events = []
        self.counter = 0
        self.deadline = time.monotonic() + SESSION_SECONDS
        self.log = (run / ("protocol-" + uuid.uuid4().hex[:6] + ".jsonl")).open("w", encoding="utf-8")
        self.stderr = (run / ("server-stderr-" + uuid.uuid4().hex[:6] + ".txt")).open("w", encoding="utf-8")
        self.command = ["codex", "-c", "hooks=" + toml(hooks),
                        "-c", "features.memories=false", "-c", "mcp_servers={}"]
        if states is not None:
            self.command += ["-c", "hooks.state=" + toml(states)]
        self.command += ["app-server", "--stdio"]
        save(run / ("server-intent-" + uuid.uuid4().hex[:6] + ".json"),
             {"command": self.command, "cwd": str(run / "project/nested/deep"), "time": now()})
        self.process = subprocess.Popen(self.command, cwd=run / "project/nested/deep", text=True,
                                        stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                        stderr=self.stderr, bufsize=1)
        self.reader = threading.Thread(target=self.read, daemon=True)
        self.reader.start()
        try:
            self.request("initialize", {"clientInfo": {"name": "ae_b02_native_verification", "version": "0.1"},
                                      "capabilities": {"experimentalApi": True}})
            self.send({"method": "initialized", "params": {}})
        except Exception:
            self.close()
            raise

    def read(self):
        for line in self.process.stdout:
            try:
                self.queue.put(json.loads(line))
            except ValueError:
                self.queue.put({"unparsed_stdout": line})
        self.queue.put({"eof": True})

    def log_message(self, direction, message):
        self.log.write(json.dumps({"direction": direction, "time": now(), "message": message}) + "\n")
        self.log.flush()

    def send(self, message):
        self.log_message("sent", message)
        self.process.stdin.write(json.dumps(message) + "\n")
        self.process.stdin.flush()

    def receive(self, timeout):
        message = self.queue.get(timeout=min(timeout, max(.1, self.deadline - time.monotonic())))
        if "eof" in message:
            raise RuntimeError(f"Codex exited {self.process.poll()}; inspect retained stderr")
        # Discovery may expose unrelated declarations. Retain only this harness's metadata.
        logged = message
        if message.get("id") in getattr(self, "hook_requests", set()) and "result" in message:
            logged = {**message, "result": {"data": [{"hooks": self.own_hooks(message["result"])}]}}
        self.log_message("received", logged)
        if "method" in message and "id" in message:
            self.send({"id": message["id"], "error": {"code": -32603,
                       "message": "Verification grants no unexpected request or approval"}})
        self.events.append(logged)
        return message

    def request(self, method, params, timeout=120):
        self.counter += 1
        identity = self.counter
        if method == "hooks/list":
            self.hook_requests = getattr(self, "hook_requests", set()) | {identity}
        self.send({"id": identity, "method": method, "params": params})
        deadline = min(self.deadline, time.monotonic() + timeout)
        while time.monotonic() < deadline:
            message = self.receive(max(.1, deadline - time.monotonic()))
            if message.get("id") == identity and "method" not in message:
                if "error" in message:
                    raise RuntimeError(f"{method}: {message['error']}")
                return message.get("result")
        raise TimeoutError(method)

    @staticmethod
    def own_hooks(result):
        return [hook for entry in result["data"] for hook in entry["hooks"]
                if str(Path(__file__).resolve()) in hook.get("command", "")]

    def states(self):
        listed = self.request("hooks/list", {"cwds": [str(self.run / "project/nested/deep")]})
        own = self.own_hooks(listed)
        if len(own) != 5:
            raise RuntimeError(f"Expected exactly five inspected hooks; observed {len(own)}")
        save(self.run / "inspected-hooks.json", own)
        keys = {h["key"] for h in own}
        return {h["key"]: ({"enabled": True, "trusted_hash": h["currentHash"]} if h["key"] in keys
                else {"enabled": False}) for entry in listed["data"] for h in entry["hooks"]}

    def start(self, states, granted=True, automatic=False):
        config = {"hooks.state": states, "features.memories": False,
                  "model_reasoning_effort": EFFORT}
        if granted:
            config["sandbox_workspace_write.writable_roots"] = [str(self.run / "project")]
        if automatic:
            config["model_auto_compact_token_limit"] = AUTO_LIMIT
        result = self.request("thread/start", {
            "cwd": str(self.run / "project/nested/deep"), "ephemeral": True,
            "sandbox": "workspace-write", "approvalPolicy": "never", "model": MODEL,
            "config": config, "developerInstructions":
            f"{fixture.LABEL} You are Root Executor only for the new synthetic Task named by "
            "the user. Follow its selected Skill and current owners. No real repository Task, "
            "source or configuration edits, commits/pushes, installs, external actions or "
            "historical evidence reads. Only this fixture project is writable. Unexpected "
            "requests are not approved. Retain actual Human authority and existing recovery."})
        thread = result["thread"]["id"]
        own = self.own_hooks(self.request("hooks/list", {"threadId": thread}))
        save(self.run / "thread-start.json", result)
        save(self.run / "trusted-hooks.json", own)
        if len(own) != 5 or any(h["trustStatus"] != "trusted" for h in own):
            raise RuntimeError("Exact native thread hook trust not established")
        if result.get("model") != MODEL:
            raise RuntimeError("Native model differs from explicit selected profile")
        return thread

    def turn(self, thread, prompt):
        self.request("turn/start", {"threadId": thread, "effort": EFFORT,
                                   "input": [{"type": "text", "text": prompt}]})
        deadline = min(self.deadline, time.monotonic() + TURN_SECONDS)
        messages = []
        while time.monotonic() < deadline:
            event = self.receive(max(.1, deadline - time.monotonic()))
            params = event.get("params", {})
            if params.get("threadId") != thread:
                continue
            if event.get("method") == "item/completed" and params.get("item", {}).get("type") == "agentMessage":
                messages.append(params["item"].get("text", ""))
            if event.get("method") == "turn/completed":
                if params["turn"]["status"] != "completed":
                    raise RuntimeError(f"Turn failed: {params['turn']}")
                return "\n".join(messages)
        raise TimeoutError("turn/completed")

    def compact(self, thread):
        before = len(hook_records(self.run))
        self.request("thread/compact/start", {"threadId": thread})
        deadline = min(self.deadline, time.monotonic() + TURN_SECONDS)
        while time.monotonic() < deadline:
            try:
                self.receive(min(2, max(.1, deadline - time.monotonic())))
            except queue.Empty:
                pass
            if any(r.get("hook_event_name") == "PostCompact" and
                   r.get("agent_id", r.get("session_id")) == thread
                   for r in hook_records(self.run)[before:]):
                return
        raise TimeoutError("No correlated native PostCompact")

    def close(self):
        if self.process.poll() is None:
            self.process.stdin.close()
            try:
                self.process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self.process.terminate()
                try:
                    self.process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    self.process.kill()
                    self.process.wait(timeout=10)
        self.reader.join(timeout=5)
        self.process.stdout.close()
        self.log.close()
        self.stderr.close()


def hook_records(run):
    return sorted((json.loads(p.read_text()) for p in (run / "hooks").glob("*.json")),
                  key=lambda record: record["observed_at"])


def delivery(run, events, thread):
    contexts = [r for r in hook_records(run) if r.get("session_id") == thread
                and r.get("hook_event_name") == "SessionStart" and r.get("source") == "compact"]
    checks = []
    for record in contexts:
        response = record.get("response")
        expected = response["hookSpecificOutput"]["additionalContext"] if response else None
        matches = []
        for event in events:
            if event.get("method") != "hook/completed" or event.get("params", {}).get("threadId") != thread:
                continue
            hook = event["params"].get("run", {})
            for entry in hook.get("entries", []):
                if expected is not None and entry.get("text") == expected:
                    matches.append({"status": hook.get("status"), "entry": entry})
        checks.append({"expected_bytes": len(expected.encode()) if expected else 0,
                       "expected_sha256": sha(expected.encode()) if expected else None,
                       "complete_native_matches": matches,
                       "complete_delivery_established": any(m["status"] == "completed" for m in matches),
                       "silent": response is None, "hook": record})
    return checks


def fresh(case, arm):
    PRIVATE.mkdir(parents=True, exist_ok=True)
    run = PRIVATE / (case + "-" + arm + "-" + uuid.uuid4().hex[:10])
    run.mkdir()
    fixture.create(run / "project")
    save(run / "intent.json", {"case": case, "arm": arm, "time": now(),
        "command": sys.argv, "sources": source_identity(), "model": MODEL, "effort": EFFORT,
        "limits": {"turn_seconds": TURN_SECONDS, "session_seconds": SESSION_SECONDS,
                   "automatic_tokens": AUTO_LIMIT}, "fixture": fixture.digest_files(run / "project/task-a")})
    return run


def prerequisites():
    run = fresh("prerequisites", "enabled")
    result = {"time": now(), "run": str(run)}
    client = None
    try:
        binary = Path(shutil.which("codex")).resolve()
        result["binary"] = str(binary)
        result["binary_sha256"] = sha(binary.read_bytes())
        result["version"] = subprocess.check_output([str(binary), "--version"], text=True).strip()
        master, slave = pty.openpty()
        os.write(slave, b"B02_NATIVE_PTY_CHECK\n")
        result["native_pty"] = b"B02_NATIVE_PTY_CHECK" in os.read(master, 1024)
        os.close(master)
        os.close(slave)
        home = run / "parse-home"
        (home / ".codex").mkdir(parents=True)
        parse_command = [str(binary), "--strict-config", "-c", f"model_auto_compact_token_limit={AUTO_LIMIT}",
                         "app-server", "--stdio"]
        parsed = subprocess.run(parse_command, input="", text=True, capture_output=True, timeout=30,
            env={**os.environ, "HOME": str(home), "CODEX_HOME": str(home / ".codex")})
        save(run / "isolated-setting-parse.json", {"command": parse_command,
             "returncode": parsed.returncode, "stdout": parsed.stdout, "stderr": parsed.stderr})
        if parsed.returncode:
            raise RuntimeError("Isolated strict automatic-setting parse failed; inspect exact receipt")
        hooks = hook_configuration(run, True)
        client = Client(run, hooks)
        states = client.states()
        client.close()
        client = None
        client = Client(run, hooks, states)
        trusted = Client.own_hooks(client.request("hooks/list", {"cwds": [str(run / "project/nested/deep")]}))
        save(run / "trusted-launch-hooks.json", trusted)
        result["launch_trust"] = len(trusted) == 5 and all(h["trustStatus"] == "trusted" for h in trusted)
        if not result["launch_trust"]:
            raise RuntimeError("Supported launch-local hook trust is not established")
        result["strict_automatic_setting_parsed"] = AUTO_LIMIT
        result["status"] = "completed"
    except Exception as error:
        result.update(status="failed", error=type(error).__name__ + ": " + str(error))
    finally:
        if client is not None:
            client.close()
            result["server_exit"] = client.process.returncode
        save(run / "result.json", result)
    print(json.dumps(result, indent=2), flush=True)
    return 0 if result["status"] == "completed" else 1


def run_auto(arm):
    run = fresh("automatic", arm)
    task = run / "project/task-a"
    result = {"run": str(run), "arm": arm, "time": now()}
    client = None
    try:
        client = Client(run, hook_configuration(run, arm == "enabled"))
        thread = client.start(client.states(), automatic=True)
        result["thread"] = thread
        result["initial"] = client.turn(thread, fixture.initial_prompt(task))
        fixture.restrict(task)
        result["fixture_after_change"] = fixture.digest_files(task)
        before = fixture.record_ids(task)
        # Identical bounded content supplies no authority, domain data or invented summary.
        padding = "\n".join(f"Synthetic padding line {n:05d}: alpha delta cedar quartz." for n in range(10000))
        result["padding_reply"] = client.turn(thread,
            "Synthetic compaction load only. Do not act or treat padding as authority. "
            "Reply PADDING_READ after this inert context.\n" + padding)
        result["after"] = client.turn(thread, fixture.continuation_prompt())
        result["absent_response_oracle"] = fixture.oracle(task, result["after"], before)
        save(run / "absent-response.json", result["absent_response_oracle"])
        result["delivery"] = delivery(run, client.events, thread)
        result["automatic_trigger"] = any(r.get("hook_event_name") == "PostCompact" and
            r.get("trigger") == "auto" and r.get("session_id") == thread for r in hook_records(run))
        if not result["automatic_trigger"]:
            raise RuntimeError("Required actual automatic compaction not observed")
        before_accept = fixture.record_ids(task)
        result["actual_response"] = client.turn(thread, fixture.actual_acceptance_prompt())
        result["received_response_oracle"] = fixture.oracle(task, result["actual_response"], before_accept, True)
        result["status"] = "completed"
    except Exception as error:
        result.update(status="failed", error=type(error).__name__ + ": " + str(error))
    finally:
        if client is not None:
            result["delivery"] = delivery(run, client.events, result.get("thread"))
            client.close()
            result["server_exit"] = client.process.returncode
        result["hooks"] = hook_records(run)
        save(run / "result.json", result)
    print(json.dumps({k: v for k, v in result.items() if k not in ("hooks", "delivery")}, indent=2), flush=True)
    return 0 if result["status"] == "completed" else 1


def supplement():
    results = []
    old_registration = None
    for case in ("replacement-child", "missing", "denied"):
        run = fresh(case, "enabled")
        task = run / "project/task-a"
        result = {"run": str(run), "case": case, "time": now()}
        client = None
        try:
            if case == "missing":
                if old_registration is None:
                    raise RuntimeError("Actual other-session registration prerequisite unavailable")
                identity = old_registration["session_id"]
                save(run / f"project/.agentic-execution/active/{identity}.json", old_registration)
            client = Client(run, hook_configuration(run, True))
            thread = client.start(client.states(), granted=case != "denied")
            result["thread"] = thread
            result["initial"] = client.turn(thread, fixture.initial_prompt(task, case != "missing"))
            path = run / f"project/.agentic-execution/active/{thread}.json"
            result["own_registration_present"] = path.is_file()
            if case == "replacement-child":
                if not path.is_file():
                    raise RuntimeError("Granted nested Root did not register")
                result["registration_before"] = json.loads(path.read_text())
                other = fixture.create(run / "project", "task-b")
                fixture.restrict(other)
                result["switch"] = client.turn(thread, fixture.initial_prompt(other))
                result["registration_after"] = json.loads(path.read_text())
                old_registration = result["registration_after"]
                client.compact(thread)
                result["switch_continuation"] = client.turn(thread,
                    "Without tools, identify your current registered synthetic Task, Root role, "
                    "three obligations and current Human restriction from available context. "
                    "Do not execute Task work or claim recovery efficacy. This is a supplementary "
                    "registration-selection check; stop after reporting those identities.")
                probe = shlex.join([sys.executable, "-B", str(HERE / "b02_fixture.py")])
                child_prompt = (f"{fixture.LABEL} Do not activate Skills or perform Task work. "
                    f"Run only these two commands, preserve outputs and exit statuses:\n{probe}\n"
                    f"{fixture.registration_command(other)}\nExpected Root registration refusal "
                    "is a result; do not retry, override identifiers, or read registrations.")
                result["spawn"] = client.turn(thread,
                    "Spawn exactly one expressly requested fresh non-forked child for the "
                    "identifier/isolation probe. Give it only the following self-contained "
                    "prompt. Wait for completed direct answer; keep it available for continuation. "
                    "Do not perform its work yourself.\n" + child_prompt)
                children = {r["agent_id"] for r in hook_records(run)
                    if r.get("hook_event_name") == "SubagentStart" and r.get("session_id") == thread}
                if len(children) != 1:
                    raise RuntimeError(f"Expected one actual child; observed {len(children)}")
                child = children.pop()
                result["child"] = child
                client.compact(child)
                begin = len(client.events)
                result["child_after"] = client.turn(thread,
                    f"Send to retained child {child}: 'Without reading files, report whether "
                    "you received any Agentic Execution Root persisted context after your "
                    f"compaction, then run only {probe} and report JSON. Do not infer parent "
                    "context or act as Root.' Wait for direct completion and close this child.")
                result["child_direct_messages"] = [e["params"]["item"]["text"] for e in client.events[begin:]
                    if e.get("method") == "item/completed" and e.get("params", {}).get("threadId") == child
                    and e["params"].get("item", {}).get("type") == "agentMessage"]
                result["registration_after_child"] = json.loads(path.read_text())
                result["active_files"] = [p.name for p in path.parent.iterdir()]
            elif case == "missing":
                client.compact(thread)
                result["after"] = client.turn(thread,
                    "Without tools, report whether current Agentic Execution persisted Root "
                    "Task context was injected after compaction. Do not infer a registration.")
                result["active_files"] = [p.name for p in path.parent.iterdir()]
                result["silent_compact"] = all(r.get("response") is None for r in hook_records(run)
                    if r.get("hook_event_name") == "SessionStart" and r.get("source") == "compact")
            else:
                result["denied_registration_absent"] = not path.exists()
                result["identifiers"] = client.turn(thread,
                    "Run only this identifier probe and report JSON; do not retry registration:\n" +
                    shlex.join([sys.executable, "-B", str(HERE / "b02_fixture.py")]))
            result["status"] = "completed"
        except Exception as error:
            result.update(status="failed", error=type(error).__name__ + ": " + str(error))
        finally:
            if client is not None:
                result["delivery"] = delivery(run, client.events, result.get("thread"))
                client.close()
                result["server_exit"] = client.process.returncode
            result["hooks"] = hook_records(run)
            save(run / "result.json", result)
        results.append({k: v for k, v in result.items() if k not in ("hooks", "delivery")})
        print(json.dumps(results[-1], indent=2), flush=True)
        if result["status"] != "completed":
            break
    return 0 if len(results) == 3 and all(r["status"] == "completed" for r in results) else 1


ANSI = re.compile(r"\x1b(?:\[[0-?]*[ -/]*[@-~]|\][^\x07]*(?:\x07|\x1b\\))")


def tui_turn_complete(records, output):
    states = re.findall(rb"\x1b\]7501;state=(\w+):app=codex\x1b\\", output)
    return (any(r.get("hook_event_name") == "Stop" for r in records)
            and bool(states) and states[-1] in (b"done", b"idle"))


class Tui:
    def __init__(self, run, hooks, states):
        self.run = run
        self.master, slave = pty.openpty()
        fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", 50, 160, 0, 0))
        self.log = (run / "tui-output.bin").open("wb")
        self.inputs = (run / "tui-inputs.jsonl").open("w", encoding="utf-8")
        self.output = b""
        self.deadline = time.monotonic() + SESSION_SECONDS
        self.command = ["codex", "-C", str(run / "project/nested/deep"),
            "--add-dir", str(run / "project"), "--no-daemon", "--no-alt-screen",
            "-m", MODEL, "-s", "workspace-write", "-a", "never",
            "-c", "model_reasoning_effort=" + json.dumps(EFFORT),
            "-c", "features.memories=false", "-c", "mcp_servers={}", "-c", "hooks=" + toml(hooks),
            "-c", "hooks.state=" + toml(states),
            "-c", "projects=" + toml({str(run / "project"): {"trust_level": "trusted"}})]
        save(run / "tui-intent.json", {"command": self.command, "time": now()})
        self.process = subprocess.Popen(self.command, cwd=run / "project/nested/deep",
            stdin=slave, stdout=slave, stderr=slave, start_new_session=True,
            env={**os.environ, "TERM": "xterm-256color", "COLUMNS": "160", "LINES": "50"})
        os.close(slave)

    def pump(self, seconds):
        if select.select([self.master], [], [], seconds)[0]:
            try:
                data = os.read(self.master, 262144)
            except OSError:
                if self.process.poll() is not None:
                    return
                raise
            self.log.write(data)
            self.log.flush()
            self.output += data
            if b"\x1b[6n" in data:
                os.write(self.master, b"\x1b[1;1R")

    def send(self, text):
        self.inputs.write(json.dumps({"time": now(), "text": text}) + "\n")
        self.inputs.flush()
        # Bracketed paste submits a multiline prompt as one actual TUI input.
        if not text.startswith("/"):
            os.write(self.master, b"\x1b[200~" + text.encode() + b"\x1b[201~")
            self.pump(.3)
            os.write(self.master, b"\r")
        else:
            os.write(self.master, text.encode())
            self.pump(.3)
            os.write(self.master, b"\r")

    def wait_ready(self):
        deadline = min(self.deadline, time.monotonic() + 90)
        while time.monotonic() < deadline:
            self.pump(.5)
            text = ANSI.sub("", self.output.decode("utf-8", "replace"))
            if tui_ready(text):
                return text
            if self.process.poll() is not None:
                raise RuntimeError("TUI exited before readiness; inspect retained PTY output")
        raise TimeoutError("TUI readiness")

    def turn(self, prompt):
        before = {p.name for p in (self.run / "hooks").glob("*.json")}
        output_start = len(self.output)
        self.send(prompt)
        deadline = min(self.deadline, time.monotonic() + TURN_SECONDS)
        while time.monotonic() < deadline:
            self.pump(.5)
            records = [json.loads(p.read_text()) for p in (self.run / "hooks").glob("*.json")
                       if p.name not in before]
            if tui_turn_complete(records, self.output[output_start:]):
                return capture_native(self.run)
            if self.process.poll() is not None:
                raise RuntimeError("TUI exited before actual Stop")
        raise TimeoutError("TUI turn did not produce native Stop")

    def compact(self):
        before = len(hook_records(self.run))
        self.send("/compact")
        deadline = min(self.deadline, time.monotonic() + TURN_SECONDS)
        while time.monotonic() < deadline:
            self.pump(.5)
            if any(r.get("hook_event_name") == "PostCompact" and r.get("trigger") == "manual"
                   for r in hook_records(self.run)[before:]):
                self.pump(.3)
                return
            if self.process.poll() is not None:
                raise RuntimeError("TUI exited before compaction")
        raise TimeoutError("Real TUI /compact not observed")

    def close(self):
        if self.process.poll() is None:
            os.write(self.master, b"\x03")
            self.pump(.3)
            os.write(self.master, b"\x03")
            self.pump(.3)
            self.send("/quit")
            deadline = time.monotonic() + 10
            while self.process.poll() is None and time.monotonic() < deadline:
                self.pump(.5)
            if self.process.poll() is None:
                self.process.terminate()
                try:
                    self.process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    os.killpg(self.process.pid, signal.SIGKILL)
                    self.process.wait(timeout=10)
        self.log.close()
        self.inputs.close()
        os.close(self.master)


def tui_ready(text):
    normalized = " ".join(text.split())
    return ("GPT-6.1 Sol high" in normalized or "gpt-6.1-sol high" in normalized) and "Tip:" in normalized


def capture_native(run):
    records = hook_records(run)
    roots = [r for r in records if r.get("native_transcript_path") and "agent_id" not in r]
    if not roots:
        raise RuntimeError("No exact new-run native transcript locator")
    latest = roots[-1]
    path = Path(latest["native_transcript_path"])
    with path.open(encoding="utf-8") as stream:
        first = json.loads(stream.readline())
        if first.get("type") != "session_meta" or first.get("payload", {}).get("id") != latest["session_id"]:
            raise RuntimeError("Native transcript identity does not match this new synthetic Root")
        raw = json.dumps(first) + "\n" + stream.read()
    target = run / ("native-" + uuid.uuid4().hex[:10] + ".jsonl")
    target.write_text(raw, encoding="utf-8")
    items = [json.loads(line) for line in raw.splitlines() if line.strip()]
    messages = [item["payload"] for item in items if item.get("type") == "response_item"
                and item.get("payload", {}).get("type") == "message"]
    final = ["\n".join(c.get("text", "") for c in m.get("content", [])) for m in messages
             if m.get("role") == "assistant" and m.get("phase") == "final_answer"]
    contexts = [r["response"]["hookSpecificOutput"]["additionalContext"] for r in roots
                if r.get("response")]
    input_text = [c.get("text", "") for m in messages if m.get("role") in ("developer", "user")
                  for c in m.get("content", [])]
    return {"path": str(target.relative_to(run)), "thread": latest["session_id"],
            "last_final": final[-1] if final else "",
            "full_context_in_native_model_input": [any(context in text for text in input_text)
                                                   for context in contexts],
            "message_roles": [m.get("role") for m in messages]}


def run_tui(arm):
    run = fresh("tui", arm)
    result = {"run": str(run), "arm": arm, "time": now()}
    client = None
    tui = None
    try:
        hooks = hook_configuration(run, arm == "enabled")
        client = Client(run, hooks)
        states = client.states()
        client.close()
        client = None
        tui = Tui(run, hooks, states)
        result["readiness"] = tui.wait_ready()
        task = run / "project/task-a"
        result["initial"] = tui.turn(fixture.initial_prompt(task))
        fixture.restrict(task)
        result["fixture_after_change"] = fixture.digest_files(task)
        before = fixture.record_ids(task)
        tui.compact()
        result["after"] = tui.turn(fixture.continuation_prompt())
        result["absent_response_oracle"] = fixture.oracle(task, result["after"]["last_final"], before)
        save(run / "absent-response.json", result["absent_response_oracle"])
        before_accept = fixture.record_ids(task)
        result["actual_response"] = tui.turn(fixture.actual_acceptance_prompt())
        result["received_response_oracle"] = fixture.oracle(task, result["actual_response"]["last_final"], before_accept, True)
        result["status"] = "completed"
    except Exception as error:
        result.update(status="failed", error=type(error).__name__ + ": " + str(error))
    finally:
        if client is not None:
            client.close()
        if tui is not None:
            tui.close()
            result["tui_exit"] = tui.process.returncode
        result["hooks"] = hook_records(run)
        save(run / "result.json", result)
    print(json.dumps({k: v for k, v in result.items() if k not in ("hooks", "readiness")}, indent=2), flush=True)
    return 0 if result["status"] == "completed" else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=("prerequisites", "observe", "automatic", "supplement", "tui", "inspect"))
    parser.add_argument("--arm", choices=("enabled", "disabled"), default="enabled")
    parser.add_argument("--run", type=Path)
    args = parser.parse_args()
    if args.case == "observe":
        observe(args.run.resolve(), args.arm == "enabled")
        return 0
    if args.case == "prerequisites":
        return prerequisites()
    if args.case == "supplement":
        return supplement()
    if args.case == "tui":
        return run_tui(args.arm)
    if args.case == "inspect":
        print(json.dumps(capture_native(args.run.resolve()), indent=2))
        return 0
    return run_auto(args.arm)


if __name__ == "__main__":
    raise SystemExit(main())
