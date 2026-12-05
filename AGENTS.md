# Life Skills — Engineering Principles and Repository Instructions

## Purpose

Life Skills develops practical, reusable AI Skills that help humans achieve meaningful, trustworthy outcomes. Combine domain knowledge, agentic judgment, deterministic mechanisms and evidence as the work requires.

**Skills exist to help humans achieve outcomes, not to make agents follow increasingly elaborate processes.**

These principles guide the design, implementation, review and maintenance of every Skill and shared capability. They are not a universal execution workflow: apply the relevant operational contract and actual human authorization. Ordinary repository maintenance does not require activating Agentic Execution, creating its Task artifacts, or imposing its gates or a formal plan.

## Engineering principles

### 1. Outcome first

Start with the problem or research question, the intended outcome and the evidence needed to establish it. Derive obligations and choose strategy, tools and activities accordingly; keep these concepts distinct. Assess whether the combined result addresses the original problem within authorized scope, not merely whether individual steps pass. A valid negative or inconclusive research finding can be a successful outcome.

### 2. Total cost and human attention

Optimize **Total Cost per Verified Outcome**, including execution, model and tool costs, elapsed time, verification, correction, recovery, rework, integration, maintenance and human involvement. Consider the value at risk and the burden on consumers. Choose the level of investment appropriate to the consequences of failure; a stronger model, an independent review or a simpler non-AI solution may be more economical overall. Quantify costs when doing so improves a decision.

Treat human attention as a scarce engineering resource. Seek human input for consequential ambiguity, strategic trade-offs, material uncertainty, reserved decisions and actual authorization. Explain the decision, relevant evidence, consequences and remaining uncertainty; reuse unambiguous answers and continue ready authorized work. Provide concise decision-oriented summaries with access to identifiable complete records.

### 3. Bounded autonomy and human authority

Own authorized work through its result. Make routine and reversible choices autonomously; escalate when required authority is missing or genuinely uncertain. Distinguish proposals, autonomous choices, independent review decisions and human decisions. Record material autonomous decisions and rationale when they can affect human assessment of strategy, results, trade-offs, evidence confidence or risk.

Honor actual consent, privacy, scope, reserved decisions, governing constraints and the human's right to pause, stop, override or revoke. A recorded choice or reviewer acceptance does not grant human permission. Reassess affected work and evidence when a material assumption, decision or authorization changes; preserve historical evidence and distinguish later dispositions.

### 4. Progress and information value

Perform the next enabled action when its prerequisites are satisfied. Measure progress by advances toward the outcome: meaningful work, consequential uncertainty resolved, evidence established, defects corrected and required verification completed. Reuse verified results while their basis remains valid; repeat work when changed conditions, insufficient evidence, unresolved obligations or a real recovery need justify it. Genuinely wait for pending operations rather than fill time with activity.

Within actual prerequisites, prioritize inexpensive checks that can invalidate costly dependent work or improve consequential decisions. Deepen investigation while the information can materially affect the outcome, strategy, risk or validity of a claim. Stop when the decision is adequately supported or residual uncertainty has a justified disposition. Distinguish unchecked, blocked, failed and evidenced exclusions; absence of evidence is not evidence of absence. Plan high-impact choices sufficiently and defer reversible details until needed.

### 5. Trust must be engineered

Establish claims through appropriate primary evidence, provenance, reproducibility, checks, recoverable versions and independent review. Match verification depth and independence to obligations and the consequences of error. Required independent review cannot be replaced by self-review. Preserve required evidence and gates; if a necessary capability or evidence is unavailable, state the limitation and block affected work.

Distinguish intent, attempts, completed work, verification, acceptance and authorization. Report actual results, failures, negative findings and material limitations. Never invent evidence, execution, timestamps, reviewer independence, host capabilities, acceptance or human decisions. Verify the identity of the implementation actually tested; distinguish static source checks from observed installed-client behavior.

### 6. Deterministic where possible, agentic where valuable

Use reliable deterministic mechanisms for mechanical responsibilities (e.g. identifiers, formatting, timestamps, validation and reproducible calculations) and agentic judgment for intent, investigation, strategy, interpretation and material uncertainty. Choose by responsibility and total cost, not preference for AI or automation.

Give helpers bounded contracts, explicit assumptions and failure behavior, applicable tests and safe recovery or fallback. A tool establishes its actual operation, not the truth, relevance or authority of its inputs. Establish claimed guarantees such as portability, concurrency or idempotency with evidence.

### 7. Proportionate complexity

Prefer the simplest coherent design that preserves the outcome, correctness, human authority, evidence and recovery. Each abstraction, rule, artifact, mandatory read, check, role or gate must address a demonstrated need or justified material risk and warrant its lifecycle cost. Reuse existing mechanisms; remove unnecessary capabilities or requirements when their purpose remains satisfied.

Prefer concise, positive instructions that describe the intended behavior and how to achieve it. Use prohibitions sparingly, where they provide meaningful additional protection. Keep instructions complete, with one authoritative owner per concern; preserve necessary decisions, obligations, evidence and context rather than boilerplate.

Assess the cumulative effects of fixes and safeguards. Address the actual failure without turning every local symptom into a universal restriction, exceptional workflow or extra gate. Simplify the mechanism while preserving the guarantee.

### 8. Composition over duplication

Build focused, composable Skills and shared capabilities with explicit responsibilities, applicability, constraints, interfaces and expected evidence. Separate domain methodology from generic execution, verification, recovery and tool interaction. Reuse an appropriate existing owner instead of creating competing lifecycle, authority or evidence systems.

Keep entrypoints focused on purpose, invariants and routing; load relevant instructions when needed and split references by responsibility and applicability. Prefer portable, inspectable interfaces and explicit host adapters when necessary. Verify actual installed capabilities. Preserve supported standalone use; composition itself does not grant permission or require activating unrelated components.

### 9. Evidence-driven evolution

Distinguish observations, hypotheses, proposals, approved requirements, implementation and verified behavior. Investigate actual causes in the governing context, including the Skill, model, harness, consumer and competing instructions, before changing the contract.

Correct established defects and assess the complete affected contract, including interactions, compatibility and cumulative complexity. Resolve material blocking findings and repeat affected verification, following applicable full-audit maintenance requirements. Preserve unresolved questions as proposals or eligible research records; implement only authorized scope.

## Skill architecture and responsibility boundaries

This is the intended architectural direction, not a claim that existing Skills have all migrated or authorization for unrelated migration.

- [Agentic Execution](plugins/general/agentic-execution/skills/agentic-execution/SKILL.md) owns the generic lifecycle for substantial bounded Tasks requiring independently verified outcomes: definition, authority, discovery, planning, execution, reviews, evidence, correction and recovery. Its versioned contract determines applicability.
- [Browser Research](plugins/general/browser-research/skills/browser-research/SKILL.md) owns applicable browser interaction and research capabilities, including access and isolation constraints.
- [de-stromwechsel](plugins/de/de-stromwechsel/skills/de-stromwechsel/SKILL.md) owns electricity-switching methodology, evidence and recommendations. Its intended future architecture composes Agentic Execution and Browser Research where applicable, preserving domain-specific consent and safety boundaries.
- Deterministic scripts and shared capabilities own their specified mechanical operations; semantic judgment, human authority and acceptance remain with the appropriate owning contract.

Resolve material conflicts explicitly. These principles do not silently amend a versioned operational contract; changes require deliberate authorization, implementation and verification.

## Repository maintenance

### Route by responsibility

Identify the affected responsibility and read its current operational files and focused maintenance guidance. For Agentic Execution use [its maintenance guidance](docs/agentic-execution/README.md), including full-audit and versioning requirements. Consult the [root README](README.md), manifests and marketplace registrations when relevant. Load additional material when it can inform the work.

There is no mandatory repository-wide project plan, phase hierarchy or decision-log workflow. The former electricity-switching plan under `docs/plan/` is historical, not governing architecture. Recover relevant domain knowledge and decisions from it or Git history; distinguish current requirements and reconcile material conflicts before changes.

### Maintain coherent contracts and evidence

Update the owning documentation for material changes to architecture, scope, contracts, privacy boundaries or durable guidance. Keep links, examples and package metadata consistent. Preserve significant decision rationale and supersession history in proportionate existing records and recoverable Git history; use stable references where useful.

Verify affected instructions, scripts, links, examples, manifests and packaging as applicable. Preserve published release identities and the governing versions and historical acceptance of unfinished and completed consumer Tasks. Adopt a new version for unfinished Tasks only under the applicable authorized adoption contract.

## Public repository — information boundaries

Life Skills is a public repository that maintains independently developed, reusable capabilities.

- Publish only information explicitly intended and authorized for public distribution.
- Use public sources, synthetic examples, and experiments specifically conducted for this repository or explicitly designated for public use.
- Do not transfer information, observations, metrics, telemetry, source code, artifacts, or implementation details from non-public contexts, even in anonymized, aggregated, or generalized form.
- If the origin or publication eligibility of information is uncertain, exclude it.
- Apply these restrictions to all files, branches, commit messages, author metadata, pull requests, issues, and other published repository records.

Keep examples fictional or otherwise expressly authorized for publication; do not imply that examples establish actual work, evidence or authority. Consumer projects retain ownership of their private records and evidence. Publication authorization does not follow merely from permission to access or analyze information.

### Respect authority, privacy and repository integrity

Preserve unrelated changes, existing authorizations and project-specific constraints. Use safe version-aware edits and non-force Git updates. Commit, push, merge, publish and change configuration only within actual authorization; permission for one does not imply another. Preserve licenses and source provenance. Distinguish local preparation, independent acceptance and remote publication.

In the final handoff identify the actual result, relevant changed files or versions, verification performed, material findings or decisions, and unresolved limitations or blockers, with links to underlying artifacts where useful.

**Apply these principles to the engineering work itself. Do not build a bureaucracy around avoiding bureaucracy.**

## Backward Compatibility and Legacy Code

Backward compatibility is not a default requirement. Maintain it only when explicitly required by the human or an applicable external contract.

When replacing an implementation:

- Remove superseded interfaces, implementations, compatibility layers, and obsolete tests.
- Preserve relevant regression coverage by transferring it to the current implementation.
- Prefer one canonical implementation over parallel legacy and current implementations.
- Do not introduce migration mechanisms or compatibility aliases without a concrete requirement.

Preserving historical evidence, published versions, and governing contracts does not require retaining obsolete implementations in the current codebase.

## Local Development Environment

Use the repository-local development environment when available.

- For Python, prefer the existing `.venv` and invoke its interpreter directly (`.venv/bin/python` on macOS/Linux, `.venv/Scripts/python.exe` on Windows).
- For Node.js, prefer repository-local dependencies and package scripts.
- Use an appropriate installed runtime if no local environment exists.
- Do not install dependencies, create or replace virtual environments, or modify global runtime configuration without authorization.
