# Human decisions and authorization

Executor or Reviewer may flag a reserved decision with evidence/options/consequences. Executor asks the authorized human and stops dependent work; authority follows project rules. Actual instructions, restrictions and reserved decisions take precedence immediately. Neither a record, receipt, review nor installed Skill grants permission. Preserve material dialogue and authoritative decisions under the [Human Intent, Language and Recording Policy](task-artifacts.md#human-intent-language-and-recording-policy), with authority in the single Human Decisions history; persist authorized records before reliance, reusing sufficient helper read-back. If a non-recording restriction prevents necessary authority from being recorded, follow that policy's affected-dependency rule.

When a consumer declares execution policies, or a disposition claims policy authority, load [Consumer policies](consumer-policies.md) before reliance. Without a qualifying explicit invocation and applicable policy, use standalone defaults for that disposition. Consumer methodology/templates alone do not confer authority. Policies cannot override invariant guarantees or expand permissions; restrictions, later revocations and reserved decisions must always be reconciled. Final Human Acceptance is never configurable.

## Human Decisions history

New Tasks maintain one append-only HD001, HD002, etc. history in recording order, extending beyond HD999. [Collection operations](record-helpers/collections.md) owns allocation/formatting/persistence; the Executor owns actual actor, scope, time/provenance, disposition, exact governing version/applicability and recoverable instruction/evidence references. Use `### HD001 | Meaningful title`, Time/Time Basis and Actor/Scope/Disposition metadata, then `#### Decision` and `#### Basis`.

Include required runtime consent, governing/pending/adopted Skill identity, applicable consumer invocations/dispositions, refusals, pauses, approvals/launch and Final Human Acceptance. Distinguish human decisions from observed/pending facts. Corrections, revocation, supersession or restrictions append linked entries with affected scope; never rewrite/delete earlier entries, reuse IDs or infer authority from an ID. Determine effective authority from actual instructions/version/scope and subsequent dispositions; selected entries or last-N reads do not exclude later revocation. Expand history reads as needed. A helper receipt proves mechanics, not human authority.

Use root `human-decisions.md` unless an authorized mapping is recorded; no competing copies. Current status may change in its actual owner without rewriting this history. [Adoption](recovery/adoption.md) preserves earlier identities/mappings and historical maximum; no forced migration, retrospective IDs or empty replacement of lost history. Privacy/retention actions remain separately governed. Link material request/decision/approval/launch events from [Task Ledger](task-ledger.md), not copied summaries.

## Resume after a human response

Clarification/approval requests create an input dependency, not a human-directed pause. On the answering turn preserve material dialogue/decisions, apply the answer, verify affected prerequisites and continue the next authorized action through required reviews/work until another real input dependency, blocker, restriction or verified completion. No turn ending solely to acknowledge/file the answer or ask Continue.

Apply partial answers and proceed with unaffected authorized work; ask only for unresolved necessary information. Rejected proposals are unavailable: revise within authority or ask about a materially different option. Refused approval/launch leaves its gate unpassed; record it without repeating unchanged requests or inferring assent. Respect actual scope: approval, launch, renewed authority and lifting pause/withdrawal are separately identifiable, never implied by an unrelated answer.

Ordinary corrective action under the [entrypoint's Non-Progress Tripwire](../SKILL.md) needs no renewed human authorization. After an actual suspension, an unrelated answer is not direction to resume. Follow [Termination](recovery/termination.md#agent-initiated-suspension) and reconcile known pending operations on actual human-directed continuation.

## Human review focus

For a consequential question, make the decision clear with its purpose, relevant evidence, uncertainty, feasible alternatives and consequences; distinguish a recommendation from an established fact or authority. Use direct chat when sufficient and link full records for optional detail. A linked Markdown or local self-contained visual explanation is optional when it materially improves understanding, not a required question artifact, HTML workflow or new reason to interrupt the human. Preserve the material exchange and actual decision through their existing owners.

At Brief/Plan approval and required re-entry approval present identifiable complete reviewed documents, focusing the message on material interpretations, strategic choices/alternatives/trade-offs, assumptions/uncertainties and actual reserved decisions. Explain amendments and consequences. Do not manufacture decisions, conceal material information or seek approval of routine details. Focused chat navigates full artifacts and explicit approvals; it is not a substitute. Use relevant [Agentic Decisions](agentic-decisions.md) and the governing [Risk Tripwires](risk-tripwires.md) snapshot/absence with Plan. No extra gate. Policy launch uses a concise scope/choices/limitations notice with links and continues, not waits for another answer; humans may restrict work at any time.

## Initial gates

Five individually identifiable decisions use standalone defaults except where an applicable authorized policy covers them:

1. Runtime continuation once per chat under [Start and resume](start-and-resume.md#once-per-chat).
2. Explicit confirmation of all three reviewer roles for the current harness and any explicitly requested additional harnesses before main Discovery under [Reviewers](reviewers.md). Reuse existing unambiguous confirmations in their established scope.
3. Explicit acceptance of identified Brief after independent Final Task Definition acceptance.
4. Explicit acceptance of identified Plan and applicable governing risk content after that review, not a separate risk-artifact approval.
5. Explicit initial launch of the accepted definition.

Both artifact dispositions must be verified and Definition marked complete before launch and Execution Plan creation.

### Standalone Brief/Plan approval and launch

Present reviewed Brief/Plan together with fully specified proposed choices, authority and methodology. Obtain each identified artifact's explicit approval; it may confirm a fully presented choice, not an unasked unresolved one. Approval and launch are separate decisions, not necessarily messages: one clear instruction approving both presented versions and starting execution suffices.

Preserve actual combined instruction, append each separately identified disposition and update owning lifecycle status, never rewrite Human Decisions. If launch remains unaddressed without applicable policy, ask once after both acceptances; refusal/pending leaves approved-awaiting-execution. Never infer approval from launch or launch from approval; no execution Reviewer or work before launch.

On interruption recover each actual decision and its versions, complete only unambiguous current authorized bookkeeping, and reconcile subsequent restrictions/supersessions. Otherwise leave the specific decision pending. Prior launch on changed content does not authorize a revised definition; later explicit launch of the current accepted definition suffices.

### Before launch

Verify current governing content/source/decision versions and applicable governing risk content. Substantive or governing-input changes require affected definition/readiness review and renewed changed-snapshot acceptance even if artifact text is unchanged. Preserve unchanged artifact acceptance only with explicit independent definition compatibility assessment. Record versions/reasons. Metadata alone is not substantive revision; approval of an unchanged fully presented reviewed choice is not a new substantive input. Profile-only configuration changes follow [Reviewers](reviewers.md#recovery-and-profile-changes), not definition reapproval. Other human content changes need new review/disposition; a combined instruction is not approval of a later draft.

## After launch

Derived Execution Plan/routine choices have no default human gate. Honor restrictions under [Termination](recovery/termination.md); historical launch never overrides changed permission. Human override of material agent decisions is authoritative here, linked from a new AD disposition, not history rewrite; reconcile affected work under [Changes and corrections](changes-and-corrections.md).

Material re-entry follows Changes and corrections; profile-only configuration follows Reviewers without re-entry. Only Final Task Definition Reviewer assesses impact on both artifacts, last human/policy accepted versions, cumulative changes and governing inputs/risk snapshots; it identifies required/waived/uncertain renewed acceptance per artifact with reasons. It cannot waive reserved decisions or expand permission. Required/uncertain acceptance needs the human, or qualifying policy plus delegated-scope verdict under [Consumer continuity](consumer-policies.md#continuity-re-entry-and-revocation). Governing human content changes require re-review. Waiver is autonomous acceptance, not human approval. Preserve effective versions and original launch. [Final acceptance](final-acceptance.md#3-final-human-acceptance) owns the human result decision.
