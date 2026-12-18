"""Independent existing-source and planning-premise checks, not B03 implementation."""

import hashlib
import inspect
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path.cwd().resolve()
WORKSPACE = Path(__file__).resolve().parent
TASK = "tasks/agentic-execution/v0.5/01-simplify-verified-outcomes"
PACKAGE = "plugins/general/agentic-execution/skills/agentic-execution"
INSTALLED = ".agents/skills/agentic-execution"
SNAPSHOT = "4de56d7a1c85a422c1a3f30e59181b7c290f924c"
PIN = "99bc92ff02bd5da78ea4dcb134dd99d0cef0df83"
DEFINITION = "87cf4a7d5d94129b5fdbede54663e2eb483d285a"
B02 = "6066ac705f0a87eaa741361beb83653b649fd267"
sys.dont_write_bytecode = True
os.environ.update(PYTHONDONTWRITEBYTECODE="1", NODE_DISABLE_COMPILE_CACHE="1",
                  TMPDIR=str(WORKSPACE))
sys.path.insert(0, str(ROOT / PACKAGE / "scripts"))
from common import documents, records, storage
from common.markdown import Markdown, metadata


def command(*arguments, data=None):
    return subprocess.run(arguments, input=data, capture_output=True, check=True,
                          cwd=ROOT, env=os.environ).stdout


def git(*arguments):
    return command("git", "--no-optional-locks", *arguments)


def blob(revision, path):
    return git("show", revision + ":" + path)


def source_identity(revision, prefix):
    entries = git("ls-tree", "-r", "-z", revision, "--", prefix).split(b"\0")
    count = 0
    for entry in filter(None, entries):
        header, name = entry.split(b"\t", 1)
        _, kind, expected = header.split()
        assert kind == b"blob"
        data = (ROOT / os.fsdecode(name)).read_bytes()
        actual = hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()
        assert actual.encode() == expected, os.fsdecode(name)
        count += 1
    assert count
    return count


def check_definition_and_histories():
    section_count = 0
    for kind in ("brief", "plan"):
        path = TASK + "/01-task/task-" + kind + ".md"
        old = documents.parse(blob(DEFINITION, path), kind)[0]
        current = documents.parse(blob(SNAPSHOT, path), kind)[0]
        for heading in documents.children(old, old.headings[0]):
            assert old.record(heading) == current.record(current.section(heading.title, 2))
            section_count += 1
    counts = {}
    for kind, filename, prefix, count in (
        ("human", "human-decisions.md", "HD", 20),
        ("agentic", "agentic-decisions.md", "AD", 13),
        ("ledger", "task-ledger.md", "LE", 79),
        ("risk", "risk-tripwires.md", "RT", 3),
    ):
        path = TASK + "/" + filename
        submitted, items, _ = records.parse(blob(SNAPSHOT, path), kind)
        live, live_items, _ = records.parse((ROOT / path).read_bytes(), kind)
        assert list(items) == [f"{prefix}{number:03d}" for number in range(1, count + 1)]
        for identity, item in items.items():
            assert submitted.record(item.heading) == live.record(live_items[identity].heading)
        counts[kind] = count
    path = TASK + "/risk-tripwires.md"
    assert blob(DEFINITION, path) == blob(SNAPSHOT, path)
    assert not git("diff", "--name-only", B02, SNAPSHOT, "--", PACKAGE, INSTALLED,
                   TASK + "/05-results/evidence/B02",
                   TASK + "/04-reviews/02-execution/batches/B02-planning-r01.md",
                   TASK + "/04-reviews/02-execution/batches/B02-execution-r01.md")
    return {"unchanged_definition_sections": section_count, "submitted_histories": counts,
            "unchanged_risks_and_preserved_B02": True}


def check_plan():
    data = blob(SNAPSHOT, TASK + "/03-execution/execution-plan.md")
    doc = Markdown(data)
    assert [(h.title, h.start) for h in doc.headings if h.level == 1] == [("Execution Plan", 0)]
    current = doc.section("Current Batch", 2)
    batch = doc.section("B03 | Bounded Canonical Record Operations and Retrieval", 3)
    assert current.body_start <= batch.start < current.stop
    steps = [h for h in doc.headings if current.body_start <= h.start < current.stop and h.level == 4]
    assert [h.title.split(" | ")[0] for h in steps] == ["E07", "E08", "E09"]
    statuses = {h.title.split(" | ")[0]: metadata(doc.content(h))[0]["Status"] for h in steps}
    assert set(statuses.values()) == {"Not started."}
    token = storage.digest(data[current.start:current.end])
    unrelated = data.replace(b"B04 | Explicit Decision Relationships", b"B04 | Provisional Decision Relationships")
    moved = Markdown(unrelated).section("Current Batch", 2)
    assert storage.digest(unrelated[moved.start:moved.end]) == token
    selected = data.replace(b"E07 | Support Request Append", b"E07 | Test Request Append", 1)
    moved = Markdown(selected).section("Current Batch", 2)
    assert storage.digest(selected[moved.start:moved.end]) != token
    try:
        documents.parse(data, "plan")
    except storage.RecordError as error:
        assert error.code == "invalid_structure"
    else:
        raise AssertionError("Existing strategic-Plan parser unexpectedly accepts Execution Plan")
    return {"batch": "B03", "steps": statuses, "addressed_token_substrate": True,
            "existing_strategic_plan_API_is_not_execution_plan_API": True}


def check_record_payloads():
    assert "contains" not in inspect.signature(records.read).parameters
    assert "request" not in records.SPECS
    fields = {"Time": "2026-12-04 12:00:00Z", "Time Basis": "captured"}
    literal = "$VALUE .* [x] $(fictional) `literal`"
    pointer = "- **Phase:** Definition\n- **Focus:** Synthetic fixture\n- **Next:** Read fixture\n"
    for newline in (b"\n", b"\r\n"):
        with tempfile.TemporaryDirectory(prefix="baseline-", dir=WORKSPACE) as directory:
            root = Path(directory)
            records.initialize(root, "ledger", pointer)
            path = root / "task-ledger.md"
            path.write_bytes(path.read_bytes().replace(b"\n", newline))
            before = path.read_bytes()
            first = records.add(root, "ledger", "Title " + literal,
                                "Body " + literal + "\n\n```markdown\n### LE999 | Fenced only\n```\n", fields)
            assert path.read_bytes().startswith(before)
            records.add(root, "ledger", "Nonmatching synthetic record", "Other content.\n", fields)
            full = records.read(root, "ledger", all_records=True)
            ordered = records.read(root, "ledger", identities=("LE002", "LE001"))
            compact = records.read(root, "ledger", listing=True)
            assert [item["id"] for item in ordered["records"]] == ["LE001", "LE002"]
            assert full["records"][0]["markdown"] == first["record"]["markdown"]
            assert literal in full["records"][0]["markdown"] and "LE999" in full["records"][0]["markdown"]
            assert fields["Time"] in full["records"][0]["markdown"]
            assert full["coverage"]["full_collection"] and not compact["coverage"]["full_collection"]
            assert all("markdown" not in item for item in compact["records"])
            assert compact["records"][0]["metadata"] == fields
            path.write_bytes(path.read_bytes()[:-1])
            try:
                records.read(root, "ledger", identities=("LE001",))
            except storage.RecordError as error:
                assert error.code == "invalid_structure"
            else:
                raise AssertionError("Selected read bypassed malformed later history")
    return {"LF_CRLF_full_compact_order_literals_fences_metadata": True,
            "malformed_history_blocks_selected_read": True, "literal_selector_not_yet_supported": True}


def check_formatting():
    prettier = ROOT / "node_modules/prettier/bin/prettier.cjs"
    count = 0
    for relative in ("01-task/request.md", "03-execution/execution-plan.md"):
        data = blob(SNAPSHOT, TASK + "/" + relative)
        headings = [(h.level, h.title) for h in Markdown(data).headings]
        for ending in ("lf", "crlf"):
            formatted = command("node", str(prettier), "--parser", "markdown", "--prose-wrap", "always",
                                "--print-width", "40", "--end-of-line", ending, data=data)
            assert [(h.level, h.title) for h in Markdown(formatted).headings] == headings
            count += 1
    return {"read_only_prettier_operations": count,
            "request_execution_plan_LF_CRLF_heading_boundaries": True,
            "python": sys.version.split()[0], "node": command("node", "--version").decode().strip(),
            "prettier": command("node", str(prettier), "--version").decode().strip()}


result = {"status": "passed", "submission": SNAPSHOT, "governing_revision": PIN,
          "source_files": {"installed": source_identity(PIN, INSTALLED),
                           "canonical": source_identity(SNAPSHOT, PACKAGE)},
          "prerequisites": check_definition_and_histories(), "current_plan": check_plan(),
          "record_baseline": check_record_payloads(), "formatting": check_formatting(),
          "limits": ["No E07-E09 implementation or Execution Acceptance",
                     "No full-suite rerun, empirical trial, native-backend or remote verification"]}
output = (json.dumps(result, indent=2, sort_keys=True) + "\n").encode()
destination = WORKSPACE / "planning-r01-checks.json"
with destination.open("xb") as stream:
    stream.write(output)
    stream.flush()
    os.fsync(stream.fileno())
assert destination.read_bytes() == output
sys.stdout.buffer.write(output)
print("result_sha256=" + hashlib.sha256(output).hexdigest())
