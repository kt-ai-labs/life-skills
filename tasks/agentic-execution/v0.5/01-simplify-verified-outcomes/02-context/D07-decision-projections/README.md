# D07 - Atomic Decisions And Explicit Projections

## Proposed Disposition

Adopt a small optional extension to canonical Human Decisions: faithful atomic choices, explicit append-only whole-decision relationships, and a computed recorded-effective projection. Reject maintained active files, natural-language matching and automatic applicability. Exact field/flag syntax is reversible; these safety and ownership boundaries are not.

## Existing Source Evidence

B05 `scripts/common/records.py:SPECS/parse/read/add` owns HD structure, full-history parsing, metadata, IDs and byte-preserving append. `human-decisions/read.py` is a small shared-CLI entrypoint, not a separate implementation. `common/cli.py` currently exposes IDs/list/last/all only. The generic metadata reader already retains named fields; relationship validation and projection are missing. Human approvals require complete subsequent authority reconciliation; selected last-N/IDs cannot exclude revocation. Current HD001-HD003 illustrate composite records, but historical bodies remain immutable. No new parser, DB or migration is necessary.

## Minimal Contract

An independently revisable choice is one HD record; inseparable scope, qualifications, rationale and conditions remain with it. A message containing separate choices produces separate faithful records without another human gate. Duplicate compatible choices may be referenced instead of redundantly appended where no material new authority/event must be recorded. A new restriction/revocation is still an actual human instruction, not an Executor status edit.

Optional explicit metadata expresses **Supersedes**, **Revokes**, **Refines** or **Conflicts With** known HD IDs. Authors determine meaning and authority; code validates spelling/targets/relationship shape and computes declared consequences. Relationship/disposition records remain ordinary append-only HD records with Decision/Basis, including the later instruction and its source. No relationship inferred from ID order, titles, prose similarity or timestamp recency.

| Relationship | Computed Structural Effect | Required Semantic Boundary |
| --- | --- | --- |
| Full supersession | Target no longer recorded-effective; follow explicit replacement chains | Must replace the complete applicable atomic choice, not an arbitrary fragment; author verifies scope and human intent |
| Revocation | Target marked revoked; retain revocation record and all historical bytes | Actual human instruction, affected scope and immediacy remain authoritative |
| Refinement | Retain both records and relationship | Earlier choice remains where applicable; partial narrowing cannot silently erase unrelated authority |
| Conflict | Retain both plus explicit unresolved warning | No automatic winner; stop affected reliance until valid human/semantic resolution |
| Duplicate | Prefer ordinary reference/no new competing choice | Same choice and scope are semantic; no automatic deduplication by text |

Legacy composite partial overlap must use a refinement/explicit limited disposition, retain the old record and expose a reconciliation warning. Do not manufacture atomic historical records or fully deactivate HD001 because one profile changes. A future choice may explicitly replace a whole old composite only if the actual instruction covers all its independently effective components. The same rule applies across scope boundaries.

Projection returns full active/retained choices or compact matching IDs/titles, with source path/version, complete parsed prefix, excluded IDs/reasons/replacement references and unresolved/legacy coverage. It internally parses all selected canonical bytes but does not emit all bodies routinely. `--all`, compact complete history and exact-ID reads remain available. A narrower output is a convenience, not proof of semantic completeness, permission, applicability or historical acceptance.

## Integrity And Uncertainty

- Missing/unknown/forward targets, malformed metadata, self-links/cycles and contradictory relationships are errors or explicit incomplete coverage, never a successful effective view. Parse complete source before returning a confident projection.
- A simple replacement chain is deterministic. Competing live replacement branches require explicit resolution; do not select the last record. A later valid disposition may explicitly supersede all applicable conflicting choices, with semantic scope verification.
- Omitted metadata in legacy records does not justify exclusion. Retain them as potentially effective with relationship/applicability coverage not established; complete-history reconciliation remains required where material. Unsupported relationship formats cannot masquerade as no relationships.
- Refinement/partial supersession and declared conflicts remain in the output so a short view cannot conceal an applicable restriction. A compact view links full selected records and historical predecessors.
- Time bounds can be mechanically compared only for an explicit supported UTC expiry and declared as-of time. Scope, conditional expiry and event-based validity remain semantic. Defer expiry exclusion in the initial implementation: keep time-bounded decisions visible with their conditions; this avoids silently losing historical/version-specific authority.
- Fulfillment of one-time authority is an event/evidence relationship, not automatic revocation. Retain approval/launch/acceptance as historical witnesses even after completion. Defer a separate fulfilled status; existing Ledger/HD evidence suffices.
- Interrupted/uncertain append or missing history blocks dependent projection until ordinary evidence-preserving recovery. A cached view never substitutes for updated canonical history after an amendment.

## Review And Recovery Integration

Existing Definition/Batch/final and recovery checks assess atomicity, declared relationship meaning, scope/composite preservation and coverage against actual Request/HD evidence. A Reviewer can inspect the compact complete history and full selected relationship chains, expanding the whole history when ambiguity or missing coverage warrants it. There is no new projection-review gate or second authority artifact. Required effective Brief/Plan/version/authority/state recovery reads remain unchanged.

Regression scope: atomic replacements/chains, unrelated active choices, refinement/partial composite overlap, revocation/restriction, unresolved branches/conflicts, malformed/dangling targets, unsupported metadata, historical approvals, explicit bounded conditions, append/lost-receipt/conflict and pre/post-Prettier compatibility. Property to establish: no record excluded without a supported explicit whole-decision relationship. Semantic correctness requires independent primary-evidence review; parser success does not establish it.

## Cost And Limits

Expected benefit is less repeated model-visible history and relationship reconstruction. Costs are faithful decomposition, explicit metadata authoring, validation and semantic review. Keep the supported relationship set small and avoid mandatory scope taxonomies/status updates. The consumer is free to retain full-history reasoning when the projection offers no benefit. No token/cost/adherence benefit is measured here; external evaluation should test compaction, late restrictions and false exclusions. D13 must preserve this distinction.

## Outcome

P30 changes from exact-ID-only rejection to bounded explicit projection adoption. Atomicity and relationship semantics remain author/human/Reviewer responsibilities; deterministic projection is structurally useful but deliberately does not resolve general authority. No implementation, historical rewrite or empirical evaluation performed.
