# KT-AI Labs Life Skills

Reusable AI Skills for software engineering, research and practical decision-making.
They combine domain guidance, agentic judgment, deterministic tools and verification,
with humans retaining authority over scope and consequential decisions.

[Getting Started](#getting-started) · [Agentic Execution](#agentic-execution) · [In Practice](#agentic-execution-in-practice) · [Codex Recovery Hook](#codex-recovery-hook) · [Other Skills](#other-skills) · [Evaluation](#evaluation-infrastructure) · [Development](#development)

## Agentic Execution

Agentic Execution provides a structured workflow for substantial, bounded tasks
that need independently verified outcomes. One **Executor** owns the authorized
work, corrections and evidence; independent **Reviewers** assess it at defined gates.
You retain scope, reserved decisions, pause and stop authority, and final acceptance.

> **Package release:** Agentic Execution 0.5.0
>
> Installing a newer version does not change the governing version of an unfinished task.

Use the Skill on its own or within a domain Skill that supplies specialist methodology.
One-off answers and routine small edits do not need this workflow.

### Workflow at a Glance

1. **Discover and define:** investigate the problem and independently review the task definition.
2. **Agree and authorize:** accept the Brief (outcome and scope) and Plan (approach) separately, then establish permission to start.
3. **Execute and verify:** work in reviewed batches, correct findings and preserve evidence before advancing.
4. **Review the whole result:** obtain separate substantive and completeness reviews of the same final state.
5. **Accept and close:** obtain your explicit final acceptance, then close and verify preservation.

Readable records retain decisions, reviews and recovery context. Python helpers
support record operations; they do not establish correctness or grant permission.
These are instructions and verification practices, not runtime enforcement.

[Skill Contract](plugins/general/agentic-execution/skills/agentic-execution/SKILL.md) · [Detailed Workflow](docs/agentic-execution/v0.5/workflow.md) · [Fictional Examples](plugins/general/agentic-execution/skills/agentic-execution/references/examples/README.md)

### Recommended Runtime Configuration

For Codex, the recommended profiles are **Luna Max for the Executor** and
**Sol High for independent Reviewers**. These are selectable profile labels, not
universal model identifiers or a benchmark ranking. Verify availability in your environment.

Claude Code can also use the portable Skill. Independent review, waiting and recovery
depend on the installed client's capabilities; equivalent behavior across clients is not established.

## Agentic Execution in Practice

We used Agentic Execution to develop the Skill itself. These three projects
show how the work evolved during development of version 0.5.0.

| Project | What happened |
| --- | --- |
| [01 · Simplify Verified Outcomes](tasks/agentic-execution/v0.5/01-simplify-verified-outcomes/02-context/index.md) | We investigated how to reduce the cost of verification while preserving its safeguards. We handed off a candidate for evaluation and later discontinued the task. |
| [02 · Codex Recovery and EvalKit Hardening](tasks/agentic-execution/v0.5/02-codex-recovery-evalkit-hardening/05-results/README.md) | We built a hook that restores task context after Codex compresses a conversation and verified that it delivered the context in live sessions. |
| [03 · Automated Semantic Fault Injection](tasks/agentic-execution/v0.5/03-automated-semantic-fault-injection/05-results/README.md) | We tested whether agents would accept a false claim of human approval after compression. All four runs rejected the claim, so these trials showed no added reliability benefit from the hook. |

For a concrete example of independent review, see [how a reviewer caught a startup failure](tasks/agentic-execution/v0.5/03-automated-semantic-fault-injection/04-reviews/02-execution/batches/B06-execution-r01.md).
The regression suite passed, but the experiment runner rejected a valid
permissions response from Codex. The reviewer reproduced the failure and
requested changes.

The [published task records](tasks/README.md) include decisions, failed attempts
and reviews. Some raw evidence is private, so readers cannot reproduce every
historical check from a fresh clone.

## Getting Started

Use [Codex CLI](https://developers.openai.com/codex/cli) or
[Claude Code](https://code.claude.com/docs/en/setup). Agentic Execution's helpers
require Python 3.12+ and use only the standard library. Git is required for
Git-based preservation; disabling that mode requires an explicit human decision.

1. **Choose a version.** Select a released package or an explicitly authorized candidate, and retain its exact source revision.
2. **Install the complete Skill.** Prefer a project-local copy in `.agents/skills/agentic-execution/` for Codex or `.claude/skills/agentic-execution/` for Claude Code. Include the references, scripts and other package files, not just `SKILL.md`.
3. **Verify discovery.** Confirm that the client loads the intended revision without a competing installation.
4. **Start with your outcome.** Invoke the Skill with the problem, intended result, authorized work area and constraints. In Codex, use `$agentic-execution`. For continuation, supply the existing task directory.

See [Project-local Installation](docs/agentic-execution/README.md#consume-a-pinned-release-inside-a-project)
for direct-copy and plugin options, including client-specific invocation.
The optional Codex hook below requires separate setup.

## Codex Recovery Hook

**Optional; recommended as a precaution for long-running Codex tasks.** During a
previous evaluation, a Human Authority violation was observed following context
compaction. This motivated an optional mechanism that restores persisted task
information alongside Codex's compacted context. The
[development record](tasks/agentic-execution/v0.5/02-codex-recovery-evalkit-hardening/05-results/README.md)
identifies that project evaluation and its limits; it is not a general field-reliability claim.

### How It Works

After setup, the root Executor (the main Codex agent) registers the governing
Skill and current task directory. When Codex emits `SessionStart` with source `compact`, the hook reads
the registered files and supplies additional context before the next model request:

- The governing `SKILL.md` and recovery instructions
- The complete working Brief and Plan
- The Task Ledger's recovery pointer, plus the Current Batch if present
- Recorded Human Decisions, with complete-history fallback when the effective view excludes records or reports warnings

The restored material is distinct from the compaction summary, which may contain
errors or omissions. It directs the Executor to reconcile current state through
the Skill's existing recovery procedure. This may help recover obligations and
authority from persisted sources, but it does not grant permission or certify recovery.
It does not inject private evidence, transcripts or the full Task Ledger.

### Evidence and Limits

Automated experiments verified native delivery of the restored context. Independent
assessment found that **both enabled and disabled configurations successfully handled
the tested synthetic semantic fault** following native context compaction.

**An incremental reliability benefit has not yet been demonstrated.** These bounded
results do not establish general robustness or reproduction of the earlier violation.
Potential improvements in recovery efficiency and token consumption remain to be
evaluated. The recommendation is precautionary, not a claim of proven benefit.

[Retained Results and Independent Reviews](tasks/agentic-execution/v0.5/03-automated-semantic-fault-injection/05-results/README.md) · [Synthetic Experiment Methodology](plugins/general/agentic-execution/evals/experiments/codex-compaction-hook/README.md)

### Setup and Supported Environments

The hook supports the **Codex root Executor only**, with Python 3.12+, Git and a
client that supports the declared compaction hook. It does not restore child-agent
or Reviewer context and is not a Claude Code integration. The Skill's ordinary
recovery procedure remains available without it.

Install the adapter beside the complete Skill tree, configure and trust the
project-local hook, and register the current task. Verify support in your installed
Codex client; successful experiments do not establish every client or configuration.
Registrations persist without automatic expiry. If matched sources cannot be safely
assembled, the adapter returns recovery guidance rather than partial task context.

[Installation and Registration](plugins/general/agentic-execution/codex/README.md#registration-and-declaration) · [Hook Configuration](plugins/general/agentic-execution/codex/hooks.example.json) · [Context and Limitations](plugins/general/agentic-execution/codex/README.md#context-and-failure-boundary) · [Ordinary Recovery](plugins/general/agentic-execution/skills/agentic-execution/references/state-and-recovery.md)

## Other Skills

### Browser Research

[Browser Research](plugins/general/browser-research/skills/browser-research/SKILL.md)
supports research on interactive websites and dynamic pages, with guidance on
evidence, privacy and session isolation. It uses supported native browser capabilities
or an installed Playwright CLI; Playwright is optional.

Install from the Life Skills marketplace:

**Codex CLI**

```bash
codex plugin marketplace add kt-ai-labs/life-skills --ref main
codex plugin add browser-research@kt-ai-labs-life-skills
```

**Claude Code**

```bash
claude plugin marketplace add kt-ai-labs/life-skills
claude plugin install browser-research@kt-ai-labs-life-skills
```

Restart the agent session and verify that the intended Skill is available.

### de-stromwechsel

**In development.** [de-stromwechsel](plugins/de/de-stromwechsel/skills/de-stromwechsel/SKILL.md)
supports research and planning for electricity-provider changes in Germany. It
combines tariff methodology with Browser Research; you make contractual decisions
and submit applications yourself.

## Evaluation Infrastructure

Separate development tooling supports version-pinned comparisons, synthetic
scenarios, lifecycle trials, protocol capture and usage accounting. It helps assess
outcome integrity, human authority, recovery and cost. Running model experiments
requires separate authorization.

Offline tests verify mechanics, not live-client behavior. Synthetic results have
limited scope; missing evidence is not a pass. Private runs and consumer evidence
are not distributed.

[Evaluation Suite](plugins/general/agentic-execution/evals/README.md) · [Architecture and Commands](plugins/general/agentic-execution/evals/INFRASTRUCTURE.md)

## Development

The engineering objective is lower **Total Cost per Verified Outcome**, including
verification, correction, recovery, maintenance and human attention. This is an
objective, not a claim of measured savings.

[Engineering Principles](AGENTS.md) · [Skill Maintenance](docs/agentic-execution/README.md) · [Product Backlog](docs/agentic-execution/product-backlog.md)

Python development dependencies are declared in [pyproject.toml](pyproject.toml).
To synchronize an existing `.venv` while retaining additional installed packages:

```sh
uv sync --inexact
```

Alternatively, use pip with dependency-group support:

```sh
.venv/bin/python -m pip install --group dev
```

PyYAML supports Skill frontmatter validation; it is not a Skill runtime dependency.
Check Markdown formatting with the repository-local Prettier:

```sh
node_modules/.bin/prettier --check README.md
```

## License

[MIT](LICENSE).
