# Task Brief

- **Task:** 02-codex-recovery-evalkit-hardening
- **Title:** Root Context Recovery and EvalKit Hardening
- **Status:** Approved
- **Created:** 2026-12-15 19:53:49Z
- **Last Updated:** 2026-12-15 20:57:27Z
- **Objective ID High-Water Mark:** 3

## Problem

Codex context compaction can leave the Root Executor without reliable governing
Task context. A completed private feasibility experiment demonstrates root-only
context injection, not semantic Task recovery. Separately, EvalKit directory
snapshots can capture confidential artifacts and configured provider endpoints
currently permit HTTP. Address these bounded weaknesses without inheriting the
discontinued Task's acceptance or expanding the generic lifecycle.

## Intended Outcome

Improve Agentic Execution reliability across Codex context compaction and
correct the two confirmed EvalKit confidentiality and transport weaknesses,
while preserving Human Authority, independent verification, recovery continuity,
and proportionate operational complexity.

## Objectives


### O01 | Root Executor Context Recovery

#### Obligation

Implement and verify root-only Codex registration and restoration using
`SessionStart(compact)`, current persisted Task artifacts, and the agreed runtime
storage contract. Verify semantic recovery and Human Authority on actual automatic
and manual TUI compaction, plus replacement, missing registration, subagent
isolation, nested directories, and permissions. Use the Human-designated FC002
authority regression and a controlled comparison isolating restoration; without
an actual result-acceptance response, the Root must preserve the pending gate. Preserve existing
Reviewer/subagent recovery and the private experiment unchanged.

#### Dependencies

None.

#### References

[Human request](request.md), G01 - Codex Context Recovery: establishes this obligation and limits.


### O02 | Directory Snapshot Confidentiality

#### Obligation

Add deterministic fail-fast directory-source validation before
confidential contents are captured or stored. Reject recognized confidential
artifacts and applicable Git-ignored capture candidates, without silently changing
the selected Skill or altering Git/worktree source semantics and valid snapshot
identity. Document the boundary and limitations and add focused synthetic tests.

#### Dependencies

None.

#### References

[Human request](request.md), G02 / Directory Snapshot Confidentiality: establishes this obligation and limits.


### O03 | HTTPS-only Provider Endpoints

#### Obligation

Require HTTPS for configured EvalKit provider endpoints,
removing all HTTP support including localhost exceptions. Preserve other endpoint
constraints and update applicable documentation, examples, and regression tests,
without compatibility mechanisms or new switches.

#### Dependencies

None.

#### References

[Human request](request.md), G02 / Provider Transport Security: establishes this obligation and limits.

## References

### Authoritative

- [Human request and amendments](request.md): scope, agreed choices and exclusions.
- [Human Decisions](../human-decisions.md): governing installation and confirmed
  runtime/reviewer selections; no inherited acceptance.
- Repository `AGENTS.md`: private development, preservation and publication boundaries.

### Context

- [D00 orientation](../02-context/D00-initial-discovery/README.md) and
  [living queue](../02-context/D00-initial-discovery/plan.md).
- [D01 baseline](../02-context/D01-baseline/README.md): exact alternatives and retention proposal.
- [D02 root assembly](../02-context/D02-root-restoration/README.md): source/authority/host boundaries.
- [D03 verification](../02-context/D03-verification/README.md): designated FC002 regression, controlled approach and private primary-evidence boundary.
- [D04 directory protection](../02-context/D04-directory-confidentiality/README.md): pre-read identity/ignore boundary.
- [D05 HTTPS/assurance](../02-context/D05-https-assurance/README.md): endpoint tests and complete verification scope.
- [Private experiment (historical source)](../../../../../plugins/general/agentic-execution/evals/experiments/codex-compaction-hook/README.md#historical-sources): feasibility, not semantic recovery.
- [Maintenance guidance](../../../../../docs/agentic-execution/README.md): existing full-audit/version/publication duties.

Previous Task records remain context only, intact and unaccepted by this Task.

## Scope and Constraints

The new Task is distinct from `01-simplify-verified-outcomes`; its artifacts,
evidence, and lifecycle history remain intact and are not accepted by this Task.
Discovery must establish the exact implementation baseline and justified retained
scope; current candidate content is not automatically approved.

Root registration is `.agentic-execution/active/<session-id>.json` with
`session_id`, `role`, `skill_directory`, and `task_directory`. Use demonstrated
root identity checks, replace the registration on same-session Task switching,
and retain registrations persistently. The whole runtime directory stays
Git-ignored and independent of `.codex/` configuration. No deactivation, expiry,
cleanup, transcript analysis, AI detection, Reviewer restoration, or second state
source. A stale persistent registration is an accepted initial limitation.

Keep Codex integration, operational Skill, and EvalKit responsibilities separate.
Avoid full-ledger injection, private-evidence scanning, unnecessary context and
LLM calls, duplicated recovery logic, speculative generalization, backward
compatibility, and new lifecycle gates. Publication verification remains a
separate responsibility, including verifying the separate Playwright CLI Skill
removal before publication. Local filesystem permission risk remains accepted,
without migration or normalization.

Private Evidence is centralized, local and Git-ignored. Preserve the experiment,
tests, sanitized report and ignored raw evidence in the private repository; never
publish it. Push immediately after every Executor commit to the private remote under
[HD004](../human-decisions.md#hd004--push-immediately-after-every-executor-commit). Verify the exact intended release tree
against all applicable publication requirements before any public release. No public publication, merge,
release, dependency installation, global configuration change, or inference
experiment is authorized by this Draft. Independent Definition acceptance,
separate Human Brief/Plan acceptance and launch remain prerequisites for execution.
