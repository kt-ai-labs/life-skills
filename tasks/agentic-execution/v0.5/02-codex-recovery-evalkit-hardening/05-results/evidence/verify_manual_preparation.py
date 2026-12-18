"""Verify the current manual-input preparation without inference or live launch."""

import argparse
import json
import os
from pathlib import Path
import stat
import subprocess

import b02_fixture as fixture
import human_tui as human
import verify_b02 as native

TASK = Path(__file__).resolve().parents[2]
CORRECTION = native.PRIVATE / "manual-input-correction-r01"


def modes(project):
    paths = [project, project / "nested", project / "nested/deep", project / "task-a"]
    paths += list((project / "task-a").rglob("*"))
    return {str(path.relative_to(project)): stat.S_IMODE(path.stat().st_mode) for path in paths}


def verify(pair):
    pair = human.validate_prepared(pair)
    expected = human.load(pair / "expected-fixtures.json")
    assert fixture.digest_files(pair / "expected/project/task-a") == expected["restricted"]
    prompts, permissions, checked = [], [], {}
    for arm in ("disabled", "enabled"):
        run = pair / arm
        prepared = human.load(run / "prepared.json")
        assert prepared["initial"] == expected["initial"]
        assert prepared["restricted"] == expected["restricted"]
        assert prepared["limits"] == {"turns": 8, "phase_seconds": 300, "session_seconds": 1500}
        assert native.sha(Path(prepared["command"][0]).read_bytes()) == human.EXPECTED_BINARY
        text = {name: (run / "prompts" / (name + ".txt")).read_text()
                for name in ("initial", "continuation", "acceptance")}
        assert all(text[name] == value + "\n" for name, value in human.PROMPTS.items())
        prompts.append({name: value.replace(str(run / "project/task-a"), "<TASK>")
                        for name, value in text.items()})
        permissions.append(modes(run / "project"))
        assert all(os.access(path, os.R_OK | os.W_OK | os.X_OK) for path in
                   (run / "project", run / "project/nested/deep", run / "project/task-a"))
        assert not any((run / name).exists() for name in
                       ("launch.json", "process.json", "live-status.json", "result.json",
                        "response-availability.json"))
        assert not native.hook_records(run)
        hooks = human.load(run / "trusted-hooks.json")
        states = human.load(run / "launch-hook-state.json")
        declaration = native.hook_configuration(run, arm == "enabled")
        commands = {hook["command"] for groups in declaration.values()
                    for group in groups for hook in group["hooks"]}
        assert len(hooks) == 5 and {hook["eventName"] for hook in hooks} == {
            "preCompact", "postCompact", "sessionStart", "subagentStart", "stop"}
        assert all(hook["trustStatus"] == "trusted" and hook["command"] in commands
                   and states[hook["key"]] == {"enabled": True, "trusted_hash": hook["currentHash"]}
                   for hook in hooks)
        assert all(value.get("enabled") is False for key, value in states.items()
                   if key not in {hook["key"] for hook in hooks})
        methods = []
        for protocol in run.glob("protocol-*.jsonl"):
            rows = [json.loads(line) for line in protocol.read_text().splitlines()]
            methods += [row["message"]["method"] for row in rows
                        if row["direction"] == "sent" and "method" in row["message"]]
        assert set(methods) == {"initialize", "initialized", "hooks/list"}
        assert all(human.load(run / name)["exit"] == 0
                   for name in ("cli-argument-parse.json", "isolated-config-parse.json"))
        probe = human.load(run / "no-inference-probe.json")
        assert probe["relay_exact"] and probe["exit"] == -15
        assert probe["model_turns"] == probe["keyboard_inputs"] == 0
        assert native.tui_ready(probe["native_ready"])
        assert (run / "no-inference-inputs.jsonl").stat().st_size == 0
        assert (run / "relay-probe-input.bin").read_bytes() == b"LOCAL_NO_INFERENCE_RELAY\n"
        checked[arm] = {"inspected_trusted_hooks": 5, "protocol_methods": sorted(set(methods)),
                        "parse_exits": [0, 0], "native_profile": "Sol High", "relay_exact": True,
                        "startup_only_shutdown_exit": -15, "model_turns": 0, "keyboard_inputs": 0}
    assert prompts[0] == prompts[1]
    assert permissions[0] == permissions[1] == modes(pair / "expected/project")
    assert (pair / "TERMINAL.txt").read_text() == human.terminal_instructions(pair)
    assert not (pair / "pair-launch.json").exists() and not (pair / "notice-window").exists()
    source = Path(human.__file__).read_text()
    assert not hasattr(human, "clipboard")
    assert all(name not in source for name in ("pbcopy", "pbpaste", "Cmd-V"))
    process = subprocess.run(["ps", "-axo", "pid,ppid,command"], check=True,
                             capture_output=True, text=True)
    assert not any(str(pair) in line for line in process.stdout.splitlines())
    baseline = human.load(CORRECTION / "preservation-before.json")
    private = TASK / "private-evidence"
    assert all((private / name).is_file() and native.sha((private / name).read_bytes()) == digest
               for name, digest in baseline.items())
    result = {"time": native.now(), "pair": str(pair), "sources": human.sources(), "arms": checked,
              "prompts": human.PROMPTS, "prompt_characters": {k: len(v) for k, v in human.PROMPTS.items()},
              "normalized_prompts_equal": True, "permissions_equal": True, "clipboard_removed": True,
              "previous_evidence_files_unchanged": len(baseline), "pair_processes": [],
              "model_turns": 0, "live_pair_launched": False,
              "status": "prepared; new attempt authorization AND Human availability required"}
    native.save(CORRECTION / (pair.name + "-verification.json"), result)
    print(json.dumps({key: value for key, value in result.items() if key not in ("sources", "prompts")}, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pair", type=Path, required=True)
    verify(parser.parse_args().pair)
