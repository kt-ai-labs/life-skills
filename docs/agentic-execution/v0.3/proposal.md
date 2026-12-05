# Agentic Execution - v0.3.2 Composition and Final Human Acceptance

**Status:** Implemented development scope, incorporated into the unpublished 0.4 candidate. The operational Skill owns current behavior. This document retains product requirements and architectural rationale; original proposals, implementation reviews and test records are preserved in the private research project with recoverable source history. No automatic adoption by existing Tasks or release is implied.

## Problem and Outcome

A domain or workflow Skill may supply methodology and required inputs without duplicating Agentic Execution's generic lifecycle. A bounded Task must define its own Problem, Intended Outcome, scope and completion obligations within the consumer's wider workflow. Optimize total cost per independently verified outcome, including human attention, while retaining explicit authority and mandatory guarantees.

## P14.1 - Composable Task Templates

Consumers may supply Task Brief and Task Plan templates as Discovery and Definition inputs. The consumer owns domain methodology, templates and domain-specific safety; Agentic Execution owns the bounded Task lifecycle. Templates do not preapprove the instantiated Definition, replace Discovery or grant authority. A consumer workflow may contain work before and after the Task; Task completion is assessed against its own effective Definition, not all remaining consumer work.

See [Task Definition](../../../plugins/general/agentic-execution/skills/agentic-execution/references/task-definition.md#consumer-templates-and-the-bounded-task) and the [fictional composition example](../../../plugins/general/agentic-execution/skills/agentic-execution/references/examples/composed-consumer.md).

## P14.2 - Consumer Execution Policies

Exactly five individually configurable policies may govern:

- Executor profile and continuation consent.
- Reviewer profiles.
- Task Brief acceptance.
- Task Plan acceptance.
- Initial launch.

Policies require explicit human invocation of the named consumer Skill; automatic activation grants no delegation. Missing, uncertain, incompatible or outside-scope policies use standalone human decisions for affected dispositions only. A recommendation is distinct from a required profile. Reuse existing session/profile mechanisms; actual host support and independent review must be established, not inferred from a declared setting.

The [Consumer policies](../../../plugins/general/agentic-execution/skills/agentic-execution/references/consumer-policies.md) reference owns the interface, authority, dispositions and fallback. Consumer policy cannot waive separately reserved decisions, mandatory Discovery, independent review, required evidence or Final Human Acceptance.

## P14.3 - Template-Informed Definition

Discovery remains mandatory. The existing Final Task Definition review assesses delegated scope separately for each artifact acceptance policy claimed and for the combined Definition when launch under policy is claimed. Keep Brief acceptance, Plan acceptance and initial launch separately identifiable. No additional reviewer, review round or authority store is introduced. Outside or uncertain launch scope needs actual human authorization; artifact acceptance alone is not execution permission.

## P14.4 - Authority, Continuity and Recovery

Record explicit invocation, consumer revision, supplied templates, policies, applicable scope and each disposition in existing Human Decisions and Task Ledger records with appropriate evidence. Runtime confirmation does not require a fictional future review round. Label policy-based dispositions as such, not as human approval.

Recover governing versions, applicability, authority and pending work after interruption or compaction. Re-entry uses cumulative approval-impact and delegated-scope assessment. Preserve separately recorded explicit execution authority while its actual scope, conditions and version applicability remain valid; a separate grant does not implicitly expand delegation. Establish effective authority before dependent work. Revocation applies prospectively; a restriction on current work is handled as pause/stop, and ambiguity blocks affected work. Earlier Tasks do not automatically grant authority to successors.

## P16 - Final Human Acceptance

Require Final Human Acceptance after both existing independent final reviews and before Close, for standalone and composed Tasks. It is not a sixth configurable policy. Conditional acceptance requiring changes is feedback, not acceptance of the identified state.

Within-Definition defects route to ordinary correction batches and affected verification. Material Definition changes route to re-entry; substantial expansion may require a human-chosen successor. Renew acceptance when its material basis changes; accurate bookkeeping alone need not reopen valid acceptance. Recover received-but-unrecorded acceptance from actual dialogue rather than requesting it again. Never mark incomplete work Completed or reopen Completed history for later consumer work.

See [Final acceptance](../../../plugins/general/agentic-execution/skills/agentic-execution/references/final-acceptance.md).

## Approved Extensions

### Optional Observations

Opt-in passive, best-effort diagnostic capture remains off by default. Authorized project instructions or human direction may enable it independently of consumer policies. Append-only observation identities and recording timestamps use a deterministic helper where supported. These records are outside lifecycle authority, required evidence, Snapshot/Checkpoint verification and acceptance gates. No tracing, hooks, automatic collection or new host configuration. Preserve confidentiality and consumer ownership. The current [Observability](../../../plugins/general/agentic-execution/skills/agentic-execution/references/observability.md) reference owns the mutation and recovery contract; historical helper interfaces are not current APIs.

### Outcome Integrity and Execution Efficiency

Acceptance depends on substantive correctness, completeness and sufficiency, required evidence, independent review, human authority, required workflows, lifecycle and recovery guarantees. Missing necessary prerequisites or proof remain blocking even without demonstrated harm. Material historical deviations retain truthful disclosure and appropriate independent disposition.

Pure inefficiency alone requires no extra correction round, behavior demonstration or gate disposition. Efficient waiting and continuation have one generic owner with concrete harness guidance and a truthful fallback. Material timestamp evidence and honest uncertainty remain required; a reconciled historical omission does not justify an artificial future-behavior demonstration. Existing Tasks retain their governing revision; adoption requires actual authorization and reconciliation.

The [evaluation tooling](../../../plugins/general/agentic-execution/evals/README.md) supplies fictional focused transitions and independently verifiable scenarios. Mechanical signals are distinct from semantic integrity assessment, reviewer independence and real-client behavior. Actual experimental evidence is retained privately, not shipped as product documentation.

## Verification and Open Questions

Use fictional or explicitly authorized workloads. Verify standalone, composed and mixed-policy paths; implicit activation and fallback; launch-only and changed-scope cases; revocation and repeated re-entry; sequential Tasks and consumer-version continuity; within-scope corrections; final-review ordering; pending, conditional and received-but-unrecorded acceptance; interrupted Close and preservation of Completed history.

Verify applicable helpers, references, examples, packaging and the complete affected architecture under [maintenance guidance](../README.md). Source checks and deterministic tests do not establish installed-client behavior. Open operational validation includes explicit invocation provenance, actual supported profiles, policy-based dispositions, launch/continuation behavior, independent review, compaction recovery and Final Human Acceptance interruption paths. Release and live experiments require separate authorization.

Reviewer-profile simplification originally proposed for a later patch is incorporated into [0.4 scope](../v0.4/architecture-scope.md); broader capabilities remain in the [0.5 backlog](../v0.5/proposal.md). No new workflow engine, policy, authority store, telemetry requirement or universal lifecycle is authorized by this document.
