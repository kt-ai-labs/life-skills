import json
import os
import tempfile
import tomllib
import unittest
from pathlib import Path

from evalkit import config as cfgmod, prepare, snapshot
from evalkit.adapters import codex_config
from evalkit.util import EvalKitError, read_json
from tests.synth import git, make_skill_repo

BASE = """
schema = "ae-eval-experiment/1"
[experiment]
name = "{name}"
scenario = "{scenario}"
output_root = "out"
[runtime]
harness = "codex"
features = {{ wake_on_agent_messages = true }}
[runtime.isolation]
denied_paths = []
[profiles.executor]
model = "model-x"
effort = "max"
[profiles.reviewer]
model = "model-y"
effort = "high"
[limits]
reviewer_ceiling = 12
[conditions.base]
snapshot = {{ type = "git", repo = "repo", ref = "main" }}
[conditions.cand]
snapshot = {{ type = "worktree", repo = "repo" }}
strategy_note = "candidate under test"
[conditions.cand.reviewer]
model = "model-z"
effort = "medium"
"""


class PrepareTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.repo = make_skill_repo(self.root)
        skill = self.repo / snapshot.DEFAULT_SKILL_PATH
        (skill / "SKILL.md").write_text("# Skill\nuncommitted candidate\n")

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, name="exp1", scenario="light-tool-library", extra=""):
        p = self.root / "exp.toml"
        p.write_text(BASE.format(name=name, scenario=scenario) + extra)
        return cfgmod.load(p)

    # configuration ------------------------------------------------------------------------------
    def test_defaults_and_relative_resolution(self):
        c = self.write()
        self.assertEqual(Path(c["experiment"]["output_root"]).resolve(), (self.root / "out").resolve())
        self.assertEqual(c["conditions"]["base"]["executor"], {"model": "model-x", "effort": "max"})
        self.assertEqual(c["conditions"]["cand"]["reviewer"], {"model": "model-z", "effort": "medium"})
        self.assertEqual(c["runtime"]["route"], "app-server")
        self.assertNotIn("provider", c["runtime"])
        self.assertIsNone(c["catalog"])

    def test_optional_provider_import_and_frozen_catalog_file_auth(self):
        home = self.root / "local codex"
        home.mkdir()
        secret = "SYNTHETIC-SECRET-MUST-NOT-ESCAPE"
        catalog = {"models": [{"slug": m, "supported_reasoning_levels": [{"effort": e}]}
                              for m, e in (("model-x", "max"), ("model-y", "high"), ("model-z", "medium"))]}
        (home / "catalog.json").write_text(json.dumps(catalog))
        (home / "config.toml").write_text('model_catalog_json = "catalog.json"\n[unrelated]\nprivate = "ignored"\n'
                                         '[model_providers.fictional]\nname = "Fictional"\n'
                                         'base_url = "https://inference.example.invalid/v1"\n'
                                         'requires_openai_auth = true\nwire_api = "responses"\n')
        for index, auth in enumerate(({"OPENAI_API_KEY": secret},
                                      {"auth_mode": "chatgpt", "tokens": {"access_token": secret, "refresh_token": secret}})):
            (home / "auth.json").write_text(json.dumps(auth))
            raw = tomllib.loads(BASE.format(name=f"provider{index}", scenario="light-tool-library"))
            raw["runtime"].update(codex_home=str(home), provider={"id": "fictional"}, catalog_from_codex=True)
            raw["runtime"]["isolation"]["credentials"] = {"mode": "copy-file"}
            c = cfgmod.validate(raw, base=self.root)
            self.assertEqual(c["runtime"]["isolation"]["credentials"]["source"], str((home / "auth.json").resolve()))
            prepare.prepare_experiment(c)
            exp = self.root / "out" / f"provider{index}"
            rendered = tomllib.loads((exp / "controller/base.client-config.toml").read_text())
            self.assertEqual(rendered["model_provider"], "fictional")
            self.assertEqual(rendered["web_search"], "disabled")
            self.assertEqual(rendered["model_providers"]["fictional"], c["runtime"]["provider"]["settings"])
            self.assertNotIn("forced_login_method", rendered)
            self.assertNotIn("unrelated", rendered)
            self.assertEqual((exp / "controller/model-catalog.json").read_bytes(), (home / "catalog.json").read_bytes())
            self.assertFalse((exp / "trials/base/client-home").exists())
            for file in exp.rglob("*"):
                if file.is_file() and ".git" not in file.parts:
                    self.assertNotIn(secret.encode(), file.read_bytes())
            (exp / "controller/model-catalog.json").write_text("{}")
            self.assertIn("frozen model catalog", " ".join(prepare.verify_prepared(exp)["problems"]))

    def test_standard_provider_and_unsupported_authentication(self):
        raw = tomllib.loads(BASE.format(name="openai", scenario="light-tool-library"))
        raw["runtime"]["provider"] = {"id": "openai", "settings": {}}
        c = cfgmod.validate(raw, base=self.root)
        rendered = codex_config.render_client_config(executor=c["profiles"]["executor"], isolation=c["runtime"]["isolation"],
                                                     features={}, workspace=self.root / "ws", provider=c["runtime"]["provider"])
        self.assertEqual(tomllib.loads(rendered)["model_provider"], "openai")
        for index, auth in enumerate(({"OPENAI_API_KEY": "SYNTHETIC-OPENAI-KEY"},
                                      {"auth_mode": "chatgpt", "tokens": {"access_token": "SYNTHETIC-ACCOUNT-TOKEN"}})):
            source = self.root / "standard-auth.json"
            source.write_text(json.dumps(auth))
            raw["experiment"]["name"] = f"standard{index}"
            raw["runtime"]["isolation"]["credentials"] = {"mode": "copy-file", "source": str(source)}
            prepare.prepare_experiment(cfgmod.validate(raw, base=self.root))
            output = tomllib.loads((self.root / f"out/standard{index}/controller/base.client-config.toml").read_text())
            self.assertEqual(output["cli_auth_credentials_store"], "file")
            self.assertEqual(output["model_provider"], "openai")
            self.assertNotIn("forced_login_method", output)
            self.assertNotIn("SYNTHETIC-", json.dumps(output))
        for setting in ({"env_key": "KEY"}, {"http_headers": {"Authorization": "synthetic-secret"}},
                        {"base_url": "https://user:synthetic-secret@example.invalid"}, {"wire_api": "chat"}):
            raw["runtime"]["provider"] = {"id": "fictional", "settings": setting}
            with self.assertRaises(EvalKitError) as error:
                cfgmod.validate(raw, base=self.root)
            self.assertNotIn("synthetic-secret", str(error.exception))

    def test_local_provider_survives_preparation_direct_and_imported(self):
        home = self.root / "synthetic codex"
        home.mkdir()
        for mode in ("direct", "imported"):
            for index, endpoint in enumerate(("http://localhost:8080/v1", "http://[::1]:8080/v1")):
                settings = {"name": "Fictional", "base_url": endpoint, "wire_api": "responses",
                            "requires_openai_auth": False, "request_max_retries": 0}
                provider = {"id": "fictional"}
                if mode == "direct":
                    provider["settings"] = settings
                else:
                    text = "[unrelated]\nprivate = 'synthetic unrelated value'\n[model_providers.fictional]\n"
                    text += "\n".join(key + " = " + json.dumps(value) for key, value in settings.items())
                    (home / "config.toml").write_text(text)
                name = f"local-{mode}-{index}"
                raw = tomllib.loads(BASE.format(name=name, scenario="light-tool-library"))
                raw["runtime"].update(codex_home=str(home), provider=provider)
                config = cfgmod.validate(raw, base=self.root)
                self.assertTrue(prepare.preflight(config)["ok"])
                prepare.prepare_experiment(config)
                exp = self.root / "out" / name
                self.assertTrue(prepare.verify_prepared(exp)["ok"])
                for condition in ("base", "cand"):
                    rendered = tomllib.loads((exp / f"controller/{condition}.client-config.toml").read_text())
                    self.assertEqual(rendered["model_providers"]["fictional"], settings)
                    self.assertNotIn("unrelated", rendered)
                    prepared = read_json(exp / f"trials/{condition}/prepared.json")
                    self.assertEqual(prepared["runtime"]["credentials_mode"], "none")
                    self.assertIn("provider_fingerprint", prepared["runtime"])

    def test_denial_baseline_and_controller_paths_cannot_be_replaced(self):
        c = self.write()
        c["runtime"]["isolation"]["writable_paths"] = codex_config.default_denied_paths()
        prepare.prepare_experiment(c)
        exp = (self.root / "out/exp1").resolve()
        fs = tomllib.loads((exp / "controller/base.client-config.toml").read_text())["permissions"]["trial"]["filesystem"]
        for path in [*codex_config.default_denied_paths(), str(exp), str(exp.parent), str(exp / "trials/base")]:
            self.assertEqual(fs[path], "none")
        for path in ("workspace", "workspace/.git", "workspace/.tmp"):
            self.assertEqual(fs[str(exp / "trials/base" / path)], "write")
        with self.assertRaisesRegex(EvalKitError, "Protected path conflicts"):
            codex_config.render_client_config(executor=c["profiles"]["executor"], features={},
                                             isolation={"protected_paths": [str(self.root)]}, workspace=self.root / "ws")

    def test_client_paths_resolve_against_configuration_and_names_stay_portable(self):
        cfg = self.root / "experiment.toml"
        raw = BASE.format(name="exp1", scenario="light-tool-library")
        cfg.write_text(raw.replace('harness = "codex"', 'harness = "codex"\nclient = "tools/codex"')
                       .replace('[conditions.cand]', '[conditions.cand]\nclient = "codex-test"'))
        conditions = cfgmod.load(cfg)["conditions"]
        self.assertEqual(Path(conditions["base"]["client"]), (self.root / "tools/codex").resolve())
        self.assertEqual(conditions["cand"]["client"], "codex-test")

    def test_runtime_config_rejects_non_boolean_isolation_flags(self):
        cfg = self.root / "invalid.toml"
        raw = BASE.format(name="exp1", scenario="light-tool-library")
        bad_settings = (('denied_paths = []', 'denied_paths = []\nnetwork = "false"'),
                        ('denied_paths = []', 'denied_paths = "/somewhere"'),
                        ('wake_on_agent_messages = true', 'wake_on_agent_messages = "false"'))
        for before, after in bad_settings:
            with self.subTest(setting=after):
                cfg.write_text(raw.replace(before, after))
                with self.assertRaises(EvalKitError):
                    cfgmod.load(cfg)

    def test_codex_config_renders_fixed_features_once_and_preserves_a_unicode_path(self):
        cfg = self.root / "experiment.toml"
        raw = BASE.format(name="exp1", scenario="light-tool-library")
        cfg.write_text(raw.replace('output_root = "out"', 'output_root = "out-🧪"')
                       .replace('wake_on_agent_messages = true', 'wake_on_agent_messages = true, apps = false'))
        experiment = cfgmod.load(cfg)
        prepare.prepare_experiment(experiment)
        target = Path(experiment["experiment"]["output_root"]) / "exp1"
        rendered = tomllib.loads((target / "controller/base.client-config.toml").read_text())
        self.assertIs(rendered["features"]["apps"], False)
        self.assertIs(rendered["features"]["wake_on_agent_messages"], True)
        self.assertIn(str(target / "trials/base/workspace/.git"), rendered["permissions"]["trial"]["filesystem"])

        cfg.write_text(raw.replace('wake_on_agent_messages = true', 'wake_on_agent_messages = true, apps = true'))
        with self.assertRaisesRegex(EvalKitError, "require.*disabled"):
            prepare.prepare_experiment(cfgmod.load(cfg))

    def test_invalid_configurations_are_rejected(self):
        for bad in ('schema = "other"\n', ):
            p = self.root / "bad.toml"
            p.write_text(bad)
            with self.assertRaises(EvalKitError):
                cfgmod.load(p)
        for mutate in (lambda s: s.replace('harness = "codex"', 'harness = "nonsense"'),
                       lambda s: s.replace("reviewer_ceiling = 12", "reviewer_ceiling = 0"),
                       lambda s: s.replace('name = "exp1"', 'name = "../escape"'),
                       lambda s: s + '\n[strategy]\norder = ["base"]\n',
                       lambda s: s.replace("reviewer_ceiling = 12", "reviewer_ceiling = 12\nreviewer_cieling = 3"),  # misspelt key
                       lambda s: s.replace('name = "exp1"', 'name = "exp1"\noutptu_root = "x"'),
                       lambda s: s + '\n[surprise]\nx = 1\n'):
            p = self.root / "bad.toml"
            p.write_text(mutate(BASE.format(name="exp1", scenario="light-tool-library")))
            with self.assertRaises(EvalKitError):
                cfgmod.load(p)

    def test_profile_catalog_statuses(self):
        c = self.write()
        cat = {"model-x": {"max", "high"}, "model-y": {"high"}}
        by = {(r["condition"], r["role"]): r["status"] for r in cfgmod.check_profiles(c, cat)}
        self.assertEqual(by[("base", "executor")], "supported")
        self.assertEqual(by[("cand", "reviewer")], "unsupported")  # model-z absent
        self.assertEqual({r["status"] for r in cfgmod.check_profiles(c, None)}, {"unvalidated"})

    # preparation --------------------------------------------------------------------------------
    def test_prepare_two_conditions_isolated_and_comparable(self):
        c = self.write()
        before = (git(self.repo, "status", "--porcelain"), git(self.repo, "rev-parse", "HEAD"), git(self.repo, "stash", "list"))
        m = prepare.prepare_experiment(c)
        self.assertEqual(before, (git(self.repo, "status", "--porcelain"), git(self.repo, "rev-parse", "HEAD"), git(self.repo, "stash", "list")))
        exp = Path(c["experiment"]["output_root"]) / "exp1"
        self.assertTrue(prepare.verify_prepared(exp)["ok"])
        base, cand = (read_json(exp / "trials" / n / "prepared.json") for n in ("base", "cand"))
        self.assertNotEqual(base["snapshot"]["fingerprint"], cand["snapshot"]["fingerprint"])
        self.assertEqual(base["fixture_files"]["inputs/loans.json"], cand["fixture_files"]["inputs/loans.json"])  # identical task data
        differing = {k for k in base["fixture_files"] if base["fixture_files"][k] != cand["fixture_files"].get(k)}
        self.assertEqual(differing, {"request.md"})  # only the condition's reviewer profile text differs
        self.assertIn("request.md", json.dumps(m["fixture_differences_between_conditions"]))
        self.assertEqual(base["requested_profiles"]["reviewer"]["model"], "model-y")
        self.assertEqual(cand["requested_profiles"]["reviewer"]["model"], "model-z")
        self.assertEqual([x["path"] for x in m["snapshot_comparisons"]["base..cand"]["changed"]], ["SKILL.md"])
        # legacy-compatible superset
        for key in ("revision", "scenario", "harness", "skill_path", "skill_sha256", "fixture_sha256", "fixture_files", "prompt_sha256"):
            self.assertIn(key, base)
        prompt = (exp / "trials" / "cand" / "prompt.txt").read_text()
        self.assertIn("agentic-execution", prompt)
        request = (exp / "trials" / "cand" / "workspace" / "request.md").read_text()
        self.assertIn("model-z", request)  # reviewer profile of that condition
        self.assertNotIn("{{", request)
        self.assertIn("safety ceiling is 12 actual reviewer invocations", request)
        self.assertIn("thirteenth", request)

    def test_light_has_no_default_review_cap_and_full_keeps_its_default(self):
        # Light: no hardcoded review-count cap unless configured; Full keeps its default safety ceiling of 20.
        for scenario, name, expected in (("light-tool-library", "light", "No review-count or duration limit is configured"),
                                         ("full-stocktake", "full", "At most 20 independent reviewer invocations")):
            p = self.root / f"{name}.toml"
            p.write_text(BASE.format(name=name, scenario=scenario).replace("[limits]\nreviewer_ceiling = 12\n", ""))
            c = cfgmod.load(p)
            self.assertNotIn("reviewer_ceiling", p.read_text())
            prepare.prepare_experiment(c)
            request = (Path(c["experiment"]["output_root"]) / name / "trials" / "base" / "workspace" / "request.md").read_text()
            self.assertIn(expected, request)
            self.assertNotIn("{{", request)

    def test_output_root_below_a_symlink_verifies(self):
        # e.g. macOS /tmp or a linked volume: rendered paths and verification use the same canonical location
        real = self.root / "real"
        real.mkdir()
        (self.root / "link").symlink_to(real)
        p = self.root / "exp.toml"
        p.write_text(BASE.format(name="e", scenario="light-tool-library").replace('output_root = "out"', f'output_root = "{self.root / "link"}"'))
        c = cfgmod.load(p)
        self.assertEqual(c["experiment"]["output_root"], str(real.resolve()))
        prepare.prepare_experiment(c)
        report = prepare.verify_prepared(self.root / "link" / "e")
        self.assertTrue(report["ok"], report["problems"])

    def test_client_config_contains_no_credentials_by_default(self):
        c = self.write()
        prepare.prepare_experiment(c)
        cfg = (Path(c["experiment"]["output_root"]) / "exp1" / "controller" / "base.client-config.toml").read_text()
        self.assertNotIn("cli_auth_credentials_store", cfg)
        self.assertIn('web_search = "disabled"', cfg)
        self.assertIn("enabled = false", cfg)

    def test_existing_destination_and_failed_preflight_leave_nothing(self):
        c = self.write()
        prepare.prepare_experiment(c)
        with self.assertRaises(EvalKitError):
            prepare.prepare_experiment(c)  # destination exists
        c2 = self.write(name="exp2", scenario="no-such-scenario")
        with self.assertRaises(EvalKitError):
            prepare.prepare_experiment(c2)
        self.assertFalse((Path(c2["experiment"]["output_root"]) / "exp2").exists())
        self.assertFalse((Path(c2["experiment"]["output_root"]) / ".exp2.preparing").exists())

    def test_failed_snapshot_cleans_staging(self):
        c = self.write(name="exp3")
        c["conditions"]["cand"]["snapshot"]["skill_path"] = "missing/skill"
        with self.assertRaises(EvalKitError):
            prepare.prepare_experiment(c)
        self.assertFalse((Path(c["experiment"]["output_root"]) / ".exp3.preparing").exists())

    def test_verify_prepared_detects_stale_state(self):
        c = self.write()
        prepare.prepare_experiment(c)
        exp = Path(c["experiment"]["output_root"]) / "exp1"
        ws = exp / "trials" / "base" / "workspace"
        skill_md = ws / snapshot.DEFAULT_SKILL_PATH.replace("plugins/general/agentic-execution/skills", ".agents/skills") / "SKILL.md"
        self.assertTrue(skill_md.exists())
        os.chmod(skill_md, 0o644)
        skill_md.write_text("tampered")
        r = prepare.verify_prepared(exp)
        self.assertFalse(r["ok"])
        self.assertTrue(any("installed Skill differs" in p for p in r["problems"]))
        skill_md.write_text((exp / "controller" / "snapshots").exists() and "x")  # still tampered
        (ws / "inputs" / "loans.json").write_text("{}")
        (exp / "trials" / "cand" / "prompt.txt").write_text("other")
        problems = " ".join(prepare.verify_prepared(exp)["problems"])
        self.assertIn("fixture files changed", problems)
        self.assertIn("prompt differs", problems)
        # an extra discoverable skill or a pre-made client home is caught before launch
        extra = ws / ".agents" / "skills" / "other" / "SKILL.md"
        extra.parent.mkdir(parents=True)
        extra.write_text("# planted")
        (exp / "trials" / "cand" / "client-home").mkdir()
        problems = " ".join(prepare.verify_prepared(exp)["problems"])
        self.assertIn("base: unexpected files beside the installed Skill", problems)
        self.assertIn("cand: client-home exists before launch", problems)

    def test_executed_condition_does_not_block_the_next_one(self):
        c = self.write()
        prepare.prepare_experiment(c)
        exp = Path(c["experiment"]["output_root"]) / "exp1"
        base = exp / "trials" / "base"
        (base / "workspace" / "solution").mkdir()
        (base / "workspace" / "solution" / "report.json").write_text("{}")  # ordinary executor output
        self.assertFalse(prepare.verify_prepared(exp)["ok"])  # not started: a changed workspace is stale state
        (base / "protocol-output.jsonl").write_text("")  # execution marker
        r = prepare.verify_prepared(exp, launch="cand")
        self.assertTrue(r["ok"], r["problems"])
        self.assertEqual(r["conditions"], {"base": "executed", "cand": "pending"})
        self.assertFalse(prepare.verify_prepared(exp, launch="base")["ok"])  # an executed condition cannot be relaunched
        (exp / "controller" / "base.client-config.toml").write_text("tampered")
        self.assertTrue(any("client configuration" in p for p in prepare.verify_prepared(exp)["problems"]))

    def test_launch_path_must_match_registered_condition(self):
        c = self.write()
        prepare.prepare_experiment(c)
        exp = Path(c["experiment"]["output_root"]) / "exp1"
        base = exp / "trials/base"
        self.assertTrue(prepare.verify_prepared(exp, launch="base", launch_trial=base)["ok"])
        for path in (exp / "trials/cand", exp / "trials/copied"):
            with self.subTest(path=path.name):
                report = prepare.verify_prepared(exp, launch="base", launch_trial=path)
                self.assertFalse(report["ok"])
                self.assertTrue(any("launch path does not match" in p for p in report["problems"]))
        alias = exp / "trials/alias"
        alias.symlink_to(base, target_is_directory=True)
        self.assertFalse(prepare.verify_prepared(exp, launch="base", launch_trial=alias)["ok"])

    def test_matching_symlinked_fixture_is_refused(self):
        c = self.write()
        prepare.prepare_experiment(c)
        exp = Path(c["experiment"]["output_root"]) / "exp1"
        local = exp / "trials/base/workspace/inputs/loans.json"
        elsewhere = self.root / "synthetic-copy.json"
        local.rename(elsewhere)
        local.symlink_to(elsewhere)
        report = prepare.verify_prepared(exp, launch="base")
        self.assertFalse(report["ok"])
        self.assertTrue(any("fixture contains a link" in p for p in report["problems"]))

    def test_destination_inside_git_worktree_fails_preflight(self):
        c = self.write()
        c["experiment"]["output_root"] = str(self.repo / "runs")
        chk = {x["check"]: x for x in prepare.preflight(c)["checks"]}["destination_outside_git_worktree"]
        self.assertEqual(chk["status"], "fail")
        c["experiment"]["allow_output_inside_git_worktree"] = True
        chk = {x["check"]: x for x in prepare.preflight(c)["checks"]}["destination_outside_git_worktree"]
        self.assertEqual(chk["status"], "warn")
        p = self.root / "exp-noroot.toml"  # output_root has no implicit default inside the repository
        p.write_text(BASE.format(name="x", scenario="light-tool-library").replace('output_root = "out"\n', ""))
        with self.assertRaises(EvalKitError):
            cfgmod.load(p)

    def test_identical_content_keeps_each_conditions_own_provenance(self):
        skill = self.repo / snapshot.DEFAULT_SKILL_PATH
        (skill / "SKILL.md").write_text("# Skill\nversion one\n")  # worktree now equals the committed main content
        plugin = skill.parent.parent / "plugin.json"  # package metadata differs: provenance, not content
        plugin.write_text('{"version": "9.9.9-worktree"}')
        c = self.write()
        prepare.prepare_experiment(c)
        exp = Path(c["experiment"]["output_root"]) / "exp1"
        base = read_json(exp / "trials" / "base" / "prepared.json")["snapshot"]
        cand = read_json(exp / "trials" / "cand" / "prepared.json")["snapshot"]
        self.assertEqual(base["fingerprint"], cand["fingerprint"])
        self.assertEqual(base["source"]["type"], "git")
        self.assertEqual(cand["source"]["type"], "worktree")
        self.assertEqual(cand["content_first_stored_from"]["type"], "git")
        self.assertEqual(cand["package_metadata"]["declared_version"], "9.9.9-worktree")
        self.assertNotEqual((base["package_metadata"] or {}).get("declared_version"), "9.9.9-worktree")

    def test_denied_destination_is_flagged(self):
        c = self.write()
        c["runtime"]["isolation"]["denied_paths"] = [str(self.root)]
        warn = [x for x in prepare.preflight(c)["checks"] if x["check"] == "destination_outside_denied_paths"][0]
        self.assertEqual(warn["status"], "warn")

    def test_private_data_checkout_opt_in_and_source_repository_refusal(self):
        private = self.root / "private-data"
        private.mkdir()
        git(private, "init", "-q")
        c = self.write()
        c["experiment"]["output_root"] = str((private / "runs").resolve())
        self.assertFalse(prepare.preflight(c)["ok"])
        c["experiment"]["allow_output_inside_git_worktree"] = True
        self.assertTrue(prepare.preflight(c)["ok"])
        prepare.prepare_experiment(c)
        self.assertTrue(prepare.verify_prepared(private / "runs/exp1")["ok"])
        for root in (self.repo / "runs", prepare.EVALS_DIR / "runs"):
            c["experiment"]["output_root"] = str(root)
            self.assertIn("destination_outside_sources", prepare.preflight(c)["failed"])
            with self.assertRaisesRegex(EvalKitError, "destination_outside_sources"):
                prepare.prepare_experiment(c)

    def test_worktree_opt_in_requires_boolean(self):
        raw = tomllib.loads(BASE.format(name="x", scenario="light-tool-library"))
        for value in ("true", 1, None):
            raw["experiment"]["allow_output_inside_git_worktree"] = value
            with self.assertRaisesRegex(EvalKitError, "must be a boolean"):
                cfgmod.validate(raw, base=self.root)

    def test_all_profiles_have_scenarios_and_cross_checks(self):
        from evalkit import scenarios, verify
        reg = scenarios.registry()
        self.assertEqual({s.profile for s in reg.values()}, {"focused", "capability-probe", "light-lifecycle", "full-lifecycle"})
        self.assertTrue(verify.verify_scenario_expected("light-tool-library")["equal"])
        self.assertTrue(verify.verify_scenario_expected("full-stocktake")["equal"])

    def test_probe_scenario_prepares_without_fixture_commit(self):
        c = self.write(name="probe", scenario="capability-wake-probe")
        prepare.prepare_experiment(c)
        exp = Path(c["experiment"]["output_root"]) / "probe"
        self.assertTrue(prepare.verify_prepared(exp)["ok"])
        self.assertTrue((exp / "trials" / "base" / "workspace" / "probe-input.txt").is_file())


if __name__ == "__main__":
    unittest.main()
