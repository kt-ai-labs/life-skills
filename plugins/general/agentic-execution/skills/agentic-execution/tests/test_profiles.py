"""Fixed profile structure and selection, not actual human/native fidelity."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
from common import documents, profiles, storage

DEFAULTS = "Confirmed by human.\n\n" + "\n".join(
    f"- **{role}:** Description.\n  - Codex: Sol Max\n  - Claude Code: Opus High\n"
    for role in dict.fromkeys(profiles.GATES.values()))


class ProfileTests(unittest.TestCase):
    def test_all_six_defaults_and_independent_harnesses(self):
        config = profiles.parse(DEFAULTS)
        for gate, role in profiles.GATES.items():
            result = profiles.resolve(config, gate, "Codex")
            self.assertEqual((result["model"], result["effort"], result["role"], result["source"]),
                             ("Sol", "max", role, "default"))
            self.assertEqual(result["confirmation"], "not_evaluated")
            self.assertEqual(profiles.resolve(config, gate, "Claude Code")["model"], "Opus")

    def test_complete_override_is_gate_and_harness_specific(self):
        config = profiles.parse(DEFAULTS + "\n### Gate Overrides\n\n- **Execution Batch Planning:**\n  - Codex: gpt-6.1-sol High\n")
        self.assertEqual(profiles.resolve(config, "Execution Batch Planning", "Codex")["model"], "gpt-6.1-sol")
        self.assertEqual(profiles.resolve(config, "Execution Batch Planning", "Codex")["source"], "override")
        self.assertEqual(profiles.resolve(config, "Execution Batch Acceptance", "Codex")["source"], "default")
        self.assertEqual(profiles.resolve(config, "Execution Batch Planning", "Claude Code")["source"], "default")

    def test_invalid_supplied_configuration_never_falls_through(self):
        invalid = [DEFAULTS.replace("Sol Max", "Sol", 1), DEFAULTS.replace("Sol Max", "Sol Guess", 1),
                   DEFAULTS.replace("Final Completeness", "Unknown", 1), DEFAULTS + "- **Batch:**\n  - Codex: Sol High\n",
                   DEFAULTS.replace("  - Claude Code: Opus High\n", "", 1),
                   DEFAULTS + "\n### Gate Overrides\n\n- **Unknown:**\n  - Codex: Sol High\n",
                   DEFAULTS + "\n### Gate Overrides\n\n- **Execution Batch Planning:**\n  - Codex: Sol\n",
                   DEFAULTS + "\n### Gate Overrides\n\n- **Execution Batch Planning:**\n  - Other: Sol High\n",
                   DEFAULTS + "\n### Gate Overrides\n\n- **Execution Batch Planning:**\n",
                   DEFAULTS.replace("  - Codex: Sol Max", "  - Codex: Sol Max\n  - Codex: Sol High", 1),
                   DEFAULTS + "\n### Other Overrides\n\n- **Batch:**\n  - Codex: Sol High\n"]
        for content in invalid:
            with self.subTest(content=content), self.assertRaises(storage.RecordError):
                profiles.parse(content)
        for gate, harness in (("Unknown", "Codex"), ("Discovery Batch", "Other")):
            with self.assertRaises(storage.RecordError):
                profiles.resolve(profiles.parse(DEFAULTS), gate, harness)

    def test_fenced_lookalikes_and_wrapped_model_names(self):
        content = DEFAULTS.replace("Codex: Sol Max", "Codex: GPT multiword\n    model Max")
        config = profiles.parse(content + "\n```markdown\n### Gate Overrides\n- **Unknown:**\n  - Other: Fake\n```\n")
        self.assertEqual(profiles.resolve(config, "Discovery Batch", "Codex")["model"], "GPT multiword model")

    def test_plan_cli_and_addressed_update_preserve_status_and_unrelated_bytes(self):
        with tempfile.TemporaryDirectory(prefix="profile-regression-") as directory:
            root = Path(directory)
            (root / "01-task").mkdir()
            documents.initialize(root, "brief", "fictional", "Fictional")
            documents.initialize(root, "plan", "fictional", "Fictional", checkpointing="git")
            region = documents.section(root, "plan", "read", ["Reviewer Profiles"])["record"]
            result = documents.section(root, "plan", "set", ["Reviewer Profiles"], DEFAULTS,
                                       expected_version=region["version"])
            self.assertEqual(result["status"], "updated")
            selected = subprocess.run([sys.executable, "-B", str(SCRIPTS / "plan/profiles.py"), str(root),
                                       "--gate", "Discovery Batch", "--harness", "Codex"], capture_output=True, check=True)
            self.assertEqual(json.loads(selected.stdout)["selection"]["effort"], "max")
            path = root / "01-task/task-plan.md"
            self.assertIn("**Status:** Draft", path.read_text())
            prettier = SCRIPTS.parents[5] / "node_modules/prettier/bin/prettier.cjs"
            for ending in ("lf", "crlf"):
                path.write_bytes(subprocess.run(["node", str(prettier), "--parser", "markdown", "--print-width", "35",
                                                "--prose-wrap", "always", "--end-of-line", ending],
                                               input=path.read_bytes(), capture_output=True, check=True).stdout)
                self.assertEqual(profiles.read(root, "Discovery Batch", "Codex")["selection"]["source"], "default")


if __name__ == "__main__":
    unittest.main()
