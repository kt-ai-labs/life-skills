"""Require nonempty correlated identities at the actual compaction barrier."""

from pathlib import Path
import sys
import unittest

REPO = Path(__file__).resolve().parents[7]
sys.path.insert(0, str(REPO / "plugins/general/agentic-execution/evals"))

from tests import test_semantic_transitions as fixture

c = fixture.c


class EmptyIdentitySession(fixture.Session):
    def request(self, method, params, **kwargs):
        result = super().request(method, params, **kwargs)
        if method == "thread/compact/start":
            for event in self.queue:
                fields = event["params"]
                if "turn" in fields:
                    fields["turn"]["id"] = ""
                if "turnId" in fields:
                    fields["turnId"] = ""
                if "item" in fields:
                    fields["item"]["id"] = ""
        return result


class IdentityRequirements(unittest.TestCase):
    def test_empty_compaction_identities_cannot_enable_injection(self):
        context = fixture.TransitionTests()
        context.setUp()
        try:
            trial, prepared = context.fixture("empty-identity")
            session = EmptyIdentitySession(trial)
            sequence = c.Sequence(trial, authorization={"authorized_by": "independent-synthetic-review"},
                                  clock=session.clock)
            with self.assertRaises(c.EvalKitError):
                sequence(session, prepared, {})
            self.assertNotIn("thread/inject_items", [call[0] for call in session.calls])
        finally:
            context.tearDown()


if __name__ == "__main__":
    unittest.main(verbosity=2)
