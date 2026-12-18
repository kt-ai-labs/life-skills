"""Private-project CLI usage with disposable synthetic sources and replay evidence; no inference."""
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from evalkit import snapshot
from tests.synth import git, make_skill_repo
from tests.test_trace import build_trial

CLI = Path(__file__).resolve().parents[1] / "aeval.py"


class ExternalDataTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.repo = make_skill_repo(self.root)
        self.private = self.root / "private-data"
        self.private.mkdir()
        git(self.private, "init", "-q")
        (self.private / ".gitignore").write_text("runs/\n*.local.json\n")

    def cli(self, *args):
        r = subprocess.run([sys.executable, "-B", str(CLI), *map(str, args)], cwd=self.private,
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        return r.stdout if args[0] == "replay" else json.loads(r.stdout)

    def test_external_prepare_all_source_kinds_and_freeze(self):
        skill = self.repo / snapshot.DEFAULT_SKILL_PATH
        (skill / "SKILL.md").write_text("# Skill\nuncommitted external candidate\n")
        frozen = self.root / "source-copy"
        shutil.copytree(skill, frozen)
        shutil.copytree(skill, self.private / "runs/source-copy")
        before = git(self.repo, "status", "--porcelain")
        raw = {"schema": "ae-eval-experiment/1",
               "experiment": {"name": "external", "scenario": "light-tool-library", "output_root": "runs",
                              "allow_output_inside_git_worktree": True},
               "runtime": {"harness": "codex"},
               "profiles": {"executor": {"model": "fictional-x", "effort": "high"},
                            "reviewer": {"model": "fictional-y", "effort": "high"}},
               "conditions": {"committed": {"snapshot": {"type": "git", "repo": "../repo", "ref": "main"}},
                              "dirty": {"snapshot": {"type": "worktree", "repo": "../repo"}},
                              "preserved": {"snapshot": {"type": "directory", "path": "runs/source-copy"}}}}
        config = self.private / "external.local.json"
        config.write_text(json.dumps(raw))
        self.assertTrue(self.cli("preflight", config.name)["ok"])
        rejected = subprocess.run([sys.executable, "-B", str(CLI), "prepare", config.name], cwd=self.private,
                                  capture_output=True, text=True)
        self.assertEqual(rejected.returncode, 2)
        self.assertIn("Git-ignored capture candidates", rejected.stderr)
        self.assertFalse((self.private / "runs/external").exists())
        raw["conditions"]["preserved"]["snapshot"]["path"] = "../source-copy"
        config.write_text(json.dumps(raw))
        self.cli("prepare", config.name)
        self.assertTrue(self.cli("verify-prepared", "runs/external")["ok"])
        records = {name: json.loads((self.private / f"runs/external/trials/{name}/prepared.json").read_text())["snapshot"]
                   for name in raw["conditions"]}
        self.assertFalse(records["committed"]["source"]["dirty"])
        self.assertTrue(records["dirty"]["source"]["dirty"])
        self.assertNotEqual(records["committed"]["fingerprint"], records["dirty"]["fingerprint"])
        self.assertEqual(records["dirty"]["fingerprint"], records["preserved"]["fingerprint"])
        self.cli("snapshot", "freeze", "--repo", "../repo", "--store", "runs/frozen")
        self.assertEqual(before, git(self.repo, "status", "--porcelain"))
        self.assertFalse((self.repo / "runs").exists())
        visible = git(self.private, "ls-files", "--others", "--exclude-standard")
        self.assertEqual(visible.strip(), ".gitignore")

    def test_external_historical_replay_relative_paths_and_read_only_inputs(self):
        trial = build_trial(self.private / "runs/preserved")
        pub = self.private / "results/metrics.json"
        pub.parent.mkdir()
        pub.write_text(json.dumps({"conditions": {"Baseline": {
            "complete_response_usage": {"input_tokens": 300, "cached_input_tokens": 180, "cache_write_input_tokens": 0,
                                        "output_tokens": 30, "reasoning_output_tokens": 12, "total_tokens": 330,
                                        "nominal_uncached_input": 120},
            "parent_turns": 1, "parent_model_responses": 3, "parent_outer_calls": 2, "parent_compactions": 0,
            "parent_active_seconds": 1.0, "parent_wall_seconds": 39.0, "native_blocking_wait_calls": 1,
            "native_blocking_wait_seconds": 10.0, "reviewer_invocations": 1, "reviewer_contexts": 1,
            "client_turn_start_requests": 1}}, "contexts": []}))
        config = self.private / "replay.local.json"
        config.write_text(json.dumps({"public_metrics": "results/metrics.json",
                                      "trials": {"Baseline": {"path": "runs/preserved"}}}))
        def hashes():
            return {str(p.relative_to(self.private)): hashlib.sha256(p.read_bytes()).hexdigest()
                    for root in (trial, pub.parent) for p in root.rglob("*") if p.is_file()}
        before = hashes()
        self.cli("replay", config.name, "--out", "runs/replayed")
        report = json.loads((self.private / "runs/replayed/replay.json").read_text())
        self.assertTrue(report["passed"], report["discrepancies"])
        self.assertEqual(before, hashes())
        self.assertFalse((self.repo / "runs").exists())
