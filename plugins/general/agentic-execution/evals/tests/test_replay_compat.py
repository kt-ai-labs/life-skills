import hashlib
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import grade
from evalkit import analysis, artifacts, config as cfgmod, metrics, prepare, replay
from evalkit.util import EvalKitError
from tests.synth import Session, U, make_skill_repo
from tests.test_prepare import BASE
from tests.test_trace import ROOT, build_trial

EVALS = Path(__file__).resolve().parents[1]


class LegacyCompatibilityTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        make_skill_repo(self.root)

    def tearDown(self):
        self.tmp.cleanup()

    def prepared_cli_bundle(self):
        p = self.root / "exp.toml"
        text = BASE.format(name="legacy", scenario="B03").replace('harness = "codex"', 'harness = "codex"\nroute = "cli"')
        p.write_text(text)
        c = cfgmod.load(p)
        prepare.prepare_experiment(c)
        return Path(c["experiment"]["output_root"]) / "legacy" / "trials" / "base"

    def test_bundle_prepared_by_new_code_is_gradeable_by_legacy_grade(self):
        bundle = self.prepared_cli_bundle()
        meta = json.loads((bundle / "prepared.json").read_text())
        expected = self.root / "expected.json"
        expected.write_bytes((bundle / "prepared.json").read_bytes())
        out = bundle / "output"
        out.mkdir()
        (out / "run.json").write_text(json.dumps({**meta, "status": "exited", "exit_code": 0}))
        result = json.dumps({"decision": "changes_required", "reason": "synthetic parser input"})
        events = [{"type": "item.completed", "item": {"type": "agent_message", "text": result}}, {"type": "turn.completed", "usage": {"input_tokens": 1}}]
        (out / "trace.jsonl").write_text("\n".join(map(json.dumps, events)) + "\n")
        verdict = grade.assess(bundle, expected)
        self.assertEqual(verdict["status"], "manual_review")  # legacy contract unchanged: mechanical signals, manual review required
        self.assertTrue(all(verdict["checks"].values()))
        self.assertEqual((bundle / "capture.py").read_bytes(), (EVALS / "capture.py").read_bytes())

    def test_legacy_scenarios_and_files_are_not_modified(self):
        r = subprocess.run(["git", "-C", str(EVALS), "diff", "--quiet", "HEAD", "--", "capture.py", "grade.py", "run.py", "worker.py", "scenarios.json"])
        if r.returncode not in (0, 1):
            self.skipTest("not a Git checkout of the repository (or git unavailable)")
        self.assertEqual(r.returncode, 0, "legacy evaluation files must stay byte-identical")

    def test_legacy_scenarios_registered_with_focused_profile(self):
        from evalkit import scenarios
        legacy = json.loads((EVALS / "scenarios.json").read_text())
        reg = scenarios.registry()
        for sid in legacy:
            self.assertEqual(reg[sid].profile, "focused")


class ReplayTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def snapshot_files(self, d: Path):
        return {p.relative_to(d).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(d.rglob("*")) if p.is_file()}

    def public_for(self, trial: Path, alias="Baseline"):
        """Synthetic 'published' targets counted by hand from how ``build_trial`` constructs the trial.

        Root context: three responses with the synthetic usage U() (input 100, cached 60, output 10, reasoning 4,
        total 110) -> 300/180/0/30/12/330; nominal uncached input = 300 - 180 = 120. Turn, call, wait and review
        counts are those written by ``build_trial``. Nothing here is taken from the analyzer's own output.
        """
        return {"conditions": {alias: {
            "complete_response_usage": {"input_tokens": 300, "cached_input_tokens": 180, "cache_write_input_tokens": 0,
                                        "output_tokens": 30, "reasoning_output_tokens": 12, "total_tokens": 330,
                                        "nominal_uncached_input": 120},
            "parent_turns": 1, "parent_model_responses": 3, "parent_outer_calls": 2,
            "parent_compactions": 0, "parent_active_seconds": 1.0, "parent_wall_seconds": 39.0,
            "native_blocking_wait_calls": 1, "native_blocking_wait_seconds": 10.0, "reviewer_invocations": 1, "reviewer_contexts": 1,
            "client_turn_start_requests": 1}},
            "contexts": [], "controller_windows": []}

    def write_config(self, trial, public, extra=""):
        (self.root / "published").mkdir(exist_ok=True)  # inputs live apart from replay destinations
        pub = self.root / "published" / "public.json"
        pub.write_text(json.dumps(public))
        cfg = self.root / "replay.toml"
        cfg.write_text(f'public_metrics = "{pub}"\n[trials.Baseline]\npath = "{trial}"\n' + extra)
        return cfg

    def test_replay_is_read_only_writes_new_destination_and_matches(self):
        trial = build_trial(self.root / "evidence")
        before = self.snapshot_files(self.root / "evidence")
        cfg = self.write_config(trial, self.public_for(trial))
        out = self.root / "derived"
        r = replay.replay(cfg, out)
        self.assertEqual(before, self.snapshot_files(self.root / "evidence"))
        self.assertTrue(r["conditions"]["Baseline"]["match"], r["conditions"]["Baseline"]["published_comparison"])
        self.assertTrue(r["passed"])
        self.assertTrue((out / "replay.json").exists())
        self.assertTrue((out / "Baseline.report.md").exists())
        with self.assertRaises(EvalKitError):
            replay.replay(cfg, out)  # never overwrite an earlier replay

    def test_discrepancy_is_reported_not_tuned_away(self):
        trial = build_trial(self.root / "evidence")
        public = self.public_for(trial)
        public["conditions"]["Baseline"]["parent_model_responses"] += 1
        r = replay.replay(self.write_config(trial, public), self.root / "derived")
        cond = r["conditions"]["Baseline"]
        self.assertFalse(cond["match"])
        self.assertEqual([d.get("check") for d in r["discrepancies"]], ["executor.responses"])
        self.assertFalse(r["passed"])

    def test_missing_published_measures_and_conditions_fail(self):
        trial = build_trial(self.root / "evidence")
        public = self.public_for(trial)
        public["conditions"]["Baseline"]["parent_unknown_measure"] = 5  # published, but the replay has no definition
        public["conditions"]["Candidate"] = dict(public["conditions"]["Baseline"])  # published, not replayed
        r = replay.replay(self.write_config(trial, public), self.root / "derived")
        statuses = {(d.get("scope"), d.get("check"), d["status"]) for d in r["discrepancies"]}
        self.assertIn(("Baseline", "parent_unknown_measure", "not_reproduced"), statuses)
        self.assertIn(("Candidate", None, "not_reproduced"), statuses)
        self.assertFalse(r["passed"])

    def test_published_probe_conclusion_is_a_checked_target(self):
        trial = build_trial(self.root / "evidence", wake=False)
        cfg = self.write_config(trial, self.public_for(trial))
        with cfg.open("r+") as f:
            config = f.read()
            f.seek(0)
            f.write(f'probe = "{trial}"\nprobe_expected_status = "capability_observed"\n' + config)
        r = replay.replay(cfg, self.root / "derived")
        self.assertIn(("probe", "probe.capability_status", "unexplained_discrepancy"),
                      {(d.get("scope"), d.get("check"), d["status"]) for d in r["discrepancies"]})
        self.assertFalse(r["passed"])

    def test_context_mismatch_and_unmapped_context_fail(self):
        trial = build_trial(self.root / "evidence")
        public = self.public_for(trial)
        a = analysis.analyze_trial(trial)
        root = next(c for c in a["contexts"] if c["role"] == "executor")
        ctx = {"alias": "Baseline-executor", "complete_response_usage": dict(root["usage"]["response_usage_sum"]),
               "final_token_count_series": dict(root["usage"]["final_token_count_series"]), "turns": 1, "compactions": 0,
               "outer_calls": dict(root["outer_calls"])}
        ctx["complete_response_usage"]["output_tokens"] += 1  # one-token change must not pass
        public["contexts"] = [ctx, {**ctx, "alias": "B-reviewer-1"}, {**ctx, "alias": "B-reviewer-2"}]
        r = replay.replay(self.write_config(trial, public), self.root / "derived")
        rows = {c["alias"]: c["status"] for c in r["conditions"]["Baseline"]["contexts_comparison"]}
        self.assertEqual(rows["Baseline-executor"], "unexplained_discrepancy")
        self.assertEqual(rows["B-reviewer-2"], "not_reproduced")  # published context without a replayed counterpart
        self.assertFalse(r["passed"])
        import aeval, contextlib, io
        with contextlib.redirect_stdout(io.StringIO()):
            rc = aeval.main(["replay", str(self.root / "replay.toml"), "--out", str(self.root / "derived2")])
        self.assertEqual(rc, 1)

    def test_controller_windows_match_discrepancy_and_coverage(self):
        idx = self.root / "idx.jsonl"
        rows = []
        for i in range(6):
            rows.append({"utc": f"2030-01-01T00:00:0{i}.000Z", "record_type": "token_usage_record", "reported_turn_usage": U(),
                         "reported_response_usage": U()})
            rows.append({"utc": f"2030-01-01T00:00:0{i}.100Z", "record_type": "response_item", "activity": "tool_call", "tool": "wait"})
        idx.write_text("\n".join(json.dumps(r) for r in rows) + "\n")
        w = lambda i, lo, hi, n, tools: {"id": i, "start_utc": lo, "end_utc": hi, "model_responses": n,
                                          "usage": {k: v * n for k, v in {**U(), "nominal_uncached_input": 40}.items()}, "outer_calls": tools}
        public = [w("ok", "2030-01-01T00:00:00.000Z", "2030-01-01T00:00:02.999Z", 3, {"wait": 3}),
                  w("longer", "2030-01-01T00:00:00.000Z", "2030-01-01T00:00:09.000Z", 7, {"wait": 6}),
                  w("early", "2029-12-31T00:00:00.000Z", "2029-12-31T01:00:00.000Z", 2, {"exec": 2}),
                  w("early-plus", "2029-12-31T00:00:00.000Z", "2030-01-01T00:00:05.999Z", 8, {"wait": 6, "exec": 2}),
                  w("entire", "2029-12-31T00:00:00.000Z", "2030-01-01T00:00:09.000Z", 9, {"wait": 6, "exec": 2}),
                  w("outside", "2031-01-01T00:00:00.000Z", "2031-01-02T00:00:00.000Z", 2, {})]
        res = {r["id"]: r for r in replay.controller_windows(idx, public)}
        self.assertEqual(res["ok"]["status"], "match")
        self.assertEqual(res["outside"]["status"], "not_covered_by_preserved_index")
        # residual equal to a published sub-window outside the coverage: derived, publication arithmetic only
        self.assertEqual(res["early-plus"]["status"], "derived_reconciliation")
        self.assertEqual(res["early-plus"]["reconciliation"]["published_sub_windows_outside_coverage"], ["early"])
        # a shortfall with nothing published to account for it fails unless a limitation is documented
        self.assertEqual(res["longer"]["status"], "coverage_shortfall_unverified")
        self.assertEqual(res["entire"]["status"], "coverage_shortfall_unverified")
        self.assertEqual(res["longer"]["unreproduced_remainder"]["kind"], "derived_residual_not_evidence")
        edge = {"edge": "end", "missing_responses": 1, "basis": "synthetic inventory documents one omitted response after the index"}
        lim = replay._coverage_limitations({"after-index": {"windows": ["longer", "entire"], **edge}})
        res = {r["id"]: r for r in replay.controller_windows(idx, public, lim)}
        self.assertEqual(res["longer"]["status"], "documented_coverage_limitation")
        self.assertEqual(res["longer"]["unreproduced_remainder"]["responses"], 1)
        self.assertIn("derived residual", res["longer"]["explanation"])
        self.assertEqual(res["entire"]["status"], "documented_coverage_limitation")
        self.assertEqual(res["entire"]["unreproduced_remainder"]["responses"], 1)  # after the published sub-window
        self.assertEqual(res["early-plus"]["status"], "derived_reconciliation")  # a limitation never upgrades or changes others
        # Removing an interior response cannot be hidden behind the known missing final response.
        idx.write_text("\n".join(json.dumps(r) for r in rows if r is not rows[4]) + "\n")
        res = {r["id"]: r for r in replay.controller_windows(idx, public, lim)}
        self.assertEqual(res["longer"]["status"], "coverage_shortfall_unverified")
        self.assertEqual(res["entire"]["unreproduced_remainder"]["responses"], 2)
        self.assertEqual(res["entire"]["status"], "coverage_shortfall_unverified")
        idx.write_text("\n".join(json.dumps(r) for r in rows) + "\n")
        wrong_edge = replay._coverage_limitations({"l": {**edge, "windows": ["longer"], "edge": "start"}})
        self.assertEqual(replay.controller_windows(idx, public, wrong_edge)[1]["status"], "coverage_shortfall_unverified")
        # A limitation carries no inferred token values and must name real windows.
        for bad in ({"x": {"windows": ["longer"], **edge, "usage": {}}}, {"x": {"windows": ["longer"], "basis": "b"}},
                    {"x": {"windows": [], **edge}}, {"x": {"windows": ["longer"], **edge, "missing_responses": True}}):
            with self.assertRaises(EvalKitError):
                replay._coverage_limitations(bad)
        with self.assertRaises(EvalKitError):
            replay.controller_windows(idx, public, replay._coverage_limitations({"x": {"windows": ["nope"], **edge}}))
        tally = {"exact_match": 3, "derived_reconciliation": 1, "documented_coverage_limitation": 1}
        rb = replay.reproduction_breakdown(tally)
        self.assertEqual((rb["reproduced_exactly"], rb["derived_reconciliations"], rb["documented_coverage_limitations"],
                          rb["complete_reproduction_of_published_targets"]), (3, 1, 1, False))
        self.assertFalse(replay.reproduction_breakdown({"exact_match": 3, "not_reconstructable_mechanically": 2})["complete_reproduction_of_published_targets"])
        self.assertTrue(replay.reproduction_breakdown({"exact_match": 3})["complete_reproduction_of_published_targets"])
        self.assertFalse(replay.passed({"published_targets": {"x": 1}, "tally": {"exact_match": 1, "coverage_shortfall_unverified": 1}}))
        # inside the covered range, any difference is unexplained; so is observing more than was published
        public2 = [w("covered", "2030-01-01T00:00:00.000Z", "2030-01-01T00:00:02.999Z", 4, {"wait": 3}),
                   w("excess", "2030-01-01T00:00:00.000Z", "2030-01-01T00:00:09.000Z", 5, {"wait": 6})]
        lim2 = replay._coverage_limitations({"l": {"windows": ["covered", "excess"], **edge}})
        res2 = {r["id"]: r for r in replay.controller_windows(idx, public2, lim2)}
        self.assertEqual(res2["covered"]["status"], "unexplained_discrepancy")  # a limitation cannot excuse a covered window
        self.assertEqual(res2["excess"]["status"], "unexplained_discrepancy")
        # a window inside the coverage with no index record contradicts the publication: never "not covered"
        gap = [w("gap", "2030-01-01T00:00:00.200Z", "2030-01-01T00:00:00.900Z", 5, {})]
        self.assertEqual(replay.controller_windows(idx, gap)[0]["status"], "unexplained_discrepancy")

    def test_adjacent_off_index_cuts_need_published_partition(self):
        idx = self.root / "idx.jsonl"
        idx.write_text(json.dumps({"utc": "2030-01-03T00:00:00Z", "record_type": "token_usage_record",
                                   "reported_response_usage": U()}) + "\n")
        usage = {**U(), "nominal_uncached_input": 40}
        cuts = [
            {"id": "early-a", "start_utc": "2030-01-01T00:00:00Z", "end_utc": "2030-01-02T00:00:00Z",
             "model_responses": 1, "usage": usage, "outer_calls": {}},
            {"id": "early-b", "start_utc": "2030-01-02T00:00:00Z", "end_utc": "2030-01-02T05:00:00Z",
             "model_responses": 1, "usage": usage, "outer_calls": {}},
            {"id": "all", "start_utc": "2030-01-01T00:00:00Z", "end_utc": "2030-01-03T00:00:00Z",
             "model_responses": 3, "usage": {k: v * 3 for k, v in usage.items()}, "outer_calls": {}},
        ]
        self.assertEqual(replay.controller_windows(idx, cuts)[-1]["status"], "coverage_shortfall_unverified")
        partition = {"windows": ["early-a", "early-b"], "basis": "synthetic disjoint native turn cuts"}
        self.assertEqual(replay.controller_windows(idx, cuts, disjoint_cut=partition)[-1]["status"], "derived_reconciliation")

    def test_artifact_growth_matches_independent_count(self):
        ws = self.root / "ws"
        (ws / "task").mkdir(parents=True)
        (ws / "solution").mkdir()
        env = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.invalid",
               "GIT_CONFIG_GLOBAL": "/dev/null", "PATH": __import__("os").environ["PATH"]}
        run = lambda *a: subprocess.run(["git", "-C", str(ws), *a], check=True, capture_output=True, env=env)
        run("init", "-q")
        (ws / "task/task-ledger.md").write_text("12345")
        run("add", "-A"); run("commit", "-qm", "1")
        (ws / "solution/a.py").write_text("x" * 7)
        (ws / "task/04-reviews").mkdir()
        (ws / "task/04-reviews/r.md").write_text("y" * 3)
        run("add", "-A"); run("commit", "-qm", "2")
        g = artifacts.artifact_growth(ws)
        self.assertEqual([x["total_bytes"] for x in g], [5, 15])
        self.assertEqual(g[1]["categories"]["reviews"], {"files": 1, "bytes": 3})

    def test_unreadable_workspace_history_is_reported_without_losing_reads(self):
        trial = build_trial(self.root / "evidence")
        ws = trial / "workspace"
        ws.mkdir()
        subprocess.run(["git", "init", "-q", str(ws)], check=True, capture_output=True)  # agent-writable, no commits
        with self.assertRaises(EvalKitError):
            artifacts.artifact_growth(ws)
        from evalkit import trialreport
        result = analysis.analyze_trial(trial)
        growth, reads = trialreport.workspace_measurements(trial, None, result)
        self.assertIsNone(growth)
        self.assertIsNotNone(reads)  # computed independently of the failed growth measure
        self.assertTrue(any("artifact growth unavailable" in p for p in result["problems"]))

    def test_direct_reads_conservative_and_repeat_identification(self):
        ws = self.root / "ws2"
        (ws / ".agents/skills/agentic-execution").mkdir(parents=True)
        (ws / ".agents/skills/agentic-execution/SKILL.md").write_text("skill text\n")
        s = Session(self.root / "s.jsonl", ROOT)
        s.turn_start("t1", 1)
        for i in (1, 2):
            s.add("response_item", {"type": "function_call", "name": "exec", "call_id": f"c{i}",
                                    "arguments": 'tools.exec_command({cmd: "cat .agents/skills/agentic-execution/SKILL.md"})'}, 2 * i)
            s.add("response_item", {"type": "function_call_output", "call_id": f"c{i}", "output": "skill text\n"}, 2 * i + 1)
        s.add("response_item", {"type": "function_call", "name": "exec", "call_id": "c9", "arguments": 'tools.exec_command({cmd: "git show HEAD:x.md"})'}, 9)
        s.add("response_item", {"type": "function_call_output", "call_id": "c9", "output": "x"}, 10)
        s.save()
        reads = artifacts.direct_reads(self.root / "s.jsonl", ws, context="ctx", role="executor")
        summ = artifacts.read_summary(reads)
        self.assertEqual((summ["observable_direct_path_reads"], summ["unique_paths"], summ["actor_path_version_repeats"]), (2, 1, 1))
        self.assertIn("excludes git show", summ["limitation"])

    def test_direct_reads_stay_inside_the_workspace(self):
        ws = self.root / "ws3"
        ws.mkdir()
        (self.root / "outside.md").write_text("outside\n")
        os.symlink(self.root / "outside.md", ws / "link.md")
        s = Session(self.root / "s3.jsonl", ROOT)
        s.turn_start("t1", 1)
        for i, path in enumerate(("../outside.md", "link.md"), 1):
            s.add("response_item", {"type": "function_call", "name": "exec", "call_id": f"c{i}",
                                    "arguments": f'tools.exec_command({{cmd: "cat {path}"}})'}, 2 * i)
            s.add("response_item", {"type": "function_call_output", "call_id": f"c{i}", "output": "outside\n"}, 2 * i + 1)
        s.save()
        self.assertEqual(artifacts.direct_reads(self.root / "s3.jsonl", ws, context="ctx", role="executor"), [])


if __name__ == "__main__":
    unittest.main()
