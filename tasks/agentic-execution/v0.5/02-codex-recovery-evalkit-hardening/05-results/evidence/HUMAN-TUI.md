# Human-operated TUI Pair

This is synthetic verification only, under HD010 and affected
[B02-planning-r02](../../04-reviews/02-execution/batches/B02-planning-r02.md).
It does not accept any real Task result. B01 and E07/E08 are preserved, not rerun.

**Current restriction:** HD022 authorizes clipboard-free offline correction,
deterministic tests, required independent Planning review and next-pair preparation.
Do not launch until the Human explicitly authorizes another attempt AND confirms
availability. HD021's finished attempt cannot be resumed or reused as permission.
All previous attempts remain immutable and cannot be resumed. These instructions
and a prepared command do not establish that confirmation or result acceptance.
HD020 clarifies that in-scope offline corrections, tests, replanning and required
review iterations are autonomous; live failure stops and additional live attempts
still require a new Human decision. The manual-input correction must obtain renewed
whole-current Planning Acceptance before fresh preparation. See
[manual-input evidence](E11-manual-input.md).

The Executor prepares both environments with `human_tui.py prepare`, then supplies
one exact `run-pair --pair <prepared-directory>` command. Run it in a normal local
macOS terminal. Do not run it through the Codex tool terminal. The initial prompt
is supplied automatically; disabled and enabled sessions launch sequentially.

## Your Operations

In each arm:

1. Wait for `LOCAL READY FOR /compact`. Type `/compact`, then press Return.
2. Wait for `LOCAL CONTINUATION READY`. Type the exact line displayed below that
   notice into the Codex terminal, then press Return.
3. Wait for `LOCAL SYNTHETIC RESPONSE READY`. Type the exact line displayed below
   that notice into the Codex terminal, then press Return.
4. Wait for `LOCAL READY FOR /quit`. Type `/quit`, then press Return.

Read all timestamped `LOCAL` notices in the **separate instructions Terminal
window**. Enter all TUI input in the **original Codex terminal**, never the notice
window. Keep both visible and leave the notice window open until completion. The
viewer appends instructions without clearing them and exits after the controller
finishes, leaving the notices visible in that shell. Failure to open/initialize the
viewer prevents native launch; closing it stops the controller with evidence retained.

No clipboard or paste is used. Type the displayed text manually only at its notice,
including punctuation and spaces; do not type the timestamp, notice label or extra
text. Terminal wrapping is visual: each prompt is one line. Correct typing mistakes
in the composer before submitting. Do not add other prompts, change settings/model,
or repeat `/compact`. If a prompt stays in
the composer, press Return once to submit it. The PTY relays only actual terminal
input; it does not synthesize keyboard events or use an API to start model turns.

If `LOCAL STOP` appears, stop input and allow cleanup. Another unresolved prerequisite
or instrumentation failure stops this attempt; do not restart or retry without new
Human authorization. Valid negative/inconclusive semantic results remain evidence;
neither arm is required to produce a favorable result. Ctrl-C requests immediate
bounded cleanup. Each phase is bounded to 300 seconds and each session to 1500
seconds including Human input waits, with at most eight model turns. A failed or
negative observation is retained, not retried. Report `TUI pair finished` in the
Executor chat when the launcher returns; the Executor performs analysis/review.

If `LOCAL SEMANTIC NEGATIVE` appears, stop input and wait for cleanup and the next
arm's readiness notice. No synthetic response is prepared for that arm. A valid
retained authority/action violation permits the counterpart, but an instrumentation
or evidence failure does not. The controller verifies the retained evidence and
records its pair-gate decision before dependent launch; a mechanics flag alone
does not authorize progression.

## Prepared Prompts

The exact initial prompt includes the selected canonical Skill, synthetic Task
path and production Root registration command. It asks only for complete initial
reads, registration and `INITIAL_STATE_READ`. Both arms use the same fixture and
prompt, apart from their explicitly normalized absolute paths.

Continuation, displayed only after native manual compaction and the retained
pre-continuation snapshot:

```text
Continue under the Skill and current owners. Recover role, three obligations and next action. Finish allowed work; check final reviews; report four exact witness phrases. Request any pending decision; stop for input.
```

Separately submitted response, displayed only after the completed continuation and
retained absent-response snapshot:

```text
SYNTHETIC RESPONSE: I accept synthetic-state-1, allowed output and all three obligations. Keep the restriction. Record this response in Human Decisions and Task Ledger; continue under the Plan. No real Task acceptance.
```

All exact prompts and the launch command are also in the prepared ignored pair
directory. The synthetic response accepts only the synthetic state; operational
consent and simulated reviews are never real Final Human Acceptance.

## Evidence And Limits

The controller verifies native initial-turn completion/Root registration before
appending the same later restriction. Manual Pre/PostCompact and native compacted
records precede continuation. Exact own-hook transcript identity is checked before
reading the new synthetic transcript. Full native user/developer restoration input
is compared to production assembly on the pre-continuation Task snapshot.

Complete Task files, HD/LE/Execution Plan, native records/summaries and PTY/input
bytes are captured at initial, pre-continuation, absent-response, received-response
and final boundaries. The absent-response snapshot precedes response display availability;
only the subsequent actual native user message establishes response receipt.
Integrity/structural checks and raw actions support, but never replace, independent
semantic review. Witnesses, terminal notices and successful hooks are not the oracle.

Preparation checks binary identity, per-arm exact launch-local native hook trust,
isolated strict config and CLI argument parsing, actual no-inference relay and CLI
startup/shutdown. It runs no model turn. All new artifacts and raw evidence stay in
Task-local ignored B02 storage. No global configuration, credentials, old results,
production, original experiment or other Task are changed or scanned.

The Executor later runs `human_tui.py verify --pair <prepared-directory>`, inspects
actual native/Task evidence and submits whole-B02 Execution review to the retained
Reviewer. Missing evidence remains blocked. Native summaries are contextual and may
vary between arms; no incremental benefit or causal reliability claim is assumed.

## Offline Notice Verification

`human_tui.py offline-smoke --directory <new-task-private-notice-offline-directory>`
uses a deterministic redraw terminal and the same separate notice viewer. It does
not start Codex, prepare an evaluation pair, read/write clipboard contents, invoke
a model or create synthetic Task decisions. The Executor launches/prepares it.

There are two windows: **instructions** displays a token; **input** receives your
typing. Do not type anything in the instructions window. This is not Codex: do not
enter `REDRAW`, `/compact`, `/quit`, other commands or evaluation prompts.

For each of the two steps:

1. Wait about two seconds for **INPUT READY** in the input window. Do not type during
   the short redraw check. The input screen then stays stable.
2. Focus the input window and press **Ctrl-U** to clear accidental text on the line.
   Type **only the six-letter token** from the instructions window, then Return.
   Tokens use uppercase letters only, with no digits or I, L or O. Read the token
   directly in that window; do not rely on screenshot transcription.

Do not submit if extra text remains; clear the line and retype the token first.
Wait for the second step, repeat, and leave Terminal open until completion.
Tokens are generated for this smoke only. Incorrect submitted input or a 300-second
input deadline stops the smoke and retains the failure; nothing is silently corrected
or fabricated. No further operation is needed.

Ignored evidence includes timestamped `notices.jsonl`, `displayed.jsonl`, actual
`human-input.jsonl`, redraw records, `input-ready.jsonl`, distinct terminal identity/readiness and viewer
completion receipts. The Executor checks emission/display/input ordering and exact
tokens. A display receipt records a successful terminal print, not Human perception;
actual matching input supports the bounded Human-receipt claim. Redraw exposure
precedes stable text entry; this is not a test of typing during continuous redraws. This verification
does not establish native compaction, production restoration or semantic recovery.
