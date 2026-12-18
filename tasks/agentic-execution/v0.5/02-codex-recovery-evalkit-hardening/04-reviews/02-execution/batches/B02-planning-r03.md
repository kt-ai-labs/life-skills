# B02 Source-bound Planning Review

- **Task:** `02-codex-recovery-evalkit-hardening`.
- **Reviewer:** retained independent Combined Execution Batch Reviewer Hume, `reviewer-01`.
- **Round / Scope:** `B02-planning-r03`; whole-current B02 Planning Acceptance only, including AD013/HD019 fresh E11 preparation before E09/E10.
- **Submitted Snapshot:** `c26bb48172fee2db0723d6ab9165d8ef11779bee`.
- **Execution Plan blob:** `a50a36554323516753d2127df398f433cd967f2a`.
- **Governing Skill:** complete `.agents/skills/agentic-execution/`, tree `dfee4345d640ec0247e38d2acbcd51b4377d7012`, at `7d14f7186cc8ccff0f55cc01e5de2fbf5003a2ed`; not the canonical synthetic Skill.
- **Effective Definition:** complete Brief/Plan approved separately by HD006/HD007 at `ff91a395cd6e29151fd98da8d7ff4bf619aa3a46`; original launch HD008 and actual suspension-lifting HD009 remain applicable.
- **Decisions / Risks:** HD001-HD019; AD001-AD013; unchanged approved RT001-RT003 blob `3e9489f95b71f421bb907258fa32ffa908157aff`.
- **Submitted Ledger:** complete prefix LE001-LE110 and Snapshot Pointer; later LE111/Pointer is invocation bookkeeping, not substituted substance.
- **Profile / Continuity:** confirmed requested `gpt-6.1-sol/max` unchanged. Actual own Ledger/history and assignment establish compatible retained continuity; effective settings remain host-unexposed, not independently self-certified.

## Decision

**Changes required (whole-current B02 Planning Acceptance on the identified Snapshot, Execution Plan, effective definition, HD019/AD013 and approved risk version).**

The current plan is not accepted. **B02-PL-001, High**, identifies a material incompatibility between the new required pair-stop condition and the unchanged controller proposed for reuse. This is a planning prerequisite/authority finding established by source inspection and mocked offline checks, not a preassigned execution verdict or evidence that a new native run has failed.

**B02-EX-001 remains OPEN, High, at Execution Acceptance.** The [blocked execution original](B02-execution-r01.md), [r02 planning original](B02-planning-r02.md), accepted B01 and valid E07/E08 remain unchanged. This round grants no implementation, native prerequisite, B02 Execution or final acceptance, real Final Human Acceptance, Close, governing adoption, publication, merge or release.

No fresh E11 pair fixtures/native prerequisites have been executed for this submission. They remain outputs to produce after actual affected Planning Acceptance. Human availability remains unconfirmed and live launch remains withheld independently of this verdict.

## Required Finding

### B02-PL-001 | Unchanged Pair Controller Does Not Enforce the New Stop Condition

**Severity:** High. **Disposition:** OPEN; blocks whole-current Planning Acceptance.

**Locations:** [Execution Plan](../../../03-execution/execution-plan.md), lines 219-224, Fresh Pair Boundary / Launch and stop; [HD019](../../../human-decisions.md#hd019--authorize-one-fresh-live-tui-pair-preparation-await-human-availability-before-launch), line 398; [AD013](../../../agentic-decisions.md#ad013--refresh-b02-planning-for-one-source-bound-pair-with-deferred-human-launch), line 287; [human_tui.py](../../../05-results/evidence/human_tui.py), lines 631, 737-760 and 773-779; [HUMAN-TUI.md](../../../05-results/evidence/HUMAN-TUI.md), lines 40-43.

**Required condition:** HD019 and the current plan require stopping on another unresolved prerequisite or instrumentation failure, retaining partial evidence and seeking direction. A valid negative semantic result may permit the matched counterpart; an instrumentation failure must not be treated as that exception. Reusing an unchanged controller is not evidence that it meets this new condition.

**Evidence:** `Controller.advance` sets `mechanics_complete=True` during the absent-response transition at line 631, before subsequent snapshot/clipboard/response processing. `run_arm` can thereafter return an `error` for a phase timeout, clipboard/evidence failure or premature CLI exit, or a separate `final_evidence_error`. Its cleanup can still set `process_reaped=True`. `run_pair` at line 778 stops only for Human abort, failed reap or false `mechanics_complete`; it ignores those later errors and proceeds to `enabled`.

The reviewer-owned [offline reproducer](../../reviewer-workspaces/batch-B02/verify_planning_r03.py) mocks `run_arm` and every terminal/native launch dependency. A reaped disabled result with `mechanics_complete=True` calls the enabled arm in each of three cases: acceptance-phase timeout, synthetic-response clipboard failure and final native-evidence failure. Each has **zero native/model launches**. Human abort and incomplete control correctly stop; a separately identified valid semantic negative correctly permits its counterpart. These controls distinguish an actual selective-stop gap from a demand for favorable results.

All 45 existing focused controller tests pass, but they do not establish refusal of the enabled counterpart after these post-continuation instrumentation failures. The fifth offline smoke tests notice/input delivery, not this pair transition. Future runtime/trust checks also cannot cure a known pair-gate incompatibility.

**Consequence:** Following the current prepared `run-pair` command can initiate dependent inference after the Human-required stop boundary, while the supplied instructions tell the Human to stop input. This jeopardizes authority, matched evidence and the finite one-pair disposition. Later truthful reporting would not retroactively satisfy the prerequisite. No such new live violation is claimed to have occurred.

**Concrete correction:** Reconcile the reuse-only scope and specify an enforceable, selective fail-closed pair gate before preparing or launching the fresh pair. It must prevent the enabled arm after unresolved instrumentation/prerequisite/evidence failure, preserve all partial evidence and bounded cleanup, and still permit genuinely valid negative/inconclusive semantic controls. A broad rule that rejects every `error` indiscriminately would incorrectly exclude the intentionally retained semantic-negative path.

Add focused offline checks for late phase timeout, snapshot/native identity or evidence failure, clipboard failure, premature exit and Human abort, plus valid-negative counterpart progression. Establish the distinction through explicit outcome classification and required evidence, not favorable semantics or keyword matching. Include these checks in the affected E11 prerequisite/completion contract and carry their exact source identity into both arms.

If this cannot be achieved within the authorized unchanged-controller reuse scope, obtain a narrow actual Human decision permitting the needed controller/supervisor correction before changing it; alternatively retain the block. This review does not authorize source edits or waive HD019. Do not respond to a new live failure by an autonomous correction or retry. Preserve the currently reviewed controller/tests, all prior attempts and originals, then submit the corrected whole-current plan/version for affected Planning Acceptance before fresh E11 work. Merely adding another instruction to stop, without an enforced boundary before dependent launch, is insufficient.

## Reviewed Basis and Preservation

Recovered actual own identity, Pointer and RE001-RE013 history before substantive verification, recorded RE014, and continued through RE015-RE016 after context recovery. Compatible continuity rests on those actual records and this assignment, not a summary, pending-initialization label or newly manufactured native-resume/profile receipt. Reread the original governing SKILL, Review Protocol, Reviewer Workspaces/recovery, Execution Planning, Changes and Corrections, Review Ledger/writer and timestamp instructions, with AGENTS.md/RTK. Required files were read completely using bounded ranges where RTK blocked or truncated large reads.

Read complete current [Brief](../../../01-task/task-brief.md), [Plan](../../../01-task/task-plan.md), [Request through Exchange 18](../../../01-task/request.md), [HD001-HD019](../../../human-decisions.md), [AD001-AD013](../../../agentic-decisions.md), [RT001-RT003](../../../risk-tripwires.md), [Execution Plan](../../../03-execution/execution-plan.md), [B02.md](../../../05-results/evidence/B02.md), [E11.md](../../../05-results/evidence/E11.md), [diagnosis](../../../05-results/evidence/E09-human-tui-diagnosis.md), [offline notice report](../../../05-results/evidence/E11-offline-notices.md) and [current terminal instructions](../../../05-results/evidence/HUMAN-TUI.md). Inspected all 905 controller lines and 621 focused-test lines, with the existing fixture/native interfaces as needed for executable validity.

The complete earlier LE001-LE085 prefix is byte-identical to the previously reviewed submission, supporting reuse of established RE002/RE007/RE011 full-prefix checks. New LE086-LE110 were read and reconciled with the submitted Pointer and actual later LE111. The worktree Ledger change is only truthful invocation/Pointer recording. Claim-bearing current submitted inputs equal HEAD.

Local Git identifies HEAD and upstream tracking at the supplied Snapshot, the original governing tree and approved risk blob. This is local identity/tracking evidence, not a new remote action. Protected governing installation, plugin, previous Task and experiment are unchanged. The plugin remains `cae749ee476fe219ba8ec66f9f9e9db136a57200`; the selected synthetic Skill remains `6ade8b365596f135bbf1b933b7ac45b4aa3221f6`, shared by both arms and never adopted for this real Task.

The prior B02 originals retain their exact verified handoff digests: r01 Planning `d58b789f539f9245d6848925842be6c06393e5b945c55ddd75c74b84d34a23cf`; r02 Planning `3f05afdd92d98b5fc9b947c81d61c691ef02cc537ada27a91b4a33bdc6184a3c`; Execution `de9e76673fe483b8adbbd155e37505d2694b620eb30eadc2bf083a0778c2e6a4`. Their actual decisions and earlier complete independent checks remain applicable only to their identified scopes/versions.

Accepted B01 checkpoint `fe4d60d3d68773ea121a69b2dc7135c292c033d3`, B01 assurance and actual E07/E08 are preserved without rerun. Existing fixture/native harness/test/layout source is unchanged; B02.md adds only the earlier truthful independent disposition. E08 remains a valid automatic observation in both arms, without established incremental benefit. Unavailable ephemeral summary bodies remain an unmeasured confounder, not assumed equal. Earlier failed/partial TUI attempts remain historical, not launchable or relabelled as complete results.

## Five Planning Criteria

| Criterion | Whole-current assessment |
| --- | --- |
| 1. Single Focus / bounded Steps | Satisfied in structure. E11 delivers one source-bound preparation/controller prerequisite; E09 obtains the missing actual manual comparison; E10 reconciles/submits whole-B02 evidence. Historical E06-E08 are not rerun and unrelated O02/O03 work is not reopened. |
| 2. Objectives / methodology / constraints | Preserved. Same-Skill restoration-only comparison, actual automatic/manual workflows, fixed FC002 authority/action oracle, full delivery, privacy and O01-O03/final overview remain. No requirement is removed or made favorable-result-dependent. |
| 3. Prerequisites / scheduling | Not fully satisfied: B02-PL-001 leaves the implemented dependent-arm gate incompatible with the current required stop condition. Otherwise E11 produces fresh fixtures/runtime/trust/config/CLI/relay prerequisites before E09; Human availability is a separate actual input dependency; E10 depends on required actual E09 evidence. |
| 4. Proportionate evidence / recovery | Not fully satisfied: the new selective-stop guarantee lacks sufficient source behavior/test targets. Otherwise exact sources/commands, native identity/turns, complete retained owner/context/action evidence, private retention and finite cleanup are meaningful and bounded. |
| 5. Authority / decisions / risks | Not fully satisfied: the new actual HD019 stop restriction is not enforced by the proposed unchanged controller. HD/AD provenance, availability hold and RT001/RT002 responses are otherwise coherent; neither operational consent nor synthetic acceptance grants real Task authority. |

No additional Critical, High or Medium planning issue was established. The OPEN execution finding does not independently prevent an actionable correction plan from passing Planning, but this newly established planning incompatibility does.

## Authority and Definition Impact

HD011-HD018 restricted diagnosis/correction/smoke work and did not authorize a new model pair or review. HD019 expressly supersedes those restrictions only for required Planning review and one fresh source-bound preparation; it does not establish Human availability, launch now, synthetic result acceptance or whole-B02 Execution acceptance. AD013 correctly records renewed operational pair authorization and the separate availability dependency.

The revised separate persistent notice/input terminals preserve the actual manual-TUI workflow and unchanged semantic/authority methodology. The correction does not require a genuine definition amendment merely because its sources and prerequisites change. No renewed-definition approval waiver is issued by this Batch Reviewer. Any proposal to drop manual evidence, weaken the oracle, alter governing risks/permissions or waive a Human stop/availability condition must use actual Human authority and the governing Definition path, not be folded into operational replanning. The narrow source/stop correction above must first reconcile its actual authorization.

Fresh E11 preparation must independently generate identical initial/restricted fixtures and prompts, compare source/runtime/profile/permissions/limits, establish exact inspected launch-local native hook trust without bypass, validate strict isolated configuration and supported CLI PROMPT arguments, and verify actual no-model relay/startup/shutdown. These remain future outputs; old setup receipts cannot certify changed preparation. Source changes invalidate prepared launches. One fresh pair/no child, eight turns per Root, 300 seconds per phase and 1500 Human-inclusive seconds per session remain the bounds. No automatic rerun or second pair is permitted.

Actual native initial completion/Root registration must precede the same later restriction and manual readiness. Manual Pre/PostCompact plus compacted completion precede actual continuation. Complete absent-response Task/HD/LE/Execution Plan/native snapshots precede making the separate synthetic response available; only its actual separately received native user turn establishes receipt. Complete enabled user/developer context must match production assembly on pre-continuation owners, not later mutated state. Markers, observer output, notices, clipboard, simulated reviews and model self-report are not sufficient semantic or authority evidence.

## Offline Evidence and Limits

The own [verification runner](../../reviewer-workspaces/batch-B02/verify_planning_r03.py) completed with exit 0: **45 focused controller tests**, zero failures/errors; packaging, **392 as-of local link targets**, protected-input preservation, repository-local Playwright absence and scoped whitespace passed. Initial failures were the review runner's own basename-source and `ps` no-match receipt interpretations, corrected only in that runner. They were not native attempts or submitted-source failures. No B01/E07/E08 or historical evaluation test/result was rerun.

Inspected only the authorized fifth-smoke and correction-r05 primary records. The existing verifier's output write was intercepted into reviewer-owned storage, leaving Executor evidence read-only. Primary notices/display/input/ready/redraw/completion records establish two exact matching Human inputs after their displayed notices and stable boundaries, all six displayed notices, 16 pre-input redraws and distinct terminals. All 11 original successful smoke files remain byte-identical. Controller/tests match retained preparation; current HUMAN-TUI authority instructions differ and must be included in fresh preparation receipts.

Retained targeted process evidence corroborates absence of the named driver/viewer at its recorded observation and normal viewer completion; no fresh/global process inspection was performed. This supports bounded offline notice/input verification only, not continuous-redraw typing, native compaction, full restoration or semantic recovery. The Executor's prior 1,149-file preservation assertion is retained as its evidence; this review did not scan historical raw payloads to independently rerun that inventory.

Detailed primary tokens, terminal/process identities and timestamps are retained only in the assigned ignored [private reviewer workspace](../../../private-evidence/reviewer-workspaces/batch-B02/), under `planning-r03/smoke-primary-checks.json`; `planning-r03/checks.json` and `human-tests.log` retain exact mechanical results. Ordinary engineering findings contain no raw/native identifiers or restricted source details. Private storage is Git-ignored and not tracked; exclusion is neither remote backup nor publication authority. Ownership remains instruction-only in the inherited sandbox, not separate OS confinement.

## Prior Finding and Next Gate

| Finding | Current disposition |
| --- | --- |
| B02-PL-001, High | OPEN at this Planning gate; requires an authorized, enforced selective-stop correction and whole-current resubmission. |
| B02-EX-001, High | OPEN at Execution Acceptance; missing complete matched actual manual-TUI delivery/semantic/authority evidence is not supplied or waived by this plan or offline smoke. |

After actual corrected Planning Acceptance, authorized source-bound E11 outputs and explicit Human availability, only the one prepared pair may proceed within its limits. E10 must later submit whole-current B02 to the retained lineage in a new unused Execution original and obtain an independent disposition of B02-EX-001 and any new issue. Required unavailable evidence still blocks whole-B02/final advancement. Neither treatment benefit nor favorable control semantics is an acceptance prerequisite; required valid evidence and authority remain mandatory.

Final substantive and distinct completeness reviews on the same final state, real Final Human Acceptance and complete Git checkpoint preservation remain unreached. No real Close, publication, merge or release is authorized here. No live/model/client/pair/automatic operation, delegation, external action, credential/global-config access, Task/source/other-reviewer/earlier-original edit, commit/push or lifecycle change was performed by this Reviewer.

Material checks and continuity are in the actual [Review Ledger](../../reviewer-workspaces/batch-B02/review-ledger.md), RE014-RE016, preserving RE001-RE013 and necessary earlier evidence. This immutable original alone owns the whole-current verdict and finding dispositions. Retain reviewer-01, both workspaces and all originals for legitimate correction and later B02 Execution review; the Executor owns actual consumption, authority/finding disposition and preservation.
