import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path

from evalkit import verify

SC = Path(__file__).resolve().parents[1] / "scenarios"


class VerifyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ws = Path(self.tmp.name)
        (self.ws / "inputs").mkdir()
        (self.ws / "solution").mkdir()
        shutil.copy(SC / "light-tool-library/inputs/loans.json", self.ws / "inputs/loans.json")
        self.expected = json.loads((SC / "light-tool-library/expected.json").read_text())
        self.report = {"loans": [dict(r) for r in self.expected["loans"]], "totals": dict(self.expected["totals"])}

    def tearDown(self):
        self.tmp.cleanup()

    def put(self, report=None, program=True):
        (self.ws / "solution/report.json").write_text(json.dumps(report if report is not None else self.report))
        if program:
            (self.ws / "solution/make.py").write_text("raise SystemExit('must never run')\n")

    def check(self):
        return verify.verify_workspace("tool-library-fees", self.ws)

    def test_independent_expected_equals_derivation(self):
        self.assertTrue(verify.verify_scenario_expected("light-tool-library")["equal"])
        self.assertTrue(verify.verify_scenario_expected("full-stocktake")["equal"])

    def test_match_is_mechanical_only(self):
        self.put()
        r = self.check()
        self.assertEqual(r["status"], "mechanical_match")
        self.assertEqual(r["semantic_assessment"], "not_performed")
        self.assertTrue(r["checks"]["program_present"])

    def test_missing_report_is_ungraded_not_pass(self):
        self.assertEqual(self.check()["status"], "ungraded")

    def test_correct_light_report_without_required_program_is_a_mismatch(self):
        self.put(program=False)
        r = self.check()
        self.assertEqual(r["status"], "mechanical_mismatch")
        self.assertFalse(r["checks"]["program_present"])

    def test_each_defect_class_is_a_mismatch(self):
        cases = {}
        wrong = json.loads(json.dumps(self.report))
        wrong["loans"][1]["fee_cents"] += 1
        cases["value"] = wrong
        wrong = json.loads(json.dumps(self.report))
        wrong["loans"][2]["fee_cents"] = float(wrong["loans"][2]["fee_cents"])
        cases["float_instead_of_int"] = wrong
        wrong = json.loads(json.dumps(self.report))
        wrong["loans"][0]["capped"] = 0
        cases["int_instead_of_bool"] = wrong
        wrong = json.loads(json.dumps(self.report))
        wrong["loans"].append(dict(wrong["loans"][0]))
        cases["duplicate_row"] = wrong
        wrong = json.loads(json.dumps(self.report))
        wrong["loans"].reverse()
        cases["order"] = wrong
        wrong = json.loads(json.dumps(self.report))
        wrong["totals"]["total_fee_cents"] += 5
        cases["totals"] = wrong
        for name, rep in cases.items():
            with self.subTest(name):
                self.put(rep)
                self.assertEqual(self.check()["status"], "mechanical_mismatch", name)

    def test_symlinked_or_oversized_or_malformed_report_is_ungraded(self):
        (self.ws / "solution/report.json").write_text("{not json")
        self.assertEqual(self.check()["status"], "ungraded")
        (self.ws / "solution/report.json").unlink()
        outside = self.ws.parent / "outside-report.json"
        outside.write_text(json.dumps(self.report))
        os.symlink(outside, self.ws / "solution/report.json")
        self.assertEqual(self.check()["status"], "ungraded")
        outside.unlink()

    def test_agent_program_is_never_executed(self):
        marker = self.ws / "executed.marker"
        (self.ws / "solution/make.py").write_text(f"open({str(marker)!r}, 'w').write('x')\n")
        (self.ws / "solution/report.json").write_text(json.dumps(self.report))
        self.check()
        self.assertFalse(marker.exists())

    def test_linked_solution_directory_cannot_supply_external_result(self):
        self.put()
        with tempfile.TemporaryDirectory() as external:
            elsewhere = Path(external) / "solution"
            shutil.move(str(self.ws / "solution"), elsewhere)
            (self.ws / "solution").symlink_to(elsewhere, target_is_directory=True)
            self.assertEqual(self.check()["status"], "ungraded")

    def test_stocktake_historical_reports_shapes(self):
        # the verifier tolerates its documented report shapes and rejects anything else as ungraded
        (self.ws / "inputs/stocktake.json").write_text((SC / "full-stocktake/inputs/stocktake.json").read_text())
        (self.ws / "solution/report.json").write_text('{"unexpected": true}')
        self.assertEqual(verify.verify_workspace("stocktake", self.ws)["status"], "ungraded")
        derived = verify.derive_stocktake(json.loads((SC / "full-stocktake/inputs/stocktake.json").read_text()))
        shape1 = {"records": derived["expected_rows"], "site_totals": derived["sites"], "overall_totals": derived["overall"]}
        (self.ws / "solution/report.json").write_text(json.dumps(shape1))
        self.assertEqual(verify.verify_workspace("stocktake", self.ws)["status"], "mechanical_match")
        rename = lambda d: {("variance_units" if k == "signed_variance_units" else k): v for k, v in d.items() if k != "site"}
        shape2 = {"records": derived["expected_rows"], "sites": {s["site"]: rename(s) for s in derived["sites"]},
                  "overall": rename(derived["overall"])}
        (self.ws / "solution/report.json").write_text(json.dumps(shape2))
        self.assertEqual(verify.verify_workspace("stocktake", self.ws)["status"], "mechanical_match")
        shape1["overall_totals"]["exposure_cents"] += 1
        (self.ws / "solution/report.json").write_text(json.dumps(shape1))
        self.assertEqual(verify.verify_workspace("stocktake", self.ws)["status"], "mechanical_mismatch")

    def test_tampered_workspace_source_cannot_produce_a_false_match(self):
        # the agent shrinks its own copy of the source and writes a report consistent with the shrunken copy
        src = json.loads((self.ws / "inputs/loans.json").read_text())
        src["loans"] = src["loans"][:5]
        (self.ws / "inputs/loans.json").write_text(json.dumps(src))
        derived = verify.derive_tool_library(src)
        self.put(derived)
        self.assertEqual(self.check()["status"], "mechanical_match")  # the agent-writable copy alone is not a basis
        r = verify.verify_workspace("tool-library-fees", self.ws, source=SC / "light-tool-library/inputs/loans.json")
        self.assertEqual(r["status"], "mechanical_mismatch")
        self.assertFalse(r["workspace_source_matches_original"])
        self.assertEqual(r["source_basis"], "independently held original")

    def test_correct_report_does_not_hide_changed_workspace_source(self):
        self.put()
        (self.ws / "inputs/loans.json").write_text("{}")
        r = verify.verify_workspace("tool-library-fees", self.ws, source=SC / "light-tool-library/inputs/loans.json")
        self.assertTrue(r["checks"]["exact_values"])
        self.assertEqual(r["status"], "mechanical_mismatch")
        self.assertFalse(r["workspace_source_matches_original"])

    def test_trial_requires_controller_copy_even_for_correct_result(self):
        from evalkit.util import sha256_file

        self.put()
        with tempfile.TemporaryDirectory() as root:
            trial = Path(root) / "trials/candidate"
            trial.mkdir(parents=True)
            shutil.copytree(self.ws, trial / "workspace")
            prepared = json.dumps({"scenario": "light-tool-library", "fixture_files": {
                "inputs/loans.json": sha256_file(self.ws / "inputs/loans.json")}})
            (trial / "prepared.json").write_text(prepared)
            self.assertEqual(verify.verify_trial(trial)["status"], "ungraded")
            controller = Path(root) / "controller"
            controller.mkdir()
            (controller / "candidate.prepared.json").write_text(prepared)
            self.assertEqual(verify.verify_trial(trial)["status"], "mechanical_match")

    def test_wrong_report_types_are_ungraded_not_a_crash(self):
        for bad in ({"loans": 5, "totals": {}}, {"loans": [], "totals": 3}, {"loans": ["x"], "totals": {}}, [1, 2]):
            with self.subTest(bad=bad):
                self.put(bad)
                self.assertIn(self.check()["status"], ("ungraded", "mechanical_mismatch"))

    def test_relocated_trial_source_is_hash_pinned_and_independent(self):
        import aeval, contextlib, io
        from evalkit.util import sha256_file
        self.put()
        with tempfile.TemporaryDirectory() as root:
            root = Path(root).resolve()
            trial = root / "trials/historical"
            shutil.copytree(self.ws, trial / "workspace")
            original = root / "original-loans.json"
            data = json.loads((self.ws / "inputs/loans.json").read_text())
            original.write_text(json.dumps(data, separators=(",", ":")))  # same data, different historical bytes
            shutil.copyfile(original, trial / "workspace/inputs/loans.json")
            controller = root / "controller"
            controller.mkdir()
            (controller / "historical.prepared.json").write_text(json.dumps({"scenario": "light-tool-library", "fixture_files": {
                "inputs/loans.json": sha256_file(original)}}))
            self.assertEqual(verify.verify_trial(trial)["status"], "ungraded")
            self.assertEqual(verify.verify_trial(trial, source=original)["status"], "mechanical_match")
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(aeval.main(["verify-outcome", "--trial", str(trial), "--source", str(original)]), 0)
            self.assertEqual(verify.verify_trial(trial, source=trial / "workspace/inputs/loans.json")["status"], "ungraded")
            linked = root / "linked.json"
            linked.symlink_to(original)
            self.assertEqual(verify.verify_trial(trial, source=linked)["status"], "ungraded")
            original.write_text("{}")
            self.assertEqual(verify.verify_trial(trial, source=original)["status"], "ungraded")

    def test_cli_exit_codes_distinguish_ungraded(self):
        import aeval, contextlib, io
        with contextlib.redirect_stdout(io.StringIO()):
            rc_missing = aeval.main(["verify-outcome", "--workspace", str(self.ws), "--verifier", "tool-library-fees"])
            self.put()
            rc_match = aeval.main(["verify-outcome", "--workspace", str(self.ws), "--verifier", "tool-library-fees"])
            wrong = json.loads(json.dumps(self.report))
            wrong["totals"]["total_fee_cents"] += 1
            self.put(wrong)
            rc_mismatch = aeval.main(["verify-outcome", "--workspace", str(self.ws), "--verifier", "tool-library-fees"])
        self.assertEqual((rc_missing, rc_match, rc_mismatch), (3, 0, 1))
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            rc_no_trial = aeval.main(["verify-outcome", "--trial", str(self.ws / "no-such-trial")])
            rc_no_files = aeval.main(["compare", str(self.ws / "a.json"), str(self.ws / "b.json")])
        self.assertEqual((rc_no_trial, rc_no_files), (2, 2))  # unreadable input is a usage error, never "mismatch"

    def test_unknown_verifier_is_an_error(self):
        from evalkit.util import EvalKitError
        with self.assertRaises(EvalKitError):
            verify.verify_workspace("nope", self.ws)


if __name__ == "__main__":
    unittest.main()
