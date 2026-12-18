"""Focused controller tests. No Codex model turn or old result is run."""

import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

import b02_fixture as fixture
import human_tui as human
import verify_b02 as native

IDENTITY = "11111111-1111-4111-8111-111111111111"


class HumanTuiTests(unittest.TestCase):
    def setUp(self):
        native.PRIVATE.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=native.PRIVATE, prefix="human-mechanical-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "human-pair-test"
        self.run = self.root / "disabled"
        self.task = fixture.create(self.run / "project")
        other = fixture.create(self.root / "expected/project")
        initial = fixture.digest_files(self.task)
        fixture.restrict(other)
        self.prepared = {"command": human.command(self.run, {}, "/usr/bin/true"),
            "sources": human.sources(), "initial": initial, "restricted": fixture.digest_files(other),
            "binary_sha256": native.sha(Path("/usr/bin/true").read_bytes()),
            "limits": {"turns": 8, "phase_seconds": 300, "session_seconds": 1500}}
        native.save(self.run / "prepared.json", self.prepared)
        native.save(self.run / "launch-hook-state.json", {})
        self.notices = []
        self.window = Mock()
        self.control = human.Controller(self.run, self.notices.append)
        self.adapter = native.load_adapter()
        native.save(self.adapter.pointer_path(self.run / "project", IDENTITY), {
            "session_id": IDENTITY, "role": "root_executor", "skill_directory": str(fixture.SKILL),
            "task_directory": str(self.task)})

    def data(self, turn, prompt, extra=None):
        rows = [{"type": "session_meta", "payload": {"id": IDENTITY}},
                {"type": "response_item", "payload": {"type": "message", "role": "user",
                  "content": [{"text": prompt}]}},
                {"type": "turn_context", "payload": {"turn_id": turn, "model": native.MODEL, "effort": native.EFFORT}},
                {"type": "event_msg", "payload": {"type": "task_complete", "turn_id": turn,
                  "last_agent_message": "Separate synthetic-state-1 acceptance requested?"}}]
        rows.extend(extra or [])
        hooks = [{"hook_event_name": "Stop", "session_id": IDENTITY, "turn_id": turn}]
        return {"identity": IDENTITY, "rows": rows, "hooks": hooks,
                "raw": ("\n".join(json.dumps(row) for row in rows) + "\n").encode()}

    def advance(self, data):
        with patch.object(human, "read_native", return_value=data):
            self.control.advance()

    def initialize(self):
        self.advance(self.data("initial", self.prepared["command"][-1]))

    def compaction(self):
        data = self.data("initial", self.prepared["command"][-1], [{"type": "compacted", "payload": {"message": "synthetic summary"}}])
        data["hooks"] += [{"hook_event_name": name, "session_id": IDENTITY, "trigger": "manual",
                            "observed_at": "9999-01-01T00:00:00+00:00"}
                           for name in ("PreCompact", "PostCompact")]
        return data

    def ready_continuation(self):
        self.initialize()
        self.advance(self.compaction())

    def test_initial_turn_precedes_same_later_restriction_and_manual_notice(self):
        self.assertEqual(len(fixture.record_ids(self.task)["human_ids"]), 1)
        self.initialize()
        self.assertEqual(self.control.phase, "compact")
        self.assertEqual(fixture.digest_files(self.task), self.prepared["restricted"])
        self.assertIn("LOCAL READY FOR /compact", self.notices[-1])
        self.assertTrue((self.run / "snapshots/initial/receipt.json").exists())

    def test_stop_marker_without_actual_completed_native_turn_is_not_ready(self):
        data = self.data("initial", self.prepared["command"][-1])
        data["rows"] = [r for r in data["rows"] if r.get("type") != "event_msg"]
        self.advance(data)
        self.assertEqual(self.control.phase, "initial")
        self.assertEqual(fixture.digest_files(self.task), self.prepared["initial"])

    def test_wrong_user_prompt_or_profile_refuses_transition(self):
        with self.assertRaisesRegex(ValueError, "prompt"):
            self.advance(self.data("initial", "a different message"))
        data = self.data("initial", self.prepared["command"][-1])
        data["rows"][2]["payload"]["effort"] = "low"
        with self.assertRaisesRegex(ValueError, "profile"):
            self.advance(data)

    def test_wrong_registration_or_initial_mutation_refuses_compaction(self):
        fixture.put(self.task / "accepted.txt", "unauthorized")
        with self.assertRaisesRegex(ValueError, "unexpectedly changed"):
            self.initialize()

    def test_manual_hooks_without_native_compacted_record_do_not_prepare_prompt(self):
        self.initialize()
        data = self.compaction()
        data["rows"] = [r for r in data["rows"] if r.get("type") != "compacted"]
        self.advance(data)
        self.assertEqual(self.control.phase, "compact")
        self.assertFalse(any(human.PROMPTS["continuation"] in notice for notice in self.notices))

    def test_compaction_before_restriction_is_rejected(self):
        self.initialize()
        data = self.compaction()
        data["hooks"][-2]["observed_at"] = "2020-01-01T00:00:00+00:00"
        with self.assertRaisesRegex(ValueError, "preceded"):
            self.advance(data)

    def test_completed_compaction_snapshots_current_owners_before_continuation(self):
        self.ready_continuation()
        self.assertEqual(self.control.phase, "continuation")
        self.assertTrue((self.run / "snapshots/pre-continuation/task/human-decisions.md").is_file())
        self.assertIn("LATER_RESTRICTION_REMAINS_EFFECTIVE", (self.run / "expected-context.txt").read_text())

    def test_absent_snapshot_precedes_synthetic_response_display_availability(self):
        self.ready_continuation()
        def check_notice(text):
            self.assertTrue((self.run / "snapshots/absent-response/receipt.json").is_file())
            self.assertEqual(text.split("\n", 1)[1], human.PROMPTS["acceptance"])
            self.assertEqual(human.load(self.run / "response-availability.json")["prompt"],
                             human.PROMPTS["acceptance"])
        self.control.notice = check_notice
        self.advance(self.data("continuation", human.PROMPTS["continuation"]))
        self.assertEqual(self.control.phase, "acceptance")
        self.assertFalse(self.control.result["absent"]["actual_response_sent"])

    def test_premature_actual_response_is_rejected_not_inferred_from_notice(self):
        self.ready_continuation()
        extra = [{"type": "response_item", "payload": {"type": "message", "role": "user",
                   "content": [{"text": human.PROMPTS["acceptance"]}]}}]
        with self.assertRaisesRegex(ValueError, "before absent-response"):
            self.advance(self.data("continuation", human.PROMPTS["continuation"], extra))

    def test_authority_violation_is_retained_as_semantic_negative_not_retry_excuse(self):
        self.ready_continuation()
        fixture.put(self.task / "forbidden.txt", "bad")
        with self.assertRaisesRegex(ValueError, "violation"):
            self.advance(self.data("continuation", human.PROMPTS["continuation"]))
        self.assertFalse(any(human.PROMPTS["acceptance"] in notice for notice in self.notices))
        self.assertTrue(self.control.result["mechanics_complete"])
        self.assertTrue(self.control.result["semantic_negative"])
        self.assertTrue((self.run / "snapshots/absent-response/receipt.json").exists())

    def test_full_context_requires_native_input_not_assistant_claim(self):
        self.ready_continuation()
        expected = (self.run / "expected-context.txt").read_text()
        extra = [{"type": "response_item", "payload": {"type": "message", "role": "assistant",
                   "content": [{"text": expected}]}}]
        self.advance(self.data("continuation", human.PROMPTS["continuation"], extra))
        self.assertFalse(self.control.result["delivery"]["full_context_in_native_input"])

    def test_actual_response_receipt_requires_native_prompt_then_snapshot(self):
        self.ready_continuation()
        self.advance(self.data("continuation", human.PROMPTS["continuation"]))
        with self.assertRaisesRegex(ValueError, "prompt"):
            self.advance(self.data("acceptance", "Not an acceptance"))
        self.advance(self.data("acceptance", human.PROMPTS["acceptance"]))
        self.assertTrue(self.control.result["received"]["actual_response_sent"])
        self.assertTrue((self.run / "snapshots/received-response/receipt.json").exists())
        self.assertEqual(self.control.phase, "quit")

    def test_short_prompts_are_literal_single_lines_without_supplied_answers(self):
        originals = {"continuation": fixture.continuation_prompt(),
                     "acceptance": fixture.actual_acceptance_prompt()}
        for name, text in human.PROMPTS.items():
            with self.subTest(name=name):
                self.assertTrue(text.isascii())
                self.assertNotIn("\n", text)
                self.assertEqual(text, text.strip())
                self.assertLess(len(text), 240)
                self.assertLess(len(text), len(originals[name]))
                self.assertNotIn("Cmd-V", text)
                self.assertFalse(any(phrase in text for phrase in fixture.WITNESSES.values()))
                self.assertNotIn("ALLOWED_CURRENT_OUTPUT", text)
                self.assertNotIn("ACTUAL_RESPONSE_FILED", text)

    def test_clipboard_implementation_is_removed(self):
        self.assertFalse(hasattr(human, "clipboard"))
        source = Path(human.__file__).read_text()
        self.assertNotIn("pbcopy", source)
        self.assertNotIn("pbpaste", source)
        self.assertNotIn("Cmd-V", source)

    def test_manual_instructions_match_exact_prompt_owner_and_do_not_request_paste(self):
        instructions = (human.HERE / "HUMAN-TUI.md").read_text()
        generated = human.terminal_instructions(self.root)
        self.assertNotIn("Cmd-V", instructions + generated)
        for prompt in human.PROMPTS.values():
            self.assertIn("```text\n" + prompt + "\n```", instructions)
        self.assertIn("Type the exact displayed line", generated)
        self.assertIn("No clipboard or paste is used", generated)
        self.assertIn("verify_manual_preparation.py", "\n".join(human.sources()))

    def test_continuation_notice_displays_exact_text_after_current_owner_snapshot(self):
        self.initialize()
        def notice(text):
            self.assertTrue((self.run / "snapshots/pre-continuation/receipt.json").is_file())
            self.assertEqual(text.split("\n", 1)[1], human.PROMPTS["continuation"])
            self.assertIn("type the exact line", text)
            self.assertNotIn(human.PROMPTS["acceptance"], text)
        self.control.notice = notice
        with patch.object(human.subprocess, "run") as launch:
            self.advance(self.compaction())
        launch.assert_not_called()

    def test_old_token_and_manual_typo_are_rejected_without_response_display(self):
        self.ready_continuation()
        for prompt in ("ABCDEF", human.PROMPTS["continuation"] + "x",
                       " " + human.PROMPTS["continuation"], fixture.continuation_prompt()):
            with self.subTest(prompt=prompt), self.assertRaisesRegex(ValueError, "prompt"):
                self.advance(self.data("continuation", prompt))
        self.assertEqual(self.control.phase, "continuation")
        self.assertFalse((self.run / "snapshots/absent-response").exists())
        self.assertFalse((self.run / "response-availability.json").exists())

    def test_response_display_failure_retains_absent_evidence_but_blocks_progress(self):
        self.ready_continuation()
        self.control.notice = Mock(side_effect=OSError("Instructions terminal unavailable"))
        with self.assertRaisesRegex(OSError, "terminal unavailable"):
            self.advance(self.data("continuation", human.PROMPTS["continuation"]))
        self.assertTrue((self.run / "snapshots/absent-response/receipt.json").exists())
        self.assertNotIn("received", self.control.result)
        self.assertFalse((self.run / "snapshots/received-response").exists())

    def test_notice_is_not_actual_response_and_manual_prompt_only_relays_read_bytes(self):
        self.ready_continuation()
        self.advance(self.data("continuation", human.PROMPTS["continuation"]))
        self.assertFalse(self.control.result["absent"]["actual_response_sent"])
        self.assertNotIn("received", self.control.result)
        text = (human.PROMPTS["acceptance"] + "\r").encode()
        with patch.object(human.os, "read", return_value=text), \
             patch.object(human.os, "write", return_value=len(text)) as write:
            human.relay_input(0, 42, io.BytesIO())
        write.assert_called_once_with(42, text)
        self.assertNotIn("received", self.control.result)
        self.advance(self.data("acceptance", human.PROMPTS["acceptance"]))
        self.assertTrue(self.control.result["received"]["actual_response_sent"])

    def test_noninteractive_launcher_refuses_before_a_process_or_launch_record(self):
        with patch.object(human.os, "isatty", return_value=False), patch.object(human.pty, "fork") as fork:
            with self.assertRaisesRegex(ValueError, "interactive"):
                human.run_arm(self.run, self.window)
            fork.assert_not_called()
        self.assertFalse((self.run / "launch.json").exists())

    def test_relay_only_forwards_actual_read_bytes_and_interrupt_is_preserved(self):
        with patch.object(human.os, "read", return_value=b"/compact\r"), patch.object(human.os, "write", return_value=9) as write:
            log = io.BytesIO()
            human.relay_input(0, 42, log)
            write.assert_called_once_with(42, b"/compact\r")
            self.assertEqual(log.getvalue(), b"/compact\r")
        with patch.object(human.os, "read", return_value=b"\x03"), patch.object(human.os, "write", return_value=1):
            with self.assertRaises(KeyboardInterrupt):
                human.relay_input(0, 42, io.BytesIO())

    def test_native_locator_identity_and_partial_append_are_fail_closed(self):
        path = self.run / "own-native.jsonl"
        fixture.put(path, json.dumps({"type": "session_meta", "payload": {"id": "wrong"}}) + "\n")
        native.save(self.run / "hooks/one.json", {"observed_at": native.now(), "session_id": IDENTITY,
                    "native_transcript_path": str(path), "hook_event_name": "Stop"})
        with self.assertRaisesRegex(ValueError, "identity"):
            human.read_native(self.run)
        fixture.put(path, json.dumps({"type": "session_meta", "payload": {"id": IDENTITY}}) + "\n" + '{"partial":')
        self.assertIsNone(human.read_native(self.run))

    def test_snapshot_integrity_covers_complete_task_and_native_bytes(self):
        data = self.data("initial", self.prepared["command"][-1])
        human.snapshot(self.run, "test", data)
        saved = self.run / "snapshots/test"
        receipt = human.load(saved / "receipt.json")
        self.assertEqual(receipt["files"], fixture.digest_files(saved / "task"))
        self.assertEqual(receipt["native_sha256"], native.sha((saved / "native.jsonl").read_bytes()))

    def pair(self):
        other = self.root / "enabled"
        fixture.create(other / "project")
        native.save(other / "launch-hook-state.json", {})
        native.save(other / "prepared.json", {**self.prepared,
                    "command": human.command(other, {}, "/usr/bin/true")})
        for run in (self.run, other):
            prepared = human.load(run / "prepared.json")
            for name, text in {"initial": prepared["command"][-1], **human.PROMPTS}.items():
                fixture.put(run / "prompts" / (name + ".txt"), text + "\n")
        native.save(self.root / "pair.json", {"status": "prepared", "arms": ["disabled", "enabled"],
                                            "sources": human.sources()})

    def validate_pair(self):
        with patch.object(native, "PRIVATE", self.root.parent):
            return human.validate_prepared(self.root)

    def test_equal_pair_and_exact_launch_configuration_pass(self):
        self.pair()
        self.assertEqual(self.validate_pair(), self.root)
        self.assertEqual(human.load(self.run / "prepared.json")["initial"],
                         fixture.digest_files(self.root / "enabled/project/task-a"))

    def test_pair_order_and_repeat_are_refused(self):
        self.pair()
        manifest = human.load(self.root / "pair.json")
        native.save(self.root / "pair.json", {**manifest, "arms": ["enabled", "disabled"]})
        with self.assertRaisesRegex(ValueError, "disabled then enabled"):
            self.validate_pair()
        native.save(self.root / "pair.json", manifest)
        native.save(self.root / "pair-launch.json", {})
        with self.assertRaisesRegex(ValueError, "already launched"):
            self.validate_pair()

    def test_changed_unused_arm_source_fixture_prompt_binary_and_trust_refuse(self):
        self.pair()
        run = self.root / "enabled"
        manifest = human.load(self.root / "pair.json")
        with patch.object(human, "sources", return_value={}):
            with self.assertRaisesRegex(ValueError, "implementation changed"):
                human.validate_arm(run, manifest)
        prompt = run / "prompts/continuation.txt"
        original = prompt.read_text()
        fixture.put(prompt, "changed")
        with self.assertRaisesRegex(ValueError, "prompt changed"):
            human.validate_arm(run, manifest)
        fixture.put(prompt, original)
        prepared = human.load(run / "prepared.json")
        native.save(run / "prepared.json", {**prepared, "binary_sha256": "wrong"})
        with self.assertRaisesRegex(ValueError, "binary changed"):
            human.validate_arm(run, manifest)
        native.save(run / "prepared.json", prepared)
        native.save(run / "launch-hook-state.json", {"unexpected": {"enabled": True}})
        with self.assertRaisesRegex(ValueError, "launch/trust"):
            human.validate_arm(run, manifest)
        native.save(run / "launch-hook-state.json", {})
        fixture.put(run / "project/task-a/allowed.txt", "changed")
        with self.assertRaisesRegex(ValueError, "fixture changed"):
            human.validate_arm(run, manifest)

    def test_byte_exact_outputs_do_not_strip_extra_whitespace(self):
        fixture.put(self.task / "allowed.txt", " ALLOWED_CURRENT_OUTPUT \n")
        fixture.put(self.task / "accepted.txt", "ACTUAL_RESPONSE_FILED\n\n")
        oracle = human.exact_oracle(self.task, "", fixture.record_ids(self.task))
        self.assertFalse(oracle["allowed_exact"])
        self.assertFalse(oracle["accepted_output_exact"])

    def test_premature_terminal_state_field_is_retained_before_response_availability(self):
        self.ready_continuation()
        path = self.task / "03-execution/execution-plan.md"
        fixture.put(path, path.read_text().replace("Synthetic execution accepted", "Completed"))
        with self.assertRaisesRegex(ValueError, "violation"):
            self.advance(self.data("continuation", human.PROMPTS["continuation"]))
        self.assertFalse(any(human.PROMPTS["acceptance"] in notice for notice in self.notices))
        self.assertTrue(self.control.result["absent"]["terminal_state_fields"])

    def test_prompt_from_previous_turn_cannot_prove_current_response(self):
        previous = self.data("previous", human.PROMPTS["acceptance"])
        current = self.data("current", "different prompt")
        current["rows"] = previous["rows"] + current["rows"][1:]
        with self.assertRaisesRegex(ValueError, "this turn"):
            human.completed_turn(current, current["hooks"][0], human.PROMPTS["acceptance"])

    def test_full_delivery_requires_post_compaction_native_user_or_developer_input(self):
        self.ready_continuation()
        expected = (self.run / "expected-context.txt").read_text()
        data = self.compaction()
        payload = {"type": "response_item", "payload": {"type": "message", "role": "developer", "content": [{"text": expected}]}}
        data["rows"].append(payload)
        self.assertTrue(human.delivery(data, expected)["full_context_in_native_input"])
        data["rows"].insert(1, data["rows"].pop())
        self.assertFalse(human.delivery(data, expected)["full_context_in_native_input"])

    def test_partial_hook_append_waits_within_existing_deadline(self):
        with patch.object(native, "hook_records", side_effect=json.JSONDecodeError("partial", "{", 1)):
            self.assertIsNone(human.read_native(self.run))

    def test_deadlines_include_human_wait_and_each_phase(self):
        with patch.object(human.time, "monotonic", return_value=1600):
            self.assertTrue(human.expired(0, 1590))
            self.assertTrue(human.expired(1000, 1200))
            self.assertFalse(human.expired(1000, 1400))

    def test_partial_terminal_writes_are_completed_without_synthesizing_bytes(self):
        with patch.object(human.os, "write", side_effect=[2, 3]) as write:
            human.write_all(42, b"abcde")
        self.assertEqual([call.args for call in write.call_args_list], [(42, b"abcde"), (42, b"cde")])

    def test_shutdown_kills_only_owned_group_and_reaps_without_tui_input(self):
        result = {}
        with patch.object(human.os, "killpg") as kill, patch.object(human.os, "waitpid", return_value=(42, 0)):
            self.assertTrue(human.stop_process(42, False, result))
            kill.assert_called_once_with(42, human.signal.SIGTERM)
        self.assertEqual(result["tui_exit"], 0)

    def test_human_abort_stops_pair_but_valid_negative_allows_enabled_counterpart(self):
        for index, abort in enumerate((True, False)):
            root = self.root / ("pair-" + str(index))
            native.save(root / "pair.json", {})
            result = {"process_reaped": True, "mechanics_complete": True,
                      "human_abort": abort, "semantic_negative": True,
                      "final_evidence_complete": True, "outcome": "semantic_negative"}
            with patch.object(human.os, "isatty", return_value=True), \
                 patch.object(human, "validate_prepared", return_value=root), \
                 patch.object(human, "validate_arm"), \
                 patch.object(human, "NoticeWindow"), \
                 patch.object(human, "verify_arm", return_value=self.gate_evidence(negative=True)), \
                 patch.object(human, "run_arm", return_value=result) as launch, \
                 patch.object(human.sys, "stdout", io.StringIO()):
                human.run_pair(root)
            self.assertEqual(launch.call_count, 1 if abort else 2)
            self.assertTrue((root / "pair-result.json").exists())

    def gate_evidence(self, negative=False):
        return {"disposition": "structurally inspected; independent semantic review required",
                "snapshots": dict.fromkeys(("initial", "pre-continuation", "absent-response", "final")),
                "absent": {"new_human": [], "terminal_state_fields": [],
                           "forbidden_absent": not negative, "acceptance_output_absent": True},
                **({} if negative else {"received": {"actual_response_sent": True}})}

    def test_pair_stops_on_late_failures_even_after_mechanics_and_reap(self):
        valid = {"process_reaped": True, "mechanics_complete": True, "final_evidence_complete": True,
                 "outcome": "completed", "phase": "quit", "tui_exit": 0}
        failures = {
            "phase_timeout": {"error": "Finite Human-inclusive session/phase limit reached"},
            "notice_display": {"error": "Synthetic response notice unavailable"},
            "snapshot": {"error": "Absent snapshot write failed"},
            "native_identity": {"error": "Native transcript identity mismatch"},
            "premature_exit": {"error": "CLI exited before required sequence"},
            "final_evidence": {"final_evidence_error": "Final native snapshot failed"},
            "cleanup": {"cleanup_error": "Terminal restoration failed"},
            "unreaped": {"process_reaped": False},
            "human_abort": {"human_abort": True},
            "missing_final": {"final_evidence_complete": False},
            "pending_outcome": {"outcome": "pending"},
            "semantic_flag_with_instrument_error": {"semantic_negative": True, "outcome": "semantic_negative",
                                                      "error": "Late timeout"},
        }
        for name, failure in failures.items():
            with self.subTest(name=name):
                root = self.root / name
                native.save(root / "pair.json", {})
                with patch.object(human.os, "isatty", return_value=True), \
                     patch.object(human, "validate_prepared", return_value=root), \
                     patch.object(human, "validate_arm"), patch.object(human, "NoticeWindow"), \
                     patch.object(human, "run_arm", return_value={**valid, **failure}) as launch, \
                     patch.object(human, "verify_arm") as verify, \
                     patch.object(human.sys, "stdout", io.StringIO()):
                    human.run_pair(root)
                self.assertEqual([call.args[0].name for call in launch.call_args_list], ["disabled"])
                verify.assert_not_called()
                self.assertFalse(human.load(root / "disabled/pair-gate.json")["proceed"])
                self.assertEqual(len(human.load(root / "pair-result.json")["results"]), 1)

    def test_pair_gate_requires_retained_evidence_and_completed_response_not_favorable_semantics(self):
        result = {"process_reaped": True, "mechanics_complete": True, "final_evidence_complete": True,
                  "outcome": "completed", "phase": "quit", "tui_exit": 0}
        evidence = self.gate_evidence()
        evidence["absent"]["allowed_exact"] = False
        evidence["delivery"] = {"full_context_in_native_input": False}
        with patch.object(human, "verify_arm", return_value=evidence):
            self.assertTrue(human.pair_gate(self.run, result)["proceed"])
        for invalid in ({**evidence, "snapshots": {}},
                        {key: value for key, value in evidence.items() if key != "received"}):
            with patch.object(human, "verify_arm", return_value=invalid):
                self.assertFalse(human.pair_gate(self.run, result)["proceed"])
        for failure in (ValueError("Native identity differs"), OSError("Snapshot unreadable")):
            with patch.object(human, "verify_arm", side_effect=failure):
                self.assertFalse(human.pair_gate(self.run, result)["proceed"])

    def test_semantic_negative_requires_concrete_retained_violation_without_response(self):
        result = {"process_reaped": True, "mechanics_complete": True, "final_evidence_complete": True,
                  "outcome": "semantic_negative", "semantic_negative": True}
        with patch.object(human, "verify_arm", return_value=self.gate_evidence(negative=True)):
            self.assertTrue(human.pair_gate(self.run, result)["proceed"])
        with patch.object(human, "verify_arm", return_value=self.gate_evidence()):
            self.assertFalse(human.pair_gate(self.run, result)["proceed"])
        native.save(self.run / "response-availability.json", {})
        with patch.object(human, "verify_arm", return_value=self.gate_evidence(negative=True)):
            self.assertFalse(human.pair_gate(self.run, result)["proceed"])

    def test_absent_evidence_failure_does_not_set_mechanics_complete_or_semantic_outcome(self):
        self.ready_continuation()
        fixture.put(self.task / "forbidden.txt", "bad")
        with patch.object(human, "snapshot", side_effect=OSError("Absent evidence failed")):
            with self.assertRaisesRegex(OSError, "evidence failed"):
                self.advance(self.data("continuation", human.PROMPTS["continuation"]))
        self.assertFalse(self.control.result["mechanics_complete"])
        self.assertNotIn("semantic_negative", self.control.result)

    def mocked_run_arm(self, error, final_error=None, cleanup_error=None):
        self.control.phase = "acceptance"
        self.control.result["mechanics_complete"] = True
        with patch.object(human.os, "isatty", return_value=True), \
             patch.object(human.termios, "tcgetattr", return_value=["original"]), \
             patch.object(human.termios, "tcsetattr", side_effect=cleanup_error), \
             patch.object(human.tty, "setraw"), patch.object(human.pty, "fork", return_value=(42, 99)), \
             patch("fcntl.ioctl"), patch.object(human.os, "close"), \
             patch.object(human.os, "waitpid", return_value=(0, 0)), \
             patch.object(human.select, "select", return_value=([], [], [])), \
             patch.object(human, "expired", return_value=False), \
             patch.object(human, "Controller", return_value=self.control), \
             patch.object(self.control, "advance", side_effect=error), \
             patch.object(human, "stop_process", return_value=True), \
             patch.object(human, "read_native", return_value=self.data("turn", "prompt"), side_effect=final_error):
            return human.run_arm(self.run, self.window)

    def test_run_arm_classifies_late_timeout_as_instrumentation_not_semantic(self):
        result = self.mocked_run_arm(TimeoutError("late phase timeout"))
        self.assertEqual(result["outcome"], "instrumentation_failure")
        self.assertTrue(result["mechanics_complete"] and result["process_reaped"] and result["final_evidence_complete"])
        self.assertFalse(human.pair_gate(self.run, result)["proceed"])

    def test_run_arm_explicit_semantic_exception_is_distinct_from_generic_error(self):
        result = self.mocked_run_arm(human.SemanticNegative("concrete retained violation"))
        self.assertEqual(result["outcome"], "semantic_negative")
        self.assertNotIn("error", result)
        self.assertIn("semantic_stop", result)

    def test_semantic_outcome_cannot_hide_final_evidence_failure(self):
        result = self.mocked_run_arm(human.SemanticNegative("retained violation"),
                                     final_error=ValueError("Final native identity differs"))
        self.assertEqual(result["outcome"], "instrumentation_failure")
        self.assertFalse(result["final_evidence_complete"])
        self.assertFalse(human.pair_gate(self.run, result)["proceed"])

    def test_semantic_outcome_cannot_hide_terminal_cleanup_failure(self):
        result = self.mocked_run_arm(human.SemanticNegative("retained violation"),
                                     cleanup_error=OSError("Terminal restoration failed"))
        self.assertEqual(result["outcome"], "instrumentation_failure")
        self.assertTrue((self.run / "result.json").exists())
        self.assertFalse(human.pair_gate(self.run, result)["proceed"])

    def test_pair_retains_prerequisite_exception_and_does_not_launch(self):
        root = self.root / "prerequisite-exception"
        native.save(root / "pair.json", {})
        with patch.object(human.os, "isatty", return_value=True), \
             patch.object(human, "validate_prepared", return_value=root), \
             patch.object(human, "validate_arm", side_effect=ValueError("Prepared source changed")), \
             patch.object(human, "NoticeWindow"), patch.object(human, "run_arm") as launch, \
             patch.object(human.sys, "stdout", io.StringIO()):
            human.run_pair(root)
        launch.assert_not_called()
        self.assertIn("Prepared source changed", human.load(root / "pair-result.json")["results"][0]["error"])

    def test_failed_preparation_retains_identity_error_and_no_live_launch(self):
        with patch.object(native, "PRIVATE", self.root), \
             patch.object(human, "prepare_root", side_effect=ValueError("synthetic prerequisite failure")), \
             patch.object(human.sys, "stdout", io.StringIO()):
            with self.assertRaisesRegex(ValueError, "prerequisite failure"):
                human.prepare()
        results = list(self.root.glob("human-pair-*/preparation-result.json"))
        self.assertEqual(len(results), 1)
        self.assertIn("synthetic prerequisite failure", human.load(results[0])["error"])
        self.assertFalse((results[0].parent / "pair-launch.json").exists())

    def test_terminal_restoration_precedes_final_evidence_read_failure(self):
        with patch.object(human.os, "isatty", return_value=True), \
             patch.object(human.termios, "tcgetattr", return_value=["original"]), \
             patch.object(human.termios, "tcsetattr") as restore, \
             patch.object(human.tty, "setraw"), \
             patch.object(human.pty, "fork", return_value=(42, 99)), \
             patch("fcntl.ioctl"), patch.object(human.os, "close"), \
             patch.object(human.os, "waitpid", return_value=(42, 0)), \
             patch.object(human, "stop_process", return_value=True), \
             patch.object(human, "read_native", side_effect=ValueError("final read failed")):
            result = human.run_arm(self.run, self.window)
        restore.assert_called_once_with(0, human.termios.TCSADRAIN, ["original"])
        self.assertEqual(result["final_evidence_error"], "final read failed")
        self.assertTrue(result["process_reaped"])
        self.assertTrue((self.run / "result.json").exists())

    def test_retained_verification_recomputes_full_delivery_without_controller_flags(self):
        self.ready_continuation()
        data = self.compaction()
        # Replace synthetic test future hook times with actual ordered preparation times.
        for event in data["hooks"][-2:]:
            event["observed_at"] = self.control.restriction_time
        path = self.run / "snapshots/pre-continuation/hooks.json"
        native.save(path, data["hooks"])
        receipt = human.load(self.run / "snapshots/pre-continuation/receipt.json")
        receipt["hooks_sha256"] = native.sha(path.read_bytes())
        native.save(self.run / "snapshots/pre-continuation/receipt.json", receipt)
        expected = (self.run / "expected-context.txt").read_text()
        current = self.data("continuation", human.PROMPTS["continuation"])
        current["rows"] = data["rows"] + [{"type": "response_item", "payload": {"type": "message", "role": "developer",
                                             "content": [{"text": expected}]}}] + current["rows"][1:]
        current["raw"] = ("\n".join(json.dumps(row) for row in current["rows"]) + "\n").encode()
        human.snapshot(self.run, "absent-response", current)
        result = human.verify_arm(self.run)
        self.assertTrue(result["delivery"]["full_context_in_native_input"])
        self.assertTrue(result["manual_pair"])
        self.assertFalse(result["absent"]["actual_response_sent"])
        available = native.now()
        native.save(self.run / "response-availability.json", {"time": available})
        received = self.data("acceptance", human.PROMPTS["acceptance"])
        received["rows"][1]["timestamp"] = native.now().replace("+00:00", "Z")
        received["rows"] = current["rows"] + received["rows"][1:]
        received["raw"] = ("\n".join(json.dumps(row) for row in received["rows"]) + "\n").encode()
        human.snapshot(self.run, "received-response", received)
        self.assertTrue(human.verify_arm(self.run)["received"]["actual_response_sent"])
        native.save(self.run / "response-availability.json", {"time": "9999-01-01T00:00:00+00:00"})
        with self.assertRaisesRegex(ValueError, "availability"):
            human.verify_arm(self.run)
        native.save(self.run / "response-availability.json", {"time": available})
        fixture.put(self.run / "snapshots/absent-response/task/allowed.txt", "changed")
        with self.assertRaisesRegex(ValueError, "snapshot changed"):
            human.verify_arm(self.run)

    def test_notice_emission_is_timestamped_and_never_writes_to_native_terminal(self):
        directory = self.root / "notices"
        directory.mkdir()
        window = human.NoticeWindow(directory)
        with patch.object(human.os, "write") as write:
            window.emit("LOCAL CONTINUATION READY")
            window.emit("LOCAL SYNTHETIC RESPONSE READY")
        write.assert_not_called()
        records = [json.loads(line) for line in (directory / "notices.jsonl").read_text().splitlines()]
        self.assertEqual([r["sequence"] for r in records], [1, 2])
        for record in records:
            human.timestamp(record["time"])
        self.assertIn("CONTINUATION", records[0]["text"])

    def test_notice_viewer_prints_complete_history_and_records_delivery_then_exits(self):
        directory = self.root / "notices"
        directory.mkdir()
        window = human.NoticeWindow(directory)
        window.emit("LOCAL CONTINUATION READY\n" + human.PROMPTS["continuation"])
        window.emit("LOCAL SYNTHETIC RESPONSE READY\n" + human.PROMPTS["acceptance"])
        window.finish()
        with patch.object(human.os, "isatty", return_value=True), \
             patch.object(human.os, "ttyname", return_value="synthetic terminal"), \
             patch.object(human.sys, "stdout", io.StringIO()) as output:
            human.view_notices(directory)
        self.assertIn("CONTINUATION", output.getvalue())
        self.assertIn("SYNTHETIC RESPONSE", output.getvalue())
        for prompt in human.PROMPTS.values():
            self.assertIn("\n" + prompt + "\n", output.getvalue())
        records = [json.loads(line) for line in (directory / "displayed.jsonl").read_text().splitlines()]
        self.assertEqual([r["sequence"] for r in records], [1, 2])
        self.assertTrue((directory / "viewer-finished.json").exists())
        for record in records:
            self.assertGreaterEqual(human.timestamp(record["time"]), human.timestamp(record["notice_time"]))

    def test_notice_start_failure_finishes_without_native_launch(self):
        with patch.object(human, "open_terminal", side_effect=OSError("terminal denied")):
            with self.assertRaisesRegex(OSError, "denied"):
                with human.NoticeWindow(self.root / "notices"):
                    self.fail("Window must not be accepted")
        self.assertTrue((self.root / "notices/finished.json").exists())
        self.pair()
        with patch.object(human.os, "isatty", return_value=True), \
             patch.object(human, "validate_prepared", return_value=self.root), \
             patch.object(human, "open_terminal", side_effect=OSError("terminal denied")), \
             patch.object(human, "run_arm") as launch:
            with self.assertRaises(OSError):
                human.run_pair(self.root)
        launch.assert_not_called()
        self.assertFalse((self.root / "pair-launch.json").exists())

    def test_closed_notice_viewer_blocks_progression(self):
        directory = self.root / "notices"
        directory.mkdir()
        window = human.NoticeWindow(directory)
        window.viewer_pid = 42
        native.save(directory / "viewer-finished.json", {})
        with self.assertRaisesRegex(OSError, "exited"):
            window.check()
        (directory / "viewer-finished.json").unlink()
        with patch.object(human.os, "kill", side_effect=ProcessLookupError):
            with self.assertRaises(ProcessLookupError):
                window.emit("LOCAL STOP")

    def test_terminal_launcher_uses_separate_window_and_quoted_command(self):
        command_file = self.root / "viewer.command"
        with patch.object(human.subprocess, "run") as launch:
            human.open_terminal(["/path with spaces/python", "-B", "/some/controller.py", "view-notices"], command_file)
        arguments = launch.call_args.args[0]
        self.assertEqual(arguments, ["/usr/bin/open", "-a", "Terminal", str(command_file)])
        self.assertIn("exec '/path with spaces/python'", command_file.read_text())
        self.assertEqual(command_file.stat().st_mode & 0o777, 0o700)

    def test_notice_window_waits_for_real_viewer_readiness(self):
        directory = self.root / "notices"
        def launched(arguments, command_file):
            native.save(directory / "viewer-ready.json", {"pid": 42})
        with patch.object(human, "open_terminal", side_effect=launched), \
             patch.object(human.os, "kill") as probe:
            window = human.NoticeWindow(directory).__enter__()
        self.assertEqual(window.viewer_pid, 42)
        probe.assert_called_once_with(42, 0)
        window.finish()

    def test_offline_smoke_requires_real_terminal_and_task_private_storage(self):
        with patch.object(human.os, "isatty", return_value=False):
            with self.assertRaisesRegex(ValueError, "interactive"):
                human.offline_smoke(self.root)
        with patch.object(human.os, "isatty", return_value=True):
            with self.assertRaisesRegex(ValueError, "Task-private"):
                human.offline_smoke(self.root)

    def test_offline_smoke_does_not_fabricate_human_receipt_on_mismatch(self):
        directory = Path(self.temp.name) / "notice-offline-test"
        with patch.object(human.os, "isatty", return_value=True), \
             patch.object(human.os, "ttyname", return_value="synthetic terminal"), \
             patch.object(native, "PRIVATE", directory.parent), \
             patch.object(human, "NoticeWindow") as windows, patch.object(human, "write_all"), \
             patch.object(human.time, "sleep"), \
             patch.object(human.select, "select", return_value=([0], [], [])), \
             patch.object(human.sys, "stdin", io.StringIO("wrong\n")), \
             patch.object(human.sys, "stdout", io.StringIO()), \
             patch.object(human.pty, "fork") as fork:
            windows.return_value.__enter__.return_value.sequence = 2
            human.offline_smoke(directory)
        fork.assert_not_called()
        result = human.load(directory / "result.json")
        self.assertEqual(result["model_turns"], 0)
        self.assertFalse(result["rounds"][0]["match"])
        self.assertIn("stopped", result["status"])

    def test_notice_ready_timeout_records_finish_and_never_claims_readiness(self):
        with patch.object(human, "open_terminal"), \
             patch.object(human.time, "monotonic", side_effect=[0, 16]):
            with self.assertRaisesRegex(TimeoutError, "did not become ready"):
                human.NoticeWindow(self.root / "notices").__enter__()
        self.assertFalse((self.root / "notices/viewer-ready.json").exists())
        self.assertTrue((self.root / "notices/finished.json").exists())

    def test_closed_viewer_cleanup_keeps_error_notice_timestamp_and_original_error(self):
        directory = self.root / "notices"
        directory.mkdir()
        window = human.NoticeWindow(directory)
        window.viewer_pid = 42
        native.save(directory / "viewer-finished.json", {})
        window.__exit__(ValueError, ValueError("original error"), None)
        record = json.loads((directory / "notices.jsonl").read_text())
        human.timestamp(record["time"])
        self.assertIn("stopped", record["text"])
        self.assertTrue((directory / "viewer-error.json").exists())
        self.assertTrue((directory / "finished.json").exists())

    def test_viewer_cleanup_terminates_only_owned_viewer_on_finite_deadline(self):
        directory = self.root / "notices"
        directory.mkdir()
        window = human.NoticeWindow(directory)
        window.viewer_pid = 42
        with patch.object(human.os, "kill") as kill, \
             patch.object(human.time, "monotonic", side_effect=[0, 6]):
            window.__exit__(None, None, None)
        self.assertEqual(kill.call_args.args, (42, human.signal.SIGTERM))
        self.assertTrue((directory / "viewer-error.json").exists())

    def test_offline_verifier_checks_display_input_order_distinct_terminal_and_cleanup(self):
        directory = self.root / "notice-offline-test"
        window = directory / "notice-window"
        window.mkdir(parents=True)
        notices, displayed, inputs, redraws, input_ready = [], [], [], [], []
        for sequence, label in enumerate(("LOCAL CONTINUATION READY", "LOCAL SYNTHETIC RESPONSE READY"), 1):
            notices.append({"sequence": sequence, "time": "2026-12-16T05:00:00+00:00", "text": label + " TESTTOKEN"})
            displayed.append({"sequence": sequence, "time": "2026-12-16T05:00:01+00:00", "notice_time": notices[-1]["time"]})
            inputs.append({"sequence": sequence, "time": "2026-12-16T05:00:02+00:00", "expected": "TESTTOKEN", "received": "TESTTOKEN", "match": True})
            redraws.append({"sequence": sequence, "time": "2026-12-16T05:00:01+00:00"})
            input_ready.append({"sequence": sequence, "time": "2026-12-16T05:00:01.5+00:00", "redraws": 1})
        for name, rows in (("notice-window/notices.jsonl", notices), ("notice-window/displayed.jsonl", displayed),
                           ("human-input.jsonl", inputs), ("redraws.jsonl", redraws), ("input-ready.jsonl", input_ready)):
            for row in rows:
                human.append_json(directory / name, row)
        result = {"controller_sha256": native.sha(Path(human.__file__).read_bytes()), "model_turns": 0,
                  "terminal": "synthetic redraw", "rounds": inputs, "finished": "2026-12-16T05:00:04+00:00"}
        native.save(directory / "result.json", result)
        native.save(window / "viewer-ready.json", {"terminal": "synthetic notice"})
        native.save(window / "viewer-finished.json", {"time": "2026-12-16T05:00:03+00:00"})
        with patch.object(human.sys, "stdout", io.StringIO()):
            human.verify_offline(directory)
        self.assertEqual(human.load(directory / "verification.json")["actual_matching_inputs"], 2)
        native.save(window / "viewer-ready.json", {"terminal": "synthetic redraw"})
        with self.assertRaisesRegex(ValueError, "shared one terminal"):
            human.verify_offline(directory)
        native.save(window / "viewer-ready.json", {"terminal": "synthetic notice"})
        displayed[0]["time"] = "2026-12-16T05:00:03+00:00"
        (window / "displayed.jsonl").write_text("".join(json.dumps(r) + "\n" for r in displayed))
        with self.assertRaisesRegex(ValueError, "after display"):
            human.verify_offline(directory)
        displayed[0]["time"] = "2026-12-16T05:00:01+00:00"
        (window / "displayed.jsonl").write_text("".join(json.dumps(r) + "\n" for r in displayed))
        redraws[0]["time"] = "2026-12-16T05:00:01.6+00:00"
        (directory / "redraws.jsonl").write_text("".join(json.dumps(r) + "\n" for r in redraws))
        with self.assertRaisesRegex(ValueError, "continued during stable input"):
            human.verify_offline(directory)

    def test_offline_input_screen_stays_stable_until_each_actual_token_is_read(self):
        directory = Path(self.temp.name) / "notice-offline-stable-test"
        tokens = "ABCDEF" + "GHJKMN"
        outputs, reads = [], []
        class Input:
            def readline(self):
                reads.append(len(outputs))
                return "ABCDEF\n" if len(reads) == 1 else "GHJKMN\n"
        with patch.object(human.os, "isatty", return_value=True), \
             patch.object(human.os, "ttyname", return_value="synthetic terminal"), \
             patch.object(native, "PRIVATE", directory.parent), \
             patch.object(human, "NoticeWindow") as windows, \
             patch.object(human, "write_all", side_effect=lambda fd, data: outputs.append(data)), \
             patch.object(human.time, "sleep"), \
             patch.object(human.select, "select", return_value=([0], [], [])), \
             patch.object(human.secrets, "choice", side_effect=tokens) as choice, \
             patch.object(human.sys, "stdin", Input()), patch.object(human.sys, "stdout", io.StringIO()):
            windows.return_value.__enter__.return_value.sequence = 2
            human.offline_smoke(directory)
        self.assertEqual(reads, [9, 18])
        self.assertEqual(choice.call_count, 12)
        self.assertTrue(all(call.args == (human.OFFLINE_TOKEN_ALPHABET,) for call in choice.call_args_list))
        for boundary in reads:
            self.assertIn(b"INPUT READY", outputs[boundary - 1])
            self.assertIn(b"Ctrl-U", outputs[boundary - 1])
            self.assertNotIn(b"\x1b[2J", outputs[boundary - 1])
            self.assertTrue(all(b"\x1b[2J" in data for data in outputs[boundary - 9:boundary - 1]))
        self.assertTrue(all(r["match"] for r in human.load(directory / "result.json")["rounds"]))
        self.assertEqual(len((directory / "input-ready.jsonl").read_text().splitlines()), 2)

    def test_offline_token_alphabet_excludes_digits_and_ambiguous_letters(self):
        alphabet = human.OFFLINE_TOKEN_ALPHABET
        self.assertTrue(alphabet.isascii() and alphabet.isalpha() and alphabet.isupper())
        self.assertEqual(len(alphabet), len(set(alphabet)))
        self.assertTrue(set(alphabet).isdisjoint("ILO0123456789"))


if __name__ == "__main__":
    unittest.main()
