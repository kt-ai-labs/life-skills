# D00 - Initial Orientation

## Question and Scope

What is the authorized new Task, what verified starting material exists, and
which material questions must Discovery resolve before implementation?

Brief orientation only: Human request/amendments, invoked Skill identity,
experiment report and small registration/hook implementations, current EvalKit
entrypoints and existing tests, maintenance and recovery contracts. No prior Task
resumption, implementation, live inference, main Assignment, or independent
acceptance is represented by this report.

## Findings and Primary Evidence

### Authority and Identity

[The request](../../01-task/request.md) initiates a separate Task, preserves the
discontinued Task intact, and leaves Brief/Plan acceptance and launch pending.
[Human Decisions](../../human-decisions.md) records the exact invoked project-local
Skill and confirmed Codex Executor Sol High / all three Reviewer roles Sol Max.

Verified Git starting state: commit
`7d14f7186cc8ccff0f55cc01e5de2fbf5003a2ed` on
`feat/agentic-execution-0.5`; originally clean. Invoked installation tree
`dfee4345d640ec0247e38d2acbcd51b4377d7012` matches canonical Skill at
`99bc92ff02bd5da78ea4dcb134dd99d0cef0df83`. Current canonical Skill tree is
`95327e9159ae138e1fb5a9d3fc5a4328c4bdcaa3`, a distinct candidate. These identities
are established by `git rev-parse`; D01 must select a justified implementation
baseline, not infer acceptance from tree equality or a release label.

### Root Feasibility Does Not Establish Task Recovery

[The experiment report (historical source)](../../../../../../plugins/general/agentic-execution/evals/experiments/codex-compaction-hook/README.md#historical-sources)
documents actual Codex 0.177.4 `SessionStart(compact)` marker injection for root,
rejection of `PostCompact` additional context, and lack of the demonstrated child
restoration event. Automatic and manual TUI compaction remain unverified.
Its registration implementation uses an experimental session/thread hash,
includes a marker, and refuses mismatched replacement. These are experimental
contracts, not the Human-required production session-ID filename and replacement.

The demonstrated shell identity distinction is root `session_id == thread_id`
versus child `session_id != thread_id`. Hook JSON, not inherited hook environment,
selects registration. Nested path discovery does not grant project-root write
authority. Existing experiment code remains unchanged; its evidence limitations
must carry into D02/D03 rather than be silently generalized.

### Existing Recovery Ownership

The invoked Skill's
[Recovery](../../../../../../.agents/skills/agentic-execution/references/state-and-recovery.md)
requires effective complete Brief/Plan, current Human authority, applicable Batch,
pending work, restrictions and actual evidence reconciliation. Its
[Task Context helper](../../../../../../.agents/skills/agentic-execution/references/record-helpers/context.md)
returns working Brief/Plan and pointer, explicitly `authority: not_evaluated`,
and is not complete recovery. Restoration must reuse these boundaries while
avoiding a second state/authority engine, full histories and private scanning.
Exact authoritative selection is deliberately left to D02.

### EvalKit Capture and Endpoint Boundaries

In current
[snapshot.py](../../../../../../plugins/general/agentic-execution/evals/evalkit/snapshot.py),
`_capture_directory()` recursively inventories and reads ordinary file bytes,
with default non-Skill exclusions and two-pass consistency comparison. It does
not perform recognized confidential-artifact or applicable Git-ignore validation
before reading. Git and worktree have distinct existing selection semantics;
valid content identity is path/hash/executable bit, not provenance. D04 must
preserve these contracts while rejecting contaminated directory sources whole.

In current
[config.py](../../../../../../plugins/general/agentic-execution/evals/evalkit/config.py),
`_codex_import()` allows both HTTP and HTTPS for explicit/imported provider
`base_url`, while rejecting missing hostname, userinfo, query and fragment.
HTTPS enforcement must preserve those remaining checks. Existing synthetic provider
fixtures in `tests/test_prepare.py` use HTTPS and provide an established regression owner.
No real provider configuration or authentication file has been inspected.

### Preservation and Assurance

Existing repository `.gitignore` excludes centralized Task `private-evidence/`
and root `.agentic-execution/`. `git check-ignore -v` verifies applicability;
`git ls-files` found no runtime, new Task private evidence or experimental private
evidence tracked. The experiment and previous Task remain unchanged.

[Maintenance guidance](../../../../../../docs/agentic-execution/README.md) requires
complete Skill/affected-architecture audit after substantive Skill changes,
correction of C/H/M findings and full-scope re-audit, alongside applicable full
regression/reference/example/manifest/packaging verification. This does not reopen
the earlier repository confidentiality architecture or add a lifecycle gate.

## Material Unknowns and Limitations

- D01: baseline and which candidate surfaces are justified, without broad rollback
  or automatic retention.
- D02: minimal authority-aware artifact selection, current Batch boundaries,
  root-safe registration, runtime replacement, Codex packaging/trust and errors.
- D03: actual automatic/TUI paths, controlled semantic outcomes, exact authorized
  prior-failure references, permissions and safe live/transport prerequisites.
- D04: recognized authentication-state classes, Git ignore applicability,
  pre-read ordering, default-exclusion interactions and source-change limitations.
- D05: all affected HTTPS examples/tests and final assurance/publication checks.

No live trial or repository-wide publication verification has run. Broad prior Task
planning constraints do not govern this new Task. No raw session/experimental evidence,
credentials or private reasoning is copied into tracked Task records.

## Saved Materials and Completion

This report and the [parent Context index](../index.md) preserve orientation.
The [living Discovery queue](plan.md) identifies the remaining assignments;
Draft Brief/Plan and actionable risks support initial independent review. D00
completion establishes orientation only, not readiness or implementation authority.
