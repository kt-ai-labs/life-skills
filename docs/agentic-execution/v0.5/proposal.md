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

## P07 — Self-documenting deterministic helper CLI contracts

Research and implement, if justified, concise operation-specific `--help` output for the artifact-specific deterministic helpers. A caller should be able to discover the complete invocation contract without reading Python implementation files or guessing input structure and receipt values.

- Describe positional arguments, options, defaults, required fields and mutually exclusive combinations; explicitly identify how literal content is supplied (STDIN and any supported content option).
- Describe the accepted content shape, including required Markdown sections or field-only input, headings generated by the helper, and one minimal valid invocation for each distinct operation. Use fictional examples.
- Document the machine-readable output contract: exact successful status values, operation identifiers, relevant receipt and verification fields, exit codes, and applicable error codes and write-state semantics. Include a minimal representative JSON success and failure example. For example, the current Ledger initialization contract returns `initialized`, not `created`.
- Derive help and examples from the same authoritative definitions as parsing, validation and receipts where practical; avoid duplicating independently maintained contracts. Keep help concise and available directly from the installed helper without reading implementation source or introducing a new runtime dependency.
- Verify that `-h` and `--help` work without Task arguments, filesystem mutation or reading STDIN. Test documented example invocations against actual synthetic fixtures and check that advertised receipt statuses and required input structures match observed results. Cover applicable entrypoints, including initialization, append, read, Recovery Pointer and other shipped document/record operations.
- Evaluate whether the improvement reduces avoidable tool calls, contract-discovery effort, malformed requests and recovery/retry overhead on synthetic workloads. Preserve existing write safeguards, authority boundaries and machine-readable operational responses. Do not introduce mandatory help calls, a new review gate, parallel interfaces or backward-compatibility aliases merely for discoverability.

The current shared CLI uses argument parsing help, which exposes invocation arguments but not the complete content and response contract. This is a proposed 0.5 usability improvement, not a change to the operational 0.4 Skill.

Public contract basis: the shipped [CLI implementation](../../../plugins/general/agentic-execution/skills/agentic-execution/scripts/common/cli.py), [record implementation](../../../plugins/general/agentic-execution/skills/agentic-execution/scripts/common/records.py), and [Record helpers](../../../plugins/general/agentic-execution/skills/agentic-execution/references/record-helpers.md).

## P16 — Human Correction Loop within Final Human Acceptance

Research a lightweight interactive correction workflow for human feedback during Final Human Acceptance. The current contract routes substantive in-scope feedback through ordinary new correction batches, including planning and execution acceptance. Investigate whether a human-directed correction loop can remove this intermediate orchestration cost without weakening outcome integrity, independent verification, human authority, or recovery. The Task remains unfinished and the last independently accepted state remains identifiable throughout.

- Accept one or several human correction requests conversationally. Before each correction, assess its intent and cumulative effect against the effective accepted Task Brief and Task Plan, methodology, constraints, mandatory evidence, risk conditions, dependencies and actual authority. Do not silently change the approved Definition or treat a request as acceptance of the resulting state.
- For a bounded, unambiguous in-scope correction with adequate authority, investigate direct execution within Final Human Acceptance, without creating an ordinary B/E batch, separate Batch Planning Acceptance or Batch Execution Acceptance for each human instruction. Perform proportionate checks and dependency revalidation; ask targeted questions where needed. Keep normal correction-batch routing available for work whose complexity or risk warrants it; do not make a new mandatory gate.
- If a request would contradict or materially expand the accepted Definition, explain the conflict and recommend preserving the current Task and handling distinct additional work in a successor Task. Do not execute it through the lightweight loop. If the human explicitly chooses to revise the unfinished Task itself, use the authorized Definition re-entry path. Distinguish a human-authorized deviation that remains within the governing contract from a change requiring re-entry; human confirmation alone cannot establish scientific correctness, waive mandatory independent verification or silently remove an outstanding obligation.
- Research a focused, append-only root `human-corrections.md` record for actual correction requests/references, affected objectives and scope/compliance assessment, changes performed, evidence/checks, impact and actual dispositions (including declined or deferred requests where relevant). Preserve material original dialogue in `01-task/request.md`, binding human decisions or authorized deviations in `human-decisions.md`, lifecycle transitions and evidence identities in `task-ledger.md`, and material autonomous choices in `agentic-decisions.md`. Avoid duplicate narratives, a second authority store, a parallel lifecycle or a mandatory artifact for Tasks without corrections. Determine the minimal record and deterministic helper contract only after testing the workflow.
- Let the human iteratively inspect and request further corrections without forcing full final reviews after every individual edit. When the human indicates that the correction round is ready for independent verification, freeze/identify the corrected state. For substantively changed content, obtain fresh independent Final Substantive and then Final Completeness Acceptance on the same resulting state, covering the whole effective Task and the cumulative effects of corrections, then request explicit Final Human Acceptance. Preserve earlier review originals, checkpoints and valid evidence; do not retroactively modify accepted history. Apply existing narrow revalidation exceptions for unchanged substantive content and purely mechanical bookkeeping. Further feedback starts another correction round; conditional acceptance is still feedback. No Close until the required final acceptances and mandatory obligations are satisfied. Disclose any legitimately accepted residual limitations and authorized deviations; acceptance with limitations is not permission to hide defects or waive mandatory guarantees.
- Verify interruption, compaction, repeated corrections, partial completion, supersession, authority changes, pending jobs, cumulative scope drift, rejected out-of-scope requests and recovery of actual human decisions. Preserve the selected checkpointing mode and ensure corrections are recoverable without relying on conversational memory alone.

Evaluate against the existing full correction-batch route on fictional or explicitly public synthetic scenarios: small independent edits, interacting changes, multiple rounds, material scope expansion and interrupted recovery. Measure Total Cost per Verified Outcome, including human attention, mandatory reviews, inference, rework and integrity failures. Adopt the lightweight route only where evidence supports it; preserve the normal batch and Definition re-entry paths for cases that require them.

This is deferred 0.5 research, not a change to the operational 0.4 contract. Public contract basis: [Final acceptance](../../../plugins/general/agentic-execution/skills/agentic-execution/references/final-acceptance.md) and [Changes and corrections](../../../plugins/general/agentic-execution/skills/agentic-execution/references/changes-and-corrections.md).

## Decision criteria and source continuity

Review the deferred candidates after 0.4 behavioral evidence is available. Adopt only improvements justified by Outcome Integrity, reliable verification or lower total cost including maintenance and human attention. Keep optional capabilities optional unless a material need justifies a change. Prefer deleting or narrowing candidates that no longer offer sufficient value rather than treating this backlog as a release checklist. A newly identified material defect is handled under the normal engineering contract, not postponed merely because a broader research area is deferred.

Sources retained for full detail and historical traceability:

- [Original v0.4 research proposal (P07–P15)](../v0.4/proposal.md).
- [0.3.2 proposal and implemented Optional Observations](../v0.3/proposal.md).
- Historical recommendations A01–A12, audits and their source revisions are preserved in the private research project, not in the public product tree.

This is a research backlog, not an instruction to activate collection, consume inference, change the operational Skill, create a 0.5 branch or publish a release.
