# Codex Root Context Adapter

Optional, separate Codex integration for the Root Executor. The operational Skill
and its standalone/other-host recovery remain independent. Install this directory
beside the complete `skills/agentic-execution/` tree; Python 3.12+ and Git are required.
No installer, global configuration change or Skill-version adoption is performed.

## Registration and Declaration

Git-ignore the entire project-root `.agentic-execution/` directory before use.
Once the Task Directory is known, including continuation, the Root runs:

```sh
python3 /ABSOLUTE/agentic-execution/codex/adapter.py register \
  --skill-directory /ABSOLUTE/governing-skill \
  --task-directory /ABSOLUTE/current-task
```

Use actual existing authorized ordinary paths. The command requires valid equal
`CODEX_SESSION_ID` and `CODEX_THREAD_ID`; no identity or role override is accepted.
A child with distinct identifiers cannot register as Root. Nested cwd resolves the
Git worktree root, but does not grant root write permission. Existing registrations
are atomically replaced when this session switches Tasks. The sole runtime record,
`.agentic-execution/active/<session-id>.json`, contains exactly `session_id`,
`role: root_executor`, `skill_directory` and `task_directory`. Registrations persist;
stale pointers outliving explicit Skill use are an accepted initial limitation.
There is no deactivation, expiry, cleanup, transcript analysis or AI Task detection.

Adapt [hooks.example.json](hooks.example.json) into authorized project-local
`.codex/hooks.json`, supplying the actual Python interpreter and adapter paths.
Review/trust the exact declaration through native Codex mechanisms. Do not overwrite
unrelated hooks or bypass trust. Configuration is independent of runtime storage.
Only `SessionStart` matching `^compact$` is used. `PostCompact` is not an injection
path; child post-compaction restoration is not supported. Keep existing child and
Reviewer recovery mechanisms.

## Context and Failure Boundary

Lookup uses the hook JSON's exact `session_id` and `cwd`, never inherited hook shell
identifiers. No matching registration is silent and creates/scans/writes nothing.
Current sources are read at restoration time, not cached in the registration:

- Registered governing `SKILL.md` and `references/state-and-recovery.md`.
- Complete canonical working Brief/Plan and Ledger Restore Pointer through existing readers.
- Current Batch region when present, excluding Next/Historical batches.
- Complete Human Decisions through existing recorded-effective/collection readers.
  Excluded records or projection warnings cause complete-history fallback because
  scope/applicability are not mechanically decided.

The generic wrapper identifies the native compaction summary as contextual and
potentially erroneous or incomplete, distinguishes the restored persisted sources,
and routes reconciliation to the registered Skill's existing Recovery instructions.
It adds no phase, gate or scenario-specific rules. Restored sources retain their
existing authority and applicability under the governing Skill. No full Ledger, Private Evidence, transcript, linked
evidence or unrelated history is injected. Canonical mappings only; other mappings
require existing Recovery, not a second mapping registry.

Unsafe, missing, malformed, observed-changing or oversized matched sources produce
bounded recovery guidance, never truncated/partial Task context or a successful
recovery claim. Ordinary nonlinked paths and observed source consistency are checked;
trusted local artifacts remain inputs, not an adversarial-filesystem security boundary.
The 131072-byte UTF-8 assembly ceiling is separate from the declaration's approximate
token spill threshold. Installed 0.177.4 accepts that declaration; complete native
delivery and semantic recovery require actual verification. Hook execution alone
does not establish restored obligations or preserved Human Authority.
