import base64
import json
import os
import stat
import subprocess
import sys
import tempfile
import textwrap
import time
import tomllib
import unittest
from collections import deque
from pathlib import Path
from unittest.mock import patch

from evalkit import analysis, config as cfgmod, decisions, live, prepare
from evalkit.adapters import codex_appserver as cas
from evalkit.adapters import codex_cli, codex_config
from evalkit.util import EvalKitError, read_json
from tests.synth import make_skill_repo
from tests.test_prepare import BASE

THREAD = "thread-root"


class ClientVersionTests(unittest.TestCase):
    def test_private_version_home_is_removed_on_success_and_failure(self):
        with tempfile.TemporaryDirectory() as root:
            controller = Path(root) / "controller"
            controller.mkdir(mode=0o700)
            for outcome in (subprocess.CompletedProcess([], 0, "client synthetic-test\n"),
                            subprocess.CompletedProcess([], 1, "client synthetic-test\n"),
                            OSError("synthetic launch failure"), subprocess.TimeoutExpired("client", 30)):
                with self.subTest(outcome=type(outcome).__name__, code=getattr(outcome, "returncode", None)):
                    homes = []

                    def probe(*args, **kwargs):
                        home = Path(kwargs["env"]["HOME"])
                        homes.append(home)
                        self.assertEqual(home.parent, controller)
                        self.assertEqual(stat.S_IMODE(home.stat().st_mode), 0o700)
                        self.assertEqual(kwargs["cwd"], home)
                        self.assertEqual(kwargs["env"]["CODEX_HOME"], str(home))
                        self.assertEqual(kwargs["env"]["TMPDIR"], str(home / ".tmp"))
                        self.assertEqual(stat.S_IMODE((home / ".tmp").stat().st_mode), 0o700)
                        self.assertEqual(set(kwargs["env"]), {"HOME", "CODEX_HOME", "TMPDIR", "PATH", "LC_ALL"})
                        (home / ".codex" / "tmp").mkdir(parents=True)
                        if isinstance(outcome, Exception):
                            raise outcome
                        return outcome

                    with patch.object(live.subprocess, "run", side_effect=probe):
                        result = live._reported_client_version(Path("/synthetic/client"), controller)
                    self.assertEqual(result, ["client", "synthetic-test"] if getattr(outcome, "returncode", None) == 0 else [])
                    self.assertEqual(len(homes), 1)
                    self.assertFalse(homes[0].exists())
                    self.assertEqual(list(controller.iterdir()), [])


class FakeTransport:
    """Scripted App Server peer. No process, no model."""

    def __init__(self, *, turn_script=None):
        self.out = deque()
        self.sent = []
        self.closed = False
        self.turn_script = turn_script or (lambda: [{"method": "item/agentMessage/delta", "params": {}},
                                                    {"method": "turn/completed", "params": {"threadId": THREAD, "turn": {"id": "t1", "status": "completed"}}}])

    def send(self, m):
        self.sent.append(m)
        if "id" in m and "method" in m:
            r = {"initialize": {"userAgent": "fake"}, "config/read": {"config": {}}, "thread/start": {"thread": {"id": THREAD}},
                 "turn/start": {"turn": {"id": "t1"}}, "turn/interrupt": {}}.get(m["method"], {})
            self.out.append({"id": m["id"], "result": r})
            if m["method"] == "turn/start":
                self.out.extend(self.turn_script())

    def recv(self, timeout):
        if self.out:
            return self.out.popleft()
        time.sleep(min(timeout, 0.01))  # honor the timeout like a real transport (no busy loop)
        return None

    @property
    def ended(self):
        return self.closed and not self.out

    def close(self):
        self.closed = True


class AdapterTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)  # registered first, so it runs after every session cleanup
        self.root = Path(self.tmp.name)
        self.trial = self.root / "trial"
        self.trial.mkdir()

    def session(self, trial=None, **kw):
        t = FakeTransport(**kw)
        s = cas.AppServerSession(t, trial or self.trial, fsync=False)
        self.addCleanup(s.close, grace_s=1)
        return s, t

    def test_protocol_recording_layout_matches_analyzer(self):
        s, t = self.session()
        s.initialize()
        s.config_read(self.root)
        s.thread_start(cwd=self.root, model="m")
        s.turn_start("hello", model="m", effort="high", initial=True)
        out = s.pump(deadline_s=1, stop_on=cas.is_root_terminal(THREAD))
        self.assertEqual(out["status"], "stopped")
        s.close()
        self.assertTrue(t.closed)
        reqs = [json.loads(l)["request"]["method"] for l in (self.trial / "protocol-input.jsonl").read_text().splitlines()]
        self.assertEqual(reqs, ["initialize", "initialized", "config/read", "thread/start", "turn/start"])
        self.assertEqual(read_json(self.trial / "thread-start.json")["thread"]["id"], THREAD)
        p = analysis.analyze_protocol(self.trial, THREAD)
        self.assertEqual(len(p["client_turn_starts"]), 1)
        self.assertEqual(p["material_events"], 1)
        self.assertEqual(p["liveness_only_events"], 1)

    def test_no_silent_retry_on_timeout_and_errors_surface(self):
        s, t = self.session()
        t.send = lambda m: t.sent.append(m)  # peer never answers
        with self.assertRaises(EvalKitError):
            s.request("initialize", {}, timeout=0.2)
        self.assertEqual(len([m for m in t.sent if m.get("method") == "initialize"]), 1)
        other = self.root / "trial2"
        other.mkdir()
        s2, t2 = self.session(trial=other)
        t2.send = lambda m: t2.out.append({"id": m["id"], "error": {"code": -1, "message": "bad"}})
        with self.assertRaises(EvalKitError):
            s2.request("thread/start", {}, timeout=1)

    def test_server_request_is_never_auto_answered_and_needs_a_decision_record(self):
        script = lambda: [{"id": 41, "method": "item/tool/requestUserInput", "params": {"threadId": THREAD}}]
        s, t = self.session(turn_script=script)
        s.initialize(); s.thread_start(cwd=self.root, model="m"); s.turn_start("go", model="m", effort="high", initial=True)
        out = s.pump(deadline_s=1, stop_on=cas.is_root_terminal(THREAD))
        self.assertEqual(out["message"]["method"], "item/tool/requestUserInput")
        self.assertEqual(s.live_state()["unanswered_server_requests"], ["41"])
        self.assertFalse(any(m.get("id") == 41 for m in t.sent))  # nothing sent by itself
        with self.assertRaises(EvalKitError):
            s.answer_server_request(41, {"answer": "yes"}, decision_seq=None)
        s.answer_server_request(41, {"answer": "yes"}, decision_seq=1)
        self.assertTrue(any(m.get("id") == 41 and "result" in m for m in t.sent))
        with self.assertRaises(EvalKitError):  # cannot answer twice
            s.answer_server_request(41, {}, decision_seq=2)
        t.out.extend(script())  # duplicate arriving after the answer is still captured
        s.config_read(self.root)  # round-trip after the repeat, so the pump has processed it
        self.assertEqual(s.live_state()["unanswered_server_requests"], [])
        s.close()
        rows = [json.loads(line).get("event", {}) for line in (self.trial / "protocol-output.jsonl").read_text().splitlines()]
        self.assertEqual(sum(event.get("id") == 41 for event in rows), 2)

    def test_non_initial_turn_needs_a_decision_record(self):
        s, t = self.session()
        s.initialize(); s.thread_start(cwd=self.root, model="m")
        with self.assertRaises(EvalKitError):
            s.turn_start("steer", model="m", effort="high")
        s.turn_start("steer", model="m", effort="high", decision_seq=3)
        start = s.turn_starts[0]
        self.assertEqual({k: v for k, v in start.items() if k != "started_monotonic"},
                         {"origin": "decision", "decision_seq": 3, "turn": "t1"})
        self.assertIsInstance(start["started_monotonic"], (int, float))
        s.close()

    def test_pending_child_and_root_state_tracking(self):
        script = lambda: [{"method": "turn/started", "params": {"threadId": THREAD, "turn": {"id": "t1"}}},
                          {"method": "turn/started", "params": {"threadId": "child", "turn": {"id": "c1"}}},
                          {"method": "turn/completed", "params": {"threadId": THREAD, "turn": {"id": "t1", "status": "completed"}}}]
        s, t = self.session(turn_script=script)
        s.initialize(); s.thread_start(cwd=self.root, model="m"); s.turn_start("go", model="m", effort="high", initial=True)
        s.pump(deadline_s=1, stop_on=cas.is_root_terminal(THREAD))
        st = s.live_state()
        self.assertIsNone(st["root_active_turn"])
        self.assertEqual(st["pending_child_threads"], ["child"])
        r = s.close()
        self.assertEqual(r["unresolved_at_shutdown"]["pending_child_threads"], ["child"])
        self.assertTrue(r["capture_drain_complete"])

    def test_deadline_does_not_interrupt(self):
        s, t = self.session(turn_script=lambda: [])
        s.initialize(); s.thread_start(cwd=self.root, model="m"); s.turn_start("go", model="m", effort="high", initial=True)
        out = s.pump(deadline_s=0.3, stop_on=cas.is_root_terminal(THREAD))
        self.assertEqual(out["status"], "deadline")
        self.assertFalse(any(m.get("method") == "turn/interrupt" for m in t.sent))

    def test_capture_files_are_exclusive(self):
        s, _ = self.session()
        with self.assertRaises(EvalKitError):
            self.session()  # second session on the same trial would overwrite evidence
        s.close()

    # live gating ---------------------------------------------------------------------------------
    def test_require_live_gate(self):
        prepared = {"condition": "base"}
        for bad in (None, {}, {"execute_live": True}, {"execute_live": True, "isolation_attested": True},
                    {"execute_live": True, "isolation_attested": True, "authorized_by": "op", "trial": "other"}):
            with self.assertRaises(EvalKitError):
                cas.require_live(bad, prepared=prepared)
        cas.require_live({"execute_live": True, "isolation_attested": True, "authorized_by": "op", "trial": "base"}, prepared=prepared)

    def prepared_experiment(self, credentials=False):
        repo = make_skill_repo(self.root)
        p = self.root / "exp.toml"
        text = BASE.format(name="live1", scenario="light-tool-library")
        if credentials:
            (self.root / "cred-src.json").write_text("{}")
            text = text.replace("denied_paths = []", 'denied_paths = []\ncredentials = { mode = "copy-file", source = "cred-src.json" }')
        p.write_text(text)
        c = cfgmod.load(p)
        prepare.prepare_experiment(c)
        exp = Path(c["experiment"]["output_root"]) / "live1"
        self.attestation = exp / "controller" / "base.isolation-attestation.json"  # synthetic test record, not a canary result
        cfg_sha = read_json(exp / "trials" / "base" / "prepared.json")["runtime"]["client_config_sha256"]
        # Synthetic values: they exercise the gate only; no canary ran and no client binary was checked.
        self.attestation.write_text(json.dumps({"schema": live.ATTESTATION_SCHEMA, "condition": "base", "result": "enforced",
                                                "client_config_sha256": cfg_sha, "client_version": "synthetic-test",
                                                "client_sha256": "a" * 64, "checks": dict.fromkeys(live.ATTESTATION_CHECKS, True)}))
        return exp / "trials" / "base"

    @property
    def AUTH(self):
        return {"execute_live": True, "isolation_attested": True, "authorized_by": "test-operator", "trial": "base",
                "isolation_attestation": str(self.attestation)}

    def test_run_trial_refuses_without_authorization_and_with_existing_capture(self):
        trial = self.prepared_experiment()
        with self.assertRaises(EvalKitError):
            live.run_trial(trial, authorization={}, transport_factory=lambda **k: FakeTransport())
        self.assertFalse((trial / "protocol-output.jsonl").exists())
        self.assertFalse(live.session_dir(trial).exists())
        (trial / "protocol-output.jsonl").write_text("{}\n")
        with self.assertRaises(EvalKitError):
            live.run_trial(trial, authorization=self.AUTH, transport_factory=lambda **k: FakeTransport())
        self.assertEqual((trial / "protocol-output.jsonl").read_text(), "{}\n")  # existing evidence untouched

    def run_in_thread(self, trial, **kw):
        import threading
        box = {}

        def go():
            try:
                box["rec"] = live.run_trial(trial, authorization=self.AUTH, **{"fsync": False, "poll_s": 0.02, "shutdown_grace_s": 1, **kw})
            except BaseException as exc:  # surfaced by the test
                box["exc"] = exc
        th = threading.Thread(target=go)
        th.start()
        return th, box

    def wait_running(self, trial, timeout=10):
        import time
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            st = live.paths(trial)["status"]
            if st.is_file() and read_json(st).get("state") in ("running", "ended"):
                return read_json(st)
            time.sleep(0.02)
        self.fail("collector did not start")

    def test_collector_is_persistent_and_stops_only_on_request(self):
        trial = self.prepared_experiment(credentials=True)
        cred = self.root / "source-auth.json"
        cred.write_text('{"synthetic":"credential"}')
        th, box = self.run_in_thread(trial, credentials_source=cred, transport_factory=lambda **k: FakeTransport())
        self.wait_running(trial)
        import time
        time.sleep(0.2)  # the initial turn has completed; the collector must still be running
        self.assertTrue(th.is_alive())
        self.assertTrue((trial / "client-home" / "auth.json").exists())
        with self.assertRaises(EvalKitError):  # validation happens before anything is queued
            live.submit(trial, "message", text="x", source="agent", provenance={"origin": "o"})
        cid = live.submit(trial, "message", text="next step", source="controller", provenance={"origin": "test-controller-note"})
        ack = live.wait_ack(trial, cid, timeout=5)
        self.assertEqual(ack["status"], "sent")
        live.wait_ack(trial, live.submit(trial, "stop", reason="done"), timeout=5)
        th.join(10)
        self.assertNotIn("exc", box)
        rec = box["rec"]
        self.assertEqual(rec["status"], "stopped_by_request")
        self.assertTrue(rec["credentials_removed"])
        self.assertEqual(rec["credential_residue"], [])
        self.assertFalse((trial / "client-home" / "auth.json").exists())
        self.assertEqual(read_json(trial / "collector-exit.json")["status"], "stopped_by_request")
        self.assertEqual(oct((trial / "protocol-output.jsonl").stat().st_mode & 0o777), "0o600")
        a = analysis.analyze_protocol(trial, THREAD)
        self.assertEqual(len(a["client_turn_starts"]), 2)
        d = decisions.effective(live.paths(trial)["decisions"])
        self.assertEqual([(r["kind"], r["source"]) for r in d], [("response", "controller")])
        reqs = [json.loads(l)["request"] for l in (trial / "protocol-input.jsonl").read_text().splitlines()]
        self.assertEqual(sum(r.get("method") == "turn/start" for r in reqs), 2)
        with self.assertRaises(EvalKitError):  # second run on the same trial refused
            live.run_trial(trial, authorization=self.AUTH, transport_factory=lambda **k: FakeTransport())
        with self.assertRaises(EvalKitError):  # the session has ended: nothing can be submitted
            live.submit(trial, "stop")

    def test_message_rejected_while_root_turn_active(self):
        trial = self.prepared_experiment()
        th, box = self.run_in_thread(trial, transport_factory=lambda **k: FakeTransport(turn_script=lambda: [
            {"method": "turn/started", "params": {"threadId": THREAD, "turn": {"id": "t1"}}}]))
        self.wait_running(trial)
        ack = live.wait_ack(trial, live.submit(trial, "message", text="x", source="controller", provenance={"origin": "o"}), timeout=5)
        self.assertEqual(ack["status"], "rejected")
        ack = live.wait_ack(trial, live.submit(trial, "interrupt", reason="test", source="controller", provenance={"origin": "o"}), timeout=5)
        self.assertEqual(ack["status"], "sent")
        ack = live.wait_ack(trial, live.submit(trial, "stop", reason="enough", source="controller", provenance={"origin": "o"}), timeout=5)
        self.assertIsInstance(ack["decision_seq"], int)  # a stop with a source is a decision-recorded intervention
        th.join(10)
        self.assertEqual(box["rec"]["status"], "stopped_by_request")
        self.assertEqual([(r["kind"], r["subject"]) for r in decisions.effective(live.paths(trial)["decisions"])],
                         [("intervention", "turn_interrupt"), ("intervention", "session_stop")])

    def test_relative_trial_paths_and_prelaunch_authorization(self):
        trial = self.prepared_experiment(credentials=True)
        log = live.paths(trial)["decisions"]
        decisions.append(log, kind="authorization", source="human", text="Synthetic test authorization",
                         provenance={"origin": "synthetic-test"})
        original = log.read_bytes()
        observed = {}

        def factory(**kw):
            observed.update(kw)
            observed["environment"] = cas.client_environment(kw["home"], kw["workspace"])
            return FakeTransport()

        relative = Path(os.path.relpath(trial))
        th, box = self.run_in_thread(relative, transport_factory=factory)
        try:
            self.wait_running(trial)
            for name in ("trial", "workspace", "home"):
                self.assertTrue(observed[name].is_absolute())
            for name in ("HOME", "CODEX_HOME", "TMPDIR"):
                self.assertTrue(Path(observed["environment"][name]).is_absolute())
            self.assertEqual(log.read_bytes(), original)
        finally:
            live.wait_ack(trial, live.submit(trial, "stop"), timeout=5)
            th.join(10)
        self.assertNotIn("exc", box)
        self.assertTrue(box["rec"]["credentials_removed"])
        self.assertEqual(box["rec"]["credential_residue"], [])

    def test_prelaunch_session_rejects_runtime_state_and_malformed_log(self):
        trial = self.prepared_experiment()
        d = live.session_dir(trial)
        d.mkdir(parents=True)
        for name, content in (("session.json", "{}"), ("decisions.jsonl", "{}\n")):
            f = d / name
            f.write_text(content)
            with self.assertRaises(EvalKitError):
                live.run_trial(trial, authorization=self.AUTH, transport_factory=lambda **k: FakeTransport())
            self.assertFalse((trial / "client-home").exists())
            self.assertEqual(f.read_text(), content)
            f.unlink()
        (d / "decisions.jsonl").symlink_to(self.root / "not-created")
        with self.assertRaises(EvalKitError):
            live.run_trial(trial, authorization=self.AUTH, transport_factory=lambda **k: FakeTransport())

    def test_stop_requested_during_startup_is_honored_before_the_initial_turn(self):
        import threading
        trial = self.prepared_experiment()
        ev = threading.Event(); ev.set()
        t = FakeTransport()
        rec = live.run_trial(trial, authorization=self.AUTH, fsync=False, stop_event=ev, shutdown_grace_s=1,
                             transport_factory=lambda **k: t)
        self.assertEqual(rec["status"], "stopped_by_signal_before_initial_turn")
        self.assertFalse(any(m.get("method") == "turn/start" for m in t.sent))
        self.assertEqual(read_json(live.paths(trial)["status"])["state"], "ended")

    def test_failed_answer_keeps_its_decision_and_the_request_unanswered(self):
        trial = self.prepared_experiment()
        t = FakeTransport(turn_script=lambda: [{"id": 77, "method": "item/tool/requestUserInput", "params": {"threadId": THREAD}}])
        orig = t.send

        def send(m):
            if m.get("id") == 77 and "result" in m:
                raise OSError("peer closed")
            orig(m)
        t.send = send
        th, box = self.run_in_thread(trial, transport_factory=lambda **k: t)
        self.wait_running(trial)
        ack = live.wait_ack(trial, live.submit(trial, "answer", request_id=77, result={"answer": "x"}, source="controller",
                                               provenance={"origin": "o"}), timeout=5)
        self.assertEqual(ack["status"], "failed")
        self.assertIsInstance(ack["decision_seq"], int)
        live.wait_ack(trial, live.submit(trial, "stop"), timeout=5)
        th.join(10)
        self.assertEqual(box["rec"]["shutdown"]["unresolved_at_shutdown"]["unanswered_server_requests"], ["77"])
        lines = [json.loads(l) for l in (trial / "protocol-input.jsonl").read_text().splitlines()]
        self.assertTrue(any((l.get("send_failed") or {}).get("id") == 77 for l in lines))

    def test_turn_starts_that_did_not_take_effect_are_not_counted(self):
        s, t = self.session(turn_script=lambda: [])
        s.initialize(); s.thread_start(cwd=self.root, model="m"); s.turn_start("go", model="m", effort="high", initial=True)
        t.send = lambda m: t.out.append({"id": m["id"], "error": {"code": -1, "message": "busy"}})
        with self.assertRaises(EvalKitError):
            s.turn_start("again", model="m", effort="high", decision_seq=1)

        def boom(m):
            raise OSError("closed")
        t.send = boom
        with self.assertRaises(OSError):
            s.turn_start("third", model="m", effort="high", decision_seq=2)
        s.close()
        p = analysis.analyze_protocol(self.trial, THREAD)
        self.assertEqual(len(p["client_turn_starts"]), 1)
        self.assertEqual(sorted(x["reason"] for x in p["client_turn_starts_not_taken_effect"]), ["error_response", "send_failed"])

    def test_timed_out_delivery_is_outcome_unknown_not_failed(self):
        import threading
        trial = self.prepared_experiment()
        t = FakeTransport()
        orig, starts = t.send, []

        def send(m):
            if m.get("method") == "turn/start":
                starts.append(m)
                if len(starts) > 1:  # the delivered turn starts, but its response arrives after the request timeout
                    t.sent.append(m)
                    threading.Timer(0.6, lambda: t.out.extend([{"id": m["id"], "result": {"turn": {"id": "t2"}}},
                        {"method": "turn/started", "params": {"threadId": THREAD, "turn": {"id": "t2"}}}])).start()
                    return
            orig(m)
        t.send = send
        th, box = self.run_in_thread(trial, request_timeout_s=0.3, transport_factory=lambda **k: t)
        self.wait_running(trial)
        ack = live.wait_ack(trial, live.submit(trial, "message", text="next", source="controller", provenance={"origin": "o"}), timeout=5)
        self.assertEqual(ack["status"], "outcome_unknown")
        self.assertIsInstance(ack["decision_seq"], int)
        import time
        end = time.monotonic() + 5
        while time.monotonic() < end and (read_json(live.paths(trial)["status"]).get("live") or {}).get("root_active_turn") != "t2":
            time.sleep(0.05)
        self.assertEqual(read_json(live.paths(trial)["status"])["live"]["root_active_turn"], "t2")  # it did take effect
        live.wait_ack(trial, live.submit(trial, "stop"), timeout=5)
        th.join(10)

    def test_commands_left_after_stop_are_acknowledged_as_not_processed(self):
        trial = self.prepared_experiment()
        th, box = self.run_in_thread(trial, poll_s=2, transport_factory=lambda **k: FakeTransport())
        self.wait_running(trial)
        stop = live.submit(trial, "stop")
        late = live.submit(trial, "message", text="late", source="controller", provenance={"origin": "o"})  # sorts after stop
        th.join(15)
        self.assertEqual(live.wait_ack(trial, stop, timeout=1)["status"], "accepted")
        self.assertEqual(live.wait_ack(trial, late, timeout=1)["status"], "not_processed_session_ended")
        self.assertEqual(box["rec"]["commands"].get("not_processed_session_ended"), 1)
        self.assertEqual(list(live.paths(trial)["control"].glob("*.json")), [])

    def test_partial_credential_copy_is_removed(self):
        home = self.root / "home"
        src = self.root / "dir-not-file"
        src.mkdir()
        with self.assertRaises(OSError):
            cas.copy_credentials(src, home, existing_capture_paths=[])
        self.assertFalse((home / "auth.json").exists())

    def test_events_before_the_thread_id_and_duplicates_do_not_corrupt_live_state(self):
        s, t = self.session(turn_script=lambda: [])
        orig = t.send

        def send(m):
            if m.get("method") == "thread/start":  # root events arrive before the thread/start response
                t.out.append({"method": "turn/started", "params": {"threadId": THREAD, "turn": {"id": "t0"}}})
                t.out.append({"method": "turn/completed", "params": {"threadId": THREAD, "turn": {"id": "t0", "status": "completed"}}})
                t.out.append({"method": "turn/started", "params": {"threadId": THREAD, "turn": {"id": "t0"}}})  # duplicate
            orig(m)
        t.send = send
        s.initialize(); s.thread_start(cwd=self.root, model="m")
        st = s.live_state()
        self.assertIsNone(st["root_active_turn"])
        self.assertEqual(st["pending_child_threads"], [])

    def test_completed_turns_do_not_reactivate_on_their_first_delayed_start(self):
        s, t = self.session(turn_script=lambda: [])
        s.initialize()
        s.thread_start(cwd=self.root, model="m")
        for thread, turn in ((THREAD, "root-turn"), ("child", "child-turn")):
            t.out.extend([
                {"method": "turn/completed", "params": {"threadId": thread, "turn": {"id": turn, "status": "completed"}}},
                {"method": "turn/started", "params": {"threadId": thread, "turn": {"id": turn}}},
            ])
        s.config_read(self.root)  # both delayed starts preceded this response
        state = s.live_state()
        self.assertIsNone(state["root_active_turn"])
        self.assertEqual(state["pending_child_threads"], [])

    def test_transport_read_failure_does_not_report_complete_drain(self):
        class Broken(FakeTransport):
            def recv(self, timeout):
                if self.out:
                    return self.out.popleft()
                raise OSError("synthetic transport read failure")

        transport = Broken()
        transport.out.append({"method": "peer/lastEvent", "params": {}})
        session = cas.AppServerSession(transport, self.trial, fsync=False)
        self.assertTrue(session.transport_ended.wait(timeout=2))
        record = session.close()
        self.assertFalse(record["capture_drain_complete"])
        self.assertIn("synthetic transport read failure", record["capture_error"])
        self.assertEqual(record["output"]["records"], 1)

    def test_input_capture_failure_cannot_send_or_report_complete_drain(self):
        session, transport = self.session()
        with patch.object(session.inp, "write_record", side_effect=OSError("synthetic input capture failure")):
            with self.assertRaises(OSError):
                session.initialize()
        self.assertEqual(transport.sent, [])
        self.assertTrue(session.transport_ended.is_set())
        record = session.close()
        self.assertFalse(record["capture_drain_complete"])
        self.assertIn("synthetic input capture failure", record["capture_error"])

    def test_credentials_cleaned_and_run_record_written_when_initialize_fails(self):
        trial = self.prepared_experiment(credentials=True)
        cred = self.root / "source-auth.json"
        cred.write_text("{}")

        class Broken(FakeTransport):
            def send(self, m):
                self.sent.append(m)
                if m.get("method") == "initialize":
                    self.out.append({"id": m["id"], "error": {"code": -1, "message": "synthetic start failure"}})
        with self.assertRaises(EvalKitError):
            live.run_trial(trial, authorization=self.AUTH, credentials_source=cred, fsync=False, transport_factory=lambda **k: Broken())
        self.assertFalse((trial / "client-home" / "auth.json").exists())
        rec = read_json(trial / "run-record.json")
        self.assertEqual(rec["status"], "collector_error")
        self.assertTrue(rec["credentials_removed"])
        self.assertEqual(read_json(live.paths(trial)["status"])["state"], "ended")

    def test_credentials_cleaned_even_when_transport_fails(self):
        trial = self.prepared_experiment(credentials=True)
        cred = self.root / "source-auth.json"
        cred.write_text("{}")

        def boom(**k):
            raise RuntimeError("start failed")
        with self.assertRaises(RuntimeError):
            live.run_trial(trial, authorization=self.AUTH, credentials_source=cred, transport_factory=boom)
        self.assertFalse((trial / "client-home" / "auth.json").exists())
        self.assertEqual(read_json(trial / "run-record.json")["status"], "collector_error")

    def test_isolation_attestation_must_be_a_controller_owned_record(self):
        trial = self.prepared_experiment()
        outside = self.root / "attest.json"
        outside.write_text(self.attestation.read_text())
        bad = {**self.AUTH}
        for value in (None, str(outside)):
            bad["isolation_attestation"] = value
            with self.assertRaises(EvalKitError):
                live.run_trial(trial, authorization=bad, transport_factory=lambda **k: FakeTransport())
        good = json.loads(self.attestation.read_text())
        failed_check = dict(good["checks"], network_matches_config=False)
        missing_check = {k: v for k, v in good["checks"].items() if k != "protected_paths_denied"}
        for wrong in ({**good, "condition": "cand"}, {**good, "client_config_sha256": "0" * 64},
                      {k: v for k, v in good.items() if k != "client_config_sha256"},
                      {**good, "checks": failed_check}, {**good, "checks": missing_check},
                      {k: v for k, v in good.items() if k != "client_sha256"}, {**good, "client_sha256": "not-a-hash"},
                      {**good, "client_version": " "}):
            # another condition / rendered config / none named; a failed or missing canary check; no client identity
            self.attestation.write_text(json.dumps(wrong))
            with self.assertRaises(EvalKitError):
                live.run_trial(trial, authorization=self.AUTH, transport_factory=lambda **k: FakeTransport())
        self.attestation.write_text(json.dumps(good))
        # The default transport launches only the executable whose hash the attestation names (the synthetic hash matches none).
        with self.assertRaisesRegex(EvalKitError, "does not match the client"):
            live.run_trial(trial, authorization=self.AUTH)
        self.assertFalse(live.session_dir(trial).exists())

    def test_credential_mode_cross_check(self):
        trial = self.prepared_experiment()  # prepared without credentials
        cred = self.root / "a.json"
        cred.write_text("{}")
        with self.assertRaises(EvalKitError):
            live.run_trial(trial, authorization=self.AUTH, credentials_source=cred, transport_factory=lambda **k: FakeTransport())
        self.assertFalse((trial / "client-home").exists())

    def test_client_config_tamper_blocks_launch(self):
        trial = self.prepared_experiment()
        cfg = trial.parent.parent / "controller" / "base.client-config.toml"
        cfg.write_text(cfg.read_text().replace("enabled = false", "enabled = true"))
        self.assertFalse(prepare.verify_prepared(trial.parent.parent)["ok"])
        with self.assertRaises(EvalKitError):
            live.run_trial(trial, authorization=self.AUTH, transport_factory=lambda **k: FakeTransport())

    def test_credentials_never_placed_over_existing_capture(self):
        home = self.root / "home"
        cap = self.root / "cap.jsonl"
        cap.write_text("x")
        src = self.root / "a.json"
        src.write_text("{}")
        with self.assertRaises(EvalKitError):
            cas.copy_credentials(src, home, existing_capture_paths=[cap])
        self.assertFalse((home / "auth.json").exists())

    # real transport against a fake client stub (no inference) ----------------------------------------
    def test_stdio_transport_with_fake_client_stub(self):
        stub = self.root / "fake_codex.py"
        long_garbage = "x" * 5000
        stub.write_text(textwrap.dedent(f'''
            import json, sys
            for line in sys.stdin:
                m = json.loads(line)
                if "id" in m:
                    print(json.dumps({{"id": m["id"], "result": {{"thread": {{"id": "stub-thread"}}}}}}), flush=True)
                    print("{long_garbage}", flush=True)
                    sys.stdout.buffer.write(b"\\xff\\n")
                    sys.stdout.buffer.flush()
            print(json.dumps({{"method": "late/atEof", "params": {{}}}}), flush=True)
        '''))
        t = cas.StdioTransport([sys.executable, str(stub)], cwd=self.root, env={"PATH": os.environ["PATH"]}, stderr_path=self.root / "err.txt")
        s = cas.AppServerSession(t, self.trial, fsync=False)
        r = s.thread_start(cwd=self.root, model="m")
        self.assertEqual(r["thread"]["id"], "stub-thread")
        res = s.close(grace_s=5)
        self.assertEqual(res["termination"]["method"], "stdin_eof")
        self.assertEqual(res["termination"]["exit_code"], 0)
        self.assertTrue(res["capture_drain_complete"])
        rows = [json.loads(l) for l in (self.trial / "protocol-output.jsonl").read_text().splitlines()]
        self.assertEqual(rows[1]["unparseable_line"].strip(), long_garbage)  # kept in full, never truncated
        self.assertEqual(base64.b64decode(rows[2]["raw_bytes_base64"]), b"\xff\n")
        self.assertEqual(rows[-1]["event"]["method"], "late/atEof")  # emitted during shutdown, still captured

    def test_client_environment_is_minimal(self):
        env = cas.client_environment(Path("/h"), Path("/w"))
        self.assertEqual(set(env), {"PATH", "HOME", "CODEX_HOME", "TMPDIR", "LC_ALL"})

    def test_file_auth_shapes_copy_and_cleanup_without_secret_evidence(self):
        secret = "SYNTHETIC-FILE-AUTH-SECRET"
        for index, data in enumerate(({"OPENAI_API_KEY": secret},
                                      {"auth_mode": "chatgpt", "tokens": {"access_token": secret, "refresh_token": secret}})):
            source, home = self.root / f"source-{index}.json", self.root / f"home-{index}"
            source.write_text(json.dumps(data))
            cas.copy_credentials(source, home, existing_capture_paths=[])
            self.assertEqual((home / "auth.json").read_bytes(), source.read_bytes())
            self.assertEqual(stat.S_IMODE((home / "auth.json").stat().st_mode), 0o600)
            self.assertTrue(cas.remove_credentials(home))
            self.assertFalse((home / "auth.json").exists())

    def test_automatic_prepared_source_cleanup_on_transport_failure(self):
        trial = self.prepared_experiment(credentials=True)
        secret = "SYNTHETIC-STARTUP-SECRET"
        (self.root / "cred-src.json").write_text(json.dumps({"OPENAI_API_KEY": secret}))

        def fail(**kwargs):
            self.assertTrue((kwargs["home"] / "auth.json").is_file())
            raise RuntimeError("synthetic transport startup failure")

        with self.assertRaisesRegex(RuntimeError, "synthetic transport startup failure"):
            live.run_trial(trial, authorization=self.AUTH, transport_factory=fail, fsync=False, shutdown_grace_s=1)
        rec = read_json(trial / "run-record.json")
        self.assertTrue(rec["credentials_removed"])
        self.assertEqual(rec["credential_residue"], [])
        for name in ("run-record.json", "collector-exit.json"):
            self.assertNotIn(secret, (trial / name).read_text())

    def test_command_builders_and_config_rendering(self):
        self.assertEqual(cas.app_server_command("bin")[:2], ["bin", "app-server"])
        self.assertEqual(codex_cli.command("m", "high")[0], "codex")
        cfg = codex_config.render_client_config(executor={"model": "m", "effort": "high"}, isolation={"denied_paths": [], "network": False},
                                                 features={"x": True}, workspace=Path("/w"))
        self.assertIn('model = "m"', cfg)
        self.assertIn("x = true", cfg)
        for path in codex_config.default_denied_paths():
            self.assertIn(f'"{path}" = "none"', cfg)  # explicit [] cannot remove the baseline
        self.assertIn("auth", codex_config.render_client_config(executor={"model": "m", "effort": "h"}, isolation={}, features={},
                                                                workspace=Path("/w"), credentials_mode="copy-file"))

    def test_protected_and_controller_paths_render_as_denied_last(self):
        cfg = codex_config.render_client_config(
            executor={"model": "m", "effort": "h"}, features={}, workspace=Path("/w"),
            isolation={"denied_paths": [], "writable_paths": ["/exp/controller"], "protected_paths": ["/secret"]},
            controller_owned=["/exp/controller", "/exp/trials/other"])
        fs = cfg.split("filesystem = { ", 1)[1].split(" }", 1)[0]
        for path in ("/exp/controller", "/exp/trials/other", "/secret"):
            self.assertIn(f'"{path}" = "none"', fs)
        self.assertNotIn('"/exp/controller" = "write"', fs)

    def test_project_trust_is_independent_of_hook_activation(self):
        rendered = []
        for recovery, project_trust in ((False, False), (False, True), (True, True)):
            cfg = codex_config.render_client_config(executor={"model": "m", "effort": "high"},
                features={}, isolation={"network": False}, workspace=Path("/w"),
                recovery=recovery, project_trust=project_trust)
            value = tomllib.loads(cfg)
            self.assertEqual(value.get("projects", {}),
                {"/w": {"trust_level": "trusted"}} if project_trust else {})
            self.assertEqual(value["features"].get("hooks", False), recovery)
            value.pop("projects", None)
            value["features"].pop("hooks", None)
            rendered.append(value)
        self.assertEqual(rendered[0], rendered[1])
        self.assertEqual(rendered[1], rendered[2])


if __name__ == "__main__":
    unittest.main()
