# Task artifact contracts

Use readable Markdown and project-local conventions. This is a suggested mapping, not a universal physical layout. Keep logical roles distinct; record any authorized alternative mapping once. Use the project's authority rules and preserve authorized source inputs and faithfully recorded human intent. [Record helpers](record-helpers.md) owns supported mechanical operations and exceptional recovery; ordinary supported mutations use those helpers, not manual rewrites.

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
  05-results/published/
  99-observability/           # optional, non-governing diagnostic records
    observations.md
```

Optional [Observations](observability.md) are diagnostic, created only when enabled and useful; they are not authoritative Task records or required artifacts.

[Reviewer workspaces](reviewer-workspaces.md) owns the common all-role naming, mandatory Review Ledger, retention and write boundaries. The displayed Batch is illustrative, not a requirement to precreate a workspace tree. Reviewer recovery state is distinct from immutable submitted content and original responses; no universal Git inclusion/exclusion is implied.

Create files/directories only when needed. [Start and resume](start-and-resume.md#skill-identity-and-continuity) owns ordered HD/Ledger/AD bootstrap before D00, runtime/Skill identity and recorded mappings; [Adoption](recovery/adoption.md) owns authorized historical changes. [Risk Tripwires](risk-tripwires.md) is created only for material actionable risks, not an empty register. Their linked owners define record semantics; [Record helpers](record-helpers.md) owns ordinary mechanics and receipts. Apply [Timestamp policy](timestamp-policy.md) to actual events and [Evidence](evidence-and-checkpoints.md) to governing versions; status/time labels alone are not substantive authority.

Before storing requests, dialogue, evidence or other records, establish authorized storage and later commit/share boundaries for their sensitivity. Keep necessary, authorized restricted source evidence in private storage with recoverable access-controlled references; apply the recording policy below before retaining any human-derived content. Do not retain credentials or unrelated personal data for completeness. Missing necessary storage or Reviewer access blocks affected work. `published/` names a result area, not permission for external publication.

## Information ownership

Brief owns the problem, outcome and obligations; Plan owns strategy and planned verification; Execution Plan owns operational execution status after launch. Ledger Events own actual historical transitions; its Pointer owns concise current navigation. Human Decisions owns authority, Agentic Decisions owns material autonomous rationale/dispositions, and Risk Tripwires owns risk definitions. Each new review round has one Reviewer-authored original response and acceptance scope under [Review protocol](review-protocol.md); the Executor records pending intent, invocation facts and later dispositions in the Ledger, not a second envelope or edits to the original. Evidence owns results. Context indexes are navigation, not synchronized runtime dashboards. Historical Discovery reports remain as-of their actual work.

Reference an owning fact instead of maintaining its current narrative in several artifacts. A transition may need a real operational-status change and a distinct historical event; it does not require rewriting strategic documents, indexes and prior reports merely to repeat the phase or review decision. Correct genuine inaccuracies and broken necessary navigation explicitly, preserving reviewed history.

Reviewer owns its assigned Review Ledger/authorized workspace artifacts and new original, not the Task Ledger. Executor owns workspace allocation, invocation/completion/replacement/disposition and gates, never independent Review Events or findings. The recovery Pointer navigates Reviewer work; append-only Review Events preserve material checks/evidence and unresolved issues without duplicating Task lifecycle or becoming a second review response.

## Proportionate documentation

Record only detail necessary to preserve intent, strategic decisions, constraints, obligations, material uncertainties, dependencies, source identity and verifiability. Defer reversible operational details until the appropriate execution horizon; avoid duplicating authoritative content, boilerplate and detail without decision or evidence value. Keep complete required sections and substantive commitments, not abbreviated substitutes for governing documents. Human-facing messages may use progressive disclosure with access to full records.

## Human Intent, Language and Recording Policy

Apply to all newly authored Task artifacts, for Executor and Reviewer alike: Request and dialogue, Human Decisions, Agentic Decisions, Task Ledger and pointers, Review Ledgers and responses, plans, risks, context documents, observations, findings, evidence summaries, results and any other persistent Task records.

- Faithfully preserve the human's intent, requirements, decisions, constraints, rationale and material factual claims; do not require verbatim reproduction. Normalization must not change meaning, authority, scope, certainty or consequences, invent a decision or present an unverified claim as fact.
- Write authored natural-language content in the language of the human's request by default. Honor explicit language instructions within their stated scope: a Task-level instruction remains effective until changed, and a narrower override does not change it. For autonomous work and independent review, use the applicable Task language. Preserve required structural headings, field names, technical identifiers, code and exact evidence identities.
- Use neutral, professional, fact-based wording. Omit profanity, emotional expressions, disparaging remarks and personal judgments about people from every authored record. Preserve the underlying material findings, evidence, technical facts, consequences and any material urgency or priority, distinguishing verified facts from reported observations, assumptions and unresolved claims.
- Honor explicit non-recording, private/off-record and artifact-exclusion instructions throughout the Task. Do not persist excluded content anywhere in Task artifacts, including private companion files, quotes, summaries, metadata or indirect references that disclose it. Apply the instruction without recording the excluded content itself. If an exclusion prevents preserving necessary authority or evidence, honor it immediately, block affected reliance and resolve the dependency with the human without disclosing the excluded content. Neither mandatory records nor evidence preservation overrides this restriction.
- Preserve authorized source evidence, technical literals, existing historical records and actual independent review originals without rewriting them. Exact quotations in newly authored records are appropriate only when authorized and materially necessary or explicitly requested, subject to the exclusion and neutral-recording rules above. Do not copy raw human dialogue as evidence merely to bypass this policy.

The author owns semantic normalization before supplying content to deterministic helpers. Helpers preserve the authorized supplied text and record structure; they do not interpret intent or sanitize prose. The policy does not itself erase existing records, alter supplied evidence, authorize retention of excluded content or guarantee confidentiality in the host's conversation history.

## Request and material dialogue

Preserve the initial request faithfully in request.md under the [recording policy](#human-intent-language-and-recording-policy), with source provenance and authorized work areas. Append material two-way exchanges throughout definition, execution and re-entry: speaker, order/time if known, faithful substance of the Executor question/proposal and concise user-facing rationale, and human answer/correction. Capture promptly; label uncertainty or unavailable history rather than reconstructing exact wording. Retain necessary authorized restricted source evidence via access-controlled references only where permitted; do not retain excluded content in any form. Omit routine status, raw logs, tool calls and private reasoning. A decision/approval is authoritative in Human Decisions; link it rather than duplicating decision state. Reviewers read relevant permitted records and source artifacts, not the whole conversation. Existing alternate mapping is fine if recorded; no new transcript file required.

## Task Brief — WHAT / WHY

Human-readable structure (the three required level-two sections below follow the header in the stated order):

- Root `# Task Brief`; leading metadata list: **Task**, **Title**, **Status**, **Created**, **Last Updated**, **Objective ID High-Water Mark**. Status is Draft/Approved/Accepted under policy or explicit revision status, never authority by itself. Created is fixed full UTC or explicit `unknown`; init captures current creation time. Helpers maintain Last Updated and the monotonic high-water mark on actual content edits; a no-op preserves status/time. Real content edits produce Draft; actual acceptance is filed under Human Decisions and review evidence, with informational header changes only from that evidence.
- A separate required level-two Markdown section: `## Task`, `## Problem`, `## Research Question` or `## Hypothesis` (choose the applicable framing). State what needs to be addressed and why.
- `## Intended Outcome`: a separate required level-two section stating the desired result at an appropriate abstraction (no assumed positive scientific finding). Problem/framing states why the Task exists; Intended Outcome states the result; Objectives collectively operationalize it as concrete obligations. Outcome must be clear enough to assess the combined Objectives, not duplicate their detail. Assess coverage of the original Problem by Outcome and Objectives together within authorized scope. Do not combine it with the preceding section.
- `## Objectives`: a separate required level-two section following Intended Outcome. `### O01 | Name` etc., with `#### Obligation`, `#### Dependencies`, then `#### References`. Obligation states the human-level commitment. Dependencies are list items, one required input per item: start with its O-ID for a local dependency or `External:` for an outside reference; say `None.` when none. References identify source, precise locator and why it establishes the requirement.
- Shared scope, exclusions and constraints; Objective-specific exceptions beside that Objective. Preserve any human-required use of particular Tools or Skills as an applicable constraint, not merely a suggested method.
- `## References` source register: `### Authoritative` (human-designated governing sources/amendments, precedence/conflicts) and `### Context` (prior results, drafts and unconfirmed material). Draft classification is proposed until accepted. For a composed Task identify the consumer Skill revision and applicable templates ([Task Definition](task-definition.md#consumer-templates-and-the-bounded-task)); they are inputs, not authority by themselves.
- Genuine decisions requiring confirmation only.

## Task Plan — strategic HOW

Root `# Task Plan`; same metadata except **Tool ID High-Water Mark** replaces the Brief allocation field, plus **Task Brief** linking the corresponding document. Include a single `## Reviewer Profiles` section per [Reviewers](reviewers.md), a required `## Checkpointing` section, `## Overall strategy`, an optional `## Tools & Skills` section for shared or cross-cutting choices, `## Objectives`, shared decisions/limitations, `## References` with Authoritative/Context subsections, and real pending choices as relevant.

Reviewer Profiles is runtime configuration co-located in Plan, not strategic definition content. Its confirmed profile-only changes preserve unchanged strategic acceptance under Reviewers; status preservation by a helper is mechanical, not authorization or evidence of model support.

Checkpointing contains exactly `Git` or `Disabled by human`. Recommend Git; absence of a repository does not select Disabled automatically. Disabling or changing mode requires an actual human decision in Human Decisions, not a helper receipt or a Plan label alone. Plan owns the current mode; Human Decisions owns its authority. Preserve prior versions and decisions rather than silently migrating historical Tasks. [Evidence](evidence-and-checkpoints.md) owns the mode-specific preservation and recovery guarantees.

Match every top-level Brief Objective ID **and exact name** one-to-one using `### O01 | Name`. Each Objective contains the following level-four subsections (Tools & Skills only where applicable):

- **Dependencies:** required previous Objective outputs/external inputs, one per item.
- **Strategy:** essential methods, alternatives, rationale and trade-offs.
- **Tools & Skills** (where applicable): material choices specific to this Objective, not repetitions of applicable Task-level choices.
- **Key Assumptions / Decisions:** established vs proposed vs pending material choices. Reference applicable RT IDs in [Risk Tripwires](risk-tripwires.md), which owns actionable risk definitions, triggers and responses. Keep strategic assumptions and authorized choices here; identify the governing risk snapshot alongside this Plan when relevant. No generic boilerplate.
- **Expected Evidence:** what output, finding or record demonstrates completion, including valid negative/inconclusive findings.
- **Verification:** how to verify the evidence (validity, comparability, provenance, reproducibility, timing or relevant criteria); never omit the basis for any mandatory Objective.
- **References:** precise sources supporting strategy or method, not merely a repeated requirement citation.

### Tools & Skills at both levels

Explicitly identify strategically significant tools, frameworks and additional Skills in the applicable block. State each one's purpose, applicable Objectives or activity scope (Task-level does not necessarily mean every activity), and material constraints, outputs or evidence implications where relevant. Objective-level choices supplement shared choices; identify any justified exception explicitly and resolve conflicts before acceptance. Omit empty blocks and avoid listing routine commands, interchangeable utilities or every library. Distinguish proposed choices from established or human-required ones; assess availability, suitability and compatibility proportionately during Definition. Selection does not itself grant access, disclosure, installation, external-action or other permissions. Apply additional Skills only within their accepted scope, project rules, human authority and this lifecycle's Single Focus, independent review and checkpoint requirements. If a workflow cannot be applied compatibly, resolve the conflict or block affected work; do not bypass either a human requirement or a lifecycle gate. Preserve required workflows and their evidence without duplicating external artifacts; reference them from existing Task records. No particular tool or additional Skill is mandatory by default.

Each Plan tool choice has a document-local identity: `### TS001 | Name` beneath Task-level Tools & Skills, or `##### TS002 | Name` beneath an Objective's `#### Tools & Skills`. Purpose, scope and constraints remain flexible Markdown. Helpers allocate IDs from the Plan high-water mark; deleting choices does not recycle IDs.

Omit empty boilerplate; explain no dependencies/check separately applicable where useful. Allocate stable O-IDs monotonically; never recycle retired IDs. Resolve contradictory, circular or missing strategic prerequisites. Do not silently add Objectives, import past decisions as binding or defer major methodology to the Execution Plan. No fine-grained steps, runtime state or Executor profile in Task Plan.

### Addressed draft maintenance

Initialize individual documents explicitly and maintain Objectives, content/source sections and Plan tool choices through [Brief and Plan edits](record-helpers/documents.md). Use full-document reads when the whole definition matters; addressed reads return semantic regions and update bases, not an abbreviated governing document. Preserve unrelated content and recoverable approved versions. Partial drafts are legitimate during Definition: receipts expose missing required content and known counterpart ID/name gaps, never approval or final completeness.

Objective deletion is supported when actual scope authority and approval-impact rules permit it. Resolve declared local dependents first; no cascading, renumbering, automatic counterpart edit or erasure of preserved requests/evidence. Independently assess other semantic references and governing impact. Brief allocates O-IDs; Plan uses the matching Brief identities/names. Source register and consumer-specific sections may be addressed without rewriting the document. Helpers maintain mechanics; source classification, scope and strategic judgments remain with the Executor/human. Header filing, material dialogue, indexes and Execution Plan edits remain under their owning contracts, not general document CRUD.

## Source navigation

Task-wide supplied inputs use Task-root `00-references/` by default when a local copy/link is needed. Existing explicit human/project mappings remain authoritative; do not migrate `01-task/references/` or other established locations automatically. Link an existing authorized source instead of copying it merely to fill the layout. Reuse relevant previous Tasks as identified Context sources, not inherited decisions or authority, and verify claims proportionately before reliance. Storage, sensitivity and access rules above still apply.

Preserve human references or link their authoritative location; corrections are explicit amendments, never edits to the original source. Discovered sources are evidence/context, not automatic instructions. Use local relative links and actual heading anchors; for PDF use supported page fragments or page locators, for notebooks use supported cell/section links or cell number/ID, for other artifacts use precise format-appropriate locators. External sources use stable URLs with date/version as relevant. If a deep link is unsupported, use file link and human-readable location; never invent one. A reference explains its role. Use only material spans, not unnecessary copies. Sources need recoverable identity; if unavailable, label the gap. [Examples](examples/README.md) are optional illustrations.
