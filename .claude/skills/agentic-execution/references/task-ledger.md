# Task Ledger - actual lifecycle history

Maintain one logical root `task-ledger.md` from authorized initialization before D00 through completion or abandonment. The Ledger owns historical actual events and concise recovery navigation, not strategy, operational status, human authority or review responses. Link those owners rather than copying them. Use authorized storage and the mappings in [Task artifacts](task-artifacts.md); no Execution Plan or substantive Objective work before launch.

For a new Task initialize through [Record helpers](record-helpers/collections.md), then append the actual initialization event and governing revision/HD reference before D00. An init receipt verifies fresh file creation, not a recorded event. Interrupted bootstrap reuses existing actual events and completes only supported missing records; an empty/partial file is not evidence that no history once existed. Never overwrite lost history or fabricate initialization.

## Events and identity

Each material event is a readable section with helper-allocated LE-ID, short title, Time/Time Basis metadata and an Event body:

```markdown
### LE001 | Task initialized

- **Time:** 2026-01-01 09:00:00Z
- **Time Basis:** captured

#### Event

Fictional illustration only: Task records initialized; governing revision and
authorized mapping would be linked through Human Decisions in a real Task.
```

IDs are allocated from actual canonical history in recording order, not occurrence chronology, with minimum three digits extending past LE999. Never reuse/renumber or rewrite past events; corrections append a new event referring to the original. Code owns allocation/formatting/read-back; the Executor owns actual timing and content under [Timestamp policy](timestamp-policy.md#timestamp-capture). Include relevant Task/cycle/D/B/E/O/review identity, action/outcome, actor, versions, evidence, limitations, dependency effects and authority pointers. Distinguish preparation, actual invocation/start, partial/performed-unverified, failed/blocked/interrupted, accepted and checkpointed. Related starts/outcomes use stable operation identity and relevant LE links.

## Current Recovery Pointer

The immediately preceding `## Current Recovery Pointer` is a bounded metadata list, not another history or status dashboard. Required fields:

- **Phase:** current lifecycle phase; reference the effective definition/authority where needed.
- **Focus:** current Assignment/batch/Step or decision focus and a concise owning-record link.
- **Next:** next enabled action or the actual wait/input dependency, with its useful locator.

Optional fields only when applicable: **Pending** (invocation/decision identity and owning record), **Blocker** (specific obstacle and evidence), **Suspended** (identities and recovery reference). No other fields, empty placeholders, full histories, copied rationale, record bodies, inventories or embedded plans. Maximum 150 whitespace-delimited words for the supplied list, including metadata. Use short references rather than filling the budget.

Update through `ledger/pointer-set.py` only when material phase/focus/next/pending/blocker/suspension facts change. An event append does not require a pointer write. Pointer replacement preserves event/history bytes and needs no version token in the sequential-writer contract. The pointer is navigation, never proof of authority, approval or absence of pending work. Execution Plan owns operational status; decisions/review rounds own their actual dispositions.

## Deterministic append helper

Use `ledger/init.py`, `append.py`, `read.py` and `pointer-set.py` from the governing root as specified in [Record helpers](record-helpers/collections.md). Ordinary append takes title/time arguments and literal event prose on STDIN; it returns the actual ID, time, persisted Markdown and applicable preservation/read-back facts. Reuse those verified mechanics without additional ID/clock/file/Git probes. Semantic evidence, authority and remaining gate checks are not replaced. All failure, lost-receipt, unsupported-history and exceptional repair behavior has one owner in [Safety and exceptional recovery](record-helpers/recovery.md).

## Timestamp capture

Apply [Timestamp policy](timestamp-policy.md#timestamp-capture) to material events. Contemporaneous helper capture suffices at that boundary; obtain an earlier actual event/observation time when persistence occurs later. Never substitute later recording time for unknown historical occurrence.

## Recording and transitions

Record material actual starts/outcomes promptly: initialization, runtime continuation/Skill adoption, Discovery, reviews and correction dispositions, human decisions/policy dispositions and launch, batches/Steps/results, substantial jobs/external actions, re-entry/suspension, checkpoint preparation/authorized publication, recovery, Final Human Acceptance request/response and closure/termination. Related transitions actually coinciding may share an event. Do not log every tool call/edit/check/poll, the act of recording itself or pure efficiency deviations; preserve material integrity consequences.

Apply [Checkpointing](evidence-and-checkpoints.md#checkpoints): save actual acceptance and Close records before the required commit. Do not claim a commit succeeded before it ran, or append its own verified ID/success receipt afterward and leave a dirty Ledger. Git history and the verified handoff establish that persistence fact. At final Close record the actual completed closure checks/decision while final Git preservation is still pending; declare verified Completed only after commit verification, with no further Task-file write. Disabled has no commit event or checkpoint prerequisite. Later ordinary work may naturally reference an earlier checkpoint.

Before substantive work persist the owning operational status and actual start event; a successful receipt supplies its verified read-back. For reviews/non-idempotent actions/long jobs, preserve pending intent and recovery basis before invocation under the owning contract, then capture actual invocation/handle and outcome. Intent is not invocation. Record the fact once in its appropriate owner and link it from the Ledger; do not propagate runtime narratives into Brief/Plan, indexes or historical Discovery summaries. Local persistence is not remote visibility; no per-event commit/push or new gate. Respect actual checkpoint/publication authority.

## Legacy adoption

Existing Tasks retain their governing revision. Only for explicitly authorized adoption or interrupted adoption, load [Legacy Ledger adoption](recovery/adoption.md#legacy-ledger), which owns historical preservation, verified ID maxima, the actual adoption boundary and affected-gate reconciliation. Ordinary initialization cannot replace lost history or migrate it.

## Decision and risk cross-references

Use HD/AD/RT links to correlate actual events, authority, triggers and dispositions. Do not copy full decision/risk content or create a redundant event for every AD entry. Each artifact retains its distinct owner; reuse timestamps only for the same actual event.
