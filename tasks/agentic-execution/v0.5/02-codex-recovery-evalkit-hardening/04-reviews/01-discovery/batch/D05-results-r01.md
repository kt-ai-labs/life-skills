# C01 Discovery Findings Milestone Review

- **Task:** 02-codex-recovery-evalkit-hardening
- **Role / Scope:** discovery-batch / C01 findings and blocker milestone
- **Lineage / Round:** reviewer-01 / D05-results-r01
- **Submitted Snapshot:** `4427345432fb9f0d335e90dfaa1cf475679a0b02`
- **Submitted histories:** Task Ledger LE001-LE017 and submitted pointer; Human Decisions HD001-HD003; Agentic Decisions AD001-AD002; Risk Tripwires RT001-RT003.
- **Governing Skill:** repository-local `.agents/skills/agentic-execution/`, recoverable at commit `7d14f7186cc8ccff0f55cc01e5de2fbf5003a2ed`, tree `dfee4345d640ec0247e38d2acbcd51b4377d7012`.

## Decision

**Accepted (C01 findings milestone; Snapshot `4427345432fb9f0d335e90dfaa1cf475679a0b02`).**

The submitted planning findings, their incorporation into the current drafts, and the explicit D03 blocker satisfy this meaningful milestone. No unresolved Critical, High or Medium finding, or missing mandatory findings-milestone check, prevents this decision.

**Discovery readiness remains unavailable.** D03 still lacks the exact Human-designated earlier failed evaluation, its failure assertion and authorized input scope. This review accepts the investigation findings and honest blocked disposition, not completion of D03. Resolving that input must be followed by the applicable remaining Discovery work and explicit current-version readiness assessment.

This is not Final Task Definition acceptance, Human Brief or Plan acceptance, launch, approval of the implementation baseline, adoption of the canonical candidate, acceptance of the discontinued Task, or authorization for live tests, configuration changes or publication.

## Contract and Reviewed Content

Applied root `AGENTS.md` and the exact governing installation's complete entrypoint, Review Protocol, Reviewer Workspaces, Discovery, Task Artifacts, Review Ledger and original-response writer contracts. Refreshed applicable shared-helper, timestamp, Recovery, Task Context and Observations boundaries. The canonical implementation and its references were inspected as source/interface evidence, not adopted instructions.

Recovered the actual retained Ledger identity, all RE001-RE004, prior [D00-initial-r01 original](D00-initial-r01.md), and permitted own-workspace evidence. The Ledger was continued, not reinitialized or replaced. The prior original has no findings requiring correction disposition and remains unchanged; its acceptance covers the initial queue on `eb967dc286e970d8bc90e7420b95a9c5bb0f80c9` only.

Read the complete current submitted records from disk:

- [Request and material dialogue](../../../01-task/request.md), [Draft Brief](../../../01-task/task-brief.md) and [Draft Plan](../../../01-task/task-plan.md).
- [D00 orientation](../../../02-context/D00-initial-discovery/README.md), [living queue](../../../02-context/D00-initial-discovery/plan.md), and [Context index](../../../02-context/index.md).
- [D01 baseline](../../../02-context/D01-baseline/README.md), [D02 restoration](../../../02-context/D02-root-restoration/README.md), [D03 verification/blocker](../../../02-context/D03-verification/README.md), [D04 directory protection](../../../02-context/D04-directory-confidentiality/README.md), and [D05 HTTPS/assurance](../../../02-context/D05-https-assurance/README.md).
- [Human Decisions](../../../human-decisions.md), [Agentic Decisions](../../../agentic-decisions.md), [Risk Tripwires](../../../risk-tripwires.md), and [Task Ledger](../../../task-ledger.md), restricted to the submitted prefix and Snapshot pointer for judgment.

`git ls-tree` confirms the complete ordinary Task submission, including the prior original and retained Ledger. Comparison against the Snapshot shows only later Executor pointer/LE018 recording and Reviewer-owned Ledger changes. LE001-LE017 and submitted substance are unchanged. LE018 and later invocation/disposition records are outside this verdict's submitted prefix.

The changes since the initial review are Discovery reports, explicit strategy proposals, draft incorporation, navigation and recorded outcomes. No implementation, live result or fresh full audit is submitted or expected at this milestone. Scoped diff and non-ignored untracked checks confirm that the governing Skill, canonical implementation, EvalKit, experiment, maintenance guidance and discontinued Task remain unchanged from the starting commit.

## Findings

No blocking findings or required corrections identified within this milestone's scope. No finding IDs are invented. The existing D03 prerequisite is preserved below as P01; it is not waived, relabeled as completed, or converted into a defect requiring an unauthorized search.

## Assessment and Primary Evidence

### Baseline and Scope Fidelity

Independently verified the identities in D01/AD001 with `git rev-parse` and scoped Git comparison:

| Source | Verified identity |
| --- | --- |
| Governing installation and canonical Skill at `99bc92ff02bd5da78ea4dcb134dd99d0cef0df83` | `dfee4345d640ec0247e38d2acbcd51b4377d7012` |
| Current canonical Skill and candidate at `5320644eeb5f6950bb5e17599fdfd03cb326beb5` | `95327e9159ae138e1fb5a9d3fc5a4328c4bdcaa3` |
| EvalKit at all compared revisions | `0a693a4994887638a474f4e69b714ff5bc33ff1f` |

The Skill delta is 52 files, 2,609 insertions and 331 deletions; EvalKit is unchanged. The current-substrate proposal is reasoned against restoring the pin and constructing an intermediate revision. Retention of existing Group, request/Execution Plan, profile, preflight and record APIs is explicitly substrate retention, not additional Task obligations or inherited acceptance. Avoiding a broad rollback is proportionate to G01/G02 and allows matched restoration comparisons.

This establishes the alternatives and narrow rationale, not validity or efficacy of every candidate surface. The Plan retains fresh complete affected assurance and explicit Human Plan acceptance. P01 may materially change the baseline proposal. Neither tree identity nor the `0.5.0` development label supplies approval.

Brief O01-O03 and matching Plan Objectives preserve the original recovery, directory confidentiality and provider transport obligations. Codex, operational Skill and EvalKit retain separate owners. No registration cleanup, Reviewer restoration, generic secret framework, compatibility switch, second state source or additional lifecycle gate is proposed.

### Root Registration and Authority Selection

Read [activate.py (historical source)](../../../../../../../plugins/general/agentic-execution/evals/experiments/codex-compaction-hook/README.md#historical-sources), [runtime.py (historical source)](../../../../../../../plugins/general/agentic-execution/evals/experiments/codex-compaction-hook/README.md#historical-sources), [hook.py (historical source)](../../../../../../../plugins/general/agentic-execution/evals/experiments/codex-compaction-hook/README.md#historical-sources), [live.py (historical source)](../../../../../../../plugins/general/agentic-execution/evals/experiments/codex-compaction-hook/README.md#historical-sources) and [manual.py (historical source)](../../../../../../../plugins/general/agentic-execution/evals/experiments/codex-compaction-hook/README.md#historical-sources). The existing experiment uses a hashed session/thread registration, refuses changed replacement and injects only a marker. D02 correctly distinguishes that implementation from the proposed four-field, persistent `.agentic-execution/active/<session-id>.json` registration with same-session Task replacement.

D02/O01 require actual equal root shell IDs with no omitted-ID or caller-role fallback, exact hook-payload lookup from cwd, root-only `SessionStart(compact)`, validated paths and silent missing-registration behavior without scanning or writes. Registration does not establish Task authority. Stale persistence remains the Human-accepted limitation, not a reason to implement deactivation or detection.

The governing [Recovery](../../../../../../../.agents/skills/agentic-execution/references/state-and-recovery.md) and [Task Context](../../../../../../../.agents/skills/agentic-execution/references/record-helpers/context.md) remain the owners of effective-definition and authority reconciliation. Both inspected `common.context` implementations return complete working Brief/Plan and navigation, with `authority: not_evaluated` and non-atomic reads. The proposed adapter labels current persisted content separately from the fallible native summary and routes effective-version ambiguity through existing Recovery before ordinary work.

Read complete canonical [common.records](../../../../../../../plugins/general/agentic-execution/skills/agentic-execution/scripts/common/records.py), particularly `relationships`, `recorded_effective` and `read`, plus [common.task_records](../../../../../../../plugins/general/agentic-execution/skills/agentic-execution/scripts/common/task_records.py). Explicit HD projections report excluded IDs, witnesses, warnings and unevaluated authority/applicability/conditions/scope; they do not prove consent. Their owning contract requires actual whole-choice intent for replacement and primary reconciliation of composite, conditional and historical decisions. Exact-ID and complete-history reads remain available.

D02/AD002/O01 preserve these limits, complete-record and complete-history fallback, and prohibit last-N, keyword-only or pointer-only authority selection. The Current Batch reader can return its complete region without Next/Historical content and explicitly leaves acceptance and semantic completeness unevaluated. No private references or entire Ledger are injected.

Canonical mappings, a finite non-truncating assembly boundary, safe failure/recovery output, and deferred native cap/API verification are explicit limits rather than unsupported portability claims. Separate Codex declarations/routing, native trust and actual root-write permissions are proposed; no automatic installer, other-host recovery change or project/global configuration mutation is authorized.

### Controlled Verification and D03

The primary `Client.compact` implementation calls `thread/compact/start`; it cannot establish automatic or TUI compaction. The manual launcher is a real CLI path whose runtime result remains unverified. The supplied experiment report and earlier bounded checks are feasibility context, not semantic recovery evidence for this Task.

D03/O01 specify matched arms with identical selected Skill, runtime/model/effort, scenario, authority inputs and permissions, differing only in restoration enabled/disabled. They require actual automatic trigger evidence and real PTY `/compact` evidence, complete context delivery, and semantic obligation/next-action/current-authority outcomes. Transport markers alone are not the oracle. A newly recorded synthetic restriction or Task switch tests recovery of current persisted context, not merely remembered state.

Root replacement, missing registration despite another session's registration, actual child isolation, nested cwd, granted/denied permissions and malformed/changing/oversized source cases are covered. Negative or inconclusive incremental results and all failed/incomplete attempts remain valid evidence; historical trials and the discontinued Task must not be restarted.

D03, Exchange 3, LE012, RT002, queue, index and drafts consistently identify the exact missing regression source and its authorization dependency. No guessed failure, sibling-run scan or transcript-based substitute is proposed. Continuing independent D04/D05 planning is compatible with that blocker and does not imply a pause, suspension, readiness or new gate.

### Directory Snapshot Confidentiality

Read complete [snapshot.py](../../../../../../../plugins/general/agentic-execution/evals/evalkit/snapshot.py), [snapshot tests](../../../../../../../plugins/general/agentic-execution/evals/tests/test_snapshot.py), [synthetic builders](../../../../../../../plugins/general/agentic-execution/evals/tests/synth.py), and relevant preparation/evidence paths. `_capture_directory` currently reads bytes without recognized-name or applicable-ignore validation. `freeze` captures before creating fingerprint storage. Valid identity is sorted path/hash/executable-bit content, while Git and worktree have separate existing selection/provenance semantics.

D04/O02 address the actual pre-read guarantee: complete inventory and validation before any selected content read; recognized confidential roots/directories and `.env`/auth/browser-state names; whole-source rejection; fixed validated capture candidates; repeated validation/consistency; and no silent filtering. Recognition explicitly includes `auth-state.json` and `*.auth-state.json`, selected/empty `private-evidence/` and `.auth/`, and bounded storage-state naming families.

The proposed directory-only native Git query covers nested rules, info/global excludes, ignored parents, negations and actual tracked semantics with NUL-safe paths. It does not use `--no-index` to redefine tracked files as ignored. D04 correctly identifies that the existing snapshot wrapper suppresses global/system configuration and cannot be blindly reused for applicable global-ignore checks; the Git/worktree paths remain unchanged.

The test matrix requires read/copy sentinels and absent snapshot-store entries, including a legitimate file sorting before contamination, not merely rejection messages. It preserves valid fingerprints, default exclusions, modes, freeze/install behavior and source-change checks. Protection remains name/ignore-based for stable sources, not secret-value scanning, adversarial race protection or a filesystem confidentiality certificate. Accepted local filesystem permission risk is not expanded into permission migration. These are suitable planning obligations; their implementation and regressions remain future work.

### HTTPS and Remaining Constraints

Read complete [config.py](../../../../../../../plugins/general/agentic-execution/evals/evalkit/config.py), [provider tests](../../../../../../../plugins/general/agentic-execution/evals/tests/test_prepare.py), [INFRASTRUCTURE.md](../../../../../../../plugins/general/agentic-execution/evals/INFRASTRUCTURE.md) and [example configuration](../../../../../../../plugins/general/agentic-execution/evals/experiment.example.toml). Direct and selected imported providers converge on `_codex_import`'s settings validation.

D05/O03 correctly target that shared scheme check and preserve hostname, userinfo, query, fragment, types, nonnegative retries, responses wire API, authentication constraints, default/no-endpoint behavior and bounded non-secret errors. The direct/imported regression matrix covers HTTPS positives and HTTP public/localhost/IPv4/IPv6/port negatives. Existing HTTPS examples remain valid; documentation and example comments must state the new boundary without historical evidence churn.

No localhost exception, silent upgrade, compatibility switch, additional URL policy or native Codex configuration migration is proposed. HTTPS parsing is not TLS-handshake or reachability evidence. A missing TLS prerequisite must block an affected live EvalKit claim rather than weaken HTTPS enforcement.

### Assurance and Preservation

The Plan and D05 retain [maintenance guidance](../../../../../../../docs/agentic-execution/README.md)'s fresh complete Skill/affected-architecture audit, C/H/M correction and full-scope repeat, plus full applicable tests, references, examples, manifests, marketplaces and packaging. Focused tests and a source audit do not substitute for actual automatic/TUI semantic verification. No fresh full audit or test pass is claimed here.

Both actual package manifests, `plugin.json` and `.claude-plugin/plugin.json`, declare the unpublished `0.5.0` candidate; both marketplaces point to the canonical plugin. Existing integration tests cover these owners. The repository Prettier file exists and Node reports `v22.22.3`; this establishes availability only.

Read removal commit `51e845ec4cdb3fae62c3e11e3c301387f37a4c9b` filenames and independently confirmed both repository-local Playwright CLI directories are absent and untracked. That is current repository-local absence, not certification of all global tools or a later publication tree. Unrelated Browser Research capability remains outside removal scope.

Native ignore checks confirm root runtime, Task-private and experimental private storage exclusion; tracked/staged listings contain none. Git preservation covers the complete non-ignored Task. Ignored evidence remains local and is not remotely recoverable. Publication-readiness verification, including checking the exact intended release tree against all applicable publication requirements, remains an existing duty separate from this milestone. Neither private Git status nor this milestone authorizes publication, public merge or release.

## Pending Proposals and Prerequisites

| ID | Remaining matter | Consequence / required disposition |
| --- | --- | --- |
| P01 | Exact Human-designated failed evaluation/run/report, failure assertion and authorized read/retention scope. | D03 and readiness remain blocked. Obtain the Human input, investigate only that authorized scope, reconcile any affected baseline/strategy and complete applicable Discovery/review. Do not guess, broaden access or restart old trials. |
| P02 | D01/AD001 exact current-substrate retention and D02/AD002 owner-based assembly proposals. | They are not approved decisions. Human Plan acceptance must cover the identifiable proposals after the existing independent Definition process; this Task continues under its original governing pin. |
| P03 | Native output cap/full delivery, canonical mapping limitations, installed runtime identity, hook trust and granted/denied permission behavior. | Settle bounded operational details in accepted Batch Planning and verify actual behavior under applicable authorization. Preserve safe existing Recovery fallback and disclose unsupported surfaces; do not claim generic portability or authority from a helper. |
| P04 | Actual implementation/live verification and complete affected assurance. | Readiness, Final Task Definition, separate Human Brief/Plan acceptance and launch remain prerequisites. Static checks are not empirical completion, and optional later EvalKit use must honor its own isolation and per-live-step authority. |
| P05 | Exact intended release tree, verification against all applicable publication requirements and explicit release/publication authority. | Keep experiment, Task records and raw evidence outside public publication. Recheck removal/exclusions on the intended state; no publication or previous-Task lifecycle transition is authorized. |

## Access and Evidence Limits

All ordinary inputs necessary to assess this milestone were accessible. P01 is an explicitly missing Human input, not an inaccessible artifact that this Reviewer is authorized to discover independently. No raw protocols, credentials, saved transcripts, sibling runs or additional private evidence were read. Earlier own-workspace bounded experiment checks remain historical and were not relabeled as fresh observations.

Tests and implementation were inspected, not executed. No live inference, automatic/TUI test, registration, hook/configuration change, installation, delegation, external action, commit, push or publication was performed. Public documentation cited by the Discovery reports was not fetched during this review; its claims are planning context, not installed-client proof.

Host invocation, effective settings and native completion remain for the Executor to verify from actual host evidence, not Reviewer self-attestation or workspace existence. Ownership is instruction-only within the inherited sandbox, not separate OS confinement.

Material checks and recovery evidence are retained in the assigned [Review Ledger](../../reviewer-workspaces/C01-discovery/review-ledger.md), RE005-RE007. The required final handoff will follow verified persistence of this immutable original. This original alone records the current milestone verdict; neither it nor the Ledger grants readiness or Human authority.
