import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from evalkit import snapshot
from evalkit.util import EvalKitError, sha256_file
from tests.synth import git, make_skill_repo


class SnapshotTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.repo = make_skill_repo(self.root)
        self.skill = self.repo / snapshot.DEFAULT_SKILL_PATH
        self.head = git(self.repo, "rev-parse", "HEAD").strip()

    def tearDown(self):
        self.tmp.cleanup()

    def src(self, ref=None):
        return {"type": "git", "repo": str(self.repo), "ref": ref} if ref else {"type": "worktree", "repo": str(self.repo)}

    def test_committed_and_clean_worktree_have_equal_fingerprints(self):
        a = snapshot.capture(self.src("main"))["manifest"]
        b = snapshot.capture(self.src())["manifest"]
        self.assertEqual(a["fingerprint"], b["fingerprint"])
        self.assertEqual(a["source"]["commit"], self.head)

    def test_uncommitted_edit_changes_fingerprint_without_touching_repo(self):
        (self.skill / "SKILL.md").write_text("# Skill\nversion two\n")
        before = git(self.repo, "status", "--porcelain"), git(self.repo, "stash", "list"), git(self.repo, "rev-parse", "HEAD")
        wt = snapshot.capture(self.src())["manifest"]
        committed = snapshot.capture(self.src("main"))["manifest"]
        after = git(self.repo, "status", "--porcelain"), git(self.repo, "stash", "list"), git(self.repo, "rev-parse", "HEAD")
        self.assertEqual(before, after)  # no commit, no stash, no source modification
        self.assertNotEqual(wt["fingerprint"], committed["fingerprint"])
        self.assertTrue(wt["source"].get("dirty"))
        cmp = snapshot.compare(committed, wt)
        self.assertEqual([c["path"] for c in cmp["changed"]], ["SKILL.md"])

    def test_worktree_capture_does_not_refresh_source_git_index(self):
        index = self.repo / ".git/index"
        before = index.read_bytes()
        os.utime(self.skill / "SKILL.md", (1000, 1000))  # stale cached stat, identical file contents
        with patch.dict(os.environ, {"GIT_OPTIONAL_LOCKS": "1"}):
            snapshot.capture(self.src())
        self.assertEqual(index.read_bytes(), before)

    def test_untracked_file_is_visible_but_ignored_file_is_not(self):
        (self.repo / ".gitignore").write_text("ignored.md\n")
        (self.skill / "ignored.md").write_text("x")
        (self.skill / "new.md").write_text("y")
        paths = {f["path"] for f in snapshot.capture(self.src())["manifest"]["files"]}
        self.assertIn("new.md", paths)
        self.assertNotIn("ignored.md", paths)

    def test_provenance_does_not_affect_fingerprint(self):
        git(self.repo, "commit", "-q", "--allow-empty", "-m", "another commit")
        a = snapshot.capture(self.src("main"))["manifest"]
        b = snapshot.capture(self.src(self.head))["manifest"]
        self.assertEqual(a["fingerprint"], b["fingerprint"])
        self.assertNotEqual(a["source"]["commit"], b["source"]["commit"])

    def test_symlink_is_rejected(self):
        os.symlink("/etc/hosts", self.skill / "link.md")
        with self.assertRaises(EvalKitError):
            snapshot.capture(self.src())

    def test_freeze_is_idempotent_verified_and_install_matches(self):
        store = self.root / "store"
        m = snapshot.freeze(self.src("main"), store)
        again = snapshot.freeze(self.src("main"), store)
        self.assertTrue(again.get("reused_existing_store_entry"))
        dest = self.root / "ws" / "installed"
        snapshot.install(store / m["fingerprint"], dest)
        self.assertTrue(snapshot.verify_tree(dest, m)["ok"])
        (dest / "SKILL.md").write_text("tampered")
        self.assertFalse(snapshot.verify_tree(dest, m)["ok"])

    def test_tampered_store_entry_is_not_reused(self):
        store = self.root / "store"
        m = snapshot.freeze(self.src("main"), store)
        f = store / m["fingerprint"] / "files" / "SKILL.md"
        os.chmod(f, 0o644)
        f.write_text("changed")
        with self.assertRaises(EvalKitError):
            snapshot.freeze(self.src("main"), store)

    def test_changed_files_and_manifest_rows_do_not_preserve_original_fingerprint(self):
        capture = snapshot.capture(self.src())
        manifest = capture["manifest"]
        file = self.skill / "SKILL.md"
        file.write_text("# Changed fixture\n")
        row = next(row for row in manifest["files"] if row["path"] == "SKILL.md")
        row.update(size=file.stat().st_size, sha256=sha256_file(file))
        result = snapshot.verify_tree(self.skill, manifest)
        self.assertEqual(result["changed"], [])
        self.assertFalse(result["fingerprint_matches"])
        self.assertFalse(result["ok"])

    def test_source_needs_a_discoverable_entrypoint(self):
        ordinary = self.root / "ordinary"
        ordinary.mkdir()
        (ordinary / "README.md").write_text("# Only documentation\n")
        with self.assertRaisesRegex(EvalKitError, r"SKILL\.md"):
            snapshot.capture({"type": "directory", "path": str(ordinary)})

    def test_worktree_does_not_follow_links_in_parent_directories(self):
        references = self.skill / "references"
        elsewhere = self.root / "outside"
        references.rename(elsewhere)
        references.symlink_to(elsewhere, target_is_directory=True)
        with self.assertRaisesRegex(EvalKitError, "symlink"):
            snapshot.capture(self.src())

    def test_executable_bit_is_part_of_identity(self):
        p = self.skill / "references" / "a.md"
        base = snapshot.capture(self.src())["manifest"]["fingerprint"]
        os.chmod(p, 0o755)
        self.assertNotEqual(base, snapshot.capture(self.src())["manifest"]["fingerprint"])

    def test_missing_skill_path_and_bad_ref(self):
        with self.assertRaises(EvalKitError):
            snapshot.capture({"type": "git", "repo": str(self.repo), "ref": "no-such-ref"})
        with self.assertRaises(EvalKitError):
            snapshot.capture({"type": "worktree", "repo": str(self.repo), "skill_path": "does/not/exist"})

    def test_legacy_digest_matches_directory_tree(self):
        self.assertEqual(len(snapshot.legacy_tree_digest(self.skill)), 64)


if __name__ == "__main__":
    unittest.main()
