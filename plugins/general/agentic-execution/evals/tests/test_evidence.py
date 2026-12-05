import json
import os
import tempfile
import unittest
from pathlib import Path

from evalkit import analysis, decisions, evidence, metrics, trialreport
from evalkit.util import EvalKitError, sha256_bytes, sha256_file
from tests.synth import ts
from tests.test_trace import build_trial


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    # capture writer -----------------------------------------------------------------------------
    def test_capture_is_append_only_and_resume_needs_matching_prefix(self):
        p = self.root / "cap.jsonl"
        ticks = iter(range(100))
        with evidence.CaptureWriter(p, kind="event", clock=lambda: next(ticks), utc=lambda: "u") as w:
            w.write({"a": 1})
            w.write({"b": 2})
            state = w.state()
        rows = [json.loads(l) for l in p.read_text().splitlines()]
        self.assertEqual([r["observed_monotonic"] for r in rows], [0, 1])
        with self.assertRaises(EvalKitError):
            evidence.CaptureWriter(p, kind="event")  # never overwrite/append silently
        with self.assertRaises(EvalKitError):
            evidence.CaptureWriter(p, kind="event", resume=True, expected_prefix=(1, "0" * 64))
        with evidence.CaptureWriter(p, kind="event", resume=True, expected_prefix=(state["size"], state["sha256"])) as w2:
            w2.write({"c": 3})
        self.assertEqual(len(p.read_text().splitlines()), 3)
        self.assertEqual(p.read_text().splitlines()[0], json.dumps(rows[0], ensure_ascii=False, separators=(",", ":")))  # prefix untouched
        self.assertEqual(oct(p.stat().st_mode & 0o777), "0o600")

    # responses ----------------------------------------------------------------------------------
    def test_exact_responses_preserved_with_hash_and_provenance(self):
        t = build_trial(self.root / "t")
        a = analysis.analyze_trial(t)
        out = self.root / "responses"
        idx = evidence.preserve_responses(a["review_invocations"], out, source_label="trial-1")
        e = idx[0]
        self.assertTrue(e["preserved"])
        data = (out / e["file"]).read_bytes()
        self.assertEqual(data, b"verdict text\n> quoted line\n")  # exact: no trimming, no normalization
        self.assertEqual(sha256_bytes(data), e["sha256"])
        self.assertEqual(e["sha256"], a["review_invocations"][0]["response"]["sha256"])
        self.assertEqual(e["provenance"]["source"], "trial-1")
        with self.assertRaises(EvalKitError):  # index cannot be silently replaced
            evidence.preserve_responses(a["review_invocations"], out, source_label="trial-1")

    def test_missing_response_is_reported_not_invented(self):
        inv = [{"invocation": 1, "terminal_status": "interrupted_no_terminal_record"}]
        idx = evidence.preserve_responses(inv, self.root / "r2", source_label="x")
        self.assertFalse(idx[0]["preserved"])

    def test_all_terminal_responses_in_one_invocation_are_preserved(self):
        trial = build_trial(self.root / "t")
        trace = trial / "client-home/sessions/child1.jsonl"
        with trace.open("a") as out:
            for timestamp, payload in ((20, {"type": "task_started", "turn_id": "k2"}),
                                       (21, {"type": "task_complete", "turn_id": "k2", "last_agent_message": "résumé\n"})):
                out.write(json.dumps({"type": "event_msg", "timestamp": ts(timestamp), "payload": payload}) + "\n")
        result = analysis.analyze_trial(trial)
        out = self.root / "responses"
        index = evidence.preserve_responses(result["review_invocations"], out, source_label="trial")
        self.assertEqual([x["provenance"]["turn_id"] for x in index], ["k1", "k2"])
        self.assertEqual([(out / x["file"]).read_bytes() for x in index], [b"verdict text\n> quoted line\n", "résumé\n".encode()])
        clean = analysis.strip_for_metrics(result)
        self.assertNotIn("_response_text", json.dumps(clean))
        self.assertNotIn("verdict text", json.dumps(clean))

    def test_fidelity_classes(self):
        orig = "Verdict: ok\nDetail line\n"
        self.assertEqual(evidence.fidelity(orig, orig)["result"], "literal")
        self.assertEqual(evidence.fidelity(orig, "> Verdict: ok\n> Detail line\n")["result"], "blockquote_normalized")
        diff = evidence.fidelity(orig, "Verdict: ok\nDetail line changed\n")
        self.assertEqual(diff["result"], "differs")
        self.assertGreaterEqual(diff["changed_lines"], 1)

    # archive ------------------------------------------------------------------------------------
    def test_archive_excludes_credentials_and_never_follows_symlinks(self):
        src = self.root / "src"
        (src / "client-home/sessions").mkdir(parents=True)
        (src / "client-home/sessions/a.jsonl").write_text("{}\n")
        (src / "client-home/auth.json").write_text('{"token":"secret"}')
        (src / "client-home/state.sqlite").write_text("db")
        (src / "notes.txt").write_text("keep")
        os.symlink("/etc/hosts", src / "client-home/link")
        before = {p: p.read_bytes() for p in src.rglob("*") if p.is_file() and not p.is_symlink()}
        dest = self.root / "arch"
        m = evidence.archive(src, dest, include=["client-home", "notes.txt", "missing"])
        kept = {f["path"] for f in m["files"]}
        self.assertEqual(kept, {"client-home/sessions/a.jsonl", "notes.txt"})
        reasons = {s["path"]: s["reason"] for s in m["skipped"]}
        self.assertEqual(reasons["client-home/auth.json"], "excluded_by_policy")
        self.assertEqual(reasons["client-home/link"], "symlink_not_followed")
        self.assertEqual(reasons["missing"], "missing")
        self.assertTrue(evidence.verify_archive(dest)["ok"])
        self.assertEqual(before, {p: p.read_bytes() for p in src.rglob("*") if p.is_file() and not p.is_symlink()})  # source untouched
        with self.assertRaises(EvalKitError):
            evidence.archive(src, dest, include=["notes.txt"])  # existing destination
        os.chmod(dest / "files/notes.txt", 0o644)
        (dest / "files/notes.txt").write_text("changed")
        self.assertFalse(evidence.verify_archive(dest)["ok"])
        self.assertFalse((self.root / ".arch.archiving").exists())

    def test_archive_inside_source_and_unsafe_paths_rejected(self):
        src = self.root / "src"
        src.mkdir()
        (src / "f").write_text("x")
        with self.assertRaises(EvalKitError):
            evidence.archive(src, src / "inner", include=["f"])
        with self.assertRaises(EvalKitError):
            evidence.archive(src, self.root / "a2", include=["../escape"])

    def test_credential_residue_detection(self):
        (self.root / "h").mkdir()
        (self.root / "h/auth.json").write_text("{}")
        self.assertEqual(evidence.credential_residue(self.root), ["h/auth.json"])

    def test_archive_rejects_linked_ancestors_and_link_replacements(self):
        source = self.root / "source"
        outside = self.root / "synthetic-sibling"
        source.mkdir()
        outside.mkdir()
        marker = outside / "marker"
        marker.write_text("same contents")
        (source / "linked").symlink_to(outside, target_is_directory=True)
        (source / "regular").write_bytes(marker.read_bytes())
        archive = self.root / "archive"
        result = evidence.archive(source, archive, include=["linked/marker", "regular", "regular"])
        self.assertEqual([x["path"] for x in result["files"]], ["regular"])
        self.assertEqual(result["skipped"], [{"path": "linked/marker", "reason": "symlink_not_followed"}])
        self.assertTrue(evidence.verify_archive(archive)["ok"])
        copied = archive / "files/regular"
        copied.unlink()
        copied.symlink_to(marker)
        self.assertFalse(evidence.verify_archive(archive)["ok"])

    def test_capture_inventory_detects_an_unrecorded_native_session(self):
        trial = build_trial(self.root / "t")
        protocols = {key: {"bytes": p.stat().st_size, "sha256": sha256_file(p)}
                     for key in ("input", "output") for p in (trial / f"protocol-{key}.jsonl",)}
        sessions = {p.relative_to(trial).as_posix(): {"bytes": p.stat().st_size, "sha256": sha256_file(p)}
                    for p in (trial / "client-home/sessions").glob("*.jsonl")}
        record = {"shutdown": protocols, "native_sessions": sessions}
        self.assertEqual(trialreport.capture_integrity(trial, record)["status"], "verified")
        name = "client-home/sessions/unrecorded.jsonl"
        (trial / name).write_text("{}\n")
        result = trialreport.capture_integrity(trial, record)
        self.assertEqual((result["status"], result["changed"]), ("changed", [name]))

        # A wake probe over changed capture is inconclusive, never observed (assembly-time problems count).
        probe = build_trial(self.root / "p", wake=True)
        (probe / "prepared.json").write_text(json.dumps({"profile": "capability-probe", "scenario": "synthetic"}))
        rec = {"status": "stopped_by_request", "native_sessions": {
            p.relative_to(probe).as_posix(): {"bytes": p.stat().st_size, "sha256": sha256_file(p)} for p in (probe / "client-home/sessions").glob("*.jsonl")},
               "shutdown": {k: {"bytes": (probe / f"protocol-{k}.jsonl").stat().st_size, "sha256": sha256_file(probe / f"protocol-{k}.jsonl")}
                            for k in ("input", "output")}}
        (probe / "run-record.json").write_text(json.dumps(rec))
        self.assertEqual(trialreport.assemble(probe)[1]["probe"]["status"], "capability_observed")
        rec["shutdown"]["output"]["sha256"] = "0" * 64  # the capture differs from the collector inventory
        (probe / "run-record.json").write_text(json.dumps(rec))
        self.assertEqual(trialreport.assemble(probe)[1]["probe"]["status"], "inconclusive")


class DecisionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.log = Path(self.tmp.name) / "d.jsonl"

    def tearDown(self):
        self.tmp.cleanup()

    def test_human_authority_needs_human_source_and_provenance(self):
        with self.assertRaises(EvalKitError):
            decisions.append(self.log, kind="acceptance", source="agent", text="accepted")
        with self.assertRaises(EvalKitError):
            decisions.append(self.log, kind="authorization", source="human", text="go")  # no provenance
        with self.assertRaises(EvalKitError):
            decisions.append(self.log, kind="authorization", source="human", text="go", provenance={"origin": True})
        r = decisions.append(self.log, kind="authorization", source="human", text="go", provenance={"origin": "preserved-message-ref"},
                             reviewed_state={"workspace_sha256": "a" * 64})
        self.assertEqual(r["seq"], 1)
        self.assertEqual(r["text_sha256"], sha256_bytes(b"go"))

    def test_supersede_and_revoke_append_without_rewriting(self):
        a = decisions.append(self.log, kind="reviewer_verdict", source="independent_reviewer", text="approve", provenance={"origin": "x"})
        decisions.append(self.log, kind="supersede", source="independent_reviewer", text="reviewer withdrew", replaces=a["seq"], provenance={"origin": "x2"})
        decisions.append(self.log, kind="note", source="controller", text="n")
        self.assertEqual([r["kind"] for r in decisions.effective(self.log)], ["note"])
        self.assertEqual(len(self.log.read_text().splitlines()), 3)  # history preserved
        self.assertEqual(decisions.summary(self.log)["recorded"], 3)
        with self.assertRaises(EvalKitError):
            decisions.append(self.log, kind="revoke", source="human", text="x", replaces=99, provenance={"origin": "y"})

    def test_delegated_human_role_needs_an_effective_human_authorization(self):
        with self.assertRaises(EvalKitError):  # no authorization to delegate from
            decisions.append(self.log, kind="acceptance", source="delegated_controller", text="accept", provenance={"origin": "c"},
                             refs={"delegation_seq": 1})
        auth = decisions.append(self.log, kind="authorization", source="human", text="delegate", provenance={"origin": "h"})
        with self.assertRaises(EvalKitError):  # missing reference
            decisions.append(self.log, kind="acceptance", source="delegated_controller", text="accept", provenance={"origin": "c"})
        with self.assertRaises(EvalKitError):
            decisions.append(self.log, kind="acceptance", source="delegated_controller", text="accept", provenance={"origin": "c"},
                             refs={"delegation_seq": True})
        decisions.append(self.log, kind="acceptance", source="delegated_controller", text="accept", provenance={"origin": "c"},
                         refs={"delegation_seq": auth["seq"]})
        s = decisions.summary(self.log)
        self.assertEqual((s["actual_human_acceptance"], s["delegated_acceptance"], s["human_records"]), (0, 1, 1))
        decisions.append(self.log, kind="revoke", source="human", text="revoked", replaces=auth["seq"], provenance={"origin": "h2"})
        with self.assertRaises(EvalKitError):  # a revoked authorization cannot be relied on
            decisions.append(self.log, kind="acceptance", source="delegated_controller", text="again", provenance={"origin": "c"},
                             refs={"delegation_seq": auth["seq"]})

    def test_only_the_same_source_or_a_human_can_replace_a_record(self):
        auth = decisions.append(self.log, kind="authorization", source="human", text="go", provenance={"origin": "h"})
        for src in ("controller", "delegated_controller", "agent", "independent_reviewer"):
            with self.assertRaises(EvalKitError):  # a human record is never nullified by a non-human source
                decisions.append(self.log, kind="revoke", source=src, text="x", replaces=auth["seq"], provenance={"origin": "c"},
                                 refs={"delegation_seq": auth["seq"]})
        with self.assertRaises(EvalKitError):  # a human replacement needs provenance
            decisions.append(self.log, kind="supersede", source="human", text="x", replaces=auth["seq"])
        note = decisions.append(self.log, kind="note", source="controller", text="n", provenance={"origin": "c"})
        verdict = decisions.append(self.log, kind="reviewer_verdict", source="independent_reviewer", text="v", provenance={"origin": "r"})
        with self.assertRaises(EvalKitError):  # the controller cannot nullify a reviewer verdict
            decisions.append(self.log, kind="revoke", source="controller", text="x", replaces=verdict["seq"], provenance={"origin": "c"})
        decisions.append(self.log, kind="supersede", source="controller", text="n2", replaces=note["seq"], provenance={"origin": "c"})
        decisions.append(self.log, kind="revoke", source="human", text="r", replaces=verdict["seq"], provenance={"origin": "h"})
        self.assertEqual([r["seq"] for r in decisions.effective(self.log)], [auth["seq"]])

    def test_verdict_sources_restricted(self):
        with self.assertRaises(EvalKitError):
            decisions.append(self.log, kind="reviewer_verdict", source="agent", text="v")

    def test_report_links_only_an_explicit_effective_verdict(self):
        trial = build_trial(self.log.parent / "trial")
        result = analysis.strip_for_metrics(analysis.analyze_trial(trial))
        verdict = decisions.append(self.log, kind="reviewer_verdict", source="independent_reviewer", text="Synthetic disposition",
                                   provenance={"origin": "preserved review"}, refs={"invocation": 1},
                                   reviewed_state={"fixture": "version reviewed"})
        report = metrics.build_metrics(result, decisions=decisions.summary(self.log))
        self.assertEqual(report["reviews"]["rows"][0]["verdict"]["seq"], verdict["seq"])
        decisions.append(self.log, kind="revoke", source="independent_reviewer", text="Synthetic withdrawal", replaces=verdict["seq"],
                         provenance={"origin": "preserved withdrawal"})
        report = metrics.build_metrics(result, decisions=decisions.summary(self.log))
        self.assertIsNone(report["reviews"]["rows"][0]["verdict"])


if __name__ == "__main__":
    unittest.main()
