# Reviewer configuration and invocation

Read for Executor profile confirmation, invocation or context recovery. Reviewers follow the shared [Review protocol](review-protocol.md) and assigned gate/evidence; they do not perform this setup or maintain invocation records. [Submission](review-submission.md) owns Executor round preparation and dispositions; [Waiting](waiting-and-continuation.md) owns pending behavior.

Executor is the main chat, not a reviewer. Task Plan contains exactly three roles. For new Tasks propose all three mappings for the current Executor harness; add another harness only when explicitly requested. Establish explicit human confirmation before main Discovery; one clear confirmation of the complete presented configuration suffices. Only an applicable consumer Reviewer profiles policy declaring complete role mappings and harness scope confirms them under policy instead; a partial, incompatible or unsupported declaration falls back to explicit confirmation per [Consumer policies](consumer-policies.md). Preserve existing confirmed mappings unless the human changes them.

```markdown
## Reviewer Profiles

Proposed — pending human confirmation. Illustrative current harness: Codex.

- **Batch:** Discovery and Execution Batch planning/execution.
  - Codex: Sol High
- **Final Substantive:** Task Definition and final substantive correctness.
  - Codex: Sol High
- **Final Completeness:** Final obligation and evidence completeness.
  - Codex: Sol High
```

Use the same structure for the actual current harness and any explicitly requested additions (for example, Claude Code: Opus High). Reflect the actual disposition in the status line (Confirmed by human or Confirmed under policy) and record its basis in Human Decisions. Executor selection is session-specific, not Plan configuration. Labels are recommendations, not guaranteed model IDs. Respect explicit selections already given, propose only missing in-scope mappings and resolve ambiguous confirmations. A confirmed mapping is the requested profile, not proof of installed capability. Previously confirmed complete three-role configurations remain valid in their established scope, including adopted legacy Tasks; this does not authorize an unconfigured harness. Verify support for the selected model and effort before that harness is used; reuse current capability evidence, disclose known incompatibilities and resolve them before affected use. Never guess equivalence or silently downgrade.

## Lifecycle

| Role                     | Profile            | Context                                                                       |
| ------------------------ | ------------------ | ----------------------------------------------------------------------------- |
| Discovery Batch          | Batch              | Fresh per definition cycle; retain for milestones/readiness                   |
| Final Task Definition    | Final Substantive  | Fresh per definition cycle, distinct from Discovery; retain for corrections   |
| Combined Execution Batch | Batch              | Fresh per batch; retain for planning and execution and their correction loops |
| Final Substantive        | Final Substantive  | Fresh whole-task review; follow final protocol for follow-up                  |
| Final Completeness       | Final Completeness | Distinct fresh context after substantive acceptance                           |

At most one active review within this Task; retained idle contexts allowed. No cross-Task lock or standalone Plan/Approval Impact Reviewer. Reviewed work, governing records and earlier responses stay read-only. The only permitted Task write is creating the assigned new original response under [Review protocol](review-protocol.md); authorized verification may use separate disposable test fixtures without altering submitted work. Use available host restrictions, distinguish host-enforced boundaries from instruction-only restrictions and honor stricter project policy. Prose, a tool label or a path argument does not establish filesystem confinement. Do not broaden permissions to enable writing without actual authorization; if safe writing or required enforcement is unavailable, report the blocker. Prohibit other Task edits, delegation and external actions. If a reviewer violates those boundaries, reject the compromised round, stop affected work and retire that context. Preserve any actual response (or verified interruption disposition per Review protocol) and record the rejection, actual changes/effects and authority; reconcile safely without silently undoing unrelated work. Assess earlier decisions from that context and downstream evidence for actual compromise; preserve valid historical decisions, but block reliance on affected ones until independently revalidated. Verify the old invocation ended, then obtain valid independent review in a fresh context before crossing affected gates.

## Invoke and verify

Before any independent invocation, load [Waiting and continuation](waiting-and-continuation.md) and applicable harness guidance unless reliably current; use them on recovery before resuming pending work. Do not treat this as repeated preflight.

1. Identify harness, select confirmed role entry. Establish installed support for model AND effort selection and independent context facilities; reuse that capability/configuration check while current. For each invocation require a supported explicit selection or verified configuration for both values; prose instructions alone, inherited unverified settings, guessed aliases or a shared-context fork cannot establish the requested setup.
2. Confirm no other active invocation for this Task and follow [Submission](review-submission.md) for pending intent, original path and identifiable scope/evidence. Fresh context must be independent of Executor and other reviewer conversations; authorized Task artifacts are legitimate shared evidence. Invoke once ready.
3. Verify actual invocation/context isolation, access, completion and response. Inspect available effective settings, overrides and fallback/substitution warnings. Label each model/effort **host-established**, **human-attested** (scope of observation), or **unknown**; keep requested values distinct. A reviewer self-report is not proof.
4. **Observability policy:** when supported explicit selection/verified configuration was used, independence, access and completed response are established, and no known mismatch or unresolved fallback warning exists, effective settings not exposed by the host may remain unknown. Record that limitation and which checks the host exposes; proceed without repeated human confirmation. This is the default, unless applicable human/project policy requires stricter verification. Do not extrapolate one UI attestation to later invocations or call unknown settings verified. On Resume preserve stricter existing policy and scoped exceptions; use the default for new Tasks; apply a changed default to an active Task only with authorized adoption of the new governing Skill release for pending gates, never retroactively relabel old acceptances.
5. **Hard stop** if confirmed mapping/selection unsupported, actual mismatch, fallback/substitution evidence unresolved, independence or completion cannot be established, required response/access/evidence missing, or stricter policy unmet. Recover/repeat under confirmed profile or request authorized resolution; no downgrade or self-acceptance. Preserve the original and invocation provenance under Review protocol before accepting.

## Host facilities

- Codex: follow [Codex Reviewer invocation](harness/codex/reviewers.md) for installed subagent facilities, profile selection, independent context and response permissions; [Codex waiting](harness/codex/waiting.md) applies to pending work. Common invocation and acceptance requirements still apply. Optional setup is not a required execution read.
- Claude Code: inspect installed Agent tool, model/effort support, non-fork mode, model allowlists/forced overrides, effort environment overrides and fallback; retain agent/session handle and use supported resume. Verify available tools and effective permissions for read-only inputs plus assigned-response writing. A tools allowlist is not path confinement; a permission-mode label does not prove a separate read-only sandbox. Do not bypass restrictions or change configuration just to produce a review file. Follow the Skill's waiting rules; prefer supported blocking invocation or event-driven continuation. These are capability checks, not a claim of an installed Claude Code test. [Documentation](https://code.claude.com/docs/en/sub-agents).
- Other harness: require equivalent supported capability. Documentation is not proof of installed feature; never invent commands or grant more permissions. A host-supported separate isolated session is acceptable if same contract is established.

## Recovery and profile changes

Lost/incompatible reviewer (including a retained idle context that cannot be resumed after a harness switch): establish any old invocation ended or cancel it where authorized and verify termination; start a fresh isolated same-role context using the current confirmed mapping for the next required gate, even when its round has not yet been prepared. Submit primary versions, earlier accepted planning/readiness decisions and relevant findings/corrections; preserve valid earlier acceptances. This is the exception to retaining the same reviewer within a definition cycle or batch. Record replacement lineage; ignore late superseded responses. Do not rerun accepted work, change the Plan, require definition re-entry or re-confirm the existing mapping just for a new harness using an existing confirmed mapping; verify actual capability and recover compatible independent context or replace it for a pending gate.

Mapping changes after confirmation, including adding a harness for handoff, require explicit human confirmation before use. Persist that decision and update only Plan's Reviewer Profiles through [document operations](record-helpers/documents.md). Profile-only configuration is not a strategic definition amendment: preserve unchanged definition, valid acceptances and launch; no Definition re-entry, new batch or renewed artifact approval solely for this change. The helper preserves document status, not the truth or authority of the configuration. Any simultaneous governing/authority/evidence change still follows [Changes and corrections](changes-and-corrections.md) and applicable stricter human policy.

Use the newly confirmed mapping for subsequent invocations. An active round finishes on its original profile unless the human requires immediate suspension/replacement; honor that restriction immediately and reconcile the old invocation before replacement. Replace incompatible idle context before the next invocation under the recovery rule above. Keep original responses, requested/effective profile provenance and replacement lineage; preserve valid previous acceptances absent actual compromise or changed governing obligations. A new configuration never retroactively relabels an earlier review or resolves unsupported settings.

While a round is active, record the actual confirmation in Human Decisions but defer editing its submitted Plan until [Freeze](evidence-and-checkpoints.md#identifying-reviewed-content) ends or is safely reconciled. Then apply the confirmed configuration before the next invocation; no re-review solely to incorporate it into otherwise unchanged strategic content.
