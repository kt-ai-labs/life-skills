# Reviewer configuration and invocation

Executor uses this page for profiles, independent contexts and replacement; [Submission](review-submission.md) owns round records and [Waiting](waiting-and-continuation.md) pending behavior. Reviewers follow [Review protocol](review-protocol.md), [Workspaces](reviewer-workspaces.md) and their gate, not Executor setup.

## Configure profiles

Plan has exactly three default roles. For a new Task propose complete mappings for the current Executor harness; add another harness only on explicit request. Before main Discovery obtain one explicit human confirmation of the presented configuration, or a qualifying complete consumer Reviewer-profile policy under [Consumer policies](consumer-policies.md). Partial, incompatible or unsupported policies fall back to explicit confirmation. Reuse existing unambiguous in-scope confirmations; resolve only missing or ambiguous selections. Executor profile is session-specific, never Plan configuration.

```markdown
## Reviewer Profiles

Proposed - pending human confirmation. Illustrative harness: Codex.

- **Batch:** Discovery and Execution Batch planning/execution.
  - Codex: Sol High
- **Final Substantive:** Task Definition and final substantive correctness.
  - Codex: Sol High
- **Final Completeness:** Final obligation and evidence completeness.
  - Codex: Sol High
```

Use the same structure for actual configured harnesses (for example, Claude Code: Opus High). File the actual human/policy confirmation and basis in Human Decisions. Labels are recommendations, not guaranteed native IDs or installed capabilities; never guess equivalence or silently downgrade.

## Optional Gate Overrides

Inside Reviewer Profiles an optional level-three `Gate Overrides` subsection supplies complete model/effort for selected gates/harnesses in the same list format:

```markdown
### Gate Overrides

- **Execution Batch Planning:**
  - Codex: Sol Max
```

Six fixed gates map Discovery Batch, Execution Batch Planning and Execution Batch Acceptance to **Batch**; Final Task Definition and Final Execution Substantive to **Final Substantive**; Final Execution Completeness to **Final Completeness**. Select the configured harness's confirmed override, otherwise its complete default. Invalid, duplicate, unknown or partial entries block selection, never fall through. One mapping does not configure another. [Profile resolution](record-helpers/documents.md#profile-resolution) checks structure, not confirmation, support or effective runtime. Overrides follow the same confirmation, subsequent-invocation and Freeze rules as defaults; no additional configuration owner or gate.

## Lifecycle

| Review                   | Context                                                                     |
| ------------------------ | --------------------------------------------------------------------------- |
| Discovery Batch          | Fresh per Definition Cycle; retain across completed-Batch/correction rounds |
| Final Task Definition    | Fresh per cycle, distinct from Discovery; retain across corrections         |
| Combined Execution Batch | Fresh per batch; retain across planning/execution/corrections               |
| Final Substantive        | Fresh whole-Task context; follow Final acceptance for follow-up             |
| Final Completeness       | Distinct fresh context after substantive acceptance                         |

At most one active review per Task; idle retained contexts are allowed. No cross-Task lock or separate Approval Impact Reviewer. [Workspaces](reviewer-workspaces.md#ownership-and-boundaries) owns read-only inputs, assigned writes, independence and enforcement limitations.

If a Reviewer violates its boundaries, reject the compromised round, stop affected reliance and retire it after verifying the invocation ended. Preserve actual originals/workspace evidence or truthful interruption disposition; record actual changes, effects and rejection. Reconcile safely without undoing unrelated work. Reassess that lineage's earlier acceptances and dependent evidence for actual compromise; preserve valid history, independently revalidate affected scope in a fresh context/workspace before crossing its gate.

## Invoke and verify

Load current [Waiting](waiting-and-continuation.md) and applicable harness guidance before the first invocation or pending recovery. For each round:

1. Resolve the confirmed gate/harness mapping. Establish installed model **and** effort selection plus independent context support; reuse still-current capability checks. Require supported explicit selection or verified configuration for both values. Prose, inherited unknown settings, guessed aliases or shared-context forks do not establish the profile.
2. Follow Submission for identifiable evidence, pending intent and unused original; verify no other active Task review. Fresh context must be independent of Executor and other reviewer conversations; authorized Task artifacts are legitimate shared evidence. Invoke once ready.
3. Establish actual invocation/isolation, required access, completion and original response. Inspect exposed effective settings, overrides and fallback/substitution warnings. Label each requested/effective value separately as **host-established**, **human-attested** (actual scope), or **unknown**. Reviewer self-report is not proof.
4. **Observability policy:** supported explicit selection/verified configuration, established independence/access/completion and no known mismatch or unresolved fallback suffice when backend settings are not exposed. Record unknowns and exposed checks, then proceed without redundant human confirmation; never claim unknowns verified or extend a UI attestation to later invocations. Preserve stricter human/project requirements and scoped historical exceptions. Changed defaults govern active Tasks only through authorized adoption, never retroactive relabeling.
5. **Hard stop:** unsupported mapping/selection, actual mismatch, unresolved fallback, unestablished independence/completion, missing mandatory response/access/evidence or unmet stricter policy. Recover/repeat under the confirmed profile or seek necessary authority; no self-acceptance or downgrade.

## Host facilities

- **Codex:** [Reviewer invocation](harness/codex/reviewers.md) and [Waiting](harness/codex/waiting.md) supply native selection/context controls; optional setup is not a required execution read.
- **Claude Code:** inspect installed Agent model/effort, non-fork/resume support, allowlists, forced/environment overrides, fallback, tools and actual write permissions. Retain agent/session identity and prefer supported blocking/event-driven continuation. An allowlist or permission label is not path confinement; do not bypass restrictions or change configuration just to produce an original. [Documentation](https://code.claude.com/docs/en/sub-agents) is not an installed-client test.
- **Other harness:** require equivalent demonstrated capability, including a host-supported separate isolated session where appropriate; never invent commands or expand permissions.

## Recovery and profile changes

[Workspaces](reviewer-workspaces.md#recover-and-reuse) owns retained recovery/check reuse. Lost or incompatible context requires fresh independent lineage, not continuity manufactured from notes. Reconcile the old invocation under [Pending recovery](recovery/pending.md), establish it ended (or authorized cancellation actually terminated it), allocate a distinct workspace and invoke the current confirmed same-role mapping. Supply primary versions, valid earlier planning/readiness and relevant findings/corrections. Preserve valid acceptances; ignore late superseded responses. Context replacement alone requires neither repeated work, Plan changes, re-entry nor reconfirmation of an already configured harness; verify actual capability.

Subsequent mapping changes/additional harnesses require explicit human confirmation. Persist the decision and update only Plan Reviewer Profiles via [document operations](record-helpers/documents.md), preserving unchanged strategic acceptance/launch. Profile-only changes require no re-entry, batch or artifact reapproval; simultaneous substantive/authority/evidence changes follow [Changes](changes-and-corrections.md). A helper's status preservation is not authorization.

New mappings govern subsequent invocations. Active rounds finish on the original profile unless the human requires immediate suspension/replacement; honor restrictions immediately and reconcile before replacement. Replace incompatible idle contexts before their next invocation. During Freeze record the actual confirmation, but defer editing the submitted Plan until review ends or is safely reconciled. Preserve historical requested/effective provenance, responses and lineage; no retroactive profile changes or review solely for accurate configuration filing.
