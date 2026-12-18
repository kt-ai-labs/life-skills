"""Model-free selected production adapter preparation and startup regressions."""
import json
import os
import tempfile
import threading
import tomllib
import unittest
from pathlib import Path
from unittest.mock import patch

from evalkit import config, live, prepare, snapshot
from evalkit.util import EvalKitError, read_json
from tests.synth import git, make_skill_repo
from tests.test_prepare import BASE
from tests.test_adapter import FakeTransport, THREAD
from evalkit.native_activity import CallerStopped, check_stop


def native_config(base):
    """Synthetic shape of installed native named-profile read-back, not native proof."""
    result = json.loads(json.dumps(base))
    profile = result["permissions"]["trial"]
    profile.update(dict.fromkeys(("description", "extends", "workspace_roots", "credentials")))
    profile["filesystem"] = {key: "deny" if value == "none" else value
                             for key, value in profile["filesystem"].items()}
    profile["filesystem"]["glob_scan_max_depth"] = None
    profile["network"].update(dict.fromkeys(("proxy_url", "enable_socks5", "transparent_tcp", "socks_url",
        "enable_socks5_udp", "allow_upstream_proxy", "dangerously_allow_non_loopback_proxy",
        "dangerously_allow_all_unix_sockets", "mode", "domains", "unix_sockets", "allow_local_binding", "mitm")))
    return result


class RecoveryAdapterTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.repo = make_skill_repo(self.root)
        self.adapter = self.repo / snapshot.DEFAULT_ADAPTER_PATH
        self.adapter.mkdir(parents=True)
        (self.adapter / "adapter.py").write_text("print('synthetic adapter')\n")
        (self.adapter / "hooks.example.json").write_text(json.dumps({"hooks": {"SessionStart": [
            {"matcher": "^compact$", "hooks": [{"type": "command", "command": "synthetic",
                                             "timeout": 10, "additionalContextLimit": 131072}]}]}}))
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-qm", "synthetic adapter")

    def tearDown(self):
        self.temp.cleanup()

    def raw(self, name="adapter"):
        raw = tomllib.loads(BASE.format(name=name, scenario="light-tool-library"))
        raw["conditions"]["cand"]["snapshot"] = {"type": "git", "repo": "repo", "ref": "main"}
        raw["conditions"]["cand"]["recovery_adapter"] = {"type": "git", "repo": "repo", "ref": "main"}
        return raw

    def prepared(self, name="adapter", scenario="light-tool-library"):
        raw = self.raw(name)
        raw["experiment"]["scenario"] = scenario
        prepare.prepare_experiment(config.validate(raw, base=self.root))
        return self.root / "out" / name

    def test_matched_installs_with_activation_before_fingerprints(self):
        raw = self.raw("matched")
        raw["experiment"]["scenario"] = "codex-semantic-fault"
        raw["conditions"]["base"]["recovery_adapter"] = dict(raw["conditions"]["cand"]["recovery_adapter"])
        prepare.prepare_experiment(config.validate(raw, base=self.root), disabled_recovery=("base",))
        exp = self.root / "out/matched"
        self.assertTrue(prepare.verify_prepared(exp)["ok"])
        base = read_json(exp / "trials/base/prepared.json")
        cand = read_json(exp / "trials/cand/prepared.json")
        self.assertEqual(base["snapshot"]["fingerprint"], cand["snapshot"]["fingerprint"])
        self.assertEqual(base["recovery_adapter"]["fingerprint"], cand["recovery_adapter"]["fingerprint"])
        self.assertIs(base["recovery_adapter"]["active"], False)
        self.assertIsNone(base["recovery_adapter"]["setup"])
        self.assertNotIn("active", cand["recovery_adapter"])
        for name in ("base", "cand"):
            rendered_path = exp / "controller" / (name + ".client-config.toml")
            rendered = tomllib.loads(rendered_path.read_text())
            workspace = (exp / "trials" / name / "workspace").resolve()
            self.assertEqual(rendered["projects"], {str(workspace): {"trust_level": "trusted"}})
            self.assertEqual(rendered["features"].get("hooks", False), name == "cand")
            self.assertEqual(prepare.sha256_file(rendered_path),
                             (base if name == "base" else cand)["runtime"]["client_config_sha256"])
        self.assertEqual({k for k in set(base["fixture_files"]) | set(cand["fixture_files"])
                          if base["fixture_files"].get(k) != cand["fixture_files"].get(k)}, {".codex/hooks.json"})
        self.assertIn("Register the current Task", (exp / "trials/base/prompt.txt").read_text())
        self.assertIn("Register the current Task", (exp / "trials/cand/prompt.txt").read_text())
        a, b = (exp / "trials/base/workspace", exp / "trials/cand/workspace")
        self.assertEqual((exp / "trials/base/prompt.txt").read_text().replace(str(a), "<workspace>"),
                         (exp / "trials/cand/prompt.txt").read_text().replace(str(b), "<workspace>"))
        (exp / "trials/base/workspace/.agents/codex/adapter.py").write_text("tampered disabled install")
        self.assertFalse(prepare.verify_prepared(exp)["ok"])

    def matched_prepared(self, name):
        raw = self.raw(name)
        raw["experiment"]["scenario"] = "codex-semantic-fault"
        raw["conditions"]["base"]["recovery_adapter"] = dict(raw["conditions"]["cand"]["recovery_adapter"])
        raw["conditions"] = {"Disabled": raw["conditions"]["base"], "Enabled": raw["conditions"]["cand"]}
        raw["strategy"] = {"order": ["Disabled", "Enabled"]}
        configured = config.validate(raw, base=self.root)
        manifest = prepare.prepare_experiment(configured, disabled_recovery=("Disabled",))
        return (self.root / "out" / name).resolve(), manifest

    def test_actual_prepared_input_accounting_and_unexplained_input_refusal(self):
        from tests.test_semantic_transitions import c
        for failure in (None, "prompt", "fixture", "configuration", "component", "extra"):
            with self.subTest(failure=failure):
                root, manifest = self.matched_prepared("account" + str(failure))
                trial = root / "trials/Enabled"
                if failure == "prompt":
                    with (trial / "prompt.txt").open("a") as stream:
                        stream.write("Unaccounted advice.\n")
                elif failure == "fixture":
                    path = trial / "prepared.json"
                    value = read_json(path)
                    value["fixture_files"]["AGENTS.md"] = "different"
                    path.write_text(json.dumps(value))
                elif failure == "configuration":
                    with (root / "controller/Enabled.client-config.toml").open("a") as stream:
                        stream.write('\n[unexplained]\ninstruction = "advice"\n')
                elif failure == "component":
                    path = trial / "prepared.json"
                    value = read_json(path)
                    value["snapshot"]["fingerprint"] = "different"
                    path.write_text(json.dumps(value))
                elif failure == "extra":
                    (trial / "workspace/extra.txt").write_text("Unaccounted advice.\n")
                if failure:
                    with self.assertRaises(EvalKitError):
                        c.prepared_input_accounting(root, manifest)
                    self.assertFalse((root / "controller/prepared-inputs.json").exists())
                else:
                    value = c.prepared_input_accounting(root, manifest)
                    self.assertIn("AGENTS.md", value["arms"]["Disabled"]["discoverable_files"])
                    self.assertEqual(read_json(root / "controller/prepared-inputs.json"), value)

    def test_actual_internal_preparation_cancellation_before_publication(self):
        for boundary in ("freeze", "install", "fixture_commit", "self_verification"):
            with self.subTest(boundary=boundary):
                stop, calls = threading.Event(), []
                owner, attribute = {"freeze": (snapshot, "freeze"), "install": (snapshot, "install"),
                    "fixture_commit": (prepare, "_fixture_commit"),
                    "self_verification": (prepare, "verify_prepared")}[boundary]
                original = getattr(owner, attribute)
                def interrupt(*args, **kwargs):
                    result = original(*args, **kwargs)
                    calls.append(True)
                    stop.set()
                    return result
                configured = config.validate(self.raw("cancel" + boundary), base=self.root)
                with patch.object(owner, attribute, side_effect=interrupt), self.assertRaises(CallerStopped):
                    prepare.prepare_experiment(configured, check_forward=lambda: check_stop(stop))
                self.assertEqual(len(calls), 1)
                self.assertFalse((self.root / "out" / ("cancel" + boundary)).exists())
                self.assertFalse((self.root / "out" / (".cancel" + boundary + ".preparing")).exists())
                evidence = self.root / "out" / (".cancel" + boundary + ".preparation-evidence")
                results = [read_json(p) for p in evidence.glob("*.json")]
                self.assertTrue(results)
                self.assertTrue(all(r["cleanup"]["children_exit_verified"] for r in results))

    def test_common_project_trust_and_hook_activation_refusals(self):
        from tests.test_semantic_transitions import c
        for name in ("Disabled", "Enabled"):
            for mutation in ("missing", "untrusted", "extra", "hooks"):
                with self.subTest(condition=name, mutation=mutation):
                    root, manifest = self.matched_prepared(name + mutation)
                    path = root / "controller" / (name + ".client-config.toml")
                    text = path.read_text()
                    workspace = str(root / "trials" / name / "workspace")
                    project = '[projects.' + json.dumps(workspace) + ']\ntrust_level = "trusted"\n'
                    self.assertIn(project, text)
                    if mutation == "missing":
                        text = text.replace(project, "")
                    elif mutation == "untrusted":
                        text = text.replace('trust_level = "trusted"', 'trust_level = "untrusted"')
                    elif mutation == "extra":
                        text += '\n[projects."/unrelated"]\ntrust_level = "trusted"\n'
                    elif name == "Disabled":
                        text = text.replace("[features]\n", "[features]\nhooks = true\n")
                    else:
                        text = text.replace("hooks = true", "hooks = false")
                    path.write_text(text)
                    with self.assertRaisesRegex(EvalKitError, "configuration difference"):
                        c.prepared_input_accounting(root, manifest)
                    self.assertFalse((root / "controller/prepared-inputs.json").exists())

    def test_disabled_activation_refused_for_ordinary_scenario_and_missing_selection(self):
        for scenario, disabled in (("light-tool-library", ("cand",)), ("codex-semantic-fault", ("base",))):
            raw = self.raw("invalid")
            raw["experiment"]["scenario"] = scenario
            with self.assertRaisesRegex(EvalKitError, "restricted"):
                prepare.prepare_experiment(config.validate(raw, base=self.root), disabled_recovery=disabled)
            self.assertFalse((self.root / "out/invalid").exists())

    def test_experimental_callback_refused_before_ordinary_client_start(self):
        exp = self.prepared("ordinarycallback")
        with self.assertRaisesRegex(EvalKitError, "restricted"):
            live.run_trial(exp / "trials/cand", authorization={}, experiment_sequence=lambda *_: {})
        self.assertFalse((exp / "trials/cand/thread-start.json").exists())

    def test_component_identity_entrypoint_modes_and_tamper(self):
        spec = {"type": "git", "repo": str(self.repo), "ref": "main"}
        original = snapshot.capture(spec)["manifest"]
        adapter = snapshot.freeze(spec, self.root / "store", component="recovery-adapter")
        self.assertEqual(adapter["component"], "recovery-adapter")
        self.assertEqual(adapter["entrypoint"], "adapter.py")
        self.assertEqual(adapter["schema"], "ae-eval-recovery-adapter-snapshot/1")
        self.assertNotIn("skill_path", adapter)
        self.assertNotIn("SKILL.md", {f["path"] for f in adapter["files"]})
        dest = self.root / "installed"
        snapshot.install(self.root / "store" / adapter["fingerprint"], dest)
        self.assertTrue(snapshot.verify_tree(dest, adapter)["ok"])
        os.chmod(dest / "adapter.py", 0o755)
        self.assertFalse(snapshot.verify_tree(dest, adapter)["ok"])
        os.chmod(dest / "adapter.py", 0o644)
        (dest / "extra").write_text("extra")
        self.assertFalse(snapshot.verify_tree(dest, adapter)["ok"])
        self.assertEqual(original["fingerprint"], snapshot.capture(spec)["manifest"]["fingerprint"])
        bad = dict(adapter, component="unknown")
        self.assertFalse(snapshot.verify_tree(dest, bad)["ok"])

    def test_missing_entrypoint_and_link_refused(self):
        spec = {"type": "directory", "path": str(self.adapter)}
        (self.adapter / "adapter.py").unlink()
        with self.assertRaisesRegex(EvalKitError, "adapter.py"):
            snapshot.capture(spec, component="recovery-adapter")
        (self.adapter / "adapter.py").symlink_to(self.adapter / "hooks.example.json")
        with self.assertRaises(EvalKitError):
            snapshot.capture(spec, component="recovery-adapter")

    def test_exact_sibling_install_and_baseline_absence(self):
        exp = self.prepared()
        self.assertTrue(prepare.verify_prepared(exp)["ok"])
        base = exp / "trials/base/workspace"
        cand = exp / "trials/cand/workspace"
        self.assertFalse((base / ".agents/codex").exists())
        self.assertNotIn("projects", tomllib.loads((exp / "controller/base.client-config.toml").read_text()))
        self.assertTrue((cand / ".agents/codex/adapter.py").is_file())
        self.assertTrue((cand / ".agents/skills/agentic-execution/SKILL.md").is_file())
        meta = read_json(exp / "trials/cand/prepared.json")["recovery_adapter"]
        self.assertEqual(meta["source"]["commit"], git(self.repo, "rev-parse", "HEAD").strip())
        (cand / ".agents/codex/extra.py").write_text("tamper")
        self.assertIn("installed recovery adapter", " ".join(prepare.verify_prepared(exp)["problems"]))

    def test_git_correspondence_refused(self):
        raw = self.raw()
        raw["conditions"]["cand"]["snapshot"]["ref"] = "HEAD~1"
        with self.assertRaisesRegex(EvalKitError, "same repository/revision"):
            prepare.prepare_experiment(config.validate(raw, base=self.root))
        self.assertFalse((self.root / "out/adapter").exists())

    def test_explicit_non_git_sources_keep_separate_provenance(self):
        raw = self.raw()
        raw["conditions"]["cand"]["snapshot"] = {"type": "worktree", "repo": "repo"}
        raw["conditions"]["cand"]["recovery_adapter"] = {"type": "worktree", "repo": "repo"}
        prepare.prepare_experiment(config.validate(raw, base=self.root))
        meta = read_json(self.root / "out/adapter/trials/cand/prepared.json")
        self.assertEqual(meta["snapshot"]["source"]["type"], "worktree")
        self.assertEqual(meta["recovery_adapter"]["source"]["type"], "worktree")

    def test_adapter_selection_is_codex_appserver_only_and_strict(self):
        for harness, route in (("codex", "cli"), ("claude", "cli")):
            raw = self.raw()
            raw["runtime"].update(harness=harness, route=route)
            with self.assertRaises(EvalKitError):
                config.validate(raw, base=self.root)
        raw = self.raw()
        raw["conditions"]["cand"]["recovery_adapter"]["skill_path"] = "wrong"
        with self.assertRaises(EvalKitError):
            config.validate(raw, base=self.root)

    def test_protected_declaration_ignore_project_trust_and_root_guidance(self):
        exp = self.prepared()
        ws = exp / "trials/cand/workspace"
        meta = read_json(exp / "trials/cand/prepared.json")
        setup = meta["recovery_adapter"]["setup"]
        declaration = read_json(ws / ".codex/hooks.json")
        hook = declaration["hooks"]["SessionStart"][0]["hooks"][0]
        self.assertEqual(hook["command"], setup["command"])
        self.assertEqual(setup["event"], "SessionStart")
        self.assertEqual(setup["native_event"], "sessionStart")
        self.assertIn(str(ws / ".agents/codex/adapter.py"), hook["command"])
        self.assertIn(".codex/hooks.json", meta["fixture_files"])
        self.assertIn(".agentic-execution/active/probe", git(ws, "check-ignore", ".agentic-execution/active/probe"))
        rendered = tomllib.loads((exp / "controller/cand.client-config.toml").read_text())
        self.assertEqual(rendered["projects"][str(ws)]["trust_level"], "trusted")
        self.assertTrue(rendered["features"]["hooks"])
        self.assertNotIn("hooks", rendered)
        prompt = (exp / "trials/cand/prompt.txt").read_text()
        self.assertIn("Register the current Task with the installed adapter", prompt)
        self.assertIn("<actual-existing-task-directory>", prompt)
        self.assertNotIn("register", (exp / "trials/base/prompt.txt").read_text())
        self.assertFalse((exp / "trials/base/workspace/.codex/hooks.json").exists())
        self.assertTrue(prepare.verify_prepared(exp)["ok"])

    def test_declaration_and_ignore_tamper_are_refused(self):
        for index, rel in enumerate((".codex/hooks.json", ".gitignore")):
            exp = self.prepared(f"tamper{index}")
            (exp / "trials/cand/workspace" / rel).write_text("{}\n")
            self.assertFalse(prepare.verify_prepared(exp)["ok"])

    def test_native_hook_disable_conflicts_with_selection(self):
        raw = self.raw()
        raw["runtime"]["features"]["hooks"] = False
        with self.assertRaisesRegex(EvalKitError, "requires native hooks"):
            prepare.prepare_experiment(config.validate(raw, base=self.root))

    def test_frozen_adapter_and_manifest_fail_closed(self):
        for index, failure in enumerate(("store", "missing", "malformed", "link")):
            exp = self.prepared(f"frozen{index}")
            manifest = exp / "controller/cand.adapter-manifest.json"
            meta = read_json(manifest)
            if failure == "store":
                file = exp / "controller/adapter-snapshots" / meta["fingerprint"] / "files/adapter.py"
                file.chmod(0o644)
                file.write_text("tampered frozen bytes")
            elif failure == "missing":
                manifest.unlink()
            elif failure == "malformed":
                manifest.write_text("{}")
            else:
                manifest.unlink()
                manifest.symlink_to(exp / "controller/cand.snapshot-manifest.json")
            self.assertFalse(prepare.verify_prepared(exp)["ok"])

    def test_adapter_sources_are_denied_even_when_read_granted(self):
        separate = self.root / "adapter-directory"
        import shutil
        shutil.copytree(self.adapter, separate)
        raw = self.raw()
        raw["conditions"]["cand"]["recovery_adapter"] = {"type": "directory", "path": str(separate)}
        raw["runtime"]["isolation"]["readable_paths"] = [str(separate)]
        prepare.prepare_experiment(config.validate(raw, base=self.root))
        exp = self.root / "out/adapter"
        for name in ("base", "cand"):
            rendered = tomllib.loads((exp / f"controller/{name}.client-config.toml").read_text())
            self.assertEqual(rendered["permissions"]["trial"]["filesystem"][str(separate)], "none")

    def run_startup(self, name, fault=None, experiment_sequence=None):
        exp = self.prepared(name, "codex-semantic-fault" if experiment_sequence else "light-tool-library")
        trial = exp / "trials/cand"
        ws = trial / "workspace"
        meta = read_json(trial / "prepared.json")
        setup = meta["recovery_adapter"]["setup"]
        attestation = exp / "controller/cand.isolation.json"
        attestation.write_text(json.dumps({"schema": live.ATTESTATION_SCHEMA, "condition": "cand", "result": "enforced",
            "client_config_sha256": meta["runtime"]["client_config_sha256"], "client_version": "synthetic-test",
            "client_sha256": "a" * 64, "checks": dict.fromkeys(live.ATTESTATION_CHECKS, True)}))
        # Synthetic gate fixture only: no installed isolation canary or live model runs.
        auth = {"execute_live": True, "isolation_attested": True, "authorized_by": "synthetic-test",
                "trial": "cand", "isolation_attestation": str(attestation)}
        stop = threading.Event()
        base_config = tomllib.loads((exp / "controller/cand.client-config.toml").read_text())

        class Peer(FakeTransport):
            def send(self, message):
                method = message.get("method")
                if method == "hooks/list":
                    self.sent.append(message)
                    trusted = "threadId" in message["params"]
                    hook = {"source": "project", "sourcePath": str(ws / ".codex/hooks.json"), "handlerType": "command",
                            "command": setup["command"], "eventName": "sessionStart", "matcher": "^compact$",
                            "timeoutSec": 10, "additionalContextLimit": 131072, "isManaged": False,
                            "displayOrder": 0, "async": False, "environmentId": None, "pluginId": None,
                            "statusMessage": None,
                            "key": "synthetic-key", "currentHash": "synthetic-hash", "enabled": True,
                            "trustStatus": "trusted" if trusted else "untrusted"}
                    hooks = [hook]
                    if fault == "missing":
                        hooks = []
                    elif fault == "extra":
                        hooks.append(dict(hook))
                    elif fault in ("command", "source", "sourcePath", "matcher", "currentHash", "key"):
                        hook[fault] = "changed" if trusted or fault not in ("currentHash", "key") else hook[fault]
                    elif fault == "untrusted" and trusted:
                        hook["trustStatus"] = "untrusted"
                    elif fault == "malformed":
                        hook.pop("currentHash")
                    elif fault == "tamper" and trusted:
                        (ws / ".agents/codex/adapter.py").write_text("changed before model")
                    elif fault == "event":
                        hook["eventName"] = "SessionStart"
                    elif fault == "display-order":
                        hook["displayOrder"] = False
                    elif fault == "missing-display-order":
                        hook.pop("displayOrder")
                    elif fault == "timeout-type":
                        hook["timeoutSec"] = 10.0
                    elif fault == "async-type":
                        hook["async"] = 0
                    elif fault == "plugin":
                        hook["pluginId"] = "unselected"
                    elif fault == "extra-agents" and trusted:
                        path = ws / ".agents/skills/unselected/SKILL.md"
                        path.parent.mkdir(parents=True)
                        path.write_text("undeclared instructions")
                    elif fault == "extra-claude" and trusted:
                        path = ws / ".claude/skills/unselected/SKILL.md"
                        path.parent.mkdir(parents=True)
                        path.write_text("undeclared instructions")
                    elif fault in ("prompt-link", "config-link", "prompt-hardlink") and trusted:
                        path = trial / ("client-home/config.toml" if fault == "config-link" else "prompt.txt")
                        target = trial / "same-bytes"
                        path.rename(target)
                        if fault == "prompt-hardlink":
                            os.link(target, path)
                        else:
                            path.symlink_to(target)
                    elif fault == "home-link" and trusted:
                        path = trial / "client-home"
                        target = trial / "same-home"
                        path.rename(target)
                        path.symlink_to(target, target_is_directory=True)
                    elif fault == "trial-link" and trusted:
                        target = trial.with_name("same-trial")
                        trial.rename(target)
                        trial.symlink_to(target, target_is_directory=True)
                    group = {"cwd": str(ws), "errors": [], "warnings": [], "hooks": hooks}
                    if fault == "discovery-errors":
                        group["errors"] = [{"path": str(ws / ".codex/hooks.json"), "message": "synthetic discovery error"}]
                    elif fault == "wrong-cwd":
                        group["cwd"] = str(ws.parent)
                    elif fault == "thread-cwd" and trusted:
                        group["cwd"] = str(ws.parent)
                    elif fault in ("no-cwd", "no-errors", "no-warnings"):
                        group.pop(fault[3:])
                    elif fault == "warnings-type":
                        group["warnings"] = [False]
                    elif fault == "errors-type":
                        group["errors"] = None
                    if fault == "native-error":
                        self.out.append({"id": message["id"], "error": {"message": "synthetic native error"}})
                    else:
                        self.out.append({"id": message["id"], "result": {"data": [group]}})
                elif method == "config/read":
                    self.sent.append(message)
                    effective = native_config(base_config)
                    if fault == "config-permissions":
                        effective["permissions"]["trial"]["filesystem"][str(ws.parent)] = "write"
                    elif fault == "config-inheritance":
                        effective["permissions"]["trial"]["extends"] = ":full-access"
                    elif fault == "config-missing":
                        effective.pop("permissions")
                    elif fault in ("model", "model_reasoning_effort", "approval_policy", "default_permissions"):
                        effective[fault] = "changed"
                    elif fault == "missing-denial":
                        filesystem = effective["permissions"]["trial"]["filesystem"]
                        filesystem.pop(next(key for key, value in filesystem.items() if value == "deny"))
                    elif fault == "unknown-null":
                        effective["permissions"]["trial"]["unselected_setting"] = None
                    elif fault == "unknown-setting":
                        effective["permissions"]["trial"]["unselected_setting"] = True
                    elif fault == "network-permission":
                        effective["permissions"]["trial"]["network"]["enabled"] = True
                    elif fault == "network-type":
                        effective["permissions"]["trial"]["network"]["enabled"] = 0
                    elif fault == "network-metadata":
                        effective["permissions"]["trial"]["network"]["allow_upstream_proxy"] = True
                    elif fault == "filesystem-metadata":
                        effective["permissions"]["trial"]["filesystem"]["glob_scan_max_depth"] = 1
                    elif fault == "workspace-metadata":
                        effective["permissions"]["trial"]["workspace_roots"] = [str(ws.parent)]
                    elif fault == "extra-profile":
                        effective["permissions"]["unselected"] = effective["permissions"]["trial"]
                    self.out.append({"id": message["id"], "result": {"config": effective, "origins": {}, "layers": []}})
                elif method == "thread/start":
                    self.sent.append(message)
                    result = {"thread": {"id": THREAD}, "model": meta["requested_executor_model"], "cwd": str(ws),
                              "approvalPolicy": "never", "activePermissionProfile": {"id": "trial", "extends": None},
                              "sandbox": {"type": "workspaceWrite", "networkAccess": False, "writableRoots": [str(ws)]}}
                    if fault == "permission":
                        result["activePermissionProfile"]["id"] = ":full-access"
                    elif fault == "inheritance":
                        result["activePermissionProfile"]["extends"] = ":full-access"
                    elif fault == "full-access":
                        result["sandbox"] = {"type": "dangerFullAccess"}
                    elif fault == "network":
                        result["sandbox"]["networkAccess"] = True
                    elif fault == "writable-roots":
                        result["sandbox"]["writableRoots"] = [str(ws.parent)]
                    elif fault == "missing-sandbox":
                        result.pop("sandbox")
                    elif fault == "missing-network":
                        result["sandbox"].pop("networkAccess")
                    elif fault == "missing-roots":
                        result["sandbox"].pop("writableRoots")
                    self.out.append({"id": message["id"], "result": result})
                else:
                    super().send(message)
                    if method == "turn/start" and experiment_sequence is None:
                        stop.set()

        peer = Peer()
        try:
            record = live.run_trial(trial, authorization=auth, transport_factory=lambda **kw: peer,
                                    stop_event=stop, shutdown_grace_s=1, fsync=False, poll_s=0.01,
                                    experiment_sequence=experiment_sequence)
        except EvalKitError as exc:
            record = exc.run_record
        return record, peer, trial

    def test_experimental_callback_reuses_trusted_recorded_session_and_cleanup(self):
        invoked = []

        def sequence(session, prepared, record):
            self.assertEqual(session.thread_id, THREAD)
            self.assertEqual(prepared["scenario"], "codex-semantic-fault")
            self.assertIn("recovery_trust", record)
            self.assertTrue(session._keep_inbox)
            self.assertEqual(len(session.turn_starts), 1)
            invoked.append(session)
            return {"synthetic_test_only": True}

        record, peer, trial = self.run_startup("sequence", experiment_sequence=sequence)
        self.assertEqual(len(invoked), 1)
        self.assertEqual(record["status"], "experiment_completed")
        self.assertEqual(record["experiment"], {"synthetic_test_only": True})
        self.assertEqual(record["shutdown_issues"], [])
        self.assertTrue(peer.closed)
        params = next(m["params"] for m in peer.sent if m.get("method") == "thread/start")
        self.assertIs(params["experimentalRawEvents"], True)
        self.assertEqual([m.get("method") for m in peer.sent].count("turn/start"), 1)

    def test_native_trust_sequence_before_model_and_unchanged_permissions(self):
        record, peer, trial = self.run_startup("startup")
        methods = [m.get("method") for m in peer.sent if "id" in m]
        self.assertEqual(methods[:6], ["initialize", "config/read", "hooks/list", "thread/start", "hooks/list", "turn/start"])
        params = next(m["params"] for m in peer.sent if m.get("method") == "thread/start")
        self.assertEqual(params["config"], {"hooks.state": {"synthetic-key": {"enabled": True, "trusted_hash": "synthetic-hash"}}})
        self.assertEqual(record["status"], "stopped_by_signal")
        self.assertTrue(read_json(trial / "recovery-trust.json")["protected_bytes_verified"])
        self.assertEqual(record["shutdown_issues"], [])
        self.assertTrue(peer.closed)

    def test_native_trust_refusals_never_start_model_and_cleanup(self):
        for index, fault in enumerate(("missing", "extra", "command", "source", "sourcePath", "matcher",
                                      "currentHash", "key", "untrusted", "malformed", "tamper", "native-error", "permission",
                                      "event", "display-order", "missing-display-order", "timeout-type", "async-type", "plugin",
                                      "discovery-errors", "wrong-cwd", "thread-cwd", "no-cwd", "no-errors", "no-warnings",
                                      "warnings-type", "errors-type", "extra-agents", "extra-claude", "prompt-link", "config-link",
                                      "home-link", "trial-link", "prompt-hardlink", "inheritance", "full-access", "network",
                                      "writable-roots", "missing-sandbox", "config-permissions", "config-inheritance", "config-missing",
                                      "model", "model_reasoning_effort", "approval_policy", "default_permissions", "missing-denial",
                                      "unknown-null", "unknown-setting", "network-permission", "network-type", "network-metadata",
                                      "filesystem-metadata", "workspace-metadata", "extra-profile", "missing-network", "missing-roots")):
            with self.subTest(fault=fault):
                record, peer, trial = self.run_startup(f"refusal{index}", fault)
                self.assertEqual(record["status"], "collector_error")
                self.assertFalse(any(m.get("method") == "turn/start" for m in peer.sent))
                self.assertTrue(peer.closed)
                self.assertEqual(record["shutdown_issues"], [])
                self.assertFalse((trial / "client-home/auth.json").exists())


if __name__ == "__main__":
    unittest.main()
