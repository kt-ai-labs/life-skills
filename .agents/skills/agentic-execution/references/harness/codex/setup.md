# Optional Codex setup and capability verification

Read only for separately authorized configuration or isolated capability verification; this is not a live-Task prerequisite. Ordinary execution uses [Waiting](waiting.md) and native blocking fallback when automatic continuation is unverified.

Codex introduced experimental, initially disabled `wake_on_agent_messages` for idle root sessions. Upstream PRs #54961 and #56330 exclude child agents, Plan mode and interrupted sessions; ordinary child messages and completion mail may wake supported roots. Separately created threads/arbitrary shell jobs are not covered. Upstream Multi-Agent V2 `wait_agent` uses `timeout_ms` without a target ID and can wake on mailbox activity or human input as well as timeout; installed versions may differ.

## Authorized configuration

Where the installed client supports the feature, the operator may authorize enablement at the appropriate scope, for example `~/.codex/config.toml`:

```toml
[features]
wake_on_agent_messages = true
```

Merge into the existing features table, respecting managed configuration and actual authorization. Changes/restarts are not implicit Task permissions. Preserve governing revision/pending state under [Recovery](../../state-and-recovery.md) if restarting. Setup is optional, not a gate or dependency.

## Isolated verification

For a separately authorized test use a harmless synthetic child workload. Establish parent turn-ending while the child is pending, automatic resumption without new human input including the turn-ending boundary, nonterminal handling and actual terminal correlation, interruption/pause compliance and applicable failure/deadline delivery. Record client/version, features, mode and invocation type. Recheck only on material changes or contradictory actual behavior; no live Task/private artifacts are needed.

## Upstream evidence

Capability leads, not proof of installed support:

- [Codex multi-agent documentation](https://developers.openai.com/codex/multi-agent)
- [Codex wait guidance](https://github.com/openai/plugins/blob/main/plugins/superpowers/skills/using-superpowers/references/codex-tools.md)
- [PR #54961: idle root agent-message wake](https://github.com/openai/codex/pull/54961)
- [Multi-Agent V2 wait implementation](https://github.com/openai/codex/blob/main/codex-rs/core/src/tools/handlers/multi_agents_v2/wait.rs)
- [PR #56330: interruption and Plan mode](https://github.com/openai/codex/pull/56330)
- [Issue #64090: reported idle wake experiment and limitations](https://github.com/openai/codex/issues/64090)
