# KT-AI Labs — Life Skills

Life Skills is an open-source collection of reusable AI Skills for practical work, research and decision-making.

The project is outcome-driven: Skills should help humans achieve meaningful, trustworthy results while reducing unnecessary effort and human involvement. We combine agentic reasoning, deterministic tools and proportionate verification where they add value.

Skills are developed for compatible AI agents, including OpenAI Codex and Anthropic Claude Code. They can be used independently or composed into larger workflows.

## Skills

### Agentic Execution

[Agentic Execution](plugins/general/agentic-execution/skills/agentic-execution/SKILL.md) helps AI agents carry substantial tasks from an initial problem or research question through to a verified outcome.

It supports autonomous execution within human-defined boundaries, independent verification, evidence preservation and recovery after interruptions. Its purpose is to reduce the total cost per verified outcome, including human attention.

Agentic Execution can be used directly for research, investigation and software work, or as the reusable execution capability of another Skill.

See the [installation and usage guidance](docs/agentic-execution/README.md) and [illustrative examples](plugins/general/agentic-execution/skills/agentic-execution/references/examples/README.md). Actual capabilities depend on the installed agent environment.

### Browser Research

[Browser Research](plugins/general/browser-research/skills/browser-research/SKILL.md) provides reusable guidance for researching interactive websites and obtaining reliable evidence from dynamic pages. It uses supported native browser capabilities or an available Playwright CLI, with attention to privacy, session isolation and efficient interaction.

### de-stromwechsel

**In development.** A domain Skill for researching and planning electricity-provider changes in Germany.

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
