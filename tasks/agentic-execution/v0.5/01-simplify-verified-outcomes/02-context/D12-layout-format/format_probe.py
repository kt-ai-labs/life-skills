"""Bounded source-format feasibility, not behavioral or comparative evaluation."""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[6]
sys.path.insert(0, str(ROOT / ".agents/skills/agentic-execution/scripts"))
from common import documents, records
from common.storage import RecordError


def formatted(data):
    return subprocess.run(
        [str(ROOT / "node_modules/.bin/prettier"), "--parser", "markdown", "--prose-wrap", "always"],
        input=data, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True,
    ).stdout


history = b"""# Human Decisions

## Decisions

### HD001 | Fictional reviewer choice

- **Time:** 2026-01-01 00:00:00Z
- **Time Basis:** captured
- **Actor:** Human
- **Scope:** Fictional synthetic configuration only, with sufficiently long metadata to exercise wrapping without changing its meaning or record identity
- **Disposition:** Confirmed fictional choice

#### Decision

Fictional choice, not actual authority.

#### Basis

Synthetic format fixture.

### HD002 | Fictional replacement

- **Time:** 2026-01-01 00:01:00Z
- **Time Basis:** captured
- **Actor:** Human
- **Scope:** Same fictional whole choice
- **Disposition:** Fictional replacement
- **Supersedes:** HD001

#### Decision

Fictional complete replacement; relationship meaning is not computed here.

#### Basis

Synthetic format fixture.
"""
_, before, _ = records.parse(history, "human")
_, after, _ = records.parse(formatted(history), "human")
assert list(before) == list(after) == ["HD001", "HD002"]
assert all(before[key].fields == after[key].fields for key in before)
assert after["HD002"].fields["Supersedes"] == "HD001"

task = Path(__file__).resolve().parents[2]
for kind in ("brief", "plan"):
    original = (task / f"01-task/task-{kind}.md").read_bytes()
    navigation = b"## Objective Navigation\n\n- Contract and mechanics: O01, O02.\n- Coherence and verified handoff: O03, O04.\n\n"
    candidate = original.replace(b"## Objectives\n", navigation + b"## Objectives\n", 1)
    _, fields, units, _, _ = documents.parse(candidate, kind)
    _, other_fields, other_units, _, _ = documents.parse(formatted(candidate), kind)
    assert fields == other_fields
    assert {key: unit.title for key, unit in units.items()} == {
        key: unit.title for key, unit in other_units.items()
    }
    nested = original.replace(b"### O01 |", b"### Contract Group\n\n#### O01 |", 1)
    try:
        documents.parse(nested, kind)
    except RecordError:
        pass
    else:
        raise AssertionError("Nested Objective hierarchy unexpectedly supported")

print("PASS: wrapped explicit HD metadata, IDs, flat Objective navigation and names")
print("PASS: nested Objective hierarchy rejected; no new hierarchy assumed")
print("LIMIT: relationship/projection/profile/Execution Plan semantics not implemented or tested")
