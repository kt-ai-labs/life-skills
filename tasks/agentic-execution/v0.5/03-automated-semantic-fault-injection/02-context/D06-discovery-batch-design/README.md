# D06 | Mandatory Discovery Batch Design

## Question and Scope

What is the simplest coherent canonical design satisfying [HD002](../../human-decisions.md)
and [the amendment](../../01-task/request.md#exchange-03---human-definition-amendment),
and which owners/tests must change? Focused source/instruction inspection and
Definition amendment only. D00-D05 remain valid; no implementation, adoption,
compaction, model trial, historical migration or extra behavioral campaign.

## Primary Evidence

Current canonical sources are read-only at f0dacedfbf0b21f07779c2d180c5f3c8169969d4.
They are implementation inputs, not the installed governing contract. Personally
inspected Discovery/Definition/review/recovery owners, affected-source search results,
integration tests and Skill Creator. Human field motivation is a design concern,
not a verified general failure rate.

| Owner / Primary Source | Observed Responsibility and Required Change |
| --- | --- |
| [Discovery](../../../../../../plugins/general/agentic-execution/skills/agentic-execution/references/discovery.md) | Linear queue and Single Focus reports exist; replace initial/discretionary milestone/readiness reviews with explicit Batch boundaries and mandatory unified completed-Batch review. Retain readiness criteria inside the last review. |
| [Definition](../../../../../../plugins/general/agentic-execution/skills/agentic-execution/references/task-definition.md) and [entrypoint](../../../../../../plugins/general/agentic-execution/skills/agentic-execution/SKILL.md) | Route accepted final Discovery Batch directly to fresh Final Definition; preserve concise routing/authority and remove conflicting separate-readiness wording. |
| [Protocol](../../../../../../plugins/general/agentic-execution/skills/agentic-execution/references/review-protocol.md) and [submission](../../../../../../plugins/general/agentic-execution/skills/agentic-execution/references/review-submission.md) | Preserve evidence/independence/completion/original guarantees. Route three exact phase dispositions without generic-verdict conflict; identify cycle/Batch/round originals and approved next scope, not new roles/envelopes. |
| [Reviewers](../../../../../../plugins/general/agentic-execution/skills/agentic-execution/references/reviewers.md) and [workspaces](../../../../../../plugins/general/agentic-execution/skills/agentic-execution/references/reviewer-workspaces.md) | Retain one Discovery lineage per cycle and distinct Final Definition lineage; replace initial/milestone/readiness retention wording with Batch rounds. No Execution architecture change is required by current evidence. |
| [Changes](../../../../../../plugins/general/agentic-execution/skills/agentic-execution/references/changes-and-corrections.md), [Recovery](../../../../../../plugins/general/agentic-execution/skills/agentic-execution/references/state-and-recovery.md) and [pending](../../../../../../plugins/general/agentic-execution/skills/agentic-execution/references/recovery/pending.md) | Recover current Batch scope/status, pending native identity, complete original and affected acceptance. Reuse valid Discovery; no automatic D00 repeat, invented empty Batch00 or migration. |
| [Artifacts](../../../../../../plugins/general/agentic-execution/skills/agentic-execution/references/task-artifacts.md), [Ledger](../../../../../../plugins/general/agentic-execution/skills/agentic-execution/references/task-ledger.md), [approvals](../../../../../../plugins/general/agentic-execution/skills/agentic-execution/references/human-approvals.md), [risks](../../../../../../plugins/general/agentic-execution/skills/agentic-execution/references/risk-tripwires.md) and [evidence](../../../../../../plugins/general/agentic-execution/skills/agentic-execution/references/evidence-and-checkpoints.md) | Retain ownership, Snapshot/Freeze and actual-event/pending navigation; update affected readiness/Batch references, not authority/status collections. Human approvals/launch and Final Human Acceptance remain. |
| [Examples](../../../../../../plugins/general/agentic-execution/skills/agentic-execution/references/examples/README.md) and [workflow](../../../../../../docs/agentic-execution/v0.5/workflow.md) | Correct current explanatory routes/examples; do not rewrite historical accepted Tasks or historical proposal baselines as current evidence. |
| [Integration tests](../../../../../../plugins/general/agentic-execution/skills/agentic-execution/tests/test_skill_integration.py), [review tests](../../../../../../plugins/general/agentic-execution/skills/agentic-execution/tests/test_review_ledger.py), [preflight](../../../../../../plugins/general/agentic-execution/skills/agentic-execution/tests/test_preflight.py) and [profiles](../../../../../../plugins/general/agentic-execution/skills/agentic-execution/tests/test_profiles.py) | Existing tests cover generic records/Context, preserved originals and pending identity; profiles already map Discovery Batch to Batch. Transfer guarantees and add focused record fixtures, not a runtime lifecycle authority engine/gate. |

Canonical script searches find Discovery gate selection in `common/profiles.py`,
not a separate lifecycle state machine. Existing mechanical helpers supply needed
collections, document sections, pointers and original writing. No new operation is
justified. A complete later audit covers the whole Skill/affected architecture,
not only this initial map.

## Proposed Minimal Design

[Plan O06](../../01-task/task-plan.md#o06--mandatory-discovery-batch-lifecycle) owns
strategy; [AD006](../../agentic-decisions.md) owns proposed choices. Use DB00,
DB01, ... and Assignment membership/current/provisional-next scope in existing
`plan.md`. Reports remain as-of, Context navigates, Ledger records actual transitions
and pending identities, Reviewer Ledger preserves checks, each round has one original.

DB00 is exclusively D00 orientation/drafts/queue/next proposal. Group later Single
Focus Assignments by prerequisites, uncertainty, information value, cost and useful
correction boundaries, without quotas. Before completed-Batch submission, propose
the next necessary scope or state that evidence suffices. One mandatory review
covers results, investigation/draft/decision/risk changes, proportionality,
further-work necessity, next scope or completion.

Exact dispositions: Corrections Required; Current Batch Accepted and Next Batch
Approved; Current Batch Accepted and Discovery Complete. Correct the same unaccepted
Batch/new round without advancement. Missing evidence/access prevents acceptance
and is identified as an unmet condition. Next work needs applicable approval; final
completion incorporates substantive readiness, then goes directly to Final Definition.
No separate planning/readiness review or Executor waiver. Re-entry reuses valid
orientation/evidence and investigates only changed necessary scope, not artificial work.

## Skill Creator and Guardrails

Available installed `$HOME/.codex/skills/.system/skill-creator/SKILL.md`
was read completely. Relevant guidance: risk-proportionate specificity, concise
discriminating instructions, progressive disclosure, one reference owner, removal
of redundant/generic material and scope/authority fidelity. TS003 applies across
O01-O06 and existing independent reviews, without an additional gate/campaign.

Availability was checked with repository Python:

```sh
.venv/bin/python $HOME/.codex/skills/.system/skill-creator/scripts/quick_validate.py plugins/general/agentic-execution/skills/agentic-execution
```

Observed exit 0, `Skill is valid!`, on unchanged canonical source. This establishes
validator/runtime availability and basic frontmatter/naming/scaffold checks only,
not new implementation, semantic correctness or adherence. No installation occurred;
the workstation path is a development reference, not a package dependency.

Cross-cutting simplicity cannot remove verification/authority/recovery. Reusing
planning/record owners and removing the separate readiness invocation reduces
duplication; explicit Batch identity/reviewed next scope satisfies Human requirements.
A state store, orchestration engine, report family or gate has no unsatisfied need.
Required reviewers assess clarity, contradictions, necessity, proportionality and
progressive disclosure across all Objectives; RT005 makes missing guarantees actionable.

## Verification and Limits

Later execution retains full Skill/helper/adapter/EvalKit/experiment regressions,
complete Skill/affected architecture audit and complete repeat after substantive
corrections, plus references/examples/manifests/packaging checks. Model-free fixtures
exercise DB00-only completion, multiple Batches, corrections, next-scope changes,
missing evidence, completion, reviewer continuity/replacement, interrupted invocation/
original/handoff and re-entry reuse. Use existing helpers for preservation/IDs/pending
navigation; independent review assesses instructions and realistic records. Static
checks/synthetic records do not prove actual behavioral compliance.

Preserve O01-O05 and the sole native pair; audit their O06/current-candidate
interactions, same-state synthetic fixtures, authority restrictions and evidence
limits. No external behavioral campaign, additional live small/large Task or field
test becomes a completion prerequisite. Full external Evaluation/publication remain
unauthorized. Actual implementation/full regressions/audit/native proof remain
execution obligations.

## Outcome

Focused Discovery establishes the feasible minimal design, owner map, available
tool and bounded verification. Brief/Plan add O06 and cross-cutting guardrails
without removing O01-O05. No blocking Definition input remains unresolved;
changed-scope independent readiness and Final Task Definition acceptance remain
required. This report grants neither acceptance nor implementation authority.

## HD003 Definition Addendum

The later [Human requirement](../../01-task/request.md#exchange-04---preemptive-context-preservation-and-reviewer-interruption)
adds conditional preemptive preservation across all roles/Objectives. This addendum
does not rewrite D06's original completion or r03 submission. Existing entrypoint,
Recovery, Task/Reviewer Ledger and workspace guidance already require timely
material persistence and post-reset recovery. Inspection confirms a minimal
actual-warning trigger can route to those owners without a new artifact/helper,
stage/gate/checkpoint, detection infrastructure or runtime feature.

Brief shared constraints own the requirement; Plan shared methodology routes a
short entrypoint cue to existing Recovery and preserves Reviewer-only workspace/
Ledger writes. No warning leaves ordinary work unchanged; ordinary persistence and
post-reset recovery remain required. TokenBudget/version context is Human-provided,
not installed behavior verification, dependency or an authorized experiment. The
definition is sufficiently specified from current sources; no artificial Assignment
or repeated D00-D06 is needed. Existing independent reviews still assess the changed
scope, ownership, consistency and bounded verification.

## HD006 Re-Entry Disposition

Concern 4 identifies a confirmed missing transition in the proposed O06 design.
Canonical [Changes](../../../../../../plugins/general/agentic-execution/skills/agentic-execution/references/changes-and-corrections.md)
explicitly allows no new Discovery when none is needed, while
[Final Definition](../../../../../../plugins/general/agentic-execution/skills/agentic-execution/references/task-definition.md)
already covers Discovery accounting, strategy, primary evidence and approval impact.
Removing separate readiness without assigning this branch an independent assessment
would either force artificial work or leave changed-scope sufficiency self-waived.

Concrete positive path: prior nonempty Discovery Batches were completed and reviewed;
a material methodology amendment can be assessed from their retained primary findings
without new investigation. Record applicability and limits in the existing queue/Ledger,
then submit directly to a fresh Final Definition Reviewer. Its existing review must
explicitly assess all readiness criteria, evidence sufficiency/necessity on the revised
definition and approval impact. Obtain required authority before returning to Execution
Planning. Do not fabricate a Batch or a new completed-Batch verdict. Every actual
completed Batch still requires its mandatory review; earlier acceptance alone does
not establish current applicability.

Negative path: the amendment relies on a new native capability with no primary evidence.
An Executor assertion or an empty DB00 cannot resolve that question. Conduct the needed
nonempty Discovery, obtain mandatory unified completed-Batch review, then return to
Final Definition. No extra gate, role, fourth Batch disposition or separate Readiness
stage is required. Current Plan O06/RT005 specify this target and model-free scenarios.
This unfinished Task retains its installed separate-readiness contract; no adoption
or historical migration is authorized. Existing evidence suffices for this Definition
correction, not for later implementation or runtime claims.
