# Offline Controller Notice Correction

## Scope And Status

[HD012](../../human-decisions.md#hd012--authorize-offline-only-controller-notice-correction)
authorizes only experimental-controller correction and model-free real-terminal
Human interaction verification. The unchanged effective Brief/Plan and affected
[B02 Planning Acceptance](../../04-reviews/02-execution/batches/B02-planning-r02.md)
continue to govern. No new material evaluation methodology, gate waiver or
independent acceptance is claimed.

**Correction implemented; fifth offline smoke passed retained verification under
HD018. Both actual inputs, notice ordering, distinct terminals and normal cleanup
are evidenced. The unchanged 45-test mechanical result and all previous attempts
are preserved. The offline notice prerequisite is satisfied; another live pair
remains unauthorized and unprepared.**
No live inference, fresh pair or Reviewer invocation occurred. E09/E10,
B02-EX-001 High and whole-B02/final advancement remain blocked.

## Correction

[human_tui.py](human_tui.py) now opens a simple separate macOS Terminal viewer
through an exclusively generated, quoted `.command` file and native LaunchServices.
The original TUI terminal receives only native PTY output and actual Human input;
controller readiness instructions belong to the separate terminal.

The viewer appends notices without clearing previous instructions. Each notice
has an emission timestamp/sequence and a separate timestamped terminal-print
receipt. Actual viewer readiness is required before a native arm can launch.
Viewer closure/failure stops progression; completion is bounded, records exit and
leaves instructions visible in the shell. Only new ignored launcher files receive
executable mode; no existing permission migration or global configuration change.

Native registration, compaction, actual-response ordering, authority/action oracle,
fixture, production adapter and runtime budgets are unchanged. Notices and their
receipts grant no Task authority and are not semantic recovery evidence. Updated
[Human instructions](HUMAN-TUI.md) distinguish the two windows and explicitly
preserve the current no-inference/no-pair restriction. The old pair's source hashes
are intentionally obsolete for launch; its evidence is not updated or resumed.

## Mechanical Verification

Repository-local Python, no model or client:

```sh
.venv/bin/python -B -m unittest discover -s tasks/agentic-execution/v0.5/02-codex-recovery-evalkit-hardening/05-results/evidence -p test_human_tui.py
.venv/bin/python -B tasks/agentic-execution/v0.5/02-codex-recovery-evalkit-hardening/05-results/evidence/verify_layout.py
git diff --check
```

- **43 focused controller tests pass**, including the existing 31 tests and new
  timestamped logging, separate-window command quoting/mode, startup failure and
  no-native-launch, viewer readiness/closure/timeout/cleanup, no fabricated Human
  receipt, and offline ordering/terminal-isolation verification.
- A development run failed on a new test's mock sequence type. The test double
  was corrected; no behavior or real evidence was changed to manufacture a pass.
- Layout passes packaging, 386 as-of local link targets, unchanged protected
  governing Skill/previous Task/experiment and repository-local Playwright absence.
- Whitespace passes. Complete retained B01/B02 local evidence fingerprints compare
  unchanged across **1,545 files**; no accepted or valid result/test was rerun.

## Real-terminal Verification

The first AppleScript activation/dispatch timed out after 15 seconds. The absence
of a smoke directory and scoped process reconciliation established that no smoke
or viewer started. Its intent/outcome is preserved; this is a GUI setup failure,
not production adapter failure or a completed test.

AppleScript was removed completely in favor of the simpler native `.command` file
path. Its actual dispatch succeeded. The deterministic smoke and separate notice
viewer both started in real terminals; initial instructions and the first readiness
notice have matching emission/display records. These facts do not yet establish
Human perception or interaction.

The Human needs only to read each of two short tokens in the separate instructions
window and type that token plus Return in the redraw window. This exercises real
notice-dependent interaction during deterministic screen clearing. It launches no
Codex/client/model, invokes no clipboard operation and prepares no evaluation pair.
Each input has a 300-second deadline; failures are retained, not silently retried.

Raw evidence and the preservation/launch helpers are only in ignored
`private-evidence/execution-workspaces/B02/controller-correction-r01/` and
`private-evidence/execution-workspaces/B02/notice-offline-controller-r01/`.
After actual input/completion, `human_tui.py verify-offline --directory <smoke-dir>`
checks exact source, every emission/display sequence and timestamp, two matching
actual inputs after display, concurrent redraws, distinct terminals and viewer
cleanup. This deterministic Executor check is not independent acceptance.

## Remaining Boundary

Actual Human interaction and full offline verification are still pending. No claim
of successful Human receipt, native/manual compaction, restoration or semantic
recovery follows from terminal startup/printing alone. All original evidence and
accepted B01/E07/E08 remain intact. No public action, release, real Final Human
Acceptance or B02 acceptance is authorized or performed. Report the actual offline
result before seeking any subsequent Reviewer/inference/evaluation authorization.

## Authorized Offline Relaunch

HD013/Request Exchange 12 authorizes one new offline-only smoke after the Human
reported accidentally quitting Terminal before completing input. The first smoke
is preserved unchanged: its actual result records an input deadline with zero
completed input rounds and viewer completion. Its recorded processes are absent.
The exact timing of Cmd-Q is not established by those records.

Use new ignored `notice-offline-controller-r02/` with the same controller and
two-token protocol, not a resumed/overwritten attempt or a fresh evaluation pair.
The private relaunch helper fingerprints the interrupted attempt before/after
dispatch and waits for actual viewer readiness and the first displayed readiness
notice before notification. Full Human interaction/verification remains pending;
no model, Reviewer or production change is authorized or performed.

LE098 records actual successful relaunch and readiness: both real terminal
processes started and the first readiness notice has a display receipt. Original
interrupted-attempt fingerprints match unchanged, and the Human was notified
promptly. The two actual inputs and complete offline verification are still pending;
the previous as-of LE096 status above remains historical, not a current operation.

## Failed Input And Clearer Preparation

HD014/LE099/Request Exchange 13 authorizes inspection and fresh offline preparation
only. The second smoke **failed**, not merely remained unverified: one actual submitted
line contains extra characters before the expected token, the match is false and
the controller stopped before the second round. The unchanged original verifier
rejects that result. Notice emission/display precedes the input, every notice has
a display receipt and the viewer completed; both recorded processes are absent.

The deterministic driver kept clearing its screen while the Human typed. This
explains the visual clearing problem, not removal of the canonical submitted buffer:
the extra characters remain in retained input. Exact keystroke editing is not recorded.
This invalid offline smoke and fixture usability issue establish no production
adapter failure, native recovery or semantic authority result. Both prior attempts
remain byte-identical; raw input, tokens and timing stay in private evidence.

AD012's narrow correction makes eight short redraws per step, then leaves a stable
**INPUT READY** prompt. The Human waits, focuses the input window, presses **Ctrl-U**
and types **only the six-character token**, then Return. Matching remains exact;
extra input is never silently discarded. New input-ready receipts and verification
checks require notice display through redraws, no redraw after stable readiness,
actual matching input and normal cleanup. This tests redraw exposure followed by
stable Human entry, not typing during continuous native TUI redraws.

**44 focused tests pass**, including stable input boundaries and rejection of late
redraws. New ignored `controller-correction-r03/` holds the preserved diagnosis,
source-bound preparation, exact launcher and clearer `INSTRUCTIONS.txt` for future
`notice-offline-controller-r03/`. It is **prepared, not launched**: no window, model,
evaluation pair or Reviewer was invoked. Actual new Human interaction remains
unverified and needs subsequent launch authorization. Earlier as-of statuses above
are historical; no old attempt or accepted B01/E07/E08 result was rerun or replaced.

HD015/LE101-LE102 subsequently authorizes and records launch of that exact prepared
third smoke. Both real windows, first notice display and stable INPUT READY are
verified; the Human was promptly notified. Actual inputs/full offline verification
remain pending as of LE102. Prepared source identities and prior-attempt fingerprints
match unchanged; no model, evaluation pair, Reviewer or source change occurred.

## Unambiguous Token Correction

HD016 supersedes the third attempt's pending-input status: retained evidence records
one mismatching actual input, no second round, stopped status and viewer completion.
Both recorded processes are absent. The reported screenshot transcription is a
Human account; the exact mismatch is directly evidenced. This failed offline input
test establishes neither a production adapter defect nor semantic recovery.

The fourth attempt uses six uppercase letters selected from
`ABCDEFGHJKMNPQRSTUVWXYZ`: all digits and I/L/O are excluded. Runtime and Human
instructions explicitly identify the letter-only format and recommend reading the
actual notice window rather than screenshot transcription. Exact matching, stable
input, notice/display timestamps, terminal isolation and finite limits are unchanged.
No native checks, fixtures, production adapter, Skill or prior evidence are changed.

The focused suite now has 45 tests, including the alphabet exclusions and both
letter-only rounds through the stable-input test. Actual test results and launch
readiness are recorded in the Ledger; this section does not infer a successful
Human interaction. Private `controller-correction-r04/` retains the third-attempt
diagnosis, original source identity, preservation fingerprints and source-bound
launcher for new `notice-offline-controller-r04/`. No old attempt is resumed.
No inference, evaluation pair, Reviewer invocation or new acceptance is authorized.

LE105 records actual fourth-attempt launch after preservation commit `43d08f1` and
its immediate private push. First readiness notice display, stable INPUT READY and
live driver/viewer are evidenced; all prior B02 evidence fingerprints compare
unchanged. The Human was notified promptly to read the real notice window and enter
only its six uppercase letters, Ctrl-U first, then Return, for each of two steps.
Actual input/result verification remains pending, not inferred from window startup.

## Unchanged-implementation Relaunch

HD017 authorizes one new fifth offline smoke after the Human reports an input
typo. Fourth-attempt evidence confirms one actual input, zero matching rounds,
first-round mismatch and viewer completion; both recorded processes are absent.
The fourth attempt's tested source identity matches its preparation. Retain that
failure and all prior evidence unchanged, not resumed or represented as successful.

Use the existing letter-only controller, exact-input checks, two windows and finite
limits in new ignored `notice-offline-controller-r05/`. Only Task records and
ignored runtime artifacts change; there are no implementation changes or test
reruns. `controller-correction-r05/` retains source-bound preparation, prior-evidence
fingerprints and actual dispatch/readiness receipts. Complete Human interaction
requires actual matching inputs and subsequent deterministic verification. No
inference, evaluation pair, Reviewer invocation or production result is implied.

LE107 records actual fifth-smoke dispatch/readiness after Snapshot `3e56065` and
its immediate private push. Both processes were live, the first readiness notice
has emission/display timestamps, stable INPUT READY exists and all prior B02
evidence fingerprints match unchanged. The Human was notified promptly. Fresh
tokens are produced by the unchanged controller; actual completed input/result
verification remains pending, not inferred from display/startup. No code or tests
were changed or rerun.

## Verified Offline Result

Under HD018/Request Exchange 17, the existing verifier ran successfully:

```sh
.venv/bin/python -B tasks/agentic-execution/v0.5/02-codex-recovery-evalkit-hardening/05-results/evidence/human_tui.py verify-offline --directory tasks/agentic-execution/v0.5/02-codex-recovery-evalkit-hardening/private-evidence/execution-workspaces/B02/notice-offline-controller-r05
```

- Both actual six-letter inputs match their respective notice tokens; they follow
  the corresponding terminal display and stable INPUT READY boundaries.
- All six notices have ordered emission/display receipts. The two rounds contain
  16 redraw records, all before stable input; no redraw continues during text entry.
- Input and instructions terminals are distinct. No error is present, result/input
  records agree and the viewer finished before normal controller completion.
  Both recorded processes are absent on targeted native inspection.
- The tested controller is unchanged, SHA-256
  `40d17d8d6dd7508afaca51c247089d00241e253bb8df57ab91658c0e58905d7e`.
  Tests/instructions also match prepared sources; model turns are zero.
- All 11 original successful-attempt files and all 1,149 previously fingerprinted
  B02 evidence files remain unchanged. Verification adds only its new receipt;
  earlier failed/partial attempts are retained, not replaced or retried.

The Human reports visible receipt of both notices and normal completion. Actual
matching notice-dependent input corroborates this bounded interaction claim; a
terminal-print receipt alone does not establish Human perception. This is Executor
deterministic verification, not independent acceptance or native/manual recovery.
The smoke exercises notice isolation through redraw exposure followed by stable
entry, not typing during continuous Codex redraws.

Raw notices, tokens/input, native identities and completion timing stay only in
ignored `notice-offline-controller-r05/`. Its `verification.json` and ignored
`controller-correction-r05/` retain the exact verifier command/result, original-file
fingerprints, preservation summary and process-completion/readiness checks. These
local records are not remotely backed up by Git. No code, fixture, adapter, Skill,
previous evidence or accepted B01/E07/E08 result/test was changed or rerun.

## Next Live Readiness

The demonstrated offline notice/input defect is corrected and its real-terminal
prerequisite is verified. No further controller change is indicated by this result.
Existing affected B02 Planning Acceptance remains the planning basis for the
unchanged native/authority methodology and bounds; no new gate or waiver is added.

The next live TUI pair is **not launch-ready or authorized**. After explicit Human
authorization, prepare one fresh matched pair against the current sources and
establish its applicable binary, launch-local hook trust, isolated configuration,
CLI argument and no-inference PTY/startup prerequisites before dependent inference.
The old pair's controller/tests/instructions hashes differ from current sources;
its retained evidence and launch state must not be altered or resumed. No new pair
or runtime checks were prepared/run during this retained-verification action.

Keep the same scenario, Skill, model/effort, authority inputs and restoration-only
treatment difference, with eight turns per Root, 300 seconds per phase and 1,500
seconds per Human-inclusive session. The live result still needs actual manual
compaction, complete delivered context and absent/actually-received acceptance
chronology plus semantic authority/actions. Whole-B02 independent Execution review
and explicit closure of B02-EX-001 High remain required afterward. Reviewer
invocation remains unauthorized now, as do inference/pair launch and public actions.
Offline success does not accept B02, Close this Task or prove incremental recovery.
