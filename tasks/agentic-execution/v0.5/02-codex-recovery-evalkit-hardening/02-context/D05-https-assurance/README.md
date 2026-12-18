# D05 - HTTPS-only Endpoints and Affected Assurance

## Question and Primary Evidence

What exact HTTPS-enforcement patch/test/documentation scope is necessary, and
which existing verification obligations apply to the complete Task?

Reused current `evalkit/config.py` and maintenance contract; read provider fixtures
in `tests/test_prepare.py`, selected provider/directory-source documentation in
`evals/INFRASTRUCTURE.md`, and `experiment.example.toml`. Inspected separate removal
commit `51e845e` filenames and current tracked/filesystem absence. Inspected current
Skill integration-test owners and availability of their existing formatter/Node
dependency, without executing regressions or installing anything.

## Exact HTTPS Enforcement Change

`_codex_import` resolves direct `runtime.provider.settings` or the selected imported
provider into the same settings validation path. When `base_url` exists, replace
the accepted scheme pair with `url.scheme == "https"`; preserve hostname,
username/password, query and fragment checks and remaining provider validation.
Update the bounded error to require HTTPS without echoing endpoint credentials.
No localhost/loopback exception, compatibility branch, switch or global provider
configuration change. The default OpenAI provider without explicit endpoint
continues through its existing semantics.

Do not broaden this patch into URL normalization, port policies, certificate
management or other endpoint constraints. URL parsing/validation is not a live
TLS-handshake or provider-reachability guarantee. Native Codex configuration is
not migrated by this EvalKit requirement.

## Focused Synthetic Tests

Extend `tests/test_prepare.py`'s configuration cases with direct and imported
provider definitions:

- Valid HTTPS hostname/path, and HTTPS loopback if otherwise valid.
- Reject HTTP public hostname, `localhost`, IPv4 loopback and bracketed IPv6
  loopback, with/without ports; reject other unsupported schemes as before.
- Preserve missing-hostname, userinfo/credential, query and fragment rejection,
  response-wire-API requirement, supported setting names/types, nonnegative retry
  fields and explicit authentication constraints.
- Keep existing default OpenAI/no-endpoint behavior, selected-only import and
  no-secret-in-error behavior. Use synthetic configuration/authentication values
  only; no real provider request or authentication state is required for these tests.

Existing HTTPS fixtures and explicit endpoint example are already valid. Add
clear HTTPS-only wording in `INFRASTRUCTURE.md`'s provider section and applicable
example comments; do not churn valid example URLs or rewrite historical evidence.
Document that configured HTTP is rejected before live use, not silently upgraded.

## Cross-scope Verification and Ownership

- Directory confidentiality documentation belongs to EvalKit snapshot/source guidance
  and its focused regressions. HTTPS enforcement belongs to provider
  configuration/docs/tests. Neither adds
  operational Skill requirements or changes Codex native configuration.
- G01 should use the existing native experiment's bounded test techniques in new
  private Task verification, not enlarge EvalKit's general lifecycle infrastructure
  or resume old trials. If EvalKit live tooling is chosen later, its separate
  data-project/output-isolation and per-live-step authorization contracts must
  actually be satisfied; the Draft Plan grants no bypass. Prefer the native bounded
  path to avoid that unnecessary coupling.
- Run full applicable current Skill regressions and EvalKit offline suites,
  including focused new cases. Use existing Python 3.12 standard-library fixtures
  and installed tools, with Task-private working storage. Actual formatter
  integration currently has `node_modules/prettier/bin/prettier.cjs` and Node
  available; this is availability, not a test result or permission to reinstall.
- After substantive Skill changes, independently audit the complete Skill and
  affected architecture, resolve C/H/M and repeat full scope. Include authority,
  recovery, storage, waiting, records, examples, references, manifests/marketplace
  and packaging as applicable; no partial-test substitution or extra audit gate.
- Actual automatic/TUI semantic recovery and full-delivery verification remain
  distinct from offline tests and source audit. Preserve negative/inconclusive
  results, exact runtime/source/fixture identities and all valid/failed attempts.
- Independent final substantive and distinct final completeness decisions must
  cover the same final substantive state, then explicit Final Human Acceptance
  and complete non-ignored Task Git preservation. Push approved checkpoints to
  the private remote; no force or unrelated staging.

## Publication and Filesystem Boundaries

Removal commit `51e845e` removed the third-party Playwright CLI Skill under both
`.agents/skills/playwright-cli/` and `.claude/skills/playwright-cli/`. Current
`git ls-files` lists neither path, and `test ! -e` passes for both. This verifies
repository-local absence now, not absence of all global tools or legitimate
Browser Research references. Recheck the exact publication candidate before any
authorized public distribution; do not remove unrelated browser capabilities.

Publication-time verification remains separate; residual local filesystem
permission risk remains accepted. Do not reopen the confidentiality architecture
or migrate permissions. Preserve existing experimental/private evidence locally,
ignored; keep all Task records outside the public publication tree.

Final publication-readiness verification must inspect the exact intended release
tree against all applicable publication requirements, including relevant
repository/history/metadata/private-exclusion boundaries, before any explicitly
authorized public release. Private Git status
does not certify a publication candidate. No publication, public merge or version
release is authorized by this Task request, source review or Draft Plan.

## Completion and Limits

D05's technical planning condition is met: exact endpoint branch, test/example
scope, unchanged constraints, existing full assurance and publication/filesystem
boundaries are identified. No regression, fresh full Skill/repository audit or live provider
behavior is claimed. Reflect D01/D02/D04/D05 findings in current drafts; readiness
remains blocked on D03's exact prior-failure input, so no Final Task Definition
review or Human Brief/Plan/launch request is enabled yet.
