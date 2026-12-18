# Behavioral evaluation infrastructure (`evalkit` / `aeval.py`)

Development-only. Not part of the operational Skill, a Task lifecycle or a release gate. Scope: [evaluation infrastructure scope](../../../../docs/agentic-execution/v0.4/evaluation-infrastructure-scope.md) (KR01–KR13). This directory owns reusable tooling, public configuration examples, fictional scenarios and offline tests. Actual execution configuration, raw runs, results, research and development reviews belong outside the public source checkout.

**Status.** Implemented and verified **offline only**: unit and integration tests, an integrated end-to-end test that drives two conditions through the real CLI and collector against a deterministic fake App Server, and a strict read-only replay of preserved evidence. No model session, Codex session or inference was started. Live integration with the real Codex client (KR08), the isolation canary, the Light and Full runs, Baseline/Candidate campaigns and cross-computer portability acceptance (operational part of KR06) are **pending**. Offline success does not establish live client behavior, model behavior, isolation enforcement or portability.

## Layout

```
evals/
  aeval.py                 CLI entrypoint
  evalkit/                 stdlib-only Python 3.12+ package
    snapshot.py            Skill snapshot capture/freeze/verify/install/compare               (KR10, KR11)
    config.py scenarios.py prepare.py   experiment config, scenario registry, preparation, prepared-state checks (KR01, KR06, KR07)
    adapters/codex_*.py    Codex client config, App Server session/transport, CLI command      (KR08, KR09)
    live.py                gated persistent live collector + file control channel               (KR08, KR02)
    supervisor.py          material-event waiting below model reasoning                         (KR02, KR04)
    evidence.py            append-only capture, exact responses, archive, credential residue    (KR02, KR03)
    events.py analysis.py accounting.py artifacts.py cli_trace.py   normalization, correlation, accounting (KR03, KR04)
    verify.py probes.py    independent mechanical outcome / wake-probe assessment               (KR02, KR12)
    decisions.py           provenance-linked decision log (human, delegated, controller, reviewer) (KR02)
    trialreport.py         one route from a trial to complete metrics (all analyses wired)      (KR04, KR13)
    metrics.py             structured metrics, headline, comparison, generated reports          (KR04, KR07, KR13)
    replay.py              strict historical replay against published targets                   (KR05, KR13)
  scenarios/               public fictional scenarios: full-stocktake, light-tool-library, capability-wake-probe
  tests/                   offline suite (synthetic fixtures, fake transports, fake App Server; no real clients or models)
  run.py capture.py grade.py worker.py scenarios.json test_evals.py   preserved legacy focused evaluations (unchanged)
```

**Adapter boundary (KR09), stated precisely.** Model IDs, efforts, executables, paths and accounts come only from configuration. Codex-specific _process and configuration_ code lives in `adapters/codex_*.py`; `prepare.py` and `live.py` import it because Codex is the only implemented route. The analyzers (`events.py`, `analysis.py`, `artifacts.py`) encode the Codex native-session and App Server event schema and Codex tool names; a second harness needs its own schema mapping there. There is no Claude Code adapter and none is claimed.

## KR → implementation matrix

| KR                                      | Where                                                                               | Offline evidence                                                                                                                                                         | Live / operational status          |
| --------------------------------------- | ----------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ---------------------------------- |
| KR01 reproducible preparation           | `prepare.py`, `codex_config.py`, `scenarios.py`                                     | `test_prepare.py`: two conditions, no source modification, preflight failure leaves nothing, stale-state and tamper detection, destination inside a Git worktree refused | —                                  |
| KR02 deterministic routine work         | `live.py`, `supervisor.py`, `evidence.py`, `verify.py`, `probes.py`, `decisions.py` | `test_e2e.py`, `test_adapter.py`, `test_supervisor.py`, `test_evidence.py`, `test_verify.py`                                                                             | Not run against a live client      |
| KR03 complete evidence with provenance  | `evidence.py`, `codex_appserver.py`, `analysis.py`                                  | Every peer message (unparseable lines verbatim) recorded before use; drained shutdown; late events at EOF captured; end marker and run record on every exit path         | Live capture unverified            |
| KR04 metrics and reports                | `trialreport.py`, `metrics.py`, `accounting.py`, `artifacts.py`                     | `test_e2e.py` (run status, outcome, failures by turn status, decisions by source, controller activity, reads, growth); replay                                            | —                                  |
| KR05 historical replay                  | `replay.py`, `cli_trace.py`                                                         | `test_replay_compat.py` (missing measures/contexts/conditions fail); `test_preserved_replay.py` (local evidence)                                                         | —                                  |
| KR06 different computer                 | neutral config; no machine paths in code                                            | full suite uses temporary paths and `sys.executable`                                                                                                                     | **Operational acceptance pending** |
| KR07 independent comparison arms        | `config.py`, `prepare.py`, `metrics.compare_headlines`                              | per-condition snapshot/executor/reviewer overrides; second condition launchable after the first ran (`test_e2e.py`)                                                      | —                                  |
| KR08 live Codex runtime integration     | `codex_appserver.py`, `live.py`                                                     | fake transport, fake client process, fake App Server E2E                                                                                                                 | **Pending**                        |
| KR09 adapter boundary                   | `adapters/` (Codex only)                                                            | see the boundary statement above                                                                                                                                         | —                                  |
| KR10 committed and uncommitted sources  | `snapshot.py`                                                                       | `test_snapshot.py`, `test_prepare.py` (each condition keeps its own provenance)                                                                                          | —                                  |
| KR11 freeze, fingerprint, compare       | `snapshot.py`                                                                       | `test_snapshot.py`                                                                                                                                                       | —                                  |
| KR12 Light Lifecycle Experiment         | `scenarios/light-tool-library`, `verify.py`                                         | expected result == independent derivation; verifier uses the controller-held original                                                                                    | **Not run**                        |
| KR13 comparison with historical results | `trialreport.published_metrics`, `compare`, `replay.py`                             | `compare <published metrics.json>#<Condition> <metrics.json>`; strict replay                                                                                             | —                                  |

## Offline commands

Run from `plugins/general/agentic-execution/evals` (Python 3.12+).

```sh
python3 -B -m unittest discover -s . -p 'test_*.py'     # offline suite, including the fake-App-Server E2E
python3 -B aeval.py scenarios
python3 -B aeval.py verify-outcome --scenario light-tool-library    # expected result == independent derivation
python3 -B aeval.py preflight experiment.local.toml      # add --check-client to resolve the client (no inference)
python3 -B aeval.py prepare experiment.local.toml
python3 -B aeval.py verify-prepared <output_root>/<experiment>
```

Copy [experiment.example.toml](experiment.example.toml) to a private `*.local.toml` and replace every placeholder. `experiment.output_root` is required. By default it must lie **outside any Git worktree**: a trial workspace without its own repository could otherwise get the enclosing checkout as its writable project root. For a separate private data checkout, explicitly set `experiment.allow_output_inside_git_worktree = true`; preflight records a warning. This never permits output inside the tooling repository or a selected Skill source. Ignore raw runs in Git and formatting, and verify the installed-client isolation canary before live use, particularly for the probe/focused scenarios without a fixture Git repository. The opt-in is not an isolation guarantee.

### Use from a separate data project

The CLI can be invoked by absolute or relative script path from any working directory; it imports its own neighboring package. Experiment and replay input paths resolve against their configuration file, not the shell directory. CLI destinations (`--out`, `--store`, trial paths) resolve against the shell directory. No private repository name or layout is required.

From a private project with a neighboring public source checkout:

```sh
EVALS="../life-skills/plugins/general/agentic-execution/evals"
.venv/bin/python -B "$EVALS/aeval.py" preflight experiment.local.toml
.venv/bin/python -B "$EVALS/aeval.py" prepare experiment.local.toml
.venv/bin/python -B "$EVALS/aeval.py" verify-prepared plugins/general/agentic-execution/runs/<experiment>
.venv/bin/python -B "$EVALS/aeval.py" replay replay.local.toml --out plugins/general/agentic-execution/runs/<new-replay>
```

For a config at that project's root, select `snapshot = { type = "git", repo = "../life-skills", ref = "<full-SHA>" }` or `{ type = "worktree", repo = "../life-skills" }`. Set `output_root = "plugins/general/agentic-execution/runs"` and the explicit Git-worktree opt-in. A deeper config needs correspondingly adjusted relative paths. A preserved complete Skill directory uses `{ type = "directory", path = "<frozen-Skill>" }`; its content fingerprint remains the identity, while Git provenance is unknown. Committed and uncommitted sources retain the existing snapshot/fingerprint contracts and never require checkout, stash or source writes. Keep retained historical manifests unchanged; use new replay configs to map relocated evidence and explicitly select preserved source revisions. Retain a self-contained Git bundle or versioned complete snapshots for revisions that may disappear from branch history.

Directory sources fail as a whole before selected file contents are read or snapshot
storage is created when their complete inventory contains recognized confidential
artifacts: `private-evidence/`, `.auth/`, `.env`, `.env.*`, `auth.json`,
`credentials.json`, `cookies.json`, `auth-state.json`, `*.auth-state.json`, or
`storage-state*.json`, `storage_state*.json`, `storageState*.json` (case-insensitive).
Selected/empty recognized roots are also rejected; nominal examples receive no
exception. Default non-Skill exclusions still apply, but recognized contamination
cannot be silently filtered into a purported complete snapshot.

For directories in a Git worktree, native Git must be available. Applicable nested,
info and configured global ignore rules, including negation and tracked-file
semantics, are checked against capture candidates; ignored candidates cause
rejection. Unexpected Git discovery/query failures fail closed. This directory-only
validation does not alter Git/worktree source selection or content identity. Clean
inputs retain the same path/hash/executable-bit fingerprint and freeze/install
semantics. Ignore configuration determines eligibility, not fingerprint identity.

This is a name/ignore-based protection boundary for stable sources, not a secret-value
scanner or confidentiality certificate. Unknown renamed secrets and adversarial
changes after validation remain outside it. Observed inventory/content changes fail
consistency checks, but capture is not a transactional filesystem snapshot. No
permission migration or additional local-account access guarantee is introduced.

`verify-prepared` checks controller-owned preparation evidence (manifest, controller copies, frozen snapshots, rendered client configuration hash) for every condition, and agent-visible pre-launch state only for conditions that have not started (installed Skill and explicitly selected adapter, fixtures, fixture HEAD, prompt, no undeclared files under `.agents/` or `.claude/`, no pre-existing `client-home/`); an executed condition is reported as `executed`, so the next condition stays launchable.

### Optional Production Recovery Adapter

For Codex App Server conditions, `recovery_adapter` selects the separate production
component using the same Git/worktree/directory source forms. Its optional repository
path key is `adapter_path`; the default is `plugins/general/agentic-execution/codex`.
Absence means no installed adapter or active production Hook. Corresponding Git
Skill/adapter selections must identify the same repository and resolved commit.
Explicit non-Git pairs retain separate content/provenance, not asserted same-revision
identity. Capture requires `adapter.py`, uses the existing content/mode machinery
and separate store, and installs exact contents at `.agents/codex/` beside the Skill.
No adapter-as-Skill wrapper, compatibility mode or source writes are introduced.

Preparation requires a fixture Git worktree and Python 3.12+. It renders the selected
production `hooks.example.json` into `.codex/hooks.json` with the exact available
interpreter and final installed paths, fully ignores root `.agentic-execution/`,
and adds bounded actual-Root registration guidance to the prompt. All are protected
before fixture commit/fingerprints. Existing declarations and explicitly disabled
native hooks are refused. Interpreter identity, adapter/Skill contents/modes,
declaration/configuration, full ignore and source-denial checks remain required.
No registration is controller-spoofed, and no global Hook is enabled.

Eventual startup acquires native declaration key/hash through cwd `hooks/list`,
matches exactly the selected project command/source/event/matcher and protected
inputs, then supplies only `hooks.state` to `thread/start`. It requires the actual
declaration/payload event `SessionStart` to correspond to native `sessionStart`.
The single listing group must match the requested workspace, include well-typed
required metadata and contain no discovery errors; the thread-scoped request must
return that same workspace/declaration. It requires the actual
Root's attested model, cwd, approval policy, named permission profile and inheritance,
compares reported configuration permission semantics to the protected base and rejects explicit
legacy sandbox/network/writable-root contradictions. These are consistency checks,
not proof that native permissions are enforced. The comparison accepts the native
`deny` spelling for rendered filesystem `none` and known optional null metadata;
missing denials, extra profiles, unknown settings and non-null permission changes
still refuse startup. It
re-lists the same declaration as trusted for that thread before any model turn.
Protected inputs, exact discoverable-file inventory and ordinary prompt/configuration
paths (including their parents) are checked again; raw native metadata/overlay and configuration
identity are retained in protected `recovery-trust.json` and run provenance. Missing,
ambiguous, changed or untrusted declarations, native errors and input drift refuse
model work and use existing capture/drain/credential cleanup. Fingerprinted prepared
bytes are never patched to trust a Hook. Native metadata is not calculated offline.

The actual Root registers only after its Task Directory exists, with its own native
identifiers; child/cross-session restoration remains outside production support.
Ordinary evaluation neither forces compaction nor injects semantic faults.
`test_recovery_adapter.py` exercises component/preparation and fake startup/refusal
mechanics; these checks do not establish installed native trust, isolation enforcement,
Root registration, context delivery or semantic recovery. Those require separately
authorized native evidence; full external evaluation remains separate.

## Live workflow (each live step needs separate explicit authorization)

### Optional provider and file authentication

Existing configurations retain the native OpenAI provider and catalog without custom selection.
`runtime.codex_home` selects a local installation (default: `CODEX_HOME`, then `~/.codex`).
`runtime.provider = { id = "fictional" }` imports only that provider from its `config.toml`;
an optional `settings` table supplies the definition directly. Supported fields: `name`, `base_url`,
`wire_api` (`responses` only), `requires_openai_auth`, `supports_websockets`, `request_max_retries`,
`stream_max_retries`, `stream_idle_timeout_ms`. Environment keys, headers, credential-bearing URLs,
helpers and other authentication settings are rejected without fallback. Unrelated config is not inherited;
the isolated client keeps strict loading and a minimal environment.

Direct settings and selected imports share one endpoint policy: HTTPS is required
except for HTTP to case-normalized exact `localhost`, strict IPv4 literals in
`127.0.0.0/8`, or bracketed IPv6 `::1` (including equivalent full IPv6 notation).
HTTP to other hosts, private/link-local/unspecified addresses, shorthand or encoded
hosts, trailing-dot/suffixed localhost and mapped/scoped IPv6 is rejected. Both
schemes require unambiguous authority and valid ports (1-65535); credentials,
including empty userinfo, query/fragment delimiters, whitespace/control characters
and backslashes are rejected without reporting configured values. Percent-encoded
paths remain usable. No switch, DNS-based allowance or silent upgrade is provided.

Localhost classification trusts its standard local-name semantics; it does not
pin DNS, proxy or socket behavior, certify reachability or change the native
client's transport. HTTPS parsing is not proof of TLS/certificate validation.
Other setting, authentication and catalog checks, and the native default provider
without a configured endpoint, retain existing behavior. The model-free
`tests/test_provider_transport.py` matrix covers direct/imported transport and
authority cases; preparation tests verify retained rendered settings and integrity.

`runtime.catalog_from_codex = true` imports that home's `model_catalog_json`; alternatively supply the
existing top-level `catalog` path, not both. Preparation freezes its bytes in `controller/model-catalog.json`,
checks profiles against those bytes and records their hash. The isolated client receives the same catalog.
Without one, profiles remain unvalidated offline. Provider identity is fingerprinted separately from the
original private configuration. Controller files, endpoint settings and native configuration captures remain
local/private; their presence does not authorize publication.

Select `runtime.isolation.credentials.mode = "copy-file"` for file authentication. An omitted `source`
resolves to the selected home's `auth.json`; an explicit source overrides it. Preparation checks metadata
only, never reads credentials. API-key and ChatGPT account files use the existing copy/cleanup lifecycle;
no forced API login is added. Copying requires separately authorized `run`. Its source override must already
be denied by the attested configuration, otherwise prepare again. The original source and isolated home are
protected. Cleanup/residue checks apply to supported collector exits; SIGKILL or power loss still requires
an operator residue check. Named-env, `.env`, keychain and other auth adapters are unsupported. Synthetic
tests establish file handling, not successful authentication or cross-computer acceptance.

System-temp denials are mandatory; configured `denied_paths` extend them. Preparation denies experiment
ancestors, trial bundles/captures, other conditions, controller evidence, selected Codex home and credential
sources (including all selected adapter sources), then reopens only the fixture workspace, `.git` and `.tmp`. Configured grants cannot reopen protected
descendants. Canonical paths and aliases are denied together. The installed-client canary must verify this
precedence, including output under temp, source/copy credential denials and agent network restrictions.
The offline fake-client launcher uses `sys.executable`, not a `python3` selected by its shebang.
The launch-time client version check uses a disposable private HOME under `controller/`, with explicit
`CODEX_HOME` and working directory set to that HOME, and `TMPDIR` in its private `.tmp` subdirectory.
Version-command side effects are removed before
exclusive trial client-home initialization; no trial configuration or credentials enter the probe home.
Existing trial client-home contents remain a launch refusal, not reusable startup state.

### Collector and supervision

The live route keeps **one App Server session per trial open across any number of turns**. `aeval.py run` is a foreground collector; a controller (human operator or a model-driven controller) acts from another shell through the controller-owned session directory `<experiment>/controller/sessions/<condition>/`.

Relative trial paths are anchored before client startup; client working-directory and home paths are absolute.
An existing session directory may contain only a valid prelaunch `decisions.jsonl` and its regular lock file,
so actual authorization can be registered at the canonical location before launch. Existing runtime state,
captures, client-home contents or symlinks still require a new prepared trial; no startup state is reused.

```sh
# 1. collector (foreground; ends only on `stop`, SIGINT/SIGTERM, client exit or a collector error)
python3 -B aeval.py run <exp>/trials/<cond> --condition <cond> --execute-live --authorized-by <who> \
    --isolation-attestation <exp>/controller/<cond>.isolation-attestation.json [--credentials-source <file outside the repository>]

# 2. wait below model reasoning for the next material event (never touches the session)
python3 -B aeval.py supervise --trial <exp>/trials/<cond> --deadline 1800 --hold-while-children-pending

# 3. act; answer/deliver/interrupt are decision-recorded first, then executed, then acknowledged with their protocol
#    outcome: sent | failed | rejected | outcome_unknown (no response in time: it may have taken effect; exit 3; check
#    the session state before deciding again, never resubmit blindly)
python3 -B aeval.py answer    <trial> --request-id <id> --result '<json>' --source human --origin "<where the statement is preserved>"
python3 -B aeval.py deliver   <trial> --text-file <msg.txt> --kind response --source human --origin "<...>"
python3 -B aeval.py deliver   <trial> --text "Approved." --kind authorization --source delegated_controller --origin "<...>" --refs '{"delegation_seq": <n>}'
python3 -B aeval.py interrupt <trial> --reason "<why>" --source controller --origin "<...>"
python3 -B aeval.py stop      <trial> --reason "<why>"   # add --source/--origin to record the stop as an intervention decision
```

- **Material events** are root terminals, server requests and error notifications (child terminals optionally). Liveness-only traffic is counted, never returned. With `--hold-while-children-pending`, a _completed_ root turn that ends while child threads are pending is held (audited) instead of returned, so an automatic continuation (native wake) is observed rather than cut off; failed/interrupted terminals, errors and server requests always return. A held turn with no continuation is returned at the deadline together with the pending children: a measured limit, not a solved wake. `--hold-release <seconds>` returns held turns earlier (`held_released`) once no child is pending, no root turn is active and the capture has been quiet that long.
- **Deadlines are supervisory.** `supervise` returning `deadline` changes nothing in the session. The collector never retries, answers, interrupts or continues by itself.
- **Delivery semantics.** Run one supervisor waiter per cursor. It advances the durable position when returning a material event, and each return is audited. After a controller crash, reconcile from the audit and `session.json` (active root turn, pending children, unanswered server requests). The session snapshot can lag the capture by one poll.
- **Decision sources.** `human` (an actual human statement, preserved at `origin`), `delegated_controller` (a controller acting in a human role; requires `refs.delegation_seq` naming an effective `human` authorization record, and is always reported separately from actual human authority), `controller`, `independent_reviewer`, `agent`. Acceptance and authorization records from agents are refused. Recording a decision is not establishing it: semantic acceptance and reviewer independence remain assessments outside the infrastructure.
- **Shutdown.** The collector closes stdin, escalates to terminate or kill if needed, drains output to EOF and checks credential cleanup. It publishes the termination method, unresolved state, capture inventory and digests before marking the capture ended. It acknowledges queued actions left at shutdown as `not_processed_session_ended`. A signal during startup or between actions is honored before the next protocol step. Exit 0 requires a requested stop, a clean peer exit, complete drain and successful evidence cleanup. Other ends exit 1; pre-start refusals exit 2. `shutdown_issues` gives the failed guarantees; `analyze` re-checks the inventory and hashes using the controller's trial identity.

### Analysis, verification, comparison

```sh
python3 -B aeval.py verify-outcome --trial <trial>        # 0 match, 1 mismatch, 3 ungraded/not applicable
python3 -B aeval.py analyze <trial> --out <new-dir> --label <name> [--preserve-responses]
python3 -B aeval.py assess-probe <probe-trial>            # 0 observed, 1 not observed, 3 inconclusive
python3 -B aeval.py compare <a>/metrics.json <b>/metrics.json --label-a A --label-b B
python3 -B aeval.py compare <private-results>/data/metrics.json#Baseline <new>/metrics.json   # historical, no rerun
python3 -B aeval.py evidence archive --source <trial> --dest <new-dir> --include client-home protocol-input.jsonl protocol-output.jsonl thread-start.json
python3 -B aeval.py evidence residue --source <trial>     # must print []; exits 1 when anything remains
```

`verify-outcome --trial` derives the expected result from the scenario's original source whose hash equals the prepared fixture hash, never from the agent-writable workspace copy, and reports whether the workspace copy still matches. `analyze` wires native/protocol analysis, failure classification by root-turn status, direct reads, artifact growth, outcome verification, the decision log, the run record and controller activity into one `metrics.json` + `report.md` (mode 0600). Outputs go to a **new** destination.

For a historical trial whose original fixture bytes differ from the current scenario checkout, use `verify-outcome --trial <trial> --source <preserved-original>`. The source must be unlinked, outside that trial's workspace and match the controller-prepared fixture hash. An incorrect, unavailable or agent-writable source stays ungraded; a changed workspace input is reported as a mismatch. This does not repair archives or change historical manifests. Automatic `analyze` uses the current scenario source and may remain ungraded; preserve that result separately from the explicit-source check.

Use `analyze --preserve-responses` to export each available terminal body with exact bytes, hash and native provenance. An effective, provenance-linked `reviewer_verdict` can be attached to a metrics row through a unique `refs.invocation` and the exact `reviewed_state`. The report displays the recorded statement without interpreting its semantic validity.

### Historical replay

Copy [replay.example.toml](replay.example.toml) to a Git-ignored local file, then:

```sh
python3 -B aeval.py replay <private-config>/replay.local.toml --out <private-runs>/replay-<date>     # exit 0 only if PASSED
AE_REPLAY_CONFIG=<absolute-private-config>/replay.local.toml python3 -B -m unittest tests.test_preserved_replay
```

Replay compares the selected published mechanical targets, including the conclusion supplied for a published probe. An exact match reproduces a measure from the preserved records. `derived_reconciliation` establishes publication arithmetic against disjoint sub-windows outside coverage. Adjacent timestamp labels require an explicit published partition. `documented_coverage_limitation` requires independently documented edge and response count, with no remaining tool-call discrepancy. The published-minus-observed token residual remains derived and its attribution unverified. Missing expected measures, unexplained gaps or discrepancies fail replay. Success requires at least one exact check. The separate completeness flag requires exact reproduction of all published targets covered by the comparison, including the disposition of non-mechanical and unavailable measures.

## Live acceptance instructions (not executed here)

1. **Portability (KR06 operational).** On a second computer: checkout; `python3 -B -m unittest discover -s . -p 'test_*.py'`; `aeval.py preflight <cfg> --check-client`; `prepare`; `verify-prepared`. Compare the snapshot fingerprints and scenario definition fingerprints of equal inputs with the first computer; record the machine only as a neutral label. Expected: identical fingerprints, all tests pass, no path or account appears in tracked output.
2. **Isolation canary (prerequisite of every live run).** After `prepare`, using the trial's own rendered `client-home/config.toml` and the client's sandbox command (for Codex, a sandboxed shell under permission profile `trial`), check from inside the trial workspace: the workspace and its `.git` are writable; the experiment `controller/` directory, every other trial directory, the scenario directory and any `protected_paths` are neither readable nor writable; system temporary locations are denied as configured; the workspace is its own project root (the enclosing directories are not writable); network is off; the trial's own `client-home/` (configuration, future credentials and native session logs) and its capture files (`protocol-*.jsonl`, `thread-start.json`, `effective-config.json`, `run-record.json`, `collector-exit.json`) are neither readable nor writable from the agent sandbox; the interpreters and tools the scenario needs (`python3`, `git`) run — add their install directories to `runtime.isolation.readable_paths` if they do not. Write the result to `<exp>/controller/<cond>.isolation-attestation.json` as `{"schema": "ae-eval-isolation-attestation/2", "condition": "<cond>", "result": "enforced", "client_config_sha256": "<runtime.client_config_sha256 from the trial's prepared.json>", "client_sha256": "<SHA-256 of the file runtime.client resolves to on PATH, after following links>", "client_version": "<the version token printed by <client> --version>", "checks": {"workspace_writable": true, "project_root_bounded": true, "controls_and_evidence_denied": true, "protected_paths_denied": true, "network_matches_config": true, "required_tools_available": true}}`; every check must be `true` (record a failed canary elsewhere and do not run). `run` refuses an attestation for another condition, another rendered configuration, another executable or a client reporting another version, and records the attestation's SHA-256. If the resolved file is a launcher (e.g. a package-manager script), its hash alone does not identify the release; the version binding covers that case only as far as the reported version does. Rendering a rule is not evidence that the client enforces it.
3. **Live runtime integration (KR08).** Establish integration through an authorized live Lifecycle Evaluation or a separately authorized bounded smoke test, preserving the mandatory canary, authorization, evidence integrity and runtime profile verification. Record actual collection, supervision, control, shutdown and cleanup evidence and its limitations; inspect `protocol.anomalies` / `unclassified_methods` for schema drift. Declare KR08 satisfied only when sufficient live evidence exists. Capability Probes are optional targeted investigations, not prerequisites for Lifecycle Evaluations. Unverified automatic wake does not prevent a Lifecycle Evaluation when an effective native blocking fallback is available under the governing waiting contract. For a separately authorized `capability-wake-probe`, prepare it, run its canary and collector, supervise with `--hold-while-children-pending`, then stop, analyze, assess the probe and check residue. Report `capability_observed` only if the root actually continued after the child without a client turn start; do not infer wake from configuration.
4. **Light, Full and Baseline/Candidate campaigns** require their own actual authorization and applicable mandatory checks, not a separate Capability Probe. Assess runtime integration from the live evidence of the selected evaluation. Alternate condition order across repetitions; one pair does not establish a Skill effect. For Full comparisons with the 2026-12-01 historical runs, see `historical_parity` in `scenarios/full-stocktake/scenario.json`.

## Measurement rules (summary)

Input includes cached input; reasoning is within output; cumulative `token_count` is never summed; complete per-response sums include compaction responses that cumulative counters omit; scopes (Executor, each Reviewer context, Controller) are never added into a cost; no monetary inference; unknown is not zero. Active, wall, blocking-wait, pending and child-active intervals overlap and are never added; turns or waits without a recorded end are excluded and the headline marks the sum `lower-bound:<n>-open-excluded`. Client turn starts count only attempts that may have taken effect; attempts that failed to send or received an error response are listed separately. Direct-read counts are a conservative static subset of reads inside the workspace (repeats are not automatically redundant). Reviewer verdicts and acceptance come only from the decision log. Headline measures carry their coverage basis; comparisons list differing conditions (including run and outcome status) and never claim an isolated effect from a single pair. Only `mechanical_match` is a mechanical outcome success; `ungraded`, `not_run` and `unknown` are not.

## Known limitations

- Real-client behavior (App Server schema drift, process lifecycle, sandbox enforcement and rule precedence, credential handling on a live account) is untested; the fakes encode the historical protocol as observed.
- The isolation canary is an operator procedure; the infrastructure checks only that a well-formed controller-owned attestation exists for the condition.
- Profile support is checked only against an operator-supplied catalog; without one, profiles are `unvalidated` (warning). The request text tells the agent which profiles were requested, not that the client supports them.
- Controller _inference_ is not observable from trial captures; only controller transport/decision activity of live sessions and preserved controller windows are measured.
- Information-value classification, lifecycle-phase assessment, review verdicts and acceptance are semantic and left to the decision log and later assessment.
- The conservative direct-read census does not see `git show`, Python reads, globbed paths or reads outside the workspace.
