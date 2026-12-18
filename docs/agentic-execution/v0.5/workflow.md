# Agentic Execution — logical workflow

**Status:** Logical overview of Agentic Execution 0.5.0, not operational authority, an implemented workflow engine or installed-runtime evidence. The current canonical Skill owns its contract; unfinished Tasks retain their recorded governing revision.

**Historical comparison baseline:** [`ce4857d`](https://github.com/kt-ai-labs/life-skills/tree/ce4857d1a8c094453f0ecf8da968adb2a4989792). Current diagrams include canonical Discovery Batch revisions; historical versions and accepted Tasks are not migrated. Diagrams describe intended behavior, not model traces or runtime enforcement.

## 1. Start with the outcome, not the agent

The workflow exists to produce a verified outcome addressing the human's problem, within authorized scope, with recoverable evidence. It is not a sequence of LLM prompts or file operations. A human, a deterministic mechanism or an agent may perform a responsibility where appropriate; human authority and independent judgment cannot be inferred from mechanical success. The existing operational contract still governs actor ownership until deliberately revised.

Read the diagrams as logical dependencies and feedback paths. A review is an independent decision, not an unconditional transition; a pending input is a dependency, not an additional approval gate. Technical details such as record formats, helper calls, prompts, model profiles and harness-specific waiting are mechanisms supporting the workflow, not its purpose. The workflow below does not depend on AI-first implementation assumptions.

## 2. End-to-end workflow

```mermaid
flowchart TD
    Start([Problem and authorized request]) --> Define[Define outcome and strategy]
    Define --> VerifyDefinition[Independently verify definition]
    VerifyDefinition --> DefinitionOK{Definition accepted?}
    DefinitionOK -->|Changes required| Define
    DefinitionOK -->|Accepted| Authorize[Accept Brief and Plan; authorize launch]
    Authorize -->|Required dispositions established| Plan[Plan next work]
    Authorize -->|Governing changes| Define
    Plan --> Work{Executable work or revalidation remains?}
    Work -->|Yes| Execute[Execute accepted batch]
    Execute --> VerifyBatch[Independently verify batch outcome]
    VerifyBatch --> BatchOK{Batch accepted?}
    BatchOK -->|Changes required| Correct[Correct affected work]
    Correct -->|Within accepted plan| Execute
    Correct -->|Changed batch plan or prior defect| Plan
    BatchOK -->|Accepted| Preserve[Preserve verified batch and evidence]
    Preserve --> Plan
    Work -->|No| VerifyOutcome[Independently verify whole Task outcome]
    VerifyOutcome --> FinalOK{Both independent final gates accepted?}
    FinalOK -->|Substantive work needed| Plan
    FinalOK -->|Record-only issue| VerifyOutcome
    FinalOK -->|Accepted| Human[Human accepts identified verified outcome]
    Human -->|In-scope feedback| Plan
    Human -->|Material definition change| Redefine[Re-enter Definition]
    Correct -->|Material definition change| Redefine
    FinalOK -->|Material definition change| Redefine
    Redefine -->|Revised definition verified and authorized| Plan
    Human -->|Explicit acceptance| Close[Close and verify preservation]
    Close -->|Affected acceptance invalidated| VerifyOutcome
    Close -->|Verified| Done([Completed])
```

**Reading the overview:** Plan next work includes independent Planning Acceptance before an Execution Batch can execute; Define includes mandatory Discovery Batches with unified completed-Batch reviews incorporating final readiness. The overview collapses review rounds, waiting, authority resolution and recovery; sections 3–6 make those boundaries explicit. Rejected or unavailable prerequisites block dependent work; success edges are conditional. No additional role or gate is introduced.

## 3. Define an outcome that can be verified

Purpose: turn the original problem and inputs into an independently justified, feasible and authorized definition. Discovery is planning context, not implementation. Brief describes WHAT/WHY; Plan describes strategic HOW; both include the obligations needed to establish the outcome.

```mermaid
flowchart TD
    New([New Task]) --> Setup[Establish Task scope, authority, governing revision and runtime consent]
    Setup --> D00[Initial orientation D00]
    D00 --> Draft[Complete DB00: D00 only, drafts, queue and proposed next scope]
    Draft --> Config[Establish checkpointing mode and confirm reviewer profiles]
    Reentry([Material Definition re-entry]) --> Revise[Preserve effective definition; suspend affected work; revise affected drafts and queue]
    Revise --> Need{New Discovery Assignments needed?}
    Need -->|No| Sufficiency[Record retained primary-evidence applicability and limits]
    Sufficiency --> FDef[Fresh independent Final Task Definition review]
    Need -->|Yes| Research[Execute actual nonempty Discovery Batch within approved scope]
    Config --> DReview[Unified independent completed-Batch review]
    Research --> Update[Preserve results and draft changes; propose next scope or completion]
    Update --> DReview
    DReview --> DR{Exact Discovery disposition}
    DR -->|Corrections Required| Refine[Correct same unaccepted Batch and proposed next scope]
    Refine --> DReview
    DR -->|Current Batch Accepted and Next Batch Approved| Research
    DR -->|Current Batch Accepted and Discovery Complete| FDef
    FDef --> FD{Current definition accepted?}
    FD -->|Changes required| FixDef[Correct affected definition and evidence]
    FixDef -->|No new Assignments; explicit Final reassessment| FDef
    FixDef -->|Missing primary question or evidence| Research
    FD -->|Accepted| Initial{Initial Definition?}
    Initial -->|Yes| BP[Establish separate Brief and Plan acceptances]
    BP --> Launch[Establish initial launch authority]
    Launch -->|Current governing definition authorized| Exec([Execution Planning])
    Initial -->|No| Impact[Apply independent approval-impact assessment and required renewed dispositions]
    Impact --> Continue[Establish continued execution authority; reconcile affected evidence]
    Continue --> Exec
    BP -->|Governing content changes| FixDef
    Launch -->|Governing content changes| FixDef
    Impact -->|Governing content changes| FixDef
```

- Each Definition Cycle has one Discovery lineage retained across completed-Batch/correction rounds, and a distinct fresh Final Definition lineage. Every actual completed Batch, including DB00 and the last, requires review. The last incorporates all readiness criteria; there is no separate Discovery planning/readiness invocation. DB00-only sufficiency may complete Discovery directly.
- No-new-Assignment re-entry records identifiable retained primary findings/completed-Batch evidence and compatibility limits. Fresh Final Definition explicitly reassesses sufficiency, every readiness criterion, Discovery accounting, further-work necessity and approval impact. Missing context requires actual nonempty Discovery/review, not an empty Batch or old acceptance alone. Revised next scope needs affected approval before execution.
- The five configurable initial dispositions are runtime continuation, reviewer profiles, Brief acceptance, Plan acceptance and initial launch. Applicable, explicitly authorized consumer policies can supply their respective dispositions, subject to the actual scope and independent delegated-scope assessment where required. Otherwise the human decides. No implicit approval, authority or launch. Final Human Acceptance is not delegable.
- Reserved decisions, missing authority or material unknowns stop affected work until resolved; a clear justified proposal awaiting approval may still be independently accepted as a definition. Re-entry preserves the original launch and obtains renewed authority only where required. Profile-only changes are not Definition re-entry.

Sources: [Start and resume](../../../plugins/general/agentic-execution/skills/agentic-execution/references/start-and-resume.md), [Task Definition](../../../plugins/general/agentic-execution/skills/agentic-execution/references/task-definition.md), [Discovery](../../../plugins/general/agentic-execution/skills/agentic-execution/references/discovery.md), [Human approvals](../../../plugins/general/agentic-execution/skills/agentic-execution/references/human-approvals.md), [Consumer policies](../../../plugins/general/agentic-execution/skills/agentic-execution/references/consumer-policies.md).

## 4. Execute and verify in bounded batches

Purpose: achieve the accepted objectives with independently verified, preserved increments. Rolling-wave planning keeps the current work actionable and the remaining coverage visible without prematurely elaborating future work.

```mermaid
flowchart TD
    Entry([Authorized effective definition or correction need]) --> Reconcile[Reconcile remaining obligations, dependencies and suspended work]
    Reconcile --> Remaining{Work or revalidation remains?}
    Remaining -->|No| Final([Final Acceptance])
    Remaining -->|Yes| Plan[Elaborate one Current Batch and update remaining overview]
    Plan --> PReview[Independent Planning review]
    PReview --> POK{Planning accepted for current version?}
    POK -->|Changes required| Plan
    POK -->|Accepted| Ready[Select next Single Focus Step; verify prerequisites]
    Ready --> Step[Execute bounded authorized work and checks]
    Step --> Evidence[Record actual result and evidence]
    Evidence --> Change{Material change or defect?}
    Change -->|No| More{Current Batch work remains?}
    More -->|Yes| Ready
    More -->|No| EReview[Independent Execution review]
    EReview --> EOK{Execution accepted?}
    EOK -->|Accepted| Save[Preserve accepted batch under checkpointing mode]
    Save -->|Verified| Reconcile
    EOK -->|Changes required| Assess[Assess affected scope and dependencies]
    Change -->|Yes| Assess
    Assess --> Kind{Correction or change type?}
    Kind -->|Within accepted current plan| Fix[Correct affected current work and evidence]
    Fix --> More
    Kind -->|Material current plan or prerequisite change| Plan
    Kind -->|Defect in accepted work| Prior[Create new correction batch; suspend dependents as needed]
    Prior --> Reconcile
    Kind -->|Material governing definition change| Def([Definition re-entry])
    Kind -->|Record-only finding| Record[Reconcile actual records; obtain required independent disposition]
    Record --> EReview
```

- There is one executable Current Batch, with provisional future horizons and stable B/E identities. A new batch has a fresh Combined Execution Batch Reviewer; Planning and Execution reviews share that lineage when compatible. Material plan or prerequisite changes require renewed Planning Acceptance before affected Steps; routine decisions within the accepted plan do not.
- A defect in accepted historical work produces a new correction/revalidation batch. Preserve original accepted history and affected evidence, reconcile downstream dependencies, and restore or supersede suspended work explicitly. A correction batch can itself have a prerequisite correction. Only eligible work becomes Current.
- Before advancing, verify independent Execution Acceptance and preservation: Git mode requires the scoped verified Checkpoint; Disabled by human requires ordinary verified persistence, not a substitute checkpoint. A preservation failure blocks advancement. Optional Low recommendations do not mandate corrections; record applicable dispositions. Pure efficiency issues are not a separate gate.

Sources: [Execution planning](../../../plugins/general/agentic-execution/skills/agentic-execution/references/execution-planning.md), [Execution](../../../plugins/general/agentic-execution/skills/agentic-execution/references/execution.md), [Changes and corrections](../../../plugins/general/agentic-execution/skills/agentic-execution/references/changes-and-corrections.md), [Evidence and checkpoints](../../../plugins/general/agentic-execution/skills/agentic-execution/references/evidence-and-checkpoints.md).

## 5. Verify the whole outcome and close

Purpose: verify that the result actually addresses the original problem and all effective obligations, not merely that the planned activities ran. The final human decision is on the identified independently verified result.

```mermaid
flowchart TD
    Entry([All mandatory work addressed; accepted batches preserved]) --> S[Independent Final Substantive review]
    S --> SOK{Substantive acceptance?}
    SOK -->|Accepted| C[Distinct independent Final Completeness review]
    SOK -->|Changes required| Classify[Classify actual finding or feedback]
    C --> COK{Completeness accepted on same substantive state?}
    COK -->|Accepted| H[Present verified outcome and material limitations]
    COK -->|Changes required| Classify
    H --> HOK{Explicit Final Human Acceptance?}
    HOK -->|Feedback or conditional acceptance| Classify
    HOK -->|Pending or refusal without actionable feedback| Wait[Await actual human decision]
    Wait --> HOK
    HOK -->|Accepted| Close[Verify required facts and persist Close records]
    Close --> Changed{New blocking issue or changed decision basis?}
    Changed -->|Yes| Classify
    Changed -->|No| Mode{Checkpointing mode}
    Mode -->|Git| Git[Create or recover and verify final scoped Checkpoint]
    Mode -->|Disabled by human| Persist[Verify ordinary persistence]
    Git -->|Verified| Done([Completed])
    Persist -->|Verified| Done
    Classify --> Type{Nature of correction or request?}
    Type -->|Substantive in-scope work or revalidation| Batches([New correction batches])
    Batches -->|Work accepted and preserved| S
    Type -->|Material governing change| Def([Definition re-entry])
    Def -->|Effective definition and affected work reconciled| S
    Type -->|Record-only or historical disposition| Records[Reconcile actual records and affected independent acceptance]
    Records -->|Substantive acceptance affected| S
    Records -->|Completeness affected only| C
    Type -->|Distinct new problem or major expansion| Choice[Human decides revise current Task or finish current and start successor]
    Choice -->|Revise current| Def
    Choice -->|Finish current| H
```

- Fresh Final Substantive and distinct Final Completeness lineages cover the whole Task. Follow-ups may retain a compatible reviewer only under the gate-specific rules, with whole-scope reacceptance; broad or interacting changes require fresh independent review. Corrections affecting substance re-establish substantive acceptance before completeness, then human acceptance of the resulting state.
- Accurate ordinary lifecycle recording does not itself invalidate acceptance. For completeness-only changes after human acceptance, that human decision may be retained only under the narrow Close compatibility rule: relevant result, definition, evidence and decision-material facts unchanged; renewed completeness acceptance and documented compatibility basis required. Otherwise obtain explicit acceptance of the changed state. The diagram shows the conservative main route through the human gate; it is not a requirement to ask again for an already established valid decision.
- Completion requires verified Close and preservation, not a terminal status label or an intent to commit. A failed/interrupted checkpoint remains pending. Completed and explicitly Abandoned Tasks are terminal; further work is a new bounded Task, not reopening history. Successor work waits for closure or explicit abandonment and reconciliation of any affected in-flight actions.

Sources: [Final acceptance](../../../plugins/general/agentic-execution/skills/agentic-execution/references/final-acceptance.md), [Changes and corrections](../../../plugins/general/agentic-execution/skills/agentic-execution/references/changes-and-corrections.md), [Evidence and checkpoints](../../../plugins/general/agentic-execution/skills/agentic-execution/references/evidence-and-checkpoints.md), [Termination](../../../plugins/general/agentic-execution/skills/agentic-execution/references/recovery/termination.md).

## 6. Cross-cutting control: review, waiting, authority and recovery

These are reusable logical subflows. They are not additional lifecycle stages, independent approval gates or a separate workflow/state database. Every phase uses the applicable parts.

### Independent review

```mermaid
flowchart TD
    Gate([Applicable existing review gate]) --> Submit[Identify submitted scope and versions; Freeze; establish independent assignment]
    Submit --> Dispatch[Persist pending intent and invoke one independent Reviewer]
    Dispatch --> Pending[Preserve invocation identity; wait effectively for material event]
    Pending --> Actual{Actual completed independent response established?}
    Actual -->|Still pending| Pending
    Actual -->|Uncertain or interrupted| Recover[Reconcile original invocation, evidence and lineage]
    Recover -->|Still running| Pending
    Recover -->|Completed response established| Original
    Recover -->|Replacement required and prior invocation reconciled| Submit
    Recover -->|Unresolved blocker| Block([Block affected gate])
    Actual -->|Yes| Original[Read immutable Reviewer-authored original; verify scope and current applicability]
    Original --> Verdict{Explicit gate verdict valid?}
    Verdict -->|Accepted| Advance([Persist disposition; return to calling gate])
    Verdict -->|Changes required| Correct([Return findings to calling phase for correction])
    Verdict -->|Blocked or invalid| Block
```

Each Reviewer owns its workspace, Review Ledger and assigned original; the Executor owns Task lifecycle records, invocation, consumption and dispositions. Git submissions identify a Snapshot; Disabled submissions identify actual available inputs. Freeze applies to reviewed content in either mode, not to the Reviewer's authorized workspace or accurate later lifecycle recording. Workspace progress, a file or a tool receipt alone does not establish independent completion or a valid semantic verdict. No second active review.

### Pending work, recovery and restrictions

```mermaid
flowchart TD
    Event([Pending operation, human response, interruption or restriction]) --> Restricted{Human restriction or actual suspension?}
    Restricted -->|Yes| Stop[Stop affected work; reconcile or preserve pending activity within authority]
    Stop --> Direction{Actual authorized human disposition?}
    Direction -->|Explicit abandonment| Abandoned([Abandoned])
    Direction -->|Resume or restriction resolved| Recover[Recover actual governing state and pending identities]
    Direction -->|Absent| Hold([Remain restricted])
    Restricted -->|No| Recover
    Recover --> Integrity{Required state, evidence and authority established?}
    Integrity -->|No| Block([Report concrete blocker; no affected work])
    Integrity -->|Yes| Next{Next enabled action?}
    Next -->|Verified result available| Consume[Consume and reconcile actual result]
    Next -->|Human decision needed| Ask[Ask focused question; await required decision]
    Ask --> Event
    Next -->|Invoked work pending; no other permitted useful action| Wait[Use supported effective wait or continuation]
    Wait --> Event
    Next -->|Ready authorized work| Return([Resume owning phase])
    Consume --> Return
```

Recovery is reconciliation, not repetition: restore effective definition, authority, actual phase, accepted versions, pending identities and affected obligations from authoritative records and evidence. Finish supported missing bookkeeping, reuse valid work and take the next enabled action. Human restrictions and historical suspension retain their actual resumption requirements; unrelated answers/notifications do not lift them. Inefficiency and recurring waits add no suspension or permission gate. An actually received context-loss warning prompts material persistence through existing owners, with Reviewer-only workspace writes; no warning leaves ordinary work unchanged. Abandonment requires explicit authority. A notification, empty wait return or timeout alone is not proof of completion.

Sources: [Review protocol](../../../plugins/general/agentic-execution/skills/agentic-execution/references/review-protocol.md), [Review submission](../../../plugins/general/agentic-execution/skills/agentic-execution/references/review-submission.md), [Reviewer workspaces](../../../plugins/general/agentic-execution/skills/agentic-execution/references/reviewer-workspaces.md), [Waiting and continuation](../../../plugins/general/agentic-execution/skills/agentic-execution/references/waiting-and-continuation.md), [Recovery](../../../plugins/general/agentic-execution/skills/agentic-execution/references/state-and-recovery.md), [Termination](../../../plugins/general/agentic-execution/skills/agentic-execution/references/recovery/termination.md).

## 7. P00 boundary for the next exercise

The diagrams are the logical starting point, not the proposed technical architecture. Keep outcome, lifecycle guarantees and actual responsibilities separate from implementation mechanisms. For each node and edge, ask what information is required, what decision or transformation is being performed, who owns it, how it can be verified, and whether a model is needed at all. Classify mechanical versus semantic responsibilities and identify where existing tools already perform the mechanical part. Then examine whether a responsibility can be eliminated, combined, implemented deterministically or requires judgment. Do not replace every model instruction with a script merely because it exists.

Examples of questions for that next analysis: which transitions can be established solely from explicit, independently valid dispositions; which checks need semantic evidence or authority assessment; which writes already have sufficient deterministic receipts; how much of pending-operation reconciliation can use actual runtime facts; where does a deterministic mechanism require host support or safe fallback? These are research questions, not assigned implementation features.

Compare the candidate architecture against this outcome-oriented workflow and the pinned 0.4 operational contract. Measure Total Cost per Verified Outcome using eligible synthetic scenarios and actual execution evidence. Preserve Outcome Integrity, independent verification, human authority and recovery; do not infer savings or enforcement from the diagrams. The responsibility matrix, implementation candidates, TO-BE comparison and empirical evaluation remain open under [P00](proposal.md#p00--workflow-decomposition-agentic-reasoning-versus-deterministic-execution).

See also [Engineering principles](../../../AGENTS.md), [Skill entrypoint](../../../plugins/general/agentic-execution/skills/agentic-execution/SKILL.md) and [0.4 architecture scope](../v0.4/architecture-scope.md). All source links identify owning files; use the pinned baseline above when comparing revisions.
