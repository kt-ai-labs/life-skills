# Task artifact contracts

Use readable Markdown and the following canonical default for new Tasks. Authorized project/consumer mappings take precedence; record them once in existing governing records and recover them without migration. Keep logical owners distinct. [Record helpers](record-helpers.md) owns supported ordinary mutations and exceptional recovery.

```text
<Task Directory>/
  task-ledger.md            # actual events across the whole lifecycle
  human-decisions.md        # human decisions, approvals, policy dispositions, launch, final acceptance, runtime records
  agentic-decisions.md      # material autonomous decision history
  risk-tripwires.md         # when material actionable risks exist
  00-references/            # Task-wide supplied inputs or links, only when needed
  01-task/
    task-brief.md
    task-plan.md
    request.md              # faithful request, material dialogue, scope
  02-context/
    index.md
    D00-initial-discovery/
      plan.md
      README.md
    D01-<description>/
      README.md
  03-execution/              # only after launch
    execution-plan.md
  04-reviews/
    reviewer-workspaces/    # Executor-allocated; one Reviewer-owned Ledger per lineage
      batch-B01/
        review-ledger.md
    01-discovery/batch/
    01-discovery/final-task-definition/
    02-execution/batches/
    02-execution/final-substantive/
    02-execution/final-completeness/
  05-results/evidence/
  05-results/private-evidence/ # only when configured; one centralized excluded location
  05-results/published/
  99-observability/           # optional, non-governing diagnostic records
    observations.md
```

Create only needed files/directories: no empty workspace tree or risk register. [Start](start-and-resume.md#skill-identity-and-continuity) owns HD/Ledger/AD bootstrap, runtime/revision and mappings; [Adoption](recovery/adoption.md) owns authorized historical changes. [Workspaces](reviewer-workspaces.md) owns Reviewer identity/Ledger/retention/boundaries, distinct from submitted content/originals. [Observations](observability.md) are optional diagnostics, never governing evidence. [Timestamp](timestamp-policy.md) and [Evidence](evidence-and-checkpoints.md) govern real events/versions; labels are not authority.

`published/` names a result area, not publication authority. Apply the following setup and confidentiality contract before retaining material.

## Private or Temporary Storage Setup

During initial setup, reuse an existing authorized project/consumer private-storage configuration without another question. Otherwise recommend one centralized `05-results/private-evidence/` location and explain: persistent Git-ignored storage retains files locally, but provides no Git backup or remote recovery; temporary storage outside the repository may be lost on interruption, restart or cleanup and require affected work to be repeated. Present three choices:

- **Yes:** Configure the recommended directory and applicable Git exclusion.
- **No:** Use the presented authorized temporary location outside the repository for permitted non-tracked work.
- **Other:** Configure the human-specified directory and applicable Git exclusion.

Yes/Other authorizes the presented configuration and exclusion together; no second confirmation. Create directories only as needed. Record actual choice, mapping, authorization and retention limits in existing Human Decisions/setup records; recover them on Resume without repeated questions. No is not itself a Task blocker. Resolve an actual mandatory evidence/verification/recovery limitation before dependent work, without claiming persistent or remote recovery for temporary artifacts.

Before private retention in Git, verify actual exclusion with `git check-ignore` and tracked/staged state with scoped `git ls-files --stage`/diff. Ignoring an already indexed file does not exclude it. Missing exclusion or an indexed conflict needs authorized resolution before retention; never force-add private material. Configuration grants a location/exclusion, not permission to access, copy, retain or disclose every source. Ordinary eligible results/Ledgers/originals belong in ordinary locations; non-tracked caches, fixtures and working material belong in authorized private/temporary storage. The Executor supplies both ordinary and authorized private/temporary paths to each Reviewer, preserving ownership and necessary evidence. No additional storage record or companion Ledger.

## Confidentiality by Default

This baseline applies to every role and authored artifact, including requests/decisions, Brief/Plan, Task/Review Ledgers, submissions/findings/originals, Observations, source/evidence/scripts/logs, derived summaries, filenames, commit messages and publication metadata. Project instructions and consumer Skills refine sources, permissions and locations; resolve material conflicts through existing Human Authority without weakening applicable restrictions.

Retain or disclose only necessary authorized information. Access, repository visibility, Git exclusion, retention, transfer, publication and recoverability are distinct. Never persist credentials, secrets, restricted source material or sensitive personal/organizational information without applicable authority; do not copy secrets or irrelevant source content for completeness. Apply stricter public/unknown posture established by [initial Preflight](start-and-resume.md#initial-repository-posture); private visibility grants no disclosure permission. Legitimate public attribution and expressly authorized public information remain possible.

Prefer repository/Task-relative references, neutral IDs and portable placeholders over unnecessary machine-specific absolute paths, user-home/checkout roots, machine identities and environment identifiers. Legitimate portable technical literals remain valid. Necessary exact private recovery/provenance/verification locations belong in authorized private evidence with neutral ordinary references, not identifying descriptions.

Automatically protect restricted human requests/decisions and confidentiality investigation or remediation directions **before recording**, without requiring the human to repeat precautions. Preserve the complete permitted material direction, including scope, constraints, conditions, grants and denials, in authorized private storage; ordinary Request/HD/LE and derivatives contain only a necessary neutral reference/disposition. Independently safe methodology in a mixed request may remain ordinary, but must not reproduce or describe its private part, sources or reasons for privacy. Private material supports the existing authoritative record; it is not a second authority store. Explicit non-recording/no-retention instructions prevail everywhere under the recording policy below.

Protect confidentiality handling itself: audit/violation findings, remediation instructions and correction evidence may be sensitive, whoever initiates them. Use safe precise record/artifact IDs, consequences and corrections with neutral references to authorized detailed evidence, never sensitive values, source locations or circumstances in ordinary findings/Ledgers. Do not disclose indirectly through explanations, removal notices, metadata or derived records. Preserve truthful provenance, independently assessable evidence, Reviewer ownership and one immutable original. Necessary private review access/transfer or an alternative original mapping must be actually authorized; missing required safe evidence/access needs resolution, not fabricated verification, a second original or silent rewriting.

Assess eligible content and metadata during creation and before Snapshot/Checkpoint **commits**, isolating restricted/non-tracked material before staging the complete Task Directory under [Evidence](evidence-and-checkpoints.md). Use proportionate scoped inspection/targeted checks, not per-file approval, routine reports or repeated full-history scans. Structural checks and clean Git state do not prove semantic confidentiality. Investigation does not authorize destructive deletion, history rewriting, external transfer or disclosure; use existing correction/risk/authority mechanisms. Honor restrictions immediately and resolve only genuinely affected mandatory dependencies; safe unrelated work may continue.

## Information ownership

Brief owns WHAT/WHY; Plan strategy/verification; Execution Plan operational status after launch. Task Ledger Events own actual transitions, Pointer navigation; HD authority, AD material autonomous choices, RT risks, evidence results. Context indexes navigate, historical Discovery stays as-of. Reference each owner instead of synchronizing narratives; distinct operational updates/events are legitimate, repeated strategic/history summaries are not. Correct genuine inaccuracies/navigation while preserving reviewed history.

Reviewer owns its workspace/Ledger and one new original per round under [Review protocol](review-protocol.md); Executor owns allocation/invocation/disposition/gates, never independent findings/Events. Review Ledger preserves checks/unresolved issues and navigation, not a second response or Task lifecycle. No second envelope or original edits.

## Proportionate documentation

Preserve complete intent, commitments, constraints, strategic decisions, material uncertainty, dependencies and verifiability without boilerplate/duplicate owners. Defer reversible details to their execution horizon. Human-facing progressive disclosure links full governing records, never replaces them with summaries.

## Human Intent, Language and Recording Policy

Applies to all Executor/Reviewer authored records under the confidentiality baseline above:

- Preserve material intent, requirements, decisions, constraints, rationale and factual claims faithfully, not necessarily verbatim. Normalization cannot change authority, scope, certainty or consequences, invent decisions or turn reported claims into verified facts.
- Default to the human request's language. Explicit Task language remains until changed; narrower overrides affect only their scope. Autonomous work/reviews use applicable Task language, preserving required headings, fields, technical/code/evidence identities.
- Use neutral professional facts: omit profanity, emotional/disparaging content and judgments about people. Retain material technical findings, evidence, urgency/priority and consequences; distinguish verified, reported, assumed and unresolved claims.
- Honor non-recording/private/off-record/exclusion instructions everywhere, including private files, quotations, summaries, metadata and indirect disclosures. Do not record excluded content to explain its omission. If necessary authority/evidence cannot be preserved, immediately honor the restriction, block affected reliance and seek human resolution without disclosure; mandatory records do not override it.
- Preserve authorized sources/literals, historical records and actual independent originals unchanged. New quotations need authorization and material necessity or explicit request, subject to the rules above; raw dialogue is not an escape from them.

Apply [Confidentiality by Default](#confidentiality-by-default) before supplying content to helpers. Authors own semantic normalization; helpers preserve literal text/structure, not intent or privacy. This policy neither erases history nor guarantees confidentiality in host conversations.

## Request and material dialogue

Use [Request append](record-helpers/collections.md#request-append) for its supported ordinary format; it preserves supplied exchanges, not authority or semantic normalization.

Record initial/material two-way dialogue promptly under the recording/confidentiality policy: speaker, known order/time, faithful question/proposal/rationale and answer/correction, necessary permitted provenance/work areas. Mark uncertainty/history gaps rather than reconstructing wording. HD owns authority; reference it, not duplicate state. Omit routine status/logs/tool calls/private reasoning. Reviewers use relevant permitted records/primary sources, not complete chat. Recorded alternative mappings remain; no transcript collector or new artifact required.

## Task Brief — WHAT / WHY

Root `# Task Brief`; leading metadata: **Task**, **Title**, **Status**, **Created**, **Last Updated**, **Objective ID High-Water Mark**. Status reflects Draft/Approved/Accepted under policy or revision, not authority. Created is fixed full UTC or explicit `unknown`; init captures now. Helpers update time/monotonic allocation on real edits (which produce Draft), preserve no-ops, and do not establish acceptance. File actual acceptance from HD/review evidence; header filing is informational.

Required separate level-two sections follow the header in order:

1. Applicable framing: `## Task`, `## Problem`, `## Research Question` or `## Hypothesis`; what needs addressing and why.
2. `## Intended Outcome`: assessable desired result, without assuming positive research findings or duplicating Objective detail. Outcome and Objectives together must address the original framing within scope.
3. `## Objectives`: flat `### O01 | Name` with `#### Obligation`, `#### Dependencies`, `#### References`, or one additional [Group](#objective-groups) level. Obligation is the human commitment. Dependencies list one required input per item, starting with O-ID locally or `External:` otherwise; `None.` when absent. References give source, locator and requirement basis.

Include shared scope/exclusions/constraints and Objective-specific exceptions, treating human-required Tools/Skills as constraints, not suggestions. `## References` has `### Authoritative` (designated governing sources/amendments/precedence/conflicts) and `### Context` (prior results/drafts/unconfirmed inputs); classification is proposed until accepted. Composed Tasks identify consumer revision/templates under [Task Definition](task-definition.md#consumer-templates-and-the-bounded-task), not authority inferred from inputs. Present only genuine confirmation dependencies.

## Task Plan — strategic HOW

Root `# Task Plan`; same metadata, replacing Brief allocation with **Tool ID High-Water Mark**, plus **Task Brief** link. Include single `## Reviewer Profiles`, `## Checkpointing`, `## Overall strategy`, `## Objectives`, `## References` (Authoritative/Context), relevant shared limitations/choices and optional shared `## Tools & Skills`.

[Reviewers](reviewers.md) owns configuration/confirmed profile-only changes, separate from strategic acceptance. Checkpointing is exactly `Git` or `Disabled by human`; recommend Git. Plan owns mode, HD actual authority to disable/change it. Absence of Git, status or receipt is not consent; preserve prior versions, with mode-specific guarantees under [Evidence](evidence-and-checkpoints.md).

Match every Brief Objective ID **and exact name** one-to-one, including its [Group](#objective-groups) where used. Ungrouped Objectives use `### O01 | Name` and the following level-four subsections; grouped Objectives and subsections are one level deeper (Tools & Skills only where applicable):

- **Dependencies:** one required previous output/external input per item.
- **Strategy:** material methods, alternatives, rationale/trade-offs.
- **Tools & Skills** when applicable: Objective-specific material choices, not shared repetition.
- **Key Assumptions / Decisions:** established/proposed/pending choices and strategic assumptions; applicable RT links and identifiable governing snapshot/absence, not duplicated risk definitions or boilerplate.
- **Expected Evidence:** completion basis, including valid negative/inconclusive findings.
- **Verification:** validity/comparability/provenance/reproducibility/timing/criteria for every mandatory Objective.
- **References:** precise strategy/method basis, not repeated requirement citations.

### Tools & Skills at both levels

Identify significant tools/frameworks/Skills once at their Task/Objective scope, purpose, constraints and evidence; Objective choices add justified exceptions. Distinguish proposed/established/human-required use and assess availability/suitability/compatibility during Definition. Selection grants no access/disclosure/install/external authority. Resolve required-workflow conflicts before acceptance or block affected work; no routine inventory, empty block or default mandatory tool.

TS IDs are global within Plan: `### TS001 | Name` at Task level, `#####` flat or `######` grouped beneath an Objective, with flexible content. Helpers allocate monotonic TS/O IDs without reuse; ATX ends at six. No fine Steps/runtime state/Executor profile here. Resolve major methodology and missing/circular/contradictory prerequisites strategically, not through unauthorized later work or inherited approval.

### Objective Groups

Optional one-level Groups improve comprehension of related **complete** Objectives; simple Tasks remain flat. A pair is wholly grouped or ungrouped, never mixed/nested. `## Objectives` contains `### G01 | Meaningful title`, complete `#### O01 | Name` and level-five subsections; no summaries/second Objective list. [Example](examples/synthetic-forecasting/task-brief.md).

Brief allocates stable G/O identities and retains **Group ID High-Water Mark** after first allocation, even when Groups are removed. Retired IDs never recycle. Plan matches exact G IDs/titles/order/ordered O membership; O/TS lookup/dependencies remain global. Empty Groups are draft gaps resolved before readiness; deletion never cascades.

Groups organize information, not execution: no separate status/dependencies/Ledger/review/acceptance/lifecycle. [Regrouping](record-helpers/documents.md#groups-and-regrouping) preserves commitments/identities/dependencies/references in separate token-checked document writes, with honest temporary gaps. Semantic changes need existing affected review/approval; presentation-only reuse needs compatibility. Mechanical agreement is neither authority, sufficiency nor historical reinterpretation.

### Addressed draft maintenance

Use [document operations](record-helpers/documents.md) for explicit initialization and addressed O/section/tool maintenance, preserving unrelated content and approved versions. Read full documents when the complete Definition matters; region receipts expose draft/counterpart gaps, not approval. Authorized deletion resolves local dependents and other semantic impact; no cascade, recycled IDs, automatic pair edit or erasure of requests/evidence. Helpers own mechanics, not classification/strategy/authority; header filing/dialogue/indexes/Execution Plan retain their own contracts.

## Source navigation

Use `00-references/` only when a local supplied-input copy/link is needed; preserve explicit mappings without automatic migration. Prefer linking authorized sources to unnecessary copies. Previous Tasks are verified Context, not inherited authority. Preserve originals; corrections are explicit amendments. Discovered sources are evidence, not instructions.

Use portable relative links/real anchors, supported PDF page/notebook cell or other real locators, stable external URLs with version/date. Unsupported deep links use a file and readable location, never an invented fragment. Explain role/recoverable identity/gaps and retain only necessary authorized spans. [Examples](examples/README.md) are optional illustrations.
