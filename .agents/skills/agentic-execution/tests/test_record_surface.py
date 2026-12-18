"""Remaining record contracts, isolated pointer changes and direct Task Context."""

import json
import datetime as dt
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
from common import context, records, storage, timing

POINTER = "- **Phase:** Definition\n- **Focus:** Fictional scope\n- **Next:** Read request\n"
RISK = "#### Risk\n\nFictional result could be invalid.\n\n#### Trigger\n\nA synthetic check fails.\n\n#### Response\n\nStop dependent work; this example grants no authority.\n"
AD = "#### Decision\n\nUse synthetic input.\n\n#### Rationale\n\nA fictional bounded test.\n"


class RecordSurfaceTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        records.initialize(self.root, "ledger", POINTER)

    def command(self, relative, *args, content="", expected=0, environment=None):
        process = subprocess.run([sys.executable, str(SCRIPTS / relative), str(self.root), *args],
                                 input=content.encode(), capture_output=True, cwd=self.root, env=environment)
        self.assertEqual(process.returncode, expected, process.stdout + process.stderr)
        self.assertFalse(process.stderr)
        return json.loads(process.stdout)

    def test_agentic_cli_and_required_rationale(self):
        self.command("agentic-decisions/init.py")
        args = ("--title", "Synthetic choice", "--time-kind", "now", "--phase", "Definition", "--scope", "O01")
        receipt = self.command("agentic-decisions/append.py", *args, content=AD)
        self.assertEqual(receipt["record"]["id"], "AD001")
        self.command("agentic-decisions/append.py", *args, content="#### Decision\n\nIncomplete\n", expected=1)
        self.assertEqual(len(self.command("agentic-decisions/read.py", "--all")["records"]), 1)

    def test_record_titles_cannot_silently_change_their_atx_boundary(self):
        for kind, spec in records.SPECS.items():
            with self.subTest(kind=kind):
                if kind not in ("ledger", "observations"):
                    records.initialize(self.root, kind)
                path = self.root / spec[3]
                before = path.read_bytes() if path.exists() else None
                fields = {**timing.capture("now"), "Actor": "Human (fictional)",
                          "Scope": "O01", "Disposition": "supplied (fictional)",
                          "Phase": "Definition", "Status": "applicable"}
                content = (AD.replace("#### Rationale", "#### Basis") if kind == "human"
                           else AD if kind == "agentic" else RISK if kind == "risk"
                           else "Fictional content.\n")
                with self.assertRaises(storage.RecordError):
                    records.add(self.root, kind, "Literal title #", content, fields,
                                create=kind == "observations")
                self.assertEqual(path.read_bytes() if path.exists() else None, before)
                if kind == "observations":
                    self.assertFalse(path.parent.exists())
                added = records.add(self.root, kind, "Literal title #1", content, fields,
                                    create=kind == "observations")
                self.assertEqual(added["record"]["title"], "Literal title #1")
                if kind == "risk":
                    before = path.read_bytes()
                    with self.assertRaises(storage.RecordError):
                        records.update_risk(self.root, "RT001", "Changed title ###", RISK,
                                            {"Scope": "O01", "Status": "resolved"},
                                            added["record"]["version"])
                    self.assertEqual(path.read_bytes(), before)

    def test_risk_region_version_and_unrelated_record_preservation(self):
        self.command("risk-tripwires/init.py")
        args = ("--title", "Synthetic risk", "--scope", "O01", "--status", "applicable")
        receipt = self.command("risk-tripwires/add.py", *args, content=RISK)
        token = receipt["record"]["version"]
        second = self.command("risk-tripwires/add.py", *args, content=RISK)["record"]["markdown"]
        changed = self.command("risk-tripwires/update.py", "RT001", *args, "--expected-version", token, content=RISK.replace("invalid", "inconclusive"))
        self.assertEqual(changed["status"], "updated")
        self.assertEqual(self.command("risk-tripwires/read.py", "RT002")["records"][0]["markdown"], second)
        before = (self.root / "risk-tripwires.md").read_bytes()
        self.command("risk-tripwires/update.py", "RT001", *args, "--expected-version", token, content=RISK, expected=1)
        self.assertEqual((self.root / "risk-tripwires.md").read_bytes(), before)
        self.assertNotIn("Time", changed["record"]["metadata"])
        failure = self.command("risk-tripwires/update.py", "RT999", *args, "--expected-version", token, content=RISK, expected=1)
        self.assertEqual(failure["error"]["code"], "unknown_id")
        self.assertEqual((self.root / "risk-tripwires.md").read_bytes(), before)

    def test_all_collections_preserve_history_and_extend_ids_without_using_prose_references(self):
        for kind, spec in records.SPECS.items():
            with self.subTest(kind=kind):
                prefix, _, _, filename, _, _ = spec
                if kind not in ("ledger", "observations"):
                    records.initialize(self.root, kind)
                semantic = AD.replace("#### Rationale", "#### Basis") if kind == "human" else AD if kind == "agentic" else RISK if kind == "risk" else "Fictional prose reference to " + prefix + "5000.\n"
                metadata = {"Actor": "Human (fictional)", "Scope": "O01", "Disposition": "supplied (fictional)",
                            "Phase": "Definition", "Status": "applicable"}
                fields = {name: metadata[name] for name in spec[4] if name != "Recorded At"}
                if kind in ("ledger", "human", "agentic"):
                    fields.update(timing.capture("now"))
                first = records.add(self.root, kind, "Fictional first record", semantic, fields, create=kind == "observations")
                path = self.root / filename
                before = path.read_bytes()
                second = records.add(self.root, kind, "Fictional later disposition", semantic, fields)
                self.assertEqual((first["record"]["id"], second["record"]["id"]), (prefix + "001", prefix + "002"))
                self.assertTrue(path.read_bytes().startswith(before))
                self.assertTrue(second["verification"]["history_bytes_preserved"])
                path.write_bytes(before.replace(("### " + prefix + "001").encode(), ("### " + prefix + "999").encode()).replace(b"\n", b"\r\n"))
                preserved = path.read_bytes()
                grown = records.add(self.root, kind, "Fictional next record", semantic, fields)
                self.assertEqual(grown["record"]["id"], prefix + "1000")
                self.assertTrue(path.read_bytes().startswith(preserved))
                self.assertNotIn(b"\n", path.read_bytes().replace(b"\r\n", b""))

    def test_middle_risk_update_preserves_independent_bytes_and_utf8_cli_output(self):
        path = self.root / "risk-tripwires.md"
        for newline in (b"\n", b"\r\n"):
            def encode(text):
                return text.encode("utf-8").replace(b"\n", newline)
            prefix = encode("# Risk Tripwires\n\nPreamble: caf\u00e9\n\n## Risks\n\n### RT001 | First\n\n- **Scope:** O01\n- **Status:** applicable\n\n" + RISK + "\n")
            selected = encode("### RT002 | \u65e5\u672c\u8a9e\n\n- **Scope:** O02\n- **Status:** applicable\n\n" + RISK)
            suffix = encode("\n\n### RT003 | Last\n\n- **Scope:** O03\n- **Status:** applicable\n\n" + RISK + "\n")
            path.write_bytes(prefix + selected + suffix)
            environment = {**os.environ, "PYTHONIOENCODING": "cp1252"}
            current = self.command("risk-tripwires/read.py", "RT002", environment=environment)["records"][0]
            self.assertEqual(current["markdown"].encode("utf-8"), selected)
            listing = self.command("risk-tripwires/read.py", "--list", environment=environment)
            self.assertEqual(listing["records"][1]["title"], "\u65e5\u672c\u8a9e")
            receipt = self.command("risk-tripwires/update.py", "RT002", "--title", "Revised", "--scope", "O02", "--status", "resolved",
                                   "--expected-version", current["version"], content=RISK, environment=environment)
            self.assertEqual(path.read_bytes(), prefix + receipt["record"]["markdown"].encode("utf-8") + suffix)
            before = path.read_bytes()
            same = self.command("risk-tripwires/update.py", "RT002", "--title", "Revised", "--scope", "O02", "--status", "resolved",
                                "--expected-version", receipt["record"]["version"], content=RISK)
            self.assertEqual(same["status"], "unchanged")
            self.assertEqual(path.read_bytes(), before)

    def test_cli_rejects_history_outside_collection_before_allocating_or_writing(self):
        commands = {
            "ledger": ("ledger/append.py", ("--time-kind", "now"), "Fictional event.\n"),
            "human": ("human-decisions/append.py", ("--time-kind", "now", "--actor", "Human (fictional)",
                       "--scope", "O01", "--disposition", "supplied (fictional)"), AD.replace("#### Rationale", "#### Basis")),
            "agentic": ("agentic-decisions/append.py", ("--time-kind", "now", "--phase", "Definition", "--scope", "O01"), AD),
            "risk": ("risk-tripwires/add.py", ("--scope", "O01", "--status", "applicable"), RISK),
            "observations": ("observations/append.py", ("--create",), "Fictional observation.\n"),
        }
        for kind, spec in records.SPECS.items():
            prefix, title, marker, filename, _, _ = spec
            identity = prefix + "001"
            preambles = (
                f"### {identity} | Fictional historical record",
                f"1. {identity} | Fictional historical record",
                f"{identity} \u2014 Fictional historical record",
                f"**{identity}** | Fictional historical record",
                f"- - {identity} | Fictional historical record",
                f"- `{identity}` | Fictional historical record",
                f"- [x] _{identity}_ | Fictional historical record",
                f"| {identity} | Fictional historical record |",
                f"| Time | ID | Record |\n| --- | --- | --- |\n| 2026-01-15 | {identity} | Fictional history |",
            )
            path = self.root / filename
            path.parent.mkdir(exist_ok=True)
            command, args, semantic = commands[kind]
            for newline in (b"\n", b"\r\n"):
                for preamble in preambles:
                    with self.subTest(kind=kind, newline=newline, preamble=preamble):
                        recovery = "## Current Recovery Pointer\n\n" + POINTER + "\n" if kind == "ledger" else ""
                        before = (f"# {title}\n\n{preamble}\n\n{recovery}## {marker}\n").encode().replace(b"\n", newline)
                        path.write_bytes(before)
                        result = self.command(command, "--title", "Fictional new record", *args, content=semantic, expected=1)
                        self.assertEqual(result["error"]["code"], "invalid_structure")
                        self.assertEqual(result["error"]["write_state"], "not_written")
                        self.assertNotIn("candidate", result["error"])
                        self.assertNotIn("record", result)
                        self.assertEqual(path.read_bytes(), before)
                        self.assertEqual(list(path.parent.glob(".ae-*")), [])

    def test_preamble_prose_references_and_balanced_fenced_examples_are_not_history(self):
        for kind, spec in records.SPECS.items():
            prefix, title, marker, filename, _, _ = spec
            for newline in (b"\n", b"\r\n"):
                with self.subTest(kind=kind, newline=newline):
                    reference = prefix + "999"
                    preamble = (f"See {reference} in another record.\n\n- See `{reference}` for context.\n\n"
                                f"See the supplied decision\n  {reference} before continuing.\n\n"
                                f"See `{reference} | {prefix}998` for context.\n\n"
                                f"```markdown\n### {reference} | Fictional example\n- - {reference} | Example\n```\n\n"
                                f"~~~markdown\n| Example | {reference} |\n~~~\n\n")
                    recovery = "## Current Recovery Pointer\n\n" + POINTER + "\n" if kind == "ledger" else ""
                    before = (f"# {title}\n\n{preamble}{recovery}## {marker}\n").encode().replace(b"\n", newline)
                    path = self.root / filename
                    path.parent.mkdir(exist_ok=True)
                    path.write_bytes(before)
                    fields = {**timing.capture("now"), "Actor": "Human (fictional)", "Scope": "O01",
                              "Disposition": "supplied (fictional)", "Phase": "Definition", "Status": "applicable"}
                    semantic = AD.replace("#### Rationale", "#### Basis") if kind == "human" else AD if kind == "agentic" else RISK if kind == "risk" else "Fictional new record.\n"
                    receipt = records.add(self.root, kind, "Fictional new record", semantic, fields)
                    self.assertEqual(receipt["record"]["id"], prefix + "001")
                    self.assertTrue(receipt["verification"]["history_bytes_preserved"])
                    self.assertTrue(path.read_bytes().startswith(before))
                    self.assertEqual(records.read(self.root, kind, last=1)["records"][0]["id"], prefix + "001")

    def test_actual_prettier_wrapped_pointer_references_remain_readable_and_mutable(self):
        pointer = POINTER.replace("Read request", "Read the supplied decision HD001 before continuing.")
        source = ("# Task Ledger\n\n## Current Recovery Pointer\n\n" + pointer + "\n## Events\n").encode()
        prettier = SCRIPTS.parents[5] / "node_modules/prettier/bin/prettier.cjs"
        formatted = subprocess.run(["node", str(prettier), "--parser", "markdown", "--prose-wrap", "always", "--print-width", "40"],
                                   input=source, capture_output=True, check=True).stdout
        self.assertIn(b"\n  HD001 before continuing.", formatted)
        path = self.root / "task-ledger.md"
        for newline in (b"\n", b"\r\n"):
            with self.subTest(newline=newline):
                before = formatted.replace(b"\n", newline)
                path.write_bytes(before)
                self.assertIn("HD001", self.command("ledger/read.py", "--pointer")["markdown"])
                receipt = self.command("ledger/append.py", "--title", "Fictional event", "--time-kind", "now", content="Fictional event.\n")
                self.assertEqual(receipt["record"]["id"], "LE001")
                self.assertTrue(path.read_bytes().startswith(before))
                self.assertEqual(self.command("ledger/read.py", "--all")["records"][0]["id"], "LE001")
                self.command("ledger/pointer-set.py", content=pointer.replace("continuing", "resuming"))
                self.assertEqual(self.command("ledger/read.py", "--all")["records"][0]["id"], "LE001")

    def test_observation_create_is_explicit_complete_and_not_repair(self):
        args = ("--title", "Fictional note")
        self.command("observations/append.py", *args, content="Observed synthetic behavior.\n", expected=1)
        self.assertFalse((self.root / "99-observability").exists())
        self.command("observations/append.py", *args, "--create", content="", expected=1)
        self.assertFalse((self.root / "99-observability").exists())
        first = self.command("observations/append.py", *args, "--create", content="Observed synthetic behavior.\n")
        self.assertEqual(first["record"]["id"], "OBS001")
        self.assertEqual(timing.precision(first["record"]["metadata"]["Recorded At"]), "full")
        self.assertNotIn("Time Basis", first["record"]["metadata"])
        self.command("observations/append.py", *args, content="Second paragraph.\n\nDetails.\n")
        self.assertEqual(len(self.command("observations/read.py", "--all")["records"]), 2)
        path = self.root / "99-observability/observations.md"
        path.write_bytes(b"")
        self.command("observations/append.py", *args, "--create", content="Example.\n", expected=1)
        self.assertEqual(path.read_bytes(), b"")

    def test_pointer_set_never_changes_history_or_adds_events(self):
        for index in range(67):
            records.add(self.root, "ledger", "Synthetic event", f"Event {index}\n", timing.capture("now"))
        path = self.root / "task-ledger.md"
        before = path.read_bytes().split(b"## Events")[1]
        self.command("ledger/pointer-set.py", content=POINTER.replace("Read request", "Wait for the actual pending reviewer"))
        self.assertEqual(path.read_bytes().split(b"## Events")[1], before)
        self.assertEqual([r["id"] for r in records.read(self.root, "ledger", last=2)["records"]], ["LE066", "LE067"])
        self.command("ledger/pointer-set.py", content=POINTER + "- **History:** Not permitted\n", expected=1)
        self.assertEqual(path.read_bytes().split(b"## Events")[1], before)

    def test_pointer_noop_and_replacement_failure(self):
        self.assertEqual(records.set_pointer(self.root, POINTER)["status"], "unchanged")
        path = self.root / "task-ledger.md"
        original = path.read_bytes()
        with patch("common.storage.os.replace", side_effect=OSError("injected")):
            with self.assertRaises(storage.RecordError) as error:
                records.set_pointer(self.root, POINTER.replace("Read request", "Define scope"))
        self.assertEqual(error.exception.write_state, "uncertain")
        self.assertEqual(path.read_bytes(), original)
        self.assertEqual(list(self.root.glob(".ae-*")), [])

    def test_context_partial_missing_draft_and_invalid_sources(self):
        result = self.command("task/context.py")
        self.assertEqual(result["coverage"], "partial")
        self.assertEqual(result["items"]["brief"]["status"], "missing")
        self.assertNotIn("LE001", result["items"]["pointer"]["markdown"])
        folder = self.root / "01-task"
        folder.mkdir()
        (folder / "task-brief.md").write_text("# Task Brief\n\n- **Status:** Draft\n\n## Problem\n\nFictional\n")
        (folder / "task-plan.md").write_text("# Task Plan\n\nDraft\n")
        before = {p: p.read_bytes() for p in self.root.rglob("*.md")}
        with patch("subprocess.run", side_effect=AssertionError("Context must not invoke Git")):
            result = context.context(self.root)
        self.assertEqual(result["coverage"], "complete")
        self.assertFalse(result["atomic_snapshot"])
        self.assertEqual(result["authority"], "not_evaluated")
        self.assertIn("Draft", result["items"]["brief"]["markdown"])
        self.assertEqual(before, {p: p.read_bytes() for p in self.root.rglob("*.md")})
        (folder / "task-plan.md").write_bytes(b"# Incorrect\n")
        result = self.command("task/context.py", expected=1)
        self.assertEqual(result["items"]["plan"]["status"], "error")
        self.assertEqual(result["items"]["brief"]["status"], "read")

    def test_context_authorized_mappings_and_argument_errors(self):
        alternate = self.root / "mapped.md"
        alternate.write_text("# Task Brief\n\nMapped fictional content\n")
        result = self.command("task/context.py", "--brief-path", str(alternate))
        self.assertEqual(result["items"]["brief"]["artifact"], "mapped.md")
        self.command("task/context.py", "--unknown", expected=1)

    def test_disappearance_during_read_is_conflict_not_missing_or_new_history(self):
        path = self.root / "99-observability/observations.md"
        records.add(self.root, "observations", "Note", "Fictional note\n", {}, create=True)
        original_check = storage.check
        def disappear(snapshot, expected=None):
            if snapshot.path == path:
                path.unlink()
            return original_check(snapshot, expected)
        with patch("common.storage.check", side_effect=disappear):
            with self.assertRaises(storage.RecordError) as error:
                records.add(self.root, "observations", "Next", "Another note\n", {}, create=True)
        self.assertEqual(error.exception.code, "conflict")
        self.assertFalse(path.exists())
        path = self.root / "task-ledger.md"
        with patch("common.storage.check", side_effect=disappear):
            result = context.context(self.root)
        self.assertEqual(result["status"], "error")
        self.assertEqual(result["items"]["pointer"]["error"]["code"], "conflict")

    def test_context_rejects_concatenated_document_roots(self):
        path = self.root / "brief.md"
        path.write_text("# Task Brief\n\n## Problem\n\nFirst\n\n# Task Brief\n\n## Problem\n\nSecond\n")
        result = self.command("task/context.py", "--brief-path", str(path), expected=1)
        self.assertEqual(result["items"]["brief"]["error"]["code"], "invalid_structure")

    def test_observation_timestamp_is_captured_after_delayed_input(self):
        process = subprocess.Popen([sys.executable, str(SCRIPTS / "observations/append.py"), str(self.root),
                                    "--title", "Delayed synthetic note", "--create"],
                                   stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.addCleanup(lambda: process.kill() if process.poll() is None else None)
        time.sleep(1.2)
        supplied = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
        stdout, stderr = process.communicate(b"Synthetic delayed input.\n", timeout=10)
        self.assertEqual(process.returncode, 0, stdout + stderr)
        actual = dt.datetime.strptime(json.loads(stdout)["record"]["metadata"]["Recorded At"], timing.FULL).replace(tzinfo=dt.timezone.utc)
        self.assertGreaterEqual(actual, supplied)

    def test_prettier_all_remaining_records_pointer_and_mutations(self):
        records.initialize(self.root, "agentic")
        records.initialize(self.root, "risk")
        records.add(self.root, "agentic", "Choice", AD, {**timing.capture("now"), "Phase": "Definition", "Scope": "O01"})
        records.add(self.root, "risk", "Risk", RISK, {"Scope": "O01", "Status": "applicable"})
        records.add(self.root, "observations", "Note", "A paragraph.\n\n- __Context:__ Synthetic.\n", {"Recorded At": timing.capture("now")["Time"]}, create=True)
        prettier = SCRIPTS.parents[5] / "node_modules/prettier/bin/prettier.cjs"
        for kind in ("agentic", "risk", "observations", "ledger"):
            path = self.root / records.SPECS[kind][3]
            output = subprocess.run(["node", str(prettier), "--parser", "markdown", "--prose-wrap", "always", "--print-width", "40"],
                                    input=path.read_bytes(), capture_output=True, check=True).stdout
            path.write_bytes(output)
            selected = records.read(self.root, kind, all_records=True)
            if kind == "risk":
                records.update_risk(self.root, "RT001", "Updated risk", RISK, {"Scope": "O01", "Status": "resolved"}, selected["records"][0]["version"])
            elif kind == "ledger":
                records.set_pointer(self.root, POINTER)
            else:
                records.add(self.root, kind, "Next", AD if kind == "agentic" else "Another note.\n",
                            {**timing.capture("now"), "Phase": "Definition", "Scope": "O01"} if kind == "agentic" else {"Recorded At": timing.capture("now")["Time"]})


if __name__ == "__main__":
    unittest.main()
