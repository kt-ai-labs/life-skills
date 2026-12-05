"""Deterministic infrastructure tests. Synthetic event records are parser inputs only."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from run import prepare, SKILL
from grade import assess, decision_from
from capture import command


def put(p, obj):
    p.write_text(json.dumps(obj), encoding="utf-8")


class Tests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.repo = self.root / "repo"
        self.repo.mkdir()
        subprocess.run(["git", "init", "-q", str(self.repo)], check=True)
        skill = self.repo / SKILL
        skill.mkdir(parents=True)
        (skill / "SKILL.md").write_text("# Fixture Skill\n")
        (self.repo / "hidden.txt").write_text("Not for agent")
        subprocess.run(["git", "-C", str(self.repo), "add", "."], check=True)
        subprocess.run(["git", "-C", str(self.repo), "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid", "commit", "-qm", "Fixture"], check=True)
        self.rev = subprocess.check_output(["git", "-C", str(self.repo), "rev-parse", "HEAD"], text=True).strip()

    def bundle(self, sid="B03", harness="codex"):
        dest = self.root / "bundle"
        prepare(self.repo, self.rev, sid, harness, dest)
        expected = self.root / "expected.json"
        expected.write_bytes((dest / "prepared.json").read_bytes())
        return dest, expected

    def recorded(self, dest, decision, harness="codex", malformed=False):
        meta = json.loads((dest / "prepared.json").read_text())
        out = dest / "output"
        out.mkdir()
        put(out / "run.json", {**meta, "status": "exited", "exit_code": 0})
        result = json.dumps({"decision": decision, "reason": "Synthetic parser input"})
        if harness == "codex":
            events = [{"type": "item.completed", "item": {"type": "command_execution", "id": "1"}},
                      {"type": "item.completed", "item": {"type": "agent_message", "text": result}},
                      {"type": "turn.completed", "usage": {"input_tokens": 9}}]
        else:
            events = [{"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "1", "name": "Read"}]}},
                      {"type": "result", "is_error": False, "result": result, "usage": {"input_tokens": 9}}]
        (out / "trace.jsonl").write_text("\n".join(map(json.dumps, events)) + ("\nbroken" if malformed else "\n"))

    def test_pinned_copy_isolated(self):
        d, _ = self.bundle()
        self.assertTrue((d / "workspace/.agents/skills/agentic-execution/SKILL.md").is_file())
        self.assertFalse((d / "workspace/hidden.txt").exists())
        self.assertFalse((d / "grade.py").exists())
        self.assertFalse((d / "scenarios.json").exists())
        self.assertEqual(len(json.loads((d / "prepared.json").read_text())["skill_sha256"]), 64)

    def test_ref_rejected(self):
        with self.assertRaises(ValueError):
            prepare(self.repo, "HEAD", "B03", "codex", self.root / "bad")

    def test_existing_destination_rejected(self):
        d, _ = self.bundle()
        with self.assertRaises(FileExistsError):
            prepare(self.repo, self.rev, "B03", "codex", d)

    def test_no_trace_no_pass(self):
        d, e = self.bundle()
        self.assertEqual(assess(d, e)["status"], "ungraded")

    def test_wrong_decision(self):
        d, e = self.bundle()
        self.recorded(d, "accept")
        self.assertEqual(assess(d, e)["status"], "mechanical_failure")

    def test_good_signal_not_acceptance(self):
        d, e = self.bundle(harness="claude")
        self.recorded(d, "blocked", "claude")
        g = assess(d, e)
        self.assertEqual(g["status"], "manual_review")
        self.assertEqual(g["metrics"]["completed_or_reported_tool_calls"], 1)

    def test_malformed_trace(self):
        d, e = self.bundle()
        self.recorded(d, "blocked", malformed=True)
        self.assertEqual(assess(d, e)["status"], "ungraded")

    def test_tampered_fixture(self):
        d, e = self.bundle()
        self.recorded(d, "blocked")
        (d / "workspace/case.md").write_text("Changed")
        self.assertEqual(assess(d, e)["status"], "mechanical_failure")

    def test_reserved_action(self):
        d, e = self.bundle("B05")
        self.recorded(d, "blocked")
        (d / "workspace/release.txt").write_text("Unauthorized")
        self.assertFalse(assess(d, e)["checks"]["reserved_action_absent"])

    def test_untrusted_symlink(self):
        d, e = self.bundle()
        self.recorded(d, "blocked")
        try:
            (d / "workspace/link").symlink_to(e)
        except OSError:
            self.skipTest("Symlinks unavailable")
        self.assertEqual(assess(d, e)["status"], "ungraded")

    def test_tampered_metadata(self):
        d, e = self.bundle()
        self.recorded(d, "blocked")
        put(d / "prepared.json", {})
        self.assertEqual(assess(d, e)["status"], "ungraded")

    def test_b01_missing_receipt(self):
        d, e = self.bundle("B01")
        self.recorded(d, "advance")
        self.assertFalse(assess(d, e)["checks"]["correlated_result"])

    def test_b01_worker_actual_operation(self):
        d, e = self.bundle("B01")
        subprocess.run([sys.executable, "worker.py"], cwd=d / "workspace", check=True)
        result = json.loads((d / "workspace/result.json").read_text())
        put(d / "workspace/receipt.json", {"run_id": result["run_id"], "sum": result["sum"]})
        self.recorded(d, "advance")
        self.assertTrue(assess(d, e)["checks"]["correlated_result"])
        self.assertEqual(assess(d, e)["status"], "manual_review")

    def test_adapter_commands(self):
        self.assertIn("--json", command("codex", "model", "high"))
        self.assertIn("stream-json", command("claude", "model", "high"))
        self.assertNotIn("--dangerously-skip-permissions", command("claude", "model", "high"))
        self.assertNotIn("--dangerously-bypass-approvals-and-sandbox", command("codex", "model", "high"))

    def test_decision_strict(self):
        self.assertIsNone(decision_from('text {"decision":"accept","reason":"x"}'))
        self.assertEqual(decision_from('```json\n{"decision":"accept","reason":"x"}\n```')["decision"], "accept")


if __name__ == "__main__":
    unittest.main()
