# Restrictions and terminal history

Read immediately for human pause, stop, withdrawal or abandonment, or when terminal history/successor scope matters. Honor restrictions before preflight or writes. Stop affected work and safely suspend/cancel in-flight jobs/reviews where authorized and possible; otherwise preserve unresolved activity. Recording is permitted only within remaining authority. [Recovery](../state-and-recovery.md) owns ordinary authorized continuation.

## Pause, stop and withdrawal

Paused work is resumable when still authorized and explicit authorized Resume is received. Stopped/withdrawn work stays read-only until the authorized human resolves the restriction; stop is not abandonment or renewed authorization. Persist restriction, scope and actual in-flight state in Human Decisions and applicable Ledger event/pointer only if permitted, even if recording is interrupted. Bookkeeping is not implicitly allowed after withdrawal. Reconcile known but unrecorded termination/restriction with the authorized human before ordinary work; missing records never lift it.

## Agent-initiated suspension

Apply the [entrypoint's Non-Progress Tripwire](../../SKILL.md) to distinguish ordinary autonomous correction from actual material suspension. Once suspended, stop affected execution and await human direction without adding a diagnostic or recording prerequisite. Report the pattern, concrete blocker, known pending identities and uncertainty; suspension does not establish that an operation ended or was cancelled. Retain existing evidence and do not invent a human pause/HD decision. On human-directed continuation reconcile actual pending state and the suspension in existing authorized records under Recovery, then take the next enabled action. Neither recovery, a reviewer completion notification, an unrelated human answer nor a diagnostic record lifts suspension. Human restrictions still take precedence.

## Abandonment

Abandoned is a terminal explicit human choice to leave an unfinished Task, not resume it. Clarify intent/authority only if unclear. Reconcile pending reviews, writes, jobs and non-idempotent actions safely; record unresolved outcomes and never claim termination without evidence. No ordinary execution afterward.

With authorization preserve actual current state, effective definition, partial/unreviewed work, open findings, incomplete gates, known local/remote versions, evidence locations and human decision in existing Human Decisions and Ledger where present. A scoped preservation commit is optional, not an accepted checkpoint; it does not authorize publication or staging unrelated work. Record/read back the actual abandonment and Ledger event when allowed; otherwise report restricted/pending preservation, never invent durable status.

## Completed history and successors

Completed requires both final independent acceptances, explicit Final Human Acceptance and verified Close under the [Checkpointing mode](../evidence-and-checkpoints.md#checkpoints), including a verified final commit in Git mode, not in Disabled. Never reopen. Abandoned is not Completed, cannot resume or gain retroactive acceptance; accepted batches remain historical. New Tasks may reference either history, but need their own scope, authority and verification of inherited partial results. No inherited launch, waived prerequisites, default rollback or rewritten old history.

A requested successor may be defined in the same conversation only after the old Task is Completed or explicitly Abandoned; otherwise continue/revise the existing unfinished Task. Unresolved in-flight actions/uncertain outcomes block affected successor work until safely resolved. A new folder does not establish closure. Apply actual conflict protection from Start and resume; new releases never rewrite closed history.
