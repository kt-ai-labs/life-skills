# D01 - Source Workflow and Baselines

## Question and Scope

What does the source-defined workflow require, and where is avoidable complexity? Compare exact 0.4/0.5 source identities, reconstruct P00 responsibilities and inventory all proposal questions. Source inspection only; no implementation or comparative empirical evaluation.

## Baseline Identity

- **B04:** `ce4857d1a8c094453f0ecf8da968adb2a4989792`, verified as the public repository's `main` by authenticated read-only GitHub API on 2026-12-10. Its entrypoint explicitly says **0.4.0 development candidate; not a published release**. GitHub release and tag lists returned empty. Use the requested 0.4 baseline by exact source identity, not an unsupported published-release claim.
- **B05:** `99bc92ff02bd5da78ea4dcb134dd99d0cef0df83`, this Task's clean initial private source and installed governing Skill. Complete installation matched canonical source. The Task remains governed by B05 even when later implementation changes.
- The canonical operational diff B04..B05 changes nine files: P22 recording policy, P24 minimal native response and P32a conditional waiting deferral, plus the version label and corresponding routes. No helper-code change occurs in that diff. The rest of the baseline's deterministic operations and lifecycle remain.
- Deterministic source counts: entrypoint B04 = 14,244 UTF-8 bytes/characters, 61 lines; B05 = 15,024 bytes/characters, 62 lines. Current scripts contain 40 artifact CLI entrypoints. These are source-size observations, **not tokens, reasoning cost, adherence or empirical improvement**. The older P31 proposal's 14,759-character figure is an as-of figure, not the current candidate.

## Current End-to-End Workflow

```mermaid
flowchart TD
    R[Human request and actual authority] --> I[Resolve version, runtime, storage and records]
    I --> D00[Brief orientation; draft Brief, Plan and queue]
    D00 --> DI[Independent initial Discovery review]
    DI -->|Corrections| D00
    DI --> D[One focused Discovery Assignment at a time]
    D -->|New material questions| D
    D --> DR[Retained independent readiness review]
    DR -->|Not ready| D
    DR --> FD[Fresh Final Task Definition review]
    FD -->|Affected corrections| D
    FD --> H[Separate Brief and Plan acceptance; explicit launch]
    H --> BP[Current Batch planning and independent acceptance]
    BP --> E[Sequential focused Steps and evidence]
    E --> BR[Retained Batch execution review]
    BR -->|Current correction| E
    BR -->|Changed plan or prior defect| BP
    BR --> C[Preserve accepted batch]
    C -->|Work remains| BP
    C --> FS[Fresh whole-Task substantive review]
    FS --> FC[Distinct completeness review on same state]
    FC --> FH[Final Human Acceptance]
    FH --> CLOSE[Close records; verified final preservation]
    CLOSE --> DONE[Completed]
    E -->|Material definition change| D
    FC -->|Correction or revalidation| BP
    FH -->|Feedback| BP
    DI -.-> W[Review subflow: identify/freeze, intent, dispatch, record handle, wait, original, disposition]
    BR -.-> W
    W -->|Lost context or interruption| REC[Recover actual version, authority, pending identities and evidence]
    REC -->|Valid state and authority| W
    REC -->|Human restriction or suspension| HOLD[Stop affected work; explicit human resume]
    HOLD --> REC
```

This diagram describes the **contract**, not a reconstruction of observed agents. Consumer-policy alternatives retain actual scope and separate dispositions. Review correction edges do not bypass prerequisites. An initial review can also explicitly establish readiness when all conditions already hold; no redundant readiness round is required. Task-specific external evaluation suspension under HD003 will occur after implementation verification, not as a new generic lifecycle node.

## Responsibility and Decision Matrix

Classes: **AR** agentic reasoning; **DE** deterministic execution; **DV** deterministic verification; **ISV** independent substantive verification; **HA** Human Authority; **M** mixed/unresolved. Mechanical preparation never owns the corresponding semantic decision.

| Node / Transition                                | Inputs and Output                                                   | Actual Owner / Class                     | Mechanical Boundary and Remaining Judgment                                                                                       |
| ------------------------------------------------ | ------------------------------------------------------------------- | ---------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------- |
| Resolve Task, restrictions, revision and runtime | Request, source identity, host evidence -> authorized stage         | Executor AR/M; human HA                  | Git/source/path/runtime receipts DV; applicability, consent and restrictions semantic                                            |
| Bootstrap HD/Ledger/AD                           | Authorized scope -> canonical records and initial event             | Executor semantics; helpers DE/DV        | Exclusive creation, IDs, UTC and persistence mechanical; actual authority/event truth not inferred                               |
| D00 orientation and framing                      | Request/source context -> Brief, Plan, queue                        | Executor AR                              | Document headers/IDs/matching DE/DV; faithful intent and adequate obligations semantic                                           |
| Initial review                                   | Submitted versions + drafts -> explicit initial verdict             | Reviewer ISV                             | Preparation/structure/identity DV; scope and proportionality independent judgment                                                |
| Discovery queue transition                       | Question/prerequisites -> one Assignment                            | Executor AR/M                            | ID/status/navigation consistency DV; information value, scope and stop condition AR                                              |
| Discovery evidence/report                        | Sources -> findings, limitations, indexed report                    | Executor AR; tools DE/DV                 | Extraction/source versions mechanical; relevance, inference, causal attribution and completeness AR                              |
| Readiness                                        | Completed/resolved questions + drafts -> readiness verdict          | Reviewer ISV                             | Queue/report links and structural coverage DV; material unknowns and strategy sufficiency ISV                                    |
| Final Definition                                 | Request, decisions, strategy, evidence -> whole-definition verdict  | Fresh Reviewer ISV                       | Objective identity/dependency/record structure DV; outcome sufficiency, feasibility, authority scope ISV                         |
| Brief/Plan acceptance and launch                 | Identified accepted definition -> actual dispositions               | Human HA or explicitly authorized policy | Presence/reference/order DV; permission not created by records or machine agreement                                              |
| Plan Current Batch                               | Effective definition/remaining obligations -> executable horizon    | Executor AR; Reviewer ISV                | Stable B/E IDs, local dependency/coverage checks DE/DV; decomposition and feasibility AR/ISV                                     |
| Step execution                                   | Verified prerequisites -> output/evidence                           | Executor AR/DE mixed                     | Domain tools may be deterministic; actual meaning, uncertainty and risk AR                                                       |
| Record Step status/history                       | Actual result -> operational status + event reference               | Executor; helpers DE/DV                  | Update/allocation/preservation mechanical; completion assertion and evidence adequacy not mechanical                             |
| Batch execution acceptance                       | Submitted output/records -> gate verdict                            | Retained Reviewer ISV                    | Witness references, exact version, structural coverage DV; correctness/required work ISV                                         |
| Checkpoint and advancement                       | Acceptance + permitted files -> preserved accepted state            | Executor DE/DV; human permission HA      | Git/diff/remote identity mechanical; eligibility and outstanding semantic obligations remain                                     |
| Correct current or historical work               | Defect and affected dependencies -> correction/revalidation         | Executor AR; applicable Reviewer ISV     | Stable identities and retained historical versions DV; impact, material re-entry and scope judgment                              |
| Review dispatch/wait/consume                     | Scope/profile/version -> handle, completed original, disposition    | Executor M; Reviewer ISV                 | Supported selection, handle/terminal receipt, writer bytes DV; independence/coverage/version applicability not from a file alone |
| Reviewer recovery                                | Assigned identity/events/evidence -> continued or replaced review   | Reviewer AR/M; Executor lineage control  | Prefix/identity/version checks DV; applicability of prior checks and independent conclusions ISV                                 |
| Compaction/Task recovery                         | Governing sources/authority/pending evidence -> next enabled action | Executor AR/M                            | Read projections and source/pointer checks DV; effective authority and uncertainty reconciliation semantic                       |
| Pause/suspension/resume                          | Actual restriction + pending work -> preserved hold/resume          | Human HA; Executor M                     | Retain state/versions mechanically; no implicit resume from notification or recovery                                             |
| Final substantive/completeness                   | Whole effective outcome/evidence -> distinct same-state decisions   | Two independent Reviewers ISV            | Coverage/references/version agreement DV; outcome correctness, sufficiency and completeness independent                          |
| Final Human Acceptance/Close                     | Identified verified result + limitations -> human decision, closure | Human HA; Executor DE/DV/M               | Exact preservation and no remaining structural work DV; human acceptance and semantic obligations not inferred                   |

## Source-Supported Removal and Simplification Opportunities

1. **Single-owner records already exist, but projections do not cover all owners.** Keep canonical histories; reuse `--list`, explicit IDs and addressed reads instead of physical index/reference pairs or mandatory new ledgers. New files create two-write consistency/recovery obligations before demonstrating value.
2. **Mechanical support is incomplete at high-traffic mutable surfaces.** Request append and Execution Plan operations are excluded from current helpers. Reuse shared parsing/storage where bounded operations remove real work; do not create a generic workflow engine.
3. **Current Context is retrieval, not full validation.** Document/collection parsers already check identities, required structure and some counterpart coverage. A common read-only projection/check can reuse these instead of reimplementing Markdown or relying on repeated model interpretation.
4. **Gate truth currently lives mostly in prose.** Native handles, original verdict/version and HD scope are distinct primary facts. Structural checks can check declared witnesses, but cannot reconstruct effective permission or completeness from generic text. Unknown/unsupported must remain explicit.
5. **Instruction duplication should be removed at its owner, not redistributed.** Shared review/submission/waiting/record contracts are sound boundaries. Repeated operational explanations, always-loaded detail and excessive acceptance narratives can be narrowed without removing the required guarantees.
6. **No gate-count reduction is established by source size.** Larger coherent batches, proportional review scope and reuse of still-valid checks can reduce lifecycle overhead within existing gates. Light final correction bypasses need empirical justification and are not selected by assumption.

## Complete Proposal Research Inventory

All are research inputs, not implementation approval. Final dispositions are in D04.

| Entry              | Question / Remaining Research                                                              |
| ------------------ | ------------------------------------------------------------------------------------------ |
| P00                | Workflow/responsibility decomposition and coherent total-cost architecture                 |
| P15                | Whether passive evidence suffices before collection/hooks/export                           |
| P12                | Human attention measures without burdensome instrumentation                                |
| P09/A11            | Native goal/continuation usefulness, authority and portable fallback                       |
| P08/A10/A12        | Evaluation extensions, especially Claude adapter/platform cost                             |
| P07/P08 coverage   | Batch/transition/review/authority witnesses and enforcement limits                         |
| P07 CLI            | Content/receipt-aware help from existing definitions                                       |
| P16 correction     | Whether bypassing ordinary correction batches preserves guarantees                         |
| P17                | Already implemented workspace/Ledger; live recovery/confinement/platform/cost remain       |
| P18                | Existing Request append mechanics, preservation and recovery                               |
| P19                | Bounded Execution Plan operations versus manual edits                                      |
| P20                | Optional reuse of completed Reviewer checks without influence/shared state                 |
| P21                | Self-contained decision views versus new details-file conventions                          |
| P07/I1 integrity   | Reuse parsers for one read-only structural check; legitimate draft/conditional cases       |
| P22                | Implemented recording policy; full audit and actual adherence remain                       |
| P23                | Existing Git default and branch-awareness without new confirmation                         |
| P24                | Implemented minimal native response; actual compliance and original integrity remain       |
| P25                | Existing no-reviewer-delegation rule versus new host controls                              |
| P26                | Extra execution workspace/Ledger versus root material events and existing work evidence    |
| P27                | Single-owner facts, on-demand projection/search versus physical split/unbounded emission   |
| P28                | Additional Discovery Ledger versus queue/reports/root events                               |
| P29                | Natural pause, existing safe preservation/reconciliation and explicit resume               |
| P30                | Effective HD derived view versus exact source projection and semantic applicability        |
| P31                | Entrypoint compactness/maintenance budget versus unsupported retention claims              |
| P32a/P32b          | Implemented live-pending deferral; actual waiting/compaction and low-priority optimization |
| P33                | Optional gate profile overrides versus simple confirmed mappings                           |
| P34                | Claude recommendation consistency; no model unreliability compensation                     |
| P35                | Latest safe consolidated human intervention with actual prerequisites                      |
| P36                | Current tracked/package reference integrity, historical/private availability               |
| Pending full audit | Complete affected contract, C/H/M correction and repeat full audit                         |

## Primary Evidence and Limitations

Read-only commands: GitHub `commits/main`, `tags`, `releases`; `git show B04:<canonical>/SKILL.md`; `git diff B04 B05 -- <canonical>`; deterministic source counts; complete proposal sections. Source owners: [P00 workflow](../../../../../../docs/agentic-execution/v0.5/workflow.md), [proposal](../../../../../../docs/agentic-execution/v0.5/proposal.md), installed start/definition/discovery/execution-planning/execution/review/artifact/helper/changes/recovery/termination/final contracts at B05. These sources establish the matrix, not observed behavior or cost savings. No remote source or other working tree was changed.

No published-release identity was established; exact public-main B04 is a sufficient explicitly stated comparison basis. Empirical source findings remain for private D02; implementation choices and external acceptance criteria remain for D03-D05.

## Outcome

Source workflow, baseline identity and complete research inventory established. D02 can test actual usage against this matrix without treating sources as runtime evidence.
