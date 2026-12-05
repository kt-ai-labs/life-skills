import hashlib
import os
import stat
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import markdown_records as m


class RecordsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "records.md"

    def init(self, kind, nl=b"\n"):
        self.path.write_bytes((m.TITLES[kind] + "\n\n" + m.KINDS[kind][1] + "\n").encode().replace(b"\n", nl))

    def decision(self, kind="human", body="Actor: human; scope: Plan A; approved.", **kwargs):
        opts = dict(time_kind="captured", timestamp="2026-01-15 09:00:00Z")
        opts.update(kwargs)
        return m.add(self.path, kind, "Decision", body, **opts)

    def test_append_decisions_both_kinds(self):
        for kind, prefix in (("human", "HD"), ("agentic", "AD")):
            self.init(kind)
            before = self.path.read_bytes()
            self.assertEqual(self.decision(kind), prefix + "001")
            first = self.path.read_bytes()
            self.assertTrue(first.startswith(before))
            self.assertEqual(self.decision(kind, "Revokes " + prefix + "001"), prefix + "002")
            self.assertTrue(self.path.read_bytes().startswith(first))

    def test_timing_modes(self):
        self.init("human")
        self.decision(time_kind="historical", timestamp="unknown", reason="historical source unavailable")
        self.decision(time_kind="observed")
        self.decision(time_kind="now", timestamp=None)
        self.assertIn(b"(observed)", self.path.read_bytes())
        self.assertIn(b"unknown; timing note:", self.path.read_bytes())
        for kwargs in (dict(timestamp="2026-02-30 09:00:00Z"), dict(timestamp="unknown"), dict(time_kind="historical", timestamp="2026-01"), dict(time_kind="now")):
            before = self.path.read_bytes()
            with self.assertRaises(ValueError):
                self.decision(**kwargs)
            self.assertEqual(before, self.path.read_bytes())

    def test_wrong_kind_and_missing(self):
        with self.assertRaises(FileNotFoundError):
            self.decision()
        self.init("agentic")
        with self.assertRaises(ValueError):
            self.decision()

    def test_reject_injected_headers_and_empty_body(self):
        self.init("human")
        for body in ("", "### HD002 — fake\ntext", "```\n### HD002 — fake\n```", "> ### HD002 — fake", "- ### HD002 — fake", "- - ### HD002 — fake", "- ```\nbody", "Title\n---"):
            before = self.path.read_bytes()
            with self.assertRaises(ValueError):
                self.decision(body=body)
            self.assertEqual(before, self.path.read_bytes())

    def test_corrupt_history(self):
        self.init("human")
        self.decision()
        first = self.path.read_bytes()
        row = first[first.index(b"### HD001"):]
        for data in (first[:-1], first + row, first + row.replace(b"HD001", b"HD003"), first.replace(b"## Decisions", b"## Old")):
            self.path.write_bytes(data)
            with self.assertRaises(ValueError):
                self.decision()
            self.assertEqual(data, self.path.read_bytes())

    def test_id_extension_and_references(self):
        self.init("agentic")
        self.decision("agentic", "References AD9999; not its identity.")
        self.path.write_bytes(self.path.read_bytes().replace(b"### AD001", b"### AD999"))
        self.assertEqual(self.decision("agentic"), "AD1000")

    def test_risk_update_preserves_other_bytes(self):
        for nl in (b"\n", b"\r\n"):
            self.init("risk", nl)
            for i in range(3):
                self.assertEqual(m.add(self.path, "risk", f"Risk {i}", "Status: active\n\nScope: O01."), f"RT{i+1:03d}")
            before = self.path.read_bytes()
            _, records, _ = m.parse(before, "risk")
            start, end, _ = records["RT002"]
            new = m.update(self.path, "RT002", "Revised", "Status: resolved.", m.digest(before))
            after = self.path.read_bytes()
            self.assertEqual(after, before[:start] + m.record("RT002", "Revised", "Status: resolved.", nl) + before[end:])
            self.assertEqual(new, hashlib.sha256(after).hexdigest())
            with self.assertRaises(ValueError):
                m.update(self.path, "RT002", "Stale", "Status: active", m.digest(before))
            self.assertEqual(after, self.path.read_bytes())

    def test_unknown_id_and_conflicting_change(self):
        self.init("risk")
        m.add(self.path, "risk", "Risk", "Body")
        before = self.path.read_bytes()
        with self.assertRaises(ValueError):
            m.update(self.path, "RT002", "Risk", "Body", m.digest(before))
        with patch.object(m, "replace", side_effect=ValueError("conflict")):
            with self.assertRaises(ValueError):
                m.update(self.path, "RT001", "Changed", "Body", m.digest(before))
        self.assertEqual(before, self.path.read_bytes())

    def test_replace_failure_cleans_temp(self):
        self.init("risk")
        m.add(self.path, "risk", "Risk", "Body")
        before = self.path.read_bytes()
        with patch.object(m.os, "replace", side_effect=OSError("failed")):
            with self.assertRaises(OSError):
                m.update(self.path, "RT001", "Changed", "Body", m.digest(before))
        self.assertEqual(before, self.path.read_bytes())
        self.assertEqual(list(self.path.parent.iterdir()), [self.path])

    def test_ambiguous_preamble_and_duplicate_time(self):
        for prefix in ("1. HD001 — legacy", "| HD001 | legacy |", "**HD001** — legacy"):
            data = ("# Human Decisions\n\n" + prefix + "\n\n## Decisions\n").encode()
            self.path.write_bytes(data)
            with self.assertRaises(ValueError):
                self.decision()
            self.assertEqual(self.path.read_bytes(), data)
        self.init("human")
        before = self.path.read_bytes()
        for body in ("Time: 2020-01-01 01:00:00Z\n\nBody", "Body\n \tcode", "Body\n Time: unknown"):
            with self.assertRaises(ValueError):
                self.decision(body=body)
            self.assertEqual(self.path.read_bytes(), before)

    def test_legacy_identifiers_in_structured_preamble(self):
        for kind, (prefix, marker) in m.KINDS.items():
            identity = prefix + "001"
            for preamble in (f"| Time | ID | Record |\n| --- | --- | --- |\n| 2026-01-15 | {identity} | Legacy |",
                             f"- - {identity} — Legacy", f"- `{identity}` — Legacy",
                             f"- [x] _{identity}_ — Legacy"):
                with self.subTest(kind=kind, preamble=preamble):
                    data = (m.TITLES[kind] + "\n\n" + preamble + "\n\n" + marker + "\n").encode()
                    self.path.write_bytes(data)
                    with self.assertRaises(ValueError):
                        m.add(self.path, kind, "New", "Body", "now")
                    self.assertEqual(self.path.read_bytes(), data)
            # A prose reference is not an authoritative record heading.
            self.path.write_text(m.TITLES[kind] + "\n\nSee " + prefix + "999 in another record.\n\n" + marker + "\n", encoding="utf-8")
            self.assertEqual(m.add(self.path, kind, "New", "Body", "now"), identity)

    def test_invalid_encoding_and_line_endings(self):
        self.init("human")
        before = self.path.read_bytes()
        for data in (before + b"\xff\n", before + b"\r\n", before + b"\rbroken\n"):
            self.path.write_bytes(data)
            with self.assertRaises(ValueError):
                self.decision()
            self.assertEqual(self.path.read_bytes(), data)
        self.path.write_bytes(before)
        for value in ("2026-01-15 0١:00:00Z", "２０２６-01-15 09:00:00Z"):
            with self.assertRaises(ValueError):
                self.decision(timestamp=value)
            self.assertEqual(self.path.read_bytes(), before)

    def test_readonly_and_mode_preservation(self):
        self.init("risk")
        m.add(self.path, "risk", "Risk", "Body")
        before = self.path.read_bytes()
        try:
            self.path.chmod(0o444)
            with self.assertRaises((OSError, ValueError)):
                m.update(self.path, "RT001", "Changed", "Body", m.digest(before))
            with self.assertRaises((OSError, ValueError)):
                m.add(self.path, "risk", "Another", "Body")
            self.assertEqual(self.path.read_bytes(), before)
        finally:
            self.path.chmod(0o600)
        mode = stat.S_IMODE(self.path.stat().st_mode)
        m.update(self.path, "RT001", "Changed", "Body", m.digest(before))
        self.assertEqual(stat.S_IMODE(self.path.stat().st_mode), mode)

    @unittest.skipUnless(hasattr(os, "listxattr"), "extended attributes not exposed")
    def test_extended_metadata_rejected(self):
        self.init("risk")
        m.add(self.path, "risk", "Risk", "Body")
        before = self.path.read_bytes()
        for target in (self.path.name, ".ae-"):
            with patch.object(m.os, "listxattr", side_effect=lambda path: ["user.test"] if path.name.startswith(target) else []):
                with self.assertRaises(ValueError):
                    m.update(self.path, "RT001", "Changed", "Body", m.digest(before))
            self.assertEqual(self.path.read_bytes(), before)
            self.assertEqual(list(self.path.parent.iterdir()), [self.path])

    def test_symlink_rejected(self):
        self.init("human")
        link = self.path.with_name("link.md")
        try:
            link.symlink_to(self.path)
        except (OSError, NotImplementedError) as exc:
            self.skipTest(str(exc))
        before = self.path.read_bytes()
        with self.assertRaises(ValueError):
            m.add(link, "human", "Decision", "Body", "now")
        self.assertEqual(self.path.read_bytes(), before)

    def test_hardlink_rejected(self):
        self.init("risk")
        m.add(self.path, "risk", "Risk", "Body")
        link = self.path.with_name("link.md")
        try:
            os.link(self.path, link)
        except (OSError, NotImplementedError) as exc:
            self.skipTest(str(exc))
        before = self.path.read_bytes()
        with self.assertRaises(ValueError):
            m.update(self.path, "RT001", "Changed", "Body", m.digest(before))
        self.assertEqual(link.read_bytes(), before)
        self.assertEqual(self.path.read_bytes(), before)

    def test_append_failure_may_leave_record(self):
        self.init("human")
        before = self.path.read_bytes()
        with patch.object(m.os, "fsync", side_effect=OSError("injected failure")):
            with self.assertRaises(OSError):
                self.decision()
        after = self.path.read_bytes()
        self.assertTrue(after.startswith(before))
        self.assertEqual(after.count(b"### HD001"), 1)
        self.assertEqual(m.parse(after, "human")[2], "HD002")

    def test_update_readback_detects_replacement(self):
        self.init("risk")
        m.add(self.path, "risk", "Risk", "Body")
        before = self.path.read_bytes()
        real_replace = os.replace
        backup = self.path.with_name("moved.md")
        def competing_replace(src, dst):
            real_replace(src, dst)
            real_replace(dst, backup)
            dst.write_bytes(backup.read_bytes())
        with patch.object(m.os, "replace", side_effect=competing_replace):
            with self.assertRaises(ValueError):
                m.update(self.path, "RT001", "Changed", "Body", m.digest(before))
        self.assertEqual(self.path.read_bytes(), backup.read_bytes())
        self.assertIn(b"Changed", self.path.read_bytes())

    def test_independent_byte_preservation_and_unicode_output(self):
        for nl in (b"\n", b"\r\n"):
            def enc(text):
                return text.encode("utf-8").replace(b"\n", nl)
            prefix = enc("# Risk Tripwires\n\nPreamble: café\n\n## Risks\n\n### RT001 — Erste\n\nStatus: active\n\n")
            selected = enc("### RT002 — 日本語\n\nBody: изменение\n")
            suffix = enc("\n\n### RT003 — Last\n\nBody: unchanged\n\n")
            before = prefix + selected + suffix
            self.path.write_bytes(before)
            result = subprocess.run([sys.executable, str(SCRIPTS / "risk-tripwires.py"), "get", str(self.path), "--id", "RT002"],
                                    env={**os.environ, "PYTHONIOENCODING": "cp1252"}, capture_output=True, check=True)
            self.assertEqual(result.stdout, ("SHA-256: " + m.digest(before) + "\n").encode() + selected)
            result = subprocess.run([sys.executable, str(SCRIPTS / "risk-tripwires.py"), "list", str(self.path)],
                                    env={**os.environ, "PYTHONIOENCODING": "cp1252"}, capture_output=True, check=True)
            self.assertIn("RT002 — 日本語".encode(), result.stdout)
            m.update(self.path, "RT002", "Neu", "Status: resolved", m.digest(before))
            self.assertEqual(self.path.read_bytes(), prefix + enc("### RT002 — Neu\n\nStatus: resolved\n") + suffix)

    def test_cli_roundtrip(self):
        content = self.path.with_name("body.md")
        content.write_text("Status: active", encoding="utf-8")
        self.init("risk")
        def cli(script, *args):
            return subprocess.run([sys.executable, str(SCRIPTS / script), *map(str, args)], capture_output=True, text=True, encoding="utf-8", check=True).stdout
        cli("risk-tripwires.py", "add", self.path, "--title", "Risk", "--content-file", content)
        self.assertIn("RT001", cli("risk-tripwires.py", "list", self.path))
        self.assertIn("Status: active", cli("risk-tripwires.py", "get", self.path, "--id", "RT001"))
        cli("risk-tripwires.py", "update", self.path, "--id", "RT001", "--title", "Revised", "--content-file", content, "--expected-sha256", m.digest(self.path.read_bytes()))
        self.init("human")
        self.assertIn("HD001", cli("decision-append.py", self.path, "--kind", "human", "--title", "Approval", "--content-file", content, "--time-kind", "captured", "--timestamp", "2026-01-15 09:00:00Z"))


if __name__ == "__main__":
    unittest.main()
