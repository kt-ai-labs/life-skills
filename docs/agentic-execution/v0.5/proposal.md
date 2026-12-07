# Agentic Execution 0.5 — deferred research proposals

**Status:** Deferred research backlog, 2026-12-03. Not approved implementation scope, operational guidance or a commitment to ship any particular feature in 0.5. Reassess after 0.4 is implemented and evaluated.

## Release direction

0.4 focuses on simplifying how existing guarantees are achieved. 0.5 may extend capabilities where evidence justifies the additional complexity. Do not expand 0.4 merely because an earlier proposal listed an idea. Preserve the research questions and their source identities so they can be reconsidered without rediscovery.

The [0.4 architecture scope](../v0.4/architecture-scope.md) owns the current release direction. The separately agreed [Evaluation Infrastructure Scope](../v0.4/evaluation-infrastructure-scope.md) remains in 0.4; no expansion of that assignment is approved here.

## P15 — Advanced Observability and Optional Collection

Retain the existing 0.3.2 Optional Observations contract and deterministic append helper unchanged in scope for 0.4. Defer the unimplemented broader P15 ideas:

- Automated extraction of observations and metrics from ordinary-Task runtime traces or lifecycle evidence, including automatic detection of friction, failure, recovery and meaningful positive behavior.
- Additional harness observation hooks and instrumentation; assess installed-client support, nested event coverage, interruption, overhead, failure and privacy. Reconsider default-on generation only with evidence of utility and negligible burden; no change to the current opt-in default is approved.
- A separately invoked Collect Observations workflow for authorized sources across explicitly selected repositories or locations, with validation, schema compatibility, deduplication and repeat/interruption handling.
- Privacy-preserving export schemas and optional centralized storage/publication to a specifically authorized destination, including eligibility checks, data minimization, access controls, retention and handling of unsafe records.

Research whether existing passive observations and purpose-built evaluations already provide sufficient insight before adding anything. Prefer existing local evidence, no mandatory service, polling or new review gates. Keep generation, local preservation, collection and publication separate. Never transfer information from non-public contexts into this repository, even anonymized, aggregated or generalized. Follow AGENTS.md; a technically redacted record is not by itself eligible for publication.

Additional operational instrumentation under P07/P15 is deferred. This does not exclude necessary, proportionate runtime integration for integrity or waiting in 0.4, or trace capture inside the already agreed research tooling.

## P12 — Human Attention Cost per Verified Outcome

Research formal measurement of active human time, mandatory reading, navigation effort, necessary versus avoidable interventions, clarification cycles, cognitive load and rework. Distinguish active time from idle/elapsed time, productive expert judgment from administrative friction, and voluntary exploration from required supervision. Use synthetic or explicitly publishable workloads, validate collection burden, privacy and cross-condition comparability. Consider a few separate measures or a qualitative assessment before composite scores. No mandatory instrumentation, weighting scheme, score target or telemetry. Continue applying the existing Human Attention Principle qualitatively in 0.4; this research is not a prerequisite for that release.

## P09 / A11 — Native Goal Integration

Investigate optional native goal/status or continuation adapters only when installed-runtime support and evidence justify them. A native goal must derive from the approved Task Definition, not create a competing source of truth or replace review, launch or human acceptance. Verify scope, interruption, recovery, failure, pause/stop, deadlines and capability boundaries. Retain portable fallback. This remains an untested research hypothesis; no required integration in 0.4.

## P08 / A10 / A12 — Further evaluation capabilities

The agreed reusable evaluation infrastructure, Light and Full lifecycle scenarios, historical replay, Codex integration, portability, comparative measurements and affected regression verification remain in 0.4. Defer extensions beyond that agreed scope, including a new Claude Code runtime adapter, broader campaign automation or expanded evaluation/analysis capabilities unless separately justified and authorized. Preserve existing legacy functionality and the adapter boundary agreed for 0.4.

Reassess common evaluation infrastructure across multiple Skills only after actual reuse needs are demonstrated. No repository-wide platform, generalized orchestration engine, dashboard or shared evaluation framework is presumed. Domain-specific scenarios and verification remain with the appropriate owner. A future requirement can be researched without committing to a particular implementation.

## P07 / P08 — Deterministic batch coverage and lifecycle gate verification

Research whether a small deterministic verifier can establish mechanical coverage of the accepted execution plan and required lifecycle transitions, reducing dependence on the Executor's interpretation of its own completion status. This extends the original P07 research on artifact identities, cross-record consistency and legal state transitions. The public operational contract already defines stable E-Step identities, completion conditions, evidence targets and explicit gate-specific acceptance; the question is how much of that contract can be independently checked without additional model reasoning.

Candidate checks:

- Compare the effective accepted Current Batch against actual Step outcomes and evidence references. Detect missing mandatory Steps, missing required checks, unresolved dependencies and premature advancement. Account for authorized amendments, correction batches, failed or interrupted attempts, and properly justified exclusions.
- Verify required review lifecycle events against available independent runtime evidence: actual dispatch, invocation identity and role, terminal response, reviewed version, explicit verdict, and any unresolved conditions. Distinguish a review request from a completed review and a completed review from acceptance.
- Verify the presence, provenance, applicable scope and ordering of required approval or launch dispositions, including authorized consumer-policy alternatives and Final Human Acceptance. A machine check must not infer human consent from silence, a status label or an Executor-authored record.
- Check readiness for existing batch advancement, checkpoint and Close boundaries using the effective governing contract; preserve valid historical acceptances and identify only affected unresolved obligations.

Prefer read-only validation of existing Execution Plan, Task Ledger, Human Decisions, review evidence and authorized runtime receipts. Start with a lightweight batch-coverage check; evaluate the incremental value of review/authority verification separately. A Step completion record or evidence-file existence alone does not establish substantive completion; a native invocation receipt alone does not establish independence, review adequacy or valid acceptance. Distinguish verified facts, inconsistencies and unavailable or unsupported evidence. Retain the appropriate semantic and independent checks.

Compare offline validators, existing host-supported event mechanisms and, only if justified, enforcement at existing transitions. A verifier invoked solely at the model's discretion cannot guarantee that validation itself will occur. Establish actual installed-host support, failure/recovery behavior, portability, false positives and enforcement limits before claiming a non-bypassable control. Preserve the portable fallback; avoid mandatory hooks, a new gate, a parallel state machine, duplicate records or a general orchestration engine by default.

Use independently authored synthetic scenarios with deliberately omitted Steps, missing evidence, missing or incomplete review receipts, invalid or missing authority dispositions and valid amended/interrupted paths. Compare detection coverage and total cost against the existing contract and independent reviews. Evaluate larger and smaller coherent batches without artificially fixing the number of Steps or reviews. Adopt only mechanisms that demonstrably improve integrity or reduce total cost.

This is deferred 0.5 research, not a change to the agreed 0.4 scope or Evaluation Infrastructure assignment. Existing integrity guarantees and proportionate mechanical helpers within the agreed 0.4 scope remain applicable; do not defer correcting an independently established material defect merely because a broader verifier is deferred.

Public contract basis: [Execution planning](../../../plugins/general/agentic-execution/skills/agentic-execution/references/execution-planning.md), [Execution](../../../plugins/general/agentic-execution/skills/agentic-execution/references/execution.md), and [Review protocol](../../../plugins/general/agentic-execution/skills/agentic-execution/references/review-protocol.md). Evaluate proposed validators against an explicitly selected governing revision; these links identify the owning files, not a frozen historical acceptance.

## P07 / I1 — Deterministic Task Artifact Integrity Verification

Research a focused, read-only integrity verifier for the Task artifacts maintained by the existing record and document helpers. This is a mechanical compatibility check, distinct from the broader batch-coverage and lifecycle-gate verification proposal above. Its purpose is to detect malformed or incompatible working records before subsequent operations depend on them.

The current implementation validates structure during addressed operations, while Task Context intentionally retrieves working documents without fully applying the document parsers. Reuse the existing production parsers, storage checks and coverage routines rather than introducing a second Markdown format or validation implementation.

Candidate scope:

- Validate Brief, Plan, Task Ledger (including the Recovery Pointer), Human Decisions, Agentic Decisions, Risk Tripwires, applicable Reviewer Workspaces and Review Ledgers, and Observations where present. Assess additional artifacts only where a deterministic contract exists.
- Check canonical document metadata and timestamp formats, headings and record boundaries, stable IDs and allocation high-water marks, required sections and metadata, applicable Brief/Plan Objective identity and name correspondence, and other existing mechanically decidable constraints. Distinguish legitimate incomplete drafts, absent conditional artifacts, authorized historical mappings and actual structural defects.
- Provide a single read-only Task-level entrypoint with optional artifact selection, concise JSON findings and a meaningful exit status. Report all independently detectable defects where safe, with artifact locator, violated contract and actionable diagnostic; distinguish missing, invalid, unsupported and unreadable inputs. Never silently rewrite records or automatically repair history.
- Evaluate a fail-fast mechanical preflight within existing independent reviews: the Reviewer runs the verifier on the applicable submitted artifact versions before substantive assessment. Confirmed blocking structural defects produce a Changes Required disposition with the verifier diagnostics; defer substantive assessment until the corrected submission passes preflight. The Executor owns correction and uses governing helpers for supported mutations and authorized Exceptional Recovery where ordinary helpers cannot safely operate. Preserve reviewed inputs, original review responses and existing correction/re-submission rules. A passing preflight is not substantive acceptance. An unavailable or failed verifier, unsupported history or incomplete but legitimate draft must be distinguished from confirmed blocking corruption and handled under the applicable evidence/recovery contract; do not manufacture a defect or claim acceptance without required evidence.
- Assess on-demand diagnostics and integration at existing recovery, checkpoint and handoff boundaries. Avoid duplicating successful helper receipts or adding an independent gate. A verifier invoked by an agent is not a non-bypassable control; evaluate host enforcement separately only if justified.
- Verify that valid documents remain accepted by ordinary read and mutation operations. Use synthetic fixtures with malformed timestamps, duplicate or invalid IDs, damaged section boundaries, inconsistent counterpart identities, invalid pointers, incomplete drafts and applicable interrupted histories. Exercise safe repair and subsequent read/write compatibility on disposable copies, preserving actual records and reviewed versions.

Mechanical validity does not establish semantic correctness, historical preservation, human authority, independent review or substantive completion. Where history or provenance matters, compare against recoverable evidence and use the existing Exceptional Recovery contract. Do not weaken parsers to accept corruption or automatically normalize unsupported history. Evaluate detection coverage, cost and false positives before adopting new mandatory checks. No new runtime dependency, state store, duplicated schema, automatic repair or operational requirement is approved by this proposal.

Public contract basis: [Record helpers](../../../plugins/general/agentic-execution/skills/agentic-execution/references/record-helpers.md), [Brief and Plan edits](../../../plugins/general/agentic-execution/skills/agentic-execution/references/record-helpers/documents.md), [Task Context](../../../plugins/general/agentic-execution/skills/agentic-execution/references/record-helpers/context.md), and [Exceptional recovery](../../../plugins/general/agentic-execution/skills/agentic-execution/references/record-helpers/recovery.md).

## Decision criteria and source continuity

Review the deferred candidates after 0.4 behavioral evidence is available. Adopt only improvements justified by Outcome Integrity, reliable verification or lower total cost including maintenance and human attention. Keep optional capabilities optional unless a material need justifies a change. Prefer deleting or narrowing candidates that no longer offer sufficient value rather than treating this backlog as a release checklist. A newly identified material defect is handled under the normal engineering contract, not postponed merely because a broader research area is deferred.

Sources retained for full detail and historical traceability:

- [Original v0.4 research proposal (P07–P15)](../v0.4/proposal.md).
- [0.3.2 proposal and implemented Optional Observations](../v0.3/proposal.md).
- Historical recommendations A01–A12, audits and their source revisions are preserved in the private research project, not in the public product tree.

This is a research backlog, not an instruction to activate collection, consume inference, change the operational Skill, create a 0.5 branch or publish a release.
