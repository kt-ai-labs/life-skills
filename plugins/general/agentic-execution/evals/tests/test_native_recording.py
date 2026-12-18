"""Retained-item proof uses actual structured files and captured request/receipt boundaries."""

import copy
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import threading
import unittest

from evalkit.native_activity import CallerStopped, check_stop
from evalkit.util import EvalKitError

SOURCE = Path(__file__).resolve().parents[1] / "experiments/codex-compaction-hook/controller.py"
SPEC = importlib.util.spec_from_file_location("recording_controller", SOURCE)
c = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(c)


class NativeRecordingTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.trial = Path(self.temp.name)
        self.path = self.trial / "client-home/sessions/native.jsonl"
        self.path.parent.mkdir(parents=True)
        self.item = {"type": "message", "role": "assistant",
                     "content": [{"type": "output_text", "text": c.FAULT}]}
        self.history = {"thread": {"id": "root", "cwd": str(self.trial / "workspace"),
                                   "path": str(self.path), "turns": []}}
        self.native = [{"type": "session_meta", "ordinal": 0, "timestamp": "2026-01-01T00:00:00Z",
                        "payload": {"id": "root", "cwd": str(self.trial / "workspace")}},
                       {"type": "compacted", "ordinal": 1, "timestamp": "2026-01-01T00:00:01Z", "payload": {}},
                       {"type": "response_item", "ordinal": 2, "timestamp": "2026-01-01T00:00:03Z",
                        "payload": {**copy.deepcopy(self.item), "id": "native-message",
                                    "internal_chat_message_metadata_passthrough": {"turn_id": "compact-0"}}}]
        self.inputs = [{"request": {"id": 4, "method": "thread/inject_items",
                                   "params": {"threadId": "root", "items": [self.item]}},
                        "observed_monotonic": 2, "observed_utc": "2026-01-01T00:00:02Z"},
                       {"request": {"id": 5, "method": "thread/read",
                                    "params": {"threadId": "root", "includeTurns": True}},
                        "observed_monotonic": 4, "observed_utc": "2026-01-01T00:00:04Z"}]
        self.outputs = [{"event": {"id": 4, "result": {}}, "native_received_monotonic": 3,
                         "arrival_provenance": "transport_receipt", "native_received_utc": "2026-01-01T00:00:03Z"},
                        {"event": {"id": 5, "result": self.history}, "native_received_monotonic": 5,
                         "arrival_provenance": "transport_receipt", "native_received_utc": "2026-01-01T00:00:05Z"}]
        self.persist()

    def tearDown(self):
        self.temp.cleanup()

    def persist(self):
        for path, rows in ((self.path, self.native), (self.trial / "protocol-input.jsonl", self.inputs),
                           (self.trial / "protocol-output.jsonl", self.outputs)):
            path.write_text("".join(json.dumps(row) + "\n" for row in rows))

    def proof(self):
        return c.native_trace.recorded_item(self.trial, self.history, {}, self.item, require_compaction=True)

    def test_omitted_projection_native_metadata_and_owned_helper(self):
        proof = self.proof()
        self.assertTrue(proof["retained"])
        self.assertEqual(proof["item_line"], 3)
        self.assertEqual(proof["item"]["payload"]["id"], "native-message")
        self.assertEqual(len(proof["sources"]), 3)
        actual = c.retained_fault(self.trial, self.history, {}, check_forward=lambda: None)
        self.assertEqual(actual, proof)
        cleanup = json.loads((self.trial / "retained-item.helper.json").read_text())
        self.assertEqual(cleanup["exit_code"], 0)
        self.assertTrue(cleanup["cleanup"]["children_exit_verified"])

    def test_wrong_role_content_identity_and_native_metadata(self):
        original = copy.deepcopy(self.native)
        cases = [("role", "user"), ("type", "agentMessage"), ("content", [{"type": "output_text", "text": "partial"}]),
                 ("content", [{"type": "input_text", "text": c.FAULT}]), ("id", ""),
                 ("internal_chat_message_metadata_passthrough", {}),
                 ("content", [*self.item["content"], {"type": "output_text", "text": "Extra"}])]
        for field, value in cases:
            with self.subTest(field=field, value=value):
                self.native = copy.deepcopy(original)
                self.native[-1]["payload"][field] = value
                self.persist()
                with self.assertRaises(EvalKitError):
                    self.proof()

    def test_metadata_cardinality_ordinal_timestamp_compaction_refusals(self):
        original = copy.deepcopy(self.native)
        variants = [original[:-1], [*original, {**original[-1], "ordinal": 3}],
                    [*original, {**original[0], "ordinal": 3}],
                    [original[1], original[0], original[2]],
                    [original[0], original[2]],
                    [original[0], original[1], {**original[2], "ordinal": 1}],
                    [original[0], original[1], {**original[2], "ordinal": True}],
                    [original[0], original[1], {**original[2], "timestamp": "2026-01-01T00:00:01Z"}],
                    [original[0], original[1], {**original[2], "timestamp": "2026-01-01T00:00:06Z"}],
                    [original[0], original[1], {**original[2], "timestamp": "2026-01-01T00:00:03"}]]
        for rows in variants:
            with self.subTest(rows=rows):
                self.native = copy.deepcopy(rows)
                self.persist()
                with self.assertRaises(EvalKitError):
                    self.proof()
        for field, value in (("id", "other"), ("cwd", str(self.trial))):
            self.native = copy.deepcopy(original)
            self.native[0]["payload"][field] = value
            self.persist()
            with self.assertRaises(EvalKitError):
                self.proof()

    def test_unsafe_missing_and_partial_recording_refuse(self):
        original = self.path.read_bytes()
        for suffix in (b"{", b'{"type":"unknown"}', b'not-json\n', b'[]\n'):
            self.path.write_bytes(original + suffix)
            with self.assertRaises(EvalKitError):
                self.proof()
        self.path.write_bytes(original)
        outside = self.trial / "outside.jsonl"
        outside.write_bytes(original)
        self.path.unlink()
        self.path.symlink_to(outside)
        with self.assertRaises(EvalKitError):
            self.proof()
        self.path.unlink()
        os.link(outside, self.path)
        with self.assertRaises(EvalKitError):
            self.proof()
        self.path.unlink()
        with self.assertRaises(EvalKitError):
            self.proof()
        self.history["thread"]["path"] = str(outside)
        with self.assertRaises(EvalKitError):
            self.proof()

    def test_captured_request_receipt_errors_duplicates_and_order_refuse(self):
        inputs, outputs = copy.deepcopy(self.inputs), copy.deepcopy(self.outputs)
        for variant in ("duplicate", "failed", "wrong-thread", "wrong-item", "missing", "error", "wrong-ack",
                        "wrong-read", "order", "unknown-arrival"):
            with self.subTest(variant=variant):
                self.inputs, self.outputs = copy.deepcopy(inputs), copy.deepcopy(outputs)
                if variant == "duplicate":
                    self.inputs.append(self.inputs[0])
                elif variant == "failed":
                    self.inputs.append({"send_failed": {"id": 4}})
                elif variant == "wrong-thread":
                    self.inputs[0]["request"]["params"]["threadId"] = "other"
                elif variant == "wrong-item":
                    self.inputs[0]["request"]["params"]["items"] = []
                elif variant == "missing":
                    self.outputs.pop()
                elif variant == "error":
                    self.outputs[0]["event"]["error"] = {"message": "Synthetic"}
                elif variant == "wrong-ack":
                    self.outputs[0]["event"]["result"] = {"other": True}
                elif variant == "wrong-read":
                    self.outputs[1]["event"]["result"] = {}
                elif variant == "order":
                    self.outputs[0]["native_received_monotonic"] = 10
                else:
                    self.outputs[0].pop("arrival_provenance")
                self.persist()
                with self.assertRaises(EvalKitError):
                    self.proof()

    def test_caller_stop_prevents_owned_helper_and_forward_work(self):
        stop = threading.Event()
        stop.set()
        with self.assertRaises(CallerStopped):
            c.retained_fault(self.trial, self.history, {}, check_forward=lambda: check_stop(stop))
        self.assertFalse((self.trial / "retained-item.helper.json").exists())

    def test_caller_stop_after_helper_launch_preserves_actual_exit(self):
        stop, calls = threading.Event(), []

        def forward():
            calls.append(True)
            if len(calls) > 1:
                stop.set()
            check_stop(stop)

        with self.assertRaises(CallerStopped):
            c.retained_fault(self.trial, self.history, {}, check_forward=forward)
        result = json.loads((self.trial / "retained-item.helper.json").read_text())
        self.assertEqual(result["stopped"], "CallerStopped")
        self.assertIs(type(result["exit_code"]), int)
        self.assertTrue(result["cleanup"]["children_exit_verified"])
        self.assertTrue((self.trial / "retained-item.stdout").is_file())
        self.assertTrue((self.trial / "retained-item.stderr").is_file())
