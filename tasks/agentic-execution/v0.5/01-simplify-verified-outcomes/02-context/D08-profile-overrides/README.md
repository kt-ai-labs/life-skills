# D08 - Optional Gate Profile Overrides

## Required Direction And Smallest Representation

HD005 requires P33 in candidate scope. Keep the existing three defaults per configured harness. Add one optional **Gate Overrides** subsection inside the existing Plan Reviewer Profiles section, using complete model/effort values for only the explicitly selected gates. Do not introduce phase-wide precedence, another file or a profile-resolution framework. Exact Markdown/CLI syntax is reversible Batch Planning.

| Canonical Gate | Existing Default |
| --- | --- |
| Discovery Batch | Batch |
| Execution Batch Planning | Batch |
| Execution Batch Acceptance | Batch |
| Final Task Definition | Final Substantive |
| Final Execution Substantive | Final Substantive |
| Final Execution Completeness | Final Completeness |

Resolve the identified gate and configured harness: explicit applicable confirmed complete override, otherwise complete confirmed role default. An invalid supplied override is a blocker, not permission to fall through to a cheaper default. Optional absence is legitimate. An override for one gate/harness never configures another.

## Existing Source And Gaps

B05 `references/reviewers.md` already owns three role mappings, human/policy confirmation, requested versus effective settings, active/idle boundaries and retained/fresh lineage. `consumer-policies.md` permits the existing Reviewer Profiles policy only in qualifying scope, with fallback per disposition. `common/documents.py` provides addressed Profiles mutation preserving Status, but current coverage only requires a nonempty section; it does not validate profiles or resolve gates. The proposed function belongs with existing document/profile handling, not a new authoritative store. Current explicit native tool selection supports requested model and effort; unavailable effective backend settings remain unknown under the existing policy.

## Validation And Authority

- Validate unique canonical gates, configured harnesses, complete defaults and complete override model/effort, duplicates/contradictions and recognized structure. No guessed aliases or omitted effort inheritance.
- Semantic confirmation and actual installed support remain separate checks. A structurally valid label cannot establish human consent, model availability or effective backend selection. Dispatch records identify gate, default/override source, actual authorized configuration version and requested native selection.
- Preserve the existing qualifying consumer policy interface: a policy may supply complete defaults and optional supported overrides in its actual confirmed scope. A narrower override does not broaden invocation or add a sixth policy. Partial/incompatible/uncertain scope requires affected standalone resolution, not silent substitution.
- Human profile changes apply to subsequent invocations. A live round stays on its submitted profile unless an explicit restriction requires suspension/replacement; preserve its identity and original. Freeze defers submitted Plan mutation until safe reconciliation while actual HD restrictions apply immediately.
- An idle retained context with incompatible model/effort is replaced under existing rules; a same-profile compatible context can be retained. Gate override selection does not itself demand replacement or new Definition re-entry. Fresh context instruction alone never changes a profile.
- Preserve previously valid acceptance and accurate original provenance; no historical relabeling. A concurrent substantive authority/strategy change still invokes affected Definition review. Unknown effective backend follows existing observability policy, never a false verified claim.

## Recovery And Tests

Recovery identifies the actual pending gate, its submitted configuration and later HD changes before dispatch or reuse. The Plan remains canonical; no cached effective-profile record is synchronized. Native invocation/completion and workspace ownership remain distinct from deterministic resolution.

Regression cases: default-only all six gates, isolated same/cross-model overrides, harness isolation, duplicate/unknown gates, missing effort/default, unconfirmed/unsupported selection, consumer partial scope, profile-only edits, active Freeze and future versus current applicability, idle incompatible replacement, historical acceptance preservation, formatting before/after and recovery of submitted-versus-current configuration. Actual runtime selection and client behavior require external evidence, not parser tests.

## Disposition And Cost

Adopt the optional subsection and one shared bounded resolver/validator, integrated with existing preflight/dispatch and addressed mutation. Reject mandatory per-gate setup, phase hierarchy, new configuration artifacts and generalized precedence. Minimal costs are six fixed gate identifiers and explicit complete override entries; benefit is targeted review strength without changing shared defaults. This Task's HD001 profiles are unchanged and no override is configured. No implementation or measured cost benefit is claimed.
