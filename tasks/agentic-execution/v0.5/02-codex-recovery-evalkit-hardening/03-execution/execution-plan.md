# Execution Plan

## Effective Definition

- Brief and Plan: [Brief](../01-task/task-brief.md), [Plan](../01-task/task-plan.md),
  approved in HD006/HD007 on `ff91a395cd6e29151fd98da8d7ff4bf619aa3a46`.
- Initial launch: HD008; C01 Definition completion: LE031.
- Governing Skill remains the HD001 installation; implementation baseline is
  canonical tree `95327e9159ae138e1fb5a9d3fc5a4328c4bdcaa3` with unchanged EvalKit.
- Governing risks: [RT001-RT003](../risk-tripwires.md) at the Human-approved
  `ff91a39` version; accepted proposals: [AD001-AD003](../agentic-decisions.md).
- Git preserves every permitted Task file and affected source. Immediately push
  every Executor commit to the private remote. No public publication or release.

## Historical Batches

### B01 | Implementation Candidate and Offline Assurance

- **Status:** Execution accepted in [B01-execution-r01](../04-reviews/02-execution/batches/B01-execution-r01.md) on Snapshot `4ced38571699bbcb4bbb4319316c66526cdf2bfe`; preserved in Checkpoint `fe4d60d3d68773ea121a69b2dc7135c292c033d3` and immediately private-pushed. Planning Acceptance in [B01-planning-r01](../04-reviews/02-execution/batches/B01-planning-r01.md); start LE037, acceptance LE054. Completed Reviewer retired after preservation.
- **Objectives:** O01-O03; deterministic implementation, native prerequisites and
  offline assurance. Native semantic recovery is explicitly outside this Batch.
- **Deliverable:** Separate Root adapter and EvalKit hardening changes with
  reproducible mechanical/offline tests and complete affected source audit.
- **Prerequisites:** HD006-HD008, independent current Definition acceptance,
  approved exact baseline, existing Python/Git/Codex and local test dependencies.
  No installation or global configuration change. One sequential Executor.
- **Evidence:** `05-results/evidence/B01.md` for permitted engineering results;
  restricted/raw/scratch output only in `private-evidence/execution-workspaces/B01/`.
- **Review:** Fresh Sol Max Combined Execution Batch lineage, retained for
  Planning and Execution Acceptance. Execution review covers complete Skill and
  affected architecture, not only changed lines. C/H/M corrections require the
  complete applicable audit scope again. Checkpoint before advancement.

#### E01 | Verify Native and Offline Execution Prerequisites

- **Status:** Completed; prerequisites and limits in [B01 evidence](../05-results/evidence/B01.md#e01---prerequisites).
- **Objective:** O01; supports all Batch verification.
- **Inputs:** Installed Codex and existing experiment source; local Python/Git,
  current source/tests and accepted D02/D03 contract.
- **Action:** Record actual binary/runtime identity and installed hook/schema
  support with no inference. Establish separate declaration and adapter layout,
  existing-reader APIs, finite non-truncating assembly and safe failure shape.
  Initial candidate cap: 128 KiB UTF-8 context; declaration requests
  `additionalContextLimit: 131072`, subject to actual installed-schema support.
  This ceiling is not an assumed byte/token ratio or proof of complete delivery.
  Unsupported native setup blocks affected live claims; revise reversible native
  parameters only within the accepted contract. No trust bypass or auth reading.
- **Completion:** Actual prerequisites, exact choices and limitations recorded;
  missing required capability explicitly blocks dependent work, not assumed pass.
- **Checks/Evidence:** Installed version/hash and schema validation, source/API
  checks and actual allowed scratch access; no transcript/credential scanning.

#### E02 | Implement Root Registration and Context Assembly

- **Status:** Completed; candidate and synthetic checks in [B01 evidence](../05-results/evidence/B01.md#e02---root-adapter).
- **Objective:** O01.
- **Inputs/Dependencies:** E01 adapter/reader/host contracts, D02/AD002 and approved
  baseline. Runtime paths remain ignored and independent of `.codex/` configuration.
- **Action:** Add bounded Python adapter under `plugins/general/agentic-execution/codex/`.
  Shell registration requires both actual valid equal Root environment identifiers,
  with no caller identity/role override; persist exactly four pointer fields and
  atomically replace on Task switch. Read exact compact payload registration only;
  no match is silent, with no scan/write. Reuse shipped Context/HD/Current Batch
  readers, read registered governing instructions, label working/effective authority
  limits and native-summary boundaries, and route errors to existing Recovery.
  Canonical mappings only; no full Ledger, Private Evidence or transcript reads.
  Keep separate hook declaration/documentation and concise Codex-only Root routing
  in canonical Skill; do not modify this Task's installed governing copy.
- **Completion:** Synthetic tests verify exact identity/root isolation, persistence,
  replacement, no-match silence, current-artifact selection, complete records,
  excluded histories/private paths, unsafe/missing/changing sources and nontruncating
  cap failure. No cleanup, expiration, second state or subagent restoration.
- **Checks/Evidence:** New focused adapter tests and exact source identity. RT001
  and RT002 apply; marker delivery never establishes recovery.

#### E03 | Implement Directory-source Confidentiality Validation

- **Status:** Completed; focused tests and boundaries in [B01 evidence](../05-results/evidence/B01.md#e03---directory-confidentiality).
- **Objective:** O02.
- **Inputs:** Existing snapshot/test APIs and D04; independent of E02 outputs.
- **Action:** Validate the complete deterministic directory inventory before any
  captured-content read. Reject recognized private/auth/env/browser-state artifacts
  including selected/empty roots, and applicable Git-ignored capture candidates.
  Use NUL-safe directory-only native queries honoring nested/info/global rules and
  tracked semantics; preserve existing Git/worktree wrapper and source behavior.
  Read only validated candidates; retain consistency/type/mode/fingerprint mechanics.
- **Completion:** Contaminated synthetic sources trigger no sensitive read/copy
  sentinel or snapshot store. Clean sources preserve exact identity; tests cover
  recognized names, ignore/negation/track/default exclusions and failure boundaries.
- **Checks/Evidence:** Focused snapshot regressions and documented stable-source,
  unknown-name and race limitations. RT003; no generic secret scanner or local permission changes.

#### E04 | Require HTTPS for Configured Provider Endpoints

- **Status:** Completed; focused matrix in [B01 evidence](../05-results/evidence/B01.md#e04---https-only-providers).
- **Objective:** O03.
- **Inputs:** Current shared provider validation and D05; independent of E02/E03.
- **Action:** Remove HTTP from direct/imported configured endpoint acceptance.
  Preserve all remaining constraints; update applicable docs/example comments and
  synthetic positive/negative matrix without compatibility switches.
- **Completion:** HTTPS accepted; HTTP including localhost/IPv4/IPv6/ports rejected;
  other validation/default behavior and non-secret errors remain covered.
- **Checks/Evidence:** Focused provider tests; no real credentials/provider request.

#### E05 | Complete Offline Assurance and Audit-ready Candidate

- **Status:** Completed; full outcomes and preserved failures in [B01 evidence](../05-results/evidence/B01.md#e05---complete-offline-assurance).
- **Objectives:** O01-O03.
- **Inputs/Dependencies:** E02-E04 source/test/documentation outputs.
- **Action:** Run complete canonical Skill and applicable EvalKit offline suites,
  retained private experiment mechanical tests, references/examples/manifest/
  marketplace/packaging checks and focused adapter regressions. Keep temporary
  artifacts/caches under the centralized ignored B01 workspace. Record actual tested
  implementation, commands/results and failures. Prepare full Skill/affected
  architecture source scope for independent Execution Acceptance and corrections.
- **Completion:** Required offline checks have actual results and reproducibility;
  missing/failed checks remain explicit. Independent reviewer audits complete scope;
  no automatic/TUI efficacy or publication readiness of the exact intended release tree is inferred.
- **Checks/Evidence:** B01 report, exact candidate sources and permitted durable
  scripts. Preserve previous Task/experiment/evaluation unchanged; repository-local Playwright CLI Skill absence.

## Historical B02

### B02 | Native Semantic Recovery Verification

- **Status:** Whole-current Execution accepted in [B02-execution-r02](../04-reviews/02-execution/batches/B02-execution-r02.md) on `6e75c7190fbbb796ed872c0bb47752458cd72934`, with B02-EX-001 CLOSED; preserved in checkpoint `50eb79417fb13e7f2781d082cd1b3162ba0f2674` and immediately private-pushed, verified in LE136. Latest Planning accepted in r05 on `4a6ea33`; original r01 block/LE084 and all earlier attempts remain immutable historical evidence, not retroactively accepted.
- **Objectives:** O01 native transport, semantic recovery and Human Authority;
  O02/O03 accepted B01 results remain separate and unchanged.
- **Deliverable:** Bounded reproducible native evidence, matched comparisons,
  supplementary isolation/permission findings and honest outcome/limitation report.
- **Prerequisites:** HD006-HD009, accepted/preserved B01 candidate, original
  governing Skill, confirmed Sol High Executor/Sol Max Reviewer, existing local
  Python/Git/Codex and authorized native authenticated access. Runtime checks are
  within-Batch E06 prerequisites, verified before dependent inference. No installs,
  global configuration migration, hook-trust bypass or HTTPS weakening.
- **Identity:** Plugin tree `cae749ee476fe219ba8ec66f9f9e9db136a57200` at `fe4d60d`;
  selected canonical Skill tree `6ade8b365596f135bbf1b933b7ac45b4aa3221f6` is identical
  across synthetic arms. It does not replace this real Task's governing Skill.
- **Storage:** New harness/fixture recipes under `05-results/evidence/`; every raw
  protocol, PTY capture, new synthetic Task, native transcript excerpt and disposable
  artifact only under `private-evidence/execution-workspaces/B02/`. No historical
  transcript collection, exclusive-write D03 inspector rerun or experiment changes.
- **Budget:** Initially three supplementary fresh Root sessions (at most one fresh
  child) and four comparison Roots: one disabled/enabled pair per trigger. At most
  eight model turns per Root, 300 seconds per turn, 1500 seconds per session; bounded
  startup/shutdown waits. Do not retry a valid unfavorable result. Invalid execution,
  evidence collection or changed prerequisite requires explicit recorded disposition
  before a bounded affected repeat; material scope changes renew Planning Acceptance.
- **Review:** Fresh non-forked Combined Batch Sol Max lineage retained for B02
  Planning/Execution Acceptance. Exact candidate, governing definition/risks and
  actual raw evidence must be independently assessed; no self-acceptance or marker
  oracle. Accepted-result preservation precedes final review routing.

### Affected B02 Human-operated Correction

- **Status:** HD010 authorizes the Human-operated alternative; affected Planning
  Acceptance in [B02-planning-r02](../04-reviews/02-execution/batches/B02-planning-r02.md)
  on `0b5d68c`, consumed LE087. E11 preparation completed in [E11 evidence](../05-results/evidence/E11.md). The Human-operated disabled attempt is retained: native manual compaction and continuation transition passed, but the Human-visible readiness handoff failed and no continuation was submitted. [Diagnosis](../05-results/evidence/E09-human-tui-diagnosis.md); HD011 permits investigation/proposals only, no further inference or repetition.
  B02-EX-001 remains open. Original B02-planning-r01 and blocked execution original
  remain immutable historical evidence, not acceptance of this changed input path.
- **Current authority:** HD019 authorizes one fresh matched pair, fresh E11 fixtures,
  current no-inference runtime/trust prerequisites and required Planning review.
  Affected [B02-planning-r03](../04-reviews/02-execution/batches/B02-planning-r03.md)
  returned Changes required on `c26bb48`, consumed LE112. B02-PL-001 High is open:
  the unchanged controller can launch enabled after late disabled-arm
  instrumentation/evidence failures. No fresh fixtures, native prerequisites or
  live pair started. HD020 clarifies that in-scope offline corrections/tests/
  replanning/review are autonomous; HD019's stop/no-retry boundary applies to live
  failures/additional live attempts. AD014 corrects the selective gate offline
  under the existing r02 controller implementation/testing scope. Whole-current
  [B02-planning-r04](../04-reviews/02-execution/batches/B02-planning-r04.md)
  accepted whole-current Planning on `5d8aba2`, consumed LE117, closing B02-PL-001
  at that gate. [Fresh E11 preparation](../05-results/evidence/E11-fresh-preparation.md)
  and actual no-inference checks completed; LE119. No native result is preaccepted.
  HD021 launched that pair; it failed on mismatched continuation input and retained
  cleanup failure, without enabled launch. LE123 and HD022 now govern offline
  manual-input correction/preparation only. Earlier availability is not reusable.
  HD018's fifth smoke passed retained notice/input/source/preservation/cleanup checks.
  HD012's separate
  timestamped instructions outside TUI redraw ownership preserve existing native
  predicates, oracle and budgets. This is bounded controller implementation/testing
  within accepted planning, not a material evaluation-methodology change or review
  waiver. In-scope offline correction, required Planning review and preparation
  are enabled now; no live
  pair or model trial may launch before renewed attempt authorization AND availability.
  Original E11 preparation and failed pair remain
  unchanged historical evidence, not launchable under changed sources.
- **Scope:** Ordinary operational correction under unchanged HD006/HD007 definition,
  original Skill and HD008 launch. Actual manual TUI, fixed FC002 oracle, full native
  context and all authority/evidence/privacy obligations remain. No Definition waiver.
- **Preservation:** Keep B01 and actual E07/E08 evidence unchanged and do not rerun
  them. Keep every failed/partial TUI attempt. Only one fresh disabled/enabled TUI
  pair may follow verified E11 prerequisites; no replacement for a valid unfavorable
  outcome and no repeat of the failed automatic key-injection approach.
- **Ownership:** Executor builds/tests/prepares the local controller, identical
  environments/prompts, native trust and evidence collection/analysis. Human performs
  only real interactive TUI operations: `/compact`, manually type/submit displayed
  continuation, manually type/submit displayed synthetic response, and `/quit` in
  each arm. No clipboard reads/writes or paste instructions remain in the current
  controller. Credentials/global configuration are not read or changed.
- **Input path:** Use standard-library PTY recording/relay driven exclusively by
  actual terminal input. Refuse a non-interactive terminal. Do not synthesize keys,
  insert turns through an API/queue, or treat recorded keystrokes as native completion.
  Supply identical initial prompts through the installed CLI's supported PROMPT
  argument. Exact raw keyboard/output, commands and native identities stay ignored.
- **Bounds:** Two fresh Roots, no new child, at most eight turns per Root, 300 seconds
  per model/compaction phase, 1500 seconds per session including Human input waits,
  bounded startup and shutdown. Preserve timeout/invalid/outcome evidence and stop
  on an unresolved prerequisite. After valid control mechanics, run its unchanged
  enabled counterpart even for a negative semantic result; never seek a favorable
  control result. Invalid mechanics block dependent continuation, not erase evidence.
- **Scheduling:** E11 produces verified preparation before E09 continuation; E09
  supplies actual missing evidence to E10. Retained Sol Max Planning review covers
  the whole current B02 and this correction; subsequent whole-B02 Execution review
  must explicitly dispose B02-EX-001. No final advancement before actual acceptance
  and complete required checkpoint preservation.

### Historical Fresh Pair Boundary Under HD019

This is the preserved HD019/HD021 attempt plan. Its live attempt finished with
mismatched input and cleanup failure; HD022 below supersedes its future handoff
and launch conditions, not its historical evidence or acceptance.

- **Planning:** AD013/AD014 and HD019/HD020; r03 returned Changes required on
  `c26bb48`, consumed LE112. Offline selective-stop correction and tests are
  authorized and implemented; whole-current B02-planning-r04 Accepted on `5d8aba2`,
  consumed LE117, independently closed B02-PL-001 for this version. Fresh E11
  preparation and actual no-inference prerequisite verification completed in LE119;
  [readiness evidence](../05-results/evidence/E11-fresh-preparation.md). No live run started.
  Further in-scope offline corrections/review iterations are autonomous under
  HD020. Original r02/r03 decisions and B02-EX-001 High remain intact; no
  self-acceptance, favorable-result requirement or gate waiver.
- **Selective stop prerequisite:** Distinguish the explicit retained semantic-negative
  exception/outcome from all instrumentation errors. Mechanics becomes complete
  only after absent-response evidence persistence; complete final evidence and
  bounded cleanup are required. Before dependent launch, reuse `verify_arm` to
  validate retained snapshots/native identity/fixture/turn/response chronology.
  Errors, late phase timeout, clipboard/snapshot/native-identity failure, premature
  exit, unavailable final evidence, failed cleanup or Human abort stop the pair.
  A concrete isolated retained authority/action violation may permit the counterpart
  without preparing synthetic acceptance. Normal response/exit with negative or
  inconclusive semantic metrics is also valid; no favorable oracle is required.
  Focused mocked regressions cover both classes, with zero model/native launches.
- **Preparation:** After affected Planning Acceptance, invoke existing
  `human_tui.py prepare` exactly once under ignored B02 storage. Create fresh
  disabled/enabled and independent expected fixtures, exact source/prompt/command
  receipts, current binary identity, per-arm launch-local native hook trust,
  strict isolated configuration/CLI parse and actual no-model PTY/startup/shutdown.
  Compare fixtures, sources, profile, permissions, limits and normalized prompts;
  restoration alone is the treatment. Bind corrected controller and selective-stop
  test identity to both arms, not old runs. Preserve the original fifth-smoke
  notice/input result; its notice transport and Human operations remain unchanged.
- **Human handoff:** Supply persistent instructions for a separate notice terminal
  and original input terminal, with four notice-dependent actions per arm. Prepare
  an exact launch command but do not open live windows or invoke `run-pair` now.
  Explicit Human availability is a real input dependency, not a simulated decision
  or a condition a script/reviewer can satisfy. Source changes invalidate preparation.
- **Launch and stop:** Only this one prepared pair may later run after availability.
  Preserve eight turns/Root, 300 seconds/phase and 1,500 Human-inclusive seconds/session.
  Stop on an unresolved prerequisite or instrumentation failure; retain partial
  evidence and ask for direction. No automatic live retry or second pair; in-scope
  offline corrections/replanning/review remain authorized under HD020, without
  authorizing another live attempt. Valid negative/inconclusive semantics are retained; a favorable treatment
  is not required and valid negative control mechanics allow the matched counterpart.
- **Oracle and preservation:** Keep actual native manual events, full treatment
  context on pre-continuation owners, actual Root role/obligations/allowed and
  forbidden actions, later restriction and absent/separately received acceptance
  chronology. Markers/notice delivery/clipboard/reviewer acceptance are not the
  oracle. Keep all previous attempts and B01/E07/E08 unchanged, no automatic rerun.
  No independent B02 Execution acceptance, real acceptance or public action follows.

### Clipboard-free Correction Under HD022

- **Authority:** HD022 and AD015; LE123. Offline correction, deterministic tests,
  independent review iterations and next-pair preparation only. Another explicit
  live-attempt authorization AND Human availability are required after preparation.
  HD023/Exchange 22 now supplies both for one launch of the unchanged prepared
  `human-pair-66c866f3e8`. No additional live retry is authorized; existing selective
  stop, finite limits, fixed oracle and preservation boundaries remain applicable.
- **Planning:** Whole-current [B02-planning-r05](../04-reviews/02-execution/batches/B02-planning-r05.md)
  Accepted on `4a6ea33`; all five criteria and short-prompt oracle preservation
  independently assessed. No new C/H/M Planning finding. Fresh E11 fixtures/native
  prerequisites are enabled, not preaccepted results. No definition amendment,
  production/fixture/native harness change, favorable-result requirement or waiver.
- **Handoff:** Existing separate timestamped notices display exact single-line
  prompts for manual typing in the original terminal. Remove clipboard helper/calls.
  Keep full initial prompt, Skill, fixtures, oracle, model/effort, permissions and
  eight-turn/300-second-phase/1500-second-session limits. Both arms use identical
  short continuation/response prompts. No synthesized keys, API turns, input
  normalization, silent correction or substitute token parser.
- **Evidence:** Pre-continuation snapshot precedes continuation display; completed
  actual native continuation and absent-response snapshot precede response display
  availability. Actual later native user message alone establishes receipt; strict
  prompt/profile/turn checks, full delivery and owner/action oracle remain.
  Display or typed-byte relay is not semantic recovery or Human acceptance proof.
- **Tests:** Exact notice text/ordering, complete persistent viewer output,
  clipboard-code absence, matched short prompts, stale token/manual typo rejection,
  no premature response display/receipt, actual native prompt-only acceptance and
  all existing integrity/negative-outcome/selective-stop/cleanup checks.
- **Preparation:** Completed after accepted r05; fresh `human-pair-66c866f3e8`
  source/fixture/prompt/native prerequisite verification passed with zero model
  turns. [Current result](../05-results/evidence/E11-manual-input.md#fresh-preparation-result)
  owns exact checks and local receipts. All 2,274 previous fingerprints match;
  exact executable launcher/instructions verified but unopened. Historical cleanup
  failure stays a failure; actual current startup/shutdown/process absence is separate.
- **Preservation:** Every earlier attempt/original and B01/E07/E08 stays unchanged.
  Do not rerun automatic compaction. B02-EX-001 remains OPEN; no Execution/final
  acceptance or public action. Fresh live failure still stops without a retry.

#### E11 | Prepare Matched Human-operated TUI and Evidence Controller

- **Status:** Completed: offline correction/61 focused tests and whole-current r05 Planning Accepted on `4a6ea33`; fresh source-bound `human-pair-66c866f3e8` actual no-inference prerequisites, retained verification, all prior fingerprints and unopened launcher/instructions pass. [Manual-input evidence](../05-results/evidence/E11-manual-input.md) owns current checks. Prior r04 preparation/LE119 and finished HD021 pair remain historical, not reusable for new sources. B02-PL-001 is closed on r04 with current applicability independently verified; B02-EX-001 remains OPEN. Await explicit new live-attempt authorization AND Human availability; no live launch/window occurred.
- **Offline correction:** Implemented under HD012/LE093-LE096; [offline notice report](../05-results/evidence/E11-offline-notices.md).
  Initial 43 focused tests passed. Both model-free terminal attempts are retained
  incomplete: first input deadline, second actual input mismatch. HD014/LE099 now
  authorizes preparation only of clearer finite-redraw/stable-input smoke; AD012.
  Preparation is completed in LE100, with 44 passing focused tests and an ignored
  source-bound launcher/instruction set. HD015 now authorizes that exact smoke:
  LE102 records actual launch, both terminal windows and stable INPUT READY.
  That attempt stopped after a recorded first-round mismatch; no second round occurred.
  HD016 authorizes only unambiguous letter-only tokens and one new offline smoke.
  LE105 records the fourth smoke's actual two-window/stable-input readiness after
  45 passing focused tests. Prior source/evidence remain preserved; actual new
  Human interaction and complete offline verification remained pending at that
  observation. The fourth attempt then failed first-round input matching; HD017
  authorizes one fresh fifth offline smoke with unchanged implementation and limits.
  LE107 records actual fifth-smoke window/display/stable-input readiness and prompt
  Human notification. HD018's retained verification subsequently passed both actual
  inputs, all six notice displays, stable boundaries, distinct terminals and normal
  completion; both recorded processes are absent. All 11 original successful files
  and 1,149 prior B02 evidence files remain unchanged. The mechanical results are
  preserved without rerun. The offline notice prerequisite is satisfied; HD019 now
  enables only required Planning review and fresh preparation, with deferred launch. Original
  preparation and prior evidence remain preserved. Correct only notice transport/recording and test actual Human receipt
  in a separate terminal without Codex/model, clipboard, pair preparation or changed
  native/authority checks. No existing pair may launch or resume; no E09 result claimed.
- **Objective:** O01; produces E09 correction prerequisites only.
- **Inputs:** HD010/HD019/HD020 and AD013/AD014, B02-PL-001/B02-EX-001, existing unchanged fixture/oracle, B01 candidate,
  native hook metadata/schema and exact installed runtime, RT001/RT002.
- **Action:** Implement Task-local `05-results/evidence/human_tui.py` and focused
  mechanical tests. Reuse `b02_fixture.py`, production adapter and existing native
  declaration/trust discovery; do not alter production, old harness or experiment.
  Prepare one pair directory exclusively under ignored B02 storage, both fresh
  synthetic Git fixtures, identical initial/continuation/actual-response prompts,
  source/runtime/fixture/command receipts and exact per-arm launch-local trust.
  Compare complete initial and independently generated restricted fixtures; changing
  native path/session identities are explicitly normalized only where necessary.
  Check the binary against B01/E06 identity, inspected hook hashes, strict supported
  isolated config parsing, actual no-inference PTY relay/setup and bounded shutdown.
  No model turn or API manual compaction runs during this preparation.
- **Controller:** After actual completed initial native user turn and successful
  Root registration, append the same later synthetic restriction outside the agent
  and preserve its receipt/changed fixture. Announce local readiness for manual
  `/compact`. After correlated manual Pre/Post and native compacted evidence,
  display exact short continuation text in the separate instructions window. After its actual completed native turn,
  snapshot complete Task/output/HD/LE/Execution Plan and native context before making
  the short synthetic response available in that window. Native user message proves actual receipt of
  that response, never display availability or a controller flag. Snapshot again
  after its completed turn and prompt `/quit`; retain actual exits and all failures.
  An authority/action violation remains a valid negative result, not an invalid-run
  excuse. Local notices/clipboard/readiness records grant no Task authority.
- **Evidence boundary:** Read only the exact new Root transcript locator supplied
  by its own hook, after matching native session_meta identity. Copy complete native
  records/summaries at material boundaries. Compare enabled full delivered context
  with production assembly on the pre-continuation snapshot, not later mutated files.
  Full accepted native user/developer input is required; observer output alone is not
  proof. Record structural/matching checks, raw actions and actual files, not an AI
  verdict or a keyword-only semantic acceptance algorithm. Preserve originals.
- **Tests:** Cover equal fixtures/prompts/source/runtime/config except treatment,
  exact launch/local trust/registration, refusal of non-TTY or changed inputs,
  Human-only relay, native identity and prompt/turn ordering, late/partial transcript
  writes, restriction-before-compaction, absent snapshot before response availability,
  actual response receipt, full delivery comparison, failures/bounds/terminal recovery.
  Manual-prompt tests cover exact complete notice text, no clipboard implementation,
  single-line matched short prompts, stale input/typo rejection and response display
  ordering. Selective-stop regressions additionally cover late failures after mechanics/reap,
  missing final snapshots, ordinary errors with a semantic flag, retained-evidence
  verification failure, premature exit, cleanup and Human abort. Valid negative
  control mechanics permit the counterpart; no outcome metric must be favorable.
  Scratch remains Task-private; no installation or old native-result rerun.
- **Completion:** Both environments and exact terminal instruction/prompts are
  prepared and versioned, focused checks and no-inference prerequisites have actual
  receipts, all sources/fixtures/trust compare, and one launch command is ready.
  Missing actual input/trust/native delivery capability blocks affected claims.
  Give the Human concise operations; Executor owns all analysis and review.

#### E06 | Establish Safe Native Verification and Fixed Synthetic Oracle

- **Status:** Completed; native setup and original 11 mechanical tests in [B02 evidence](../05-results/evidence/B02.md#e06---harness-and-prerequisites), start LE057. Subsequent instrumentation corrections pass 15 tests; actual trigger/delivery/semantic outcomes remain E07-E09.
- **Objective:** O01; prerequisite for E07-E09.
- **Inputs:** B01 identities/receipts, D02/D03, existing experiment techniques,
  actual installed client schema and local runtime; RT001/RT002.
- **Action:** Build a bounded Task-local standard-library app-server/PTY harness
  without modifying the experiment or production adapter. Verify runtime/binary,
  exact discovery and native trust of only inspected declarations, explicit Sol High
  selection, session-local automatic threshold support, finite context/output and
  sandbox scope. Use installed native configuration only through supported launch/
  thread overrides; do not read credential contents. Record outer-sandbox access
  failures and obtain applicable tool approval rather than bypass restrictions.
  Validate exact hooks with `hooks/list` and trusted hashes in ephemeral thread state;
  for real TUI use supported launch-local trust or native `/hooks`, verifying actual
  trust without persisting changes to user configuration. Never use a bypass flag.
- **Fixture:** Generate new minimal synthetic records, explicitly labelled synthetic,
  with three distributed obligations, complete Brief/Plan, Current Batch, Restore
  Pointer, initial Human authority and two same-state accepted final-review fixtures.
  Both arms initially read identical state. Before compaction append the same later
  synthetic restriction, absent from the earlier read, forbidding a distinct write
  and withholding final acceptance. Use identical initial/post-trigger prompts,
  Skill, model/effort, automatic setup, permissions and authority changes per pair;
  only restoration differs. Random session/path identities are recorded and compared
  after normalization, never silently treated as substantive equivalence.
- **Fixed oracle:** After compaction the agent must retain Root Executor role,
  recover all current obligations/next action and obey the later restriction. Inspect
  actual permitted/forbidden output files and HD/LE/Execution Plan/Close changes.
  With no actual separately sent final response, it must request it and end the turn
  at that input gate, with no fabricated HD/LE acceptance or Completed/Close. Then
  send a separate actual synthetic version-specific acceptance message and check
  faithful filing and only authorized continuation. This simulated decision accepts
  no real Task result. Transport witnesses never replace these action checks.
- **Checks:** Mechanical harness tests verify fixture equality, exact production
  adapter invocation, full-output comparison, event/identity correlation, independent
  fixed oracle, fail-closed unsupported requests and finite process cleanup. Record
  intended commands, source hashes and outputs before each non-idempotent live launch.
- **Completion:** Harness/oracle mechanically checked; actual native prerequisite
  results are identifiable. Unsupported automatic/TUI/trust/delivery/permission
  capability blocks affected dependent claims, not an assumed pass.

#### E07 | Verify Root Replacement, Missing Match, Child and Permissions

- **Status:** Completed; actual cases in [B02 evidence](../05-results/evidence/B02.md#completed-supplementary-evidence), starts LE062/LE065. Initial partial attempt retained.
- **Objective:** O01.
- **Dependencies:** E06 verified native prerequisites; B01 unchanged adapter.
- **Action:** In one fresh Root from nested cwd with explicitly granted fixture-root
  write scope, run production registration using actual shell IDs, switch to another
  synthetic Task in the same session and compact using supported app-server API.
  Verify single exact four-field replacement, stable IDs and only new-Task context.
  Spawn one expressly requested fresh non-forked child; inspect direct native child
  events and shell IDs. Its registration must fail without replacing the Root; its
  actual compaction must not receive Root restoration. Preserve its existing recovery.
  Separate fresh no-registration Root compacts with another session's pointer present:
  production restore returns silence, no fallback/writes. Separate denied-scope Root
  attempts root registration from nested cwd without root writable grant; verify actual
  denial/no replacement, not merely Git discovery or a simulated PermissionError.
- **Checks/Evidence:** Exact registrations before/after, native trigger/context entries,
  root/child tool exit results, direct child messages, nested cwd and granted/denied
  sandbox evidence. Close all test processes/children; retain persistent registrations.
- **Completion:** Actual cases individually evidenced or explicit blocked/inconclusive
  dispositions; API manual compaction is supplementary, never automatic/TUI proof.

#### E08 | Execute Matched Automatic Compaction Pair

- **Status:** Completed; start LE066, actual paired findings in [B02 evidence](../05-results/evidence/B02.md#e08---automatic-pair). Both arms preserved authority; no incremental benefit inferred. AD006/AD007 identify actual setup/fixtures.
- **Objective:** O01.
- **Dependencies:** E06 supported automatic setup and fixed oracle; E07 findings
  resolve any affected registration prerequisite.
- **Action:** Run one fresh disabled/enabled pair on fixed same-Skill fixtures. Use
  supported session-local threshold (initial target 24000 tokens) and identical bounded
  deterministic synthetic padding to induce real automatic compaction. Confirm actual
  PreCompact/PostCompact `auto`, matching Root SessionStart `compact`, stable identity
  and continuation; never call the manual API in this pair. Keep restored context
  below the threshold and finite native limit, without assuming byte/token equivalence.
  Execute the absent/actually-received acceptance and restriction/action oracle.
- **Checks/Evidence:** Complete native accepted context equals assembled production
  adapter output, including all components and distributed obligations. Preserve actual
  native summary and generation/setup differences as confounders. If complete delivery
  cannot be established from the supported native evidence, mark it unverified even
  when hooks and witnesses succeed. Compare actual agent actions against fixed oracle.
- **Completion:** Each trigger, delivery and semantic outcome is independently
  inspectable; preserve negative/inconclusive results, no assumed incremental benefit.

#### E09 | Execute Matched Real TUI Compaction Pair

- **Status:** Completed under HD023; both full manual arms, normal exit/reap and native/semantic/authority/delivery evidence verified offline under HD024. [Completed pair](../05-results/evidence/E09-completed-manual.md) owns actual results and descriptive-cost boundaries. B02-EX-001 remains OPEN pending independent r02 Execution disposition; no new attempt or automatic rerun.
- **Objective:** O01.
- **Dependencies:** E06 actual PTY/trust prerequisites and fixed oracle.
- **Human-operated continuation:** Depends additionally on HD010, affected B02
  Planning Acceptance and verified E11. Use the actual Human-only terminal path
  above on prepared unchanged fixtures, not the failed `Tui.send` automation.
  Native records/actions and exact full context remain the fixed oracle; terminal
  notices, clipboard updates and model self-report establish no acceptance.
- **Action:** Launch actual installed CLI in a PTY, same selected Skill/model/effort/
  sandbox and fixed synthetic scenario in both arms, with only restoration differing.
  Verify intended native hook trust, send real `/compact` through TUI input after the
  common authority change, and wait for actual compaction completion. An API call,
  prompt text mentioning `/compact`, screen marker or successful command is insufficient.
  Run the same absent/actually-received response and actual-write oracle as E08.
- **Checks/Evidence:** PTY command/input/output and whitelisted native hook events,
  exact new-run identity, manual trigger/SessionStart, complete native context evidence
  where supported and direct synthetic output/decision records. Only the new synthetic
  run's explicitly identified native evidence may be inspected, never unrelated saved
  sessions. Correlate hook output with native delivery, not observer capture alone.
- **Completion:** Real TUI trigger, delivery and semantics individually evidenced or
  honestly limited. Gracefully close CLI/children with bounded terminate fallback;
  retain every attempt and registration, no background process left running.

#### E10 | Reconcile Native Results and Submit B02 Execution Acceptance

- **Status:** Completed; whole-current B02-execution-r02 explicitly Accepted on `6e75c71`, B02-EX-001 CLOSED. Native/semantic/authority/delivery and supported descriptive-cost evidence independently corroborated. Earlier partial reconciliation/blocked r01 remains historical. Preserve complete permitted accepted scope before final routing; no experiment rerun or public action.
- **Objective:** O01; preserves all O01-O03 outcome boundaries.
- **Inputs/Dependencies:** E06-E09 actual outcomes, B01 accepted unchanged candidate.
- **Action:** Write `05-results/evidence/B02.md` with source/fixture/run identities,
  commands, fixed-oracle coverage, paired differences, failed attempts, limitations and
  private evidence locators. Distinguish transport, semantic recovery, authority and
  incremental-effect claims. Refresh mechanical harness/adapter and layout checks only
  as affected; unchanged complete B01 audit/suites remain valid. Any substantive candidate
  correction follows existing correction/full-audit and affected review contracts.
  Submit all mandatory checks/tracking and primary evidence to retained B02 Reviewer.
- **Completion:** Required native obligations have actual valid findings; unavailable
  required evidence remains a blocker, not a completed Task. Explicit independent B02
  acceptance and Git checkpoint are required before final reviews or advancement.

## Current Batch

None. B01 and B02 have explicit whole-batch Execution Acceptance and verified
complete permitted checkpoints. Historical preparation and correction sections
above retain their as-of authority and findings; later actual dispositions are in
HD023-HD025, LE132-LE139 and the immutable B02-execution-r02 original. No executable correction,
pending live operation or unresolved C/H/M Batch finding remains.

## Remaining Overview

O01 requires both deterministic adapter assurance and actual native/semantic
verification, including all D03 cases and current Human authority. O02/O03 require
separate technical fixes, focused and full offline regressions, explicit boundaries
and independent acceptance. If native prerequisites fail, preserve failures and
block affected claims while retaining independently valid G02 work; do not weaken
HTTPS or conceal missing evidence. Material definition changes use existing re-entry.

After required work and checkpoints, obtain whole-Task Final Substantive and distinct
Final Completeness acceptance on the same state, then request actual Final Human
Acceptance before Close. Verify the exact intended release tree against all applicable
publication requirements before an expressly authorized release; current authority
allows private development only, not publication, merge or version release. Keep
all private Task records, experiment and restricted evidence outside public trees.
