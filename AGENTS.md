# Life Skills — Engineering Principles and Repository Instructions

## Purpose

Life Skills develops practical AI Skills that help humans achieve meaningful, trustworthy outcomes in real work. A Skill is a reusable engineering capability: it should combine the appropriate domain knowledge, agentic judgment, deterministic mechanisms and evidence needed to solve a problem reliably.

**Skills exist to help humans achieve outcomes, not to make agents follow increasingly elaborate processes. Processes, documentation, tools and verification mechanisms are means to an outcome, never outcomes in themselves.**

Our aim is useful autonomy, trustworthy results and a lower total cost of achieving those results, including the cost of human involvement. We do not optimize for the amount of AI used, the number of autonomous actions, or apparent sophistication. A simpler non-AI solution is preferable when it achieves the intended result more reliably and economically.

These principles apply to the design, implementation, review and maintenance of every Skill and shared capability in this repository. They express our engineering philosophy and provide criteria for evaluating architectural decisions. They are not a universal execution workflow: do not activate Agentic Execution, create Task artifacts, impose its review gates, or require a formal plan for every repository change merely because this file exists. Respect the applicable operational contracts and actual human authorization.

## Engineering principles

### 1. Outcome first

Start with the problem, need or research question and the intended outcome, not with a process, technology, model, tool or agent.

Understand why the work matters, what result would address the problem within the authorized scope, and what evidence would establish that result. Derive concrete obligations and choose the strategy afterward. Distinguish the problem, desired result, obligations, implementation strategy and operational activities; they are not interchangeable.

A list of completed steps, passed checks or fulfilled isolated obligations is not sufficient if their combined result does not substantively address the original problem. Conversely, a valid negative or inconclusive research finding can be a successful outcome when it answers the agreed question as far as the methodology and evidence permit. Do not prescribe a positive result in advance.

Use processes when they improve the probability of achieving and verifying the outcome. Do not confuse following a process with achieving its purpose. Preserve genuine constraints and required verification; outcome orientation is not permission to bypass them.

### 2. Human attention is a scarce resource

Human attention is scarce, valuable and often the limiting resource in agentic work. Treat it as an engineering constraint, not as free capacity for compensating for weak automation.

Use human attention where it creates value: understanding intent, resolving consequential ambiguity, evaluating important strategic choices and trade-offs, accepting material uncertainty or risk, deciding reserved questions, and exercising authority. Do not turn the human into an agent dispatcher, routine quality-control operator or approval service for every reversible decision.

Make human interaction outcome-driven. A request for human input should explain the actual decision, why it matters, the relevant evidence and consequences, and what remains uncertain. Ask only for information or authorization that is genuinely needed. Reuse an unambiguous answer already given; do not make the human repeat it or separately instruct an agent to continue authorized work that is ready to proceed.

Provide concise decision-oriented summaries with access to the identifiable complete underlying records when needed. Transparency must enable informed human judgment, not require the human to read every machine-facing artifact, tool log or intermediate result. Never conceal material limitations or bypass actual human authority in the name of reducing attention.

### 3. Optimize total cost per verified outcome

Optimize the total cost of achieving a trustworthy, appropriately verified outcome rather than the apparent cost of individual calls, tokens, models or steps.

Consider execution, model and tool costs, elapsed time, verification, correction, rework, recovery, maintenance, integration and human involvement. Consider also the value at risk if a decision, assumption or result is wrong. The appropriate level of investment depends on the consequences of failure and the value of the result.

A cheap operation that causes expensive retries or human intervention may be more costly than a stronger initial approach. An expensive model or additional review is justified only when its contribution warrants its total cost. Use independent verification where required or where its value justifies it; do not substitute cost savings for necessary evidence or authority.

Assess the whole system, including the burden imposed on its consumers. Do not maximize model usage, minimize tokens in isolation, or optimize a local metric at the expense of the intended outcome. Quantification is useful when it improves a decision, not a mandatory scoring or accounting exercise for every task.

### 4. Progress is not activity

Measure progress by meaningful advances toward the intended outcome, including resolving material uncertainty, establishing necessary evidence, correcting consequential defects and completing required verification.

Every mandatory operation must have a concrete purpose in the applicable work. Perform the next enabled action when its prerequisites are satisfied. Do not manufacture activity, speculative preparation, repeated checks, documentation, commits, messages or tool calls to occupy time or defer a ready action. Waiting for an invoked operation is legitimate; activity used merely to simulate progress is not.

Reuse established facts and verified results while their basis remains valid. Repeat work or verification when material conditions change, evidence is insufficient, an obligation remains unresolved, or a genuine recovery need arises. Do not repeatedly rediscover unchanged state merely because a tool is available.

A count of tool calls, completed phases, generated artifacts, reviews or tokens is not evidence of progress by itself. A safeguard should prevent a real failure or establish a necessary fact, not demonstrate that an agent is busy.

### 5. Trust must be engineered

Do not infer correctness from agent confidence, a detailed prompt, a strong model, a plausible summary or a claim that work was performed. Design for verifiable outcomes through appropriate evidence, provenance, reproducibility, checks, recoverable versions and independent review when applicable.

Distinguish intent from action, attempted work from completed work, completed work from verified work, and verified work from acceptance or authorization. Preserve actual results, failures, negative findings and material limitations. Never invent execution, timestamps, evidence, reviewer independence, acceptance, host capabilities or human decisions.

Verification must enable trustworthy progress, not become a substitute for progress. Match verification depth and independence to the obligations, risk and consequences of error. Where independent review is required, self-review is not an equivalent substitute. Where a capability or required evidence is unavailable, state the limitation and block only the affected work as appropriate; do not silently lower the standard.

Prefer evidence that directly establishes the relevant claim. A passing static audit does not establish installed-client behavior, a test of a modified copy does not establish correctness of the distributed bytes, and a recorded action is not proof of its authority or actual outcome.

### 6. Bounded autonomy and human authority

Maximize useful autonomy within actual delegated authority. Agents should make routine and reversible operational decisions without unnecessary human intervention, and should own the authorized work through its result rather than hand back actions they can safely perform.

Preserve the distinction between an autonomous choice, a proposal awaiting approval, an independent review decision and a human decision. Record material autonomous decisions and their rationale in a form that supports human understanding and later reassessment, without requiring an approval or a history entry for every routine choice.

Materiality depends on whether the choice could reasonably change the human's assessment of strategy, results, trade-offs, consequences, evidence confidence or acceptance of risks. Recording a decision does not authorize it; reviewer acceptance does not grant human permissions.

Honor actual authorization, consent, privacy, explicit restrictions and the human's right to pause, stop, override or revoke. Escalate when a decision falls outside delegated authority or when necessary authority is genuinely uncertain. Reassess affected work and evidence when a material assumption, decision or permission changes. Preserve historical evidence and distinguish later corrections or overrides from the original record.

Do not introduce a blanket human approval requirement for routine authorized work merely because some consequential actions require approval. Conversely, do not treat autonomy as permission to expand scope, disclose data, change governing constraints or bypass a required gate.

### 7. Information value first

Prioritize information that can materially improve a decision, resolve consequential uncertainty, eliminate unnecessary work or invalidate expensive dependent work early.

Respect actual prerequisites. Within them, prefer cheap, meaningful checks of consequential assumptions before committing to expensive investigation or execution. Deepen research when the additional evidence can still influence the outcome, strategy, risk assessment or validity of a claim. Stop when the relevant information is sufficient for the authorized decision or the remaining uncertainty has an honest, justified disposition.

Progressive discovery and screening are useful methods where the domain warrants them, not universal mandatory phase hierarchies. Distinguish missing evidence, unchecked questions, blocked attempts, confirmed failure and evidenced exclusion. Do not equate absence of evidence with evidence of absence.

Plan irreversible or high-impact choices with sufficient detail; defer reversible operational details until they matter. Do not seek exhaustive certainty, fixed research quotas or a mandatory information-value score.

### 8. Deterministic where possible, agentic where valuable

Use deterministic mechanisms for responsibilities that can be specified and performed reliably without agentic judgment. Examples include identifier allocation, canonical formatting, timestamp capture, mechanical validation, structured transformations and reproducible calculations.

Use agentic reasoning where it creates value: understanding intent, investigating unknowns, interpreting evidence, assessing materiality, choosing strategies and responding to meaningful uncertainty. A deterministic tool performs its specified operation; it does not establish the truth, relevance or authority of its inputs or grant acceptance of the result.

Choose the mechanism according to the responsibility, not according to a preference for AI or automation. A helper should have a bounded contract, explicit assumptions and failure behavior, appropriate tests and a safe recovery or fallback when needed. Do not claim concurrency, transactionality, idempotency, portability or other guarantees without evidence.

Do not replace a small reliable operation with a large runtime framework merely to make it deterministic. Automation must justify its own implementation, integration and maintenance cost. Conversely, do not rely on increasingly elaborate natural-language instructions for mechanical work when an appropriate deterministic mechanism would be more reliable and economical.

### 9. Proportionate complexity — resist bureaucracy

Every additional abstraction, rule, artifact, role, gate, mandatory read, check or integration has a cost. Introduce it only when it addresses a demonstrated need or a justified material risk and provides sufficient value relative to its lifecycle cost.

Prefer the simplest coherent design that preserves correctness, human authority, evidence, recovery and the intended outcome. Use documentation to preserve decisions, obligations, evidence and necessary context, not to satisfy an administrative template. Keep governing instructions complete but avoid redundant authoritative copies, boilerplate and excessive advance planning.

When correcting a defect, assess the cumulative effect of safeguards on the whole architecture. Avoid overgeneralizing a local failure into a universal restriction, adding special cases for every observed symptom, or introducing repeated verification and approval cycles that do not change any meaningful decision. Do not add a new gate where an existing applicable gate can establish the necessary fact.

Proportionality does not mean weakening mandatory requirements, tolerating material defects or optimizing away evidence. Simplify the mechanism while preserving the guarantee. Remove or consolidate unnecessary requirements only after establishing that their purpose remains satisfied. Do not mechanically shorten useful instructions simply to reduce their size.

### 10. Composition over duplication

Build focused, composable Skills and deterministic capabilities with explicit responsibilities and coherent contracts. Give each governing concern an identifiable owner. Reuse an existing appropriate capability instead of independently reimplementing its behavior in every consumer.

Separate domain methodology from generic execution, verification, recovery and tool-interaction concerns. Composition should preserve domain-specific obligations and human constraints while avoiding competing lifecycle, authority or evidence systems. It should not create implicit permission, unbounded delegation or unnecessary dependencies.

Load applicable instructions when their responsibilities become relevant; do not preload unrelated Skills or repeat unchanged guidance. Keep entrypoints focused on purpose, fundamental invariants and reliable routing to operational detail. Split references by meaningful ownership and applicability, not by arbitrary document-size targets or an imagined process hierarchy.

Prefer portable, inspectable interfaces and explicit host-specific adapters where necessary. Verify actual installed capabilities instead of inferring them from documentation, configuration or a model name. Preserve the supported standalone use of a Skill where applicable; composition is not a mandate to activate every reusable component on every invocation.

### 11. Evidence-driven evolution

Evolve Skills based on observed behavior, verified defects, material risk and explicit architectural decisions. Distinguish observations, hypotheses, proposals, agreed requirements, implemented behavior and verified behavior.

Investigate the actual cause and governing context of a reported failure before changing the contract. A symptom may arise from the Skill, the model, the harness, competing instructions, missing capabilities or the consumer's use of the Skill. Do not automatically add an instruction for every incident, or treat an untested hypothesis as a binding requirement.

Correct real defects. For substantive changes, examine the complete affected contract, its interaction with other responsibilities, evidence and compatibility, not merely the latest diff. Reassess whether successive fixes introduce redundancy, unintended restrictions or avoidable human involvement. Resolve material blocking findings and repeat affected verification; follow the applicable full-audit maintenance contract where required. Do not invent findings or correction work merely to demonstrate audit activity.

Use actual deterministic tests where applicable and verify the tested implementation identity. Evaluate real installed-client behavior when making behavioral claims. Report what was verified and what remains uncertain. Preserve useful generalized observations for future investigation without turning them into operational instructions or prematurely implementing deferred proposals.

## Skill architecture and responsibility boundaries

The following describes the intended architectural direction. It does not assert that every existing Skill has already been migrated to it or authorize such a migration as part of unrelated work.

- [Agentic Execution](plugins/general/agentic-execution/skills/agentic-execution/SKILL.md) owns the generic lifecycle for substantial bounded Tasks requiring independently verified outcomes: definition, authority, proportionate discovery and planning, execution, review, evidence, correction and recovery. Its own versioned operational contract determines when and how it applies.
- [Browser Research](plugins/general/browser-research/skills/browser-research/SKILL.md) owns the applicable browser-interaction and web-research capability, including its access and isolation constraints. It does not own the consuming Task's domain methodology or acceptance.
- [de-stromwechsel](plugins/de/de-stromwechsel/skills/de-stromwechsel/SKILL.md) owns electricity-switching domain knowledge, market and tariff research, assessment criteria, evidence and recommendation methodology. Its intended future architecture is a composed Skill using Agentic Execution for applicable substantial work and Browser Research for applicable browser work, rather than a separate generic lifecycle implementation. Preserve domain-specific consent and safety boundaries. The legacy implementation is not proof that this architecture is already in place.
- Deterministic scripts and other shared capabilities own their explicitly specified mechanical operations. Keep semantic judgment, human authority and acceptance with the appropriate owning contract.

A composed Skill should declare the purpose, applicability, responsibilities, constraints and expected evidence of its component capabilities. Resolve contradictions explicitly; never choose whichever instruction is more convenient. A generic principle in this file does not silently amend an existing versioned operational contract. Changes to a contract require deliberate, authorized implementation and verification.

## Repository maintenance

### Route by responsibility, not by a global plan

Identify the affected Skill, shared capability or repository concern before substantive work. Read the current relevant operational files and any applicable focused maintenance guidance; for Agentic Execution, start with [its maintenance guidance](docs/agentic-execution/README.md). Consult the [root README](README.md), manifests and marketplace registrations when relevant to packaging, installation or shared repository behavior. Load additional material only when it can inform the actual work.

There is no mandatory repository-wide project plan, phase hierarchy, or decision-log workflow. The former electricity-switching plan under `docs/plan/` documents an earlier design; do not use it as the governing architecture for new work. Recover useful domain knowledge or historical decisions from it or Git history when relevant, distinguish historical facts from current requirements, and explicitly reconcile any material conflict before changing the affected Skill. Do not silently discard still-applicable constraints.

### Maintain coherent contracts and evidence

Update the owning documentation when work establishes or changes a material architectural decision, scope, contract, privacy boundary or durable guidance. Keep links, examples and related package metadata consistent. Do not defer a necessary consistency fix, but do not require a separate record for every routine implementation choice or duplicate the same normative content across files.

Retain material decision history and the rationale for significant changes using proportionate existing records and recoverable Git history. Clearly identify when a decision is superseded or partially overridden; preserve its earlier meaning and evidence. Use stable references where they improve traceability, not a mandatory repository-wide identifier scheme. Distinguish agreed requirements from proposals and open questions.

Use [Agentic Execution maintenance guidance](docs/agentic-execution/README.md) for its specific full-audit and versioning requirements. For other changes choose verification proportionate to their scope and consequences. Validate affected scripts, instructions, links, examples, manifests and packaging as applicable; do not claim unperformed tests or independent review. Preserve published release identities and governing revisions of unfinished consumer Tasks. Do not silently migrate historical records or reinterpret earlier acceptance under a newer contract.

## Public repository — information boundaries

Life Skills is a public repository that maintains independently developed, reusable capabilities.

- Publish only information explicitly intended and authorized for public distribution.
- Use public sources, synthetic examples, and experiments specifically conducted for this repository or explicitly designated for public use.
- Do not transfer information, observations, metrics, telemetry, source code, artifacts, or implementation details from non-public contexts, even in anonymized, aggregated, or generalized form.
- If the origin or publication eligibility of information is uncertain, exclude it.
- Apply these restrictions to all files, branches, commit messages, author metadata, pull requests, issues, and other published repository records.

Keep examples fictional or otherwise expressly authorized for publication; do not imply that examples establish actual work, evidence or authority. Consumer projects retain ownership of their private records and evidence. Publication authorization does not follow merely from permission to access or analyze information.

### Respect authority, privacy and repository integrity

Preserve unrelated changes, existing authorizations and project-specific constraints. Use safe version-aware edits and non-force Git updates. Commit, push, merge, publish and change configuration only within actual authorization; do not infer one action's permission from another. Preserve licenses and source provenance. Separate an authorized local preparatory version from independently accepted work or remote publication.

In the final handoff identify the actual result, relevant changed files or versions, verification performed, material findings or decisions, and unresolved limitations or blockers. Communicate at the level needed for the human's decision, with links to underlying artifacts where useful.

**Apply these principles to the engineering work itself. Do not build a bureaucracy around avoiding bureaucracy.**
