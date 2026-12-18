# D02 - Root Registration and Restoration Contract Proposal

## Question and Evidence

What minimal Codex-specific adapter restores current persisted Task context
without replacing existing recovery or authority ownership?

Read the supplied experiment's registration/lookup/hook code; current and invoked
Recovery/Task Context contracts; current `common.context`, `common.records` and
`common.task_records` source; current Execution Planning/Ledger contracts; native
hook documentation. This is a proposal for reviewed Definition, not installation,
registration, implementation or observed semantic recovery.

Public documentation consulted on 2026-12-15:
[Codex hooks](https://learn.chatgpt.com/docs/hooks.md), sections Where Codex looks
for hooks, Review and trust hooks, Plugin-bundled hooks, Common input/output,
Large hook output, and SessionStart. A public-source copy is retained only in the
Task's ignored execution workspace. Documentation is not installed-client proof.

## Registration

- Root shell registration uses actual `CODEX_SESSION_ID` and `CODEX_THREAD_ID`;
  require both valid and equal. No caller-supplied role or omitted-ID fallback
  may turn a child into Root Executor. The demonstrated root/child distinction
  is the basis; hook lookup must never use inherited shell IDs.
- Resolve the Git worktree root from cwd. Write only
  `.agentic-execution/active/<session-id>.json`, with exactly `session_id`,
  `role: root_executor`, `skill_directory`, and `task_directory`.
- Bound and validate session IDs as native identifier filenames, directories as
  existing authorized resolved locations, and runtime/registration targets as
  ordinary non-linked paths. Check actual Git exclusion before writing. Directory
  discovery is not permission to broaden write scope.
- Root Executor registers when its Task Directory is known, including continued
  Tasks. Same-session new Task replaces that file atomically; identical content
  can be a no-op. No extra active-state copy, history, deactivation, expiration,
  cleanup, transcript scan, fallback-to-latest lookup or AI detection.
- Persistent stale registration is accepted. Registration does not grant Task
  authority, adopt a Skill revision, or resolve an actual pause/termination.

## Event, Selection and Boundaries

Use only `SessionStart` matching `^compact$`. Select the exact payload
`session_id` from the payload cwd's Git root. Reject a child identity if present;
the first version depends on the demonstrated root-only SessionStart dispatch.
Do not use `PostCompact`, child registrations or Reviewer restoration.

No matching registration: exit successfully without output, directories, writes,
other-registration scanning or logging. Matching registration: validate its role,
session and paths before reading Task content, then read current artifacts. No
cached Task content is stored in registration.

| Context Component | Source and Selection | Authority / Limit |
| --- | --- | --- |
| Governing Skill instructions | Registered `skill_directory/SKILL.md` and its `references/state-and-recovery.md`. | Exact invoked governing instructions, not the current candidate substituted by label. Linked conditional instructions remain progressive disclosure. |
| Task Brief / Task Plan | Current canonical `01-task/task-brief.md` and `01-task/task-plan.md`, through existing complete Context reads. | Full persisted documents, with source labels. Draft/current file is not automatically the effective accepted version; existing Recovery reconciles acceptance and retrieves effective versions when different. |
| Restore Pointer | Existing Ledger `Current Recovery Pointer` region only. | Navigation, not complete state/authority or proof no work is outstanding. Never inject the entire Task Ledger. |
| Current Batch | `03-execution/execution-plan.md` Current Batch region through the existing region reader, if a Current Batch exists. | Full current region only; exclude Next/Historical. Recorded status is not planning/execution acceptance. No Execution Plan is created during Definition. |
| Human Decisions | Current ordinary root HD history through existing complete parsing and recorded-effective projection when supported by the selected implementation. Retain complete records, projection limits and warnings. | Explicit relationships can reduce replaced records; no recency/prose/expiry/condition inference. Ambiguity/unsupported projection uses the existing complete-history read rather than another authority engine. No last-N, keyword-only or Pointer-ID-only selection can exclude later restrictions. |
| Recovery navigation | Existing Pointer and source references to Request, Context queue/index, AD/RT, originals/evidence where applicable. | Follow only under existing Recovery when needed; no broad report, ledger or private-evidence injection. |

The wrapper must clearly label this **current persisted Task-owner context**,
distinct from the native compaction summary. Persisted records establish their
actual recorded content; only actual Human instructions and applicable decisions
establish authority. Native summary is fallible contextual information and cannot
establish/override Human Decisions, acceptance, launch, pause or suspension.
Missing/changed/effective-version ambiguity invokes existing Recovery before
ordinary work; the adapter does not adjudicate free-prose approvals or state.

Canonical artifact mappings are the bounded initial adapter surface. Do not
invent a second mapping registry in registration or discover arbitrary paths.
Where an existing authorized alternative mapping prevents canonical retrieval,
report unavailable restoration and route to existing recovery; do not silently
claim support or initialize replacement records. Private companion material is
not followed, scanned or injected; ordinary neutral references remain references.

## Reuse, Failure and Context Volume

Keep the adapter adjacent to, not inside, the harness-independent Skill, e.g.
`plugins/general/agentic-execution/codex/`. Reuse current Context/record/region
mechanics rather than copy their parsers or recovery lifecycle. Registration
contains pointers only. The operational Skill needs at most concise Codex Root
adapter routing/registration guidance; Reviewer and other host contracts remain.

Read and label complete selected components; do not summarize them with an LLM,
silently truncate Human Decisions/obligations, or invoke extra inference. Use
a deterministic finite output cap with an appropriate native
`additionalContextLimit`. Native default is approximately 2,500 tokens and can
spill larger hook output to a temporary file; a marker test does not verify
complete context delivery. D03 live verification must check actual non-truncated
delivery, not rely on documentation or an assumed byte/token ratio.

Matching malformed/unreadable/changing/oversized sources are explicit restoration
failures, not successful recovery or a silent no-registration case. Return a
bounded safe diagnostic/recovery instruction, with no partial approved-state
claim, secrets or arbitrary file content. The Root must apply existing Recovery;
do not add a new lifecycle gate, state store or deactivation mechanism. Exact cap,
native limit and error shape are bounded Batch Planning details, verified on the
installed client and documented as limitations. Native no-registration remains
silent and must not produce this fallback.

## Host Integration and Permissions

For the first version, ship a separate Codex hook declaration/example and adapter
instructions. Native project `.codex/hooks.json` can reference the installed
adapter; runtime storage remains solely `.agentic-execution/`. Do not alter
existing project/user declarations automatically or add a new generic installer.
Do not place a Codex-only hook in a default location that another host might load
without verifying its compatibility. Optional plugin packaging can use native
Codex manifest support only if its actual discovery is established; it is not a
prerequisite for standalone Skill use or permission to modify other hosts.

Native exact-hook trust is required; do not bypass it. Verification should use
isolated, expressly authorized Codex test sessions and declarations like the
existing experiment, preserving unrelated hooks/configuration. Registration from
nested cwd needs actual project-root write permission; a path-resolution pass
alone is insufficient. Test granted and denied permissions without normalizing
real Task permissions or changing global runtime settings.

## Completion and Residuals

D02 specifies the root-only contract, exact source/authority boundaries, reuse,
failure/volume and host/permission limits. D03 must establish actual trigger,
trust, delivery and semantic verification; the generic Skill must not claim
those runtime guarantees from this source review. No implementation or install
has occurred. Detailed API/cap choices remain accepted Batch Planning, not an
unresolved choice about whether to preserve authority or existing recovery.
