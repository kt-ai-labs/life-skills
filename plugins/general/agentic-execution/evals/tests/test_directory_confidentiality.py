"""Synthetic fail-before-read checks for directory snapshot confidentiality."""

import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from evalkit import snapshot
from evalkit.util import EvalKitError
from tests.synth import git, make_skill_repo


class DirectoryConfidentialityTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.repo = make_skill_repo(self.root)
        self.skill = self.repo / snapshot.DEFAULT_SKILL_PATH
        self.source = {"type": "directory", "path": str(self.skill)}

    def reject_before_read(self, source=None, message="confidential|Git-ignored"):
        store = self.root / "store"
        with patch.object(Path, "read_bytes", side_effect=AssertionError("must validate first")) as read:
            with patch.object(snapshot.shutil, "copyfile", side_effect=AssertionError("no copying")) as copy:
                with self.assertRaisesRegex(EvalKitError, message):
                    snapshot.freeze(source or self.source, store)
        read.assert_not_called()
        copy.assert_not_called()
        self.assertFalse(store.exists())

    def test_recognized_files_are_rejected_even_after_earlier_clean_files(self):
        names = (".env", ".env.example", ".ENV.production", "auth.json", "credentials.json", "cookies.json",
                 "auth-state.json", "browser.auth-state.json", "storage-state.json", "storage-state-user.json",
                 "storage_state_user.json", "storageStateUser.json")
        for name in names:
            with self.subTest(name=name):
                path = self.skill / "zz-nested" / name
                path.parent.mkdir(exist_ok=True)
                path.write_text("synthetic confidential fixture")
                self.reject_before_read()
                path.unlink()

    def test_recognized_empty_directories_nested_and_selected_roots(self):
        for name in ("private-evidence", ".auth"):
            with self.subTest(name=name):
                nested = self.skill / "references" / name
                nested.mkdir()
                self.reject_before_read()
                nested.rmdir()
                root = self.repo / name
                root.mkdir()
                self.reject_before_read({"type": "directory", "path": str(root)})

    def test_git_root_nested_parent_and_nul_safe_ignored_names(self):
        cases = (("hidden.md", "hidden.md\n", None),
                 ("references/hidden.md", "", "hidden.md\n"),
                 ("hidden/nested.md", "hidden/\n", None),
                 ("hidden\nname.md", "hidden*\n", None))
        for name, root_rule, nested_rule in cases:
            with self.subTest(name=name):
                (self.repo / ".gitignore").write_text(root_rule)
                nested_ignore = self.skill / "references/.gitignore"
                if nested_rule is not None:
                    nested_ignore.write_text(nested_rule)
                path = self.skill / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("synthetic ignored content")
                self.reject_before_read()
                path.unlink()
                nested_ignore.unlink(missing_ok=True)

    def test_info_and_configured_global_excludes_apply_without_changing_worktree_semantics(self):
        hidden = self.skill / "hidden.md"
        hidden.write_text("synthetic ignored content")
        (self.repo / ".git/info/exclude").write_text("hidden.md\n")
        self.reject_before_read()
        (self.repo / ".git/info/exclude").write_text("")
        rules = self.root / "global-ignore"
        rules.write_text("hidden.md\n")
        config = self.root / "synthetic-git-config"
        config.write_text("[core]\n    excludesFile = " + str(rules) + "\n")
        with patch.dict(os.environ, {"GIT_CONFIG_GLOBAL": str(config)}):
            self.reject_before_read()
            worktree = snapshot.capture({"type": "worktree", "repo": str(self.repo)})
        self.assertIn("hidden.md", worktree["contents"])

    def test_negated_and_tracked_ignore_matches_are_clean(self):
        path = self.skill / "tracked.md"
        path.write_text("tracked synthetic content")
        git(self.repo, "add", str(path))
        (self.repo / ".gitignore").write_text("*.md\n!SKILL.md\n!a.md\n!visible.md\n")
        (self.skill / "visible.md").write_text("negated synthetic content")
        captured = snapshot.capture(self.source)
        self.assertIn("tracked.md", captured["contents"])
        self.assertIn("visible.md", captured["contents"])

    def test_selected_source_inside_ignored_parent_is_rejected(self):
        selected = self.repo / "ignored-source"
        selected.mkdir()
        (selected / "SKILL.md").write_text("# Synthetic Skill\n")
        (self.repo / ".gitignore").write_text("ignored-source/\n")
        self.reject_before_read({"type": "directory", "path": str(selected)})

    def test_clean_identity_modes_freeze_install_and_default_exclusions(self):
        base = snapshot.capture({"type": "git", "repo": str(self.repo), "ref": "main"})["manifest"]
        directory = snapshot.capture(self.source)["manifest"]
        worktree = snapshot.capture({"type": "worktree", "repo": str(self.repo)})["manifest"]
        self.assertEqual(base["fingerprint"], directory["fingerprint"])
        self.assertEqual(base["fingerprint"], worktree["fingerprint"])
        cache = self.skill / "__pycache__"
        cache.mkdir()
        (cache / "auth.json").write_text("excluded non-Skill synthetic fixture")
        (self.skill / ".DS_Store").write_text("excluded")
        self.assertEqual(directory["fingerprint"], snapshot.capture(self.source)["manifest"]["fingerprint"])
        os.chmod(self.skill / "references/a.md", 0o755)
        changed = snapshot.capture(self.source)["manifest"]["fingerprint"]
        self.assertNotEqual(changed, directory["fingerprint"])
        store = self.root / "store"
        manifest = snapshot.freeze(self.source, store)
        dest = self.root / "installed"
        snapshot.install(store / manifest["fingerprint"], dest)
        self.assertTrue(snapshot.verify_tree(dest, manifest)["ok"])

    def test_custom_exclusion_cannot_silently_filter_recognized_contamination(self):
        (self.skill / ".env").write_text("synthetic")
        with patch.object(Path, "read_bytes", side_effect=AssertionError("no contents")):
            with self.assertRaisesRegex(EvalKitError, "confidential"):
                snapshot.capture(self.source, excludes=(*snapshot.DEFAULT_EXCLUDES, ".env"))

    def test_unexpected_git_discovery_query_and_missing_git_fail_closed(self):
        for failure in (subprocess.CompletedProcess([], 128, b"", b"fatal: dubious ownership"),
                        subprocess.CompletedProcess([], 2, b"", b"synthetic error")):
            with self.subTest(failure=failure.returncode):
                with patch.object(snapshot.subprocess, "run", return_value=failure):
                    self.reject_before_read(message="Git ignore boundary")
        with patch.object(snapshot.subprocess, "run", side_effect=FileNotFoundError):
            self.reject_before_read(message="Native Git")
        discovery = subprocess.CompletedProcess([], 0, b"true\n", b"")
        bad_query = subprocess.CompletedProcess([], 128, b"", b"synthetic query failure")
        with patch.object(snapshot.subprocess, "run", side_effect=[discovery, bad_query]):
            self.reject_before_read(message="Git ignores")

    def test_explicit_non_git_source_and_unknown_names_remain_valid(self):
        source = self.root / "ordinary"
        source.mkdir()
        (source / "SKILL.md").write_text("# Synthetic Skill\n")
        (source / "state.json").write_text("unknown-name synthetic fixture")
        not_git = subprocess.CompletedProcess([], 128, b"", b"fatal: not a git repository (or any parent): .git")
        with patch.object(snapshot.subprocess, "run", return_value=not_git):
            self.assertIn("state.json", snapshot.capture({"type": "directory", "path": str(source)})["contents"])

    def test_links_special_files_and_changed_inventory_fail(self):
        path = self.skill / "link"
        path.symlink_to(self.skill / "SKILL.md")
        self.reject_before_read(message="symlink/special")
        path.unlink()
        os.mkfifo(path)
        self.reject_before_read(message="symlink/special")
        path.unlink()
        original = snapshot._directory_inventory
        count = 0

        def changed(*args):
            nonlocal count
            count += 1
            if count == 2:
                (self.skill / "new.md").write_text("new synthetic file")
            return original(*args)

        with patch.object(snapshot, "_directory_inventory", side_effect=changed):
            with self.assertRaisesRegex(EvalKitError, "source changed"):
                snapshot.capture(self.source)


if __name__ == "__main__":
    unittest.main()
