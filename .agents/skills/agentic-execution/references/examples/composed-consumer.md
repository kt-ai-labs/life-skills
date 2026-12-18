# Example — consumer Skill composing Agentic Execution

Fictional. `docs-consistency` is not a real Skill, project or Task. This illustrates the [consumer execution policy](../consumer-policies.md) and [template](../task-definition.md#consumer-templates-and-the-bounded-task) interface only; it grants no authority and records no actual decision, review or result.

## Consumer workflow

The fictional `docs-consistency` Skill keeps a project's documentation consistent with its code:

1. _Before the Task (consumer):_ collect the documentation set and the version under audit.
2. _Agentic Execution Task:_ investigate and repair the authorized inconsistencies; independently verified and accepted by the human.
3. _After the Task (consumer):_ if separately authorized, open a merge request with the repaired documentation.

Step 3 is not a Task obligation. Task completion neither claims it is done nor authorizes it.

**Fictional request R1:** Use `docs-consistency` to investigate and repair documentation inconsistencies with the specified code revision, within the documentation directory. Do not change code, publish or open a merge request. Apply the declared execution policies; ask for Final Human Acceptance of the verified repairs.

## Declaration in the consumer Skill

```markdown
## Agentic Execution composition

Applies only when the human explicitly invokes `docs-consistency`.

- Templates: [Task Brief template](templates/task-brief.md), [Task Plan template](templates/task-plan.md).
- Bounded Task: repair documentation inconsistencies with the code version under audit, within the
  repository's documentation directory. Not in scope: code changes, publishing, merge requests.
- Policies:
  - Executor profile: recommended Claude Code Sonnet Medium or Codex Luna Max (not required);
    invocation supplies continuation for the invoking chat.
  - Reviewer profiles: all three roles Claude Code Opus High and Codex Sol High; both harnesses.
  - Task Brief acceptance: under policy if the Final Task Definition Reviewer finds it within scope.
  - Task Plan acceptance: under policy if within scope, including risk content.
  - Initial Execution launch: under policy once both dispositions and launch prerequisites hold.
```

A consumer may adopt any subset; undeclared policies use the standalone defaults.

## Illustrative template excerpt

The Brief template supplies framing (`## Task`), an Intended Outcome ("the audited documentation consistent with the code version under audit, with unresolvable items listed"), Objectives such as `### O01 | Identify inconsistencies` and `### O02 | Repair authorized inconsistencies` with Obligation/Dependencies/References subsections, and constraints (no code changes). The Plan supplies matching Objective identities/names, comparison method, Expected Evidence and Verification. Templates are instantiated through the current artifact contract, not copied as an alternative state format. Discovery still establishes actual inputs, code version, project rules and feasibility.

## Illustrative Human Decisions entries

Fictional format illustration in the canonical [Human Decisions](../record-helpers/collections.md#compatible-markdown) layout; no time, actor or decision is real.

```markdown
### HD004 | Consumer invocation of docs-consistency

- **Time:** 2026-01-20 10:00:00Z
- **Time Basis:** historical
- **Actor:** human (fictional)
- **Scope:** fictional docs-consistency Task
- **Disposition:** qualifying invocation (fictional)

#### Decision

Fictional request R1 in the Task's request.md explicitly invokes docs-consistency for investigation and repair.

#### Basis

Consumer revision: <commit>:<path>. Templates: Brief and Plan templates at that revision.
Applicable policies: all five as declared. Human restrictions: documentation-only edits; no code changes, publishing or merge request. Inputs: documentation set at <commit>.

### HD007 | Task Brief accepted under policy

- **Time:** 2026-01-20 11:30:00Z
- **Time Basis:** historical
- **Actor:** Executor under policy (fictional)
- **Scope:** identified fictional Brief version
- **Disposition:** accepted under policy, not human approval

#### Decision

Accepted under policy (HD004), not human approval. Version: task-brief.md at <version>.

#### Basis

Fictional Final Task Definition acceptance and within-scope verdict, review round <link>.
```

Separate entries follow for Plan acceptance and launch under policy. Final Human Acceptance remains an explicit human decision after both independent final reviews; only after Close may the consumer proceed to its separately authorized step 3.

The excerpts intentionally omit intermediate HD entries and are not a complete helper-readable history. In a real Task ordinary append allocates the actual next identity; never seed HD004/HD007 or invent the omitted decisions from this illustration.
