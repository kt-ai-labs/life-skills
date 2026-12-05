"""Simulated metadata boundaries and native macOS xattr replacement regressions."""

from dataclasses import replace as changed
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
from common import records, storage

POINTER = "- **Phase:** Definition\n- **Focus:** Fictional scope\n- **Next:** Read request\n"
AFTER = POINTER.replace("Read request", "Define fictional scope")


class SimulatedXattrTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="simulated-xattrs-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.security = self.enterContext(patch("common.storage.security", return_value=None))
        self.enterContext(patch("common.storage.sys.platform", "darwin"))
        self.target_attrs, self.temp_attrs = [], []
        self.target_provenance, self.temp_provenance = None, None
        self.enterContext(patch("common.storage.extended_attributes", side_effect=self.attributes))
        self.provenance = self.enterContext(patch("common.storage.provenance", side_effect=self.attribution))
        replace = os.replace
        def publish(source, destination):
            replace(source, destination)
            self.target_provenance = self.temp_provenance
        self.enterContext(patch("common.storage.os.replace", side_effect=publish))
        records.initialize(self.root, "ledger", POINTER)
        records.add(self.root, "ledger", "Fictional event", "Synthetic history.\n",
                    {"Time": "2026-12-04 12:00:00Z", "Time Basis": "captured"})
        self.path = self.root / "task-ledger.md"
        self.path.chmod(0o640)
        self.before = self.path.read_bytes()

    def attributes(self, path):
        return self.temp_attrs if Path(path).name.startswith(".ae-") else self.target_attrs

    def attribution(self, path, create=None):
        field = "temp_provenance" if Path(path).name.startswith(".ae-") else "target_provenance"
        if create is not None:
            self.assertIsNone(getattr(self, field), "preservation must not overwrite attribution")
            setattr(self, field, create)
        return getattr(self, field)

    def assert_not_written(self, action, code):
        with self.assertRaises(storage.RecordError) as error:
            action()
        self.assertEqual((error.exception.code, error.exception.write_state), (code, "not_written"))
        self.assertEqual(self.path.read_bytes(), self.before)
        self.assertEqual(list(self.root.glob(".ae-*")), [])

    def test_provenance_on_original_temporary_and_both_preserves_records_and_permissions(self):
        original = self.path.stat()
        for name in ("com.apple.provenance", b"com.apple.provenance"):
            for target, temporary in ((True, False), (False, True), (True, True)):
                with self.subTest(name=name, target=target, temporary=temporary):
                    self.path.write_bytes(self.before)
                    self.target_attrs = [name] if target else []
                    self.temp_attrs = [name] if temporary else []
                    self.target_provenance = b"original attribution" if target else None
                    self.temp_provenance = b"new attribution" if temporary else None
                    expected = self.temp_provenance if temporary else self.target_provenance
                    with patch("common.storage.os.replace", wraps=os.replace) as operation:
                        receipt = records.set_pointer(self.root, AFTER)
                    self.assertEqual(operation.call_count, 1)
                    self.assertEqual(receipt["status"], "updated")
                    self.assertTrue(receipt["verification"]["read_back_matched"])
                    self.assertTrue(receipt["verification"]["history_bytes_preserved"])
                    self.assertEqual(self.path.read_bytes().split(b"## Events", 1)[1],
                                     self.before.split(b"## Events", 1)[1])
                    current = self.path.stat()
                    self.assertEqual((current.st_mode, current.st_uid, current.st_gid),
                                     (original.st_mode, original.st_uid, original.st_gid))
                    self.assertEqual(list(self.root.glob(".ae-*")), [])
                    self.assertEqual(self.target_provenance, expected)

    def test_other_metadata_is_rejected_even_alongside_provenance(self):
        names = ("com.apple.quarantine", "com.apple.ResourceFork", "com.apple.FinderInfo",
                 "com.apple.security.synthetic", "security.selinux", "system.posix_acl_access",
                 "org.life-skills.synthetic")
        for name in names:
            for encoded in (name, name.encode()):
                for temporary in (False, True):
                    with self.subTest(name=encoded, temporary=temporary):
                        self.target_attrs = ["com.apple.provenance"]
                        self.temp_attrs = [b"com.apple.provenance"]
                        (self.temp_attrs if temporary else self.target_attrs).append(encoded)
                        self.assert_not_written(lambda: records.set_pointer(self.root, AFTER),
                                                "unsupported_metadata")

    def test_provenance_exception_is_exact_and_macos_only(self):
        for name in ("com.apple.provenance.extra", "com.apple.provenance#N", "COM.APPLE.PROVENANCE"):
            with self.subTest(name=name):
                self.target_attrs = [name]
                self.assert_not_written(lambda: records.set_pointer(self.root, AFTER), "unsupported_metadata")
        for platform in ("linux", "win32"):
            for name in ("com.apple.provenance", b"com.apple.provenance"):
                with self.subTest(platform=platform, name=name), patch("common.storage.sys.platform", platform):
                    self.target_attrs = [name]
                    self.assert_not_written(lambda: records.set_pointer(self.root, AFTER), "unsupported_metadata")

    def test_provenance_does_not_relax_acl_checks(self):
        self.target_attrs = self.temp_attrs = ["com.apple.provenance"]
        self.security.side_effect = lambda path: b"different ACL" if Path(path).name.startswith(".ae-") else None
        self.assert_not_written(lambda: records.set_pointer(self.root, AFTER), "unsupported_metadata")
        self.security.side_effect = None
        snapshot = storage.load(self.path)
        self.security.return_value = b"changed ACL"
        self.assert_not_written(lambda: storage.replace(snapshot, b"unwanted\n"), "conflict")

    def test_provenance_does_not_relax_owner_mode_or_file_flag_checks(self):
        self.target_attrs = self.temp_attrs = ["com.apple.provenance"]
        snapshot = storage.load(self.path)
        info = snapshot.info
        for changes, code in (({"st_uid": info.st_uid + 1}, "unsupported_metadata"),
                              ({"st_flags": 1}, "unsupported_metadata"),
                              ({"st_mode": info.st_mode & ~0o222}, "unsafe_target"),
                              ({"st_mode": info.st_mode | 0o4000}, "unsupported_metadata")):
            with self.subTest(changes=changes):
                candidate = SimpleNamespace(st_mode=info.st_mode, st_uid=info.st_uid, st_gid=info.st_gid, st_flags=0)
                candidate.__dict__.update(changes)
                self.assert_not_written(lambda: storage.replace(changed(snapshot, info=candidate), b"unwanted\n"), code)

    def test_provenance_does_not_relax_content_inode_or_mode_conflict_checks(self):
        self.target_attrs = self.temp_attrs = ["com.apple.provenance"]
        for kind in ("content", "inode", "mode"):
            with self.subTest(kind=kind):
                snapshot = storage.load(self.path)
                if kind == "content":
                    self.path.write_bytes(self.before + b"Concurrent edit.\n")
                elif kind == "inode":
                    self.path.rename(self.root / "old-ledger.md")
                    self.path.write_bytes(self.before)
                else:
                    self.path.chmod(0o600)
                concurrent = self.path.read_bytes()
                with patch("common.storage.os.replace", wraps=os.replace) as operation:
                    with self.assertRaises(storage.RecordError) as error:
                        storage.replace(snapshot, b"unwanted\n")
                self.assertEqual((error.exception.code, error.exception.write_state), ("conflict", "not_written"))
                operation.assert_not_called()
                self.assertEqual(self.path.read_bytes(), concurrent)
                self.assertEqual(list(self.root.glob(".ae-*")), [])
                self.path.write_bytes(self.before)
                self.path.chmod(0o640)

    def test_provenance_keeps_pre_replace_and_uncertain_failure_states(self):
        self.target_attrs = self.temp_attrs = ["com.apple.provenance"]
        with patch("common.storage.os.fsync", side_effect=OSError("synthetic fsync failure")):
            self.assert_not_written(lambda: records.set_pointer(self.root, AFTER), "io_error")
        with patch("common.storage.os.replace", side_effect=OSError("synthetic replacement failure")) as operation:
            with self.assertRaises(storage.RecordError) as error:
                records.set_pointer(self.root, AFTER)
        self.assertEqual(operation.call_count, 1)
        self.assertEqual(error.exception.write_state, "uncertain")
        self.assertEqual(self.path.read_bytes(), self.before)
        self.assertEqual(list(self.root.glob(".ae-*")), [])

    def test_preservation_failure_leaves_original_content_and_attribution(self):
        self.target_attrs = ["com.apple.provenance"]
        self.target_provenance = b"original attribution"
        for failure in ("read", "create", "readback"):
            def fail(path, create=None):
                if failure == "read" or (failure == "create" and create is not None):
                    raise storage.RecordError("synthetic provenance failure", "unsupported_metadata")
                return b"wrong value" if create is not None else self.attribution(path)
            with self.subTest(failure=failure), patch("common.storage.provenance", side_effect=fail):
                self.assert_not_written(lambda: records.set_pointer(self.root, AFTER), "unsupported_metadata")
            self.assertEqual(self.target_provenance, b"original attribution")

    def test_changed_attribution_before_publication_is_a_conflict(self):
        fsync = os.fsync
        for field in ("target_provenance", "temp_provenance"):
            self.target_provenance = self.temp_provenance = b"initial attribution"
            def change(fd):
                fsync(fd)
                setattr(self, field, b"concurrent attribution")
            with self.subTest(field=field), patch("common.storage.os.fsync", side_effect=change):
                self.assert_not_written(lambda: records.set_pointer(self.root, AFTER), "conflict")

    def test_attribution_assigned_by_own_open_or_chmod_is_retained(self):
        open_file, chmod = os.open, os.chmod
        for assignment in ("original-open", "temporary-chmod"):
            self.path.write_bytes(self.before)
            self.target_provenance, self.temp_provenance = b"original attribution", None
            self.target_attrs, self.temp_attrs = ["com.apple.provenance"], []
            def open_and_assign(path, flags, *args, **kwargs):
                fd = open_file(path, flags, *args, **kwargs)
                if assignment == "original-open" and Path(path) == self.path and flags & os.O_RDWR:
                    self.target_provenance = b"new writer attribution"
                return fd
            def chmod_and_assign(path, mode):
                chmod(path, mode)
                if assignment == "temporary-chmod" and Path(path).name.startswith(".ae-"):
                    self.temp_provenance = b"new writer attribution"
            with self.subTest(assignment=assignment), patch("common.storage.os.open", side_effect=open_and_assign), \
                    patch("common.storage.os.chmod", side_effect=chmod_and_assign):
                receipt = records.set_pointer(self.root, AFTER)
            self.assertTrue(receipt["verification"]["read_back_matched"])
            self.assertEqual(self.target_provenance, b"new writer attribution")
            self.assertEqual(list(self.root.glob(".ae-*")), [])

    def test_postpublication_attribution_mismatch_is_uncertain_without_retry(self):
        replace = os.replace
        def change(source, destination):
            replace(source, destination)
            self.target_provenance = b"concurrent attribution"
        with patch("common.storage.os.replace", side_effect=change) as operation:
            with self.assertRaises(storage.RecordError) as error:
                records.set_pointer(self.root, AFTER)
        self.assertEqual(operation.call_count, 1)
        self.assertEqual((error.exception.code, error.exception.write_state), ("conflict", "uncertain"))
        self.assertIn(b"Define fictional scope", self.path.read_bytes())
        self.assertEqual(list(self.root.glob(".ae-*")), [])


@unittest.skipUnless(sys.platform == "darwin", "requires native macOS xattr APIs")
class NativeProvenanceTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="native-provenance-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        records.initialize(self.root, "ledger", POINTER)
        self.path = self.root / "task-ledger.md"
        self.native_attributes = storage.extended_attributes

    def attach_provenance(self, path, value="0100000000000000000000"):
        # Synthetic bytes on a real inode, not a claim of OS-generated provenance.
        process = subprocess.run(["/usr/bin/xattr", "-wx", "com.apple.provenance",
                                  value, str(path)], capture_output=True)
        if process.returncode and b"Operation not permitted" in process.stderr:
            self.skipTest("OS disallows attaching synthetic provenance; no security bypass attempted")
        self.assertEqual(process.returncode, 0, process.stderr)
        self.assertIn("com.apple.provenance", [os.fsdecode(name) for name in self.native_attributes(path)])

    def native_value(self, path):
        process = subprocess.run(["/usr/bin/xattr", "-px", "com.apple.provenance", str(path)],
                                 capture_output=True, check=True)
        return bytes.fromhex(process.stdout.decode())

    def test_native_provenance_original_through_pointer_cli(self):
        self.attach_provenance(self.path)
        before = self.path.stat()
        process = subprocess.run([sys.executable, str(SCRIPTS / "ledger/pointer-set.py"), str(self.root)],
                                 input=AFTER.encode(), capture_output=True)
        self.assertEqual(process.returncode, 0, process.stdout + process.stderr)
        receipt = json.loads(process.stdout)
        self.assertTrue(receipt["verification"]["read_back_matched"])
        self.assertIn(b"Define fictional scope", self.path.read_bytes())
        after = self.path.stat()
        self.assertEqual((after.st_mode, after.st_uid, after.st_gid), (before.st_mode, before.st_uid, before.st_gid))
        self.assertEqual(list(self.root.glob(".ae-*")), [])
        self.assertEqual(self.native_value(self.path), bytes.fromhex("0100000000000000000000"))

    def test_native_provenance_on_temporary_replacement(self):
        inspect = storage.extended_attributes
        seen = []
        def attach_and_inspect(path):
            if Path(path).name.startswith(".ae-"):
                self.attach_provenance(path)
                seen.append(path)
            return inspect(path)
        with patch("common.storage.extended_attributes", side_effect=attach_and_inspect):
            receipt = records.set_pointer(self.root, AFTER)
        self.assertEqual(len(seen), 1)
        self.assertTrue(receipt["verification"]["read_back_matched"])
        self.assertIn(b"Define fictional scope", self.path.read_bytes())
        self.assertEqual(self.native_value(self.path), bytes.fromhex("0100000000000000000000"))
        self.assertEqual(list(self.root.glob(".ae-*")), [])

    def test_native_new_temporary_attribution_is_not_overwritten(self):
        self.attach_provenance(self.path)
        inspect = storage.extended_attributes
        def attach_and_inspect(path):
            if Path(path).name.startswith(".ae-"):
                self.attach_provenance(path, "0200000000000000000000")
            return inspect(path)
        with patch("common.storage.extended_attributes", side_effect=attach_and_inspect):
            receipt = records.set_pointer(self.root, AFTER)
        self.assertTrue(receipt["verification"]["read_back_matched"])
        self.assertEqual(self.native_value(self.path), bytes.fromhex("0200000000000000000000"))
        self.assertEqual(list(self.root.glob(".ae-*")), [])

    def test_native_create_flag_never_overwrites_existing_attribution(self):
        self.attach_provenance(self.path)
        with self.assertRaises(storage.RecordError) as error:
            storage.provenance(self.path, create=bytes.fromhex("0200000000000000000000"))
        self.assertEqual(error.exception.code, "unsupported_metadata")
        self.assertEqual(self.native_value(self.path), bytes.fromhex("0100000000000000000000"))

    def test_native_empty_attribute_is_preserved_not_treated_as_absent(self):
        self.attach_provenance(self.path, "")
        records.set_pointer(self.root, AFTER)
        self.assertEqual(self.native_value(self.path), b"")
        self.assertEqual(list(self.root.glob(".ae-*")), [])


if __name__ == "__main__":
    unittest.main()
