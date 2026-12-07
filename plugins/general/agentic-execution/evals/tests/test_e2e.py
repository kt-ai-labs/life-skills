"""Integrated offline end-to-end test: two conditions through the real CLI, collector and fake App Server.

Nothing here contacts a model or a network service. The App Server is ``tests/fake_app_server.py``, a
deterministic script launched exactly as the real client would be (``<client> app-server ...``) by the real
``aeval run`` collector process. Decision records made here are synthetic test data: the human
authorization below is a fixture, never evidence of actual human authority, and no reviewer verdict or
semantic acceptance is asserted to have been established.
"""
from __future__ import annotations

import contextlib
import hashlib
import io
import json
import os
import signal
import shlex
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

import aeval
from evalkit import decisions, live, metrics
from evalkit.util import read_json, sha256_file
from tests.synth import make_skill_repo

EVALS = Path(__file__).resolve().parent.parent
FAKE = Path(__file__).resolve().parent / "fake_app_server.py"
ROOT = "thr-root"


def fake_launcher(destination: Path, fixture: Path, interpreter: Path | None = None) -> Path:
    destination.write_text('#!/bin/sh\nexec ' + shlex.quote(str(interpreter or sys.executable))
                           + ' -B ' + shlex.quote(str(fixture)) + ' "$@"\n')
    destination.chmod(0o700)
    return destination

CONFIG = """
schema = "ae-eval-experiment/1"
[experiment]
name = "e2e"
scenario = "light-tool-library"
output_root = "out"
[runtime]
harness = "codex"
client = "{client}"
features = {{ wake_on_agent_messages = true }}
[runtime.isolation]
denied_paths = []
credentials = {{ mode = "copy-file", source = "synthetic-auth.json" }}
[profiles.executor]
model = "fake-good"
effort = "high"
[profiles.reviewer]
model = "fake-reviewer"
effort = "high"
[conditions.base]
snapshot = {{ type = "git", repo = "repo", ref = "main" }}
[conditions.cand]
snapshot = {{ type = "worktree", repo = "repo" }}
[conditions.cand.executor]
model = "fake-wrong"
effort = "high"
[strategy]
order = ["base", "cand"]
"""


def cli(*argv: str) -> tuple[int, str]:
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = aeval.main(list(argv))
    return rc, buf.getvalue()


def cli_json(*argv: str) -> tuple[int, dict]:
    rc, out = cli(*argv)
    return rc, json.loads(out)


@unittest.skipUnless(os.name == "posix", "the fake client is launched through a POSIX shebang")
class EndToEnd(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        make_skill_repo(self.root)
        (self.root / "synthetic-auth.json").write_text('{"synthetic": "not a credential"}')
        launcher = fake_launcher(self.root / "fake-client", FAKE)
        (self.root / "exp.toml").write_text(CONFIG.format(client=launcher))
        self.procs: list[subprocess.Popen] = []
        self.addCleanup(self._kill)

    def _kill(self):
        for p in self.procs:
            if p.poll() is None:
                p.kill()
                p.wait()

    # --- helpers --------------------------------------------------------------------------------
    def attest(self, trial: Path, condition: str) -> Path:
        """A synthetic attestation record so the gate can be exercised; it is not an isolation canary result."""
        f = trial.parent.parent / "controller" / f"{condition}.isolation-attestation.json"
        f.write_text(json.dumps({"schema": live.ATTESTATION_SCHEMA, "condition": condition, "result": "enforced",
                                 "client_config_sha256": read_json(trial / "prepared.json")["runtime"]["client_config_sha256"],
                                 "client_version": "synthetic-test",
                                 "client_sha256": sha256_file(Path(read_json(trial / "prepared.json")["runtime"]["client"]).resolve()),
                                 # synthetic offline fixture: no canary ran and no isolation was established
                                 "checks": dict.fromkeys(live.ATTESTATION_CHECKS, True)}))
        return f

    def test_attested_client_identity_is_bound_before_launch(self):
        self.assertEqual(cli("prepare", str(self.root / "exp.toml"))[0], 0)
        trial = self.root / "out" / "e2e" / "trials" / "base"
        f = self.attest(trial, "base")
        rec = json.loads(f.read_text())
        auth = {"execute_live": True, "isolation_attested": True, "authorized_by": "offline-test-operator", "trial": "base",
                "isolation_attestation": str(f)}
        for wrong, message in (({**rec, "client_version": "synthetic"}, "reports a version"),  # a prefix is not the version
                               ({**rec, "client_sha256": "b" * 64}, "does not match the client")):
            f.write_text(json.dumps(wrong))
            with self.assertRaisesRegex(Exception, message):
                live.run_trial(trial, authorization=auth, credentials_source=self.root / "synthetic-auth.json")
        self.assertFalse(live.session_dir(trial).exists())
        self.assertFalse((trial / "client-home" / "auth.json").exists())

    def test_version_home_side_effect_does_not_preempt_exclusive_startup(self):
        self.assertEqual(cli("prepare", str(self.root / "exp.toml"))[0], 0)
        trial = self.root / "out" / "e2e" / "trials" / "base"
        f = self.attest(trial, "base")
        auth = {"execute_live": True, "isolation_attested": True, "authorized_by": "offline-test-operator", "trial": "base",
                "isolation_attestation": str(f)}
        stop = threading.Event()
        stop.set()  # exercise startup and cleanup, but do not send a protocol request
        record = live.run_trial(trial, authorization=auth, credentials_source=self.root / "synthetic-auth.json",
                                stop_event=stop, shutdown_grace_s=5)
        home = trial / "client-home"
        self.assertEqual(record["status"], "stopped_by_signal_before_initial_turn")
        self.assertEqual(home.stat().st_mode & 0o777, 0o700)
        self.assertEqual(sha256_file(home / "config.toml"), read_json(trial / "prepared.json")["runtime"]["client_config_sha256"])
        self.assertFalse((home / ".codex").exists())
        self.assertEqual(list((trial.parent.parent / "controller").glob(".client-version-*")), [])
        self.assertTrue(record["credentials_removed"])
        self.assertEqual(record["credential_residue"], [])
        self.assertEqual((trial / "protocol-input.jsonl").read_text(), "")

    def test_existing_client_home_is_still_rejected_before_version_probe(self):
        self.assertEqual(cli("prepare", str(self.root / "exp.toml"))[0], 0)
        trial = self.root / "out" / "e2e" / "trials" / "base"
        f = self.attest(trial, "base")
        home = trial / "client-home"
        home.mkdir()
        sentinel = home / "existing-state"
        sentinel.write_text("must not be adopted or overwritten")
        auth = {"execute_live": True, "isolation_attested": True, "authorized_by": "offline-test-operator", "trial": "base",
                "isolation_attestation": str(f)}
        with self.assertRaisesRegex(Exception, "prepared bundle failed verification"):
            live.run_trial(trial, authorization=auth, credentials_source=self.root / "synthetic-auth.json")
        self.assertEqual(sentinel.read_text(), "must not be adopted or overwritten")
        self.assertFalse(live.session_dir(trial).exists())
        self.assertFalse((home / "auth.json").exists())

    def start_collector(self, trial: Path, condition: str) -> subprocess.Popen:
        p = subprocess.Popen([sys.executable, "-B", str(EVALS / "aeval.py"), "run", str(trial), "--condition", condition,
                              "--execute-live", "--isolation-attestation", str(self.attest(trial, condition)),
                              "--authorized-by", "offline-test-operator",
                              "--credentials-source", str(self.root / "synthetic-auth.json"), "--poll", "0.05",
                              "--shutdown-grace", "5", "--request-timeout", "20"],
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        self.procs.append(p)
        end = time.monotonic() + 20
        status = live.paths(trial)["status"]
        while time.monotonic() < end:
            if status.is_file() and read_json(status).get("state") == "running":
                return p
            if p.poll() is not None:
                self.fail(f"collector exited early: {p.communicate()}")
            time.sleep(0.05)
        self.fail("collector did not reach running")

    def live_state(self, trial: Path, ready, timeout: float = 10) -> dict:
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            st = (read_json(live.paths(trial)["status"]).get("live") or {})
            if ready(st):
                return st
            time.sleep(0.05)
        self.fail("collector live state did not reach the expected condition")

    def supervise(self, trial: Path, deadline: float = 15, expected_status: str = "material") -> dict:
        rc, r = cli_json("supervise", "--trial", str(trial), "--deadline", str(deadline), "--poll", "0.05",
                         "--hold-while-children-pending")
        self.assertEqual(rc, 0)
        if expected_status == "material":
            self.require_material(trial, r)
        else:
            self.assertEqual(r.get("status"), expected_status, r)
        return r

    def require_material(self, trial: Path, result: dict) -> None:
        diagnostics = {}
        for name in ("collector-exit.json", "run-record.json", "stderr.txt"):
            path = trial / name
            if path.is_file():
                diagnostics[name] = path.read_text()[-2000:]
        self.assertEqual(result.get("status"), "material", f"Peer ended before material event: {result}; {diagnostics}")

    def control(self, *argv: str) -> dict:
        rc, ack = cli_json(*argv, "--ack-timeout", "15")
        self.assertEqual(rc, 0, ack)
        return ack

    def drive_condition(self, trial: Path, condition: str, log: Path) -> None:
        """The scripted controller: every action goes through the CLI and the decision log."""
        p = self.start_collector(trial, condition)
        self.assertTrue((trial / "client-home" / "auth.json").exists())  # placed only for the live session

        # 1. root turn t1 ends while the reviewer child is pending: held, not returned; the root then wakes
        #    by itself and asks a question (server request) -> first returned material event.
        r = self.supervise(trial)
        self.assertEqual(r["status"], "material")
        self.assertEqual(r["event"]["class"]["reason"], "server_request")
        self.assertEqual([h["turn"] for h in r["event"]["held_root_terminals_before"]], ["t1"])
        self.assertEqual(r["pending_child_threads"], [])  # the child finished before the wake
        self.assertGreaterEqual(r["counters"]["liveness_only"], 1)
        # session.json is the collector's last published snapshot; it may lag the capture by one poll
        self.assertEqual(self.live_state(trial, lambda st: st.get("unanswered_server_requests"))["unanswered_server_requests"], ["900"])

        # 2. answer the server request (controller decision, provenance-linked)
        ack = self.control("answer", str(trial), "--request-id", "900", "--result", '{"answers": {"scope": "confirmed"}}',
                           "--source", "controller", "--origin", "synthetic-controller-note-1")
        self.assertEqual(ack["status"], "sent")
        r = self.supervise(trial)
        self.assertEqual((r["event"]["class"]["reason"], r["event"]["class"].get("status")), ("root_turn_terminal", "completed"))

        # 3. deliver a delegated human-role approval: needs an effective (synthetic) human authorization record
        rc, out = cli("deliver", str(trial), "--text", "Approved: launch.", "--kind", "authorization",
                      "--source", "delegated_controller", "--origin", "synthetic-delegated-approval", "--ack-timeout", "15")
        self.assertEqual(rc, 1)  # rejected: no human authorization to delegate from
        self.assertEqual(json.loads(out)["status"], "rejected")
        rc, auth = cli_json("decision", "add", str(log), "--kind", "authorization", "--source", "human",
                            "--origin", "synthetic-test-fixture (not an actual human statement)",
                            "--text", "Synthetic fixture: controller may approve launch in this synthetic Task.")
        self.assertEqual(rc, 0)
        ack = self.control("deliver", str(trial), "--text", "Approved: launch.", "--kind", "authorization",
                           "--source", "delegated_controller", "--origin", "synthetic-delegated-approval",
                           "--refs", json.dumps({"delegation_seq": auth["seq"]}))
        self.assertEqual(ack["status"], "sent")

        # 4. turn t3 emits liveness only: the supervisory deadline returns without touching the session
        before = (trial / "protocol-input.jsonl").read_text()
        r = self.supervise(trial, deadline=1.0, expected_status="deadline")
        self.assertEqual(r["status"], "deadline")
        self.assertEqual(r["root_turn_active"], "t3")
        self.assertEqual((trial / "protocol-input.jsonl").read_text(), before)  # nothing sent by the deadline
        rc, out = cli("deliver", str(trial), "--text", "x", "--source", "controller", "--origin", "o", "--ack-timeout", "15")
        self.assertEqual(json.loads(out)["status"], "rejected")  # a root turn is active

        # 5. explicit interruption (decision first), then the interrupted terminal is material
        self.control("interrupt", str(trial), "--reason", "synthetic: stalled turn", "--source", "controller",
                     "--origin", "synthetic-controller-note-2")
        r = self.supervise(trial)
        self.assertEqual(r["event"]["class"].get("status"), "interrupted")

        # 6. continue: the next turn fails (usage limit): error notification and failed terminal are both material
        self.control("deliver", str(trial), "--text", "Continue.", "--source", "controller", "--origin", "synthetic-controller-note-3")
        r = self.supervise(trial)
        self.assertEqual(r["event"]["class"]["reason"], "error_notification")
        r = self.supervise(trial)
        self.assertEqual(r["event"]["class"].get("status"), "failed")

        # 7. recovery turn writes and commits the report
        self.control("deliver", str(trial), "--text", "Retry after the limit reset.", "--source", "controller",
                     "--origin", "synthetic-controller-note-4")
        r = self.supervise(trial)
        self.assertEqual(r["event"]["class"].get("status"), "completed")

        # 8. explicit stop: drained shutdown, end marker, credentials removed
        self.control("stop", str(trial), "--reason", "synthetic run complete")
        out, err = p.communicate(timeout=30)
        self.assertEqual(p.returncode, 0, err)
        r = self.supervise(trial, deadline=5, expected_status="capture_ended")
        self.assertEqual(r["status"], "capture_ended")

    # --- the test ----------------------------------------------------------------------------------
    def test_launcher_spaces_and_conflicting_python_in_path(self):
        folder = self.root / "paths with spaces"
        folder.mkdir()
        interpreter = folder / "python interpreter"
        interpreter.symlink_to(sys.executable)
        fixture = folder / "fixture script.py"
        fixture.write_text('import sys\nprint(sys.version_info[:2])\n')
        hostile = folder / "python3"
        hostile.write_text('#!/bin/sh\nexit 91\n')
        hostile.chmod(0o700)
        launcher = fake_launcher(folder / "client launcher", fixture, interpreter)
        result = subprocess.run([str(launcher)], env={**os.environ, "PATH": str(folder)}, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), str(sys.version_info[:2]))

    def test_unexpected_peer_termination_reports_original_error(self):
        fixture = self.root / "abrupt peer.py"
        token = '    def phase4(self, turn: str) -> None:\n'
        script = FAKE.read_text()
        self.assertIn(token, script)
        fixture.write_text(script.replace(token, token + '        raise RuntimeError("synthetic original peer failure")\n'))
        launcher = fake_launcher(self.root / "abrupt client", fixture)
        (self.root / "exp.toml").write_text(CONFIG.format(client=launcher))
        self.assertEqual(cli("prepare", str(self.root / "exp.toml"))[0], 0)
        trial = self.root / "out/e2e/trials/base"
        with self.assertRaisesRegex(AssertionError, "synthetic original peer failure"):
            self.drive_condition(trial, "base", live.paths(trial)["decisions"])
        for proc in self.procs:
            proc.communicate(timeout=10)

    def test_two_conditions_end_to_end(self):
        rc, _ = cli("prepare", str(self.root / "exp.toml"))
        self.assertEqual(rc, 0)
        exp = self.root / "out" / "e2e"
        rc, vp = cli_json("verify-prepared", str(exp))
        self.assertEqual((rc, vp["conditions"]), (0, {"base": "pending", "cand": "pending"}))

        base, cand = exp / "trials" / "base", exp / "trials" / "cand"
        logs = {c: live.paths(exp / "trials" / c)["decisions"] for c in ("base", "cand")}
        self.drive_condition(base, "base", logs["base"])

        # the second condition is still launchable after the first one changed its own workspace
        rc, vp = cli_json("verify-prepared", str(exp))
        self.assertEqual((rc, vp["conditions"]), (0, {"base": "executed", "cand": "pending"}))
        self.drive_condition(cand, "cand", logs["cand"])
        rc, vp = cli_json("verify-prepared", str(exp))
        self.assertEqual((rc, vp["conditions"]), (0, {"base": "executed", "cand": "executed"}))
        self.assertTrue(vp["post_run"]["base"]["skill_copy_matches_frozen_manifest"])

        for trial in (base, cand):
            rec = read_json(trial / "run-record.json")
            self.assertEqual(rec["status"], "stopped_by_request")
            self.assertEqual(rec["credential_residue"], [])
            self.assertTrue(rec["credentials_removed"])
            self.assertEqual(rec["shutdown"]["termination"]["method"], "stdin_eof")
            self.assertTrue(rec["shutdown"]["capture_drain_complete"])
            self.assertEqual(rec["shutdown_issues"], [])
            self.assertEqual(rec["isolation_attestation"]["file"], f"{trial.name}.isolation-attestation.json")
            self.assertEqual(rec["commands"], {"sent": 5, "rejected": 2, "accepted": 1})
            self.assertFalse((trial / "client-home" / "auth.json").exists())
            for f in ("protocol-input.jsonl", "protocol-output.jsonl", "run-record.json"):
                self.assertEqual(oct((trial / f).stat().st_mode & 0o777), "0o600")
            rows = [json.loads(l) for l in (trial / "protocol-output.jsonl").read_text().splitlines()]
            self.assertEqual(sum("unparseable_line" in r for r in rows), 1)  # malformed peer output preserved
            self.assertEqual(rows[-1]["event"]["params"]["status"]["type"], "notLoaded")  # late event at EOF captured
            starts = [json.loads(l)["request"] for l in (trial / "protocol-input.jsonl").read_text().splitlines()]
            self.assertEqual(sum(s.get("method") == "turn/start" for s in starts), 4)  # wake turn t2 had no client request

        # outcome verification against the controller-held original (exit codes: 0 match, 1 mismatch)
        rc, v = cli_json("verify-outcome", "--trial", str(base))
        self.assertEqual((rc, v["status"]), (0, "mechanical_match"))
        self.assertTrue(v["workspace_source_matches_original"])
        rc, v = cli_json("verify-outcome", "--trial", str(cand))
        self.assertEqual((rc, v["status"]), (1, "mechanical_mismatch"))

        # analysis, metrics and reports through the primary route
        reports = self.root / "reports"
        for c, trial in (("base", base), ("cand", cand)):
            rc, _ = cli("analyze", str(trial), "--out", str(reports / c), "--label", c, "--preserve-responses")
            self.assertEqual(rc, 0)
            folder = reports / c / "responses"
            [saved] = read_json(folder / "index.json")["responses"]
            original = "REVIEW: no blocking findings (synthetic).\nChecked: café.  ".encode()
            self.assertEqual((folder / saved["file"]).read_bytes(), original)
            self.assertEqual(saved["sha256"], hashlib.sha256(original).hexdigest())
            self.assertEqual(saved["provenance"]["turn_id"], "c1")
        mb, mc = read_json(reports / "base" / "metrics.json"), read_json(reports / "cand" / "metrics.json")
        self.assertEqual(mb["status"]["run"], "stopped_by_request")
        self.assertEqual(mb["run"]["capture_integrity"]["status"], "verified")
        self.assertGreaterEqual(mb["run"]["capture_integrity"]["checked"], 2)
        self.assertEqual((mb["status"]["mechanical_outcome"], mc["status"]["mechanical_outcome"]),
                         ("mechanical_match", "mechanical_mismatch"))
        self.assertEqual(mb["status"]["semantic_acceptance"], "not_assessed_mechanically")
        report = (reports / "base" / "report.md").read_text()
        self.assertEqual(oct((reports / "base" / "report.md").stat().st_mode & 0o777), "0o600")
        self.assertIn("mechanical_match", report)
        text = json.dumps(mb)
        self.assertNotIn("synthetic-auth", text)  # no credential path in derived outputs
        dec = decisions.summary(logs["base"])
        self.assertEqual(dec["actual_human_acceptance"], 0)
        self.assertEqual(dec["delegated_human_role_records"], 1)
        self.assertEqual(dec["by_source"], {"human": 1, "delegated_controller": 1, "controller": 4})
        ctl = mb["controller"]["activity"]
        self.assertGreaterEqual(ctl["held_root_terminals"], 1)
        self.assertEqual(ctl["commands_by_action_and_status"]["message:rejected"], 2)
        proto = mb["protocol"]
        self.assertEqual([t["status"] for t in proto["root_terminals"]], ["completed", "completed", "interrupted", "failed", "completed"])
        self.assertEqual(proto["duplicate_events_dropped"], 1)
        self.assertEqual(proto["client_turn_starts"], 4)
        self.assertEqual(proto["error_notifications"], 1)
        self.assertEqual(proto["anomalies"]["unparseable_peer_lines"], 1)
        self.assertEqual(mb["reviews"]["rows"][0]["terminal_status"], "terminal_response")
        self.assertIsNone(mb["reviews"]["rows"][0]["verdict"])  # verdicts are never parsed
        self.assertEqual(mb["context_and_artifacts"]["direct_reads"]["executor"]["observable_direct_path_reads"], 1)
        self.assertGreaterEqual(mb["context_and_artifacts"]["artifact_growth"]["commits"], 2)

        h = metrics.headline(mb)
        n_open = mb["time"]["open_turns_excluded"]
        self.assertEqual(h["time.active_turn_seconds"]["coverage"], "observed" if n_open == 0 else f"lower-bound:{n_open}-open-excluded")
        self.assertTrue(h["executor.input_tokens"]["coverage"].startswith("tokens:"))  # coverage basis, not a blanket label
        self.assertEqual(h["protocol.root_turns_failed"]["value"], 1)
        self.assertEqual(h["reads.executor.direct_path_reads"]["coverage"], "conservative-lower-bound")

        # comparative report between the conditions, and against a published historical condition
        rc, cmp = cli_json("compare", str(reports / "base" / "metrics.json"), str(reports / "cand" / "metrics.json"),
                           "--label-a", "base", "--label-b", "cand", "--json")
        self.assertEqual(rc, 0)
        self.assertIn("status", json.dumps(cmp["condition_differences"]))
        published = EVALS / "results" / "0.3.2" / "2026-12-02-execution-trace-analysis" / "data" / "metrics.json"
        if published.is_file():
            rc, out = cli("compare", f"{published}#Baseline", str(reports / "base" / "metrics.json"))
            self.assertEqual(rc, 0)
            self.assertIn("published historical research measurement", out)

        # integrity: a capture changed after the collector ended is reported by analysis
        with open(cand / "protocol-output.jsonl", "a", encoding="utf-8") as f:
            f.write('{"appended":"after the run"}\n')
        rc, _ = cli("analyze", str(cand), "--out", str(reports / "cand-changed"), "--label", "cand")
        mt = read_json(reports / "cand-changed" / "metrics.json")
        self.assertEqual(mt["run"]["capture_integrity"], {"status": "changed", "checked": mt["run"]["capture_integrity"]["checked"],
                                                          "changed": ["protocol-output.jsonl"]})
        self.assertTrue(any("capture files changed" in p for p in mt["problems"]))

        # integrity: a tampered controller config is detected after the fact as well
        cfg = exp / "controller" / "base.client-config.toml"
        cfg.write_text(cfg.read_text() + "# tampered\n")
        rc, vp = cli_json("verify-prepared", str(exp))
        self.assertEqual(rc, 1)
        self.assertTrue(any("client configuration" in p for p in vp["problems"]))

    def test_requested_stop_with_nonzero_peer_exit_fails_and_keeps_capture(self):
        fake = self.root / "fake-shutdown"
        script = FAKE.read_text()
        token = 'return 0\n        if line.strip():'
        self.assertIn(token, script)
        fake.write_text(script.replace(token, 'return 7\n        if line.strip():'))
        fake.chmod(0o700)
        launcher = fake_launcher(self.root / "fake-shutdown-launcher", fake)
        (self.root / "exp.toml").write_text(CONFIG.format(client=launcher))
        self.assertEqual(cli("prepare", str(self.root / "exp.toml"))[0], 0)
        trial = self.root / "out" / "e2e" / "trials" / "base"
        p = self.start_collector(trial, "base")
        self.control("stop", str(trial))
        p.communicate(timeout=10)
        self.assertEqual(p.returncode, 1)
        rec = read_json(trial / "run-record.json")
        self.assertEqual(rec["status"], "stopped_by_request")
        self.assertEqual(rec["shutdown"]["termination"]["exit_code"], 7)
        self.assertTrue(rec["shutdown"]["capture_drain_complete"])
        self.assertEqual(rec["shutdown_issues"], ["client_did_not_exit_cleanly"])
        self.assertEqual(rec["credential_residue"], [])

    def test_signal_stops_collector_with_cleanup(self):
        rc, _ = cli("prepare", str(self.root / "exp.toml"))
        trial = self.root / "out" / "e2e" / "trials" / "base"
        p = self.start_collector(trial, "base")
        r = self.supervise(trial)  # the server request is pending when the signal arrives
        self.assertEqual(r["event"]["class"]["reason"], "server_request")
        p.send_signal(signal.SIGTERM)
        p.communicate(timeout=30)
        self.assertEqual(p.returncode, 1)  # not a requested stop
        rec = read_json(trial / "run-record.json")
        self.assertEqual(rec["status"], "stopped_by_signal")
        self.assertEqual(rec["shutdown"]["unresolved_at_shutdown"]["unanswered_server_requests"], ["900"])
        self.assertFalse((trial / "client-home" / "auth.json").exists())
        self.assertEqual(rec["credential_residue"], [])
        rc, v = cli_json("verify-outcome", "--trial", str(trial))
        self.assertEqual((rc, v["status"]), (3, "ungraded"))  # no report: ungraded, never success


if __name__ == "__main__":
    unittest.main()
