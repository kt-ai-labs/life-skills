# B04 | Decision, Profile and Structural Preflight Verification

E10-E13 implement accepted [B04 Planning](../../../04-reviews/02-execution/batches/B04-planning-r01.md) on `b348ecaefdcbe2b276059d72b0ca33656a52d0ed`. Execution Acceptance remains pending. The [seventeen-input manifest](source-inputs.sha256) identifies every changed/new canonical source, test and instruction; other package files are unchanged. This is implementation verification, not comparative evaluation or installed-client behavior.

## Actual Verification

```sh
env PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B -m unittest discover -s plugins/general/agentic-execution/skills/agentic-execution/tests -v
```

Full result: **213 tests in 40.614s, OK (skipped=1)**. The native Linux POSIX ACL test is skipped on macOS, not a Linux verification. Existing source/integration/link/fragment/storage/record/Group/current-artifact and new relationship/profile/preflight suites pass. Mutable-only local Prettier formatted eight changed instruction owners; its final check and scoped whitespace pass. No original or governing installation was edited/formatted. Full tests started just before the two presentation-only table alignments finished; changed instruction meaning was already present, and final full-suite local-link checks ran afterward. No executable source changed during the run.

Focused new suites: six relationship tests in 0.319s, five profile tests in 0.266s and eight final preflight tests in 0.788s, all passed. First-run failures are retained as failures: relationship selector validation occurred after a missing wrong-kind file access (six tests, one error, 1.041s); a CRLF Profile section was reconstructed with final LF (five tests, one error, 0.302s); an empty list witness was treated as absent and a new assertion searched the wrong counterpart-reason spelling (seven preflight tests, two failures, 0.588s). Corrected validation/newline handling and the assertion, then added actual grouped dependency-cycle and Request coverage before final full regression.

Actual read-only candidate calls against this Task establish record-shape compatibility only. `plan/profiles.py --gate "Execution Batch Acceptance" --harness Codex` returns Batch/default/Sol/max, with no override and confirmation/support/runtime not evaluated. `task/check.py` returns **partial / exit_code 2**, no findings, and honest unsupported counts for unselected/unsupported local links. It does not silently inspect other workspaces or establish a complete reference/authority certificate. Semantic completeness, event truth, lifecycle, independence, privacy/checkpoint eligibility and runtime support are not evaluated. No Task record was changed by these calls.

## Established Boundaries

- HD metadata validates four explicit earlier-target relationships before supported append/read. Computed full/compact views retain refinement, legacy/conditions and unresolved branches/conflicts, exclude only with explicit whole-choice replacement/revocation witnesses, retain original bytes and expose source/prefix/coverage. No recency/prose/expiry/fulfilled or actual consent/atomicity inference.
- Profile resolution uses one Plan-owned section, complete three-role defaults, optional complete six-gate overrides and isolated harnesses. Invalid/unknown/duplicate/partial supplied entries block, not fallback. Labels are not guessed native aliases. Confirmation, host support, live Freeze/idle replacement and actual accepted authority remain their existing owners.
- Structural preflight composes existing parsers with explicit mappings/witnesses, selected local anchors, exact paired Groups/Objectives/dependencies, Current identities/fields and structural Review Ledger/digest/dispatch facts. It is read-only, with checked/partial/invalid/conditional/unsupported boundaries, no state/report store, automatic repair or inferred independent verdict/lifecycle.
- Existing owning HD/helper/Profile/consumer/dispatch guidance and CLI disclose the actual operations without another instruction family or mandatory per-operation checker. Shared safe-write and recovery guarantees remain.

## Tracking and Remaining Obligations

[LE095](../../../task-ledger.md#le095--e10-focused-verification-and-e11-implementation-recorded) truthfully records that the separate E11 start event was not persisted before its first authorized edits. Its exact earlier start time is not established; the current observation is not backdated. Accepted scope and prerequisites covered the work, no missing authority/gate was crossed, and source/outcomes are identifiable. This historical tracking residual requires applicable independent Execution disposition, not invented provenance or self-closure. Other material starts/outcomes are in LE094-LE097 and later verification/submission records.

Entrypoint remains **8,976 bytes**. Identical **38-file** operational Markdown scope excluding only `references/examples/` is **287,097 versus B05 274,269 bytes**, an open **12,828-byte excess**. All 48 Markdown files total 329,955 bytes. Later consolidation must satisfy the accepted aggregate criterion through actual simplification, not removal of guarantees or relocation. No reasoning/context/cost benefit is inferred.

Layout/private setup/whole-Task preservation/conditional adoption, maintenance/consumer guidance, Product Backlog/P36/package coherence, aggregate simplification, full-candidate regression and consolidated complete audit/fix/full-re-audit remain unfinished. B03-EX-001 Low stays deferred to B05. HD003/HD009 require late exact-candidate private handoff and suspension, external evaluation and explicit human resumption; no evaluation-specific artifacts are created here.
