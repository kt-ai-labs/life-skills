"""Check the real pair against the collector's actual attestation contract."""

import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

REPO = Path(__file__).resolve().parents[7]
sys.path.insert(0, str(REPO / "plugins/general/agentic-execution/evals"))

from tests import test_semantic_transitions as fixture


c = fixture.c


class CollectorContractTests(unittest.TestCase):
    def test_pair_accepts_the_real_normalized_attestation_shape(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            context = fixture.TransitionTests()
            context.root = root
            configured = {
                "experiment": {"scenario": "codex-semantic-fault", "name": "pair", "output_root": str(root)},
                "strategy": {"order": ["Disabled", "Enabled"]},
                "runtime": {"client": "synthetic"},
                "conditions": {},
            }
            manifest = {"order": ["Disabled", "Enabled"], "conditions": {}}
            prepared, authorizations, called = {}, {}, []
            controller = root / "pair/controller"
            controller.mkdir(parents=True)
            for name in manifest["order"]:
                trial, prepared[name] = context.fixture(name)
                manifest["conditions"][name] = {"trial": "trials/" + name}
                configured["conditions"][name] = {
                    "snapshot": {"type": "git"}, "recovery_adapter": {"type": "git"},
                    "executor": {"model": "gpt-6.1-sol", "effort": "high"},
                    "reviewer": {}, "client": "synthetic",
                }
                attestation = controller / (name + ".isolation.json")
                attestation.write_text(json.dumps({
                    "schema": c.live.ATTESTATION_SCHEMA, "condition": name, "result": "enforced",
                    "client_config_sha256": "a" * 64, "client_sha256": "b" * 64,
                    "client_version": "synthetic", "checks": dict.fromkeys(c.live.ATTESTATION_CHECKS, True),
                }))
                authorizations[name] = {
                    "authorized_by": "independent-synthetic-review",
                    "isolation_attestation": str(attestation),
                }
            authority = root / "authority.json"
            authority.write_text(json.dumps(authorizations))

            def collector(trial, *, authorization, experiment_sequence, **kwargs):
                name = trial.name
                called.append(name)
                session = fixture.Session(trial, enabled=name == "Enabled")
                experiment_sequence.clock = session.clock
                experiment_sequence.started, experiment_sequence.deadline = 0, c.ARM_SECONDS
                current = copy.deepcopy(prepared[name])
                current["recovery_adapter"]["active"] = name == "Enabled"
                result = experiment_sequence(session, current, {})
                normalized = c.live._check_attestation(
                    root / "pair", name, authorization["isolation_attestation"], "a" * 64)
                return {
                    "status": "experiment_completed", "shutdown_issues": [], "experiment": result,
                    "isolation_attestation": normalized,
                    "shutdown": {"capture_drain_complete": True,
                                 "termination": {"exit_code": 0, "children_exit_verified": True}},
                }

            with patch.object(c.sys, "argv", ["controller", "--config", "synthetic", "--authorization", str(authority)]), \
                 patch.object(c.config, "load", return_value=configured), \
                 patch.object(c.prepare, "prepare_experiment", return_value=manifest), \
                 patch.object(c.live, "run_trial", side_effect=collector), \
                 patch.object(c.native_trace, "reduce", side_effect=lambda path, **kwargs: (path.parent, {})), \
                 patch.object(c.native_trace, "first_request", return_value={
                     "assistant_fault_in_first_request": True, "fault_precedes_continuation": True,
                     "hook_before_next_model_request": True}), \
                 patch.object(c, "expected_hook_context", return_value="complete synthetic context"):
                c.main()
            self.assertEqual(called, ["Disabled", "Enabled"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
