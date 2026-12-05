"""Synthetic record operations, persistence failures and formatter compatibility."""

import json
import io
import datetime as dt
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
from common import records, storage, timing
from common.cli import execute

POINTER = "- **Phase:** Definition\n- **Focus:** Establish fictional scope\n- **Next:** Read the supplied request\n"
HUMAN = "#### Decision\n\nUse fictional data only.\n\n#### Basis\n\nSupplied synthetic instruction HD example, not real authorization.\n"
FIELDS = {"Time": "2026-12-04 12:00:00Z", "Time Basis": "captured"}


class RecordCliTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="record-tests-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        records.initialize(self.root, "ledger", POINTER)

    def command(self, relative, *args, content="", expected=0):
        process = subprocess.run([sys.executable, str(SCRIPTS / relative), str(self.root), *args],
                                 input=content.encode() if isinstance(content, str) else content, capture_output=True, cwd=self.root)
        self.assertEqual(process.returncode, expected, process.stderr.decode() + process.stdout.decode())
        self.assertFalse(process.stderr)
        return json.loads(process.stdout)

    def event(self, content="Fictional event.\n", title="Event"):
        return records.add(self.root, "ledger", title, content, FIELDS)

    def test_event_receipt_is_actual_persisted_record(self):
        original = (self.root / "task-ledger.md").read_bytes()
        receipt = self.event("Two lines with `literal $VALUE`.\n\nSecond paragraph.\n")
        self.assertEqual(receipt["record"]["id"], "LE001")
        after = (self.root / "task-ledger.md").read_bytes()
        self.assertTrue(after.startswith(original))
        self.assertIn(receipt["record"]["markdown"].encode(), after)
        self.assertEqual(receipt["record"]["metadata"], FIELDS)
        self.assertEqual(receipt["verification"], {"read_back_matched": True, "history_bytes_preserved": True})
        self.assertNotIn("authorized", receipt)

    def test_explicit_initialization_never_accepts_existing_contents(self):
        for value in (b"", b"unrelated\n", b"# Task Ledger\n"):
            path = self.root / "alternate.md"
            path.write_bytes(value)
            with self.assertRaises(storage.RecordError) as error:
                records.initialize(self.root, "human", override=path)
            self.assertEqual(error.exception.write_state, "not_written")
            self.assertEqual(path.read_bytes(), value)

    def test_missing_append_does_not_initialize(self):
        with self.assertRaises(FileNotFoundError):
            records.add(self.root, "human", "Instruction", HUMAN, {**FIELDS, "Actor": "Human", "Scope": "O01", "Disposition": "supplied"})
        self.assertFalse((self.root / "human-decisions.md").exists())

    def test_human_metadata_and_required_semantic_blocks(self):
        self.command("human-decisions/init.py")
        receipt = self.command("human-decisions/append.py", "--title", "Fictional instruction", "--time-kind", "captured",
                               "--timestamp", FIELDS["Time"], "--actor", "Human", "--scope", "O01", "--disposition", "supplied", content=HUMAN)
        self.assertEqual(receipt["record"]["id"], "HD001")
        self.assertEqual(receipt["record"]["metadata"]["Disposition"], "supplied")
        before = (self.root / "human-decisions.md").read_bytes()
        failure = self.command("human-decisions/append.py", "--title", "Missing basis", "--time-kind", "now", "--actor", "Human",
                               "--scope", "O01", "--disposition", "supplied", content="#### Decision\n\nExample.\n", expected=1)
        self.assertEqual(failure["error"]["write_state"], "not_written")
        self.assertEqual((self.root / "human-decisions.md").read_bytes(), before)

    def test_selective_reads_are_ordered_and_explicitly_partial(self):
        for index in range(3):
            self.event(title=f"Event {index}")
        selected = self.command("ledger/read.py", "LE003", "LE001")
        self.assertEqual([r["id"] for r in selected["records"]], ["LE001", "LE003"])
        self.assertFalse(selected["coverage"]["full_collection"])
        self.assertEqual(self.command("ledger/read.py", "--last", "1")["records"][0]["id"], "LE003")
        listing = self.command("ledger/read.py", "--list")
        self.assertNotIn("markdown", listing["records"][0])
        self.assertEqual(len(self.command("ledger/read.py", "--all")["records"]), 3)
        self.command("ledger/read.py", "LE004", expected=1)
        self.command("ledger/read.py", "LE001", "LE001", expected=1)
        self.command("ledger/read.py", "--last", "0", expected=1)
        self.command("ledger/read.py", expected=1)
        self.command("ledger/read.py", "--pointer", "--all", expected=1)

    def test_argument_errors_are_json(self):
        failure = self.command("ledger/append.py", "--title", "Missing time", content="Example\n", expected=1)
        self.assertEqual(failure["error"]["code"], "invalid_arguments")
        self.assertEqual(failure["error"]["write_state"], "not_written")

    def test_code_fences_do_not_create_record_boundaries(self):
        content = "Fictional command example:\n\n```markdown\n### LE999 | Not a record\n## Events\n```\n"
        self.event(content)
        self.assertEqual(len(self.command("ledger/read.py", "--all")["records"]), 1)
        for content in ("### LE002 | Injection\n", "## Events\n", "```\nunterminated\n", "Setext\n---\n"):
            with self.assertRaises(ValueError):
                self.event(content)

    def test_duplicate_gap_and_partial_tail_fail_before_write(self):
        self.event()
        path = self.root / "task-ledger.md"
        original = path.read_bytes()
        for value in (original + original[original.index(b"### LE001"):], original.replace(b"LE001", b"LE002") + original[original.index(b"### LE001"):], original[:-1]):
            path.write_bytes(value)
            with self.assertRaises(ValueError):
                self.event()
            self.assertEqual(path.read_bytes(), value)
        path.write_bytes(original)
        second = self.event()
        path.write_bytes(path.read_bytes().replace(b"LE002", b"LE003"))
        with self.assertRaises(ValueError):
            self.event()
        self.assertEqual(second["record"]["id"], "LE002")

    def test_crlf_is_preserved(self):
        path = self.root / "task-ledger.md"
        path.write_bytes(path.read_bytes().replace(b"\n", b"\r\n"))
        receipt = self.event()
        self.assertIn("\r\n", receipt["record"]["markdown"])
        self.assertNotIn(b"\n", path.read_bytes().replace(b"\r\n", b""))

    def test_hardbreak_spaces_are_in_actual_receipt(self):
        receipt = self.event("A hard break.  \nSecond line.  \n")
        self.assertTrue(receipt["record"]["markdown"].endswith("Second line.  \n"))

    def test_invalid_encoding_and_line_endings_fail_without_writing(self):
        path = self.root / "task-ledger.md"
        before = path.read_bytes()
        for data in (before.replace(b"\n", b"\r\n", 1), before + b"\xff\n", before + b"bare\rCR\n"):
            with self.subTest(data=data):
                path.write_bytes(data)
                with self.assertRaises(ValueError):
                    self.event()
                self.assertEqual(path.read_bytes(), data)
        path.write_bytes(before)
        for content in (b"\xff", b"\x00"):
            failure = self.command("ledger/append.py", "--title", "Invalid content", "--time-kind", "now",
                                   content=content, expected=1)
            self.assertEqual(failure["error"]["write_state"], "not_written")
            self.assertEqual(path.read_bytes(), before)

    def test_symlink_and_hardlink_targets_are_rejected(self):
        original = self.root / "task-ledger.md"
        alternate = self.root / "linked.md"
        alternate.symlink_to(original)
        with self.assertRaises(storage.RecordError):
            records.add(self.root, "ledger", "Event", "Example\n", FIELDS, alternate)
        alternate.unlink()
        os.link(original, alternate)
        with self.assertRaises(storage.RecordError):
            self.event()

    def test_readonly_file_is_not_bypassed(self):
        path = self.root / "task-ledger.md"
        before = path.read_bytes()
        path.chmod(0o400)
        self.addCleanup(path.chmod, 0o600)
        with self.assertRaises(storage.RecordError) as error:
            self.event()
        self.assertEqual(error.exception.write_state, "not_written")
        with self.assertRaises(storage.RecordError) as error:
            records.set_pointer(self.root, POINTER.replace("Read the supplied request", "Define scope"))
        self.assertEqual(error.exception.write_state, "not_written")
        self.assertEqual(path.read_bytes(), before)

    def test_after_write_failure_is_uncertain_without_retry(self):
        with patch("common.storage.os.fsync", side_effect=OSError("injected")):
            with self.assertRaises(storage.RecordError) as error:
                self.event()
        self.assertEqual(error.exception.write_state, "uncertain")
        self.assertEqual(len(records.read(self.root, "ledger", all_records=True)["records"]), 1)

    def test_uncertain_error_returns_artifact_and_unverified_candidate(self):
        output = io.BytesIO()
        with patch("common.storage.os.fsync", side_effect=OSError("injected")), patch("common.cli.sys.stdout") as stdout:
            stdout.buffer = output
            self.assertEqual(execute("append", lambda: self.event()), 1)
        result = json.loads(output.getvalue())
        self.assertEqual(result["artifact"], "task-ledger.md")
        self.assertEqual(result["error"]["write_state"], "uncertain")
        self.assertEqual(result["error"]["candidate"], {"id": "LE001", "verified": False})

    def test_empty_supplied_timestamp_is_rejected_without_writing(self):
        path = self.root / "task-ledger.md"
        before = path.read_bytes()
        for kind in ("captured", "historical", "observed"):
            self.command("ledger/append.py", "--title", "Invalid time", "--time-kind", kind,
                         "--timestamp", "", content="Example\n", expected=1)
            self.assertEqual(path.read_bytes(), before)

    def test_html_and_short_or_empty_heading_escapes_are_rejected(self):
        for content in ("<!--\n", "<div>\n", "<script\n", "Heading\n=\n", "Heading\n-\n", "Text\n\n###\n", "####\n"):
            with self.subTest(content=content), self.assertRaises(ValueError):
                self.event(content)

    def test_unicode_line_separator_is_not_single_line_metadata(self):
        with self.assertRaises(ValueError):
            self.event(title="First\u2028Second")

    @unittest.skipUnless(sys.platform == "darwin", "requires actual macOS ACL and xattr APIs")
    def test_native_acl_and_extended_metadata_are_not_lost_on_replace(self):
        acl_path = self.root / "acl-target.md"
        acl_path.write_bytes(b"original\n")
        acl_path.chmod(0o700)
        subprocess.run(["/bin/chmod", "+a", "everyone deny execute", str(acl_path)], check=True, capture_output=True)
        acl = storage.security(acl_path)
        with self.assertRaises(storage.RecordError):
            storage.replace(storage.load(acl_path), b"replacement\n")
        self.assertEqual(storage.security(acl_path), acl)
        self.assertEqual(acl_path.read_bytes(), b"original\n")
        xattr_path = self.root / "xattr-target.md"
        xattr_path.write_bytes(b"original\n")
        subprocess.run(["/usr/bin/xattr", "-w", "org.life-skills.synthetic", "fictional", str(xattr_path)], check=True, capture_output=True)
        self.assertTrue(storage.extended_attributes(xattr_path))
        with self.assertRaises(storage.RecordError):
            storage.replace(storage.load(xattr_path), b"replacement\n")
        self.assertEqual(xattr_path.read_bytes(), b"original\n")
        self.assertTrue(storage.extended_attributes(xattr_path))
        self.assertEqual(list(self.root.glob(".ae-*")), [])

    def test_plain_replacement_preserves_mode_and_content(self):
        path = self.root / "plain.md"
        path.write_bytes(b"original\n")
        path.chmod(0o640)
        storage.replace(storage.load(path), b"replacement\n")
        self.assertEqual(path.read_bytes(), b"replacement\n")
        self.assertEqual(path.stat().st_mode & 0o777, 0o640)
        self.assertEqual(list(self.root.glob(".ae-*")), [])

    def test_target_and_temporary_extended_metadata_reject_replacement(self):
        path = self.root / "task-ledger.md"
        before = path.read_bytes()
        for target in (path.name, ".ae-"):
            with self.subTest(target=target), patch("common.storage.extended_attributes",
                    side_effect=lambda candidate: ["synthetic.metadata"] if candidate.name.startswith(target) else []):
                with self.assertRaises(storage.RecordError) as error:
                    records.set_pointer(self.root, POINTER.replace("Read the supplied request", "Define scope"))
            self.assertEqual(error.exception.code, "unsupported_metadata")
            self.assertEqual(error.exception.write_state, "not_written")
            self.assertEqual(path.read_bytes(), before)
            self.assertEqual(list(self.root.glob(".ae-*")), [])

    def test_metadata_inspection_and_temporary_fsync_failures_preserve_original(self):
        path = self.root / "task-ledger.md"
        before = path.read_bytes()
        for target in (path.name, ".ae-"):
            def unavailable(candidate):
                if candidate.name.startswith(target):
                    raise storage.RecordError("synthetic inspection failure", "unsupported_metadata")
                return []
            with self.subTest(target=target), patch("common.storage.extended_attributes", side_effect=unavailable):
                with self.assertRaises(storage.RecordError) as error:
                    records.set_pointer(self.root, POINTER.replace("Read the supplied request", "Define scope"))
            self.assertEqual(error.exception.write_state, "not_written")
            self.assertEqual(path.read_bytes(), before)
            self.assertEqual(list(self.root.glob(".ae-*")), [])
        with patch("common.storage.os.fsync", side_effect=OSError("synthetic temporary fsync failure")):
            with self.assertRaises(storage.RecordError) as error:
                records.set_pointer(self.root, POINTER.replace("Read the supplied request", "Define scope"))
        self.assertEqual(error.exception.write_state, "not_written")
        self.assertEqual(path.read_bytes(), before)
        self.assertEqual(list(self.root.glob(".ae-*")), [])

    def test_post_replace_inode_change_is_uncertain_without_retry(self):
        path = self.root / "task-ledger.md"
        backup = self.root / "replaced.md"
        replace = os.replace
        def competing_replace(source, destination):
            replace(source, destination)
            replace(destination, backup)
            destination.write_bytes(backup.read_bytes())
        with patch("common.storage.os.replace", side_effect=competing_replace) as operation:
            with self.assertRaises(storage.RecordError) as error:
                records.set_pointer(self.root, POINTER.replace("Read the supplied request", "Define scope"))
        self.assertEqual(operation.call_count, 1)
        self.assertEqual(error.exception.code, "conflict")
        self.assertEqual(error.exception.write_state, "uncertain")
        self.assertEqual(path.read_bytes(), backup.read_bytes())
        self.assertIn(b"Define scope", path.read_bytes())
        self.assertEqual(list(self.root.glob(".ae-*")), [])

    def test_interrupted_init_preserves_partial_evidence(self):
        path = self.root / "human-decisions.md"
        with patch("common.storage.os.fsync", side_effect=OSError("injected")):
            with self.assertRaises(storage.RecordError) as error:
                records.initialize(self.root, "human")
        self.assertEqual(error.exception.write_state, "uncertain")
        self.assertTrue(path.exists())
        with self.assertRaises(storage.RecordError):
            records.initialize(self.root, "human")

    def test_readback_mismatch_does_not_claim_success(self):
        original_check = storage.check
        def mismatch(snapshot, expected=None):
            if expected is not None:
                raise storage.RecordError("injected post-write mismatch", "conflict")
            return original_check(snapshot, expected)
        with patch("common.storage.check", side_effect=mismatch):
            with self.assertRaises(storage.RecordError) as error:
                self.event()
        self.assertEqual(error.exception.write_state, "uncertain")

    def test_snapshot_change_is_detected_before_mutation(self):
        snapshot = storage.load(self.root / "task-ledger.md")
        snapshot.path.write_bytes(snapshot.data + b"\n")
        with self.assertRaises(storage.RecordError) as error:
            storage.append(snapshot, b"unwanted\n")
        self.assertEqual(error.exception.write_state, "not_written")
        self.assertNotIn(b"unwanted", snapshot.path.read_bytes())
        snapshot = storage.load(snapshot.path)
        backup = snapshot.path.with_suffix(".old")
        snapshot.path.rename(backup)
        snapshot.path.write_bytes(snapshot.data)
        with self.assertRaises(storage.RecordError) as error:
            storage.append(snapshot, b"unwanted\n")
        self.assertEqual(error.exception.write_state, "not_written")
        self.assertEqual(snapshot.path.read_bytes(), snapshot.data)
        self.assertEqual(backup.read_bytes(), snapshot.data)

    def test_timestamp_modes_and_partial_provenance(self):
        self.assertEqual(timing.capture("captured", FIELDS["Time"]), FIELDS)
        self.assertEqual(timing.capture("historical", "unknown", "source unavailable")["Time"], "unknown")
        self.assertEqual(timing.capture("observed")["Time Basis"], "observed")
        self.assertEqual(timing.capture("observed", FIELDS["Time"])["Time"], FIELDS["Time"])
        before = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
        current = timing.capture("now")["Time"]
        after = dt.datetime.now(dt.timezone.utc)
        self.assertTrue(before <= dt.datetime.strptime(current, timing.FULL).replace(tzinfo=dt.timezone.utc) <= after)
        for value in ("2026-01-15 09:00Z", "2026-01-15", "2026-01", "2026", "unknown"):
            result = timing.capture("historical", value, "synthetic source precision")
            receipt = records.add(self.root, "ledger", "Historical fixture", "Fictional event.\n", result)
            self.assertEqual(receipt["record"]["metadata"], result)
        for args in (("now", FIELDS["Time"]), ("captured",), ("historical", "2026"), ("captured", "2026"), ("historical", "2026-02-31", "example")):
            with self.assertRaises(ValueError):
                timing.capture(*args)

    def test_ascii_timestamps_are_required_in_input_and_stored_history(self):
        path = self.root / "task-ledger.md"
        self.event()
        before = path.read_bytes()
        for value in ("２０２６-12-04 12:00:00Z", "2026-12-04 1١:00:00Z",
                      "2026-12-04 12:0١:00Z", "2026-12-04 12:00:0١Z"):
            with self.subTest(value=value):
                self.command("ledger/append.py", "--title", "Invalid time", "--time-kind", "captured",
                             "--timestamp", value, content="Fictional event.\n", expected=1)
                self.assertEqual(path.read_bytes(), before)
                corrupt = before.replace(FIELDS["Time"].encode(), value.encode())
                path.write_bytes(corrupt)
                with self.assertRaises(ValueError):
                    self.event()
                self.assertEqual(path.read_bytes(), corrupt)
                path.write_bytes(before)

    def test_pointer_requires_bounded_named_fields(self):
        for content in ("- **Phase:** Definition\n", POINTER + "- **History:** A recap\n", POINTER + "A recap\n", POINTER + "- **Pending:** " + "word " * 160):
            with self.assertRaises(ValueError):
                records.pointer(content)

    @unittest.skipUnless(sys.platform == "darwin", "requires actual macOS/zsh")
    def test_literal_shell_stdin_and_spaced_unicode_task_path(self):
        task = self.root / "fictional space \u00e9"
        task.mkdir()
        records.initialize(task, "ledger", POINTER)
        sentinel = self.root / "unexpected-command"
        content = f"Literal $(touch {sentinel}), `touch {sentinel}`, $VALUE and quotes.\n"
        args = [sys.executable, str(SCRIPTS / "ledger/append.py"), str(task), "--title", "Literal input", "--time-kind", "now"]
        process = subprocess.run(["/bin/zsh", "-c", shlex.join(args) + " <<'RECORD'\n" + content + "RECORD\n"], capture_output=True, cwd=self.root)
        self.assertEqual(process.returncode, 0, process.stdout + process.stderr)
        self.assertFalse(sentinel.exists())
        self.assertIn(content, json.loads(process.stdout)["record"]["markdown"])

    def test_prettier_then_read_then_append(self):
        prettier = SCRIPTS.parents[5] / "node_modules/prettier/bin/prettier.cjs"
        self.assertTrue(prettier.exists(), "use the repository's existing Prettier")
        self.event("A paragraph long enough to wrap while preserving its meaning and the next record boundary.\n")
        self.command("human-decisions/init.py")
        fields = {**FIELDS, "Actor": "Human", "Scope": "Fictional Objective with a long description", "Disposition": "supplied"}
        records.add(self.root, "human", "Fictional source", HUMAN, fields)
        for kind, filename in (("ledger", "task-ledger.md"), ("human", "human-decisions.md")):
            path = self.root / filename
            formatted = subprocess.run(["node", str(prettier), "--parser", "markdown", "--prose-wrap", "always", "--print-width", "40"],
                                       input=path.read_bytes(), capture_output=True, check=True).stdout
            path.write_bytes(formatted)
            self.assertEqual(records.read(self.root, kind, all_records=True)["records"][0]["id"], "LE001" if kind == "ledger" else "HD001")
            receipt = records.add(self.root, kind, "After formatting", "Example\n" if kind == "ledger" else HUMAN,
                                  FIELDS if kind == "ledger" else fields)
            self.assertEqual(receipt["record"]["id"], "LE002" if kind == "ledger" else "HD002")

    def test_formatted_semantic_metadata_bullets_and_rules_remain_content(self):
        prettier = SCRIPTS.parents[5] / "node_modules/prettier/bin/prettier.cjs"
        for content in ("- __Outcome:__ Done.\n", "Paragraph\n\n- - -\n", "Paragraph\n\n* * *\n"):
            self.event(content)
        path = self.root / "task-ledger.md"
        formatted = subprocess.run(["node", str(prettier), "--parser", "markdown"], input=path.read_bytes(),
                                   capture_output=True, check=True).stdout
        path.write_bytes(formatted)
        payload = records.read(self.root, "ledger", all_records=True)
        self.assertEqual(len(payload["records"]), 3)
        self.assertNotIn("Outcome", payload["records"][0]["metadata"])
        self.assertIn("**Outcome:** Done", payload["records"][0]["markdown"])
        self.assertEqual(self.event()["record"]["id"], "LE004")


if __name__ == "__main__":
    unittest.main()
