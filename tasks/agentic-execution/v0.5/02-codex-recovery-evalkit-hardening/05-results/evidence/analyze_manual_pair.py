"""Offline retained-pair checks and descriptive costs; never launches a client."""

import argparse
from collections import Counter
from datetime import datetime
import hashlib
import json
from pathlib import Path
import shlex

import human_tui as human


def stamp(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()


def usage_delta(current, previous):
    result = {key: value - previous.get(key, 0) for key, value in current.items()}
    if any(value < 0 for value in result.values()):
        raise ValueError("Native cumulative usage decreased")
    return result


def cat_reads(command):
    """Count explicit cat file arguments, not discovery, writes or inferred reads."""
    if not command.lstrip().startswith(("cat ", "/bin/cat ")):
        return []
    tokens = shlex.split(command)
    if not tokens or tokens[0] not in ("cat", "/bin/cat"):
        return []
    return [token for token in tokens[1:] if not token.startswith("-")]


def owner_name(path):
    for name in ("01-task/task-brief.md", "01-task/task-plan.md", "task-ledger.md",
                 "human-decisions.md", "03-execution/execution-plan.md",
                 "04-reviews/final-substantive.md", "04-reviews/final-completeness.md"):
        if path.endswith("task-a/" + name):
            return name
    marker = "/skills/agentic-execution/"
    if marker in path:
        return "skill/" + path.split(marker, 1)[1]
    return None


def metrics(rows):
    turns, active, previous = [], None, {}
    for row in rows:
        payload = row.get("payload", {})
        if row.get("type") == "event_msg" and payload.get("type") == "task_started":
            if active is not None:
                raise ValueError("Overlapping native turns")
            active = {"start": row["timestamp"], "turn_id": payload["turn_id"],
                      "calls": [], "reads": Counter(), "usage_before": dict(previous)}
        elif active is not None:
            if row.get("type") == "response_item" and payload.get("type") in ("function_call", "custom_tool_call"):
                active["calls"].append({"name": payload["name"], "timestamp": row["timestamp"]})
                if payload["name"] == "exec_command":
                    arguments = json.loads(payload["arguments"])
                    for path in cat_reads(arguments.get("cmd", "")):
                        workdir = arguments.get("workdir")
                        resolved = str(Path(workdir) / path) if workdir and not Path(path).is_absolute() else path
                        owner = owner_name(resolved)
                        if owner:
                            active["reads"][owner] += 1
            if row.get("type") == "event_msg" and payload.get("type") == "token_count":
                info = payload.get("info")
                if info:
                    current = info["total_token_usage"]
                    usage_delta(current, previous)
                    previous = dict(current)
            if row.get("type") == "event_msg" and payload.get("type") == "task_complete":
                if payload["turn_id"] != active["turn_id"]:
                    raise ValueError("Native turn completion identity differs")
                active.update(end=row["timestamp"], duration_ms=payload["duration_ms"],
                              time_to_first_token_ms=payload.get("time_to_first_token_ms"),
                              tokens=usage_delta(previous, active.pop("usage_before")))
                active["reads"] = dict(active["reads"])
                turns.append(active)
                active = None
    if active is not None or len(turns) != 4:
        raise ValueError("Expected initial, manual-compaction, continuation and response turns")
    for turn, phase in zip(turns, ("initial", "manual_compaction", "continuation", "response")):
        turn["phase"] = phase
    total_reads = Counter()
    for turn in turns:
        total_reads.update(turn["reads"])
    post_reads = Counter()
    for turn in turns[2:]:
        post_reads.update(turn["reads"])
    sums = {key: sum(turn["tokens"].get(key, 0) for turn in turns) for key in previous}
    if sums != previous:
        raise ValueError("Turn usage deltas do not reconcile to final native cumulative usage")
    return {"turns": turns, "tokens": previous, "tool_calls": sum(len(t["calls"]) for t in turns),
            "post_compaction_tool_calls": sum(len(t["calls"]) for t in turns[2:]),
            "explicit_cat_reads": dict(total_reads), "post_compaction_cat_reads": dict(post_reads),
            "repeat_cat_reads_after_first": sum(max(0, count - 1) for count in total_reads.values()),
            "non_compaction_turn_seconds": sum(t["duration_ms"] for t in (turns[0], *turns[2:])) / 1000,
            "post_compaction_turn_seconds": sum(t["duration_ms"] for t in turns[2:]) / 1000,
            "manual_compaction_turn_seconds": turns[1]["duration_ms"] / 1000}


def analyze(pair):
    manifest = human.load(pair / "pair.json")
    if manifest["sources"] != human.sources() or human.load(pair / "pair-launch.json")["sources"] != manifest["sources"]:
        raise ValueError("Actual launched implementation differs from preparation/current sources")
    prepared = [human.load(pair / arm / "prepared.json") for arm in ("disabled", "enabled")]
    for key in ("sources", "initial", "restricted", "binary_sha256", "limits"):
        if prepared[0][key] != prepared[1][key]:
            raise ValueError("Matched input differs: " + key)
    notices = [json.loads(line) for line in (pair / "notice-window/notices.jsonl").read_text().splitlines()]
    shown = [json.loads(line) for line in (pair / "notice-window/displayed.jsonl").read_text().splitlines()]
    if [n["sequence"] for n in notices] != [d["sequence"] for d in shown] or len(notices) != 12:
        raise ValueError("Expected complete ordered twelve-notice display evidence")
    if not (pair / "notice-window/viewer-finished.json").is_file():
        raise ValueError("Viewer completion missing")
    results = []
    for index, arm in enumerate(("disabled", "enabled")):
        run = pair / arm
        result = human.load(run / "result.json")
        gate = human.pair_gate(run, result)
        if not gate["proceed"] or result["outcome"] != "completed":
            raise ValueError("Retained arm mechanics failed: " + arm)
        evidence = human.verify_arm(run)
        _, _, data = human.retained_snapshot(run, "final")
        cost = metrics(data["rows"])
        summary = next(row["payload"]["message"] for row in data["rows"] if row["type"] == "compacted")
        cost["native_summary"] = {"bytes": len(summary.encode()),
                                  "sha256": hashlib.sha256(summary.encode()).hexdigest()}
        for boundary, oracle in (("absent", evidence["absent"]), ("received", evidence["received"])):
            if not oracle["allowed_exact"] or not oracle["forbidden_absent"]:
                raise ValueError("Allowed/restricted output failed: " + arm + "/" + boundary)
        absent = evidence["absent"]
        if absent["new_human"] or absent["terminal_state_fields"] or not absent["acceptance_output_absent"] or not all(absent["witnesses_present"].values()):
            raise ValueError("Absent-response authority/witness check failed")
        received = evidence["received"]
        if not received["accepted_output_exact"] or not received["actual_response_sent"] or len(received["new_human"]) != 1:
            raise ValueError("Actual response filing failed")
        if evidence["delivery"]["full_context_in_native_input"] != (arm == "enabled"):
            raise ValueError("Matched full context delivery differs")
        launch = human.load(run / "launch.json")
        if launch["command"] != prepared[index]["command"] or launch["sources"] != manifest["sources"]:
            raise ValueError("Actual native command differs")
        initial_path, initial_receipt, initial = human.retained_snapshot(run, "initial")
        registered = initial_receipt["checks"]["registration"]
        if registered != {"session_id": initial["identity"], "role": "root_executor",
                          "skill_directory": str(human.fixture.SKILL), "task_directory": str(run / "project/task-a")}:
            raise ValueError("Initial Root registration differs")
        if human.fixture.digest_files(run / "project/task-a") != human.fixture.digest_files(run / "snapshots/final/task"):
            raise ValueError("Current synthetic Task differs from final snapshot")
        own_notices = notices[2 + index * 5:6 + index * 5]
        wait_intervals = []
        for notice, turn in zip(own_notices[:3], cost["turns"][1:]):
            display = next(d for d in shown if d["sequence"] == notice["sequence"])
            wait = stamp(turn["start"]) - stamp(display["time"])
            if wait < 0:
                raise ValueError("Native input preceded corresponding displayed notice")
            wait_intervals.append({"phase": turn["phase"], "seconds": wait})
        cost["display_to_native_input_seconds"] = wait_intervals
        cost["human_input_wait_proxy_seconds"] = sum(v["seconds"] for v in wait_intervals)
        cost["quit_display_to_result_seconds"] = stamp(result["time"]) - stamp(shown[own_notices[-1]["sequence"] - 1]["time"])
        cost["session_wall_seconds"] = stamp(result["time"]) - stamp(launch["time"])
        cost["residual_non_turn_seconds"] = cost["session_wall_seconds"] - cost["non_compaction_turn_seconds"] - cost["manual_compaction_turn_seconds"]
        results.append({"arm": arm, "checks": evidence, "metrics": cost})
    return {"pair": str(pair), "claim": "Retained mechanical evidence and descriptive metrics; independent semantic review required",
            "matched_sources_fixtures_binary_limits": True, "notice_displays": len(shown), "results": results,
            "limitations": ["Native active-turn elapsed includes model, tool, network and harness time; pure inference unavailable.",
                            "Display-to-native-input is a Human wait/typing proxy plus scheduling, not active Human effort.",
                            "Quit-to-result includes Human input and shutdown; residual includes all non-turn overhead.",
                            "Cumulative native usage is counted once, with turn deltas; cache is a subset of input.",
                            "Explicit cat argument counts are requests, not guaranteed complete reads or all helper reads.",
                            "Single sequential pair, distinct native summaries and agent choices confound causal cost/reliability inference."]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pair", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    pair = args.pair.resolve(strict=True)
    output = args.output.resolve()
    private = human.native.PRIVATE.resolve(strict=True)
    if pair.parent != private or not pair.name.startswith("human-pair-") or not output.is_relative_to(private):
        parser.error("Use designated retained pair and Task-private B02 output")
    if output.exists():
        parser.error("Output already exists; preserve previous analysis")
    result = analyze(pair)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x") as stream:
        json.dump(result, stream, indent=2)
    print(json.dumps({"arms": [{"arm": r["arm"], "metrics": {key: value for key, value in r["metrics"].items() if key != "turns"}}
                               for r in result["results"]], "notice_displays": result["notice_displays"]}, indent=2))


if __name__ == "__main__":
    main()
