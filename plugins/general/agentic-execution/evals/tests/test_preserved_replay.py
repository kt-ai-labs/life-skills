"""Optional replay of preserved private evidence. Skipped unless AE_REPLAY_CONFIG names a local replay config.

The configuration (paths to protected preserved evidence) is local and Git-ignored; nothing about it is
tracked. This test is read-only on the evidence and writes to a temporary directory.
"""
import os
import tempfile
import unittest
from pathlib import Path

from evalkit import replay


@unittest.skipUnless(os.environ.get("AE_REPLAY_CONFIG"), "set AE_REPLAY_CONFIG to a local replay config to replay preserved evidence")
class PreservedReplay(unittest.TestCase):
    def test_published_measurements_are_reproduced(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = replay.replay(Path(os.environ["AE_REPLAY_CONFIG"]), Path(tmp) / "out")
        self.assertTrue(r["published_targets"], "the replay config names no published targets")
        for alias, e in r["conditions"].items():
            self.assertEqual(e["problems"], [], alias)
        # strict basis: no unexplained difference and no published measure, context or condition left unreproduced
        self.assertEqual(r["discrepancies"], [])
        self.assertTrue(r["passed"], r["tally"])
        for w in r["controller"] or []:
            self.assertIn(w["status"], ("match", "derived_reconciliation", "documented_coverage_limitation", "not_covered_by_preserved_index"))
            if w["status"] in ("derived_reconciliation", "documented_coverage_limitation"):
                self.assertTrue(w["explanation"])
        # exact reproduction, derived reconciliation and evidence limitations stay distinguishable
        rb = r["reproduction"]
        self.assertEqual(rb["failing"], {})
        if rb["derived_reconciliations"] or rb["documented_coverage_limitations"] or rb["not_covered_by_preserved_index"]:
            self.assertFalse(rb["complete_reproduction_of_published_targets"])

if __name__ == "__main__":
    unittest.main()
