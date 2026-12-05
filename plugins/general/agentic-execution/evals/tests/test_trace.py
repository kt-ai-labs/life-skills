import json
import os
import tempfile
import unittest
from pathlib import Path

from evalkit.util import EvalKitError
from evalkit import accounting, analysis, events, metrics, probes
from tests.synth import Session, U, trial_dir, turn_completed, write_protocol

ROOT, CH1, CH2 = "root-1", "child-1", "child-2"


class AccountingTests(unittest.TestCase):
    def feed(self, rows, cumulative=None, compaction=None):
        u = accounting.ContextUsage()
        for i, (rid, usage) in enumerate(rows, 1):
            u.response(i, usage, rid, "t1")
        for j, c in enumerate(cumulative or [], 100):
            u.cumulative_update(j, c, True)
        for k, rid in enumerate(compaction or [], 200):
            u.compaction(k, rid)
        return u.result()

    def test_repeated_cumulative_updates_are_not_summed(self):
        a, b = U(), U(input_tokens=200, total_tokens=220)
        cum1 = {k: a[k] for k in accounting.FIELDS}
        cum2 = {k: a[k] + b[k] for k in accounting.FIELDS}
        r = self.feed([("r1", a), ("r2", b)], cumulative=[cum1, cum2, cum2])
        self.assertEqual(r["final_token_count_series"]["input_tokens"], 300)
        self.assertEqual(r["response_usage_sum"]["input_tokens"], 300)
        self.assertTrue(r["difference_explained_by_compaction"])  # zero difference == zero compaction

    def test_compaction_response_explains_gap(self):
        a, comp = U(), U(input_tokens=500, total_tokens=520)
        cum = {k: a[k] for k in accounting.FIELDS}  # cumulative omits the compaction response
        r = self.feed([("r1", a), ("rc", comp)], cumulative=[cum], compaction=["rc"])
        self.assertEqual(r["difference_response_minus_cumulative"]["input_tokens"], 500)
        self.assertTrue(r["difference_explained_by_compaction"])
        self.assertEqual(r["compaction_correlation"], ["explicit_response_id"])

    def test_duplicates_conflicts_invalid_and_unkeyed(self):
        r = self.feed([("r1", U()), ("r1", U()), ("r1", U(input_tokens=999)), ("r2", {"input_tokens": 1}), (None, U())])
        self.assertEqual((r["unique_responses"], r["duplicate_rows"], len(r["conflicting_duplicates"])), (2, 1, 1))
        self.assertEqual((len(r["invalid_rows"]), r["unkeyed_rows"]), (1, 1))
        self.assertEqual(r["coverage"], "partial")
        self.assertEqual(r["response_usage_sum"]["input_tokens"], 200)  # unknown is not zero: invalid row excluded, not imputed

    def test_counter_reset_adds_segments(self):
        big = {k: U()[k] * 3 for k in accounting.FIELDS}
        small = {k: U()[k] for k in accounting.FIELDS}
        r = self.feed([("r1", U())], cumulative=[big, small])
        self.assertEqual(len(r["counter_resets"]), 1)
        self.assertEqual(r["final_token_count_series"]["input_tokens"], 400)
        self.assertEqual(r["coverage"], "partial")

    def test_booleans_and_missing_fields_rejected(self):
        self.assertIsNone(accounting.counters({**U(), "input_tokens": True}))
        self.assertIsNone(accounting.counters({k: v for k, v in U().items() if k != "total_tokens"}))
        self.assertIsNone(accounting.counters(U(cached_input_tokens=101)))
        self.assertEqual(accounting.counters(U())["nominal_uncached_input"], 40)


class EventTests(unittest.TestCase):
    def test_classification(self):
        c = lambda ev, **kw: events.classify_protocol_event(ev, root_thread=ROOT, **kw)["class"]
        self.assertEqual(c(turn_completed(ROOT, "t")), "material")
        self.assertEqual(c(turn_completed(CH1, "t")), "child_terminal")
        self.assertEqual(c(turn_completed(CH1, "t"), child_completion_material=True), "material")
        self.assertEqual(c({"id": 5, "method": "item/tool/requestUserInput", "params": {}}), "material")
        self.assertEqual(c({"method": "item/agentMessage/delta", "params": {}}), "liveness_only")
        self.assertEqual(c({"method": "error", "params": {}}), "material")
        self.assertEqual(c({"method": "something/unknown"}), "other")


def build_trial(root: Path, *, with_protocol=True, retained=False, interrupted=False, wake=False):
    t = trial_dir(root)
    (t / "thread-start.json").write_text(json.dumps({"thread": {"id": ROOT}}))
    s = Session(t / "client-home/sessions/root.jsonl", ROOT)
    s.turn_start("t1", 1)
    s.response("r1", "t1", 2)
    s.call("spawn_agent", "c1", 3, {"task_name": "review_one", "model": "model-y", "reasoning_effort": "high"},
           {"agent_id": CH1}, 3.5)
    s.response("r2", "t1", 4)
    if wake:
        s.turn_end("t1", 5, final=None)
        s.turn_start("t2", 20)
    else:
        s.call("wait_agent", "w1", 5, {"timeout_ms": 600000}, {"status": "done"}, 15)
    s.response("r3", "t2" if wake else "t1", 21)
    if retained:
        s.call("followup_task", "c2", 22, {"target": CH1}, {"ok": True}, 22.5)
        s.response("r4", "t2" if wake else "t1", 23)
    s.turn_end("t2" if wake else "t1", 40, final="all done")
    s.save()
    k = Session(t / "client-home/sessions/child1.jsonl", CH1, parent=ROOT, agent_path=f"/root/review_one")
    k.turn_start("k1", 6, model="model-y", effort="high")
    k.response("kr1", "k1", 7)
    k.turn_end("k1", 12 if not wake else 12, final="verdict text\n> quoted line\n")
    if retained:
        k.turn_start("k2", 24, model="model-y", effort="high")
        k.response("kr2", "k2", 25)
        if not interrupted:
            k.turn_end("k2", 30, final="second verdict")
    k.save()
    if with_protocol:
        # the turn/start response acknowledges the first parent turn, as an App Server does
        outs = [{"id": 4, "result": {"turn": {"id": "t1", "status": "inProgress"}}}]
        outs += [{"method": "item/agentMessage/delta", "params": {}}] * 3 + [turn_completed(CH1, "k1")]
        if wake:
            outs += [turn_completed(ROOT, "t1")]
        outs += [turn_completed(ROOT, "t2" if wake else "t1")]
        write_protocol(t, outs, [{"id": 1, "method": "initialize"}, {"id": 4, "method": "turn/start", "params": {"threadId": ROOT}}])
    return t


class AnalysisTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_basic_trial(self):
        a = analysis.analyze_trial(build_trial(self.root))
        self.assertEqual(a["problems"], [])
        es = a["executor_summary"]
        self.assertEqual((es["turns"], es["responses"], es["outer_calls"]), (1, 3, 2))
        self.assertEqual(a["review_summary"], {"invocations": 1, "contexts": 1, "terminal_statuses": {"terminal_response": 1}})
        self.assertEqual(a["waiting"]["blocking_wait_calls"], 1)
        self.assertAlmostEqual(a["waiting"]["blocking_wait_seconds"], 10.0)
        inv = a["review_invocations"][0]
        self.assertEqual(inv["context_relationship"], "fresh")
        self.assertEqual(inv["requested_profile"], {"model": "model-y", "effort": "high"})
        self.assertEqual(inv["observed_profile"]["effort"], "high")
        self.assertIsNone(inv["verdict"])  # never parsed from text
        self.assertEqual(a["protocol"]["material_events"], 1)
        self.assertEqual(a["protocol"]["liveness_only_events"], 3)
        self.assertEqual(len(a["protocol"]["client_turn_starts"]), 1)

    def test_retained_and_interrupted_attempts(self):
        a = analysis.analyze_trial(build_trial(self.root, retained=True, interrupted=True))
        invs = a["review_invocations"]
        self.assertEqual([i["context_relationship"] for i in invs], ["fresh", "retained"])
        self.assertEqual([i["terminal_status"] for i in invs], ["terminal_response", "interrupted_no_terminal_record"])
        self.assertEqual(a["review_summary"]["contexts"], 1)
        self.assertTrue(any("interrupted" in u for u in a["recovery"]["uncertainty"]))

    def test_missing_protocol_is_reported_not_invented(self):
        a = analysis.analyze_trial(build_trial(self.root, with_protocol=False))
        self.assertIsNone(a["protocol"])
        m = metrics.build_metrics(analysis.strip_for_metrics(a))
        self.assertIsNone(m["execution"]["client_turn_starts"])
        self.assertIn("protocol streams (client starts, material-event classification)", m["unavailable"])
        self.assertEqual(m["coverage"]["status"], "partial")

    def test_truncated_tail_malformed_and_duplicate_lines(self):
        t = build_trial(self.root)
        p = t / "client-home/sessions/root.jsonl"
        data = p.read_text().rstrip("\n")
        p.write_text(data + '\nnot json at all\n{"timestamp":"2030-01-01T00:00:50.000Z","type":"event_msg","pay')  # no final newline
        a = analysis.analyze_trial(t)
        root = next(c for c in a["contexts"] if c["role"] == "executor")
        self.assertEqual(root["anomalies"]["malformed_lines"], 1)
        self.assertEqual(root["anomalies"]["truncated_tail"], 1)
        self.assertFalse(root["source"]["last_line_complete"])

    def test_out_of_order_and_duplicate_protocol_events(self):
        t = build_trial(self.root)
        write_protocol(t, [turn_completed(ROOT, "t1"), turn_completed(ROOT, "t1"), {"method": "mystery/event"}])
        out = (t / "protocol-output.jsonl")
        out.write_text(out.read_text() + "garbage\n")
        a = analysis.analyze_trial(t)
        p = a["protocol"]
        self.assertEqual(p["duplicate_events_dropped"], 1)
        self.assertEqual(p["material_events"], 1)
        self.assertEqual(p["unclassified_methods"], {"mystery/event": 1})
        self.assertEqual(p["anomalies"]["malformed_lines"], 1)

    def test_compaction_is_reconciled_per_context(self):
        t = trial_dir(self.root)
        s = Session(t / "client-home/sessions/root.jsonl", ROOT)
        s.turn_start("t1", 1)
        s.response("r1", "t1", 2)
        s.response("rc", "t1", 3, cumulative=False)  # compaction response omitted from the cumulative series
        s.compaction(3.1, "rc")
        s.turn_end("t1", 5)
        s.save()
        a = analysis.analyze_trial(t)
        u = a["contexts"][0]["usage"]
        self.assertTrue(u["difference_explained_by_compaction"])
        self.assertEqual(u["response_usage_sum"]["input_tokens"], 200)
        self.assertEqual(u["final_token_count_series"]["input_tokens"], 100)

    def test_wake_probe_assessment(self):
        ok = probes.assess_wake_probe(analysis.analyze_trial(build_trial(self.root, wake=True)))
        self.assertEqual(ok["status"], "capability_observed")
        other = Path(tempfile.mkdtemp(dir=self.root))
        no = probes.assess_wake_probe(analysis.analyze_trial(build_trial(other, wake=False)))
        self.assertEqual(no["status"], "capability_not_observed")
        third = Path(tempfile.mkdtemp(dir=self.root))
        inconclusive = probes.assess_wake_probe(analysis.analyze_trial(build_trial(third, wake=True, with_protocol=False)))
        self.assertEqual(inconclusive["status"], "inconclusive")

    def test_wake_probe_requires_evidence_of_a_normal_pending_child_and_client_requests(self):
        trial = build_trial(self.root, wake=True)
        req = trial / "protocol-input.jsonl"
        request = req.read_text()
        req.unlink()
        observed = analysis.analyze_trial(trial)
        self.assertIsNone(metrics.build_metrics(observed)["execution"]["client_turn_starts"])
        self.assertEqual(probes.assess_wake_probe(observed)["status"], "inconclusive")
        req.write_text(request + "invalid request\n")
        self.assertEqual(probes.assess_wake_probe(analysis.analyze_trial(trial))["status"], "inconclusive")
        req.write_text(request)
        # A child first running after the parent ended needs an earlier, matched dispatch.
        root = trial / "client-home/sessions/root.jsonl"
        native = root.read_text()
        root.write_text(native.replace("spawn_agent", "unrelated_call"))
        self.assertEqual(probes.assess_wake_probe(analysis.analyze_trial(trial))["status"], "capability_not_observed")
        root.write_text(native)
        write_protocol(trial, [{"id": 4, "result": {"turn": {"id": "t1"}}}, turn_completed(ROOT, "t1"),
                               turn_completed(CH1, "k1", "failed"), turn_completed(ROOT, "t2")])
        self.assertEqual(probes.assess_wake_probe(analysis.analyze_trial(trial))["status"], "capability_not_observed")
        # The single client start must be acknowledged as the first parent turn, over complete protocol output.
        ok_out = [{"id": 4, "result": {"turn": {"id": "t1"}}}, turn_completed(CH1, "k1"), turn_completed(ROOT, "t1"), turn_completed(ROOT, "t2")]
        write_protocol(trial, ok_out)
        self.assertEqual(probes.assess_wake_probe(analysis.analyze_trial(trial))["status"], "capability_observed")
        write_protocol(trial, ok_out[1:])
        self.assertEqual(probes.assess_wake_probe(analysis.analyze_trial(trial))["status"], "inconclusive")
        write_protocol(trial, [{"id": 4, "result": {"turn": {"id": "t2"}}}] + ok_out[1:])
        no_ack = probes.assess_wake_probe(analysis.analyze_trial(trial))
        self.assertEqual(no_ack["status"], "capability_not_observed")
        self.assertFalse(no_ack["checks"]["client_start_acknowledged_first_parent_turn"])
        write_protocol(trial, ok_out)
        with (trial / "protocol-output.jsonl").open("a") as f:
            f.write("not json\n")
        self.assertEqual(probes.assess_wake_probe(analysis.analyze_trial(trial))["status"], "inconclusive")

    def test_linked_evidence_sources_are_refused_not_followed(self):
        trial = build_trial(self.root, wake=True)
        outside = self.root / "outside.jsonl"
        out = trial / "protocol-output.jsonl"
        outside.write_text(out.read_text())
        out.unlink()
        os.symlink(outside, out)  # a symlinked protocol stream
        with self.assertRaises(EvalKitError):
            analysis.analyze_trial(trial)
        out.unlink()
        out.write_text(outside.read_text())
        session = trial / "client-home/sessions/root.jsonl"
        os.link(session, self.root / "hardlink.jsonl")  # a hard-linked native session can be altered from elsewhere
        with self.assertRaises(EvalKitError):
            analysis.analyze_trial(trial)

    def test_reviewer_tokens_are_separate_scopes(self):
        m = metrics.build_metrics(analysis.strip_for_metrics(analysis.analyze_trial(build_trial(self.root))))
        self.assertEqual(m["actors"]["executor"]["complete_usage"]["input_tokens"], 300)
        self.assertEqual(m["token_accounting"]["reviewer_context_sum"]["input_tokens"], 100)
        self.assertIsNone(m["token_accounting"]["controller"])
        self.assertEqual(m["information_value"]["status"], "not_assessed")

    def test_comparison_surfaces_conditions_and_absent_measures(self):
        a = metrics.build_metrics(analysis.strip_for_metrics(analysis.analyze_trial(build_trial(self.root))), prepared={"condition": "a", "profile": "x"})
        other = Path(tempfile.mkdtemp(dir=self.root))
        b = metrics.build_metrics(analysis.strip_for_metrics(analysis.analyze_trial(build_trial(other, retained=True))), prepared={"condition": "b", "profile": "x"})
        cmp = metrics.compare_headlines(metrics.headline(a), metrics.headline(b), conditions_a={"condition": "a"}, conditions_b={"condition": "b"})
        self.assertFalse(cmp["isolated_effect_claimable"])
        self.assertEqual([d["factor"] for d in cmp["condition_differences"]], ["condition"])
        row = next(r for r in cmp["measures"] if r["measure"] == "reviews.invocations")
        self.assertEqual(row["delta"], 1)
        self.assertIn("Interpretation limits", metrics.render_comparison(cmp))
        self.assertIn("Token accounting", metrics.render_report(a))

    def test_comparison_omits_deltas_across_unequal_coverage(self):
        a = {"time.active_turn_seconds": {"value": 4, "coverage": "lower-bound:1-open-excluded"}}
        b = {"time.active_turn_seconds": {"value": 9, "coverage": "observed"}}
        row = metrics.compare_headlines(a, b, conditions_a={}, conditions_b={})["measures"][0]
        self.assertEqual((row["A"]["value"], row["B"]["value"]), (4, 9))
        self.assertIsNone(row["delta"])
        self.assertFalse(row["coverage_match"])


if __name__ == "__main__":
    unittest.main()
