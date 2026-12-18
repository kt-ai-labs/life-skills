# D04 - Proposed Architecture

## Question And Evidence Basis

What coherent direction best addresses the Intended Outcome? This is a proposed implementation scope for Human Acceptance, not authorization to implement. Source-supported basis: D01 workflow/owners and B04/B05 identities, D03 production parsers and mechanical boundaries, P00 and repository engineering principles. Restricted D02 evidence remains separate and is not transferred into these conclusions.

## Direction: Canonical Records, Bounded Mechanics, Focused Judgment

Keep the existing lifecycle and canonical Markdown owners. Make mechanical work cheaper and less error-prone by using shared deterministic operations and one structural preflight over those owners. Concentrate model attention on intent, uncertain evidence, strategy and substantive review. This is one architectural improvement, not a new lifecycle with a set of overlapping safeguards.

1. **Remove duplication first.** Replace repeated instructions and maintained narrative copies with owner references, concise material events and addressed reads. Keep complete required obligations and authority, not shorter substitutes. Do not introduce Execution/Discovery Ledgers, physical index/detail pairs or an active Human Decisions mirror. Do not move redundant prose into companion documents.
2. **Reduce always-loaded instruction cost.** Entrypoint owns purpose, invariants, role distinction and routing; focused references own operational procedures. Consolidate repeated waiting, dispatch, recovery and record explanations at their existing owners. Proposed engineering target: complete entrypoint <= 9,000 UTF-8 bytes; mandatory ceiling: no larger than B05's 15,024 bytes. Aggregate operational instruction bytes (entrypoint plus references excluding fictional examples) must not grow beyond B05 merely by relocation. These are source-size acceptance criteria, not tokenizer/host-retention guarantees; semantic guarantees take precedence and a failure to meet them requires a visible disposition, not silent deletion.
3. **Reuse canonical deterministic machinery.** Implement the D03 structural preflight and cycle detection in existing owners. Add tiny Request append support and bounded current Execution Plan region/identity/status operations, with shared safe storage and no automatic scheduling/acceptance. Complete concise CLI content/receipt disclosure from authoritative definitions. Avoid another parser, persisted state or mandatory output artifact.
4. **Use checks at existing transitions.** Apply changed-scope structural preflight before expensive dependent reviews, integration/checkpoints and uncertain recovery where it adds coverage. Reuse sufficient current receipts; do not check every unchanged artifact after every mutation. Independent substantive review remains responsible for correctness, coverage and semantic authority, not repeating mechanically established formatting checks.
5. **Use existing efficient paths.** Meaningful coherent batches, rolling-wave horizons, one live review, retained valid checks, native waits and owner-linked originals reduce unnecessary overhead without removing mandatory gates. Human interventions use the latest safe dependency point and consolidate compatible decisions; early authorization, irreversible actions and explicit timing remain prerequisites. No universal late gate or special correction loop.

## Proposed Workflow

```mermaid
flowchart TD
    H[Actual request, restrictions and authority] --> R[Recover governing identity and relevant canonical records]
    R --> D[Focused Definition and Discovery reasoning]
    D --> M[Bounded record operations; reuse sufficient receipts]
    M --> V[Changed-scope structural preflight where useful]
    V -->|Confirmed relevant defect| M
    V --> I[Required independent Discovery and Definition judgment]
    I -->|Affected research or corrections| D
    I --> A[Human Brief and Plan acceptance; explicit launch]
    A --> P[Rolling-wave coherent Current Batch; planning review]
    P --> E[Authorized domain work and evidence; bounded record operations]
    E --> X[Structural checks plus independent execution review]
    X -->|Correction or re-entry by actual impact| P
    X --> C[Preserve accepted batch]
    C -->|Remaining work| P
    C --> F[Distinct same-state final substantive and completeness reviews]
    F --> HA[Final Human Acceptance and Close preservation]
    I -.-> W[Dispatch once; preserve handle and versions; genuinely wait; consume original]
    X -.-> W
    W -->|Interruption or compaction| R
    R -->|Actual pause or suspension| S[Existing hold; explicit human resume]
    S --> R
```

The diagram groups responsibilities, not gates: initial/readiness/fresh Final Definition remain as D01, as do Planning/Execution and distinct final reviews. Supported structural checks are DV; record operations DE; D/P/E interpretation AR; independent decisions ISV; A/HA and actual restrictions HA. Unsupported/semantic relationships stay mixed and explicitly investigated rather than inferred. For this Task only, HD003 inserts a late external-evaluation handoff/hold after implementation verification and full audit, before final result acceptance. It is not part of the generic Skill architecture.

## Complete Proposal Dispositions

| Candidate                      | Proposed Disposition                                                                                     | Reason And Remaining Validation                                                                                                                                  |
| ------------------------------ | -------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| P00                            | Adopt as architectural basis; research completed for Definition                                          | D01/D03 and this report provide current/proposed workflow, responsibility boundary, priority/cost and verification direction; external validation still required |
| P15                            | Defer collection/hooks/export; existing Observations already addressed                                   | Passive optional diagnostics remain; no mandatory telemetry or source-transfer permission; empirical utility external                                            |
| P12                            | Simplify to distinct attention/intervention measures in external handoff                                 | No new scoring/telemetry system; missing active time remains unknown, not zero                                                                                   |
| P09/A11                        | Defer native goal/status integration                                                                     | No demonstrated need to add harness-specific state or authority; native waiting fallback remains                                                                 |
| P08/A10/A12                    | Defer new adapters/campaign/platform infrastructure                                                      | External human-owned evaluation may use existing capabilities; this Task creates no evaluation infrastructure/artifacts                                          |
| P07/P08 coverage and lifecycle | Consolidate supported structural coverage into D03 preflight; defer prose-derived transition enforcement | Explicit witness checks can expose inconsistencies; no consent, independence or event truth inferred                                                             |
| P07 CLI                        | Adopt bounded self-disclosure with mechanics                                                             | Shared definitions, valid fictional examples and exact receipt/error semantics reduce contract guessing; no mandatory help call                                  |
| P16 human correction loop      | Reject new correction artifact/bypass for this scope; simplify within ordinary correction routing        | Consolidate compatible feedback into coherent batches; preserve independent planning/execution and same-state final coverage rather than add another route       |
| P17                            | Already implemented; preserve common workspace/Review Ledger                                             | Full audit/regression covers source contract; actual compaction/retention/confinement/cost questions external; no automatic platform claims                      |
| P18                            | Adopt minimal Request append                                                                             | Existing owner, direct append and preservation; no new IDs/transcript/authority store                                                                            |
| P19                            | Adopt narrowed current-region/identity/status operations                                                 | Shared parsers/storage, one supported layout, immutable accepted history; no scheduler, broad format compatibility or automatic promotion                        |
| P20                            | Simplify to optional use of completed, identifiable checks under existing contract                       | Inspect code/permissions/inputs; Executor copies/results in own area; no active influence/shared state or rerun-as-acceptance                                    |
| P21                            | Simplify self-contained Brief/Plan and owner references; reject mandatory details conventions            | Approval-critical information remains visible; supporting existing evidence may be linked without duplicated normative documents                                 |
| P07/I1 integrity               | Adopt as same D03 preflight, not separate verifier/gate                                                  | Reuse production parser/coverage; drafts/conditional absence/unsupported differ from defects; semantic correctness remains separate                              |
| P22                            | Already implemented; preserve and verify cumulative interactions                                         | Full audit/regression plus external multilingual/exclusion adherence; no automatic sanitization or historical rewrite                                            |
| P23                            | Simplify existing Git default and branch awareness                                                       | No separate normal-mode confirmation; explain actual default-branch consequence only when unresolved and relevant; no inferred push authority                    |
| P24                            | Already implemented; preserve original plus one-sentence navigation                                      | Full original and actual completion remain; external review-output adherence/cost, no weaker review                                                              |
| P25                            | Already prohibited; concise concrete clarification only                                                  | Reviewer directly owns all review work; no nested agents, no unverified host confinement controls                                                                |
| P26                            | Reject additional Execution Ledgers for this scope                                                       | Root material events plus Execution Plan/evidence already own recovery; another pointer/history adds writes and consistency obligations                          |
| P27                            | Adopt single-owner concision and existing logical projections; reject physical split/new search engine   | Existing compact lists and addressed reads first. Keep intentional full-history audit/authority access, do not emit it routinely                                 |
| P28                            | Reject dedicated Discovery Ledger                                                                        | Queue/reports/index/root events plus authorized working evidence are sufficient; do not duplicate question status/findings                                       |
| P29                            | Simplify existing natural pause/recovery/preservation contract                                           | Ordinary pause stops at safe authorized boundary; explicit immediate restrictions win; no new lifecycle feature                                                  |
| P30                            | Reject maintained active-authority mirror; use canonical exact-ID projection                             | Mechanical membership cannot establish semantic completeness or partial supersession; later restrictions must still be reconciled                                |
| P31                            | Adopt source-size guardrail, defer claimed host retention ceilings                                       | Engineering target/ceiling above; actual compaction/other-Skill omission behavior external; no character-to-token conversion                                     |
| P32a                           | Already implemented; preserve narrow pending-work deferral                                               | Full audit and external live/stalled/compacted wait behavior; no timeout-as-acceptance or implicit resume                                                        |
| P32b                           | Defer further native waiting optimization                                                                | Existing effective blocking wait first; no no-op polling, unsupported timeout or universal model compensation                                                    |
| P33                            | Defer scoped profile overrides                                                                           | Current three confirmed mappings are sufficient; extra resolution/confirmation complexity not justified here                                                     |
| P34                            | Defer empirical reliability recommendation change; reconcile unsupported current claims under P36        | Do not claim one model intrinsically reliable from limited historical usage; actual profile changes require human authority                                      |
| P35                            | Adopt concise risk-aware scheduling preference within existing planning                                  | Latest safe timing and compatible consolidation, retaining real prerequisites/authority/feedback revalidation; HD003 is Task-specific                            |
| P36                            | Adopt repository-wide current-tree/reference/metadata consistency                                        | Existing test coverage is narrower; validate intended distributable tree separately from private tooling, no publication                                         |
| Pending full independent audit | Adopt consolidated complete scope after implementation/regression/consistency                            | Correct all C/H/M, repeat whole audit; installed behavior remains external rather than inferred from static checks                                               |

Additional source-supported opportunity: add missing dependency-cycle detection at its existing owner and avoid Task Context being confused with full parser validation. These are not restricted-source transfers and are not constrained by the proposal inventory.

## Cumulative Guarantees And Cost

**Preserved:** original Problem/Outcome sufficiency; separate Brief/Plan and actual launch; semantic evidence and faithful records; one sequential Executor/Current Batch; one independent review at a time with required retained/fresh lineages; exact originals and mandatory Review Ledgers; required gate-specific acceptance; accepted historical versions and correction/re-entry; human restrictions/profile control and Final Human Acceptance; optional Observations and confidentiality; recoverable Git/Disabled distinctions and pending work.

**Expected benefit:** less repeated instruction/narrative loading, fewer manual record edits, early structural detection, less unnecessary re-review and risk-aware human interruption. **Lifecycle cost:** parser/test/CLI maintenance and one supported Execution Plan structure; source reduction must not merely move complexity into scripts. No aggregate token, cost, elapsed-time or behavioral benefit is established by Discovery. D05 reserves that test externally.

**Priority:** ownership/instruction simplification first; reusable preflight and current operations second; consistency and full audit third; exact candidate handoff last. New helpers must eliminate concrete mechanical work, not add extra artifacts, gates or universal verification sweeps. APIs and reversible implementation details stay rolling-wave; substantial architecture/coverage changes require existing re-entry.

## Outcome And Open Limits

Proposed direction and all candidate dispositions are ready for independent assessment and Human Acceptance. Remaining empirical uncertainty is intentionally external, not an unresolved implementation choice. Host retention/confinement/Windows behavior, measured efficiency and actual agent adherence are not claimed. No implementation, evaluation, release, adoption of a new governing Skill or public action occurred.
