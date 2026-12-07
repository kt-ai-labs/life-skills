"""Synthetic xattr fixtures; native filesystem coverage is platform-specific."""

from contextlib import ExitStack
import errno
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
from common import records, storage

POINTER = "- **Phase:** Definition\n- **Focus:** Fictional scope\n- **Next:** Read request\n"
AFTER = POINTER.replace("Read request", "Define fictional scope")
ATTRS = {"org.life-skills.synthetic": b"fictional", "com.apple.provenance": b"\x01" * 11,
         "com.apple.lastuseddate#PS": b"\x00" * 16}


class XattrFixture(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="synthetic-xattrs-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        records.initialize(self.root, "ledger", POINTER)
        records.add(self.root, "ledger", "Fictional event", "Synthetic history.\n",
                    {"Time": "2026-12-04 12:00:00Z", "Time Basis": "captured"})
        self.path = self.root / "task-ledger.md"
        self.path.chmod(0o640)
        self.before = self.path.read_bytes()

    def verify_receipt(self, receipt):
        self.assertEqual(receipt["status"], "updated")
        self.assertTrue(receipt["verification"]["read_back_matched"])
        self.assertTrue(receipt["verification"]["history_bytes_preserved"])
        self.assertIn(b"Define fictional scope", self.path.read_bytes())
        self.assertEqual(self.path.read_bytes().split(b"## Events", 1)[1],
                         self.before.split(b"## Events", 1)[1])
        self.assertEqual(self.path.stat().st_mode & 0o777, 0o640)
        self.assertEqual(list(self.root.glob(".ae-*")), [])


class SimulatedXattrTests(XattrFixture):
    def test_arbitrary_original_and_temporary_attrs_are_never_inspected_or_copied(self):
        mkstemp, replace = tempfile.mkstemp, os.replace
        for attrs in ({"org.life-skills.synthetic": b"fictional"}, ATTRS):
            for on_target, on_temporary in ((True, False), (False, True), (True, True)):
                with self.subTest(attrs=tuple(attrs), target=on_target, temporary=on_temporary):
                    self.path.write_bytes(self.before)
                    metadata = {self.path: dict(attrs) if on_target else {}}
                    def prepare(*args, **kwargs):
                        fd, name = mkstemp(*args, **kwargs)
                        metadata[Path(name)] = dict(attrs) if on_temporary else {}
                        return fd, name
                    def publish(source, destination):
                        self.assertEqual(metadata[source], dict(attrs) if on_temporary else {})
                        replace(source, destination)
                        metadata[destination] = metadata.pop(source)
                    with ExitStack() as stack:
                        stack.enter_context(patch("common.storage.security", return_value=None))
                        stack.enter_context(patch("common.storage.tempfile.mkstemp", side_effect=prepare))
                        operation = stack.enter_context(patch("common.storage.os.replace", side_effect=publish))
                        for api in ("listxattr", "getxattr", "setxattr", "removexattr"):
                            stack.enter_context(patch.object(os, api, create=True,
                                side_effect=AssertionError("xattr API is outside the writer contract")))
                        receipt = records.set_pointer(self.root, AFTER)
                    self.assertEqual(operation.call_count, 1)
                    self.verify_receipt(receipt)


@unittest.skipUnless(sys.platform in ("darwin", "linux"), "requires native macOS or Linux xattrs")
class NativeXattrTests(XattrFixture):
    def attach(self, path, attrs):
        for name, value in attrs.items():
            if sys.platform == "darwin":
                process = subprocess.run(["/usr/bin/xattr", "-wx", name, value.hex(), str(path)],
                                         capture_output=True)
                if process.returncode and any(message in process.stderr for message in
                        (b"Operation not permitted", b"Operation not supported")):
                    self.skipTest("filesystem/OS denies synthetic xattr; no security bypass attempted")
                self.assertEqual(process.returncode, 0, process.stderr)
                actual = subprocess.run(["/usr/bin/xattr", "-px", name, str(path)],
                                        capture_output=True, check=True)
                self.assertEqual(bytes.fromhex(actual.stdout.decode()), value)
            else:
                try:
                    os.setxattr(path, name, value)
                except OSError as exc:
                    if exc.errno in (errno.EPERM, errno.ENOTSUP):
                        self.skipTest("filesystem/OS denies synthetic xattr; no security bypass attempted")
                    raise
                self.assertEqual(os.getxattr(path, name), value)

    def fixtures(self):
        if sys.platform == "darwin":
            return ({"org.life-skills.synthetic": b"fictional"},
                    {name: value for name, value in ATTRS.items() if name.startswith("com.apple.")},
                    ATTRS)
        return ({"user.life-skills.synthetic": b"fictional"},
                {"user.life-skills.synthetic": b"fictional", "user.life-skills.second": b"another"})

    def test_native_original_attrs_through_pointer_cli(self):
        for attrs in self.fixtures():
            with self.subTest(attrs=tuple(attrs)):
                self.path.write_bytes(self.before)
                self.attach(self.path, attrs)
                original = self.path.stat()
                process = subprocess.run([sys.executable, str(SCRIPTS / "ledger/pointer-set.py"), str(self.root)],
                                         input=AFTER.encode(), capture_output=True)
                self.assertEqual(process.returncode, 0, process.stdout + process.stderr)
                self.verify_receipt(json.loads(process.stdout))
                current = self.path.stat()
                self.assertNotEqual(original.st_ino, current.st_ino)
                self.assertEqual((current.st_mode, current.st_uid, current.st_gid),
                                 (original.st_mode, original.st_uid, original.st_gid))

    def test_native_temporary_attrs_do_not_block_replacement(self):
        mkstemp = tempfile.mkstemp
        for attrs in self.fixtures():
            with self.subTest(attrs=tuple(attrs)):
                self.path.write_bytes(self.before)
                def attach_temporary(*args, **kwargs):
                    fd, name = mkstemp(*args, **kwargs)
                    try:
                        self.attach(name, attrs)
                    except BaseException:
                        os.close(fd)
                        Path(name).unlink()
                        raise
                    return fd, name
                with patch("common.storage.tempfile.mkstemp", side_effect=attach_temporary):
                    self.verify_receipt(records.set_pointer(self.root, AFTER))

    def test_native_append_preserves_existing_inode_and_history(self):
        attrs = self.fixtures()[-1]
        self.attach(self.path, attrs)
        original = self.path.stat()
        receipt = records.add(self.root, "ledger", "Fictional later event", "Another synthetic event.\n",
                              {"Time": "2026-12-04 12:00:01Z", "Time Basis": "captured"})
        self.assertTrue(receipt["verification"]["history_bytes_preserved"])
        self.assertTrue(self.path.read_bytes().startswith(self.before))
        current = self.path.stat()
        self.assertEqual((current.st_ino, current.st_mode, current.st_uid, current.st_gid),
                         (original.st_ino, original.st_mode, original.st_uid, original.st_gid))
        self.assertEqual(receipt["record"]["id"], "LE002")

    def test_native_attr_changes_during_preparation_are_not_content_conflicts(self):
        fsync = os.fsync
        attrs = self.fixtures()[-1]
        def change_attributes(fd):
            fsync(fd)
            self.attach(self.path, attrs)
            temporary, = self.root.glob(".ae-*")
            self.attach(temporary, attrs)
        with patch("common.storage.os.fsync", side_effect=change_attributes):
            self.verify_receipt(records.set_pointer(self.root, AFTER))


if __name__ == "__main__":
    unittest.main()
