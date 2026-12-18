"""Model-free tests of Task-local independent CLI selection and private setup."""

import json
from pathlib import Path
import tempfile
import tomllib
import unittest
from unittest.mock import patch

import reviewer_cli as cli


class ReviewerCliTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=cli.TASK / "private-evidence/execution-workspaces/B04")
        self.root = Path(self.temp.name)
        self.home = self.root / "source-home"
        self.home.mkdir()
        (self.home / "config.toml").write_text('model_provider="synthetic"\nmodel_catalog_json="catalog.json"\n'
            '[model_providers.synthetic]\nname="Synthetic"\nbase_url="http://127.0.0.1:1/v1"\n'
            'wire_api="responses"\nrequires_openai_auth=true\n[mcp_servers.unrelated]\ncommand="DO_NOT_IMPORT"\n')
        (self.home / "catalog.json").write_text(json.dumps({"models": [{"slug": cli.MODEL,
            "supported_reasoning_levels": [{"effort": cli.EFFORT}]}]}))

    def tearDown(self):
        self.temp.cleanup()

    def test_fresh_and_resume_both_explicitly_select_sol_max(self):
        identity = "00000000-0000-4000-8000-000000000001"
        for session in (None, identity):
            args = cli.command("codex", original=self.root / "original.md", final=self.root / "final.txt", session_id=session)
            self.assertIn(cli.MODEL, args)
            self.assertIn('model_reasoning_effort="max"', args)
            self.assertIn('default_permissions="reviewer"', args)
            self.assertNotIn("--ephemeral", args)
            self.assertNotIn("--last", args)
            self.assertNotIn("fork", args)
            self.assertNotIn("--dangerously-bypass-approvals-and-sandbox", args)
            if session:
                self.assertLess(args.index("-C"), args.index("resume"))
                self.assertEqual(args[args.index("resume") + 1], identity)

    def test_ambiguous_resume_selectors_are_rejected(self):
        for value in ("last", "reviewer", "--last", "", "00000000000040008000000000000001"):
            with self.assertRaises(cli.EvalKitError):
                cli.exact_uuid(value)

    def test_config_import_is_narrow_and_credentials_session_storage_denied(self):
        native, ordinary, private, original = (self.root / p for p in ("native", "ordinary", "private", "original.md"))
        text, catalog = cli.client_config(source_home=self.home, native_home=native,
                                         ordinary=ordinary, private=private, original=original)
        configured = tomllib.loads(text)
        self.assertEqual(catalog, self.home / "catalog.json")
        self.assertNotIn("mcp_servers", configured)
        self.assertNotIn("DO_NOT_IMPORT", text)
        fs = configured["permissions"]["reviewer"]["filesystem"]
        self.assertEqual(fs[str(cli.REPO)], "read")
        self.assertEqual(fs[str(native)], "none")
        self.assertEqual(fs[str(self.home)], "none")
        self.assertEqual(fs[str(ordinary)], "write")
        self.assertEqual(fs[str(original)], "write")
        self.assertIs(configured["permissions"]["reviewer"]["network"]["enabled"], False)
        self.assertIs(configured["features"]["hooks"], False)
        self.assertIs(configured["features"]["memories"], False)
        self.assertEqual(configured["shell_environment_policy"]["inherit"], "none")

    def test_unsupported_profile_stops_before_home_creation(self):
        (self.home / "catalog.json").write_text('{"models": []}')
        with self.assertRaises(cli.EvalKitError):
            cli.client_config(source_home=self.home, native_home=self.root / "native", ordinary=self.root / "ordinary",
                              private=self.root / "private", original=self.root / "original.md")
        self.assertFalse((self.root / "native").exists())

    def test_linked_or_unallocated_private_storage_is_rejected(self):
        for name in ("batch-B03-reviewer-02", "batch-B04-reviewer-../", "batch-B04-reviewer-98765"):
            with self.assertRaises(cli.EvalKitError):
                cli.private_workspace(name)


if __name__ == "__main__":
    unittest.main()
