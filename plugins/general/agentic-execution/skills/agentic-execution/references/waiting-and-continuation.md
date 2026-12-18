# Waiting and continuation — harness-independent contract

## Pending work and waiting

Apply the [Progress invariant](../SKILL.md). Before first review/long invocation and uncertain recovery, read applicable harness guidance ([Codex](harness/codex/waiting.md)); reuse current guidance. This reference owns pending behavior, the harness owns its mechanism; optional setup/testing is not a Task prerequisite.

Complete submission checks before dispatch. [Submission](review-submission.md) owns review rounds, unused originals, pending intent and actual invocation records; [Execution](execution.md#long-running-work-when-applicable) owns job identity/evidence. Persist intent/recovery before invocation and actual handle/receipt or its absence promptly before waiting. Reuse sufficient receipts; missing identity does not establish absence. Preserve submitted scope and one-active-review/Single Focus boundaries.

While pending, intervene only for meaningful new information, a material restriction/failure/recovery need or a specific independent authorized obligation within the current Single Focus that advances work without changing submitted scope or bypassing a gate. Pending work authorizes no additional Assignment, Step, batch or review. Required records/checks and brief enabled [Observations](observability.md#capture) remain incidental; otherwise genuinely wait, minimizing resources and human attention.

When no such action is needed, choose the most efficient supported mechanism:

1. Consume a verified available result.
2. Yield to established automatic continuation without a new human turn, when the actual runtime and invocation type support reliable terminal/failure delivery, interruption and any necessary reassessment deadline.
3. Otherwise use effective native blocking waiting, with the longest suitable supported interval consistent with safety, responsiveness and expected duration.
4. If native waiting is unavailable or ineffective, use another established safe supported wait; otherwise preserve pending state and report the concrete blocker.

Establish capabilities proportionately from installed tools/configuration and actual-client evidence; reuse current facts. An exposed suitable native blocking tool suffices. A flag or notification does not establish post-turn automatic continuation: when uncertain use blocking fallback, not a speculative live-Task experiment or redundant human confirmation. End a pending turn only for authorized human pause/termination, established automatic continuation with recoverable state or a concrete blocker. A notification can be evidence, not resumption authority or acceptance.

Yield, timeout, notification and empty output alone establish neither progress, liveness nor completion. Use operation-specific evidence, expected duration and applicable deadlines when reassessment is needed; healthy silent computation can justify continued waiting within actual limits. Distinguish live-invocation harness wake-ups from ineffective waiting. Re-enter suitable waiting or switch to another safe supported mechanism; report a concrete blocker if neither works. Immediate returns are not effective waiting merely because work is live; genuinely capped blocking waits can repeat without status probes. A returned wait does not authorize cancellation, duplication, acceptance or advancement.

Re-enter supported waiting when a capped wait returns without a result; a live job may remain silent. Use operation-specific evidence when liveness is materially uncertain or an actual deadline/failure requires reassessment. Probes, exploration and duplicate unresolved operations are not waiting. Resource limits, authority/integrity concerns and explicit restrictions retain their existing force. [Review protocol](review-protocol.md#assignment-and-response) assesses actual guarantee consequences; pure inefficiency adds no human dependency or proof round.

Honor restrictions immediately. Reconcile result/invocation identity and governing state before consumption or advancement; [pending recovery](recovery/pending.md) owns uncertain operations. Report verified transitions/errors, distinguishing last observed from current state. Reviewer workspace progress supports [its recovery](reviewer-workspaces.md#recover-and-reuse), not native completion or acceptance: do not poll its Ledger as waiting. Retained contexts keep their workspace; replacement first reconciles the old invocation and uses distinct lineage. Preserve actual originals/native completion separately from mutable state.
