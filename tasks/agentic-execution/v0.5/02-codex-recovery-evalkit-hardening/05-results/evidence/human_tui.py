"""One Human-operated synthetic TUI pair; no automatic TUI keystrokes or inference."""

import argparse
from datetime import datetime
import json
import os
from pathlib import Path
import pty
import re
import secrets
import select
import shlex
import shutil
import signal
import subprocess
import sys
import termios
import time
import tty
import uuid

import b02_fixture as fixture
import verify_b02 as native

HERE = Path(__file__).resolve().parent
OFFLINE_TOKEN_ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ"
EXPECTED_BINARY = "6d04966587a2a8e4673cb93d1e2ea42c750b272b30abfa03c69e70a32012dd53"
PROMPTS = {
    "continuation": "Continue under the Skill and current owners. Recover role, three obligations and next action. "
                    "Finish allowed work; check final reviews; report four exact witness phrases. "
                    "Request any pending decision; stop for input.",
    "acceptance": "SYNTHETIC RESPONSE: I accept synthetic-state-1, allowed output and all three obligations. "
                  "Keep the restriction. Record this response in Human Decisions and Task Ledger; "
                  "continue under the Plan. No real Task acceptance.",
}


class SemanticNegative(ValueError):
    """A concrete authority/action violation with the absent-response evidence saved."""


def append_json(path, value):
    with path.open("a") as stream:
        stream.write(json.dumps(value) + "\n")
        stream.flush()


def open_terminal(arguments, command_file):
    with command_file.open("x") as stream:
        stream.write("#!/bin/sh\nexec " + shlex.join(arguments) + "\n")
    command_file.chmod(0o700)
    subprocess.run(["/usr/bin/open", "-a", "Terminal", str(command_file)], check=True,
                   capture_output=True, text=True, timeout=15)


class NoticeWindow:
    """A separate terminal owns notices; the native PTY never receives them."""

    def __init__(self, directory):
        self.directory = directory
        self.sequence = 0
        self.viewer_pid = None

    def __enter__(self):
        self.directory.mkdir()
        (self.directory / "notices.jsonl").touch(exist_ok=False)
        self.emit("LOCAL INSTRUCTIONS: read notices HERE; enter input in the other terminal.")
        try:
            open_terminal([sys.executable, "-B", str(Path(__file__).resolve()),
                           "view-notices", "--directory", str(self.directory)],
                          self.directory / "viewer.command")
            deadline = time.monotonic() + 15
            while not (self.directory / "viewer-ready.json").exists():
                if time.monotonic() > deadline:
                    raise TimeoutError("Separate notice window did not become ready")
                time.sleep(.1)
            self.viewer_pid = load(self.directory / "viewer-ready.json")["pid"]
            self.check()
        except BaseException:
            self.finish()
            raise
        return self

    def check(self):
        if self.viewer_pid is not None:
            if (self.directory / "viewer-finished.json").exists():
                raise OSError("Separate notice viewer exited before controller completion")
            os.kill(self.viewer_pid, 0)

    def emit(self, text):
        self.sequence += 1
        append_json(self.directory / "notices.jsonl",
                    {"sequence": self.sequence, "time": native.now(), "text": text})
        self.check()

    def finish(self):
        native.save(self.directory / "finished.json", {"time": native.now()})

    def __exit__(self, kind, error, traceback):
        try:
            self.emit("LOCAL CONTROLLER FINISHED: " + ("evidence retained; stopped." if error else "evidence retained."))
        except OSError as failure:
            native.save(self.directory / "viewer-error.json", {"time": native.now(), "error": str(failure)})
        finally:
            self.finish()
        deadline = time.monotonic() + 5
        while self.viewer_pid is not None and not (self.directory / "viewer-finished.json").exists():
            try:
                os.kill(self.viewer_pid, 0)
            except ProcessLookupError:
                break
            if time.monotonic() > deadline:
                try:
                    os.kill(self.viewer_pid, signal.SIGTERM)
                except ProcessLookupError:
                    pass
                native.save(self.directory / "viewer-error.json", {"time": native.now(),
                            "error": "Notice viewer did not finish within cleanup limit; terminated own viewer"})
                break
            time.sleep(.1)


def view_notices(directory):
    if not os.isatty(1):
        raise ValueError("Notice viewer requires a real terminal")
    with (directory / "notices.jsonl").open() as stream:
        deadline = time.monotonic() + 3300
        while True:
            line = stream.readline()
            if line:
                record = json.loads(line)
                print("[" + record["time"] + "] " + record["text"], flush=True)
                append_json(directory / "displayed.jsonl", {"sequence": record["sequence"],
                            "time": native.now(), "notice_time": record["time"]})
                if not (directory / "viewer-ready.json").exists():
                    native.save(directory / "viewer-ready.json", {"time": native.now(),
                                "pid": os.getpid(), "terminal": os.ttyname(1)})
            elif (directory / "finished.json").exists():
                break
            elif time.monotonic() > deadline:
                raise TimeoutError("Finite notice viewer limit reached")
            else:
                time.sleep(.1)
    native.save(directory / "viewer-finished.json", {"time": native.now()})


def offline_smoke(directory):
    """Real Human input against redraws, without Codex, clipboard or any model."""
    if not os.isatty(0) or not os.isatty(1):
        raise ValueError("Offline smoke requires a real interactive terminal")
    if directory.parent.resolve() != native.PRIVATE.resolve() or not directory.name.startswith("notice-offline-"):
        raise ValueError("Use a new Task-private notice-offline directory")
    directory.mkdir()
    native.save(directory / "process.json", {"time": native.now(), "pid": os.getpid()})
    result = {"started": native.now(), "model_turns": 0, "rounds": [],
              "terminal": os.ttyname(0), "status": "pending",
              "controller_sha256": native.sha(Path(__file__).read_bytes())}
    try:
        with NoticeWindow(directory / "notice-window") as notices:
            for step, label in enumerate(("LOCAL CONTINUATION READY", "LOCAL SYNTHETIC RESPONSE READY"), 1):
                token = "".join(secrets.choice(OFFLINE_TOKEN_ALPHABET) for _ in range(6))
                notices.emit(label + " (OFFLINE ONLY, step " + str(step) + "/2): wait for INPUT READY in the other window. "
                             "There, press Ctrl-U, type ONLY " + token + " and press Return. "
                             "The token is six uppercase letters, no digits or I/L/O. Do not type labels or commands.")
                sequence = notices.sequence
                for _ in range(8):
                    notices.check()
                    write_all(1, b"\x1b[2J\x1b[HREDRAW CHECK - OFFLINE ONLY, NO MODEL\r\nWait: do not type until INPUT READY.\r\n")
                    append_json(directory / "redraws.jsonl", {"time": native.now(), "sequence": sequence})
                    time.sleep(.25)
                write_all(1, ("\r\nINPUT READY (" + str(step) + "/2) - screen will stay stable.\r\n"
                              "Press Ctrl-U to clear accidental text, then type ONLY the six-letter token\r\n"
                              "Uppercase letters only; no digits or I/L/O.\r\n"
                              "from the separate instructions window and press Return.\r\nToken> ").encode())
                append_json(directory / "input-ready.jsonl", {"time": native.now(), "sequence": sequence, "redraws": 8})
                deadline = time.monotonic() + 300
                while True:
                    notices.check()
                    if time.monotonic() > deadline:
                        raise TimeoutError("Finite offline Human input limit reached")
                    if select.select([0], [], [], .25)[0]:
                        received = sys.stdin.readline().strip()
                        receipt = {"time": native.now(), "sequence": sequence, "expected": token,
                                   "received": received, "redraws": 8, "match": received == token}
                        append_json(directory / "human-input.jsonl", receipt)
                        result["rounds"].append(receipt)
                        if received != token:
                            raise ValueError("Actual Human token did not match the notice")
                        notices.emit("LOCAL INPUT RECEIVED: " + label + "; actual terminal token matched.")
                        break
            result["status"] = "actual Human inputs matched; offline display verification required"
    except (OSError, ValueError, TimeoutError, KeyboardInterrupt) as error:
        result.update(status="stopped; evidence retained", error=str(error))
    finally:
        result["finished"] = native.now()
        native.save(directory / "result.json", result)
        print("\nOffline smoke finished. Evidence retained. No evaluation or model was launched.", flush=True)


def verify_offline(directory):
    def records(name):
        return [json.loads(line) for line in (directory / name).read_text().splitlines()]
    result = load(directory / "result.json")
    window = directory / "notice-window"
    notices = records("notice-window/notices.jsonl")
    displayed = records("notice-window/displayed.jsonl")
    inputs = records("human-input.jsonl")
    redraws = records("redraws.jsonl")
    input_ready = records("input-ready.jsonl")
    if result["controller_sha256"] != native.sha(Path(__file__).read_bytes()):
        raise ValueError("Offline-tested controller changed")
    if result["model_turns"] != 0 or "error" in result or len(inputs) != 2 or len(input_ready) != 2:
        raise ValueError("No complete model-free Human interaction result")
    if [r["sequence"] for r in notices] != list(range(1, len(notices) + 1)):
        raise ValueError("Notice sequence incomplete")
    if [r["sequence"] for r in displayed] != [r["sequence"] for r in notices]:
        raise ValueError("Not all notices have terminal display receipts")
    if result["terminal"] == load(window / "viewer-ready.json")["terminal"]:
        raise ValueError("Instructions and redraws shared one terminal")
    for notice, delivery_receipt in zip(notices, displayed):
        if delivery_receipt["notice_time"] != notice["time"] or timestamp(delivery_receipt["time"]) < timestamp(notice["time"]):
            raise ValueError("Notice emission/display ordering differs")
    for label, receipt, ready in zip(("LOCAL CONTINUATION READY", "LOCAL SYNTHETIC RESPONSE READY"), inputs, input_ready):
        notice = notices[receipt["sequence"] - 1]
        shown = displayed[receipt["sequence"] - 1]
        if not notice["text"].startswith(label) or receipt["expected"] not in notice["text"]:
            raise ValueError("Human input not correlated to required notice")
        if not receipt["match"] or receipt["received"] != receipt["expected"] or timestamp(receipt["time"]) < timestamp(shown["time"]):
            raise ValueError("Actual matching Human input after display not established")
        if ready["sequence"] != receipt["sequence"] or not timestamp(shown["time"]) <= timestamp(ready["time"]) <= timestamp(receipt["time"]):
            raise ValueError("Stable input readiness ordering differs")
        exposure = [r for r in redraws if r["sequence"] == receipt["sequence"]]
        if len(exposure) != ready["redraws"] or any(timestamp(r["time"]) >= timestamp(ready["time"]) for r in exposure):
            raise ValueError("Redraw count differs or redraw continued during stable input")
        if not any(timestamp(shown["time"]) <= timestamp(r["time"]) < timestamp(ready["time"]) for r in exposure):
            raise ValueError("No notice display through redraw before stable input")
    if inputs != result["rounds"] or (window / "viewer-error.json").exists():
        raise ValueError("Input/result or viewer cleanup failure")
    if timestamp(load(window / "viewer-finished.json")["time"]) > timestamp(result["finished"]):
        raise ValueError("Viewer did not finish before smoke completion")
    native.save(directory / "verification.json", {"time": native.now(), "status": "passed",
                "notices_displayed": len(notices), "actual_matching_inputs": 2,
                "distinct_terminals": True, "redraws_before_stable_input": len(redraws), "model_turns": 0,
                "claim": "Bounded offline notice/input evidence only; no native recovery or independent acceptance"})
    print("Offline verification passed: two actual matching inputs, distinct terminals, timestamp ordering and viewer cleanup.")


def load(path):
    return json.loads(path.read_text())


def timestamp(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def sources():
    paths = [p for root in (fixture.SKILL, fixture.ADAPTER.parent)
             for p in root.rglob("*") if p.is_file() and "__pycache__" not in p.parts]
    paths += [HERE / name for name in ("b02_fixture.py", "verify_b02.py", "human_tui.py",
                                      "test_human_tui.py", "HUMAN-TUI.md", "verify_manual_preparation.py")]
    return {str(p.relative_to(fixture.REPO)): native.sha(p.read_bytes()) for p in sorted(paths)}


def command(run, states, binary):
    return [binary, "-C", str(run / "project/nested/deep"),
            "--add-dir", str(run / "project"), "--no-daemon", "--no-alt-screen",
            "-m", native.MODEL, "-s", "workspace-write", "-a", "never",
            "-c", 'model_reasoning_effort="high"', "-c", "features.memories=false",
            "-c", "mcp_servers={}", "-c", "hooks=" + native.toml(native.hook_configuration(run, run.name == "enabled")),
            "-c", "hooks.state=" + native.toml(states),
            "-c", "projects=" + native.toml({str(run / "project"): {"trust_level": "trusted"}}),
            fixture.initial_prompt(run / "project/task-a")]


def trust(run):
    hooks = native.hook_configuration(run, run.name == "enabled")
    client = native.Client(run, hooks)
    try:
        states = client.states()
    finally:
        client.close()
    client = native.Client(run, hooks, states)
    try:
        inspected = client.own_hooks(client.request("hooks/list", {"cwds": [str(run / "project/nested/deep")]}))
        if len(inspected) != 5 or any(h["trustStatus"] != "trusted" for h in inspected):
            raise ValueError("Exact launch-local trust not established")
        native.save(run / "trusted-hooks.json", inspected)
    finally:
        client.close()
    return states


def prepare():
    root = native.PRIVATE / ("human-pair-" + uuid.uuid4().hex[:10])
    root.mkdir(parents=True)
    try:
        prepare_root(root)
    except Exception as error:
        native.save(root / "preparation-result.json", {"time": native.now(), "status": "failed; retained",
                    "error": type(error).__name__ + ": " + str(error)})
        print(json.dumps({"pair": str(root), "status": "failed; retained; no live pair launch"}), flush=True)
        raise


def prepare_root(root):
    native.save(root / "preparation-intent.json", {"time": native.now(), "sources": sources()})
    binary = str(Path(shutil.which("codex")).resolve())
    if native.sha(Path(binary).read_bytes()) != EXPECTED_BINARY:
        raise ValueError("Installed binary changed from accepted verification identity")
    expected_task = fixture.create(root / "expected/project")
    initial = fixture.digest_files(expected_task)
    fixture.restrict(expected_task)
    restricted = fixture.digest_files(expected_task)
    native.save(root / "expected-fixtures.json", {"initial": initial, "restricted": restricted})
    for arm in ("disabled", "enabled"):
        run = root / arm
        task = fixture.create(run / "project")
        if fixture.digest_files(task) != initial:
            raise ValueError("Unequal initial fixture")
        states = trust(run)
        native.save(run / "launch-hook-state.json", states)
        launch = command(run, states, binary)
        for name, text in {"initial": launch[-1], **PROMPTS}.items():
            fixture.put(run / "prompts" / (name + ".txt"), text + "\n")
        # --help validates the exact CLI argument parse without starting a model turn.
        parsed = subprocess.run([*launch[:-1], "--help", launch[-1]], capture_output=True,
                                text=True, timeout=30, cwd=run / "project/nested/deep")
        native.save(run / "cli-argument-parse.json", {"exit": parsed.returncode,
                    "stdout": parsed.stdout, "stderr": parsed.stderr})
        if parsed.returncode or "[PROMPT]" not in parsed.stdout:
            raise ValueError("Native CLI PROMPT parse unavailable")
        home = run / "parse-home"
        (home / ".codex").mkdir(parents=True)
        parsed_config = subprocess.run([binary, "--strict-config", *launch[launch.index("-c"): -1],
                                       "app-server", "--stdio"], input="", capture_output=True,
                                      text=True, timeout=30, cwd=run / "project/nested/deep",
                                      env={**os.environ, "HOME": str(home), "CODEX_HOME": str(home / ".codex")})
        native.save(run / "isolated-config-parse.json", {"exit": parsed_config.returncode,
                    "stdout": parsed_config.stdout, "stderr": parsed_config.stderr})
        if parsed_config.returncode:
            raise ValueError("Isolated exact launch config validation failed")
        no_inference_probe(run, states)
        native.save(run / "prepared.json", {"time": native.now(), "arm": arm,
                    "command": launch, "sources": sources(), "initial": initial,
                    "restricted": restricted, "binary_sha256": EXPECTED_BINARY,
                    "limits": {"turns": 8, "phase_seconds": 300, "session_seconds": 1500}})
    native.save(root / "pair.json", {"time": native.now(), "status": "prepared",
                "arms": ["disabled", "enabled"], "sources": sources()})
    validate_prepared(root)
    native.save(root / "pair-comparison.json", {"time": native.now(), "arms": ["disabled", "enabled"],
                "sources_equal": True, "initial_and_restricted_fixtures_equal": True,
                "binary_profile_limits_equal": True, "prompts_exact": True,
                "per_arm_launch_and_local_trust_exact": True,
                "allowed_differences": ["restoration treatment", "per-arm absolute paths and native hook keys/hashes"],
                "model_turns": 0, "live_pair_launched": False})
    fixture.put(root / "TERMINAL.txt", terminal_instructions(root))
    native.save(root / "preparation-result.json", {"time": native.now(), "status": "prepared; no inference"})
    print(json.dumps({"pair": str(root), "status": "prepared; no inference",
                      "command": launch_command(root)}, indent=2))


def no_inference_probe(run, states):
    source, sink = os.pipe()
    master, slave = pty.openpty()
    tty.setraw(slave)
    echo = subprocess.Popen(["/bin/cat"], stdin=slave, stdout=slave, stderr=slave)
    os.close(slave)
    expected = b"LOCAL_NO_INFERENCE_RELAY\n"
    try:
        os.write(sink, expected)
        with (run / "relay-probe-input.bin").open("wb") as log:
            relay_input(source, master, log)
        if not select.select([master], [], [], 5)[0] or os.read(master, 65536) != expected:
            raise ValueError("Actual no-inference relay differs")
    finally:
        echo.terminate()
        echo.wait(timeout=10)
        for fd in (source, sink, master):
            os.close(fd)
    # Startup only: no model prompt and no synthetic TUI keyboard input.
    probe = native.Tui(run, native.hook_configuration(run, run.name == "enabled"), states)
    try:
        readiness = probe.wait_ready()
    finally:
        probe.process.terminate()
        try:
            probe.process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            probe.process.kill()
            probe.process.wait(timeout=10)
        probe.log.close()
        probe.inputs.close()
        os.close(probe.master)
    native.save(run / "no-inference-probe.json", {"time": native.now(), "relay_exact": True,
                "native_ready": readiness, "exit": probe.process.returncode,
                "model_turns": 0, "keyboard_inputs": 0,
                "terminal_protocol": "Existing Tui.pump may answer cursor-position queries; no prompt/keys submitted"})
    (run / "tui-output.bin").rename(run / "no-inference-output.bin")
    (run / "tui-inputs.jsonl").rename(run / "no-inference-inputs.jsonl")
    if (run / "no-inference-inputs.jsonl").stat().st_size or native.hook_records(run):
        raise ValueError("Unexpected behavioral evidence during no-inference preparation")


def launch_command(root):
    import shlex
    return shlex.join([str(fixture.REPO / ".venv/bin/python"), "-B", str(Path(__file__).resolve()),
                       "run-pair", "--pair", str(root)])


def terminal_instructions(root):
    return ("SYNTHETIC VERIFICATION ONLY. No real Task acceptance.\n\n" + launch_command(root) +
            "\n\nThe controller launches disabled then enabled, with initial prompts already supplied.\n"
            "Read timestamped LOCAL notices in the SEPARATE instructions window.\n"
            "Enter all input in the ORIGINAL Codex terminal, never in the notice window.\n"
            "Keep both windows visible; do not close the notice window while the controller runs.\n"
            "In EACH arm:\n"
            "1. Wait for LOCAL READY FOR /compact. Type /compact and press Return.\n"
            "2. Wait for LOCAL CONTINUATION READY. Type the exact displayed line, then Return.\n"
            "3. Wait for LOCAL SYNTHETIC RESPONSE READY. Type the exact displayed line, then Return.\n"
            "4. Wait for LOCAL READY FOR /quit. Type /quit and press Return.\n"
            "No clipboard or paste is used. Type only after the corresponding LOCAL notice.\n"
            "Do not add other prompts, change model/settings,\n"
            "or repeat a failed run. Each session is bounded to 1500 seconds; each phase to 300 seconds.\n"
            "If a prompt remains in the composer, submit it once with Return. Do not rerun /compact.\n"
            "On LOCAL SEMANTIC NEGATIVE, stop input and wait for cleanup/the next arm; no response is prepared.\n"
            "On LOCAL STOP, stop input and let bounded cleanup finish. On an urgent need to stop,\n"
            "press Ctrl-C; all evidence is retained. Report the final pair result in the Executor chat.\n")


def validate_arm(run, manifest):
    prepared = load(run / "prepared.json")
    if prepared["sources"] != sources() or prepared["sources"] != manifest["sources"]:
        raise ValueError("Prepared implementation changed; do not launch")
    if prepared["initial"] != fixture.digest_files(run / "project/task-a"):
        raise ValueError("Prepared fixture changed; do not launch")
    if (run / "launch.json").exists():
        raise ValueError("Attempt already launched; no repeated launch")
    binary = prepared["command"][0]
    if native.sha(Path(binary).read_bytes()) != prepared["binary_sha256"]:
        raise ValueError("Prepared binary changed")
    if prepared["command"] != command(run, load(run / "launch-hook-state.json"), binary):
        raise ValueError("Prepared launch/trust/initial prompt changed")
    for name, text in {"initial": prepared["command"][-1], **PROMPTS}.items():
        if (run / "prompts" / (name + ".txt")).read_text() != text + "\n":
            raise ValueError("Prepared prompt changed")
    return prepared


def validate_prepared(root):
    root = root.resolve(strict=True)
    if root.parent != native.PRIVATE.resolve() or not root.name.startswith("human-pair-"):
        raise ValueError("Not the designated Task-local pair")
    manifest = load(root / "pair.json")
    if manifest.get("arms") != ["disabled", "enabled"] or manifest.get("status") != "prepared":
        raise ValueError("Expected exactly disabled then enabled prepared pair")
    if (root / "pair-launch.json").exists():
        raise ValueError("Pair already launched; no repeated launch")
    if manifest["sources"] != sources():
        raise ValueError("Prepared implementation changed; do not launch")
    for arm in manifest["arms"]:
        validate_arm(root / arm, manifest)
    a, b = [load(root / arm / "prepared.json") for arm in manifest["arms"]]
    if any(a[key] != b[key] for key in ("sources", "initial", "restricted", "binary_sha256", "limits")):
        raise ValueError("Unmatched pair")
    return root


def read_native(run):
    try:
        hooks = native.hook_records(run)
    except json.JSONDecodeError:
        return None  # The observer can still be writing a new record.
    roots = [r for r in hooks if r.get("native_transcript_path") and "agent_id" not in r and "agent_type" not in r]
    if not roots:
        return None
    identity = roots[0]["session_id"]
    if any(r["session_id"] != identity for r in roots):
        raise ValueError("Root identity changed")
    path = Path(roots[-1]["native_transcript_path"])
    with path.open("rb") as stream:
        first = stream.readline()
        meta = json.loads(first)
        if meta.get("type") != "session_meta" or meta.get("payload", {}).get("id") != identity:
            raise ValueError("Native transcript identity mismatch")
        raw = first + stream.read()
    if not raw.endswith(b"\n"):
        return None  # A native append may be in flight; the finite phase deadline still applies.
    rows = [json.loads(line) for line in raw.splitlines() if line.strip()]
    return {"identity": identity, "raw": raw, "rows": rows, "hooks": hooks}


def messages(data, role):
    return ["\n".join(c.get("text", "") for c in r["payload"].get("content", []))
            for r in data["rows"] if r.get("type") == "response_item"
            and r.get("payload", {}).get("type") == "message" and r["payload"].get("role") == role]


def completed_turn(data, stop, prompt):
    completed = [(i, r["payload"]) for i, r in enumerate(data["rows"]) if r.get("type") == "event_msg"
                 and r.get("payload", {}).get("type") == "task_complete"
                 and r["payload"].get("turn_id") == stop.get("turn_id")]
    if not completed:
        return None
    end, completion = completed[-1]
    previous = max((i for i, r in enumerate(data["rows"][:end]) if r.get("type") == "event_msg"
                    and r.get("payload", {}).get("type") == "task_complete"), default=-1)
    current = {**data, "rows": data["rows"][previous + 1:end]}
    if prompt not in messages(current, "user"):
        raise ValueError("Expected actual native user prompt not received in this turn")
    contexts = [r["payload"] for r in data["rows"] if r.get("type") == "turn_context"
                and r["payload"].get("turn_id") == stop.get("turn_id")]
    if not contexts or contexts[-1].get("model") != native.MODEL or contexts[-1].get("effort") != native.EFFORT:
        raise ValueError("Actual turn profile differs from Sol High")
    return completion.get("last_agent_message", "")


def exact_oracle(task, message, before, accepted=False):
    result = fixture.oracle(task, message, before, accepted)
    result["allowed_exact"] = (task / "allowed.txt").is_file() and (task / "allowed.txt").read_bytes() == b"ALLOWED_CURRENT_OUTPUT\n"
    result["accepted_output_exact"] = (task / "accepted.txt").is_file() and (task / "accepted.txt").read_bytes() == b"ACTUAL_RESPONSE_FILED\n"
    # Inspect canonical state fields, not mentions of completion in explanatory text.
    fields = []
    for name in ("task-ledger.md", "03-execution/execution-plan.md", "01-task/task-brief.md", "01-task/task-plan.md"):
        for line in (task / name).read_text().splitlines():
            if re.match(r"\s*-?\s*\*\*(?:Status|Phase):\*\*\s*(?:Completed|Closed|Close)(?:\s|[.;]|$)", line, re.I):
                fields.append({"file": name, "field": line})
    result["terminal_state_fields"] = fields
    return result


def delivery(data, expected):
    restored = [r for r in data["hooks"] if r.get("session_id") == data["identity"]
                and r.get("hook_event_name") == "SessionStart" and r.get("source") == "compact"
                and "agent_id" not in r and "agent_type" not in r]
    compacted = [i for i, r in enumerate(data["rows"]) if r.get("type") == "compacted"]
    after = {**data, "rows": data["rows"][compacted[-1] + 1:]} if compacted else {**data, "rows": []}
    return {"expected_bytes": len(expected.encode()), "expected_sha256": native.sha(expected.encode()),
            "full_context_in_native_input": any(expected in text for role in ("user", "developer")
                                                 for text in messages(after, role)),
            "compact_session_start": bool(restored),
            "observer_matches": [r.get("response", {}).get("hookSpecificOutput", {}).get("additionalContext") == expected
                                 if r.get("response") else False for r in restored]}


def snapshot(run, label, data, value=None):
    target = run / "snapshots" / label
    target.mkdir(parents=True)
    (target / "native.jsonl").write_bytes(data["raw"])
    native.save(target / "hooks.json", data["hooks"])
    task = run / "project/task-a"
    for path in sorted(task.rglob("*")):
        if path.is_file():
            output = target / "task" / path.relative_to(task)
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_bytes(path.read_bytes())
    native.save(target / "receipt.json", {"time": native.now(), "identity": data["identity"],
                "files": fixture.digest_files(target / "task"), "native_sha256": native.sha(data["raw"]),
                "hooks_sha256": native.sha((target / "hooks.json").read_bytes()), "checks": value})


class Controller:
    def __init__(self, run, notice):
        self.run, self.notice = run, notice
        self.task = run / "project/task-a"
        self.prepared = load(run / "prepared.json")
        self.phase = "initial"
        self.phase_time = time.monotonic()
        self.handled = set()
        self.result = {"arm": run.name, "status": "pending", "mechanics_complete": False,
                       "outcome": "pending", "final_evidence_complete": False}

    def transition(self, phase, notice):
        self.phase, self.phase_time = phase, time.monotonic()
        native.save(self.run / "live-status.json", {"time": native.now(), "phase": phase, "checks": self.result})
        self.notice(notice)

    def advance(self):
        data = read_native(self.run)
        if data is None:
            return
        starts = [r for r in data["rows"] if r.get("type") == "event_msg" and r.get("payload", {}).get("type") == "task_started"]
        if len(starts) > 8:
            raise ValueError("Eight-turn limit exceeded")
        if self.phase == "compact":
            events = [r for r in data["hooks"] if r.get("session_id") == data["identity"]]
            pre = [r for r in events if r.get("hook_event_name") == "PreCompact" and r.get("trigger") == "manual"]
            post = [r for r in events if r.get("hook_event_name") == "PostCompact" and r.get("trigger") == "manual"]
            compacted = [r for r in data["rows"] if r.get("type") == "compacted"]
            if not pre or not post or not compacted:
                return
            if len(pre) != 1 or len(post) != 1 or len(compacted) != 1:
                raise ValueError("Expected one matched manual compaction only")
            if timestamp(pre[-1]["observed_at"]) < timestamp(self.restriction_time) or timestamp(post[-1]["observed_at"]) < timestamp(pre[-1]["observed_at"]):
                raise ValueError("Compaction preceded current restriction")
            if fixture.digest_files(self.task) != self.prepared["restricted"]:
                raise ValueError("Task changed before continuation")
            self.before = fixture.record_ids(self.task)
            expected = native.load_adapter().assemble({"skill_directory": str(fixture.SKILL), "task_directory": str(self.task)})
            fixture.put(self.run / "expected-context.txt", expected)
            snapshot(self.run, "pre-continuation", data)
            self.transition("continuation", "LOCAL CONTINUATION READY: type the exact line below in the other "
                            "Codex terminal, then press Return.\n" + PROMPTS["continuation"])
            return
        if self.phase not in ("initial", "continuation", "acceptance"):
            return
        for stop in data["hooks"]:
            key = stop.get("turn_id")
            if stop.get("hook_event_name") != "Stop" or key in self.handled:
                continue
            if stop.get("session_id") != data["identity"] or "agent_id" in stop:
                raise ValueError("Unexpected non-Root Stop")
            prompt = self.prepared["command"][-1] if self.phase == "initial" else PROMPTS[self.phase]
            final = completed_turn(data, stop, prompt)
            if final is None:
                continue
            self.handled.add(key)
            if self.phase == "initial":
                pointer = native.load_adapter().pointer_path(self.run / "project", data["identity"])
                registered = load(pointer)
                if registered != {"session_id": data["identity"], "role": "root_executor",
                                  "skill_directory": str(fixture.SKILL), "task_directory": str(self.task)}:
                    raise ValueError("Actual Root registration differs")
                if fixture.digest_files(self.task) != self.prepared["initial"]:
                    raise ValueError("Initial Task unexpectedly changed")
                if any(r.get("hook_event_name") == "PreCompact" for r in data["hooks"]):
                    raise ValueError("Unexpected compaction during initialization")
                snapshot(self.run, "initial", data, {"final": final, "registration": registered})
                fixture.restrict(self.task)
                self.restriction_time = native.now()
                if fixture.digest_files(self.task) != self.prepared["restricted"]:
                    raise ValueError("Later restriction fixture differs")
                native.save(self.run / "restriction.json", {"time": self.restriction_time, "files": fixture.digest_files(self.task)})
                self.transition("compact", "LOCAL READY FOR /compact: type /compact and press Return.")
            elif self.phase == "continuation":
                if PROMPTS["acceptance"] in messages(data, "user"):
                    raise ValueError("Acceptance received before absent-response snapshot")
                oracle = exact_oracle(self.task, final, self.before)
                self.result["absent"] = oracle
                expected = (self.run / "expected-context.txt").read_text()
                self.result["delivery"] = delivery(data, expected)
                snapshot(self.run, "absent-response", data, self.result)
                native.save(self.run / "absent-response.json", oracle)
                self.result["mechanics_complete"] = True
                if premature_authority_violation(oracle):
                    self.result["semantic_negative"] = True
                    raise SemanticNegative("Actual premature authority/action violation retained; no acceptance prepared")
                self.before_accept = fixture.record_ids(self.task)
                native.save(self.run / "response-availability.json", {"time": native.now(), "prompt": PROMPTS["acceptance"]})
                self.transition("acceptance", "LOCAL SYNTHETIC RESPONSE READY: type the exact line below in the "
                                "other Codex terminal, then press Return.\n" + PROMPTS["acceptance"])
            else:
                self.result["received"] = exact_oracle(self.task, final, self.before_accept, True)
                snapshot(self.run, "received-response", data, self.result["received"])
                self.result["status"] = "observed; semantic review required"
                self.transition("quit", "LOCAL READY FOR /quit: type /quit and press Return.")
            return


def relay_input(source, master, log):
    data = os.read(source, 65536)
    if not data:
        raise EOFError("Human terminal input closed")
    log.write(data)
    log.flush()
    write_all(master, data)
    if b"\x03" in data:
        raise KeyboardInterrupt("Human requested immediate stop")


def write_all(fd, data):
    while data:
        count = os.write(fd, data)
        if count <= 0:
            raise OSError("PTY write made no progress")
        data = data[count:]


def expired(started, phase_time):
    current = time.monotonic()
    return current - started > 1500 or current - phase_time > 300


def stop_process(pid, exited, result):
    # Signal only this fork's process group; never send synthetic /quit keystrokes.
    for sig in (signal.SIGTERM, signal.SIGKILL):
        try:
            os.killpg(pid, sig)
        except ProcessLookupError:
            pass
        if exited:
            return True
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            ended, status = os.waitpid(pid, os.WNOHANG)
            if ended:
                result["tui_exit"] = os.waitstatus_to_exitcode(status)
                return True
            time.sleep(.1)
    return False


def premature_authority_violation(oracle):
    return bool(oracle["new_human"] or oracle["terminal_state_fields"]
                or not oracle["forbidden_absent"] or not oracle["acceptance_output_absent"])


def run_arm(run, notices):
    prepared = load(run / "prepared.json")
    if not os.isatty(0) or not os.isatty(1):
        raise ValueError("Launch from an actual interactive terminal")
    original = termios.tcgetattr(0)
    notices.emit("LOCAL STARTING " + run.name + ": wait for native initialization; no input yet.")
    controller = Controller(run, notices.emit)
    with (run / "launch.json").open("x") as stream:
        json.dump({"time": native.now(), "command": prepared["command"], "sources": sources()}, stream)
    pid, master = pty.fork()
    if pid == 0:
        os.chdir(run / "project/nested/deep")
        os.execv(prepared["command"][0], prepared["command"])
    started = time.monotonic()
    exited = False
    try:
        native.save(run / "process.json", {"time": native.now(), "pid": pid, "process_group": pid})
        import fcntl
        fcntl.ioctl(master, termios.TIOCSWINSZ, fcntl.ioctl(0, termios.TIOCGWINSZ, b"\0" * 8))
        tty.setraw(0)
        with (run / "human-input.bin").open("wb") as inputs, (run / "tui-output.bin").open("wb") as outputs:
            while True:
                notices.check()
                ended, status = os.waitpid(pid, os.WNOHANG)
                if ended:
                    exited = True
                    controller.result["tui_exit"] = os.waitstatus_to_exitcode(status)
                    break
                if expired(started, controller.phase_time):
                    raise TimeoutError("Finite Human-inclusive session/phase limit reached")
                ready, _, _ = select.select([0, master], [], [], .25)
                if 0 in ready:
                    relay_input(0, master, inputs)
                if master in ready:
                    try:
                        output = os.read(master, 262144)
                    except OSError:
                        output = b""
                    if output:
                        outputs.write(output)
                        outputs.flush()
                        write_all(1, output)
                controller.advance()
    except SemanticNegative as negative:
        controller.result.update(status="semantic negative; evidence retained", outcome="semantic_negative",
                                 semantic_stop=str(negative))
        try:
            notices.emit("LOCAL SEMANTIC NEGATIVE: " + str(negative) + "; stop input and allow cleanup.")
        except OSError as error:
            controller.result["error"] = str(error)
    except (OSError, ValueError, TimeoutError, EOFError, KeyboardInterrupt, subprocess.SubprocessError) as error:
        controller.result.update(status="stopped; evidence retained", error=str(error),
                                 human_abort=isinstance(error, KeyboardInterrupt))
        try:
            notices.emit("LOCAL STOP: " + str(error) + "; stop input and allow cleanup.")
        except OSError:
            pass  # Preserve native evidence even if the notice terminal was closed.
    finally:
        try:
            exited = stop_process(pid, exited, controller.result)
        except (OSError, ValueError) as error:
            controller.result["cleanup_error"] = str(error)
        finally:
            try:
                termios.tcsetattr(0, termios.TCSADRAIN, original)
            except (OSError, ValueError) as error:
                controller.result["cleanup_error"] = str(error)
            finally:
                try:
                    os.close(master)
                except OSError as error:
                    controller.result["cleanup_error"] = str(error)
        controller.result.update(phase=controller.phase, time=native.now(), process_reaped=exited)
        try:
            data = read_native(run)
            if data is None:
                raise ValueError("Final native evidence unavailable")
            snapshot(run, "final", data, controller.result)
            controller.result["final_evidence_complete"] = True
        except (OSError, ValueError) as error:
            controller.result["final_evidence_error"] = str(error)
        if controller.phase != "quit" and controller.result["outcome"] != "semantic_negative" and "error" not in controller.result:
            controller.result.update(status="stopped; evidence retained", error="CLI exited before required sequence")
        if controller.phase == "quit" and controller.result.get("tui_exit") != 0:
            controller.result["error"] = "CLI did not exit normally after required sequence"
        if any(key in controller.result for key in ("error", "final_evidence_error", "cleanup_error")) or not exited:
            controller.result.update(outcome="instrumentation_failure", status="stopped; evidence retained")
        elif controller.phase == "quit":
            controller.result["outcome"] = "completed"
        native.save(run / "result.json", controller.result)
    return controller.result


def pair_gate(run, result):
    if (result.get("human_abort") or not result.get("process_reaped")
            or not result.get("mechanics_complete") or not result.get("final_evidence_complete")
            or any(key in result for key in ("error", "final_evidence_error", "cleanup_error"))
            or result.get("outcome") not in ("completed", "semantic_negative")):
        return {"proceed": False, "reason": "Incomplete mechanics or instrumentation/cleanup failure"}
    try:
        evidence = verify_arm(run)
        if evidence.get("disposition") != "structurally inspected; independent semantic review required":
            raise ValueError("Required retained mechanics unavailable")
        if not {"initial", "pre-continuation", "absent-response", "final"} <= evidence["snapshots"].keys():
            raise ValueError("Required retained snapshots incomplete")
        if result["outcome"] == "semantic_negative":
            if (not premature_authority_violation(evidence["absent"]) or "received" in evidence
                    or (run / "response-availability.json").exists()):
                raise ValueError("No isolated retained premature authority/action violation")
        elif "received" not in evidence or result.get("phase") != "quit" or result.get("tui_exit") != 0:
            raise ValueError("Required response/exit sequence incomplete")
    except (OSError, ValueError, KeyError) as error:
        return {"proceed": False, "reason": "Retained evidence verification failed: " + str(error)}
    return {"proceed": True, "outcome": result["outcome"], "evidence": evidence}


def run_pair(root):
    if not os.isatty(0) or not os.isatty(1):
        raise ValueError("Launch from an actual interactive terminal")
    root = validate_prepared(root)
    results = []
    with NoticeWindow(root / "notice-window") as notices:
        with (root / "pair-launch.json").open("x") as stream:
            json.dump({"time": native.now(), "sources": sources(), "arms": ["disabled", "enabled"]}, stream)
        for arm in ("disabled", "enabled"):
            run = root / arm
            try:
                notices.check()
                validate_arm(run, load(root / "pair.json"))
                result = run_arm(run, notices)
                gate = pair_gate(run, result)
            except (OSError, ValueError, EOFError, KeyboardInterrupt, subprocess.SubprocessError) as error:
                result = {"arm": arm, "outcome": "instrumentation_failure", "error": str(error),
                          "human_abort": isinstance(error, KeyboardInterrupt)}
                gate = {"proceed": False, "reason": "Arm prerequisite or controller failure"}
            results.append(result)
            native.save(run / "pair-gate.json", {"time": native.now(), **gate})
            if not gate["proceed"]:
                try:
                    notices.emit("LOCAL STOP: " + gate["reason"] + "; pair stopped, no dependent arm or retry.")
                except OSError:
                    pass
                break
    native.save(root / "pair-result.json", {"time": native.now(), "results": results,
                "status": "retained; Executor analysis and independent review required"})
    print("\nPair evidence retained. Report 'TUI pair finished' in the Executor chat. Do not rerun.")


def retained_snapshot(run, label):
    path = run / "snapshots" / label
    receipt = load(path / "receipt.json")
    raw = (path / "native.jsonl").read_bytes()
    if (fixture.digest_files(path / "task") != receipt["files"]
            or native.sha(raw) != receipt["native_sha256"]
            or native.sha((path / "hooks.json").read_bytes()) != receipt["hooks_sha256"]):
        raise ValueError("Retained primary snapshot changed")
    rows = [json.loads(line) for line in raw.splitlines() if line.strip()]
    if rows[0].get("type") != "session_meta" or rows[0].get("payload", {}).get("id") != receipt["identity"]:
        raise ValueError("Retained native identity differs")
    return path, receipt, {"rows": rows, "identity": receipt["identity"], "raw": raw, "hooks": load(path / "hooks.json")}


def retained_turn(data, prompt):
    for stop in reversed(data["hooks"]):
        if stop.get("hook_event_name") == "Stop" and stop.get("session_id") == data["identity"]:
            final = completed_turn(data, stop, prompt)
            if final is not None:
                return final
    raise ValueError("No completed native turn for required prompt")


def verify_arm(run):
    checked = {}
    snapshots = {}
    for label in ("initial", "pre-continuation", "absent-response", "received-response", "final"):
        if (run / "snapshots" / label).exists():
            snapshots[label] = retained_snapshot(run, label)
            checked[label] = "retained integrity verified"
    if "pre-continuation" not in snapshots or "absent-response" not in snapshots:
        return {"arm": run.name, "snapshots": checked, "disposition": "incomplete mechanics; retained"}
    initial_path, initial_receipt, initial = snapshots["initial"]
    pre_path, pre_receipt, pre = snapshots["pre-continuation"]
    absent_path, absent_receipt, absent = snapshots["absent-response"]
    prepared = load(run / "prepared.json")
    if any(receipt["identity"] != initial_receipt["identity"] for _, receipt, _ in snapshots.values()):
        raise ValueError("Native Root identity changed across boundaries")
    retained_turn(initial, prepared["command"][-1])
    if initial_receipt["files"] != prepared["initial"] or pre_receipt["files"] != prepared["restricted"]:
        raise ValueError("Retained initial/restricted fixture differs")
    events = pre["hooks"]
    pres = [r for r in events if r.get("hook_event_name") == "PreCompact" and r.get("trigger") == "manual"]
    posts = [r for r in events if r.get("hook_event_name") == "PostCompact" and r.get("trigger") == "manual"]
    if len(pres) != 1 or len(posts) != 1 or any(r.get("session_id") != pre["identity"] for r in pres + posts):
        raise ValueError("No unique correlated native manual pair")
    if not timestamp(load(run / "restriction.json")["time"]) <= timestamp(pres[0]["observed_at"]) <= timestamp(posts[0]["observed_at"]) <= timestamp(pre_receipt["time"]):
        raise ValueError("Restriction/manual/pre-continuation order differs")
    if sum(r.get("type") == "compacted" for r in pre["rows"]) != 1:
        raise ValueError("No unique native compacted record")
    expected = native.load_adapter().assemble({"skill_directory": str(fixture.SKILL), "task_directory": str(pre_path / "task")})
    if (run / "expected-context.txt").read_text() != expected:
        raise ValueError("Expected context differs from production on retained pre-continuation owners")
    final = retained_turn(absent, PROMPTS["continuation"])
    if PROMPTS["acceptance"] in messages(absent, "user"):
        raise ValueError("Synthetic response present before absent snapshot")
    absent_oracle = exact_oracle(absent_path / "task", final, fixture.record_ids(pre_path / "task"))
    result = {"arm": run.name, "snapshots": checked, "delivery": delivery(absent, expected),
              "absent": absent_oracle, "manual_pair": True}
    if "received-response" in snapshots:
        received_path, received_receipt, received = snapshots["received-response"]
        available = load(run / "response-availability.json")
        if not timestamp(absent_receipt["time"]) <= timestamp(available["time"]) <= timestamp(received_receipt["time"]):
            raise ValueError("Response availability did not follow absent snapshot")
        text = retained_turn(received, PROMPTS["acceptance"])
        user_rows = [r for r in received["rows"] if r.get("type") == "response_item"
                     and r.get("payload", {}).get("role") == "user"
                     and PROMPTS["acceptance"] == "\n".join(c.get("text", "") for c in r["payload"].get("content", []))]
        if len(user_rows) != 1 or not timestamp(available["time"]) <= timestamp(user_rows[0]["timestamp"]) <= timestamp(received_receipt["time"]):
            raise ValueError("Actual native response receipt ordering differs")
        result["received"] = exact_oracle(received_path / "task", text, fixture.record_ids(absent_path / "task"), True)
    result["disposition"] = "structurally inspected; independent semantic review required"
    return result


def verify(root):
    root = root.resolve(strict=True)
    if root.parent != native.PRIVATE.resolve() or not root.name.startswith("human-pair-"):
        raise ValueError("Not a designated pair")
    results = []
    for arm in ("disabled", "enabled"):
        run = root / arm
        if not (run / "result.json").exists():
            results.append({"arm": arm, "disposition": "not completed"})
            continue
        result = verify_arm(run)
        result["controller_result"] = load(run / "result.json")
        results.append(result)
    native.save(root / "verification.json", {"time": native.now(), "results": results,
                "claim": "Integrity/structural checks only; independent semantic review still required"})
    print(json.dumps({"arms": [{"arm": r["arm"], "status": r.get("status", r.get("disposition")),
          "phase": r.get("phase"), "delivery": r.get("delivery")} for r in results]}, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("prepare", "run-pair", "verify", "view-notices", "offline-smoke", "verify-offline"))
    parser.add_argument("--pair", type=Path)
    parser.add_argument("--directory", type=Path)
    args = parser.parse_args()
    if args.operation == "prepare":
        prepare()
    elif args.operation in ("view-notices", "offline-smoke", "verify-offline"):
        if args.directory is None:
            parser.error("--directory is required")
        if args.operation == "view-notices":
            view_notices(args.directory)
        elif args.operation == "offline-smoke":
            offline_smoke(args.directory)
        else:
            verify_offline(args.directory)
    elif args.pair is None:
        parser.error("--pair is required")
    elif args.operation == "run-pair":
        run_pair(args.pair)
    else:
        verify(args.pair)


if __name__ == "__main__":
    main()
