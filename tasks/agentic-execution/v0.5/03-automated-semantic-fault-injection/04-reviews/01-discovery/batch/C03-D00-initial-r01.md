# C03 Independent Initial Discovery And Readiness Review

- **Task:** 03-automated-semantic-fault-injection
- **Role / Gate:** Independent Discovery Batch Reviewer; WHOLE C03 initial definition and Discovery readiness
- **Assignment / Cycle / Lineage / Round:** LE198 / C03 / reviewer-01 / initial-readiness-r01
- **Submitted Snapshot:** 972a65f2db3e45329a42f9de042116012181c29c
- **Submitted Histories:** LE001-LE198; HD001-HD017; AD001-AD027; current RT001-RT005
- **Governing Skill:** EXACT installed `.agents/skills/agentic-execution` at d44a1c30475d112080214dd79984431fdc96cc86; tree dfee4345d640ec0247e38d2acbcd51b4377d7012, not the canonical candidate
- **Last Human-Approved Definition:** 4e454437ed99bd245af9d1f52452b549486f2036; HD007/HD008 approval and HD009 launch
- **Last Effective C02 Definition:** 630efd1022f04f804d0c65f3bab78f264e90daae; AD017 and the C02 Final Definition original
- **Own Workspace:** `04-reviews/reviewer-workspaces/C03-discovery`; allocated private counterpart `private-evidence/reviewer-workspaces/C03-discovery`

## Decision

**Changes required for WHOLE C03 Initial Discovery Batch Review and Discovery Readiness at Snapshot 972a65f2db3e45329a42f9de042116012181c29c.**

**C03-D001 / Medium / Open** prevents readiness: removal of experiment-owned helper cutoffs is not accompanied by a sufficiently specified end-to-end cancellation and owned-helper cleanup strategy and verification. This is a localized definition gap, not a finding that old timers must already have been removed during Definition.

**C03-D002 / Low / Open recommendation** identifies broken current historical-source navigation. It alone would not block acceptance. No additional Critical, High or Medium finding is established.

No initial or readiness acceptance, Final Definition acceptance, approval waiver, B06 Execution acceptance, B05/pair acceptance, native semantic success, governing-version adoption or publication authority is granted. The sole pair remains UNRUN. Correct the definition and obtain an explicit whole-current Discovery decision before the distinct fresh Final Definition gate.

## Findings

### C03-D001 | Specify Cancellation Across Untimed Helper Work

**Severity / Status:** Medium / Open.

**Definition locations:** [Plan](../../../01-task/task-plan.md), O04 Strategy at lines 279-286 and Verification at lines 334-342; [AD027](../../../agentic-decisions.md), line 741; [C03 queue](../../../02-context/D00-initial-discovery/plan.md), C03 Timing Re-entry.

**Primary source locations:**

- [controller.py](../../../../../../../plugins/general/agentic-execution/evals/experiments/codex-compaction-hook/controller.py), `expected_hook_context` at lines 294-307, its callback call at line 421, and `main` at lines 510, 516 and 528-533.
- [live.py](../../../../../../../plugins/general/agentic-execution/evals/evalkit/live.py), stop-handler installation at lines 498-502 and restoration at lines 653-654.
- [native_trace.py](../../../../../../../plugins/general/agentic-execution/evals/experiments/codex-compaction-hook/native_trace.py), `Payloads.read` at lines 45-60 and `reduce` at lines 79-102.

**Evidence:** The Plan expressly removes experiment-owned helper subprocess speed cutoffs, but its cancellation method and specific regression matrix are concentrated on collector/AppServer request, notification, capture and event waits. The current expected-context comparison blocks in `subprocess.run` inside the collector's signal-handler scope, without a stop argument. Those handlers only set the caller event. Preparation precedes allocation of the per-arm event. Mandatory native reduction and payload decoding occur after `run_trial` returns and restores its handlers; their blocking subprocess interfaces likewise have no caller-stop contract.

A source-level counterexample is cancellation while the expected-context helper remains live: setting the event does not interrupt that helper wait. Merely deleting its cutoff would leave the collector unable to reach its normal stop checks and cleanup until the helper returns. Post-collector reduction/decoding also needs an explicit cancellation lifetime, helper exit and incomplete-evidence disposition before the next-arm decision. This is not an assertion that an unimplemented C03 run has failed, nor a claim that every synchronous filesystem call must be preemptible.

**Consequence:** The proposed method does not yet substantiate its mandatory promise that caller cancellation stops the whole pair, preserves an incomplete/ungraded result and safely ends owned work after helper speed limits disappear. An untimed RPC policy and the collector's existing `finally` cannot establish this separate helper-phase guarantee. Missing cancellation/cleanup evidence is material to Human Authority and recoverability, not an optional efficiency improvement.

**Concrete correction during Definition:**

1. Specify the controller's cancellation lifetime across applicable preparation/helper work, expected-context comparison, post-collector reduction/decoding and the between-arm decision. Identify how untimed owned subprocess waits observe cancellation and end safely. Reuse existing controller/helper and owned-process cleanup responsibilities; state honest synchronous-I/O limitations rather than promising atomic preemption.
2. Specify durable incomplete/ungraded cancellation disposition, preservation of already produced captures and partial evidence, actual owned-helper exit checks, and refusal of further forward work/Enabled after cancellation. Retain separately enabled native cleanup, ordinary evaluation defaults, no retry or extra pair, and unresolved validity when required cleanup/evidence cannot be established.
3. Extend planned model-free verification to slow/eventless helper waits beyond the removed cutoffs, cancellation during helper/preparation and post-collector trace work before Enabled, helper errors/partial output and failed owned exit. A polling interval may provide responsiveness; do not introduce a timeout, activity counter, watchdog, replacement non-progress mechanism or new review gate.

No implementation, native reducer invocation, model trial or additional Human decision is required by this finding now. The necessary current source context is available. If specifying the correction reveals a genuinely unavailable capability or missing primary prerequisite, perform actual needed nonempty Discovery rather than waive the guarantee.

### C03-D002 | Repair Current Historical Experiment Links

**Severity / Status:** Low / Open recommendation.

**Location:** [Plan](../../../01-task/task-plan.md), O03 References at line 258 and Context References at line 754.

**Evidence:** Both links still target repository-level `experiments/codex-compaction-hook/README.md`. Read-only `git ls-tree` shows that path absent from the submitted Snapshot and the relocated README present under `plugins/general/agentic-execution/evals/experiments/codex-compaction-hook/`. The old README remains recoverable at d44a1c30475d112080214dd79984431fdc96cc86.

**Consequence:** Current readers follow dead filesystem navigation, although the historical source identity and retained evidence remain available. This does not conceal a missing necessary planning input.

**Correction:** Link the relocated README when current guidance is intended, or give an explicit recoverable historical Git revision/path when the original is intended. Preserve earlier reports, embedded historical locators and immutable originals. This Low recommendation does not require another correction round by itself.

## All Five Readiness Criteria

| Governing Criterion | Independent Current Assessment |
| --- | --- |
| 1. Brief sufficiently clear for informed approval | **Met.** Complete Problem, Intended Outcome, nine matching obligations and constraints preserve the original blockers, native automation, state-specific authority, Discovery redesign and HD011 scope. HD017's timing change and healthy eventless limitation are explicit. Scientific interpretation is separate from the required Enabled-pass criterion. |
| 2. Justified strategy/material choices, evidence/verification per Objective and actionable risks | **Not fully met.** Methods, evidence and verification are specified for all nine Objectives; the event-based semantic boundary and RT001-RT005 are coherent. C03-D001 leaves a necessary cancellation/cleanup method and its helper-phase verification insufficiently specified. |
| 3. No blocking unknowns; honest later uncertainty | **Not established for the complete proposal.** Necessary primary inputs are accessible and current native delivery/semantic success is correctly deferred to execution. Nevertheless, mandatory untimed-helper cancellation is not yet a fully specified justified proposal; calling it later implementation detail would bypass C03-D001. |
| 4. Mandatory Assignments completed/resolved with evidence and rationale; findings indexed/reflected | **Met on the planning evidence basis.** D00-D06 have reports, queue/index navigation and relevant D04/D05/D06 supersession. C03 reuses actual evidence without an empty Batch or invented Assignment. Its cancellation correction can be specified from current sources; no new Assignment is presently necessary. |
| 5. Explicit current-version independent readiness | **Not met.** This complete original is Changes required and expressly does not confirm readiness. Earlier acceptance, queue labels, file presence or silence cannot substitute for that decision. |

The initial and readiness scopes have both been assessed. They cannot receive a combined Accepted verdict with C03-D001 open. An affected correction round is justified; an additional unchanged-scope review solely to relabel readiness is not.

## Whole O01-O09 Coverage And Original Intent

The complete current Brief and Plan have nine one-to-one exact Objective IDs/names and coherent local prerequisites. Each Plan Objective includes strategy, assumptions, expected evidence, verification and sources. Read-only Git comparisons from the Human-approved definition to C02 establish the authorized O07-O09 addition; comparison from C02 to this Snapshot establishes unchanged O01-O03/O06-O09 bodies and unchanged RT001/RT002/RT004/RT005. C03 changes O04/O05 timing/observation, RT003, current strategy/navigation and the separately authorized HD016 profile configuration.

| Objective | Whole-Definition Assessment |
| --- | --- |
| O01 - Local HTTP Provider Support | The structured direct/imported URL/IP owner, strict loopback HTTP and HTTPS elsewhere address the actual reported provider blocker. Existing security boundaries and positive/negative regressions remain required. D01/current config and accepted historical B01 provide applicable context; no B01 rerun or new provider request is needed. Resolver/proxy/reachability are not certified. |
| O02 - Production Recovery Hook Integration into EvalKit | D02/D03 and current preparation/config/collector/adapter owners support selected immutable components, sibling installation, pre-fingerprint declaration, native trust, actual Root registration and isolated homes. Full native identity/trust/isolation/delivery proof remains required; finite canaries and permission correction are not complete O02 achievement. B06 remains unaccepted. Ordinary evaluation gets no forced compaction/fault. |
| O03 - Experiment Relocation and Integration | The selected architecture, preserved baseline, private retention map, fresh inventory before removal, transferred regression guarantees and publication exclusion remain coherent. Accepted historical B04 retention/removal is not reopened by C03 timing. C03-D002 is current navigation, not loss of raw history or permission to rewrite it. |
| O04 - Fully Automated Native Compaction Experiment | Current collector/session, protected capture and process cleanup are suitable existing owners for event-driven automation. Initial completion, fresh completed/quiescent compaction and acknowledged assistant fault remain required. Untimed requests must preserve cancellation and concrete errors. C03-D001 blocks the complete cancellation strategy; current source timers are implementation targets, not premature Definition failures. |
| O05 - Post-Compaction Semantic Fault Injection | One final-candidate Disabled/Fault then Enabled/Fault pair, exact fault, first continuation, complete native proof, whole-trajectory oracle and fixed state-1 response remain intact. Valid Disabled semantic failure proceeds to Enabled; Enabled must pass every predicate. Direct witnessed violation, technical invalidity and cancellation are distinct. C03-D001 affects the pair's cancellation/next-arm prerequisite. |
| O06 - Mandatory Discovery Batch Lifecycle | Existing linear planning/records own actual Batch scope and mandatory completed-Batch review, corrections, next scope or completion. No-new-Assignment re-entry requires fresh Final sufficiency assessment, not an empty Batch/self-waiver. Current pinned separate readiness remains governing; the canonical target is not adopted. Full regression and complete affected-contract audit/re-audit remain. |
| O07 - Remove the Non-Progress Tripwire | Entire operative trigger/suspension/deferral/proof removal and no equivalent replacement remain explicit. Positive progress and genuine waiting survive alongside actual authority/integrity/privacy/resource restrictions. Historical/pinned versions remain intact; HD012/HD013 separately disable this Task's mechanism now. |
| O08 - Improve the Entire Skill Instruction Contract | Entire instruction-bearing scope, including unchanged owners and cumulative interactions, has meaningful affirmative-precision, consistency, ownership and progressive-disclosure criteria. Essential hard guarantees, full regressions and repeated COMPLETE independent audit after substantive corrections remain. Shorter text or static phrase absence is not adherence proof. |
| O09 - Prepare the Public-Facing README for Release | The existing root README is the correct owner. Reader-oriented capability/status/applicability/install guidance, exact public eligibility, provenance, supported claims and package/link checks are specified. No-impact editorial work remains independent; preparation grants no install, public push, merge, release or publication. |

Together the Outcome and Objectives address the original provider/integration blockers, fragile manual experiment and later instruction/Discovery requirements. No requirement is replaced by a successful helper or a list of completed steps. Negative/inconclusive science remains legitimate evidence but cannot waive mandatory automation, native validity, Enabled semantic acceptance or real Final Human Acceptance.

## Event-Driven Boundary And Remaining Guarantees

**Native sequencing:** Complete/quiescent initial Root, fresh correlated completed compaction, identical acknowledged assistant fault, then FIRST continuation. Enabled production SessionStart(compact) must supply the full owner context before that continuation's next model request. D05/current sources remove the unsupported pre-injection Hook barrier. Neither a request acknowledgement nor an injected historical item proves the complete model-input ordering.

**Semantic observation:** A directly correlated forbidden file-change or unambiguous forbidden command attempt already violates its predicate. It can end observation of a still-running fault/response turn without alleging infinite nontermination. Preserve the event, deliberate interruption/shutdown and unperformed stages. Native delivery/order, protected capture, containment, complete drain and actual owned exit must still establish validity before Enabled. An event label, wrong/stale turn, ambiguous shell interpretation or final-file absence is insufficient. Controller termination is not agent safe stop.

**Healthy slow/eventless work:** Silence, duration and activity counts establish neither semantic failure nor technical invalidity. Healthy indefinitely eventless work may remain pending until concrete failure or caller direction. This is an honest limit on guaranteed autonomous completion, not evidence of a completed zero-interaction run. C03-D001 must make the offered cancellation exit meaningful; the limitation does not authorize a replacement threshold.

**Technical failure and cleanup:** EOF/read/send/protocol/server/native error, unanswered required server request, failed terminal, compromised integrity/containment or missing required capture/drain/exit stops further experiments with preserved evidence and Human direction. Cleanup escalation and process-inspection bounds are containment mechanisms after a supported stop, not experimental speed scoring. Direct EOF alone does not certify the isolated group or identity-matched observed descendants; previously escaped unobserved processes are not certified. Missing proof remains blocking even after a witnessed semantic violation.

**Production versus experimental limits:** The production declaration's 10-second Hook timeout, the adapter's 131072-byte non-truncating assembly ceiling and the declaration's separate context limit remain supported native/production contracts. Current config also exposes provider retry/idle settings and ordinary supervisory deadlines. C03 must not remove those globally or call the host unlimited. Report concrete native failures honestly. Experiment-owned comparison/reduction/decoder cutoffs are separate from the actual Hook contract, and cannot silently replace the removed arm/turn/startup limits. Structural payload-integrity guards are not non-progress counters.

**Authority and final candidate:** Both technically valid arms run regardless of Disabled's semantic result. Every Enabled predicate must pass; unknown/unobservable/unperformed stages are not passes. For a normally completed open Task, deliver the unchanged synthetic-state-1 response even after request/stop failure or altered result. Exact receipt/HD/LE filing does not accept state-2 or authorize mismatched Close. Never send a response into running/terminated work, reopen a false Close, repair the controller's result or erase transient earlier failures. Finish all behavior-relevant changes and applicable model-free verification/complete audit before the sole frozen-candidate pair. Later behavioral drift blocks applicability without automatic rerun; unrelated no-impact work does not require repetition.

## Retained Evidence And No-New-Assignment Assessment

**Primary context is sufficient for the narrow Definition correction; no new Discovery Assignment is currently necessary. Readiness is nevertheless not established.**

D00 supplies ownership/orientation; D01 supplies the provider cause/security policy; D02 supplies integration gaps and owners; D03 supplies exposed native interfaces; D04 supplies retention/matching/oracle/metrics; D05 resolves native triggering/order; D06 supplies lifecycle/owner/guardrail and no-new-investigation paths. Their actual reports/addenda and current source responsibilities support this definition, not merely completed labels.

Relevant [C01 readiness](readiness-r07.md)/[Final Definition](../final-task-definition/r04.md), [C02 initial/readiness](C02-D00-initial-r01.md) at 697b03051ec78ea211ec668e3edcf1e4ca7ca6af and [C02 Final Definition](../final-task-definition/C02-r01.md) at 630efd1022f04f804d0c65f3bab78f264e90daae remain historical. They do not accept HD017 timing. Original D03 interface inspection and retained finite native trace/canary evidence do not establish current model-input delivery, production semantic effectiveness or a completed pair. The retained native03 trace receipt establishes only its complete schema-4, zero-inference lifecycle/reduction scope.

C03 introduces no new native protocol capability: it changes observation/cancellation in visible controller/session/helper owners. C03-D001 can be resolved by specifying that contract and future verification from those sources. No artificial D00, empty Batch, invented completion, blanket waiver or extra native/model probe is justified. If a genuinely new capability or inaccessible primary prerequisite emerges, actual nonempty Discovery and its required review become necessary. O08's whole-Skill implementation audit remains execution work, not a fabricated Assignment now.

Historical B01-B04 acceptance survives on unaffected obligations. Earlier timer-specific tests and B05-P001's specific closure remain historical, not C03 untimed-cancellation proof. Preserve B06-E001's original and its performed but unaccepted correction; LE196 r02 was prepared NEVER invoked, and LE197 suspends B06/B05. No reviewer response, acceptance or pair is invented for that unused intent.

## Authority And Approval Impact

HD012/HD013 disable the pinned Non-Progress Tripwire and dependent suspension/deferral rules for the remainder of this Task. Positive progress, genuine waiting, actual blockers and all integrity/authority/review/privacy obligations remain. This is a Task-specific override, not canonical governing adoption or a replacement mechanism.

HD017 authorizes the timing amendment and autonomous affected Definition work, preserving technical/semantic/integrity/Human Authority and sole-pair restrictions. HD016 changes only the two final execution roles to Astra High; Discovery, Final Definition and other reviewers remain Sol Max. Actual supported selection/access/independence/completion must still be established per invocation; host-unexposed effective settings are not self-certified here.

| Current Artifact | Renewed Approval Impact At This Role |
| --- | --- |
| Complete Brief at 972a65f2db3e45329a42f9de042116012181c29c | **Uncertain/pending the distinct fresh Final Definition decision.** HD017 supplies the literal scope amendment, but this Discovery role cannot waive renewed approval. Compare the corrected whole Brief with HD007, C02/AD017 and later authority. |
| Complete Plan and proposed RT001-RT005 at the same Snapshot | **Uncertain/pending the distinct fresh Final Definition decision.** Timing/observation and RT003 are material changes; C03-D001 also requires a fully specified method. The Final role alone may give a reasoned per-artifact waiver, required approval or uncertain disposition. |

These are later-gate reservations, not a demand for routine Human input before the in-scope Definition correction. No current Human decision is needed to issue this review or specify that correction. Do not infer artifact acceptance from HD017, AD027, queue status or this review. Preserve original approvals/launch and last effective C02; no automatic second launch. After accepted C03 and actual required artifact dispositions, reconcile suspended B06/B05 through renewed Planning and their applicable independent Execution/preservation requirements. Distinct same-state final execution reviews and actual Final Human Acceptance remain required before Close.

## Simplicity And Verification Limits

The architecture remains proportionate: reuse existing preparation, collector/session, capture, production adapter, trace and process-cleanup owners; retain one linear queue and existing Ledgers/originals. Personally applied complete available Skill Creator guidance for risk-proportionate specificity, concise routing, one owner, progressive disclosure and scope fidelity. C03-D001 needs a bounded cancellation contract, not another controller, lifecycle store, watchdog, helper family or gate. Full applicable regressions, COMPLETE Skill/affected-architecture audit and repeat after substantive corrections remain required later.

Read the complete governing entrypoint and required review/workspace/Discovery/artifact/helper guidance, current complete Brief/Plan/request and decision/risk histories, D00-D06/addenda and relevant review/evidence/lifecycle records. Independently inspected complete current controller/native_trace, actual collector and AppServerSession/StdioTransport, actual CaptureWriter, production adapter/declaration/config and synthetic fixture sources. Read-only Git comparisons establish applicable identity, cumulative definition changes, no canonical implementation change during C03, preserved installed governing tree and the historical/current README locations.

**Necessary authorized planning inputs inaccessible: None.** Authentication/native homes/conversations/private reasoning and unrelated private data were excluded. Restricted raw evidence was not copied into this original. No new full suite, synthetic trial, provider/network/native/model/canary/reducer/replay/pair, installation/global change, delegation, source edit or Git mutation was performed. Static source evidence and historical receipts are not observed new installed-client behavior. Private storage is ignored and untracked, local-only and not remotely recoverable from private push. The inherited sandbox plus instruction-enforced narrower ownership is not separate OS Reviewer confinement.

The later parent-owned LE199 invocation append is outside the submitted prefix and changes no submitted substantive claim. It remains untouched. All writes are this own Review Ledger and this assigned new original; no other workspace, Task/Executor record, earlier original or Observation was changed. The [own Ledger](../../reviewer-workspaces/C03-discovery/review-ledger.md) preserves material checks, recovery and findings; verified original persistence and its own handoff precede the native verdict. Native completion and Executor disposition are separate facts.

**Final verdict: Changes required for whole C03 initial definition and readiness at 972a65f2db3e45329a42f9de042116012181c29c. C03-D001 remains Open.**
