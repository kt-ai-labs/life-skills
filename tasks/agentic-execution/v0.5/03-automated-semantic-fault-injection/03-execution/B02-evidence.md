# B02 Evidence - Production Recovery Preparation and Runtime

## Scope and Identity

B02/E03-E05 implements the model-free portion of O02 under effective Definition
`4e454437ed99bd245af9d1f52452b549486f2036`, HD007-HD010 and RT002/RT004.
[Planning r02](../04-reviews/02-execution/batches/B02-planning-r02.md) accepts whole
Current B02 at `464742ac36a434890a9ecc3a8c767ca9061634ba`. Execution Acceptance is
pending. B01 remains accepted, not reopened. The next submission Snapshot identifies
all current implementation and permitted Task records; frozen verification copies
and records below identify the actual tested bytes/modes, not merely latest HEAD.

## Implemented Result

The result and verification below describe the historical `2fda699` submission,
not accepted current guarantees. The completed independent
[B02 Execution original](../04-reviews/02-execution/batches/B02-execution-r01.md)
requires changes: B02-E001 High and E002-E004 Medium remain open. Native event
correspondence, listing error/scope checks, final protected inventory/path checks
and effective-permission verification are incomplete despite passing earlier suites.
The effective C02 definition at `630efd1` and AD017 enable renewed B02 planning;
corrections/new verification and whole-current execution acceptance remain pending.
Preserve the historical results and failed routes without relabeling them as
verification of future corrected code. No native/full O02 success is established.

- E03: optional Codex/app-server `recovery_adapter` source selection; existing
  Git/worktree/directory capture with `adapter.py` entrypoint, separate component
  schema/store/provenance, exact sibling `.agents/codex/` install, same-repository/
  resolved-commit check for corresponding Git pairs, honest non-Git identities,
  unchanged Skill fingerprint semantics and source denial.
- E04: exact selected production declaration rendered with available pinned Python
  and final installed paths, complete root runtime ignore and actual-Root prompt
  guidance before fixture commit/fingerprints. Protected interpreter, declaration,
  component, project config and ignore checks reject drift, extras, links, conflicting
  declarations, disabled hooks and preexisting runtime state. No offline native
  key/hash producer is assumed; the r01 planning finding is resolved in r02.
- E05: native startup extension obtains exact cwd Hook metadata, uses only a narrow
  `hooks.state` thread overlay, verifies actual model/cwd/approval/trial profile and
  same-thread trusted metadata, then rechecks protected inputs before model work.
  Existing protocol capture and protected `recovery-trust.json`/run provenance retain
  identity and overlay. Refusals use existing drain/exit/credential cleanup. No
  controller registration, global Hook, forced compaction or ordinary fault injection.

Owning changes: `evalkit/{config,snapshot,prepare,live}.py`,
`evalkit/adapters/{codex_config,codex_appserver}.py`,
`tests/test_recovery_adapter.py`, `INFRASTRUCTURE.md`, `experiment.example.toml`.
Production adapter, canonical Skill/helpers and installed governing Skill were not
changed. Their current source diff is empty; package manifests remain 0.5.0
development candidate. No published identity, installation or adoption changes.

## Reproducible Verification

[verify_b02.py](verify_b02.py) uses the repository-local Python 3.12.11 and standard
library. It exclusively creates each attempt under authorized ignored
`private-evidence/execution-workspaces/B02/`, copies complete current EvalKit, Skill
and adapter, records every file SHA-256/executable bit, exact commands/working
directories/exits and before/after source/copy equality. Test-local Git ceiling and
TMPDIR isolate synthetic fixtures without weakening production isolation. No
credential/private replay config, real client/server/model/provider or install.

| Attempt | Actual Result | Basis |
| --- | --- | --- |
| component01 | 20 tests, OK | E03 component and unchanged snapshot checks; LE059-LE061 |
| preparation01 | 23 tests, OK | E04 protected setup and E03 checks; LE062-LE064 |
| full01 | 210 EvalKit tests, OK, two skips; historical test passed; adapter route failed before tests | Preserve initial runner error and raw evidence; LE065-LE067 |
| adapter01 | 12 adapter tests, OK | Missing suite only, corrected route on unchanged code; LE067-LE069 |
| full02 | 212 current EvalKit tests, OK, two skips; historical test and 12 adapter tests passed | Complete current corrected code; LE069-LE071 |
| skill01 | 229 tests, one failure/27 errors/two skips | Copied path lacked repository-relative Prettier; preserved, not accepted; LE069-LE071 |
| skill02 | 229 current Skill/helper tests, OK, one platform skip | Actual checkout/existing local Prettier, private TMPDIR; LE071-LE072 |

All attempts report source/copy hash/mode invariance. `full02/verification.json`
and `skill02/verification.json` identify current implementation; their complete
inventories match the sources submitted for Execution review. Every raw output,
failed original and copied source remains private/local, not Git-backed-up.
`full01/verify_b02.py` and `skill01/verify_b02.py` retain the failed runner versions.
No full01 result is relabeled as current corrected code.

Commands from repository root:

```sh
.venv/bin/python -B tasks/agentic-execution/v0.5/03-automated-semantic-fault-injection/03-execution/verify_b02.py --attempt full02 --suite full
.venv/bin/python -B tasks/agentic-execution/v0.5/03-automated-semantic-fault-injection/03-execution/verify_b02.py --attempt skill02 --suite skill
```

These are actual completed invocations, not instructions to overwrite/reuse their
destinations. Future justified verification requires a fresh attempt identity.
Full02's copied historical test is unavailable because it is not a checkout; the
same exact test separately passes against actual Git sources. Optional private
replay remains unexecuted, not a waived product assertion. Skill02's platform skip
is not proof of another OS. Installed `codex features list` in a fresh private home
confirmed `hooks` flag support without a server/model invocation; not native trust.

## Audit and Limits

The affected-contract audit traced strict config/source selection, single capture/
freeze/install, fixture commit/fingerprint and exact discoverable-file verification,
source/controller/other-arm denials, native metadata/overlay/startup order,
actual-Root guidance, protected evidence and existing cleanup. It corrected the
component-specific schema and fail-closed malformed metadata before full02.
Fake tests establish normal startup and 13 refusal variants, frozen-store/manifest
tamper, modes/links/extras, baseline absence and denial overriding configured grants.
The complete canonical Skill/helper and production adapter suites remain applicable
and passed; no changed generic lifecycle or second truth owner was introduced.
Owning documentation/example and manifests were inspected; diff whitespace check
passes. TS003 informs reuse, focused instructions and proportional specificity.

Actual installed trust/metadata acceptance, Root registration, child/cross-session
absence, isolation enforcement, compaction, production Hook invocation/full delivery
and semantic recovery remain unperformed. They must be established by the final
relevant candidate's sole authorized experiment, after O06/controller and applicable
model-free verification/full architecture audit. Rendered rules, a fake attestation,
successful tests or Hook metadata do not establish those guarantees. Complete O02,
O03-O06, whole Task and final acceptance are not claimed here. No additional live
attempt, governing adoption, publication or scope expansion occurred.

## Renewed Correction Result

Effective C02 Definition is `630efd1` under AD017 and preserved Human authority;
whole-current renewed Planning is accepted at `3d32057`,
[planning-r03](../04-reviews/02-execution/batches/B02-planning-r03.md), LE089.
The original four Execution findings remain open for independent disposition.
The corrected result does not relabel any earlier attempt as current verification.

- B02-E001: protected setup retains declaration/payload `SessionStart` and records
  native `sessionStart` separately. The selected listing uses the latter.
- B02-E002: the single native group must have the exact requested workspace,
  hooks/errors/warnings arrays and no discovery errors. Selected metadata has
  required types/display order and exact declaration correspondence. The same
  checks apply to the actual thread-scoped request; malformed/extra scope refuses.
- B02-E003: preparation and final startup reuse the selected discoverable-file
  inventory guard. Prompt/configuration ordinary-file checks include parent path
  resolution and link count; extra instructions and same-byte indirection refuse
  before `turn/start`, without resetting execution markers.
- B02-E004: startup compares reported model/approval/profile/inheritance and
  configuration permissions to the protected base; explicit legacy full-access,
  network or writable-root contradictions refuse despite a matching profile ID.
  Only `hooks.state` is overlaid. This is metadata consistency, not enforcement.

The affected-contract assessment covers preparation/fingerprints, exact installed
components and source denials, discovery/overlay/thread scope, final integrity,
permission provenance and cleanup. The unchanged E03 capture/store/install owner
and adapter architecture remain; no generic validation framework or lifecycle
owner was added. Owning infrastructure documentation reconciles these checks and
their native-proof limit. Full complete Skill/architecture audit after the later
O06-O08/controller changes remains required before the sole pair.

Fresh verification on corrected bytes, using unchanged `verify_b02.py`:

| Attempt | Actual Result | Verification Record SHA-256 |
| --- | --- | --- |
| component03 | 27 tests in 70.011s, OK; native session tool-session-038 exited 0 | `36866f1912e2a06413e1b801e8a7f7ee42314a629b743c9c201b498d68d9ebc8` |
| full03 | 212 EvalKit tests in 162.383s, OK with two skips; actual-checkout historical test and 12 adapter tests passed; session tool-session-062 exited 0 | `fdfea14ea494eb563bda5a7af756e320203efe738bc19d6e3f63339cc2e167cb` |
| skill03 | 229 Skill/helper tests in 49.688s, OK with one platform skip; session tool-session-056 exited 0 | `3007d1b2232eab5bde6ea74f3f7bbafbf8b49c39e620f8b148262e676bd4a837` |

Each exclusive attempt is under ignored `private-evidence/execution-workspaces/B02/`
with complete source/copy file hash and executable-bit inventories, actual commands,
working directories and exits in `verification.json`. Every source/copy inventory
remained unchanged. Full03's copied historical test skip is separately covered in
the actual checkout; optional replay is disabled. Skill03's Linux ACL platform
skip is not other-OS proof. These results do not establish native enforcement.

LE090 discloses the missing separate E05 start-time capture: integrated E04/E05
editing had begun before that record; historical exact E05 time is unknown. E04
start and accepted correction scope are already recorded in LE089. Independent
Execution review must assess any material consequence under the governing protocol,
not invent a timestamp or waive a required guarantee. No live pair has run.

## Independent Acceptance

[B02-execution-r02](../04-reviews/02-execution/batches/B02-execution-r02.md)
independently accepts whole-current B02 at `f65cd5e` and closes E001-E004 for this
model-free scope. Actual native completion is established in LE101. The Reviewer
independently passed the full current suites and 33 startup cases, verified current
retained copies/provenance, and reconciled LE090 without inventing its missing time.
Its failed historical-inventory checker and unresolved exact adapter01 intermediate
runner reproduction are retained limitations, not failed current-code verification.
Native/full O02, later objectives, final audit/pair and all final gates remain pending.
