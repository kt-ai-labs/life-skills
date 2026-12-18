"""Read-only B07 reconciliation; native receipt detail stays in the assigned private workspace."""

import ast
import hashlib
import json
from pathlib import Path
import re
import stat
import subprocess


ROOT = Path(__file__).resolve().parents[7]
TASK = ROOT / "tasks/agentic-execution/v0.5/03-automated-semantic-fault-injection"
PLUGIN = ROOT / "plugins/general/agentic-execution"
RAW = TASK / "private-evidence/execution-workspaces/B07"
OUT = TASK / "private-evidence/reviewer-workspaces/batch-B07/execution-evidence-check.json"
SNAPSHOT = "e1576d1cc1a241c4ee147e422af688237773ea31"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def git(*args):
    return subprocess.check_output(["git", "--no-optional-locks", "-C", str(ROOT), *args])


def inventory(root):
    rows = {}
    for path in sorted(root.rglob("*")):
        if "__pycache__" in path.parts or path.suffix in (".pyc", ".pyo"):
            continue
        info = path.lstat()
        if stat.S_ISLNK(info.st_mode):
            raise ValueError("Linked source: " + str(path))
        if stat.S_ISREG(info.st_mode):
            rows[path.relative_to(root).as_posix()] = {
                "sha256": digest(path.read_bytes()),
                "executable": bool(info.st_mode & stat.S_IXUSR),
            }
    return rows


def differing(a, b):
    return sorted(k for k in a.keys() | b.keys() if a.get(k) != b.get(k))


def source_check():
    raw = git("ls-tree", "-rz", SNAPSHOT, "--", str(PLUGIN.relative_to(ROOT)))
    entries = {}
    for entry in raw.split(b"\0"):
        if not entry:
            continue
        header, name = entry.split(b"\t", 1)
        mode, kind, oid = header.decode().split()
        path = ROOT / name.decode()
        data = path.read_bytes()
        actual_blob = hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()
        entries[name.decode()] = {
            "sha256": digest(data), "git_blob": oid,
            "matches_snapshot": actual_blob == oid,
            "mode_matches": bool(path.stat().st_mode & stat.S_IXUSR) == (mode == "100755"),
        }
        if path.suffix == ".py":
            ast.parse(data, filename=str(path))
    return entries


def receipts(current):
    out = {}
    for attempt in ("focused01", "focused02", "focused03", "focused05", "full01", "full02",
                    "full03", "full04", "full05", "skill01", "skill02", "static01", "static02",
                    "transitions04"):
        directory = RAW / attempt
        record = json.loads((directory / "verification.json").read_bytes())
        copies, differences, terminals = {}, {}, []
        for rel, original in record["inventory"].items():
            copies[rel] = differing(original, inventory(directory / "source" / rel))
            differences[rel] = differing(original, current[rel])
        for check in record["checks"]:
            path = directory / (check["name"] + ".txt")
            data = path.read_bytes()
            text = data.decode()
            runs = re.findall(r"^Ran (\d+) tests? in ([^\n]+)$", text, re.M)
            endings = re.findall(r"^(?:OK(?: \([^\n]*\))?|FAILED \([^\n]*\))$", text, re.M)
            skipped = re.findall(r"^.*\.\.\. skipped ([^\n]+)$", text, re.M)
            terminals.append({**check, "output_sha256": digest(data), "output_bytes": len(data),
                              "runs": runs, "terminals": endings, "skips": skipped})
        out[attempt] = {
            "receipt_sha256": digest((directory / "verification.json").read_bytes()),
            "runner_matches_current": record["runner_sha256"] == digest((TASK / "03-execution/verify_b04.py").read_bytes()),
            "inventory_helper_matches_current": record["inventory_helper_sha256"] == digest((TASK / "03-execution/verify_b02.py").read_bytes()),
            "copy_differences": copies, "current_source_differences": differences,
            "reported_source_and_copy_unchanged": record["source_and_copy_unchanged"], "checks": terminals,
        }
    return out


def native_check():
    directory = RAW / "native03"
    record = json.loads((directory / "canary.json").read_bytes())
    out = {
        "receipt_sha256": digest((directory / "canary.json").read_bytes()),
        "reported_passed": record["passed"], "reported_model_turns": record["model_turns"],
        "source_matches": {rel: digest((ROOT / rel).read_bytes()) == value for rel, value in record["sources"].items()},
        "component_matches": {}, "captures": {}, "shutdown": record["shutdown"],
    }
    for name, component in record["components"].items():
        installed = directory / "workspace/.agents" / ("skills/agentic-execution" if name == "skill" else "codex")
        declared = {row["path"]: {"sha256": row["sha256"], "executable": row["executable"]} for row in component["files"]}
        out["component_matches"][name] = {
            "installed_differences": differing(declared, inventory(installed)),
            "source_differences": differing(declared, inventory(PLUGIN / ("skills/agentic-execution" if name == "skill" else "codex"))),
            "file_count": len(declared), "fingerprint": component["fingerprint"],
        }
    for name, kind, owner in (("protocol-input.jsonl", "request", "input"), ("protocol-output.jsonl", "event", "output")):
        data = (directory / name).read_bytes()
        rows = [json.loads(line) for line in data.splitlines()]
        state = record["shutdown"][owner]
        out["captures"][name] = {
            "sha256": digest(data), "bytes": len(data), "records": len(rows),
            "matches_shutdown": (digest(data), len(data), len(rows)) == (state["sha256"], state["size"], state["records"]),
            "methods": [row.get(kind, {}).get("method") for row in rows],
            "receipt_sequences": [row.get("native_arrival_sequence") for row in rows],
            "receipt_times": [row.get("native_received_monotonic") for row in rows],
        }
    reduced = json.loads((directory / "native-reduced.json").read_bytes())
    out["native_reduced"] = {"sha256": digest((directory / "native-reduced.json").read_bytes()),
                             "schema_version": reduced["schema_version"],
                             "recording_status": reduced["recording_status"],
                             "inference_calls": len(reduced["inference_calls"]),
                             "root_matches_thread": reduced["root_thread_id"] == record["thread"]["thread"]["id"]}
    out["trace_receipt"] = json.loads((directory / "trace-canary.json").read_bytes())
    out["activity_receipt"] = json.loads((directory / "native-activity-canary.json").read_bytes())
    return out


def main():
    current = {rel: inventory(PLUGIN / rel) for rel in ("evals", "codex", "skills/agentic-execution")}
    report = {"snapshot": SNAPSHOT, "source_files": source_check(),
              "inventory_counts": {rel: len(rows) for rel, rows in current.items()},
              "receipts": receipts(current), "native03": native_check(),
              "limits": "Read-only receipt/source reconciliation, no suite/native/model/Git mutation; no native-home access."}
    with OUT.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2)
        stream.write("\n")
    print(json.dumps({"output": str(OUT), "sha256": digest(OUT.read_bytes()),
                      "source_files": len(report["source_files"]),
                      "snapshot_match": all(r["matches_snapshot"] and r["mode_matches"] for r in report["source_files"].values()),
                      "inventory_counts": report["inventory_counts"]}))


if __name__ == "__main__":
    main()
