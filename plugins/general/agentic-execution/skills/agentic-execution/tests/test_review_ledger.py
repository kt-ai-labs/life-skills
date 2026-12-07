"""Synthetic workspace/record/recovery checks, not installed-agent enforcement."""

import datetime as dt
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
from common import records, review, storage, timing
from common.cli import execute

POINTER = ("- **Assignment:** fictional Task Ledger assignment\n"
           "- **Round:** B01-planning-r01\n"
           "- **Submitted Versions:** fictional-v1\n"
           "- **Focus:** Check primary outputs\n"
           "- **Next:** Verify dependent result\n")
IDENTITY = {"Task": "fictional", "Role": "combined-execution-batch", "Scope": "B01",
            "Lineage": "reviewer-01", "Skill Revision": "fictional-pinned-revision"}


class ReviewLedgerTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="synthetic-review-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.workspace_root = self.root / "04-reviews/reviewer-workspaces"
        self.workspace_root.mkdir(parents=True)
        self.workspace = Path(review.allocate(self.workspace_root, IDENTITY["Role"], "B01", "reviewer-01")["artifact"])
        records.initialize(self.workspace, "review", POINTER, identity=IDENTITY)
        self.path = self.workspace / "review-ledger.md"

    def command(self, relative, *args, content="", expected=0, root=None):
        process = subprocess.run([sys.executable, str(SCRIPTS / relative), str(root or self.workspace), *args],
                                 input=content.encode() if isinstance(content, str) else content,
                                 capture_output=True, cwd=self.root)
        self.assertEqual(process.returncode, expected, process.stdout + process.stderr)
        self.assertFalse(process.stderr)
        return json.loads(process.stdout)

    def event(self, content="Synthetic check only; no actual review.\n", round_id="B01-planning-r01", version="fictional-v1"):
        return records.add(self.workspace, "review", "Material synthetic check", content,
                           {**timing.capture("now"), "Round": round_id, "Submitted Versions": version})

    def test_all_roles_allocation_identity_and_cycle_batch_separation(self):
        cases = [("discovery-batch", "C01", "C01-discovery"),
                 ("discovery-batch", "C02", "C02-discovery"),
                 ("final-task-definition", "C01", "final-task-definition"),
                 ("final-task-definition", "C02", "C02-final-task-definition"),
                 ("combined-execution-batch", "B02", "batch-B02"),
                 ("final-substantive", "Task", "final-substantive"),
                 ("final-completeness", "Task", "final-completeness")]
        for role, scope, name in cases:
            with self.subTest(role=role, scope=scope):
                receipt = self.command("review/workspace.py", "--role", role, "--scope", scope,
                                       "--lineage", "reviewer-01", root=self.workspace_root)
                workspace = Path(receipt["artifact"])
                self.assertEqual(workspace.name, name)
                self.assertEqual(list(workspace.iterdir()), [])
                self.assertEqual(receipt["boundary"], "helper_path_validation_only")
                identity = {**IDENTITY, "Role": role, "Scope": scope}
                initialized = self.command("review-ledger/init.py", "--task", "fictional", "--role", role,
                                           "--scope", scope, "--lineage", "reviewer-01", "--skill-revision",
                                           identity["Skill Revision"], content=POINTER, root=workspace)
                data = (workspace / "review-ledger.md").read_bytes()
                self.assertEqual(data, initialized["markdown"].encode())
                for key, value in identity.items():
                    self.assertIn(f"- **{key}:** {value}".encode(), data)
                self.assertTrue(initialized["verification"]["exclusive_creation"])
                self.assertEqual(initialized["identity"], identity)
                self.assertEqual(records.read(workspace, "review", only_pointer=True)["identity"], identity)
                self.assertEqual(records.read(workspace, "review", all_records=True)["records"], [])

    def test_retained_rounds_reuse_workspace_fresh_replacement_is_separate(self):
        first = self.event()
        original = self.path.read_bytes()
        self.event("Synthetic Execution check, planning check remains historical.\n", "B01-execution-r01", "fictional-v2")
        self.event("Synthetic correction independently checked.\n", "B01-execution-r02", "fictional-v3")
        self.assertTrue(self.path.read_bytes().startswith(original))
        self.assertEqual(first["record"]["id"], "RE001")
        replacement = Path(review.allocate(self.workspace_root, IDENTITY["Role"], "B01", "reviewer-02")["artifact"])
        self.assertEqual(replacement.name, "batch-B01-reviewer-02")
        records.initialize(replacement, "review", POINTER, identity={**IDENTITY, "Lineage": "reviewer-02"})
        fresh = records.add(replacement, "review", "Fresh primary check", "Synthetic fresh check, not inherited notes.\n",
                            {**timing.capture("now"), "Round": "B01-execution-r03", "Submitted Versions": "fictional-v3"})
        self.assertEqual(fresh["record"]["id"], "RE001")
        self.assertEqual(len(records.read(self.workspace, "review", all_records=True)["records"]), 3)
        with self.assertRaises(storage.RecordError):
            review.allocate(self.workspace_root, IDENTITY["Role"], "B01", "reviewer-01")
        self.assertEqual(sorted(p.name for p in self.workspace_root.iterdir()), ["batch-B01", "batch-B01-reviewer-02"])

    def test_invalid_identity_and_names_never_create_or_mutate(self):
        for role, scope, lineage in [("other", "Task", "reviewer-01"), ("discovery-batch", "B01", "reviewer-01"),
                                     (IDENTITY["Role"], "../B01", "reviewer-01"), ("final-substantive", "C01", "reviewer-01"),
                                     (IDENTITY["Role"], "B01", "reviewer-00"), (IDENTITY["Role"], "B01", "reviewer-1")]:
            with self.subTest(role=role, scope=scope, lineage=lineage), self.assertRaises(ValueError):
                review.allocate(self.workspace_root, role, scope, lineage)
        before = self.path.read_bytes()
        for identity in ({}, {**IDENTITY, "Role": "other"}, {**IDENTITY, "Task": ""}, {**IDENTITY, "Extra": "not allowed"}):
            with self.subTest(identity=identity), self.assertRaises(ValueError):
                records.initialize(self.workspace, "review", POINTER, override="other.md", identity=identity)
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(list(self.workspace.iterdir()), [self.path])

    def test_append_receipt_matches_literal_bytes_and_actual_timestamp(self):
        before = self.path.read_bytes()
        start = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
        receipt = self.command("review-ledger/append.py", "--title", "Literal synthetic check", "--round", "B01-planning-r01",
                               "--submitted-versions", "fictional-v1", "--time-kind", "now",
                               content="Literal `$VALUE`, `$(not-executed)`, quotes and two paragraphs.\n\nFinding F01 unresolved.\n")
        self.assertEqual(receipt["record"]["id"], "RE001")
        timestamp = dt.datetime.strptime(receipt["record"]["metadata"]["Time"], timing.FULL).replace(tzinfo=dt.timezone.utc)
        self.assertLessEqual(start, timestamp)
        self.assertLessEqual(timestamp, dt.datetime.now(dt.timezone.utc))
        self.assertTrue(self.path.read_bytes().startswith(before))
        self.assertIn(receipt["record"]["markdown"].encode(), self.path.read_bytes())
        self.assertTrue(receipt["verification"]["history_bytes_preserved"])
        self.assertNotIn("acceptance", receipt)

    def test_read_selectors_order_coverage_pointer_and_json_errors(self):
        for _ in range(3):
            self.event()
        result = self.command("review-ledger/read.py", "RE003", "RE001")
        self.assertEqual([item["id"] for item in result["records"]], ["RE001", "RE003"])
        self.assertFalse(result["coverage"]["full_collection"])
        self.assertEqual(self.command("review-ledger/read.py", "--last", "1")["records"][0]["id"], "RE003")
        self.assertNotIn("markdown", self.command("review-ledger/read.py", "--list")["records"][0])
        self.assertTrue(self.command("review-ledger/read.py", "--all")["coverage"]["full_collection"])
        self.assertIn("Current Recovery Pointer", self.command("review-ledger/read.py", "--pointer")["markdown"])
        for args in [(), ("--last", "0"), ("RE004",), ("RE001", "RE001"), ("--pointer", "--all")]:
            self.command("review-ledger/read.py", *args, expected=1)
        self.command("review-ledger/append.py", "--title", "Missing fields", content="Synthetic\n", expected=1)

    def test_pointer_is_bounded_and_preserves_exact_history_and_identity_lf_crlf(self):
        self.event("Completed check A; unresolved F01.\n")
        self.event("Correction references RE001; F01 still unresolved.\n")
        baseline = self.path.read_bytes()
        for newline in (b"\n", b"\r\n"):
            self.path.write_bytes(baseline.replace(b"\n", newline))
            before = self.path.read_bytes()
            identity = before[:before.index(b"## Current Recovery Pointer")]
            history = before[before.index(b"## Review Events"):]
            receipt = self.command("review-ledger/pointer-set.py", content=POINTER.replace("Verify dependent result", "Resolve F01") + "- **Blocker:** Missing primary evidence\n")
            after = self.path.read_bytes()
            self.assertEqual(after[:after.index(b"## Current Recovery Pointer")], identity)
            self.assertEqual(after[after.index(b"## Review Events"):], history)
            self.assertTrue(receipt["verification"]["history_bytes_preserved"])
            self.assertNotIn(b"\n", after.replace(newline, b""))
            self.assertEqual(records.set_pointer(self.workspace, POINTER.replace("Verify dependent result", "Resolve F01") + "- **Blocker:** Missing primary evidence\n", kind="review")["status"], "unchanged")
        for value in [POINTER + "- **Phase:** Execution\n", POINTER + "- **Blocker:** " + "word " * 160,
                      POINTER.replace("- **Round:** B01-planning-r01\n", ""), POINTER + "A recap\n", POINTER + "## Escape\n"]:
            before = self.path.read_bytes()
            self.command("review-ledger/pointer-set.py", content=value, expected=1)
            self.assertEqual(self.path.read_bytes(), before)

    def test_review_history_must_start_at_one_and_reject_corruption(self):
        self.event()
        baseline = self.path.read_bytes()
        for data in [baseline.replace(b"RE001", b"RE002"), baseline + baseline[baseline.index(b"### RE001"):],
                     baseline[:-1], baseline.replace(b"## Review Events", b"### RE999 | Outside\n\n## Review Events"),
                     baseline.replace(b"- **Lineage:** reviewer-01", b"- **Lineage:** reviewer-00")]:
            self.path.write_bytes(data)
            with self.assertRaises(ValueError):
                self.event()
            self.assertEqual(self.path.read_bytes(), data)

    def test_heading_injection_and_invalid_body_never_write(self):
        for content in ["### RE002 | Escape\n", "## Review Events\n", "<!-- Hidden\n", "```\nunclosed\n", "", "Bad\rline\n"]:
            before = self.path.read_bytes()
            with self.assertRaises(ValueError):
                self.event(content)
            self.assertEqual(self.path.read_bytes(), before)
        self.event("Fictional literal example:\n\n```markdown\n### RE999 | Example only\n```\n")
        with self.assertRaises(ValueError):
            records.add(self.workspace, "review", "Title #", "Synthetic\n", {**timing.capture("now"), "Round": "r01", "Submitted Versions": "v1"})

    def test_review_ids_extend_past_999_without_gaps_or_recycling(self):
        first = self.event()["record"]["markdown"].encode()
        prefix = self.path.read_bytes().split(b"### RE001")[0]
        history = b"\n".join(first.replace(b"RE001", f"RE{number:03d}".encode()) for number in range(1, 1000))
        self.path.write_bytes(prefix + history)
        before = self.path.read_bytes()
        self.assertEqual(self.event()["record"]["id"], "RE1000")
        self.assertTrue(self.path.read_bytes().startswith(before))

    def test_task_pointer_and_historical_first_id_semantics_are_unchanged(self):
        task_pointer = "- **Phase:** Definition\n- **Focus:** Fictional scope\n- **Next:** Read request\n"
        records.initialize(self.root, "ledger", task_pointer)
        record = records.add(self.root, "ledger", "Synthetic event", "Reference to RE001 is not Review Ledger history.\n", timing.capture("now"))
        path = self.root / "task-ledger.md"
        path.write_bytes(path.read_bytes().replace(b"LE001", b"LE999"))
        self.assertEqual(records.add(self.root, "ledger", "Next synthetic event", "Synthetic\n", timing.capture("now"))["record"]["id"], "LE1000")
        self.assertNotIn("identity", record)
        with self.assertRaises(ValueError):
            records.set_pointer(self.root, POINTER)

    def test_cross_workspace_and_out_of_scope_paths_fail_without_changes(self):
        other = self.workspace_root / "batch-B02"
        other.mkdir()
        outside = other / "review-ledger.md"
        outside.write_bytes(b"Outside fixture\n")
        before = self.path.read_bytes()
        for path in [outside, "../batch-B02/review-ledger.md", "../../task-ledger.md", "C:\\outside.md", "\\\\server\\file",
                     "../review-ledger.md", "review-ledger.md:alternate-stream", "NUL", "CON.md", "LPT1/evidence.md",
                     "CONOUT$", "COM\u00b9.md", "review-ledger.md.", "review-ledger.md ", "wildcard*.md"]:
            failure = self.command("review-ledger/pointer-set.py", "--path", str(path), content=POINTER, expected=1)
            self.assertEqual(failure["error"]["code"], "unsafe_target")
        linked = self.workspace / "linked"
        linked.symlink_to(other, target_is_directory=True)
        self.command("review-ledger/init.py", "--path", "linked/new.md", "--task", "fictional", "--role", IDENTITY["Role"],
                     "--scope", "B01", "--lineage", "reviewer-01", "--skill-revision", "fixture", content=POINTER, expected=1)
        self.assertFalse((other / "new.md").exists())
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(outside.read_bytes(), b"Outside fixture\n")

    def test_relative_mapping_linked_roots_targets_and_hardlinks(self):
        nested = self.workspace / "records"
        nested.mkdir()
        initialized = records.initialize(self.workspace, "review", POINTER, "records/ledger.md", IDENTITY)
        self.assertEqual(initialized["artifact"], "records/ledger.md")
        linked_root = self.root / "linked-workspace"
        linked_root.symlink_to(self.workspace, target_is_directory=True)
        with self.assertRaises(storage.RecordError):
            records.read(linked_root, "review", all_records=True)
        linked_target = self.workspace / "linked.md"
        linked_target.symlink_to(self.path)
        with self.assertRaises(storage.RecordError):
            records.read(self.workspace, "review", override="linked.md", all_records=True)
        hard = self.workspace / "hard.md"
        os.link(self.path, hard)
        with self.assertRaises(storage.RecordError):
            self.event()

    def test_helper_does_not_authenticate_caller_or_confine_other_tools(self):
        # Actual helper limitation: another allowed root argument is not rejected.
        other = self.workspace_root / "batch-B02"
        other.mkdir()
        records.initialize(other, "review", POINTER, identity={**IDENTITY, "Scope": "B02"})
        receipt = records.add(other, "review", "Synthetic boundary demonstration", "No caller authentication.\n",
                              {**timing.capture("now"), "Round": "B02-planning-r01", "Submitted Versions": "fixture"})
        self.assertEqual(receipt["record"]["id"], "RE001")
        self.assertEqual(records.read(self.workspace, "review", all_records=True)["records"], [])

    def test_parent_alias_returns_workspace_relative_receipts(self):
        alias = self.root / "parent-alias"
        alias.symlink_to(self.workspace_root, target_is_directory=True)
        workspace = alias / self.workspace.name
        for selector in ({"only_pointer": True}, {"all_records": True}):
            self.assertEqual(records.read(workspace, "review", **selector)["artifact"], "review-ledger.md")
        receipt = records.add(workspace, "review", "Synthetic alias check", "Fixture only.\n",
                              {**timing.capture("now"), "Round": "synthetic-r01", "Submitted Versions": "fixture"})
        self.assertEqual(receipt["artifact"], "review-ledger.md")

    def test_uncertain_error_locator_does_not_require_root_still_exists(self):
        alias = self.root / "lost-parent-alias"
        alias.symlink_to(self.workspace_root, target_is_directory=True)
        workspace = alias / self.workspace.name
        operation = storage.append
        def interrupted(snapshot, suffix):
            operation(snapshot, suffix)
            alias.unlink()
            raise storage.RecordError("synthetic lost parent mapping after write", write_state="uncertain")
        with patch("common.storage.append", side_effect=interrupted), self.assertRaises(storage.RecordError) as error:
            records.add(workspace, "review", "Synthetic check", "Fixture only.\n",
                        {**timing.capture("now"), "Round": "r01", "Submitted Versions": "fixture"})
        self.assertEqual(error.exception.write_state, "uncertain")
        self.assertEqual(error.exception.candidate_id, "RE001")
        self.assertEqual(error.exception.artifact, "review-ledger.md")
        self.assertEqual(len(records.read(self.workspace, "review", all_records=True)["records"]), 1)

    def test_readonly_target_and_conflicting_append_do_not_write(self):
        before = self.path.read_bytes()
        self.path.chmod(0o400)
        try:
            with self.assertRaises(storage.RecordError) as error:
                self.event()
            self.assertEqual(error.exception.write_state, "not_written")
            with self.assertRaises(storage.RecordError):
                records.set_pointer(self.workspace, POINTER.replace("Verify dependent result", "Resolve F01"), kind="review")
        finally:
            self.path.chmod(0o600)
        self.assertEqual(self.path.read_bytes(), before)
        actual_append = storage.append
        def competing(snapshot, suffix):
            snapshot.path.write_bytes(snapshot.data + b"\n")
            actual_append(snapshot, suffix)
        with patch("common.storage.append", side_effect=competing), self.assertRaises(storage.RecordError) as error:
            self.event()
        self.assertEqual(error.exception.code, "conflict")
        self.assertEqual(error.exception.write_state, "not_written")
        self.assertEqual(self.path.read_bytes(), before + b"\n")

    def test_uncertain_append_receipt_recovers_matching_event_without_duplicate(self):
        output = io.BytesIO()
        with patch("common.storage.os.fsync", side_effect=OSError("synthetic interruption")), patch("common.cli.sys.stdout") as stdout:
            stdout.buffer = output
            self.assertEqual(execute("append", lambda: self.event("Synthetic check A complete; F01 unresolved.\n")), 1)
        failure = json.loads(output.getvalue())
        self.assertEqual(failure["error"]["write_state"], "uncertain")
        self.assertEqual(failure["error"]["candidate"], {"id": "RE001", "verified": False})
        recovered = self.command("review-ledger/read.py", "--all")
        self.assertEqual(len(recovered["records"]), 1)
        self.assertIn("F01 unresolved", recovered["records"][0]["markdown"])
        # Actual-byte reconciliation, not retrying the uncertain check event.
        next_event = self.event("Recovered matching RE001 after synthetic fsync failure; no duplicate check.\n")
        self.assertEqual(next_event["record"]["id"], "RE002")

    def test_partial_init_append_and_temporary_pointer_write_preserve_actual_bytes(self):
        original_fdopen = os.fdopen
        class PartialStream:
            def __init__(self, stream):
                self.stream = stream
            def __enter__(self):
                self.stream.__enter__()
                return self
            def __exit__(self, *args):
                return self.stream.__exit__(*args)
            def __getattr__(self, name):
                return getattr(self.stream, name)
            def write(self, data):
                return self.stream.write(data[:len(data) // 2])
        def partial(fd, mode, *args, **kwargs):
            stream = original_fdopen(fd, mode, *args, **kwargs)
            return PartialStream(stream) if "w" in mode or "+" in mode else stream
        new = self.workspace / "interrupted.md"
        with patch("common.storage.os.fdopen", side_effect=partial), self.assertRaises(storage.RecordError) as error:
            records.initialize(self.workspace, "review", POINTER, "interrupted.md", IDENTITY)
        self.assertEqual(error.exception.write_state, "uncertain")
        partial_init = new.read_bytes()
        self.assertTrue(partial_init)
        with self.assertRaises(ValueError):
            records.initialize(self.workspace, "review", POINTER, "interrupted.md", IDENTITY)
        self.assertEqual(new.read_bytes(), partial_init)
        before = self.path.read_bytes()
        with patch("common.storage.os.fdopen", side_effect=partial), self.assertRaises(storage.RecordError) as error:
            records.set_pointer(self.workspace, POINTER.replace("Verify dependent result", "Resolve F01"), kind="review")
        self.assertEqual(error.exception.write_state, "not_written")
        self.assertEqual(self.path.read_bytes(), before)
        with patch("common.storage.os.fdopen", side_effect=partial), self.assertRaises(storage.RecordError) as error:
            self.event("A substantial synthetic check with evidence and outstanding findings.\n")
        self.assertEqual(error.exception.write_state, "uncertain")
        partial_append = self.path.read_bytes()
        self.assertTrue(partial_append.startswith(before))
        self.assertGreater(len(partial_append), len(before))
        with self.assertRaises(ValueError):
            self.event()
        self.assertEqual(self.path.read_bytes(), partial_append)

    def test_pointer_interruption_before_and_after_replace_and_conflict(self):
        self.event()
        before = self.path.read_bytes()
        changed = POINTER.replace("Verify dependent result", "Resolve F01")
        with patch("common.storage.os.fsync", side_effect=OSError("synthetic temp failure")), self.assertRaises(storage.RecordError) as error:
            records.set_pointer(self.workspace, changed, kind="review")
        self.assertEqual(error.exception.write_state, "not_written")
        self.assertEqual(self.path.read_bytes(), before)
        replace = os.replace
        def interrupted(source, destination):
            replace(source, destination)
            raise OSError("synthetic lost result after replacement")
        with patch("common.storage.os.replace", side_effect=interrupted), self.assertRaises(storage.RecordError) as error:
            records.set_pointer(self.workspace, changed, kind="review")
        self.assertEqual(error.exception.write_state, "uncertain")
        self.assertIn("Resolve F01", self.command("review-ledger/read.py", "--pointer")["markdown"])
        self.assertEqual(self.path.read_bytes().split(b"## Review Events")[1], before.split(b"## Review Events")[1])
        self.assertEqual(list(self.workspace.glob(".ae-*")), [])
        check = storage.check
        def changed_target(snapshot, expected=None):
            if snapshot.path == self.path and expected is None:
                self.path.write_bytes(snapshot.data + b"\n")
            check(snapshot, expected)
        with patch("common.storage.check", side_effect=changed_target), self.assertRaises(storage.RecordError) as error:
            records.set_pointer(self.workspace, POINTER, kind="review")
        self.assertEqual(error.exception.code, "conflict")
        self.assertEqual(error.exception.write_state, "not_written")

    def test_interrupted_allocation_leaves_directory_but_no_ledger(self):
        directory = review.directory
        def fail(path):
            if Path(path).name == "batch-B03":
                raise storage.RecordError("synthetic post-mkdir interruption")
            return directory(path)
        with patch("common.review.directory", side_effect=fail), self.assertRaises(storage.RecordError) as error:
            review.allocate(self.workspace_root, IDENTITY["Role"], "B03", "reviewer-01")
        self.assertEqual(error.exception.write_state, "uncertain")
        target = self.workspace_root / "batch-B03"
        self.assertTrue(target.is_dir())
        self.assertEqual(list(target.iterdir()), [])

    def test_lost_initialization_receipt_recovers_actual_identity_without_reinitializing(self):
        target = self.workspace_root / "batch-B03"
        target.mkdir()
        with patch("common.storage.os.fsync", side_effect=OSError("synthetic interruption")), self.assertRaises(storage.RecordError) as error:
            records.initialize(target, "review", POINTER, identity={**IDENTITY, "Scope": "B03"})
        self.assertEqual(error.exception.write_state, "uncertain")
        self.assertEqual(records.read(target, "review", all_records=True)["records"], [])
        with self.assertRaises(storage.RecordError):
            records.initialize(target, "review", POINTER, identity={**IDENTITY, "Scope": "B03"})

    def test_substantial_recovery_keeps_early_unresolved_findings_and_completed_checks(self):
        evidence = self.workspace / "evidence"
        evidence.mkdir()
        primary = self.root / "submitted.txt"
        primary.write_text("Fictional result version one.\n")
        result = evidence / "check-a.txt"
        result.write_text("Synthetic check A: pass for fictional-v1; dependency submitted.txt.\n")
        self.event("Check A complete for fictional-v1; primary submitted.txt; evidence evidence/check-a.txt. F01 unresolved: missing check B evidence.\n")
        self.event("Check C complete for fictional-v1; synthetic method/result retained.\n")
        self.event("Material interruption before verdict; F01 remains unresolved; next check B.\n")
        records.set_pointer(self.workspace, POINTER.replace("Verify dependent result", "Check B"), kind="review")
        # A new process reads persisted state without any conversational summary.
        last = self.command("review-ledger/read.py", "--last", "1")
        self.assertFalse(last["coverage"]["full_collection"])
        all_events = self.command("review-ledger/read.py", "--all")
        self.assertIn("F01 unresolved", all_events["records"][0]["markdown"])
        self.assertIn("Check A complete", all_events["records"][0]["markdown"])
        self.assertEqual(result.read_text(), "Synthetic check A: pass for fictional-v1; dependency submitted.txt.\n")
        self.assertFalse(list(self.root.glob("*-r01.md")))
        old = self.path.read_bytes()
        self.event("Material recovery from RE001-RE003 and evidence/check-a.txt. F01 still unresolved; Check A basis unchanged.\n")
        self.assertTrue(self.path.read_bytes().startswith(old))

    def test_changed_version_does_not_relabel_stale_results_or_resolve_findings(self):
        first = self.event("Synthetic check A for input-v1; dependent on submitted.txt. F01 unresolved.\n", version="input-v1")
        historical = self.path.read_bytes()
        next_pointer = POINTER.replace("fictional-v1", "input-v2")
        self.command("review-ledger/pointer-set.py", content=next_pointer)
        self.assertEqual(self.command("review-ledger/read.py", "RE001")["records"][0], first["record"])
        self.event("Changed submitted.txt invalidates RE001 check A applicability. F01 still unresolved; recheck A required.\n",
                   "B01-execution-r02", "input-v2")
        self.assertEqual(self.path.read_bytes().split(b"## Review Events")[1][:len(historical.split(b"## Review Events")[1])],
                         historical.split(b"## Review Events")[1])
        events = self.command("review-ledger/read.py", "--all")["records"]
        self.assertEqual([r["metadata"]["Submitted Versions"] for r in events], ["input-v1", "input-v2"])
        self.assertIn("recheck A required", events[-1]["markdown"])

    def test_small_review_has_concise_progress_and_one_immutable_original_per_round(self):
        submitted = self.root / "submitted.txt"
        submitted.write_text("Fictional small result.\n")
        before = submitted.read_bytes()
        self.event("Synthetic related checks complete against fictional-v1; no material findings in this simulation.\n")
        response = self.root / "04-reviews/B01-planning-r01.md"
        content = "# Fictional review original\n\nSimulation only; no independent invocation or gate acceptance established.\n"
        self.command("review/write.py", content=content, root=response)
        original = response.read_bytes()
        self.event("Synthetic handoff links ../B01-planning-r01.md; no runtime completion inferred.\n")
        self.assertEqual(submitted.read_bytes(), before)
        self.assertEqual(response.read_bytes(), original)
        self.command("review/write.py", content="Must not overwrite.\n", root=response, expected=1)
        self.assertEqual(response.read_bytes(), original)
        self.assertEqual(len(records.read(self.workspace, "review", all_records=True)["records"]), 2)
        self.assertFalse((self.root / "task-ledger.md").exists())


if __name__ == "__main__":
    unittest.main()
