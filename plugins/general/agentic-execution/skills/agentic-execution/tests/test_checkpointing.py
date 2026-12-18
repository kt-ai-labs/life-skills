"""Synthetic preservation sequences, not an agent lifecycle or Git wrapper test."""

import json
import io
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
from common import documents, records, review, task_records, timing


class CheckpointingTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="synthetic-checkpoint-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name) / "repo"
        self.root.mkdir()
        self.task = self.root / "tasks" / "fictional"
        self.task.mkdir(parents=True)
        self.git_executable = shutil.which("git")
        self.environment = {**os.environ, "GIT_CONFIG_NOSYSTEM": "1",
                            "GIT_CONFIG_GLOBAL": os.devnull, "GIT_TERMINAL_PROMPT": "0"}
        self.template = Path(self.temporary.name) / "empty-template"
        self.template.mkdir()

    def git(self, *args, check=True):
        process = subprocess.run([self.git_executable, "-c", "user.name=Synthetic Test",
                                  "-c", "user.email=synthetic@example.invalid",
                                  "-c", f"core.hooksPath={self.template}", *args],
                                 cwd=self.root, env=self.environment, capture_output=True)
        if check:
            self.assertEqual(process.returncode, 0, process.stdout + process.stderr)
        return process

    def initialize(self, mode="git"):
        documents.initialize(self.task, "brief", "fictional", "Synthetic Task")
        documents.initialize(self.task, "plan", "fictional", "Synthetic Task", checkpointing=mode)
        records.initialize(self.task, "ledger", "- **Phase:** Execution\n- **Focus:** synthetic fixture\n- **Next:** synthetic check\n")
        (self.root / "src").mkdir()
        (self.root / "src/result.txt").write_text("Fictional verified output.\n")

    def repository(self):
        if not self.git_executable:
            self.skipTest("Git executable unavailable; actual Git sequence not verified")
        # Git creation belongs only to this disposable test fixture, not the Skill.
        self.git("init", f"--template={self.template}", "--quiet")
        self.initialize()
        (self.root / ".gitignore").write_text("ignored.tmp\n")
        (self.root / "unrelated.txt").write_text("Unrelated baseline.\n")
        self.git("add", "--", ".gitignore", "unrelated.txt", "src", "tasks/fictional")
        self.git("commit", "--quiet", "-m", "Synthetic baseline")

    def commit_scope(self, message):
        self.git("add", "--all", "--", "src", "tasks/fictional")
        self.git("commit", "--quiet", "--only", "-m", message, "--", "src", "tasks/fictional")
        return self.git("rev-parse", "HEAD").stdout.decode().strip()

    def scoped_status(self):
        return self.git("status", "--porcelain", "--untracked-files=all", "--", "src", "tasks/fictional").stdout

    def event(self, title, content):
        result = subprocess.run([sys.executable, str(SCRIPTS / "ledger/append.py"), str(self.task),
                                 "--title", title, "--time-kind", "now"],
                                input=content.encode(), capture_output=True, check=True)
        self.assertTrue(json.loads(result.stdout)["verification"]["read_back_matched"])

    def original(self, name, snapshot="current files"):
        response = self.task / "04-reviews" / name
        response.parent.mkdir(exist_ok=True)
        content = f"# Synthetic review fixture\n\nNo actual independent review occurred. Scope: {snapshot}.\n"
        result = subprocess.run([sys.executable, str(SCRIPTS / "review/write.py"), str(response)],
                                input=content.encode(), capture_output=True, check=True)
        self.assertTrue(json.loads(result.stdout)["verification"]["read_back_matched"])
        return response

    def test_full_task_snapshot_includes_new_deleted_files_and_preserves_unrelated_staging(self):
        self.repository()
        (self.root / "unrelated.txt").write_text("Unrelated staged change.\n")
        self.git("add", "--", "unrelated.txt")
        staged = self.git("diff", "--cached", "--", "unrelated.txt").stdout
        (self.root / "src/result.txt").unlink()
        (self.root / "src/new.txt").write_text("Fictional replacement.\n")
        (self.task / "evidence.txt").write_text("Synthetic check output.\n")
        (self.task / "ignored.tmp").write_text("Synthetic project-excluded content.\n")
        self.event("Synthetic work prepared", "Fixture preparation only; no actual acceptance.\n")
        snapshot = self.commit_scope("Synthetic Snapshot")
        self.assertEqual(self.scoped_status(), b"")
        self.assertEqual(self.git("diff", "--cached", "--", "unrelated.txt").stdout, staged)
        tree = self.git("ls-tree", "-r", "--name-only", snapshot).stdout.decode().splitlines()
        self.assertNotIn("src/result.txt", tree)
        self.assertIn("src/new.txt", tree)
        self.assertNotIn("tasks/fictional/ignored.tmp", tree)
        for path in self.task.rglob("*"):
            if path.is_file() and path.name != "ignored.tmp":
                name = path.relative_to(self.root).as_posix()
                self.assertEqual(self.git("show", f"{snapshot}:{name}").stdout, path.read_bytes())

    def test_batch_checkpoint_saves_original_and_ledger_without_changing_reviewed_result(self):
        self.repository()
        snapshot = self.commit_scope("Synthetic Snapshot") if self.scoped_status() else self.git("rev-parse", "HEAD").stdout.decode().strip()
        source = (self.root / "src/result.txt").read_bytes()
        response = self.original("B01-execution-r01.md", snapshot)
        self.event("Synthetic acceptance disposition", f"Simulation only; original at 04-reviews/{response.name}; submitted commit {snapshot}.\n")
        checkpoint = self.commit_scope("Synthetic Batch Checkpoint")
        self.assertNotEqual(checkpoint, snapshot)
        self.assertEqual(self.git("show", f"{checkpoint}:src/result.txt").stdout, source)
        self.assertEqual(self.git("show", f"{checkpoint}:tasks/fictional/04-reviews/{response.name}").stdout, response.read_bytes())
        self.assertEqual(self.scoped_status(), b"")
        self.assertNotIn(checkpoint, (self.task / "task-ledger.md").read_text())

    def test_planning_interruption_preserves_response_in_next_snapshot_not_a_batch_checkpoint(self):
        self.repository()
        submitted = self.git("rev-parse", "HEAD").stdout.decode().strip()
        response = self.original("B01-planning-r01.md", submitted)
        self.event("Synthetic Planning disposition", "Simulation only; planning accepted, execution not started.\n")
        self.assertEqual(self.git("rev-parse", "HEAD").stdout.decode().strip(), submitted)
        self.assertTrue(self.scoped_status())
        self.assertEqual(self.git("show", f"{submitted}:src/result.txt").stdout, (self.root / "src/result.txt").read_bytes())
        next_snapshot = self.commit_scope("Synthetic next review Snapshot")
        self.assertEqual(self.git("show", f"{next_snapshot}:tasks/fictional/04-reviews/{response.name}").stdout, response.read_bytes())
        self.assertNotIn("Checkpoint", self.git("log", "--format=%s").stdout.decode())

    def test_review_events_keep_submitted_prefix_and_original_identifiable(self):
        self.repository()
        self.event("Synthetic submission", "Fictional B01 scope; no actual independent invocation.\n")
        submitted = self.commit_scope("Synthetic review Snapshot")
        ledger = self.task / "task-ledger.md"
        prefix = ledger.read_bytes()
        source = (self.root / "src/result.txt").read_bytes()
        self.event("Synthetic response observation", "Fictional later event; submitted claims unchanged.\n")
        response = self.original("B01-execution-r01.md", submitted)
        original = response.read_bytes()
        self.assertTrue(ledger.read_bytes().startswith(prefix))
        self.assertEqual(self.git("show", f"{submitted}:tasks/fictional/task-ledger.md").stdout, prefix)
        self.assertEqual((self.root / "src/result.txt").read_bytes(), source)
        self.event("Synthetic Low disposition", "Simulation only: optional wording improvement deferred; no correction elected.\n")
        self.assertEqual(response.read_bytes(), original)
        self.assertEqual(self.git("rev-parse", "HEAD").stdout.decode().strip(), submitted)

    def test_material_correction_has_new_content_without_rewriting_prior_checkpoint(self):
        self.repository()
        accepted = self.git("rev-parse", "HEAD").stdout.decode().strip()
        previous = self.git("show", f"{accepted}:src/result.txt").stdout
        response = self.original("B02-execution-r01.md", accepted)
        original = response.read_bytes()
        (self.root / "src/result.txt").write_text("Fictional corrected output, pending independent verification.\n")
        self.event("Synthetic correction scope", "Simulation only: new B03/E03 corrects B02; no independent closure or human acceptance inferred.\n")
        correction = self.commit_scope("Synthetic correction Snapshot")
        self.assertNotEqual(accepted, correction)
        self.assertEqual(self.git("show", f"{accepted}:src/result.txt").stdout, previous)
        self.assertNotEqual(self.git("show", f"{correction}:src/result.txt").stdout, previous)
        self.assertEqual(response.read_bytes(), original)
        self.assertEqual(self.git("show", f"{correction}:tasks/fictional/04-reviews/{response.name}").stdout, original)

    def test_final_review_interruption_keeps_human_acceptance_pending_without_final_checkpoint(self):
        self.repository()
        substantive_snapshot = self.git("rev-parse", "HEAD").stdout.decode().strip()
        substantive = self.original("final-substantive-r01.md", substantive_snapshot)
        self.event("Synthetic substantive disposition", "Simulation only; prepare completeness submission.\n")
        completeness_snapshot = self.commit_scope("Synthetic completeness Snapshot")
        self.assertEqual(self.git("show", f"{completeness_snapshot}:tasks/fictional/04-reviews/{substantive.name}").stdout, substantive.read_bytes())
        self.original("final-completeness-r01.md", completeness_snapshot)
        self.event("Synthetic human dependency", "Simulation only; Final Human Acceptance pending, Close not performed.\n")
        self.assertFalse((self.task / "human-decisions.md").exists())
        self.assertTrue(self.scoped_status())
        self.assertEqual(self.git("rev-parse", "HEAD").stdout.decode().strip(), completeness_snapshot)
        self.assertNotIn("Checkpoint", self.git("log", "--format=%s").stdout.decode())

    def test_final_close_records_precede_commit_and_remain_clean_after_verification(self):
        self.repository()
        snapshot = self.git("rev-parse", "HEAD").stdout.decode().strip()
        self.original("final-substantive-r01.md", snapshot)
        self.original("final-completeness-r01.md", snapshot)
        (self.task / "human-decisions.md").write_text("# Synthetic human decision fixture\n\nNo actual human result acceptance; simulation only.\n")
        self.event("Synthetic Close checks", "Fixture Close checks complete; final Git persistence pending verification. No actual Task completion.\n")
        captured = {path.relative_to(self.root).as_posix(): path.read_bytes() for path in self.task.rglob("*") if path.is_file()}
        checkpoint = self.commit_scope("Synthetic final preservation")
        for name, content in captured.items():
            self.assertEqual(self.git("show", f"{checkpoint}:{name}").stdout, content)
        self.assertEqual(self.scoped_status(), b"")
        self.assertNotIn(checkpoint, (self.task / "task-ledger.md").read_text())
        # Verification/handoff uses the returned ID; no subsequent Ledger write.
        self.assertEqual(self.git("rev-parse", "HEAD").stdout.decode().strip(), checkpoint)
        self.assertEqual(captured, {path.relative_to(self.root).as_posix(): path.read_bytes() for path in self.task.rglob("*") if path.is_file()})

    def test_received_acceptance_recovery_files_missing_history_before_final_commit(self):
        self.repository()
        snapshot = self.git("rev-parse", "HEAD").stdout.decode().strip()
        substantive = self.original("final-substantive-r01.md", snapshot)
        completeness = self.original("final-completeness-r01.md", snapshot)
        originals = {path: path.read_bytes() for path in (substantive, completeness)}
        # Only mechanics are exercised; this fictional dialogue grants no real authority.
        request = self.task / "request.md"
        request.write_text("# Fictional response fixture\n\nHuman (fictional), 2026-01-01 09:00:00Z: accept the identified fictional unchanged result.\n")
        records.initialize(self.task, "human")
        self.assertEqual(records.read(self.task, "human", all_records=True)["records"], [])
        accepted = subprocess.run([sys.executable, str(SCRIPTS / "human-decisions/append.py"), str(self.task),
                                   "--title", "Synthetic recovered acceptance", "--actor", "human (fictional)",
                                   "--scope", f"fictional result at {snapshot}", "--disposition", "acceptance (simulation only)",
                                   "--time-kind", "historical", "--timestamp", "2026-01-01 09:00:00Z"],
                                  input=(f"#### Decision\n\nFictional response in request.md; no actual human acceptance.\n\n"
                                         f"#### Basis\n\nUnchanged fixture result at {snapshot}; originals 04-reviews/{substantive.name} and 04-reviews/{completeness.name}.\n").encode(),
                                  capture_output=True, check=True)
        receipt = json.loads(accepted.stdout)
        self.assertTrue(receipt["verification"]["read_back_matched"])
        recovered = records.read(self.task, "human", all_records=True)["records"]
        self.assertEqual(len(recovered), 1)
        self.assertEqual(recovered[0]["metadata"]["Time"], "2026-01-01 09:00:00Z")
        self.assertEqual(recovered[0]["metadata"]["Time Basis"], "historical")
        self.assertEqual(recovered[0]["markdown"], receipt["record"]["markdown"])
        # Simulate interruption after HD persistence: reuse it and file only missing LE.
        human_bytes = (self.task / "human-decisions.md").read_bytes()
        self.event("Synthetic acceptance recovery", "Fixture HD001 recovered from fictional request.md; no new human decision or actual review.\n")
        self.event("Synthetic Close checks", "Fixture closure checks complete; final Git preservation pending.\n")
        final = self.commit_scope("Synthetic recovered final preservation")
        self.assertEqual(self.git("show", f"{final}:tasks/fictional/human-decisions.md").stdout, human_bytes)
        self.assertEqual((self.task / "human-decisions.md").read_bytes(), human_bytes)
        self.assertEqual(len(records.read(self.task, "human", all_records=True)["records"]), 1)
        self.assertEqual(self.scoped_status(), b"")
        for path, original in originals.items():
            self.assertEqual(path.read_bytes(), original)
        self.assertNotIn(final, (self.task / "task-ledger.md").read_text())

    def test_failed_commit_retains_pending_records_and_does_not_create_checkpoint(self):
        self.repository()
        head = self.git("rev-parse", "HEAD").stdout
        self.event("Synthetic Close checks", "Final persistence pending; no successful commit claimed.\n")
        self.git("add", "--all", "--", "tasks/fictional")
        result = self.git("-c", "user.name=", "-c", "user.email=", "commit", "--quiet", "-m", "Must fail", check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.git("rev-parse", "HEAD").stdout, head)
        self.assertTrue(self.scoped_status())
        self.assertIn("persistence pending", (self.task / "task-ledger.md").read_text())

    def test_disabled_records_and_original_work_without_git_or_surrogate_artifacts(self):
        self.initialize("disabled")
        self.original("B01-execution-r01.md")
        self.event("Synthetic Disabled disposition", "Simulation only; human-owned file retention, no checkpoint claimed.\n")
        receipt = documents.coverage(self.task, "plan", (self.task / "01-task/task-plan.md").read_bytes())
        self.assertNotIn("Checkpointing", receipt["missing_required_content"])
        self.assertEqual(receipt["authority"], "not_evaluated")
        self.assertFalse((self.root / ".git").exists())
        self.assertEqual(sorted(path.suffix for path in self.task.rglob("*") if path.is_file()), [".md"] * 4)

    def reviewer_fixture(self):
        root = self.task / "04-reviews/reviewer-workspaces"
        root.mkdir(parents=True)
        workspace = Path(review.allocate(root, "combined-execution-batch", "B01", "reviewer-01")["artifact"])
        identity = {"Task": "fictional", "Role": "combined-execution-batch", "Scope": "B01",
                    "Lineage": "reviewer-01", "Skill Revision": "fictional-revision"}
        pointer = ("- **Assignment:** synthetic B01 assignment\n- **Round:** B01-execution-r01\n"
                   "- **Submitted Versions:** synthetic submitted inputs\n- **Focus:** Check result\n- **Next:** Check evidence\n")
        records.initialize(workspace, "review", pointer, identity=identity)
        return workspace

    def test_workspace_progress_does_not_modify_frozen_submission_and_is_checkpointed(self):
        self.repository()
        workspace = self.reviewer_fixture()
        snapshot = self.commit_scope("Synthetic workspace submission")
        submitted = (self.root / "src/result.txt").read_bytes()
        ledger_path = workspace / "review-ledger.md"
        prior_ledger = ledger_path.read_bytes()
        records.add(workspace, "review", "Synthetic Reviewer check", "Synthetic check evidence, no actual independent gate.\n",
                    {**timing.capture("now"), "Round": "B01-execution-r01", "Submitted Versions": snapshot})
        evidence = workspace / "check-result.txt"
        evidence.write_text("Synthetic reproducible check result.\n")
        response = self.original("B01-execution-r01.md", snapshot)
        self.event("Synthetic response disposition", "Simulation only; workspace progress is not invocation/completion.\n")
        self.assertEqual((self.root / "src/result.txt").read_bytes(), submitted)
        path = ledger_path.relative_to(self.root.resolve()).as_posix()
        self.assertEqual(self.git("show", f"{snapshot}:{path}").stdout, prior_ledger)
        checkpoint = self.commit_scope("Synthetic workspace Checkpoint")
        for item in (ledger_path, evidence, response):
            self.assertEqual(self.git("show", f"{checkpoint}:{item.resolve().relative_to(self.root.resolve()).as_posix()}").stdout, item.read_bytes())
        self.assertEqual(self.scoped_status(), b"")

    def test_consumer_excluded_workspace_is_not_claimed_as_git_preservation(self):
        self.repository()
        # Fictional consumer policy, not a Skill-mandated exclusion.
        (self.root / ".gitignore").write_text("ignored.tmp\ntasks/fictional/04-reviews/reviewer-workspaces/\n")
        self.git("add", "--", ".gitignore")
        self.git("commit", "--quiet", "-m", "Synthetic consumer retention policy")
        workspace = self.reviewer_fixture()
        commit = self.commit_scope("Synthetic permitted scope") if self.scoped_status() else self.git("rev-parse", "HEAD").stdout.decode().strip()
        path = (workspace / "review-ledger.md").relative_to(self.root.resolve()).as_posix()
        self.assertNotEqual(self.git("show", f"{commit}:{path}", check=False).returncode, 0)
        self.assertTrue((workspace / "review-ledger.md").exists())
        self.assertEqual(self.scoped_status(), b"")

    def test_disabled_workspace_has_only_ordinary_persistence_no_surrogate_history(self):
        self.initialize("disabled")
        workspace = self.reviewer_fixture()
        before = (self.root / "src/result.txt").read_bytes()
        event = records.add(workspace, "review", "Synthetic Disabled check", "Available current files only; no historical retention guarantee.\n",
                            {**timing.capture("now"), "Round": "B01-execution-r01", "Submitted Versions": "actual synthetic current files"})
        self.assertEqual(records.read(workspace, "review", all_records=True)["records"][0], event["record"])
        self.assertEqual((self.root / "src/result.txt").read_bytes(), before)
        self.assertEqual(list(workspace.iterdir()), [workspace / "review-ledger.md"])
        self.assertFalse((self.root / ".git").exists())

    def test_git_worktree_is_valid_even_when_dot_git_is_a_file(self):
        self.repository()
        linked = Path(self.temporary.name) / "linked"
        self.git("worktree", "add", "--quiet", "--detach", str(linked), "HEAD")
        self.assertTrue((linked / ".git").is_file())
        result = subprocess.run([self.git_executable, "-C", str(linked), "rev-parse", "--show-toplevel"],
                                env=self.environment, capture_output=True, check=True)
        self.assertEqual(Path(result.stdout.decode().strip()).resolve(), linked.resolve())

    def test_private_direction_and_review_details_stay_outside_complete_checkpoint(self):
        """Authored safe inputs verify mechanics, not agent confidentiality behavior."""
        self.repository()
        (self.root / ".gitignore").write_text("ignored.tmp\nprivate-evidence/\n")
        self.git("add", "--", ".gitignore")
        self.git("commit", "--quiet", "-m", "Synthetic storage configuration")
        private = self.task / "05-results/private-evidence"
        self.assertEqual(self.git("check-ignore", str(private / "direction.md")).returncode, 0)
        self.assertEqual(self.git("ls-files", "--stage", "--", str(private)).stdout, b"")
        private.mkdir(parents=True)
        material = ("Synthetic protected sentinel PRIVATE_SENTINEL_731.\n"
                    "Scope: inspect only. Constraint: preserve existing results.\n"
                    "Authorize local retention; deny external transfer and deletion.\n")
        private_request = task_records.append_request(
            self.task, "Human", "Direction", material, timing.capture("now"),
            override="05-results/private-evidence/direction.md", create=True)
        self.assertIn(material.strip(), private_request["record"]["markdown"])
        task_records.append_request(self.task, "Human", "Direction",
                                    "Reference: 05-results/private-evidence/direction.md.\n",
                                    timing.capture("now"), create=True)
        records.initialize(self.task, "human")
        records.add(self.task, "human", "Direction", "#### Decision\n\n"
                    "Apply the referenced direction.\n\n#### Basis\n\n"
                    "05-results/private-evidence/direction.md.\n",
                    {**timing.capture("now"), "Actor": "Human (fictional)",
                     "Scope": "Synthetic fixture", "Disposition": "Simulation only"})
        workspace = self.reviewer_fixture()
        details = private / "reviewer-workspaces/batch-B01"
        details.mkdir(parents=True)
        (details / "detail.txt").write_text("Synthetic PRIVATE_SENTINEL_731 detail.\n")
        response = self.original("B01-execution-r01.md")
        original = response.read_bytes()
        records.add(workspace, "review", "Synthetic neutral check",
                    "Fixture detail reference: 05-results/private-evidence/reviewer-workspaces/batch-B01/detail.txt.\n",
                    {**timing.capture("now"), "Round": "B01-execution-r01",
                     "Submitted Versions": "Synthetic fixture"})
        self.event("Synthetic neutral disposition", "Apply the referenced direction; simulation only.\n")
        checkpoint = self.commit_scope("Synthetic complete preservation")
        paths = self.git("ls-tree", "-r", "--name-only", checkpoint).stdout.decode().splitlines()
        self.assertFalse(any("private-evidence" in name for name in paths))
        for name in paths:
            self.assertNotIn(b"PRIVATE_SENTINEL_731", self.git("show", f"{checkpoint}:{name}").stdout)
        self.assertEqual(response.read_bytes(), original)
        self.assertEqual(self.scoped_status(), b"")
        self.assertIn(material.strip(), (private / "direction.md").read_text())

    def test_ignore_does_not_hide_already_indexed_private_material(self):
        self.repository()
        path = self.task / "05-results/private-evidence/indexed.txt"
        path.parent.mkdir(parents=True)
        path.write_text("Synthetic ordinary placeholder, not sensitive data.\n")
        self.git("add", "--", str(path))
        (self.root / ".gitignore").write_text("private-evidence/\n")
        self.assertNotEqual(self.git("check-ignore", str(path), check=False).returncode, 0)
        self.assertTrue(self.git("ls-files", "--stage", "--", str(path.parent)).stdout)
        self.assertEqual(self.git("check-ignore", "--no-index", str(path)).returncode, 0)
        # Exclusion pattern is insufficient; no commit or secret retention follows.
        self.assertEqual(self.git("log", "--format=%s").stdout.decode().strip(), "Synthetic baseline")

    def test_temporary_work_outside_repository_has_no_git_recovery(self):
        self.repository()
        temporary = Path(self.temporary.name) / "permitted-temporary"
        temporary.mkdir()
        cache = temporary / "cache.txt"
        cache.write_text("Synthetic disposable cache.\n")
        (self.task / "evidence.txt").write_text("Durable synthetic result; no cache retention claim.\n")
        checkpoint = self.commit_scope("Synthetic temporary-storage preservation")
        self.assertNotIn("cache.txt", self.git("ls-tree", "-r", "--name-only", checkpoint).stdout.decode())
        cache.unlink()
        self.assertFalse(cache.exists())
        self.assertEqual(self.git("show", f"{checkpoint}:tasks/fictional/evidence.txt").stdout,
                         (self.task / "evidence.txt").read_bytes())
        self.assertEqual(self.scoped_status(), b"")

    def test_exact_original_skill_recovers_in_isolation_without_worktree_rollback(self):
        """Git-copy mechanics only; no actual adoption/compatibility decision."""
        self.repository()
        source = self.root / "skill"
        source.mkdir()
        (source / "SKILL.md").write_text("# Fictional Skill\n\nPackage 0.5.0; original contract.\n")
        (source / "references").mkdir()
        (source / "references/contract.md").write_text("Synthetic original guarantees.\n")
        self.git("add", "--", "skill")
        self.git("commit", "--quiet", "-m", "Synthetic original Skill")
        original = self.git("rev-parse", "HEAD").stdout.decode().strip()
        expected = {p.relative_to(source).as_posix(): p.read_bytes()
                    for p in source.rglob("*") if p.is_file()}
        (source / "SKILL.md").write_text("# Fictional Skill\n\nPackage 0.5.0; distinct contract.\n")
        self.git("add", "--", "skill")
        self.git("commit", "--quiet", "-m", "Synthetic candidate Skill")
        candidate = self.git("rev-parse", "HEAD").stdout.decode().strip()
        self.assertNotEqual(original, candidate)
        (self.root / "unrelated.txt").write_text("Unrelated staged change.\n")
        self.git("add", "--", "unrelated.txt")
        (source / "references/contract.md").write_text("Synthetic unrelated working change.\n")
        status = self.git("status", "--porcelain").stdout
        staged = self.git("diff", "--cached").stdout
        current = {p.relative_to(source).as_posix(): p.read_bytes()
                   for p in source.rglob("*") if p.is_file()}
        archive = self.git("archive", f"{original}:skill").stdout
        isolated = Path(self.temporary.name) / "original-copy"
        isolated.mkdir()
        with tarfile.open(fileobj=io.BytesIO(archive)) as content:
            content.extractall(isolated, filter="data")
        self.assertEqual(expected, {p.relative_to(isolated).as_posix(): p.read_bytes()
                                    for p in isolated.rglob("*") if p.is_file()})
        self.assertEqual(current, {p.relative_to(source).as_posix(): p.read_bytes()
                                   for p in source.rglob("*") if p.is_file()})
        self.assertEqual(self.git("rev-parse", "HEAD").stdout.decode().strip(), candidate)
        self.assertEqual(self.git("status", "--porcelain").stdout, status)
        self.assertEqual(self.git("diff", "--cached").stdout, staged)
        self.assertNotEqual(self.git("archive", "missing-revision:skill", check=False).returncode, 0)


if __name__ == "__main__":
    unittest.main()
