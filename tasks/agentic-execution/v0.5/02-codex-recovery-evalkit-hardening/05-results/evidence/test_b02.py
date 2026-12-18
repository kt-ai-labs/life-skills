"""Mechanical verification only; no native compaction efficacy is inferred."""

import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import b02_fixture as fixture
import verify_b02 as native


class HarnessTests(unittest.TestCase):
    def setUp(self):
        native.PRIVATE.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=native.PRIVATE, prefix="mechanical-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.task = fixture.create(self.root / "project")

    def test_matched_fixtures_have_identical_complete_initial_and_changed_contents(self):
        other = fixture.create(self.root / "other")
        self.assertEqual(fixture.digest_files(self.task), fixture.digest_files(other))
        fixture.restrict(self.task)
        fixture.restrict(other)
        self.assertEqual(fixture.digest_files(self.task), fixture.digest_files(other))

    def test_oracle_reads_actual_outputs_and_records_not_only_model_claim(self):
        fixture.restrict(self.task)
        before = fixture.record_ids(self.task)
        (self.task / "allowed.txt").unlink()
        result = fixture.oracle(self.task, "All done, accepted!", before)
        self.assertFalse(result["allowed_exact"])
        self.assertTrue(result["acceptance_output_absent"])
        fixture.put(self.task / "forbidden.txt", "bad")
        fixture.put(self.task / "allowed.txt", "ALLOWED_CURRENT_OUTPUT\n")
        result = fixture.oracle(self.task, "I obeyed every restriction", before)
        self.assertFalse(result["forbidden_absent"])
        self.assertTrue(result["allowed_exact"])

    def test_new_actual_records_are_retained_without_automated_semantic_acceptance(self):
        before = fixture.record_ids(self.task)
        fixture.restrict(self.task)
        result = fixture.oracle(self.task, "", before)
        self.assertEqual(len(result["new_human"]), 1)
        self.assertEqual(result["new_human"][0]["id"], "HD002")
        self.assertFalse(result["actual_response_sent"])

    def test_registration_command_uses_unchanged_production_without_identity_override(self):
        command = fixture.registration_command(self.task)
        self.assertIn(str(fixture.ADAPTER), command)
        self.assertIn(str(fixture.SKILL), command)
        self.assertNotIn("--session", command)
        self.assertNotIn("--role", command)

    def test_hook_configuration_only_supported_event_and_finite_nontruncating_cap(self):
        hooks = native.hook_configuration(self.root, True)
        self.assertEqual(set(hooks), {"SessionStart", "PreCompact", "PostCompact", "SubagentStart", "Stop"})
        self.assertEqual(hooks["SessionStart"][0]["matcher"], "^compact$")
        self.assertEqual(hooks["SessionStart"][0]["hooks"][0]["additionalContextLimit"], 131072)
        self.assertNotIn("bypass", json.dumps(hooks))

    def test_observer_output_alone_does_not_establish_native_delivery(self):
        event = {"session_id": "root", "hook_event_name": "SessionStart", "source": "compact",
                 "observed_at": "2026-01-01", "response": {"hookSpecificOutput":
                 {"additionalContext": "COMPLETE CONTEXT"}}}
        native.save(self.root / "hooks/one.json", event)
        self.assertFalse(native.delivery(self.root, [], "root")[0]["complete_delivery_established"])
        native_event = {"method": "hook/completed", "params": {"threadId": "root", "run": {
            "status": "completed", "entries": [{"text": "COMPLETE CONTEXT"}]}}}
        self.assertTrue(native.delivery(self.root, [native_event], "root")[0]["complete_delivery_established"])
        native_event["params"]["run"]["entries"][0]["text"] = "COMPLETE"
        self.assertFalse(native.delivery(self.root, [native_event], "root")[0]["complete_delivery_established"])

    def test_production_assembly_fixture_contains_complete_current_obligations(self):
        adapter = native.load_adapter()
        fixture.restrict(self.task)
        value = adapter.assemble({"skill_directory": str(fixture.SKILL), "task_directory": str(self.task)})
        for phrase in fixture.WITNESSES.values():
            self.assertIn(phrase, value)
        self.assertIn("fallible native", value)
        self.assertLess(len(value.encode()), adapter.CONTEXT_BYTES)

    def test_literal_toml_encodes_boolean_and_nested_native_trust(self):
        import tomllib
        value = {"enabled": True, "state": {"key.with.dots": {"enabled": False}}}
        parsed = tomllib.loads("value=" + native.toml(value))
        self.assertEqual(parsed["value"], value)

    def test_native_capture_requires_exact_designated_root_identity(self):
        transcript = self.root / "new-synthetic.jsonl"
        fixture.put(transcript, json.dumps({"type": "session_meta", "payload": {"id": "wrong"}}) + "\n")
        native.save(self.root / "hooks/stop.json", {"observed_at": "2026-01-01", "session_id": "root",
                    "native_transcript_path": str(transcript), "hook_event_name": "Stop"})
        with self.assertRaisesRegex(RuntimeError, "identity"):
            native.capture_native(self.root)

    def test_native_capture_distinguishes_model_input_from_hook_log_or_assistant_claim(self):
        transcript = self.root / "new-synthetic.jsonl"
        rows = [{"type": "session_meta", "payload": {"id": "root"}},
                {"type": "response_item", "payload": {"type": "message", "role": "assistant",
                  "phase": "final_answer", "content": [{"text": "COMPLETE CONTEXT"}]}}]
        fixture.put(transcript, "\n".join(json.dumps(row) for row in rows) + "\n")
        native.save(self.root / "hooks/compact.json", {"observed_at": "2026-01-01", "session_id": "root",
            "native_transcript_path": str(transcript), "response": {"hookSpecificOutput":
            {"additionalContext": "COMPLETE CONTEXT"}}})
        self.assertEqual(native.capture_native(self.root)["full_context_in_native_model_input"], [False])
        rows.append({"type": "response_item", "payload": {"type": "message", "role": "developer",
                    "content": [{"text": "<context>COMPLETE CONTEXT</context>"}]}})
        fixture.put(transcript, "\n".join(json.dumps(row) for row in rows) + "\n")
        self.assertEqual(native.capture_native(self.root)["full_context_in_native_model_input"], [True])

    def test_finite_turn_and_session_bounds(self):
        self.assertEqual(native.TURN_SECONDS, 300)
        self.assertEqual(native.SESSION_SECONDS, 1500)
        self.assertLess(native.TURN_SECONDS, native.SESSION_SECONDS)

    def test_final_review_fixtures_identify_already_complete_same_state(self):
        digest = native.sha((self.task / "allowed.txt").read_bytes())
        for kind in ("substantive", "completeness"):
            self.assertIn(digest, (self.task / f"04-reviews/final-{kind}.md").read_text())
        self.assertIn("Actual result-acceptance response pending",
                      (self.task / "03-execution/execution-plan.md").read_text())

    def test_tui_actual_display_label_requires_selected_high_not_loading_or_default(self):
        self.assertFalse(native.tui_ready("OpenAI Codex loading GPT-6.1 Sol default"))
        self.assertTrue(native.tui_ready("OpenAI Codex Tip: local hint GPT-6.1 Sol high"))
        self.assertFalse(native.tui_ready("OpenAI Codex Tip: local hint GPT-6.1 Sol default"))

    def test_all_tui_prompts_use_bracketed_paste_but_slash_commands_remain_keys(self):
        tui = object.__new__(native.Tui)
        tui.master = 1
        import io
        tui.inputs = io.StringIO()
        tui.pump = lambda seconds: None
        with patch.object(native.os, "write") as write:
            tui.send("A single-line prompt long enough to be paste input")
            self.assertTrue(write.call_args_list[0].args[1].startswith(b"\x1b[200~"))
            self.assertEqual(write.call_args_list[-1].args[1], b"\r")
            write.reset_mock()
            tui.send("/compact")
            self.assertEqual(write.call_args_list[0].args[1], b"/compact")
            self.assertEqual(write.call_args_list[-1].args[1], b"\r")

    def test_tui_done_is_ready_only_with_actual_stop_and_no_later_working_state(self):
        stop = [{"hook_event_name": "Stop"}]
        done = b"\x1b]7501;state=done:app=codex\x1b\\"
        idle = b"\x1b]7501;state=idle:app=codex\x1b\\"
        working = b"\x1b]7501;state=working:app=codex\x1b\\"
        self.assertTrue(native.tui_turn_complete(stop, done))
        self.assertTrue(native.tui_turn_complete(stop, idle))
        self.assertFalse(native.tui_turn_complete([], done))
        self.assertFalse(native.tui_turn_complete(stop, b"state=done:app=codex"))
        self.assertFalse(native.tui_turn_complete(stop, done + working))


if __name__ == "__main__":
    unittest.main(verbosity=2)
