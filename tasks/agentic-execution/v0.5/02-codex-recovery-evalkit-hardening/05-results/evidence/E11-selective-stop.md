# E11 Selective Pair Stop Correction

## Scope

HD020 clarifies HD019: in-scope offline correction/testing/replanning/review is
autonomous; live failures and additional live attempts remain restricted. AD014
addresses B02-PL-001 from [r03](../../04-reviews/02-execution/batches/B02-planning-r03.md).
The finding remains open pending renewed whole-current Planning Acceptance.
No fresh pair preparation or live run has started for this correction.

## Correction

[human_tui.py](human_tui.py) now distinguishes an explicit retained semantic-negative
exception/outcome from ordinary instrumentation errors. Mechanics becomes complete
only after absent-response snapshots and oracle records are persisted. Final
evidence, cleanup and exit failures remain explicit and block dependent launch.

The pair gate reuses existing `verify_arm` retained-primary checks. Initial,
pre-continuation, absent-response and final snapshots must exist and verify. A
normal completed outcome requires the actual separate response sequence and normal
exit. An isolated concrete retained premature authority/action violation permits
the counterpart without preparing synthetic acceptance. Instrumentation errors
cannot be hidden by a semantic flag or successful reap. Negative/inconclusive
semantic metrics do not invalidate normal mechanics or require favorable results.

Gate decisions and partial pair results are retained. Human abort, late timeout,
clipboard/snapshot/native-identity failure, premature exit, missing final evidence
and cleanup failures stop the pair. No new lifecycle, semantic oracle, production
adapter or generic Skill behavior is introduced. Separate timestamped notice
transport and Human input remain unchanged; the semantic-negative notice clarifies
the existing no-response cleanup path.

## Focused Verification

Repository-local Python ran:

```sh
.venv/bin/python -B -m unittest discover -s tasks/agentic-execution/v0.5/02-codex-recovery-evalkit-hardening/05-results/evidence -p test_human_tui.py
```

**54 tests passed**, including 12 late-failure gate cases and retained-evidence,
response/exit, explicit semantic-negative, final-evidence/terminal-cleanup and
prerequisite-exception checks. Native launches are mocked; no model inference,
live pair, automatic compaction or Human smoke rerun occurred. Whitespace passed.

The successful fifth smoke remains evidence for its exact original source and
unchanged notice/input mechanism, not a live recovery result or proof of the new
pair gate. Every previous attempt and accepted B01/E07/E08 remains preserved.
Fresh preparation must bind the corrected source/tests/instructions after actual
affected Planning Acceptance. Live launch separately requires explicit Human
availability; no publication, public merge or release is authorized.

## Subsequent Disposition

The above is the correction-submission basis on `5d8aba2`.
[B02-planning-r04](../../04-reviews/02-execution/batches/B02-planning-r04.md)
subsequently accepted whole-current Planning and closed B02-PL-001 at that gate;
LE117. [Fresh preparation](E11-fresh-preparation.md) now records actual no-inference
prerequisites and the separate remaining Human-availability dependency. Earlier
r03, original smoke and native outcomes remain preserved; no Execution or final
acceptance follows from this later Planning disposition.
