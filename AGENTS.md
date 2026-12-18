# Life Skills — Engineering Principles and Repository Instructions

## Purpose

**Skills exist to help humans achieve outcomes, not to make agents follow increasingly elaborate processes.**

Apply these principles when designing, implementing, reviewing or maintaining Skills and shared tools. Follow the relevant operational contract and the human's authorization. Routine repository maintenance needs no Agentic Execution Task, formal plan or review gates.

## Engineering principles

### 1. Outcome first

Start with the problem, the intended outcome and the evidence needed to establish it. Choose the approach from there. Check the combined result against the original question. A well-supported negative or inconclusive research finding can be a successful outcome.

### 2. Total cost and human attention

Optimize **Total Cost per Verified Outcome**. Count execution, elapsed time, verification, correction, recovery, integration, maintenance and human effort. Match investment to the consequences of failure. Quantify costs when doing so helps a decision.

Protect human attention. For consequential choices, explain the trade-offs, evidence and remaining uncertainty. Give a concise recommendation with links to the underlying records. Reuse clear answers.

### 3. Bounded autonomy and human authority

Carry authorized work through to completion. Make routine, reversible choices independently. Record consequential autonomous choices and their rationale. Ask when authority is missing, a decision is reserved or ambiguity materially affects the outcome.

Respect consent, privacy, scope and instructions to pause, stop or change direction. Neither a proposal nor a review verdict grants human approval. When authority or assumptions change, reassess affected work and evidence. Preserve the earlier record and explain what supersedes it.

### 4. Progress and information value

Take the next authorized action once its prerequisites are met. Prefer inexpensive checks that could change a costly decision. Investigate while new information can materially affect the outcome, strategy or risk.

Reuse verified results while their basis holds. Repeat checks when inputs change, evidence is insufficient or recovery requires it. When only a pending operation can advance the work, wait for it.

### 5. Trust must be engineered

Support claims with primary evidence and identify the revision and environment tested. Distinguish source checks from observed runtime behavior. Match verification depth to risk and preserve required independent review.

Report what was attempted, completed, verified and accepted. Include failures, exclusions and limitations. Never invent evidence, timestamps, capabilities, independence or decisions. If required evidence or capabilities are missing, explain the gap and stop only the affected work.

### 6. Deterministic where possible, agentic where valuable

Use deterministic tools for identifiers, formatting, timestamps, validation and reproducible calculations. Use judgment for intent, strategy, investigation and interpretation.

Define each helper's inputs, guarantees and failure behavior. Test its assumptions and recovery path. A successful tool call alone cannot establish that its inputs were correct or authorized.

### 7. Proportionate complexity

Choose the simplest design that preserves correctness, human authority, evidence and recovery. Each additional rule, artifact, mandatory read or gate should address a demonstrated need or material risk. Assess the combined burden of safeguards and remove redundant ones.

### 8. Composition over duplication

Give each capability a clear purpose, interface and scope. Reuse the existing owner of each responsibility. Keep domain methods separate from generic execution and host integration. Preserve standalone use and verify host capabilities before relying on them.

### 9. Evidence-driven evolution

Separate observations, hypotheses and proposals from approved requirements and verified behavior. Investigate causes across the Skill, model, host and surrounding instructions. Correct established defects within scope. Check interactions and cumulative effects across the affected contract.

## Instruction design principles

Write for the agent executing the instruction and the human reading or maintaining it.

- **Simplicity.** Describe the desired action directly. Reserve prohibitions for boundaries that need them.
- **Unambiguity.** State who acts, what triggers the action and what result is expected. Put exceptions beside the rule they change.
- **Consistency.** Use stable terms and one authoritative source for each rule.
- **Information value.** Keep details that change a decision, action or verification. Remove repetition that adds no guidance.
- **Progressive disclosure.** Put essentials and navigation in the entrypoint. Link to details where they become relevant.
- **Human readability.** Use natural language. Split independent obligations into separate sentences. Use steps for sequences and tables for competing conditions.

Check whether a reader can identify the next action and explain when it changes. Allow extra words when they make that decision easier.

## Skill architecture and responsibility boundaries

- [Agentic Execution](plugins/general/agentic-execution/skills/agentic-execution/SKILL.md) owns the lifecycle of substantial tasks requiring independent verification.
- [Browser Research](plugins/general/browser-research/skills/browser-research/SKILL.md) owns browser interaction, research methods and isolation constraints.
- [de-stromwechsel](plugins/de/de-stromwechsel/skills/de-stromwechsel/SKILL.md) owns electricity switching in Germany, including domain evidence, recommendations and consent boundaries.

These boundaries guide design. Check the actual versioned contracts before composing Skills. Resolve material conflicts explicitly. Composition grants no additional authority.

## Repository maintenance

### Route by responsibility

Start with the affected implementation and its maintenance guidance. For Agentic Execution, follow the [maintenance and versioning requirements](docs/agentic-execution/README.md), including the required full review of the Skill and affected architecture after substantive changes. Repeat that review after corrections. Treat earlier plans under `docs/plan/` as historical context.

### Maintain coherent contracts and evidence

Update the owning documentation and preserve material decision rationale. Verify affected instructions, scripts, examples, links, manifests, marketplace registrations and the [root README](README.md).

Preserve published release identities and historical acceptances. Continue unfinished Tasks under their governing revision unless an authorized version change follows the applicable adoption procedure.

## Agentic Execution — repository conventions

These local conventions apply when Agentic Execution is active. The governing Skill owns the lifecycle, approvals, review and recovery procedures.

- **Location.** Store development Tasks under `tasks/<skill-name>/v<major.minor>/`. Reuse the existing Task Directory on continuation. Keep implementation in the canonical source tree.
- **Observations.** Enable Observations by default unless the human directs otherwise. Follow the governing retention and confidentiality rules.
- **Local storage.** Use one Git-ignored `private-evidence/` inside each Task Directory for permitted local evidence, temporary work, caches and disposable artifacts. Verify exclusion and tracked state before use. Ignored files have no Git backup.
- **Workspace ownership.** Group Executor work under `private-evidence/execution-workspaces/` by cycle or Batch. The Executor supplies each Reviewer with an ordinary workspace and a matching directory under `private-evidence/reviewer-workspaces/`. Keep their names aligned and respect ownership.
- **Preservation.** Before each Snapshot, Checkpoint or push, inspect the intended changes and verify private storage remains excluded. In Git mode preserve all non-ignored changes across the entire Task Directory. Isolate restricted material before staging. Never commit it to satisfy a preservation rule. Verify no non-ignored Task changes remain. Preserve original reviews and durable verification evidence.

## Confidentiality, privacy and credential handling

Keep restricted evidence, session records and private observations or metrics out of tracked files, filenames and commit messages. Use repository-relative paths and logical identifiers in durable records. Keep any necessary private mappings in authorized local storage.

- Keep credentials outside the repository. This also applies to Git-ignored directories such as `private-evidence/`.
- Handle secrets in memory. Before saving API responses, select only the fields needed and exclude credentials, temporary tokens and authorization headers.
- Apply the same filtering before writing logs, diagnostics, reports, caches or archives. Check generated output before sharing it.
- If a tool requires a credential file, use a unique, access-restricted system temporary directory outside the repository. Remove the file and directory immediately after use, including on failure.

## Public repository — information boundaries

Publish only material explicitly intended and authorized for public distribution. Use public sources and fictional examples. For experiments, use only work conducted for this repository or expressly designated for public use.

Permission to access or analyze information does not grant permission to publish it. Preserve unmodified private Task originals separately before preparing explicitly authorized publication versions. Keep restricted local development configuration outside the public tree. Publication-eligible Task records and independently developed experiment implementations, synthetic scenarios, methodology and authorized result summaries may be retained; raw captures, credentials and restricted sources remain private. Project-local Skill installations may remain where their contents are publication-eligible. See [Task record conventions](tasks/README.md) for representation and reproducibility limits. Preserve the distinction between observed results and illustrative examples.

Exclude restricted source material and derivatives, including code, telemetry, observations and implementation details. Anonymization or aggregation alone does not make them eligible. When origin or eligibility is uncertain, leave the material out.

### Respect authority, privacy and repository integrity

Verify the exact publication tree and history, including filenames, author metadata and commit messages. Apply the same boundaries to branches, tags, issues, pull requests and release notes.

Preserve unrelated changes, licenses and source provenance. Use non-force Git updates. Check authorization separately for commits, pushes, merges, publication and configuration changes.

At handoff, summarize the result, affected files or revisions, verification and remaining limitations. Link to supporting evidence where appropriate.

## Backward Compatibility and Legacy Code

Maintain backward compatibility only when the human or an applicable external contract requires it. Keep one canonical implementation. Transfer relevant regression coverage and remove obsolete code, interfaces and tests. Add migration tools or aliases only for a concrete requirement.

## Local Development Environment

Prefer the existing project environment. Run Python through `.venv/bin/python` on macOS or Linux and `.venv/Scripts/python.exe` on Windows. Use repository-local Node.js dependencies and package scripts. If no local environment exists, use a suitable installed runtime.

Obtain authorization before installing dependencies, creating or replacing environments, or changing global runtime configuration.
