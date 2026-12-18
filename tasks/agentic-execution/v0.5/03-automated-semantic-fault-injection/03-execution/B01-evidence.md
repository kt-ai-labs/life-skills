# B01 Evidence - Provider Transport Boundary

## Scope and Identity

B01/E01-E02 implements complete O01 under approved Definition `4e45443` and
Planning Accepted Snapshot `6b425e1808ba7f918177cbd03446ba3abd15ca41`,
[original](../04-reviews/02-execution/batches/B01-planning-r01.md).
Execution submission Snapshot supplies the recoverable candidate identity for
the five changed EvalKit files and this evidence. No native/model/provider
request, real credential read, global configuration, installation or other
Objective implementation occurred. Whole-current independent Execution Acceptance:
[B01-execution-r01](../04-reviews/02-execution/batches/B01-execution-r01.md) at
`37065f89278fa636bb7d30a3dd0c8456850c6357`.

Implementation: [config.py](../../../../../plugins/general/agentic-execution/evals/evalkit/config.py),
[provider matrix](../../../../../plugins/general/agentic-execution/evals/tests/test_provider_transport.py),
[preparation tests](../../../../../plugins/general/agentic-execution/evals/tests/test_prepare.py),
[owning documentation](../../../../../plugins/general/agentic-execution/evals/INFRASTRUCTURE.md)
and [example](../../../../../plugins/general/agentic-execution/evals/experiment.example.toml).
Only the owning endpoint path changes; other settings/auth/catalog/isolation stay
with existing owners. TS001/TS003 guide scoped implementation and documentation.

## Results

Repository-local interpreter: **Python 3.12.11**, confirmed with
`.venv/bin/python --version`. An earlier informal update incorrectly said 3.13;
that is not the tested runtime. All tests use `-B`/bytecode disabled; raw outputs
and disposable fixtures remain in ignored
`private-evidence/execution-workspaces/B01/`, not remotely backed up by Git.

| Verification | Actual Outcome |
| --- | --- |
| Direct/imported provider matrix, r01 | Six tests, two mapped-IPv6 subcase failures; preserved `provider-r01.txt`, LE042. The interpreter's generic IPv6 loopback predicate admitted mapped IPv4. RT001 triggered and acceptance stopped; IPv6 now explicitly equals `::1`. |
| Complete corrected provider matrix, r02 | Six tests, exit 0, `provider-r02.txt`. HTTPS and localhost/strict IPv4/bracketed IPv6 positives; nonlocal/private/link-local/unspecified/shorthand/encoded/mapped/scoped HTTP negatives; both-scheme userinfo, empty delimiters, malformed bracket suffix/ports, whitespace/control/backslash and nonsecret errors; setting types/retries/wire API/default provider. |
| Full suite, original location r01 | 199 tests, 10 failures, 32 errors, one optional replay skip; exit 1, `evalkit-full-r01.txt`. Task-private temp fixtures inherited the enclosing source Git/ignore boundary, causing existing outside-source/Git/confidentiality checks to reject them. Not a provider success or live experimental failure. |
| Isolated same-code suite r02 | 199 tests, one missing sibling-Skill import error and two skips; exit 1. All 65 copied EvalKit files match source before/after. Raw `evalkit-full-r02.txt`, `verification-r02.json` and exact earlier runner `verify_b01-r02.py` retained. No assertion/security check changed. |
| Complete isolated same-code suite r03 | **199 tests, exit 0, 99.097 seconds, two skips**, `evalkit-full-r03.txt`. Recovery tests include the byte-verified complete sibling canonical Skill. All 65 EvalKit files and all sibling Skill files match source/copy before and after. |
| Historical Git-file check against actual checkout | **One test, exit 0**, `legacy-git-r03.txt`. This executes the test skipped by the non-Git copied suite, not merely a substitute file comparison. |
| Remaining skip | Optional `test_preserved_replay` requires separately configured private replay evidence. `AE_REPLAY_CONFIG` is explicitly unset. No historical metric reproduction is claimed or required for this narrow provider change. Synthetic replay regressions run. |
| Scoped source/document audit | The actual structured URL/IP owner is shared by direct/imported selection. No DNS/transport change, switch or fallback. Obsolete blanket HTTP rejection assertions/comment are replaced; owning docs and example agree, including resolver/proxy/socket limits. Other fields/types/retries/responses API/auth/catalog and preparation integrity remain covered by unchanged full-suite tests. |
| Reference/integrity checks | `git diff --check` passes. Boundary search under EvalKit/current maintenance finds no obsolete HTTPS-only local policy. Documentation links point to existing owners. No Skill/adapter/manifest/package or historical Task changes; private storage remains ignored/untracked. |

## Reproducible Method

Focused matrix command from repository root, with `PYTHONPATH` set to canonical
EvalKit, bytecode disabled and TMPDIR in the B01 private test workspace:

```sh
.venv/bin/python -B -m unittest discover \
  -s plugins/general/agentic-execution/evals/tests \
  -p test_provider_transport.py -v
```

Complete model-free method:

```sh
.venv/bin/python -B tasks/agentic-execution/v0.5/03-automated-semantic-fault-injection/03-execution/verify_b01.py
```

[verify_b01.py](verify_b01.py) uses exclusive destinations, complete before/after
SHA-256 inventory, exact unchanged EvalKit plus sibling Skill contents and all
unchanged test assertions. Its test-local `GIT_CEILING_DIRECTORIES` bounds discovery
at B01; synthetic nested Git repositories retain normal behavior. No production
checks or global/runtime configuration are modified. TMPDIR and all copies/logs
stay inside centralized Task-private storage. Existing r03 destinations are not
reused; a justified later verification must select fresh destinations and preserve
its actual identities. AD013/LE045-LE048 explain this environment correction.

The runner invokes `.venv`'s actual interpreter on `unittest discover -s . -p
test_*.py -v` in the copy, then the exact historical Git-file unit test in the
canonical checkout. `verification-r03.json` retains every input file hash, both
commands/locations/exits and successful source/copy invariance. Tool result gives
`tests_exit_code=0`, `legacy_exit_code=0`, `source_and_copy_unchanged=true`.

## Limits and Next Gate

These are deterministic/synthetic checks of the provider and preserved EvalKit
contracts, not TLS/reachability, native sandbox/trust/Hook effectiveness, matched
pair or full Task acceptance. The complete Skill/affected architecture audit,
O02-O06 regressions/native evidence, final relevant candidate and final gates
remain in the full-task plan. No current Skill instruction was changed by B01.
Retain failures and exact copies; no claim of scientific reliability or empirical
Hook benefit follows. Retained independent B01 Reviewer must assess whole execution
substance, completeness, provenance and actual verification before checkpoint.
