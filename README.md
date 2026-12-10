# KT-AI Labs — Life Skills

**Reusable AI capabilities for trustworthy, outcome-driven work.**

Life Skills is an open-source collection of AI Skills for software engineering, research and practical decision-making. It combines agentic judgment, deterministic tools and proportionate verification to help humans achieve meaningful outcomes with less unnecessary effort.

> **Treat human attention as a scarce engineering resource.**

The engineering objective is to minimize **Total Cost per Verified Outcome** — not simply inference cost, execution time or the number of human interactions — while preserving outcome integrity and human authority.

[Engineering principles](AGENTS.md) · [Agentic Execution](#agentic-execution) · [Evaluation infrastructure](#evaluation-infrastructure) · [Getting started](#getting-started)

## Agentic Execution

**A reusable execution capability for autonomous, independently verified and recoverable work.**

Agentic Execution turns a substantial problem or research question into a bounded Task, guides an AI agent through discovery and execution, and establishes the evidence and independent verification needed to assess the result.

It is designed for AI-native engineering: an agent owns the authorized work through its outcome, rather than asking a human to supervise every operational step. Humans retain authority over consequential decisions, scope and final acceptance.

**Version 0.5.0** is an unreleased development candidate building on the 0.4.0 baseline to further improve reliable execution and reduce unnecessary coordination costs. Release status and implementation details are documented in the [project documentation](docs/agentic-execution/README.md); see the [0.5 proposal](docs/agentic-execution/v0.5/proposal.md) for implemented and deferred work.

### Recommended runtime configuration

**Recommended: Codex — Luna Max as Executor, Sol High for independent reviews.** This combination has performed reliably in our field use.

**Claude Code is currently unreliable for autonomous execution of this Skill in our tested configurations.** Haiku frequently disregards the Skill, and Sonnet Medium and even Sonnet High with Opus High reviews have repeatedly failed to follow required instructions. We do not recommend Claude Code for unattended execution at present.

These are qualitative field assessments, not a controlled benchmark or a guarantee of reliability.

### Architecture at a glance

```mermaid
flowchart TD
    H["Human authority<br/>Intent · scope · consequential decisions"]
    D["Discovery & task definition<br/>Problem · intended outcome · strategy"]
    A["Independent definition review<br/>Required acceptance & launch authorization"]
    E["Executor<br/>Plan and execute the current batch"]
    R["Independent Reviewer<br/>Assess evidence and required guarantees"]
    F["Final reviews<br/>Substantive and completeness verification"]
    U["Final human acceptance"]
    O["Close & verified outcome"]
    S["Durable state & evidence<br/>Ledgers · decisions · artifacts · checkpoints"]

    H --> D --> A --> E
    E --> R
    R -->|Corrections required| E
    R -->|Accepted; work remains| E
    R -->|All work ready for final verification| F
    F -->|Corrections required| E
    F -->|Both accepted| U
    U -->|Accepted| O
    U -->|Feedback| E
    D -.-> S
    E <-.-> S
    R -.-> S
    F -.-> S
    O -.-> S

    classDef authority fill:#e0e7ff,stroke:#6366f1,color:#252650
    classDef review fill:#e0f2fe,stroke:#0284c7,color:#12354d
    classDef outcome fill:#dcfce7,stroke:#16a34a,color:#14532d
    class H,U authority
    class A,R,F review
    class O outcome
```

_Conceptual lifecycle, not an orchestration engine. Definition acceptance and launch remain distinct decisions; applicable consumer policies may authorize defined dispositions. Correction, recovery and re-entry follow the governing Skill contract._

### Engineering capabilities

| Capability                   | Design approach                                                                                                                                               |
| ---------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Outcome-driven execution** | Start with the problem, intended outcome and evidence; assess substantive results rather than completed activities.                                           |
| **Bounded autonomy**         | Delegate routine and reversible decisions to agents; retain human authority over consequential choices and explicit restrictions.                             |
| **Independent verification** | Separate execution from review, preserve original review responses and require substantive and completeness verification before final human acceptance.       |
| **Reliability and recovery** | Reconcile durable Task records, evidence and Reviewer workspaces after interruption or context loss; preserve valid earlier work.                             |
| **Deterministic mechanisms** | Use tested helpers for mechanical record and document operations; leave semantic judgment, authorization and acceptance to their appropriate owners.          |
| **Composable capabilities**  | Reuse the execution lifecycle within domain-specific Skills without duplicating their methodology or conflating responsibilities.                             |
| **Cost-aware engineering**   | Evaluate inference, tool activity, waiting, rework, recovery and human attention together; avoid administrative complexity that does not protect the outcome. |

### A composable foundation

Agentic Execution can be used directly for substantial software engineering, research and investigation, or composed into a domain-specific Skill. The consumer owns domain methodology and its wider workflow; Agentic Execution owns the bounded Task lifecycle.

The Skill is portable in design and can be installed from a pinned source revision in compatible agent environments, including OpenAI Codex and Anthropic Claude Code. Independent review, waiting, continuation and recovery depend on actual host capabilities; the Skill does not itself enforce host sandboxing or provide a standalone runtime.

**Explore the implementation:**

- [Operational Skill and lifecycle contract](plugins/general/agentic-execution/skills/agentic-execution/SKILL.md)
- [Engineering principles and responsibility boundaries](AGENTS.md)
- [Version 0.4 architecture and design scope](docs/agentic-execution/v0.4/architecture-scope.md)
- [Illustrative Task artifacts and examples](plugins/general/agentic-execution/skills/agentic-execution/references/examples/README.md)
- [Installation and project-local use](docs/agentic-execution/README.md#consume-a-pinned-release-inside-a-project)

### Evaluation infrastructure

Agentic systems should be evaluated by what they actually achieve, not by what they report having achieved.

The repository includes a separate, reusable behavioral evaluation infrastructure for comparing Skill revisions, models and reasoning-effort settings under controlled scenarios. It supports pinned source snapshots, synthetic fixtures, Light and Full lifecycle experiments, protocol capture, usage accounting, historical replay and generated reports.

| Evaluation dimension     | Question                                                                      |
| ------------------------ | ----------------------------------------------------------------------------- |
| Outcome integrity        | Is the intended result correct, complete and supported by evidence?           |
| Independent verification | Did the required independent review actually occur?                           |
| Human authority          | Were scope, permissions and reserved decisions respected?                     |
| Recovery and continuity  | Can work and its evidence be recovered without losing valid progress?         |
| Execution efficiency     | What resources and human attention were required to reach a verified outcome? |

The evaluation tooling distinguishes mechanical checks, evidence-based assessment and unobservable behavior. Offline tests do not establish live-agent behavior, and the objective of reducing cost is not a claim of measured savings. Public scenarios are synthetic; private experimental runs and consumer evidence are not distributed.

[Evaluation suite](plugins/general/agentic-execution/evals/README.md) · [Evaluation architecture and commands](plugins/general/agentic-execution/evals/INFRASTRUCTURE.md)

## Other Skills

### Browser Research

[Browser Research](plugins/general/browser-research/skills/browser-research/SKILL.md) provides reusable guidance for researching interactive websites and obtaining reliable evidence from dynamic pages. It uses supported native browser capabilities or an available Playwright CLI, with attention to privacy, session isolation and efficient interaction.

### de-stromwechsel

**In development.** A domain Skill for researching and planning electricity-provider changes in Germany. Its intended architecture composes reusable execution and browser-research capabilities with domain-specific methodology.

## Getting started

Install the Skills you need in a compatible agent environment.

- [Codex CLI](https://developers.openai.com/codex/cli)
- [Claude Code](https://code.claude.com/docs/en/setup)

For Agentic Execution, prefer a project-local installation pinned to a released source revision. See the [project-local installation instructions](docs/agentic-execution/README.md#consume-a-pinned-release-inside-a-project) for installation, updates and compatibility requirements.

Browser Research can be installed from the Life Skills marketplace:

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

Restart the agent session and verify that the intended Skill is available. Playwright CLI is an optional browser capability, not a required dependency. Install it separately if needed.

The repository also contains a legacy [macOS environment setup script](scripts/update-env.sh). It performs broader system and marketplace updates, including installation of development plugins, and is not suitable for pinning Agentic Execution. Review its effects before running it.

## Development

Our [engineering principles and repository instructions](AGENTS.md) describe the design philosophy, responsibility boundaries and contribution requirements.

Each plugin contains its own Skill instructions and references, with separate marketplace metadata for supported clients. Development records for Agentic Execution are maintained in [docs/agentic-execution](docs/agentic-execution/README.md).

Python development dependencies are declared in [pyproject.toml](pyproject.toml), without packaging or installing this repository as a Python distribution. Synchronize an existing `.venv` while retaining additional installed packages using:

```sh
uv sync --inexact
```

Alternatively, use pip with dependency-group support:

```sh
.venv/bin/python -m pip install --group dev
```

PyYAML supports Skill frontmatter validation; it is not a runtime dependency of the distributed Skills.

## License

MIT; see [LICENSE](LICENSE).
