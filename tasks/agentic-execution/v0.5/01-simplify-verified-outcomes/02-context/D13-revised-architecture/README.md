# D13 - Revised Removal-First Architecture

## Decision Summary

Retain **canonical records, bounded mechanics, focused judgment**. The extension changes four material dispositions: P30 gains explicit optional whole-decision relationships/computed views; P27 gains optional literal complete-record filtering; P33 gains optional complete gate overrides inside the Plan; O03 includes one non-version-bound Product Backlog with historical reconciliation. Canonical layout/private persistence and purpose-led information design refine existing owners. Native goals remain deferred after current capability research. Four Objectives and existing lifecycle/review/authority guarantees remain.

This is a proposed implementation architecture awaiting current independent and Human Acceptance. No implementation, Execution Plan, governing-version adoption or external comparative evaluation has occurred. [D04](../D04-architecture/README.md) and [D05](../D05-verification-handoff/README.md) are historical as-of proposals; this report and revised Brief/Plan supersede their affected recommendations, not their evidence or original reviews.

## Amendment Trace And Dispositions

| Feedback Section | Evidence / Current Disposition | Owning Scope |
| --- | --- | --- |
| 1 / 13 / 14: integrate, reuse, simplify | D06-D12, this synthesis; reuse valid D00-D05, no new Task or generic gates | All Objectives, current readiness and Final Definition |
| 2: P33 required | [D08](../D08-profile-overrides/README.md): optional complete gate override then role default, invalid override blocks | O01 contract, O02 shared resolver, O03 examples/consistency |
| 3: P30 direction | [D07](../D07-decision-projections/README.md): atomic faithful choices, explicit append-only whole-decision relationships, computed recorded-effective view | O01/O02; semantic scope remains agentic/independent/human |
| 4: P27 retrieval | [D09](../D09-record-retrieval/README.md): optional literal complete-record/compact match output; no new metadata/index/query language | O02; private corroboration stays private |
| 5: native goals | [D10](../D10-native-goals/README.md): Batch strongest future horizon; defer automatic integration for control/lifecycle cost | No integration commitment; portable execution unchanged |
| 6: human information | [D11](../D11-human-information/README.md): purpose-led existing-owner guidance and examples, clear decision facts/evidence links; optional grouped navigation to flat O-records | O01/O03; no deliverable registry or hierarchy |
| 7 / 8: layout and private evidence required | [D12](../D12-layout-format/README.md): canonical needed-only default, persistent centralized private companions, authorized override/exclusion/access/retention limits | O01/O03 and supported O02 path checks; current override unchanged |
| 9: Markdown/formatting | D12 actual Prettier/parser feasibility; regression for all changed structures and preservation | O02/O04; no second formatter/per-write formatting |
| 10: backlog required | [D06](../D06-history-continuity/README.md) plus D11: one substantive proposal owner, status navigation, as-of version scope/source continuity | O03/P36; no missing historical evidence invented |
| 11: preserve dispositions | Unaffected D04 mechanics, roles/gates, Observations, timing, review reuse and no extra Ledgers retained | O01-O04 |
| 12: external boundary / target | HD003/HD009 retained; current criteria below supersede proposed fifteen-percent requirement | O04, late exact-revision handoff and explicit resume |

## Revised Workflow

```mermaid
flowchart TD
    H[Actual request and Human Authority] --> R[Recover governing identity and canonical owners]
    R --> D[Focused Definition and Discovery]
    D --> M[Existing writers; selective records and explicit relationship views]
    M --> V[Bounded changed-scope structural preflight]
    V -->|Relevant defect| M
    V --> I[Independent Discovery readiness and Final Definition]
    I -->|Affected corrections| D
    I --> A[Human Brief and Plan acceptance; explicit launch]
    A --> P[Coherent rolling-wave Batch; independent Planning Acceptance]
    P --> E[Authorized domain work and evidence]
    E --> X[Structural checks; independent Batch Acceptance]
    X -->|Correction or material re-entry| P
    X --> C[Preserve accepted Batch]
    C -->|Remaining work| P
    C --> F[Distinct same-state final substantive and completeness reviews]
    F --> HA[Final Human Acceptance; Close preservation]
    I -.-> W[Resolve configured profile; dispatch once; native wait; consume original]
    X -.-> W
    W -->|Interruption or compaction| R
    R -->|Actual suspension or restriction| S[Existing hold; explicit human resume]
    S --> R
```

Diagram groups responsibilities, not additional gates. Deterministic execution owns record formatting/IDs/persistence and explicit profile resolution; deterministic verification owns supported structure/relationships/version witnesses. Agentic reasoning owns intent, strategy, scope, conditions, evidence interpretation and material changes. Independent substantive verification owns outcome sufficiency/correctness, authority fidelity and completeness. Human Authority owns actual permission, reservations, profiles, acceptance and resumption. Mixed free-prose lifecycle/conditional relationships remain explicitly not evaluated by mechanics. The full current workflow/responsibility inventory remains [D01](../D01-source-workflow/README.md) and [D03](../D03-deterministic-boundaries/README.md), amended for D07-D12; no essential recovery read is removed.

For this Task only, after implementation/regression/P36/consolidated audit-fix-re-audit, O04 inserts exact candidate private commit-push, verified remote preservation, concise external handoff and existing suspension before final result acceptance. This is not a generic Skill lifecycle change.

## Current Complete Proposal Accounting

| Candidate / Subtopic | Current Disposition |
| --- | --- |
| P00 | Architectural basis, including current/proposed end-to-end workflow and mixed boundaries |
| P01-P06/P07.1, P14.1-P14.4 | Implemented principles/composition retained; cumulative source/regression and external behavior remain distinct |
| P07/I1 structural integrity and P08 lifecycle coverage | One bounded preflight plus existing-owner cycle detection; explicit witnesses only, no prose-derived engine |
| P07 CLI | Concise authoritative content/receipt/error disclosure, no mandatory help call |
| P08/A10/A12 infrastructure | Defer new adapters/platform; no evaluation infrastructure/artifacts in this Task |
| P09/A11 | Defer automated goal integration; supported coexistence boundaries in existing harness guidance only |
| P10/P11/P21 | Consolidate purpose-led human information, complete decisions and direct evidence navigation |
| P12 | Retain attention principle; separate external comprehension/intervention measures, no compulsory score |
| P13 | Refine supplied-input/current-history navigation through canonical defaults; no copy/empty-tree/historical migration |
| P15 | Existing passive Observations retained; defer collection/hooks/export |
| P16 | Preserve implemented Final Human Acceptance; reject additional correction artifact/bypass, use existing correction routing |
| P17 | Common Reviewer workspace/Ledger retained; full audit/regression plus external retention/compaction/adherence questions |
| P18 | Minimal Request append in existing owner, no transcript collector/new IDs |
| P19 | Bounded current Execution Plan identity/region/status mechanics, no scheduler or broad legacy compatibility |
| P20 | Optional reuse of completed identifiable checks under existing independent contract |
| P22 | Implemented intent/language/exclusion policy retained; no automatic semantic sanitization |
| P23 | Simplify existing Git/default-branch awareness; no inferred commit/push authority |
| P24 | Implemented original plus short native navigation retained; no weaker substantive review |
| P25 | Existing direct Reviewer/no nested delegation requirement, concise clarification only |
| P26/P28 | Reject extra Execution/Discovery Ledgers; current canonical owners suffice |
| P27 ownership | Single-owner concision; reject physical index/detail mirrors and synchronized acceptance narration |
| P27 retrieval | Select optional literal complete-record/compact filtering using shared parser; defer regex/query/scope metadata |
| P29 | Simplify existing pause/recovery/preservation; no new lifecycle mechanism |
| P30 | Select atomic explicit relationships and computed recorded-effective views; reject maintained active file; defer expiry exclusion/fulfilled status |
| P31 | Source-size engineering target/ceiling retained; no claimed host retention ceiling |
| P32a | Implemented pending-work deferral retained, no implicit resume/timeout acceptance |
| P32b | Defer further waiting mechanism; use actual native blocking/verified continuation |
| P33 | Required optional complete gate overrides, one Plan owner/shared resolver; no current Task profile change |
| P34 | Defer empirical default-reliability recommendation change; remove unsupported claims via P36 |
| P35 | Latest safe compatible human-intervention consolidation within existing authority/prerequisites |
| P36 / O03 documentation | Current tracked-tree/packaging/reference consistency plus single Product Backlog and historical disposition continuity |
| Full independent audit | Consolidated complete Skill/affected architecture audit, fix C/H/M and repeat full scope before external handoff |

No unavailable historical A/F recommendation original is reconstructed. D06 identifies accessible descriptions and remaining questions. Product documentation must distinguish implemented source, selected scope, historical release identity and verified behavior; no restricted Task-derived findings enter product documentation.

## Mechanical Scope And Non-Guarantees

One read-only structural preflight uses existing parsers/coverage/storage: record IDs/times/boundaries; Brief/Plan exact matching and dependencies/cycles; supported explicit HD relationship targets; direct Request/HD/AD/RT/LE references; Pointer fields/locators; supported Execution Plan B/E/Objective/status/evidence relationships; Review Ledger identity/round/version; explicit submitted artifact witnesses; supported profile/default/override structure; supplied mapping/checkpoint scope. Report checked, missing, invalid, unreadable, unsupported, conditional and not-evaluated cases honestly. No mandatory output file, automatic repair, gate verdict, lifecycle advancement, privacy certification or inferred permission.

P30 projections parse complete canonical history, retain legacy/composite/partial/refinement/conflict/conditional records and historical witnesses, and disclose exclusions/reasons/coverage. Whole-decision supersession is authored and semantically verified, not inferred. No timestamp latest-wins rule. Complete-history and exact-ID access remain available; no safe compact view may conceal unresolved authority. D07's conditions/history fallback and existing independent gates remain mandatory where applicable.

P33 has six fixed gate-to-role mappings and optional complete overrides per configured harness. Invalid/incomplete/ambiguous override never falls through. Actual human/policy confirmation, installed support, native dispatch, active/retained lineage and effective backend observability remain separate checks. Reader/resolver output is not permission or runtime proof.

## Cumulative Cost And Removal Tests

Expected benefits are less manual record editing, repeated authority reconstruction, fragmented retrieval, instruction/narrative loading and human comprehension effort. They are hypotheses. Added costs are explicit faithful decision decomposition/relationships, shared selector/resolver/preflight tests and concise current backlog maintenance. Prefer optional supported metadata and views, one parser family and existing gates; narrow any mechanism whose total lifecycle burden exceeds its value.

Each addition must remove/reduce a specific existing mechanical or interpretation responsibility, not create another store, taxonomy, artifact or routine sweep. Retain source target <=9,000 entrypoint UTF-8 bytes, ceiling B05 15,024, and aggregate operational instructions no larger than B05 merely by relocation. These are engineering criteria, not measured reasoning/context savings; unmet targets need visible evidence-based disposition without dropping guarantees. Reversible syntax/filenames/details belong accepted rolling-wave planning, not a predetermined execution checklist.

## Current Verification And External Criteria

Implementation: full existing Skill regression plus new positive/negative/unsupported/conflict/recovery cases for relationships/projections, literal retrieval, profiles, current Execution Plan/Request operations, mapped structure and actual Prettier compatibility. Verify preserved history/unrelated bytes/exact originals, conditional drafts, cyclic/dangling references, false structural acceptance, active-versus-future profiles and actual platform limits. P36 covers current repository/package/backlog/version/reference coherence, independently of private installation. Consolidated audit covers the entire changed contract and interactions, not only new helpers; fix C/H/M and repeat full audit.

External: use B05 `99bc92ff02bd5da78ea4dcb134dd99d0cef0df83` as primary exact-source comparator; B04 `ce4857d1a8c094453f0ecf8da968adb2a4989792` is secondary development-candidate context, not an established released baseline. Exact tested/audited C is supplied only at late handoff. Keep clients/models/efforts/inputs/oracles/intervention policies comparable, include failed attempts and all actors, and distinguish static/synthetic/observed evidence. Required scope includes ordinary/complex multi-cycle Tasks, independent review/recovery, live/stalled waits, compaction, helper use, decisions/profiles/exclusion fidelity and human comprehension/late-safe interventions. Goal integration is deferred, not a candidate trial requirement.

Acceptance proposed: every claimed outcome independently correct/complete with required evidence/gates; no material reliability, authority, independence, confidentiality or recovery regression; supported mechanical defects detected and valid/unsupported cases honestly classified; **meaningful repeatable Total Cost per Verified Outcome improvement** on comparable complete work, accounting for corrections/reviews/recovery/human attention and implementation/maintenance burden. No fifteen-percent or other mandatory numerical threshold is selected. Where monetary/active-time fields are unavailable, retain separate available measures, honest limitations and human disposition before Final Human Acceptance; do not fabricate a scalar or call incomplete work cheaper success. Source-size reduction, fixtures and architecture acceptance alone cannot prove empirical improvement.

HD003 late checkpoint/handoff/suspension and explicit human resumption remain exactly in force. Record supplied external outcomes/evidence references/limits/decisions, not duplicated external artifacts. Correct deficiencies and repeat applicable full verification/audit/external evaluation before same-state final reviews and Final Human Acceptance. No evaluation-specific scripts, datasets, reports, raw artifacts or comparative trials are created in this Task.

## Remaining Uncertainty

Material architecture has a proposed disposition; no incompatible essential choice is deferred to implementation. Empirical cost, comprehension, adherence/retention and unsupported host/platform behavior remain unverified externally. Exact reversible APIs/format examples/production file split remain planning details. Source-size targets may require further simplification or explicit disposition. Current amended readiness/Final Definition acceptance must be obtained before presenting this proposal for human decisions; earlier acceptances are historical, not approvals of changed substance.

## Research Outcome

Integrated synthesis is complete: every material feedback section has a current disposition, all four Objectives have corresponding strategy/evidence/verification, and D06-D12 refine rather than restart D00-D05. [Brief](../../01-task/task-brief.md), [Plan](../../01-task/task-plan.md), [AD005](../../agentic-decisions.md#ad005--propose-integrated-revised-canonical-record-architecture) and RT001-RT003 contain the current proposal. Research completion does not establish independent readiness, Final Definition acceptance, Human Acceptance or launch. Submit this exact proposed state through the existing retained Discovery and applicable Final Definition gates.

## Later Architectural Amendment under HD010 and HD011

Read this as-of synthesis together with [D14](../D14-structural-objective-grouping/README.md), which supersedes only its navigation-only/no-Group-ID direction and related tooling/format scope. Current P10/P11/P21/P27 information design supports actual semantic Groups containing complete Objectives; P07/P08/preflight checks Group identity/title/ordered membership and global O correspondence/dependencies. P19 and O03/P36 include applicable `<ID> | <Meaningful title>` headings/equivalent presentations. The same shared parser/writer family supports optional one-level Groups and ungrouped simple Tasks, with no Group lifecycle or duplicated representation.

The revised Brief/Plan and AD006 specify current obligations, necessary mechanics and new preservation/regression coverage. The original D13 body and AD005 remain historical rather than retroactively changed conclusions. All unaffected proposal dispositions, workflow/guarantees/source targets, four Objectives, current profiles/governing/private mapping, native-goal deferral and HD003/HD009 remain. External scope additionally covers actual grouped comprehension/navigation and preservation; no external evaluation is performed here. Current corrected acceptance must be obtained through existing readiness and distinct Final Definition, not a new gate.

## Later Necessity Amendment Under HD012

[D15](../D15-work-necessity/README.md) adds a simplified, consolidated P37 disposition to O01: one common proportionate necessity test in Review protocol, with concise scope cues at existing Discovery Planning/readiness, Final Definition, Current Batch Planning and substantive Execution review, including additions and applicable correction/re-entry. Ask what concrete requirement remains unsatisfied under omission; independently test material premises, valid prior behavior/results and narrower sufficient alternatives. Retain justified risk controls, required verification and human obligations. Unsupported material strategy/evidence premises use existing acceptance/correction semantics; pure inefficiency remains diagnostic/Low.

This clarifies necessity alongside strategy and correctness without a new gate, artifact, per-Step justification form, scoring system or semantic checker. O02 functional scope and all unaffected D13/D14 dispositions remain unchanged. O03/P36 reconciles owning instructions/examples/backlog status; O04's consolidated audit verifies boundaries and cumulative coherence. Late external scope recommends challenge usefulness/timing, missed unsupported additions, false objections and all-actor correction/human-attention costs under unchanged HD003/HD009. Source support does not establish observed behavioral benefit. Current C02 readiness and fresh distinct Final Definition/approval-impact acceptance precede Human Acceptance; no prior launch or effective human-approved Definition exists.
