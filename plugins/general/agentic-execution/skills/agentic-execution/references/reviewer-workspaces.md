# Reviewer workspaces and recovery

Applies to every independent Reviewer with [Review protocol](review-protocol.md) and its gate. This owns working state, not Task lifecycle, native invocation/completion, verdict or human authority. Honor restrictions before verification/writes; mandatory records never override pause or withdrawal.

## Allocation and identity

Before dispatch Executor creates the ordinary workspace and supplies authorized private/temporary storage under [Storage setup](task-artifacts.md#private-or-temporary-storage-setup), Task/role/scope/lineage, round, governing revision, submitted versions and unused original path. Executor records allocation/invocation/disposition in Task Ledger, but never precreates Reviewer Ledger/original or authors findings. Eligible durable checks/Ledger stay ordinary; non-tracked fixtures/caches/work go in the supplied private/temporary location. Create only needed directories.

Default root is `04-reviews/reviewer-workspaces/`:

| Role                     | Conventional initial workspace                         | Retention                                          |
| ------------------------ | ------------------------------------------------------ | -------------------------------------------------- |
| Discovery Batch          | `C01-discovery/`, `C02-discovery/`                     | Across cycle completed-Batch/correction rounds     |
| Final Task Definition    | `final-task-definition/`, `C02-final-task-definition/` | Distinct from Discovery, across cycle corrections  |
| Combined Execution Batch | `batch-B01/`, `batch-B02/`                             | Across batch planning/execution/corrections        |
| Final Substantive        | `final-substantive/`                                   | Applicable final follow-ups only                   |
| Final Completeness       | `final-completeness/`                                  | Distinct lineage, applicable final follow-ups only |

Use existing cycle/batch IDs; first cycle is conventionally C01 even without prefixed originals. [Submission](review-submission.md) owns historical names/rounds. Initial lineage `reviewer-01`; replacements allocate monotonic identities such as `batch-B01-reviewer-02/`. Retained rounds reuse their directory/Ledger; fresh contexts never reuse predecessor mutable workspaces. Context replacement follows [Reviewers](reviewers.md), not round numbering.

Optional Executor `scripts/review/workspace.py <authorized-existing-root> --role <role> --scope <C01|B01|Task> --lineage reviewer-01` exclusively creates the conventional directory. Roles: `discovery-batch`, `final-task-definition`, `combined-execution-batch`, `final-substantive`, `final-completeness`. It validates naming/existing nonlinked root, not history, authority, isolation or invocation. Reuse actual retained allocation; authorized alternative mappings use safe host operations without broadened permissions.

## Ownership and boundaries

Reviewer alone owns its `review-ledger.md`, permitted workspace evidence and assigned new immutable original. Only Ledger is mandatory; subdirectories are optional. Submitted work, governing records, other workspaces and earlier originals remain read-only. Fixtures cannot alter submitted work. No Task writes/initialization, workspace allocation, gate advancement, delegation or external actions without applicable authority. Executor cannot edit/fabricate independent Events/findings; actual consequences use original/primary evidence and Executor lifecycle records.

Use available host restrictions and stricter project requirements. Distinguish instruction ownership/helper path validation from demonstrated confinement: a path argument cannot authenticate writers, confine arbitrary tools or eliminate path-swap races. Do not broaden permissions or claim a sandbox from prose/labels. Missing required enforcement, storage or access blocks affected work. Apply [Confidentiality by Default](task-artifacts.md#confidentiality-by-default) to all working records/originals and findings themselves; necessary private access/transfer needs authority, not sensitive ordinary disclosures.

## Review Ledger

Initialize before substantive verification through [Review Ledger helpers](record-helpers/review-ledger.md) using actual assignment. Immutable header: **Task**, **Role**, **Scope** (cycle/batch/Task), **Lineage**, **Skill Revision**; assignment identity, not runtime certification.

Mutable **Current Recovery Pointer**: required **Assignment**, **Round**, **Submitted Versions**, **Focus**, **Next**; optional **Blocker**. Keep within 150 words, with real locators/versions, not recaps or invented preservation. Update only material navigation; preserve identity/history. Pointer proves no completed check, absence of findings or acceptance.

Append-only **Review Events**: local sequential RE001 onward (past RE999), Time/Time Basis/necessary Timing Note under [Timestamp](timestamp-policy.md), short title, Round, Submitted Versions and `#### Event`. Preserve material check groups/results, claim/dependency identity, primary commands/evidence, provisional/unresolved findings and interruption/recovery as work proceeds, before loss. Small reviews may need few events; no fixed count/interval, tool-call log, transcript or private reasoning. Corrections append references to earlier RE/finding IDs; never edit/remove/renumber history.

Ledger is recovery state, not another report: verdict/dispositions belong in the single assigned original. Before [native return](review-protocol.md#native-response), append a concise handoff linking verified original/evidence, not a claim of native completion. Interrupted writing/handoff needs legitimate recovery, not invented completion or original rewriting.

## Recover and reuse

Established retained continuity permits recovery of governing revision/assignment, actual identity/events, relevant primary evidence/submitted versions and earlier originals. Expand beyond last-N as needed to retain every applicable unresolved finding/check; summaries/Pointer/predecessor notes alone do not prove coverage. Record material recovery and continue the next enabled authorized check.

On an actually received imminent-context-loss warning, promptly preserve material checks, unresolved findings, evidence references and next action in this own Ledger/workspace, respecting restrictions and confidentiality. The [Recovery cue](state-and-recovery.md) creates no Task-record write permission, new artifact/gate or warning detector. With no warning, ordinary check persistence and work are unchanged.

Reuse checks only with established applicable version, claim/scope, inputs/dependencies, method/result and evidence. On changed submissions record applicability, rerun affected/uncertain checks, preserve stale results as historical. Corrections still need prior finding dispositions and whole-current-scope decision.

Lost/incompatible context is fresh independent replacement under Reviewers/Pending recovery, with distinct lineage/Ledger and its own primary checks. Predecessor notes are not independent conclusions or private reasoning to share. Preserve predecessor evidence and valid history. Authorized [adoption](recovery/adoption.md) reconciles contexts/gates; incompatible immutable lineage identity needs replacement, never revision/history rewriting or automatic adoption.

Uncertain writes/lost receipts follow [Helper recovery](record-helpers/recovery.md). Reconcile actual bytes/intent before retry: matching complete events may already exist; partial/lost history must not be overwritten or initialized anew. Preserve evidence and use explicitly authorized repair or block. Original authorship/completion remains a separate requirement.

## Freeze and preservation

Own workspace writes are separate from frozen submission; they do not invalidate its review. Evidence cited by an original must remain identifiable/reproducible, not a silently overwritten working file. Workspace claims submitted to a later gate need retained versions/prefixes and normal changed-claim acceptance assessment under [Evidence](evidence-and-checkpoints.md).

At the next Git Snapshot/Checkpoint preserve every non-ignored Task change, including ordinary workspace evidence; isolate non-tracked material first. No per-event commits or extra gates. Ignored evidence lacks Git backup; temporary material can be lost; Disabled leaves retention to the human. Preserve necessary evidence and predecessor state; disposal never alters originals or destroys mandatory evidence. Paths/digests alone establish neither preservation nor safe disclosure.
