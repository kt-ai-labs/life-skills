# B02 Execution Review - r01

**Verdict: Changes required for whole-current B02 Execution at `2fda6997bb5a66e7202d05572b149348b333a7c1`.**

B02 E03-E05 is not Execution Accepted. B02-E001 is High and B02-E002-E004 are Medium, all unresolved. The successful existing regressions and preserved verification recovery do not satisfy the missing implementation guarantees. This is a whole-B02 decision, not patch-only or conditional acceptance. Native proof, complete O02, remaining batches and the Task outcome are outside this gate and are not accepted.

## Assignment And Versions

- **Task:** `03-automated-semantic-fault-injection`; retained Combined Execution Batch Reviewer, `B02/reviewer-01/execution-r01`.
- **Governing Skill:** installed `.agents/skills/agentic-execution`, tracked tree `dfee4345d640ec0247e38d2acbcd51b4377d7012` at `d44a1c30475d112080214dd79984431fdc96cc86`, not the canonical candidate. Applied its complete entrypoint, Review protocol, Reviewer workspaces, Execution/Planning gate, timestamp and relevant record/evidence/recovery contracts.
- **Effective definition:** complete Brief/Plan and governing RT001-RT005 at `4e454437ed99bd245af9d1f52452b549486f2036`; Approved headers are filing only. HD007/HD008 approve those artifacts/risks; HD009 launches; HD010 resumes the earlier LE052 suspension. Applicable live risks remain unchanged, especially RT002/RT004.
- **Submitted histories:** HD001-HD010, AD001-AD015 and LE001-LE073 at the submitted Snapshot. Later LE074 dispatch and LE075 suspension were inspected as actual post-submission lifecycle records, not substituted input versions.
- **Planning basis:** whole B02 Planning Accepted at `464742ac36a434890a9ecc3a8c767ca9061634ba`, [r02 original](B02-planning-r02.md). Both Planning originals remain immutable. B01 remains accepted/preserved at `bc46ef9bfc67888ae5d93530930a07b4f59b0391`; no concrete material reason to reopen it was established.
- **Implementation identities:** submitted EvalKit tree `56d590e9837f7bb898c2b17358d5f0bc9db4ebe9`; unchanged canonical Skill tree `6ade8b365596f135bbf1b933b7ac45b4aa3221f6`; unchanged production adapter tree `b3c7846082cefebed5a1f93d7d7123297cc94200`. Canonical and installed Skill identities are distinct; canonical test results do not establish adoption or equality with the governing installation.
- **Current freeze:** local HEAD and remote-tracking ref had advanced to `8482cf9799b7632286d5730dd6528ba00da23ddb`. The scoped implementation, definition, risk/decision/source-evidence and prior-original diff against the submission is empty. Changes are dispatch/suspension bookkeeping, three Execution Plan status lines and retained reviewer records. No network query was made to certify remote state.
- **Profile:** the assignment/host records explicitly select retained `gpt-6.1-sol`/`max` independent lineage. Host-unexposed effective settings remain unknown; this report does not self-certify them.

## Findings

### B02-E001 | High | Native Event Identity Rejects The Intended Startup

**Location:** [prepare.py](../../../../../../../plugins/general/agentic-execution/evals/evalkit/prepare.py), line 291; [live.py](../../../../../../../plugins/general/agentic-execution/evals/evalkit/live.py), line 302; [test_recovery_adapter.py](../../../../../../../plugins/general/agentic-execution/evals/tests/test_recovery_adapter.py), line 201.

Preparation stores `setup.event = "SessionStart"`, and selection compares it directly to native `HookMetadata.eventName`. The supplied installed D03 `HooksListResponse.json` defines that native enum value as `sessionStart`. `SessionStart` is the project declaration/adapter payload spelling, not the native listing spelling. The new positive fake repeats the incorrect uppercase native value and therefore conceals this mismatch.

**Independent evidence:** `probes01/native_event` uses the installed-schema enum, the prepared exact source/command/matcher and protected inputs. The collector refuses at the first `hooks/list` with `Native production recovery Hook discovery/trust failed`, before `thread/start` or `turn/start`; capture closes cleanly. The submitted-code-compatible uppercase positive control succeeds. This is a deterministic contract mismatch, not an observed real-client run.

**Consequence:** the submitted startup cannot accept the intended declaration under its supplied installed native interface. The model-free E05 integration claim is materially incomplete even though the existing suite passes.

**Correction:** distinguish declaration/payload identity from the exact native listing identity using the supported known mapping or separately recorded native event. Preserve the production declaration and adapter payload spelling. Make positive and refusal fakes conform to the retained native schema; do not guess trust constants, alter protected prepared bytes at startup or add a native attempt.

**Disposition:** unresolved; blocks B02 Execution Acceptance.

### B02-E002 | Medium | Discovery Errors And Listing Identity Are Not Validated

**Location:** [live.py](../../../../../../../plugins/general/agentic-execution/evals/evalkit/live.py), line 291; [test_recovery_adapter.py](../../../../../../../plugins/general/agentic-execution/evals/tests/test_recovery_adapter.py), line 219.

Selection checks `data` and each group's `hooks`, then flattens the hooks. It ignores the native group's required `cwd`, `errors` and `warnings`, and does not validate all required metadata. The installed schema requires those group fields. A top-level JSON-RPC error is tested, but native declaration-discovery errors inside a successful `HooksListEntry` are a different error surface.

**Independent evidence:** separate `discovery_errors`, `missing_group_fields` and `wrong_cwd` probes all proceed through the trust overlay, same-thread listing and initial `turn/start`. The discovery-error case supplies a nonempty native-shaped `errors` array. These cases deliberately retain the submitted fake's uppercase event to isolate this algorithm from B02-E001; they are not represented as valid native startup evidence.

**Consequence:** current selection can trust an incomplete, erroneous or inconsistently scoped discovery result, contrary to E05/AD015's fail-closed requirements. Missing fields in the positive fake also prevent it from testing the actual response contract.

**Correction:** validate the applicable listing/group and required identity/type fields against the supported native contract; bind the selected group to the requested workspace/thread scope, reject native discovery errors and inconsistent/malformed results, and retain exact permitted declaration correspondence. Add per-group-error, missing-field, wrong-scope and schema-compatible positive coverage. Keep this validation bounded in the current owner rather than adding a generic framework.

**Disposition:** unresolved; blocks B02 Execution Acceptance.

### B02-E003 | Medium | Pre-Model Recheck Loses Protected Inventory And Path Guards

**Location:** [live.py](../../../../../../../plugins/general/agentic-execution/evals/evalkit/live.py), line 315; [prepare.py](../../../../../../../plugins/general/agentic-execution/evals/evalkit/prepare.py), lines 36 and 560.

The initial preparation verifier rejects unexpected discovery files, but the startup recheck verifies only known component trees and `_fixture_files`. The latter excludes `.agents` and `.claude`. The recheck also hashes `prompt.txt` and `client-home/config.toml` without preserving ordinary, unlinked-path checks. Once capture/thread markers exist, ordinary `verify_prepared` intentionally treats the trial as executed, so it cannot silently substitute for the missing pre-model checks.

**Independent evidence:** after the trusted listing, separate probes add `.agents/skills/unselected/SKILL.md` and `.claude/skills/unselected/SKILL.md`. Both reach initial `turn/start` and successful `protected_bytes_verified` evidence. Separate same-byte symlink replacements of the protected prompt and client configuration do the same. All mutations and targets are synthetic, isolated and private; selected component bytes remain unchanged.

**Consequence:** the final pre-model check can certify protected inputs while undeclared discoverable instructions or changed path indirection are present. This violates the declared exact preparation/runtime integrity guarantee; it is not a claim of demonstrated OS confinement or actual exploitation.

**Correction:** preserve the exact discoverable-file inventory and ordinary-path checks through the existing startup integrity owner, including protected prompt/configuration and relevant parents. Reuse/factor applicable existing guards without resetting execution markers or accepting an executed trial as fresh. Add startup-time extra-file/link refusal tests and retain cleanup/provenance behavior.

**Disposition:** unresolved; blocks B02 Execution Acceptance.

### B02-E004 | Medium | Permission Verification Relies On A Profile Label Alone

**Location:** [live.py](../../../../../../../plugins/general/agentic-execution/evals/evalkit/live.py), lines 450 and 466; [test_recovery_adapter.py](../../../../../../../plugins/general/agentic-execution/evals/tests/test_recovery_adapter.py), line 225.

The new check verifies model/cwd/approval and `activePermissionProfile.id == "trial"`, but does not bind other available profile/permission metadata to the protected attested configuration. `config/read` is captured without assessment. The native schema describes the profile ID as provenance and separately exposes `extends` and sandbox metadata; an ID alone is not the permission contents.

**Independent evidence:** the `expanded_permissions` fake retains `id = "trial"` while returning `extends = ":full-access"` and `sandbox.type = "dangerFullAccess"`, contradictory to the prepared bounded trial. It is accepted through the trusted-state check and initial `turn/start`. The current negative test changes only the ID, so does not cover this case. The event remains explicitly code-compatible to isolate this check from B02-E001.

**Consequence:** E05's unchanged-permission verification can accept supplied native metadata contradicting the attestation. No actual permission breach or installed containment failure was run or established here.

**Correction:** bind supported effective profile/permission metadata, including configured inheritance, to the protected base configuration and refuse explicit expansions/contradictions before model work. Use the current native contract and meaningful positive/negative fakes; preserve the narrow `hooks.state` overlay. Do not treat legacy sandbox metadata or a fake label alone as proof of enforcement. Actual installed enforcement remains the later native dependency.

**Disposition:** unresolved; blocks B02 Execution Acceptance.

## Independent Verification

Read the complete current Execution Plan and remaining overview, B02-evidence.md, verify_b02.py, all six changed Python owners, the new test module, owning documentation/example, effective Brief/Plan, relevant authority/risk/AD records, D02/D03 primary sources/schemas and unchanged production adapter. Applied complete Skill Creator guidance only to the assigned necessity/simplicity/progressive-disclosure assessment.

The submitted `verify_b02.py` writes into the Executor's workspace and was not executed by this Reviewer. The independently authored [execution_checks_r01.py](../../reviewer-workspaces/batch-B02/execution_checks_r01.py), SHA-256 `5f918acded17998cff2887cb950d8504ae69ddd12b96d000ef22021b597f3d6b`, was run from repository root with `.venv/bin/python -B` using:

- `--attempt evidence01 --kind evidence`
- `--attempt probes01 --kind probes`
- `--attempt regression01 --kind regression`

Each attempt exclusively created its own assigned private destination, verified the submitted implementation identity, retained complete file SHA-256/executable-bit inventories, used private TMPDIR and isolated test Git discovery, and preserved source/copy invariance. No source or test assertion was patched. The regression uses copied current EvalKit/adapter and actual checkout only for repository-dependent historical/Skill tests, with existing local Prettier and optional replay disabled.

| Check | Actual Result |
| --- | --- |
| Retained primary evidence/copy inventories | Exit 0; all seven copies match their records; full02/skill02 inventories match submitted sources exactly |
| Independent startup probes | Exit 1; positive control succeeds, native enum is rejected and eight required refusal cases instead reach synthetic `turn/start`; every peer closes with empty shutdown issues |
| Complete current EvalKit suite | Exit 0; 212 tests in 154.184s, OK with two explicitly identified skips |
| Actual-checkout historical immutability check | Exit 0; one test, OK |
| Complete production adapter suite | Exit 0; 12 tests, OK |
| Complete canonical Skill/helper suite | Exit 0; 229 tests, OK with one native-Linux-ACL platform skip |
| Scoped Git whitespace/source/packaging checks | Passed; both manifests remain 0.5.0 development candidate; no installed/canonical Skill or production adapter change |

The EvalKit skips are optional private replay, not enabled or claimed, and the copied historical test's missing checkout, separately covered by the actual-checkout test. The platform skip is not other-OS proof. Passing existing tests establishes those test results, not the missing checks in the findings or native effectiveness.

Exact commands, working directories, outcomes, inventories and synthetic captures remain in assigned private [evidence01](../../../private-evidence/reviewer-workspaces/batch-B02/evidence01/result.json), [probes01](../../../private-evidence/reviewer-workspaces/batch-B02/probes01/result.json) and [regression01](../../../private-evidence/reviewer-workspaces/batch-B02/regression01/result.json). Result SHA-256 identities, respectively:

- `a0dee58af65eb3cce35a4651fd26cb54f39ed005239ab701a76b1179652f74a1`
- `7ad28e72c8e926137eb9151d10ce65a9360bf501a3e847fb4ddf7b322bb3550a`
- `bdce87985763ef7d15b1099538dc0efee5ff21d6ea954f0d632a2994fbfe0cf4`

The retained native HooksListResponse schema identity is `1708783cb6f9bb6929ddc429f713b94bc77ffcc56114bf803f03954ab47f1c17`. These raw/private records are local, ignored, untracked/unstaged and not Git-backed-up or transmitted. The eligible runner and recovery Ledger are ordinary reviewer-owned records.

## Prior Findings And Recovery

| Identity | Current Disposition |
| --- | --- |
| B02-P001 | Resolved at Planning r02 by AD015's protected preparation/eventual native identity sequence; the corrected plan remains actionable. E001-E004 are implementation defects, not retroactive reopening of that Planning decision. |
| B02-P002 | Resolved; the redundant promoted outline remains removed. |
| B02-E001-E004 | Newly established, unresolved; concrete corrections above are required within the applicable authority and review contract. |

Full01's 210-test EvalKit result and historical check are valid only for their recorded older EvalKit bytes. Its adapter route pointed to nonexistent `codex/tests`, failed before any adapter test, and was never a passed suite. The original failed runner/output remains preserved. Adapter01 changes only that route and passes 12 tests on unchanged adapter bytes; full02 independently covers the subsequently corrected complete current code.

Skill01's retained runner SHA-256 matches its recorded `4e271730daa15666de6cb7a7b3a9d7d6b2ffdb6af749f733bef0edd144494a96`. Its one failure/27 errors arise from repository-relative Prettier paths in the copied location; they remain failed results. Its two skips are one repository-only product-coherence exclusion and one Linux ACL exclusion, not two platform skips as LE071 says. Skill02 corrects only the verification route to actual checkout/existing Prettier and passes current unchanged bytes; the independent regression also executes repository-only coherence successfully. This historical skip-label clarification leaves no missing required current check and does not require another gate or an improvement demonstration.

All retained copies match their original hash/mode records. Earlier results are not relabeled as current corrected code; current full02/skill02 and independent regression provide the actual current identities. The preserved runner failures, their bounded recovery and temporal/tracking scope have no unresolved blocking consequence separate from the four implementation findings. Prior Planning original digests remain exactly those recorded in RE005/RE009.

## Whole-B02 Assessment

E03 uses a necessary, bounded optional component interface and the existing capture/store/install mechanism, with adapter-specific identity rather than an adapter-as-Skill wrapper. Same-repository/resolved-commit refusal, honest non-Git provenance, exact sibling installation, modes/tamper/store checks and source denial have current source/test support. No competing lifecycle or authority owner was introduced.

E04 prepares the selected declaration, pinned available interpreter, full root runtime ignore, actual-Root prompt guidance and fresh-home base project trust before fixture commit/fingerprints. Baseline absence and configuration/declaration/store tamper checks pass. The declaration remains a protected fixture; no offline native hash guessing or startup patching is performed. The runtime integrity limitations are explicitly B02-E003.

E05 reuses existing transport/capture/cleanup and a narrow native-key/hash overlay, with no controller-spoofed registration, global Hook, ordinary forced compaction or fault injection. However, its native identity, refusal and permission/integrity verification are incomplete as specified in all four findings. Owning documentation and B02-evidence.md currently overstate those guarantees to that extent; reconcile affected claims when correcting the owning code and tests.

The complete affected preparation/runtime interactions were assessed, including standalone Skill use, selected production sibling imports, source/controller/other-arm denials, protected config/evidence, actual-Root guidance and failure cleanup. Required full applicable regressions were independently run. Complete final Skill/affected-architecture audit and re-audit including later O06/controller remains honestly in the remaining overview; this review neither substitutes for that later complete scope nor accepts it in advance. Native trust, Root registration, child/cross-session absence, actual isolation, compaction/Hook/full delivery and semantic recovery remain unperformed dependencies, not waivers or successful B02 results.

The design is proportionate under TS003/Skill Creator: one optional component, existing deterministic owners, bounded registration guidance and necessary evidence, with no new orchestrator or adoption mechanism. Fix these demonstrated gaps in those owners and repeat affected/full required verification and audit; no generic framework, extra live trial or new review gate is justified. No further material B02 finding was established in the reviewed scope.

## Authority And Handoff

HD001-HD010, AD014/AD015 and RT002/RT004 preserve the approved methodology, exact candidate/sole-pair bounds, confidentiality, immutable history and version-specific authority. Known LE075 is a later agent suspension, not a human pause, cancellation, completed review or resumed launch. Actual Human direction is required before Executor correction/continuation or checkpoint/advancement. This original may be retained as the existing review result; it does not lift that suspension or grant authority.

Writes are limited to the assigned own ordinary/private workspaces and this new original. Reviewed inputs, Task lifecycle records, other workspaces and both prior originals remain read-only. No delegation, installation, global configuration change, real client/server/model/provider invocation, out-of-scope/external action, commit/push, publication, adoption or Observation write occurred. Ownership is instruction-enforced within the inherited sandbox, not claimed OS reviewer confinement. No actual context-exhaustion warning was received. All Reviewer shell checks have ended.

[Own Review Ledger](../../reviewer-workspaces/batch-B02/review-ledger.md), RE010-RE015, preserves the assignment, recovered compatible checks, exact tested identities, evidence, findings and pending-original state; the verified original handoff follows through the governing helper. Preserve this original unchanged. Any legitimate correction round requires a new original and an explicit whole-current B02 Execution decision. **Current decision remains Changes required, with no B02 Execution, native/full O02 or future acceptance.**
