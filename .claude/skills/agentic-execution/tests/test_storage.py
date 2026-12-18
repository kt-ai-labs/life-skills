"""Atomic persistence, access controls and deterministic failure boundaries."""

import ctypes
from dataclasses import replace as changed
import errno
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
from common import storage


class StorageFixture(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="storage-tests-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.path = self.root / "record.md"
        self.before, self.after = b"original\n", b"replacement\n"
        self.path.write_bytes(self.before)
        self.path.chmod(0o640)

    def assert_failure(self, action, code, state="not_written", content=None):
        with self.assertRaises(storage.RecordError) as error:
            action()
        self.assertEqual((error.exception.code, error.exception.write_state), (code, state))
        self.assertEqual(self.path.read_bytes(), self.before if content is None else content)
        self.assertEqual(list(self.root.glob(".ae-*")), [])


class StorageTests(StorageFixture):
    def test_permissions_and_fsync_precede_atomic_publication(self):
        fsync, replace = os.fsync, os.replace
        synchronized = []
        original = self.path.stat()
        def synchronize(fd):
            info = os.fstat(fd)
            self.assertEqual(info.st_mode & 0o777, 0o640)
            synchronized.append((info.st_dev, info.st_ino))
            fsync(fd)
        def publish(source, destination):
            self.assertEqual(source.parent, self.path.parent)
            self.assertEqual(source.read_bytes(), self.after)
            self.assertEqual(self.path.read_bytes(), self.before)
            info = source.stat()
            self.assertIn((info.st_dev, info.st_ino), synchronized)
            self.assertEqual((info.st_mode, info.st_uid, info.st_gid),
                             (original.st_mode, original.st_uid, original.st_gid))
            replace(source, destination)
        with patch("common.storage.os.fsync", side_effect=synchronize), \
                patch("common.storage.os.replace", side_effect=publish) as operation:
            storage.replace(storage.load(self.path), self.after)
        self.assertEqual(operation.call_count, 1)
        self.assertEqual(self.path.read_bytes(), self.after)
        self.assertNotEqual(self.path.stat().st_ino, original.st_ino)
        self.assertEqual(list(self.root.glob(".ae-*")), [])

    def test_prepublication_io_failures_leave_original_unchanged(self):
        permission_api = "chmod" if os.name == "nt" else "fchmod"
        for operation in ("tempfile.mkstemp", "os." + permission_api, "os.fsync"):
            with self.subTest(operation=operation), \
                    patch("common.storage." + operation, side_effect=OSError("synthetic failure")), \
                    patch("common.storage.os.replace", wraps=os.replace) as publication:
                self.assert_failure(lambda: storage.replace(storage.load(self.path), self.after), "io_error")
            publication.assert_not_called()

    def test_short_temporary_write_is_not_published(self):
        fdopen = os.fdopen
        class ShortWriter:
            def __init__(self, fd, *args):
                self.stream = fdopen(fd, *args)
            def __enter__(self):
                return self
            def __exit__(self, *args):
                self.stream.close()
            def fileno(self):
                return self.stream.fileno()
            def write(self, data):
                return self.stream.write(data[:-1])
        snapshot = storage.load(self.path)
        def open_stream(fd, mode):
            return ShortWriter(fd, mode) if mode == "wb" else fdopen(fd, mode)
        with patch("common.storage.os.fdopen", side_effect=open_stream):
            self.assert_failure(lambda: storage.replace(snapshot, self.after), "io_error")

    def test_mode_mismatch_before_replace_is_not_written(self):
        permission_api = "chmod" if os.name == "nt" else "fchmod"
        with patch("common.storage.os." + permission_api):
            self.assert_failure(lambda: storage.replace(storage.load(self.path), self.after), "unsupported_metadata")

    def test_acl_mismatch_is_not_written_and_changes_are_conflicts(self):
        for acl in (b"synthetic POSIX ACL", b"synthetic Windows owner/group/DACL"):
            with self.subTest(acl=acl), patch("common.storage.security", side_effect=
                    lambda path: None if Path(path).name.startswith(".ae-") else acl):
                self.assert_failure(lambda: storage.replace(storage.load(self.path), self.after), "unsupported_metadata")
        with patch("common.storage.security", return_value=b"initial ACL") as security:
            snapshot = storage.load(self.path)
            security.return_value = b"changed ACL"
            self.assert_failure(lambda: storage.replace(snapshot, self.after), "conflict")

    def test_acl_preflight_rejects_before_content_or_permission_changes(self):
        permission_api = "chmod" if os.name == "nt" else "fchmod"
        inspected = []
        def access_controls(path):
            if Path(path).name.startswith(".ae-"):
                self.assertEqual(Path(path).read_bytes(), b"")
                inspected.append(path)
                return None
            return b"synthetic restrictive ACL"
        with patch("common.storage.security", side_effect=access_controls), \
                patch("common.storage.os." + permission_api) as permissions:
            self.assert_failure(lambda: storage.replace(storage.load(self.path), self.after), "unsupported_metadata")
        self.assertEqual(len(inspected), 1)
        permissions.assert_not_called()

    def test_simulated_windows_special_attribute_change_is_a_conflict(self):
        snapshot = storage.load(self.path)
        lstat = Path.lstat
        def changed_attributes(path):
            info = lstat(path)
            if path != self.path:
                return info
            return SimpleNamespace(st_dev=info.st_dev, st_ino=info.st_ino, st_mode=info.st_mode,
                                   st_uid=info.st_uid, st_gid=info.st_gid, st_nlink=info.st_nlink,
                                   st_flags=getattr(info, "st_flags", 0),
                                   st_file_attributes=stat.FILE_ATTRIBUTE_HIDDEN)
        with patch.object(Path, "lstat", new=changed_attributes):
            self.assert_failure(lambda: storage.replace(snapshot, self.after), "conflict")

    def test_simulated_windows_ordinary_archive_attributes_are_not_protected_flags(self):
        for attribute in (0, stat.FILE_ATTRIBUTE_ARCHIVE, stat.FILE_ATTRIBUTE_NORMAL,
                          stat.FILE_ATTRIBUTE_ARCHIVE | stat.FILE_ATTRIBUTE_NORMAL):
            self.assertEqual(storage.file_flags(SimpleNamespace(st_file_attributes=attribute)), (0, 0))

    def test_owner_mode_and_file_flag_safeguards(self):
        snapshot = storage.load(self.path)
        info = snapshot.info
        cases = [({"st_flags": 1}, "unsupported_metadata"),
                 ({"st_mode": info.st_mode & ~0o222}, "unsafe_target"),
                 ({"st_mode": info.st_mode | 0o4000}, "unsupported_metadata")]
        if hasattr(os, "geteuid"):
            cases.append(({"st_uid": info.st_uid + 1}, "unsupported_metadata"))
        for changes, code in cases:
            candidate = SimpleNamespace(st_mode=info.st_mode, st_uid=info.st_uid, st_gid=info.st_gid, st_flags=0)
            candidate.__dict__.update(changes)
            with self.subTest(changes=changes):
                self.assert_failure(lambda: storage.replace(changed(snapshot, info=candidate), self.after), code)

    def test_temporary_owner_mismatch_is_not_written(self):
        fstat = os.fstat
        def different_owner(fd):
            info = fstat(fd)
            return SimpleNamespace(st_uid=info.st_uid + 1, st_gid=info.st_gid)
        snapshot = storage.load(self.path)
        with patch("common.storage.os.fstat", side_effect=different_owner), \
                patch("common.storage.os.path.samestat", return_value=True):
            self.assert_failure(lambda: storage.replace(snapshot, self.after), "unsupported_metadata")

    def test_temporary_ownership_change_during_preparation_is_not_written(self):
        snapshot = storage.load(self.path)
        fstat = os.fstat
        calls = 0
        def changed_owner(fd):
            nonlocal calls
            calls += 1
            info = fstat(fd)
            if calls == 3:
                return SimpleNamespace(st_mode=info.st_mode, st_uid=info.st_uid + 1, st_gid=info.st_gid,
                                       st_flags=getattr(info, "st_flags", 0),
                                       st_file_attributes=getattr(info, "st_file_attributes", 0))
            return info
        with patch("common.storage.os.fstat", side_effect=changed_owner), \
                patch("common.storage.os.replace", wraps=os.replace) as operation:
            self.assert_failure(lambda: storage.replace(snapshot, self.after), "unsupported_metadata")
        operation.assert_not_called()

    def test_content_inode_and_mode_changes_before_publication_are_conflicts(self):
        fsync = os.fsync
        for kind in ("content", "inode", "mode"):
            snapshot = storage.load(self.path)
            def concurrent_edit(fd):
                fsync(fd)
                if kind == "content":
                    self.path.write_bytes(b"concurrent edit\n")
                elif kind == "inode":
                    self.path.rename(self.root / "old.md")
                    self.path.write_bytes(self.before)
                    self.path.chmod(0o640)
                else:
                    self.path.chmod(0o600)
            with self.subTest(kind=kind), patch("common.storage.os.fsync", side_effect=concurrent_edit), \
                    patch("common.storage.os.replace", wraps=os.replace) as operation:
                self.assert_failure(lambda: storage.replace(snapshot, self.after), "conflict",
                                    content=b"concurrent edit\n" if kind == "content" else self.before)
            operation.assert_not_called()
            self.path.write_bytes(self.before)
            self.path.chmod(0o640)

    def test_replacement_failure_is_uncertain_without_retry(self):
        with patch("common.storage.os.replace", side_effect=OSError("synthetic failure")) as operation:
            self.assert_failure(lambda: storage.replace(storage.load(self.path), self.after), "io_error", "uncertain")
        self.assertEqual(operation.call_count, 1)

    def test_content_mismatch_after_publication_is_uncertain(self):
        replace = os.replace
        def corrupt(source, destination):
            replace(source, destination)
            destination.write_bytes(b"concurrent edit\n")
        with patch("common.storage.os.replace", side_effect=corrupt) as operation:
            self.assert_failure(lambda: storage.replace(storage.load(self.path), self.after), "conflict", "uncertain",
                                content=b"concurrent edit\n")
        self.assertEqual(operation.call_count, 1)

    def test_simulated_windows_permission_step_uses_chmod_and_separate_acl_checks(self):
        proxy = SimpleNamespace(**vars(os))
        proxy.name = "nt"
        proxy.chmod = MagicMock(wraps=os.chmod)
        proxy.fchmod = MagicMock(side_effect=AssertionError("Windows does not use POSIX fchmod"))
        with patch("common.storage.os", proxy), \
                patch("common.storage.security", return_value=b"synthetic owner/group/DACL") as security:
            storage.replace(storage.load(self.path), self.after)
        proxy.chmod.assert_called_once()
        proxy.fchmod.assert_not_called()
        self.assertGreaterEqual(security.call_count, 4)
        self.assertEqual(self.path.read_bytes(), self.after)


class SimulatedPosixAclTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch("common.storage.sys.platform", "linux"))
        self.find = self.enterContext(patch("ctypes.util.find_library", return_value="libacl.so.1"))
        self.library = MagicMock()
        self.library.acl_get_file.return_value = 1
        self.library.acl_equiv_mode.return_value = 0
        self.enterContext(patch("ctypes.CDLL", return_value=self.library))
        self.path = Path("synthetic.md")
        self.addCleanup(ctypes.set_errno, 0)

    def test_mode_only_acl_needs_no_separate_preservation(self):
        self.assertIsNone(storage.security(self.path))
        self.library.acl_get_file.assert_called_once_with(os.fsencode(self.path), 0x8000)
        self.library.acl_to_text.assert_not_called()
        self.library.acl_free.assert_called_once_with(1)

    def test_extended_acl_is_compared_as_access_controls(self):
        self.library.acl_equiv_mode.return_value = 1
        value = b"user::rw-\nuser:1234:r--\ngroup::r--\nmask::r--\nother::---\n"
        buffer = ctypes.create_string_buffer(value)
        address = ctypes.addressof(buffer)
        def render(acl, size):
            size._obj.value = len(value)
            return address
        self.library.acl_to_text.side_effect = render
        self.assertEqual(storage.security(self.path), value)
        self.assertEqual([call.args[0] for call in self.library.acl_free.call_args_list], [address, 1])

    def test_unavailable_or_failed_acl_inspection_is_not_silently_ignored(self):
        self.find.return_value = None
        with self.assertRaises(storage.RecordError) as error:
            storage.security(self.path)
        self.assertEqual(error.exception.code, "unsupported_metadata")
        self.find.return_value = "libacl.so.1"
        with patch("ctypes.CDLL", side_effect=OSError("synthetic loader failure")):
            with self.assertRaises(storage.RecordError) as error:
                storage.security(self.path)
        self.assertEqual(error.exception.code, "unsupported_metadata")
        self.library.acl_equiv_mode.return_value = -1
        with self.assertRaises(storage.RecordError):
            storage.security(self.path)
        self.library.acl_free.assert_called_once_with(1)
        self.library.acl_get_file.return_value = None
        def deny(*args):
            ctypes.set_errno(errno.EACCES)
            return None
        self.library.acl_get_file.side_effect = deny
        with self.assertRaises(storage.RecordError):
            storage.security(self.path)

    def test_filesystem_without_posix_acl_support(self):
        def unsupported(*args):
            ctypes.set_errno(errno.ENOTSUP)
            return None
        self.library.acl_get_file.side_effect = unsupported
        self.assertIsNone(storage.security(self.path))


class SimulatedWindowsAclTests(unittest.TestCase):
    def test_native_security_request_includes_owner_group_and_dacl(self):
        descriptor = b"synthetic security descriptor"
        api = MagicMock()
        def query(path, requested, buffer, length, size):
            self.assertEqual(requested, 7)
            size._obj.value = len(descriptor)
            if buffer is None:
                return False
            ctypes.memmove(buffer, descriptor, len(descriptor))
            return True
        api.side_effect = query
        library = SimpleNamespace(GetFileSecurityW=api)
        with patch("common.storage.sys.platform", "win32"), \
                patch("common.storage.os", SimpleNamespace(name="nt")), \
                patch("ctypes.WinDLL", create=True, return_value=library):
            self.assertEqual(storage.security("synthetic.md"), descriptor)
            self.assertEqual(api.call_count, 2)
            api.side_effect = None
            api.return_value = False
            with self.assertRaises(storage.RecordError) as error:
                storage.security("synthetic.md")
            self.assertEqual(error.exception.code, "unsupported_metadata")


@unittest.skipUnless(sys.platform == "darwin", "requires native macOS ACL and file flags")
class NativeMacAccessTests(StorageFixture):
    def test_restrictive_acl_rejects_while_temporary_file_is_still_empty(self):
        self.path.chmod(0o644)
        subprocess.run(["/bin/chmod", "+a", "nobody deny read", str(self.path)],
                       check=True, capture_output=True)
        security = storage.security
        original_acl = security(self.path)
        inspected = []
        def inspect(path):
            if Path(path).name.startswith(".ae-"):
                self.assertEqual(Path(path).read_bytes(), b"")
                self.assertEqual(Path(path).stat().st_mode & 0o777, 0o600)
                inspected.append(path)
            return security(path)
        with patch("common.storage.security", side_effect=inspect), \
                patch("common.storage.os.fchmod", wraps=os.fchmod) as permissions:
            self.assert_failure(lambda: storage.replace(storage.load(self.path), self.after), "unsupported_metadata")
        self.assertEqual(len(inspected), 1)
        permissions.assert_not_called()
        self.assertEqual(security(self.path), original_acl)

    def test_native_flag_change_before_replace_or_append_is_a_conflict(self):
        self.addCleanup(os.chflags, self.path, 0)
        snapshot = storage.load(self.path)
        os.chflags(self.path, stat.UF_NODUMP)
        self.assert_failure(lambda: storage.replace(snapshot, self.after), "conflict")
        self.assert_failure(lambda: storage.append(snapshot, b"suffix\n"), "conflict")
        self.assertEqual(self.path.stat().st_flags, stat.UF_NODUMP)

    def test_native_flag_change_during_preparation_is_a_conflict(self):
        self.addCleanup(os.chflags, self.path, 0)
        fsync = os.fsync
        def change_flags(fd):
            fsync(fd)
            os.chflags(self.path, stat.UF_NODUMP)
        with patch("common.storage.os.fsync", side_effect=change_flags), \
                patch("common.storage.os.replace", wraps=os.replace) as operation:
            self.assert_failure(lambda: storage.replace(storage.load(self.path), self.after), "conflict")
        operation.assert_not_called()
        self.assertEqual(self.path.stat().st_flags, stat.UF_NODUMP)

    def test_native_temporary_flag_change_is_rejected_before_publication(self):
        fsync = os.fsync
        def change_flags(fd):
            fsync(fd)
            temporary, = self.root.glob(".ae-*")
            os.chflags(temporary, stat.UF_NODUMP)
        with patch("common.storage.os.fsync", side_effect=change_flags), \
                patch("common.storage.os.replace", wraps=os.replace) as operation:
            self.assert_failure(lambda: storage.replace(storage.load(self.path), self.after), "unsupported_metadata")
        operation.assert_not_called()
        self.assertEqual(self.path.stat().st_flags, 0)

    def test_native_postpublication_flag_change_is_uncertain(self):
        self.addCleanup(os.chflags, self.path, 0)
        replace = os.replace
        def change_flags(source, destination):
            replace(source, destination)
            os.chflags(destination, stat.UF_NODUMP)
        with patch("common.storage.os.replace", side_effect=change_flags) as operation:
            self.assert_failure(lambda: storage.replace(storage.load(self.path), self.after), "conflict", "uncertain",
                                content=self.after)
        self.assertEqual(operation.call_count, 1)
        self.assertEqual(self.path.stat().st_flags, stat.UF_NODUMP)


@unittest.skipUnless(sys.platform == "linux", "requires native Linux POSIX ACLs")
class NativeLinuxAclTests(StorageFixture):
    def test_extended_acl_is_not_lost_on_replace(self):
        command = shutil.which("setfacl")
        if not command:
            self.skipTest("setfacl fixture tool unavailable; no dependency installed")
        process = subprocess.run([command, "-m", f"u:{os.getuid() + 1}:r--", str(self.path)], capture_output=True)
        if process.returncode and b"Operation not supported" in process.stderr:
            self.skipTest("filesystem does not support POSIX ACL fixtures")
        self.assertEqual(process.returncode, 0, process.stderr)
        acl = storage.security(self.path)
        self.assertIsNotNone(acl)
        self.assert_failure(lambda: storage.replace(storage.load(self.path), self.after), "unsupported_metadata")
        self.assertEqual(storage.security(self.path), acl)


if __name__ == "__main__":
    unittest.main()
