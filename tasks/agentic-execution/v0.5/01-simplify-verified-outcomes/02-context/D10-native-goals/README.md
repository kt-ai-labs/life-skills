# D10 - Native Goal Horizons And Controls

## Recommendation

Defer automated native Goal Integration (P09/A11) in this candidate. Accepted Batch goals are the strongest future horizon, but portable execution remains the default. Existing human-created goals can coexist only within their actual host controls and authority; they are not Task state or permission. Do not add a goal manager, automatic Batch goal rotation, new adapter or compulsory goal setup. No goal was created or mutated during Discovery.

## Evidence And Surface Limits

Public sources accessed 2026-12-10:

- [Official developer commands](https://learn.chatgpt.com/docs/developer-commands.md), `/goal` section: set/view/edit/pause/resume/clear through the user interface; persistent chat attachment; nonempty objective, 4,000-character limit. CLI and IDE/app surfaces differ. An initial HTML redirect was unsuitable; its linked Markdown source supplied the focused section. The presumed changelog Markdown endpoint returned 404; no release-date claim is based on it.
- [Public Codex source](https://github.com/openai/codex/tree/58b96e508015d2920cd2ef43fe2b1555c1b3517d), exact current-main revision inspected read-only through the GitHub tree API. This revision is not established as the installed binary source.
- [Goal tool implementation](https://github.com/openai/codex/blob/58b96e508015d2920cd2ef43fe2b1555c1b3517d/codex-rs/ext/goal/src/tool.rs): persistent-thread requirement, one unfinished goal, get/create/status update, complete/blocked/paused updates; objective replacement/resume are not exposed by that update operation. Agent-created objectives enter untrusted additional context, not user authority.
- [Continuation steering](https://github.com/openai/codex/blob/58b96e508015d2920cd2ef43fe2b1555c1b3517d/codex-rs/ext/goal/templates/goals/continuation.md) and [runtime](https://github.com/openai/codex/blob/58b96e508015d2920cd2ef43fe2b1555c1b3517d/codex-rs/ext/goal/src/runtime.rs): objective/budget/progress steering, completion and repeated-blocker audit, idle-start admission and continuation deferral. These source mechanisms do not establish event-driven Reviewer completion, host wait compatibility or absence of extra inference on this client.
- [User-goal context](https://github.com/openai/codex/blob/58b96e508015d2920cd2ef43fe2b1555c1b3517d/codex-rs/core/src/context/user_goal.rs) and [persistence](https://github.com/openai/codex/blob/58b96e508015d2920cd2ef43fe2b1555c1b3517d/codex-rs/app-server/src/request_processors/thread_goal_user_context.rs): host-annotated user provenance is distinct from tool-created objectives; large objective text is omitted whole from bounded user-context evidence. Replay/persistence and compaction-boundary identification exist, not a guarantee that all Task context is retained. Goal retrieval remains necessary when omitted.

Installed CLI reports `codex-cli 0.175.0` (with a sandbox PATH-alias warning). The current conversation separately exposes `get_goal`, `create_goal` and `update_goal` definitions. Those definitions permit creation only on explicit request, status completion only after actual achievement, pause only on explicit user request, and blocked only after three consecutive same-blocker goal turns. They do not expose objective editing, clear or resume. Tool availability is established; successful operation and continuation behavior were not exercised. CLI version is not provenance for the current API harness backend. No configuration, daemon, UI interaction or native capability trial was performed.

## Horizon Comparison

| Horizon | Potential Value | Added Cost / Risk | Disposition |
| --- | --- | --- | --- |
| Task | Stable overall outcome across phases | Abstract target may repeatedly drive work across unapproved gates; long-lived authority changes and external suspension need reconciliation | Not selected |
| Accepted Batch | Concrete Steps, scope, evidence and review/checkpoint obligations | Goal rotation needs completion/replacement; amendments, rejected reviews and human suspension must not fabricate achievement | Best future research horizon, defer automatic integration |
| Lifecycle-specific | Concrete Definition or correction horizon | Another naming/rotation system; approval/wait boundaries remain | Not selected |
| No native goal | Existing portable Single Focus, Ledger, accepted Plan, native waits and recovery | Model adherence remains imperfect and must be evaluated | Default and mandatory fallback |

## Safe Boundaries And Lifecycle Cost

A supported future Batch goal should reference the exact accepted Batch and owning artifacts, not copy the Brief/Plan/HD into another state store. It would start only under explicit goal authority after Planning Acceptance and end only after the goal's full declared execution/review/preservation scope is achieved. A correction does not shrink success; an unaccepted amendment cannot silently replace the objective. Goal complete is not Batch Acceptance, Task Close or Human Acceptance.

During pending reviews, use existing actual handles and effective native blocking waits; a goal continuation cannot justify no-op activity, parallel reviews or ending a pending turn without supported continuation. Canonical Task suspension/revocation applies immediately. Where model tools cannot pause/resume/replace consistently with actual authority, the human/controller must resolve the goal; do not mark it complete or blocked merely to stop continuation. Budget exhaustion does not establish success or Task authority to resume. Required effective Brief/Plan/Skill/authority/state recovery reads are unchanged; reconcile the actual native goal against them rather than treating its text as recovery.

The decisive current cost is an additional lifecycle requiring human/controller controls and conflict handling, with no measured continuation/context benefit. Source steering itself repeats verification/progress obligations. Removing portable recovery/waiting safeguards is unjustified. A small coexistence clarification may belong in existing harness guidance, but this Task does not implement or test a goal integration.

## Verification And Outcome

Documented UI, public source and exposed tool definitions are distinct evidence classes. No installed behavioral or empirical claim is made. Future external research should test accepted-Batch focus through compaction, live waits, rejected review/correction, suspension/stop, stale goals and excessive automatic continuation on exact identified clients, against the no-goal baseline. That future goal-specific research is not a prerequisite external trial or new scope obligation for this candidate. D13 retains P09/A11 as deferred with these revisitable sources and boundaries.
