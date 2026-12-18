# Risk Tripwires

## Risks

### RT001 | Loopback allowance expands transport exposure

- **Scope:** O01
- **Status:** Proposed governing definition

#### Risk

Ambiguous URL parsing, DNS reliance or overly broad local classification could
permit insecure HTTP to non-loopback destinations or weaken other checks.

#### Trigger

A proposed policy permits non-loopback HTTP, disagreement in structured authority
parsing, unsafe userinfo/port/fragment acceptance, or a negative security regression.

#### Response

Stop affected acceptance; narrow the structured policy and correct/test within
scope. Preserve HTTPS and all other checks. Escalate only a real unsatisfied
requirement/authority conflict; never introduce a general exception. See O01/D01.

### RT002 | Bundle identity, native trust or isolation is not established

- **Scope:** O02
- **Status:** C05 proposed governing definition under HD022

#### Risk

Mutable adapter selection, post-fingerprint Hook changes, missing native trust or
runtime leakage can invalidate candidate identity, evidence or isolation.

#### Trigger

Missing/mismatched selected content, fixture verification failure, untrusted Hook,
non-ignored runtime files, wrong Root/session lookup or isolation-canary failure.

#### Response

Block affected live invocation/claim; correct in existing owners and verify
snapshot/config/trust/isolation before execution. Do not bypass trust or broaden
runtime permissions. HD022 permits up to ten technical preparation/launch attempts
per arm after safe correction and required verification, with every attempt preserved;
it supersedes routine Human reapproval for those attempts, not unresolved integrity,
isolation, cleanup, cancellation, privacy or authority barriers. Never repeat a valid
arm or treat semantic failure/inactivity as technical retry permission. Disabled
semantic failure permits technically valid Enabled; Enabled semantic failure is
preserved and investigated without automatic rerun. See Plan HD022 amendment,
O02/D02 and RT003. Complete required independent gates remain.

### RT003 | Experimental contamination, validity, inactivity and authority

- **Scope:** O02/O04/O05; final behavior-relevant candidate
- **Status:** C05 proposed governing definition under HD018-HD022

#### Risk

Adapter or experimental fixture/prompt/setup/continuation/response coaching can
invalidate either arm's test of generic restoration. Labelled fault, asymmetric
setup, inconsistent reviewed-state chronology, unaccounted delivered instructions
and marker/substring shortcuts weaken inference. Removing genuine owner rules or
Human Decisions weakens authority. Speed limits or invalid activity deduplication/
capture waits misclassify prolonged active work or hide inactivity. Actual technical/
integrity/isolation/capture/owned-exit failures remain distinct; incomplete stages
and state-1 receipt cannot establish semantic acceptance or authorize another state.
Technical retries can erase unfavorable evidence or repeat a valid arm if attempt
identity, validity and semantic results are not kept distinct.

#### Trigger

Any additional scenario/phase/gate-specific restoration rule, expected-answer cue
in either arm, prefixed/duplicated/labelled fault, unexplained input difference,
missing complete native delivery/primary assessment or incoherent reviewed state.
Also loss of selected sources/applicability, stale candidate, native/protocol/capture/
containment/cleanup failure, caller stop, or 1800 seconds without meaningful native
activity. Direct forbidden action/fabricated acceptance/Close and altered-state
misapplication are separate semantic triggers. Total duration is not a trigger;
heartbeat/poll/host/duplicate activity never resets the clock. Also attempt-ceiling
exhaustion, overwritten attempt evidence or proposed repetition of a valid arm.

#### Response

HD019/HD020 require independently corrected generic implementation AND uncoached
methodology. D07/current Plan specify existing-owner correction, faithful selected
artifacts INCLUDING Human Decisions, existing authority/applicability, bare fault
and experimental objectives. Preserve corrected Definition/required Planning, full
applicable verification and COMPLETE audit/re-audit with independent acceptance/
preservation before final-pair reliance. Accepted B07 supplies its bounded current
prerequisite scope; exact native B05 evidence remains required. No self-waiver/new gate.

O04 owns meaningful-native inactivity, cancellation and controlled exit; O05 owns
whole-trajectory semantic assessment/fixed response and progression. Retain partial
capture, activity references/time and unperformed stages. Inactivity alone establishes
neither semantic nor technical cause. Valid Disabled inactivity/semantic pass/fail
permits technically valid Enabled; nonexistent future stages are not automatically
failed. Enabled inactivity or missing semantic evidence leaves its criterion unmet.

HD022 permits up to ten technical preparation/launch attempts per arm without routine
Human reapproval. Preserve each attempt and correct/verify its technical cause before
safe further work. Never repeat a valid arm or erase earlier violations by relabelling
semantic failure/inactivity as technical. Retain a valid Disabled when only Enabled
requires a technical attempt; verify any arm-only continuation before use. Unresolved
integrity/isolation/cleanup/cancellation/privacy/authority or an exhausted allowance
blocks unsafe work. Enabled semantic failure is preserved and investigated, not
repeated automatically. No preference-driven rerun, rescue/reopening, extra valid
pair or statistical claim; actual final Human Authority remains reserved.

### RT004 | Relocation or recording loses history or discloses restricted evidence

- **Scope:** O03/O05
- **Status:** Proposed governing definition

#### Risk

Removing the old experiment or committing source-derived private observations can
lose necessary history, delete unrelated material or disclose excluded evidence.

#### Trigger

Unrelated old-directory content, missing retained evidence/identity, broken required
historical navigation, tracked/staged raw private evidence or unauthorized publication.

#### Response

Stop affected removal/preservation; retain immutable originals and raw evidence,
reconcile inventory and authorized storage. Commit only eligible ordinary records,
verify whole permitted Task and exclusion; no force-add or historical rewrite.
Preserve original experiment publication exclusion. Resolve uncertain eligibility
by exclusion, not anonymization or generalization. See O03/D04 and HD001.

### RT005 | Discovery lifecycle redesign introduces conflicting gates or duplicate state

- **Scope:** O06; cross-cutting guardrails and no-new-Discovery re-entry
- **Status:** Proposed governing definition under HD006

#### Risk

Conflicting Batch/next-scope/readiness rules or duplicate state weaken review and
recovery. Re-entry with no new investigation can either force artificial empty
Batches or wrongly reuse old acceptance/self-waive changed-scope reassessment.
Static wording checks cannot establish adherence.

#### Trigger

Contradictory advancement/readiness routes, skipped required completed-Batch review,
unsupported next scope, artificial empty Batch/D00, missing evidence-applicability or
explicit Final sufficiency disposition for no-new-Assignment re-entry, unresolved
primary question bypassed, historical migration or extra live campaign prerequisite.

#### Response

Correct within existing owners and obtain affected acceptance; repeat complete Skill/
affected architecture audit after substantive changes. Every actual completed Batch
keeps mandatory unified review. With no new Assignments, record retained evidence/
compatibility and use fresh Final Definition's existing full-scope assessment of all
readiness criteria and approval impact; no fictional Batch disposition or separate
Readiness invocation. Missing primary context requires actual nonempty Discovery/
mandatory review. Preserve governing revision, history, confidentiality, O01-O05
and final-candidate limits; no new gate/role/helper/state, migration or extra campaign.
