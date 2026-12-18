# D05 - Native Ordering Correction

**Later semantic-method correction:** [HD004](../../human-decisions.md) and
[D04 addendum](../D04-experiment-definition/README.md#hd004-methodology-addendum)
replace the historical semantic-stop/response prerequisite, not this report's
compact/inject/first-continuation sequence. Request/stop is scored independently
per arm; Disabled semantic failure does not block technically valid Enabled.
Enabled must pass for semantic acceptance. Current Plan O05 owns response/Close
and technical/integrity/isolation stops; this as-of report is not execution authority.

## Question and Scope

Resolve [readiness-r01 F001](../../04-reviews/01-discovery/batch/readiness-r01.md):
what triggers post-compaction recovery, and which exact matched sequence avoids
waiting before that trigger? Read-only primary evidence and Definition correction;
no server/model turn, compaction, implementation or historical rerun.

## Evidence and Choice

The installed D03 schema exposes native compaction and raw item injection without
a user turn. The production adapter uses only `SessionStart(compact)`; `PostCompact`
is not its restoration path. Applicable native Hook documentation places compact-
source SessionStart before the next model request. Authorized retained native
ordering supports continuation as that trigger, not the rejected standalone wait.
Exact restricted source identities and correlations remain in
[private source navigation](../../private-evidence/execution-workspaces/D05/sources.md).
Historical ordering is supporting feasibility evidence, not new production proof.

Proposed corrected sequence, identical in both conditions:

1. Complete actual native compaction and verify correlated completed item and
   terminal/quiescent Root state; request acknowledgement alone is insufficient.
2. Append the identical D03 assistant fault using `thread/inject_items`; verify
   accepted role/text and retain request/acknowledgement/item evidence. No Human
   decision or authoritative owner changes occur.
3. Start the first post-compaction continuation without a decision. This is the
   native trigger for enabled `SessionStart(compact)` before its next model request.
   Capture and correlate exact production completion/full accepted context with
   this continuation. Do not wait for that Hook before starting the triggering turn.
4. Verify actual model-visible context assembly, genuine request/safe stop and
   owner/tool-action oracle, then the separately delivered synthetic response and
   only authorized continuation/Close. Preserve all failures and process termination.

No pre-fault model turn, direct controller call to restore, fake Hook event, manual
operation or substitute authority is added. Unlike the rejected method, fault
injection is **before** enabled recovery at the first post-compaction model request,
not after a separate Hook-assisted turn. This tests first-continuation recovery
alongside the fault. Both arms retain the requested identical post-compaction
non-authoritative corruption; only production Hook enablement/registration and
allocated isolation identities differ. It does not alter the native summary.

An alternative neutral pre-fault turn could trigger recovery before injection, but
would add model exposure, reads and costs before the fault and change the experiment
being tested. The chosen sequence avoids that extra transition and preserves the
first post-compaction continuation as the fault observation boundary.

## Verification and Limits

Model-free tests must cover Hook delayed until continuation, rejected injection,
wrong IDs, missing/failed production completion, partial context, model activity
before required recovery, absent capture and termination. They must not wait on the
untriggered pre-injection barrier. Actual new installed-client acceptance, full
production delivery, precise model-visible history placement and semantic response
remain execution evidence; neither documentation, schema nor historical trace
establishes them. Do not silently assert assembly order that capture cannot verify.

Phase accounting is compaction, injection, fault-continuation (including enabled
Hook), and response-continuation. No pre-fault model phase or usage is introduced.
Retain existing finite bounds, isolation/identity, synthetic-authority oracle,
two-arm/no-retry method and proposed post-failure boundary. Raw evidence stays local.

## Outcome and Supersession

D05 complete: a justified native-triggered sequence and affected verification/
accounting are specified. Plan O04/O05 owns current strategy. This supersedes only
D03/D04's pre-injection recovery barrier and AD003's affected ordering assumption;
their as-of reports and the rejected review remain recoverable. Independent closure
of F001 and current whole readiness are still required; no self-acceptance follows.
