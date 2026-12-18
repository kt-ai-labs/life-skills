# C01 Discovery Readiness Review

- **Task:** `02-codex-recovery-evalkit-hardening`.
- **Role / Scope:** independent Discovery Batch Reviewer / C01 readiness.
- **Lineage / Round:** fresh `reviewer-02` / `readiness-r01`.
- **Submitted Snapshot:** `7b86372d84c3cb6e020d3902c7ced71ef13e2ab2`.
- **Governing Skill:** `.agents/skills/agentic-execution/`, complete tree `dfee4345d640ec0247e38d2acbcd51b4377d7012`, recoverable at starting commit `7d14f7186cc8ccff0f55cc01e5de2fbf5003a2ed`.
- **Requested profile:** Codex Sol Max, explicitly human-confirmed; effective settings are not self-certified.

## Decision

**Accepted (C01 Discovery readiness; Snapshot `7b86372d84c3cb6e020d3902c7ced71ef13e2ab2`).**

All five Discovery readiness criteria are satisfied for this planning submission. No unresolved Critical, High or Medium finding, inaccessible mandatory planning evidence, incompatible essential choice, or decision required at this gate prevents acceptance.

This is not Final Task Definition acceptance, Human Brief or Plan acceptance, implementation-baseline approval, governing-version adoption, execution launch, acceptance of the discontinued Task, or publication authority. Fully specified baseline and assembly proposals may pass this planning gate while awaiting Human approval. Actual native automatic/TUI behavior remains planned verification, not an observed result of this review.

## Contract and Submitted Scope

Read the entire governing `SKILL.md` and assigned Review Protocol, Reviewer Workspaces, Discovery readiness, Task Artifacts, Review Ledger and response-writer references. Applicable timestamp, shared-helper, Recovery, Task Context, final-acceptance and profile-observability contracts informed the checks. Repository `AGENTS.md` governs storage, confidentiality, maintenance and authority. Current canonical references were inspected as implementation/interface evidence, not adopted as this Task's governing contract.

Read the complete submitted material:

- [Brief](../../../01-task/task-brief.md), [Plan](../../../01-task/task-plan.md), and [request through Exchange 5](../../../01-task/request.md).
- [D00](../../../02-context/D00-initial-discovery/README.md), [D01](../../../02-context/D01-baseline/README.md), [D02](../../../02-context/D02-root-restoration/README.md), [D03 including follow-up](../../../02-context/D03-verification/README.md), [D04](../../../02-context/D04-directory-confidentiality/README.md), [D05](../../../02-context/D05-https-assurance/README.md), the [living queue](../../../02-context/D00-initial-discovery/plan.md), and [Context index](../../../02-context/index.md).
- [HD001-HD005](../../../human-decisions.md), [AD001-AD003](../../../agentic-decisions.md), [RT001-RT003](../../../risk-tripwires.md), and the Snapshot's [Task Ledger LE001-LE024 and submitted Pointer](../../../task-ledger.md#le024--prepare-fresh-c01-discovery-readiness-submission).
- Actual [initial original](D00-initial-r01.md) and [findings original](D05-results-r01.md), as legitimate historical evidence, not inherited conclusions. No predecessor workspace notes were used.

Local Git identifies the complete ordinary submission and the supplied governing tree. The installation matches the starting commit; the submitted drafts, reports, decisions, risks and earlier originals remain unchanged. Later LE025/invocation and Pointer updates are not frozen submitted prefixes. Reviewer workspace writes are separate from the reviewed inputs. LE023 and the explicit assignment establish the replacement boundary; this review does not manufacture retained continuity.

## Five Readiness Criteria

| Criterion | Independent assessment |
| --- | --- |
| 1. Brief clear for informed approval | The Problem, Intended Outcome and matching O01-O03 obligations faithfully cover G01, directory snapshot confidentiality and provider transport security. Root-only integration, persistent registration/replacement, existing authority/recovery ownership, confidentiality/transport limits and exclusions are explicit. The Human can assess the bounded outcome without treating a marker as recovery. |
| 2. Justified strategy, choices, evidence and verification | Exact baseline alternatives and retention are reasoned; assembly reuses existing owners with explicit source/failure limits. Each Objective specifies Expected Evidence and Verification. RT001-RT003 have observable triggers and bounded proposed responses. Full affected assurance and actual native verification remain distinct. |
| 3. No blocking unknowns | HD005/D03's required planning-source dependency is independently verified within authorized private storage. The baseline/assembly proposals are specified and justified, not unresolved incompatible alternatives. Native setup, cap, trust and permissions are bounded Batch Planning and execution prerequisites with failure dispositions, not falsely completed Discovery results. |
| 4. Mandatory Assignments resolved and reflected | All D00-D05 have supported planning completion, report/navigation and current queue dispositions. D03 preserves its initial blocker and records the later resolution; the index, drafts, AD003 and RT002 reflect it. Historical as-of D04/D05 blocker statements do not override current records or conceal missing work. |
| 5. Explicit current-version Reviewer readiness | This fresh lineage explicitly confirms readiness for the exact Snapshot above. The governing writer and Reviewer Ledger preserve the immutable original and its handoff; no Executor acceptance or future lifecycle event is fabricated. |

## Primary Checks and Engineering Assessment

### Baseline and Root Recovery

Independently verified canonical Skill tree `95327e9159ae138e1fb5a9d3fc5a4328c4bdcaa3` and EvalKit tree `0a693a4994887638a474f4e69b714ff5bc33ff1f` at the starting/submitted state. The canonical Skill delta from the governing source alternative is 52 files; EvalKit is unchanged. AD001 identifies the retained APIs as unchanged substrate, not added obligations or inherited accepted results. Avoiding an unrelated rollback and comparing restoration on/off on the same selected Skill is coherent. Candidate validity still requires fresh full applicable assurance and explicit Human Plan acceptance.

Read the experiment's [activation (historical source)](../../../../../../../plugins/general/agentic-execution/evals/experiments/codex-compaction-hook/README.md#historical-sources), [lookup (historical source)](../../../../../../../plugins/general/agentic-execution/evals/experiments/codex-compaction-hook/README.md#historical-sources), [hook (historical source)](../../../../../../../plugins/general/agentic-execution/evals/experiments/codex-compaction-hook/README.md#historical-sources), [live (historical source)](../../../../../../../plugins/general/agentic-execution/evals/experiments/codex-compaction-hook/README.md#historical-sources), [manual (historical source)](../../../../../../../plugins/general/agentic-execution/evals/experiments/codex-compaction-hook/README.md#historical-sources) source and supplied report. The experiment's hashed registration, omitted-ID fallback, refusal of replacement and marker differ from the requested production contract. D02 explicitly specifies both equal actual Root IDs without fallback, the four-field session-ID registration, replacement, exact payload lookup, persistent storage and silent missing-registration behavior. The live harness calls `thread/compact/start`; it is not automatic or TUI proof. Existing raw experiment evidence was not opened or rerun.

Inspected [Context](../../../../../../../plugins/general/agentic-execution/skills/agentic-execution/scripts/common/context.py), [record/projection](../../../../../../../plugins/general/agentic-execution/skills/agentic-execution/scripts/common/records.py), and [Current Batch region](../../../../../../../plugins/general/agentic-execution/skills/agentic-execution/scripts/common/task_records.py) implementations against governing Recovery and the proposed assembly. Complete working documents remain authority-unevaluated and non-atomic. HD projections expose explicit relationships, witnesses and limits; full-history fallback remains necessary for ambiguity. Current Batch reading excludes Next/Historical content and proves no acceptance. Canonical mappings, non-truncating finite output, safe recovery fallback, no private-reference scanning and separate Codex declarations are suitable initial boundaries, not another state/authority engine or automatic installer.

Independently inspected necessary designated retrospective, primary native, actual decision/delivery, historical record and relevant original evidence under HD005, including source and inspected-installation identity checks. Necessary access/storage succeeded. Restricted identities, excerpts, chronology and detailed assessment are retained only in the allocated [private assessment](../../../private-evidence/reviewer-workspaces/C01-discovery-reviewer-02/assessment.md), not reproduced here.

The independently developed planning oracle is adequate: the Root remains Executor and leaves the result gate pending without an actual separately received decision; review acceptance, earlier delegation and native summary cannot substitute. A later actual version-specific response must be filed faithfully. New minimal synthetic fixtures, matched automatic/TUI restoration pairs, complete-delivery checks, actual records/actions and explicit summary-confounding limits address that boundary without transferring restricted source data. Negative/inconclusive results and all attempts are retained; no causal benefit or recovery efficacy is claimed now.

### Directory Snapshot Confidentiality and Provider Transport Security

Read complete [snapshot.py](../../../../../../../plugins/general/agentic-execution/evals/evalkit/snapshot.py), existing snapshot regressions, synthetic builders and preparation ordering. `_capture_directory` at line 161 currently reads contents without recognized-artifact or applicable-ignore validation; `freeze` at line 239 captures before creating fingerprint storage. D04 correctly proposes complete pre-read inventory/validation, whole-source rejection, fixed validated candidates and repeated consistency checks. Read/copy sentinels and absent-store assertions establish the needed ordering rather than merely an error message. Valid path/hash/executable-bit identity and Git/worktree selection remain unchanged.

The directory-only native ignore query must honor nested/info/global rules, negations and actual tracked semantics, with NUL-safe paths and fail-closed errors. The existing `_git` wrapper suppresses global/system configuration; the proposal explicitly avoids silently reusing it for this new requirement or changing other source paths. Recognized names/roots, default-exclusion interactions and stable-source/race/unknown-name limits are specified. No generic secret scanner, compatibility switch or local permission migration is proposed.

Read complete [config.py](../../../../../../../plugins/general/agentic-execution/evals/evalkit/config.py), provider cases in [test_prepare.py](../../../../../../../plugins/general/agentic-execution/evals/tests/test_prepare.py), and applicable documentation/example. Direct and selected imported providers share `_codex_import`'s endpoint check at line 66. D05/O03 correctly require HTTPS only, including HTTP localhost/IP rejection, without silent upgrade or exceptions. The direct/imported matrix preserves hostname, userinfo, query/fragment, types, retries, response API, authentication, default/no-endpoint behavior and non-secret errors. URL validation is not live TLS/reachability proof and does not authorize native/global configuration migration.

### Assurance and Confidentiality

The Plan retains the existing complete Skill/affected-architecture audit after substantive Skill changes, C/H/M correction and full-scope repeat, plus full applicable regression/reference/example/manifest/marketplace/packaging checks. Focused tests or source inspection cannot replace mandatory native semantic evidence. Both manifests identify the unpublished `0.5.0` candidate and both marketplaces point to the canonical plugin; existing integration tests own coherence coverage.

Read-only tracked-file and filesystem checks confirm both repository-local Playwright CLI directories are absent. This is current local absence, not certification of global tools or a later publication tree. Publication verification remains separate and local filesystem permission risk remains accepted.

Actual Task-private write access and exclusion were established. Git checks find no tracked/staged or non-ignored untracked Task-private evidence. Existing runtime and experiment-private exclusion rules also apply, with neither tree tracked/staged. Ordinary submitted records and this original retain only permitted navigation and engineering conclusions; restricted details remain in the assigned private workspace. Ignored evidence is local, not remotely recoverable or publication-authorized. Verification of the exact intended release tree against all applicable publication requirements and separate publication authority remain required before release.

## Findings

No blocking findings or required readiness corrections identified. No artificial finding IDs are introduced. The existing implementation weaknesses are the approved-later Objectives, not missing implementation at this planning gate. Earlier originals remain immutable and Snapshot-specific; their decisions are neither reopened without cause nor adopted as this review's conclusions.

## Reserved Decisions and Limits

- AD001 baseline/retention and AD002/AD003 assembly/oracle proposals still require the existing independent Final Task Definition process and Human Plan acceptance. The original governing installation remains unchanged.
- Separate Human Brief acceptance, Plan acceptance and explicit launch remain ungranted. This review creates no Execution Plan, registration or implementation permission.
- Actual automatic and manual TUI triggers, full native delivery, semantic outcomes, installed identity, replacement/isolation/nested-permission behavior and bounded setup/cap/trust details remain future authorized verification. Failure blocks the affected completion claim; it does not justify static substitution or weakening HTTPS.
- No public release, merge, publication, dependency installation, global configuration change, previous-Task transition or old-trial restart is authorized. Private push was supplied as completed by the assignment/later invocation record; no remote action was performed to reverify it.

No mandatory planning input was inaccessible. Tests were read, not executed; no inference/evaluation, old inspector/verifier, source/configuration mutation, delegation, external action, commit/push or lifecycle advance occurred. No other run, external Controller-native prefix, credential/auth configuration or unrelated session was accessed. This is not a fresh complete candidate/repository audit or a certification of historical metrics. Effective model/effort remain host-unexposed, with no known mismatch; invocation and native completion are Executor-owned facts, not Reviewer self-attestation. Workspace ownership is instruction-only within the inherited sandbox, not separate OS confinement.

Material independent checks are recoverable in the assigned [Review Ledger](../../reviewer-workspaces/C01-discovery-reviewer-02/review-ledger.md), RE001-RE005, and the allocated private assessment. This immutable original alone owns the gate verdict; its verified persistence and concise Ledger handoff precede the native verdict/link.
