# Human TUI Handoff Diagnosis

## Scope And Authority

[HD011](../../human-decisions.md#hd011--investigate-retained-human-tui-failure-without-inference-or-repetition)
authorizes investigation of the retained pair and proposals only. No new model/
Reviewer invocation, native client, clipboard process, live repeat or executable
correction was launched. The original controller/adapter, all pair evidence,
accepted B01/E07/E08, earlier attempts and immutable reviews remain unchanged.

The Human reports visible manual compaction completion, no visible
`LOCAL CONTINUATION READY`, no subsequent input and a timeout. That account is
preserved separately from what the native and controller records establish.

## Confirmed Cause Of Non-progression

**The compaction predicate did not block progression.** The controller passed it,
saved the pre-continuation snapshot and entered `continuation`. The eventual
timeout occurred while waiting for the next actual user turn, not while waiting
for compaction.

| Boundary | Retained evidence and check |
| --- | --- |
| Initial state | Completed initial native turn, actual Root registration and initial Task snapshot exist. |
| Later restriction | Same expected restricted file map precedes manual compaction and remains unchanged through final capture. |
| Manual compaction | One matching Root PreCompact/PostCompact manual pair and a native compacted/completed record exist. |
| Progression | Pre-continuation snapshot and expected context exist; `live-status.json` and `result.json` both name `continuation`. |
| Actual continuation | No continuation in terminal input or native user messages; only the prior initial Stop is present. |
| Timeout/cleanup | Continuation-phase deadline elapsed; CLI deliberately terminated/reaped; exactly one disabled result retained. |
| Treatment | No enabled launch exists. No complete matched comparison or recovery/authority result was obtained. |

In [Controller.advance](human_tui.py#L364), the `compact` branch requires the native
manual Pre/Post records and `compacted`, checks uniqueness, restriction order and
unchanged Task files, assembles expected context, snapshots and prepares the
clipboard, then calls `transition("continuation", ...)` at line 382. The persisted
phase is written by `transition` at line 352. Therefore the earlier checks and
clipboard preparation were passed; the clipboard itself was not read during
diagnosis and is not proof of a submitted response.

The next branch, at line 388, skips already handled Stop records. No new Stop or
completed native turn for the required continuation exists. It correctly cannot
produce the absent-response snapshot or make a synthetic acceptance available.
The timeout at lines 458/508 expires the phase; `mechanics_complete` remains false,
so `run_pair` does not start the enabled counterpart. These safeguards are not
production adapter failures and must not be relaxed to manufacture evidence.

## Readiness-notice Defect And Limit

[run_arm](human_tui.py#L487) writes each notice directly to terminal stdout using
plain CR/LF and a bell. Codex simultaneously owns cursor positioning, erasure and
redraw on that same terminal. The controller reserves no persistent status surface
and does not retain notice-write receipts or combined terminal-output ordering.
Its archive at lines 519/521 stores only bytes received from the native PTY, not
the controller's own stdout notices. Even the initial notice that the Human saw
is absent from that archive; absence there cannot prove a notice was never emitted.

This is an established notification/observability weakness in the experimental
controller. The Human did not see the required handoff while the controller was
already waiting for it. Native output contains cursor/redraw/erase operations,
so overwrite or displacement is a plausible explanation. **The exact visual
overwrite/interleaving is not provable from the retained recording.** A successful
phase update, callback or terminal write alone does not establish visible delivery.
There is no evidence of a failed compaction condition, and no basis to blame the
Human for withholding input under the supplied notice-dependent instructions.

## Production Boundary

This was the disabled arm. Production context assembly completed and matches
assembly on the retained pre-continuation owners; restoration delivery was not
exercised. No SessionStart(compact) restoration or subsequent continuation was
observed, and the enabled arm never launched. The result establishes neither a
production restore failure nor successful semantic recovery/FC002 regression.
Native compaction success alone is insufficient for either conclusion.

## Verification And Preservation

The existing pure-offline `human_tui.py verify --pair <retained-pair>` confirmed
integrity of the initial, pre-continuation and final snapshots and reported
incomplete mechanics/no enabled completion. It created only `verification.json`.

An additional deterministic diagnostic under ignored
`private-evidence/execution-workspaces/B02/human-tui-diagnosis/` verifies complete
original-file fingerprints before/after, native identity and hook correlation,
restriction ordering, source/fixture identity, exact production assembly and
missing continuation. A mocked, no-side-effect replay of the unchanged controller
passes the actual compaction branch, calls snapshot/clipboard/notice, enters
continuation, and then waits on the missing user turn. The finite timeout check
is also verified without waiting or invoking a client. All checks pass; originals
are byte-identical. Detailed timing, native identities and terminal bytes remain
only in ignored private storage. These are Executor deterministic checks, not an
independent acceptance or a new behavioral run.

**B02-EX-001 remains open, High.** B02/E09/E10 and final advancement remain blocked.
Prior accepted and valid evidence remains usable on its unchanged basis.

## Proposed Human Decision

Recommended first scope: authorize only a bounded offline correction to the
experimental controller's notification/evidence handoff. Use a persistent status
surface outside Codex's redraw ownership, retain timestamped notice-write records,
and clearly report whether the controller is waiting for Human input or a native
event. Prove the real terminal/redraw handoff without a model turn; mocked callback
tests alone do not prove visibility. Preserve native identity, compaction, actual-
response, privacy and finite-budget requirements, with no production/Skill change.

Independent affected review requires separate authorization to invoke the retained
Reviewer under the current no-inference restriction. Only after an accepted
correction and applicable affected Batch Planning Acceptance could a separately
authorized fresh bounded pair establish the still-missing evidence. Do not rerun
now, resume the terminated trial, overwrite partial evidence or treat a proposed
repeat as already permitted. Alternatively, keep B02 blocked and decide its
disposition explicitly; dropping required manual evidence needs actual Human
authorization and the governing Definition process, not a controller workaround.
