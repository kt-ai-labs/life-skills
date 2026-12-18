# B07 | Corrected-Candidate Verification

E19/E20 evidence under [accepted Planning](../../../04-reviews/02-execution/batches/B07-planning-r01.md), LE129-LE130 and AD019. This is implementation verification, not empirical evaluation or complete-audit acceptance.

## Corrections and Dependency Impact

- B06-EX-001: the existing shared scanner recognizes reserved numeric B/E headings before canonical identity validation. Bare/malformed identities cannot silently disappear. A Current B without a recognized E-Step reports missing Step identity. Existing production API/public CLI regression covers invalid identities, missing fields, valid Current/Next/Historical records, fenced lookalikes, no-work/provisional horizons and unchanged input bytes. Partial structural coverage does not establish semantic applicability or authority.
- B06-EX-002: canonical Discovery supplies one concise new report `# DNN | Meaningful title` and matching queue ID/title instruction. Historical identities, reports and originals remain unchanged. The existing integration family checks this instruction owner, not observed model adherence.
- B03 Current mechanics and B04 preflight have fresh corrected-source regression. B01/B05 Discovery guidance has the owning correction. Historical grouping, relationships, profiles, storage and authority evidence remains valid on its actual versions; no historical acceptance is rewritten. B06's old candidate manifests/suites remain historical, not current readiness. Its full re-audit and renewed Planning depend on accepted/preserved B07.

Only five canonical files change: `scripts/common/task_records.py`, `references/discovery.md` and existing `test_task_records.py`, `test_preflight.py`, `test_skill_integration.py`. No new parser, framework, state store, gate, artifact family or governing adoption.

## Actual Results and Reproduction

Use the existing repository-local interpreter from the repository root:

```sh
.venv/bin/python -B -m unittest discover -s plugins/general/agentic-execution/skills/agentic-execution/tests -p test_task_records.py -v
.venv/bin/python -B -m unittest discover -s plugins/general/agentic-execution/skills/agentic-execution/tests -p test_preflight.py -v
.venv/bin/python -B -m unittest discover -s plugins/general/agentic-execution/skills/agentic-execution/tests -v
```

Focused Executor results: Task Records **12 tests, 1.804s, OK**; Preflight **9 tests, 1.692s, OK**. Full changed-candidate Executor regression: **226 tests, 42.606s, OK, skipped=1**, retained in [regression.txt](regression.txt); the actual process completed with exit 0. The skip is native Linux POSIX ACL coverage on macOS, not a passing native Linux or Windows run. Existing integration checks cover references/package/format and candidate contracts. Local Prettier checks canonical Discovery; scoped whitespace checks pass.

[Source manifest](source-inputs.sha256) covers all **115** canonical inputs after regression. [Repository manifest](repository-inputs.sha256) covers the same **ten** affected product/package/marketplace inputs, unchanged from Planning. Both are verified against actual files, not merely generated. They identify the tested content; the subsequent submitted Snapshot supplies Git recovery.

| Artifact                 | SHA-256                                                            |
| ------------------------ | ------------------------------------------------------------------ |
| source-inputs.sha256     | `4cb4ca23ff03074233da73fa214cf974daa61a19d7a35c2f41b4e55a5402b272` |
| repository-inputs.sha256 | `97ade80af92a726f92fcdcee780db4b473984160017963600c6983ed871220bd` |
| regression.txt           | `e0c44b9ea2955e4b7bbe05f5186077afd83289074b7d65afa7d337756485d18b` |

Exactly the same **38** operational Markdown paths total **273031 <=274269 UTF-8 bytes** against governing baseline `99bc92ff02bd5da78ea4dcb134dd99d0cef0df83`; entrypoint remains **8976 <=9000**. No measured owner is relocated or removed and no guarantee is waived. The original complete governing copy remains unchanged; the developing candidate does not govern this Task.

## Remaining Obligations and Limits

Independent whole-B07 Execution review must assess both corrections, complete tracking/evidence and downstream applicability. B07 Planning's boundary reproducer intentionally checks the old defects; it must not be rerun as a corrected-source acceptance test. Accepted/preserved B07 enables restored B06 with renewed Planning and the **complete Skill/affected-architecture re-audit**, not patch-only approval. Every Critical/High/Medium finding needs applicable independent disposition.

Source checks, synthetic fixtures and regression establish their actual mechanical/instruction facts, not comprehensive semantic confidentiality, compatibility judgment, installed-client behavior, agent adherence or measured reasoning/context/cost/human-attention improvement. HD003/HD009 external handoff follows successful full audit and private preservation; no comparative evaluation or evaluation-specific artifacts are created here. Later external outcomes, final independent reviews and Final Human Acceptance remain unfinished.
