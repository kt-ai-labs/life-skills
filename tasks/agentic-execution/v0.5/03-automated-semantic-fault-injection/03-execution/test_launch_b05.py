"""Model-free preparation-boundary controls; no native client or model is used."""

import importlib.util
import copy
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest import mock

spec = importlib.util.spec_from_file_location("launch_b05", Path(__file__).with_name("launch_b05.py"))
launcher = importlib.util.module_from_spec(spec)
spec.loader.exec_module(launcher)


class BoundaryTests(unittest.TestCase):
    def harness(self, *, failure=None, duplicate=False, stopped=False):
        order = []
        manifest = {"order": ["Disabled", "Enabled"]}
        stop = object()

        def check():
            order.append("check")
            if stopped:
                raise ValueError("synthetic caller stop")

        def prepare(configured, **kwargs):
            order.append("real-preparation-boundary")
            return manifest

        preparation = SimpleNamespace(prepare_experiment=prepare)

        def main(*, stop_event):
            self.assertIs(stop_event, stop)
            result = preparation.prepare_experiment({}, check_forward=check)
            self.assertIs(result, manifest)
            if duplicate:
                preparation.prepare_experiment({}, check_forward=check)
            order.append("canonical-live-loop")

        controller = SimpleNamespace(prepare=preparation, main=main)

        def attest(configured, received, check_forward):
            self.assertIs(received, manifest)
            for name in manifest["order"]:
                order.append("attest-" + name)
                if failure == name:
                    raise ValueError("synthetic canary failure")

        return controller, attest, prepare, stop, order

    def test_both_checks_precede_unchanged_manifest_and_live(self):
        controller, attest, original, stop, order = self.harness()
        launcher.with_attestation(controller, attest, stop=stop, ready=lambda: order.append("ready"))
        self.assertEqual(order.count("real-preparation-boundary"), 1)
        self.assertLess(order.index("attest-Enabled"), order.index("ready"))
        self.assertLess(order.index("ready"), order.index("canonical-live-loop"))
        self.assertIs(controller.prepare.prepare_experiment, original)

    def test_each_failed_attestation_refuses_live_and_restores_owner(self):
        for name in ("Disabled", "Enabled"):
            with self.subTest(name=name):
                controller, attest, original, stop, order = self.harness(failure=name)
                with self.assertRaisesRegex(ValueError, "synthetic canary failure"):
                    launcher.with_attestation(controller, attest, stop=stop)
                self.assertNotIn("canonical-live-loop", order)
                self.assertEqual(order.count("real-preparation-boundary"), 1)
                self.assertIs(controller.prepare.prepare_experiment, original)

    def test_caller_stop_refuses_canaries_and_live(self):
        controller, attest, original, stop, order = self.harness(stopped=True)
        with self.assertRaisesRegex(ValueError, "caller stop"):
            launcher.with_attestation(controller, attest, stop=stop)
        self.assertNotIn("attest-Disabled", order)
        self.assertNotIn("canonical-live-loop", order)
        self.assertIs(controller.prepare.prepare_experiment, original)

    def test_second_preparation_is_refused(self):
        controller, attest, original, stop, order = self.harness(duplicate=True)
        with self.assertRaisesRegex(ValueError, "Only one real preparation"):
            launcher.with_attestation(controller, attest, stop=stop)
        self.assertEqual(order.count("real-preparation-boundary"), 1)
        self.assertNotIn("canonical-live-loop", order)
        self.assertIs(controller.prepare.prepare_experiment, original)

    def test_ready_record_failure_refuses_live(self):
        controller, attest, original, stop, order = self.harness()

        def fail():
            raise OSError("synthetic persistence failure")

        with self.assertRaisesRegex(OSError, "persistence failure"):
            launcher.with_attestation(controller, attest, stop=stop, ready=fail)
        self.assertNotIn("canonical-live-loop", order)
        self.assertIs(controller.prepare.prepare_experiment, original)

    def test_changed_manifest_refuses_live(self):
        controller, attest, original, stop, order = self.harness()

        def mutate(configured, manifest, check):
            manifest["order"].reverse()

        with self.assertRaisesRegex(ValueError, "changed the real prepared manifest"):
            launcher.with_attestation(controller, mutate, stop=stop)
        self.assertNotIn("canonical-live-loop", order)
        self.assertIs(controller.prepare.prepare_experiment, original)


class CanaryReceiptTests(unittest.TestCase):
    def record(self):
        return {"command": {"exitCode": 0}, "observed_checks": {"permission": True, "network_denied": True, "project_root": True},
                "client_config_sha256": "synthetic-hash", "cleanup_errors": [], "model_turns": 0,
                "post_shutdown_client_config_sha256": "synthetic-hash",
                "shutdown": {"capture_drain_complete": True, "termination": {"exit_code": 0, "children_exit_verified": True},
                    "capture_workers": [{"kind": kind, "direct_exit": 0, "children_exit_verified": True}
                                        for kind in ("request", "event")]}}

    def test_actual_capture_schema_uses_direct_exit(self):
        self.assertTrue(launcher.canary_valid(self.record(), {"permission"}, "synthetic-hash"))

    def test_missing_or_uncertain_direct_exit_refuses(self):
        for value in (None, False, "0"):
            with self.subTest(value=value):
                record = self.record()
                record["shutdown"]["capture_workers"][0]["direct_exit"] = value
                self.assertFalse(launcher.canary_valid(record, {"permission"}, "synthetic-hash"))
        record = self.record()
        del record["shutdown"]["capture_workers"][0]["direct_exit"]
        record["shutdown"]["capture_workers"][0]["exit_code"] = 0
        self.assertFalse(launcher.canary_valid(record, {"permission"}, "synthetic-hash"))

    def test_each_known_failed_worker_exit_refuses(self):
        for index, kind in enumerate(("request", "event")):
            for code in (1, 120, -15):
                with self.subTest(kind=kind, direct_exit=code):
                    record = self.record()
                    record["shutdown"]["capture_workers"][index]["direct_exit"] = code
                    self.assertFalse(launcher.canary_valid(record, {"permission"}, "synthetic-hash"))

    def test_initial_and_post_shutdown_identity_required_before_promotion(self):
        for field in ("client_config_sha256", "post_shutdown_client_config_sha256"):
            for value in (None, "changed"):
                with self.subTest(field=field, value=value):
                    record = self.record()
                    record[field] = value
                    controller, _, original, stop, order = BoundaryTests().harness()

                    def attest(configured, manifest, check):
                        if not launcher.canary_valid(record, {"permission"}, "synthetic-hash"):
                            raise ValueError("synthetic config identity refusal")
                        order.append("enforced-attestation")

                    with self.assertRaisesRegex(ValueError, "config identity refusal"):
                        launcher.with_attestation(controller, attest, stop=stop,
                            ready=lambda: order.append("ready"))
                    for action in ("enforced-attestation", "ready", "canonical-live-loop"):
                        self.assertNotIn(action, order)
                    self.assertIs(controller.prepare.prepare_experiment, original)

    def test_failed_or_unknown_worker_exit_cannot_promote_or_reach_live(self):
        for index, kind in enumerate(("request", "event")):
            for code in (0, 1, 120, -15, None, False, "0"):
                with self.subTest(kind=kind, direct_exit=code):
                    record = self.record()
                    record["shutdown"]["capture_workers"][index]["direct_exit"] = code
                    controller, _, original, stop, order = BoundaryTests().harness()

                    def attest(configured, manifest, check):
                        if not launcher.canary_valid(record, {"permission"}, "synthetic-hash"):
                            raise ValueError("synthetic canary refusal")
                        order.append("enforced-attestation")

                    run = lambda: launcher.with_attestation(controller, attest, stop=stop,
                        ready=lambda: order.append("ready"))
                    if type(code) is int and code == 0:
                        run()
                        self.assertIn("canonical-live-loop", order)
                    else:
                        with self.assertRaisesRegex(ValueError, "canary refusal"):
                            run()
                        for action in ("enforced-attestation", "ready", "canonical-live-loop"):
                            self.assertNotIn(action, order)
                    self.assertIs(controller.prepare.prepare_experiment, original)

    def test_required_permission_config_capture_and_exit_failures_refuse(self):
        mutations = [lambda r: r["observed_checks"].pop("permission"),
                     lambda r: r["observed_checks"].update(permission=False),
                     lambda r: r.update(client_config_sha256="changed"),
                     lambda r: r["shutdown"].update(capture_drain_complete=False),
                     lambda r: r["shutdown"]["termination"].update(children_exit_verified=False),
                     lambda r: r["shutdown"]["capture_workers"].pop(),
                     lambda r: r["cleanup_errors"].append({"error": "synthetic"}),
                     lambda r: r.update(model_turns=1)]
        for mutate in mutations:
            record = copy.deepcopy(self.record())
            mutate(record)
            self.assertFalse(launcher.canary_valid(record, {"permission"}, "synthetic-hash"))


class StartRecordTests(unittest.TestCase):
    def test_current_authority_and_actual_attempt_destination(self):
        evidence = launcher.TASK / "private-evidence/execution-workspaces/B11/attempt01"
        controller = SimpleNamespace(write_json=mock.Mock())
        with mock.patch.object(launcher.subprocess, "run", return_value=SimpleNamespace(
                returncode=0, stdout="synthetic receipt", stderr="")) as run:
            launcher.record_native_start(controller, evidence, batch="B11",
                authority="Task03 HD023 direct Execution", experiment="luna-replication")
        body = run.call_args.kwargs["input"]
        self.assertIn("HD023 direct Execution", body)
        self.assertIn("B11/attempt01/e14-ready.json", body)
        self.assertIn("luna-replication/controller/*-canary/", body)
        self.assertNotIn("Planning r06", body)
        self.assertNotIn("pair01", body)
        self.assertNotIn("pair02", body)
        self.assertNotIn("pair03", body)
        controller.write_json.assert_called_once_with(evidence / "native-start-receipt.json",
            {"exit": 0, "stdout": "synthetic receipt", "stderr": ""}, exclusive=True, private=True)

    def test_failed_record_preserves_receipt_and_refuses(self):
        evidence = launcher.TASK / "private-evidence/execution-workspaces/B11/attempt01"
        controller = SimpleNamespace(write_json=mock.Mock())
        with mock.patch.object(launcher.subprocess, "run", return_value=SimpleNamespace(
                returncode=1, stdout="synthetic error", stderr="")):
            with self.assertRaisesRegex(ValueError, "Cannot preserve native start"):
                launcher.record_native_start(controller, evidence, batch="B11",
                    authority="Task03 HD023 direct Execution", experiment="luna-replication")
        self.assertEqual(controller.write_json.call_args.args[1]["exit"], 1)


class ConfigurationTests(unittest.TestCase):
    def configured(self):
        source = launcher.TASK / "private-evidence/execution-workspaces/B11/source"
        evidence = source.parent / "attempt01"
        candidate = "a" * 40
        component = {"type": "git", "repo": str(source), "ref": candidate}
        configured = {"experiment": {"name": "luna-replication", "output_root": str(evidence)},
            "conditions": {name: {"snapshot": copy.deepcopy(component),
                                  "recovery_adapter": copy.deepcopy(component)}
                           for name in ("Disabled", "Enabled")},
            "runtime": {"isolation": {"network": False,
                "protected_paths": [str(launcher.REPO / "plugins"), str(source)],
                "denied_paths": [str(launcher.REPO)]}}}
        return configured, source, evidence, candidate

    def test_exact_configured_pin_output_and_containment(self):
        configured, source, evidence, candidate = self.configured()
        controller = SimpleNamespace(matched=mock.Mock())
        launcher.validate_config(controller, configured, source, evidence, candidate)
        controller.matched.assert_called_once_with(configured)

    def test_each_wrong_component_identity_refuses(self):
        for name in ("Disabled", "Enabled"):
            for key in ("snapshot", "recovery_adapter"):
                for field in ("ref", "repo"):
                    with self.subTest(name=name, key=key, field=field):
                        configured, source, evidence, candidate = self.configured()
                        configured["conditions"][name][key][field] = "wrong"
                        with self.assertRaisesRegex(ValueError, "exact clean detached source"):
                            launcher.validate_config(SimpleNamespace(matched=mock.Mock()),
                                configured, source, evidence, candidate)

    def test_other_output_or_weakened_isolation_refuses(self):
        for mutation in (
                lambda c: c["experiment"].update(output_root="/private/tmp"),
                lambda c: c["runtime"]["isolation"].update(network=True),
                lambda c: c["runtime"]["isolation"].update(protected_paths=[]),
                lambda c: c["runtime"]["isolation"].update(denied_paths=[])):
            configured, source, evidence, candidate = self.configured()
            mutation(configured)
            with self.assertRaises(ValueError):
                launcher.validate_config(SimpleNamespace(matched=mock.Mock()),
                    configured, source, evidence, candidate)

    def test_matching_failure_cannot_be_bypassed(self):
        configured, source, evidence, candidate = self.configured()
        controller = SimpleNamespace(matched=mock.Mock(side_effect=ValueError("unmatched")))
        with self.assertRaisesRegex(ValueError, "unmatched"):
            launcher.validate_config(controller, configured, source, evidence, candidate)


if __name__ == "__main__":
    unittest.main()
