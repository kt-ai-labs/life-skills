# Risk Tripwires

## Risks

### RT001 | Persisted context or native summary misstates authority

- **Scope:** O01
- **Status:** Identified; proposed planning response

#### Risk

Restoration could promote drafts, miss a later restriction, or treat a native
summary as authority, invalidating Human control and recovery integrity.

#### Trigger

Conflicting/missing effective artifacts or authority history, a later restriction
omitted from selection, or any post-compaction action contradicting current Human
Decisions.

#### Response

Stop affected reliance and execution; use existing recovery owners and current
artifacts to reconcile authority. Do not invent acceptance or add another state
store. Correct and independently reverify affected selection/semantic tests under
existing gates; ask the Human only for genuinely missing authority.

### RT002 | Required live compaction evidence is unavailable or confounded

- **Scope:** O01/O03
- **Status:** Missing-input condition resolved; live prerequisites remain planned

#### Risk

Marker delivery, unsupported triggers, permissions or provider transport may
prevent valid automatic/TUI and controlled semantic recovery evidence.

#### Trigger

No observed required trigger, unavailable authorized regression input or safe
runtime, unmatched control/treatment state, missing TLS prerequisite where
EvalKit requires it, or essential evidence obtainable only by unauthorized access.

#### Response

Preserve failures, identify the exact unavailable prerequisite and block the
affected claim. Continue unrelated authorized work. Do not claim recovery from
markers or weaken HTTPS; propose a supported bounded alternative or request the
necessary Human input/authorization through existing contracts. D03/LE012 preserves
the earlier missing-input trigger; HD005/D03 resolves that source/access condition.
Required actual native evidence and safe runtime remain verification prerequisites.

### RT003 | Directory validation reads contaminated contents before rejection

- **Scope:** O02
- **Status:** Identified; proposed planning response

#### Risk

An incomplete candidate inventory, ignore boundary or source change could allow
recognized confidential content to be captured before fail-fast rejection.

#### Trigger

Any sensitive-read/copy sentinel runs for a rejected synthetic source, store
output appears before validation, applicable ignored candidate is missed, or
claimed race/confidentiality guarantees exceed established evidence.

#### Response

Stop affected capture, correct deterministic pre-read validation and tests,
document source-change limitations, and obtain affected independent verification.
Use only synthetic fixtures; do not scan real secret values or broaden scope.
