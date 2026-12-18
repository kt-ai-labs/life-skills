"""Synthetic original-response fidelity and bounded persistence failures."""

import importlib.util
import io
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
from common import storage
from common.cli import execute

spec = importlib.util.spec_from_file_location("review_write", SCRIPTS / "review/write.py")
review = importlib.util.module_from_spec(spec)
spec.loader.exec_module(review)

RESPONSE = b"# Fictional review\n\nScope: fixture v1.\nDecision: SYNTHETIC-NOT-ACCEPTANCE\n"


class ReviewWriteTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="review write ")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.path = self.root / "B01-planning-r01.md"
        self.input_path = self.root / "fictional-input.md"
        self.input_path.write_bytes(b"Unchanged reviewed input.\n")

    def command(self, *args, data=RESPONSE, expected=0):
        result = subprocess.run([sys.executable, str(SCRIPTS / "review/write.py"), *map(str, args)],
                                input=data, capture_output=True, cwd=self.root)
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        self.assertFalse(result.stderr)
        return json.loads(result.stdout)

    def test_only_path_is_required_and_receipt_does_not_duplicate_response(self):
        receipt = self.command(self.path.name)
        self.assertEqual(receipt, {"status": "created", "operation": "write", "artifact": self.path.name,
                                  "bytes": len(RESPONSE), "sha256": storage.digest(RESPONSE),
                                  "verification": {"read_back_matched": True}})
        self.assertEqual(self.path.read_bytes(), RESPONSE)
        self.assertEqual(self.input_path.read_bytes(), b"Unchanged reviewed input.\n")
        self.assertEqual(set(self.root.iterdir()), {self.path, self.input_path})

    def test_arbitrary_markdown_unicode_and_line_endings_are_not_rewritten(self):
        for index, data in enumerate((RESPONSE.replace(b"\n", b"\r\n"),
                b"# Review\n\nHard break.  \n\n```markdown\n## literal\n```\n",
                "# Review\n\nQuotes: 'x', \"y\"; unicode: \u00e9 \u2014 \u4e2d\n".encode(),
                b"\xef\xbb\xbf# Review\r\nMixed line ending.\nNo final newline",
                b"Review\n======\n\n<!-- literal comment -->\n")):
            path = self.root / f"round-{index}.md"
            receipt = self.command(path, data=data)
            self.assertEqual(path.read_bytes(), data)
            self.assertEqual(receipt["sha256"], storage.digest(data))

    def test_empty_whitespace_and_invalid_utf8_fail_before_creation(self):
        for data in (b"", b" \t\r\n", b"\xff", b"# Review\n\xff"):
            receipt = self.command(self.path, data=data, expected=1)
            self.assertEqual(receipt["error"]["write_state"], "not_written")
            self.assertFalse(self.path.exists())

    def test_existing_complete_empty_and_partial_outputs_are_never_overwritten(self):
        for data in (RESPONSE, b"", b"# Partial review"):
            self.path.write_bytes(data)
            receipt = self.command(self.path, expected=1)
            self.assertEqual(receipt["error"]["write_state"], "not_written")
            self.assertEqual(self.path.read_bytes(), data)
            self.path.unlink()

    def test_existing_linked_directory_and_readonly_destinations_are_not_changed(self):
        for make in (lambda: self.path.symlink_to(self.input_path),
                     lambda: os.link(self.input_path, self.path), lambda: self.path.mkdir()):
            make()
            self.command(self.path, expected=1)
            self.assertEqual(self.input_path.read_bytes(), b"Unchanged reviewed input.\n")
            if self.path.is_dir():
                self.path.rmdir()
            else:
                self.path.unlink()
        self.path.write_bytes(RESPONSE)
        self.path.chmod(0o400)
        self.addCleanup(self.path.chmod, 0o600)
        self.command(self.path, expected=1)
        self.assertEqual(self.path.read_bytes(), RESPONSE)

    def test_missing_parent_and_arguments_do_not_create_anything(self):
        receipt = self.command(self.root / "absent/round.md", expected=1)
        self.assertEqual(receipt["error"]["write_state"], "not_written")
        self.assertFalse((self.root / "absent").exists())
        for args in ((), (self.path, "--decision", "accepted"), (self.path, self.input_path)):
            receipt = self.command(*args, expected=1)
            self.assertEqual(receipt["error"]["code"], "invalid_arguments")
        self.assertEqual(list(self.root.iterdir()), [self.input_path])

    def test_failure_after_write_retains_original_and_reports_uncertainty(self):
        output = io.BytesIO()
        with patch("common.storage.os.fsync", side_effect=OSError("injected interruption")), patch("common.cli.sys.stdout") as stdout:
            stdout.buffer = output
            self.assertEqual(execute("write", lambda: review.write(self.path, RESPONSE)), 1)
        result = json.loads(output.getvalue())
        self.assertEqual(result["artifact"], str(self.path))
        self.assertEqual(result["error"]["write_state"], "uncertain")
        self.assertNotIn("verification", result)
        self.assertEqual(self.path.read_bytes(), RESPONSE)
        self.command(self.path, expected=1)
        self.assertEqual(self.path.read_bytes(), RESPONSE)

    def test_readback_failure_never_returns_a_verified_receipt(self):
        with patch("common.storage.check", side_effect=storage.RecordError("injected mismatch", "conflict")):
            with self.assertRaises(storage.RecordError) as raised:
                review.write(self.path, RESPONSE)
        self.assertEqual(raised.exception.write_state, "uncertain")
        self.assertEqual(self.path.read_bytes(), RESPONSE)

    def test_partial_write_is_retained_without_automatic_repair(self):
        original_fdopen = os.fdopen
        class ShortWriter:
            def __init__(self, stream):
                self.stream = stream
            def __enter__(self):
                return self
            def __exit__(self, *args):
                self.stream.close()
            def fileno(self):
                return self.stream.fileno()
            def write(self, data):
                return self.stream.write(data[:9])
        with patch("common.storage.os.fdopen", side_effect=lambda *args, **kwargs: ShortWriter(original_fdopen(*args, **kwargs))):
            with self.assertRaises(storage.RecordError) as raised:
                review.write(self.path, RESPONSE)
        self.assertEqual(raised.exception.write_state, "uncertain")
        self.assertEqual(self.path.read_bytes(), RESPONSE[:9])
        self.command(self.path, expected=1)
        self.assertEqual(self.path.read_bytes(), RESPONSE[:9])

    def test_original_can_be_read_after_writer_process_exits_without_native_agent_state(self):
        receipt = self.command(self.path)
        read = subprocess.run([sys.executable, "-c", "import pathlib,sys; sys.stdout.buffer.write(pathlib.Path(sys.argv[1]).read_bytes())", str(self.path)],
                              capture_output=True, check=True)
        self.assertEqual(read.stdout, RESPONSE)
        self.assertEqual(storage.digest(read.stdout), receipt["sha256"])

    @unittest.skipUnless(sys.platform == "darwin", "actual macOS/zsh; Windows route unverified")
    def test_actual_zsh_literal_stdin_and_unicode_destination(self):
        path = self.root / "fictional space \u00e9.md"
        sentinel = self.root / "not-created"
        text = f"# Review\n\nLiteral $(touch {sentinel}), `touch {sentinel}`, $VALUE and \\path.\n"
        args = [sys.executable, str(SCRIPTS / "review/write.py"), str(path)]
        process = subprocess.run(["/bin/zsh", "-f", "-c", shlex.join(args) + " <<'REVIEW'\n" + text + "REVIEW\n"],
                                 capture_output=True, cwd=self.root)
        self.assertEqual(process.returncode, 0, process.stdout + process.stderr)
        self.assertFalse(sentinel.exists())
        self.assertEqual(path.read_bytes(), text.encode())


if __name__ == "__main__":
    unittest.main()
