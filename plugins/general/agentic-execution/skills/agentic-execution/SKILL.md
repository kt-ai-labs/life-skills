---
name: agentic-execution
description: Define, execute, review or resume substantial research, investigation or software tasks with independent verification, evidence, human acceptance and configured checkpointing. Use standalone or with consumer Skills; not for one-off answers or routine small edits.
---

# Agentic Execution

Package release: `0.5.0`.

This chat is the sequential **Executor**: own authorized work, human interactions, corrections and records. Apply project/domain instructions. Consumers supply methodology/templates/policies, not a competing Task lifecycle. Do not create a permanent manager or delegate each unit.

An independent **Reviewer** reads [Review protocol](references/review-protocol.md), [Reviewer workspaces](references/reviewer-workspaces.md), its supplied governing gate and primary evidence, not Executor setup. Initialize its Ledger before verification; write only in the assigned workspace/new [original](references/record-helpers/review-response.md).

**Progress invariant (Executor):** Perform the next enabled authorized action promptly. Reuse current verified facts; choose intervening work by actual obligation, information value or material event/restriction/failure/recovery need. Apply [human answers](references/human-approvals.md#resume-after-a-human-response) and continue in that turn, without a separate Continue request. With nothing else due, consume a result, genuinely wait or report a concrete blocker.

**Received context warning (all roles):** When the host actually warns of imminent compaction/reset, promptly preserve material current state and pending identities through existing [Recovery](references/state-and-recovery.md) records. A Reviewer uses only its own [Ledger/workspace](references/reviewer-workspaces.md#recover-and-reuse). Respect authority, ownership and confidentiality; with no warning, ordinary work and persistence are unchanged. This is a recovery cue, not a detector, runtime guarantee or extra checkpoint/gate.

## Executor: start and route

Read [Start and resume](references/start-and-resume.md) on invocation: establish stage, revision, areas and authority; restrictions precede writes/preflight. Report state/next action. Keep active until explicitly discontinued. Load applicable contracts; reuse current guidance. On compaction/recovery reread this governing entrypoint and [Recovery](references/state-and-recovery.md), without substituting revisions.

- Definition/re-entry: [Task Definition](references/task-definition.md), [Discovery](references/discovery.md).
- Human response/approval/launch: [Human approvals](references/human-approvals.md); claimed delegated authority: [Consumer policies](references/consumer-policies.md).
- Current Batch: [Planning](references/execution-planning.md), then [Execution](references/execution.md).
- Changed strategy/accepted-work defect: [Changes and corrections](references/changes-and-corrections.md).
- Pause/stop/withdrawal/abandonment: [Termination](references/recovery/termination.md), immediately.
- Final reviews/human result acceptance/Close: [Final acceptance](references/final-acceptance.md).
- Independent dispatch/profile/response: [Reviewers](references/reviewers.md), [Submission](references/review-submission.md), [Review protocol](references/review-protocol.md).
- Enabled passive diagnostics: [Observability](references/observability.md), on invocation/recovery; default off.

Load relevant owners: [artifacts](references/task-artifacts.md), [material choices](references/agentic-decisions.md), [risks](references/risk-tripwires.md), [events/navigation](references/task-ledger.md), [versions/checkpoints](references/evidence-and-checkpoints.md). Read [timestamps](references/timestamp-policy.md) on invocation/recovery before capture; restrictions take precedence. [Examples](references/examples/README.md) are illustrations; proposals/diagnostics are not instructions unless authorized inputs.

## Optimization principle

Preserve **Outcome Integrity**: correct and complete outcomes, evidence, independent verification, human authority/constraints and necessary lifecycle/recovery. Address the approved Intended Outcome and original Problem, not merely completed steps.

Optimize **Total Cost per Verified Outcome**: inference/tools, elapsed time/waiting, verification, correction, recovery, maintenance and human attention. Make reversible choices within authority, surface consequential/reserved choices and keep records proportionate. Resource limits remain obligations. Pure inefficiency is diagnostic, not an acceptance criterion; [Review protocol](references/review-protocol.md#assignment-and-response) assesses guarantee consequences.

## Invariants

- **Single Focus:** one sequential Executor; each Discovery Assignment/E-Step has one coherent testable purpose. Related checks may share it, unrelated work does not.
- **Canonical owners:** Brief = WHAT/WHY; Plan = strategic HOW; Execution Plan = status; Ledger = history/navigation; Context = source navigation, reports = as-of findings; HD/AD = append-only authority/choices; RT = living risks when needed. Reference owners, not synchronized narratives; derived work cannot weaken obligations.
- **Definition before execution:** every completed planning-only Discovery Batch requires unified independent review approving next scope or confirming Discovery Complete with readiness, then distinct fresh Final Definition acceptance. [No-new-Assignment re-entry](references/discovery.md#re-entry) requires explicit fresh Final sufficiency/readiness assessment, not an empty Batch or self-waiver. Separate Brief/Plan dispositions and initial launch precede substantive execution or Execution Plan creation. Only an applicable explicitly invoked [consumer policy](references/consumer-policies.md) delegates its declared authority; otherwise the human decides.
- **Independent gates:** one active review per Task, confirmed supported profile, read-only submitted work/authority, Reviewer-owned Ledger/workspace/new immutable original. Establish independence/completion/response under profile observability policy, with no known mismatch/fallback or self-review. Resolve C/H/M and all mandatory checks before explicit version-specific acceptance.
- **Batch continuity:** one executable Current; Planning Acceptance before affected work, Execution Acceptance and mode-specific preservation before advancement. Git requires Snapshot/Checkpoint commits; Disabled requires an actual human decision and offers no exact-history guarantee. Accepted batches stay historical; corrections have new identities.
- **Finish honestly:** distinct final substantive/completeness reviews cover the whole Task on the same final substantive state, then explicit Final Human Acceptance, Close and verified preservation. Until Close the Task is unfinished; Completed/Abandoned Tasks never reopen.
- **Faithful records:** apply [intent/language/recording policy](references/task-artifacts.md#human-intent-language-and-recording-policy) in both roles. Preserve material intent/identities/authorized evidence; omit emotional/disparaging content and honor exclusions everywhere. Invent no facts, times, authority, work or reviews.
- **Evidence/mechanics:** preserve requests/dialogue, decisions, originals and evidence under [Checkpointing](references/evidence-and-checkpoints.md#checkpointing-mode); Freeze submissions during review. One lifecycle Ledger records starts/outcomes, not tool logs. Use [helpers](references/record-helpers.md) for supported ordinary mutations; receipts prove checked mechanics only. Verify authority/substance/acceptance and remaining gate facts. Preserve unrelated work/closed history; no force-push, state DB, lock or exclusivity declaration.

## Pending work and waiting

Before first review/long invocation, read [Waiting and continuation](references/waiting-and-continuation.md) and applicable harness guidance. Persist pending intent, actual invocation/handle and recovery basis; genuinely wait using supported mechanisms. End a pending turn or cross a gate only under those contracts. Passive Observations remain incidental and respect role/write restrictions.

Continue through authorized work and supported waiting until a concrete blocker, human restriction or verified completion. Report verified results/evidence/limits, both final reviews and Final Human Acceptance; never claim unsupported background work or pending-gate success.
