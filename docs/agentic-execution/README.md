# Agentic Execution - Maintenance and Project-local Use

The canonical package version is `0.5.0`. Existing Tasks retain their governing revision unless an authorized adoption changes it. The [Skill](../../plugins/general/agentic-execution/skills/agentic-execution/SKILL.md) owns operational behavior. The [Product Backlog](product-backlog.md) owns proposal substance, dispositions and remaining questions; version documents navigate historical scope rather than maintain duplicate bodies.

## Architecture and Version Continuity

| Scope                                                | Source History / Current Boundary                                                                                                                                                                                                                                                                  |
| ---------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 0.3 principles                                       | P01-P06 and P07.1: human attention, material agent decisions, information value, risk tripwires, outcome sufficiency, proportionate documentation and deterministic Ledger append.                                                                                                                 |
| 0.3.1                                                | Root HD/RT mappings, append-only human authority and bounded decision/risk operations. Existing mappings and histories remain version-specific.                                                                                                                                                    |
| [0.3.2 composition](v0.3/proposal.md)                | P14.1-P14.4: consumer templates, exactly five explicitly invoked policies and delegated-scope review; P16 mandatory Final Human Acceptance. Optional passive Observations and consequence-based integrity/efficiency distinction remain separate.                                                  |
| [0.4 architecture](v0.4/architecture-scope.md)       | I1 artifact-specific records/documents/Context, I2 exact single-original writer, I3 applicability routing, I4 explicit Git/Disabled preservation and I5 three-role configuration/profile-only continuity.                                                                                          |
| [P17 recoverable review](v0.4/recoverable-review.md) | Common Reviewer workspace/Ledger and independent retained/replacement lineage. Supersedes the earlier own-original-only write restriction, not original immutability/completion or historical governing contracts.                                                                                 |
| [0.5 direction](v0.5/proposal.md)                    | Consolidated owners/necessity review; optional complete Objective Groups; literal complete-record retrieval; explicit HD relationships/computed views; bounded Request/Execution Plan operations; six-gate profile overrides and read-only structural preflight. No new lifecycle/authority store. |
| 0.5 storage and continuity                           | Needed-only layout, authorized private/temporary setup and complete non-ignored Task preservation. Useful conditional adoption needs human authority and safe exact-revision fallback. Initial visibility-aware confidentiality and all-role safe recording reuse existing owners.                 |

Earlier timestamp, waiting, recovery, evidence and approval refinements remain recoverable through source history, not current duplicate instructions. Historical interfaces/manual fallbacks describe their named revisions. The current package ships artifact-specific CLIs and one shared implementation; replaced flat helpers/legacy-only tests are removed and relevant regression coverage retained. Helpers require Python 3.12+ standard library, not runtime dependencies or formatter installation.

Extended file attributes are outside current persistence guarantees. Shared atomic replacement retains content/ordinary permissions/ownership, file-flag and ACL safeguards, with explicit uncertain-write recovery. Linux ACL inspection uses system `libacl`, unavailable inspection fails closed; OS restrictions are never bypassed. See [helper host boundaries](../../plugins/general/agentic-execution/skills/agentic-execution/references/record-helpers.md#writer-and-host-boundaries). This neither changes old governing contracts nor resumes suspended Tasks.

Source checks, synthetic regressions, independently reviewed instructions and measured installed-client behavior are different evidence. Neither a version bump, diagram, successful helper, shorter source nor configuration label establishes semantic correctness, runtime confinement or lower Total Cost per Verified Outcome. Behavioral comparison remains separately authorized. Existing [evaluation infrastructure](../../plugins/general/agentic-execution/evals/README.md) and [review-recovery evaluation scope](../../plugins/general/agentic-execution/evals/REVIEW-RECOVERY.md) are separate from consumer lifecycle obligations; their availability is not permission to run or extend them.

## Development Records

Eligible public architecture/product guidance belongs here, outside the installable Skill. Explicitly authorized publication versions of this project's [Task records](../../tasks/README.md), independently developed [compaction experiment](../../plugins/general/agentic-execution/evals/experiments/codex-compaction-hook/README.md), synthetic scenarios, methodology and eligible result summaries are retained for inspection and learning. They are development material, not additional operational Skill instructions or evidence of general reliability. Preserve unmodified originals privately before preparing publication versions; retain historical outcomes, adverse findings and acceptance scopes. Raw captures, private transcripts, credentials, restricted consumer sources and their derivatives remain outside the public tree. Access, private storage, anonymization and Git exclusion do not confer publication eligibility. Consumer [Observations](../../plugins/general/agentic-execution/skills/agentic-execution/references/observability.md) are passive diagnostics, not governing evidence.

## Maintain the Skill

- Preserve single sequential Executor/Single Focus, mandatory Discovery, independent gates, distinct Brief/Plan dispositions and launch, one Current Batch, authority/recovery/evidence and same-state final substantive/completeness reviews followed by explicit Final Human Acceptance before Close.
- Keep one owner per concern and progressive disclosure. Implement only justified authorized scope, not a proposal checklist; assess cumulative software/instruction/verification/correction/recovery burden and necessity.
- After substantive changes audit the **complete Skill and affected architecture**, fix every Critical/High/Medium finding and **repeat the complete audit scope**. Run full applicable regression, reference/example/manifest/packaging checks; verify actual client behavior separately where required. Static checks do not prove runtime capabilities.
- Keep both manifests, entrypoint, registrations and current claims consistent. Preserve exact published identities, MIT notice and rights/provenance. Never mutate an existing published version; publication requires separate authority and inspection of the intended public tree.
- Keep examples fictional, complete, unapproved and consistent with current formats/commands. No example grants actual authority or proves behavior.
- For all roles/content/metadata apply [Confidentiality by Default](../../plugins/general/agentic-execution/skills/agentic-execution/references/task-artifacts.md#confidentiality-by-default). Sensitive requests/findings/corrections must not recursively disclose their circumstances. Investigating them grants no deletion/history-rewrite/transfer authority.

## Consume a Pinned Release Inside a Project

Use a released unmodified package or complete Skill copy from an authorized recoverable source revision. Consumer owns installation/update and project rules. Project-local direct copy is the default for independent pins; no plugin-only capability is required. Development candidates require explicit authority and must not be represented as released.

### Direct Project-local Skill Installation

From the verified source copy the **complete** `plugins/general/agentic-execution/skills/agentic-execution/`, including references/scripts/tests/metadata/LICENSE, into `.agents/skills/agentic-execution/` for Codex or `.claude/skills/agentic-execution/` for Claude Code. Do not copy only SKILL.md or alter installed instructions in place; project refinements belong in project instructions. Record exact source revision in existing installation/Git records. Both clients use the same pin or a supported local link; verify actual discovery, especially Windows. Avoid a competing marketplace copy.

### Project-local Plugin Installation

For marketplace packaging:

- **Codex:** retain the pinned plugin locally; register its relative source in project `.agents/plugins/marketplace.json`, using this repository's format and a project-specific marketplace identity. Trusted project `.codex/config.toml` enables its qualified ID, for example:

  ```toml
  [plugins."agentic-execution@my-project-skills"]
  enabled = true
  ```

  [Codex packaging](https://developers.openai.com/plugins/build/plugins) does not prove actual cache isolation; compare discovered files with the pin.

- **Claude Code:** retain the pinned plugin in a local marketplace with `.claude-plugin/marketplace.json` and project-specific name. Register the actual root, e.g. `claude plugin marketplace add ./.local-marketplace`, then `claude plugin install agentic-execution@my-project-skills --scope project` or `--scope local` for personal project settings. Each collaborator must install; a committed enabled flag does not download content. Marketplace/cache scopes may be shared. Verify actual discovery/namespaced invocation (normally `/agentic-execution:agentic-execution`) under [installation scopes](https://code.claude.com/docs/en/plugins/install).

Inspect effective scopes and disable conflicting copies only with applicable authority; never remove another project's installation. Verify exact discovered revision/content, not release labels or configuration. Keep updates deliberate, disable automatic updates where supported, and retain unfinished Tasks' governing copies. If independent pins/discovery cannot be established, use a direct copy or report the actual blocker. These are documented options, not certification of the installed client.

## Consumer Project Guidance

Standalone use does not require AGENTS.md. Project/consumer instructions may refine Task paths, authority, checkpoints, domain rules and privacy without duplicating the lifecycle. The Skill reuses an already authorized private-storage mapping. Otherwise it offers canonical `05-results/private-evidence/` Yes/No/Other with local-only retention and temporary-loss consequences; Yes/Other grants presented configuration/exclusion together, No permits authorized temporary work outside Git. This is not blanket source-retention/disclosure authority. Necessary evidence/recovery limits need actual resolution, not compulsory persistence.

Every Git Snapshot/Checkpoint preserves the entire non-ignored Task Directory and applicable work after isolating restricted/non-tracked material, without unrelated staging or force-add. Allocate both ordinary and authorized private/temporary Reviewer paths; eligible results/Ledgers/originals remain ordinary, non-tracked work stays excluded. Ignored evidence is not Git-backed-up; temporary evidence may be lost. No historical Task migration is implied.

Optional continuity guidance:

> Once activated, retain Agentic Execution throughout the unfinished Task unless the human discontinues it. On recovery locate the actual governing revision, reread its entrypoint/Recovery and complete effective Definition, reconcile authority/pending work and preserve valid results. Never substitute installed revisions automatically.

This preserves existing activation, not routine-maintenance activation or Task authorization. [Start](../../plugins/general/agentic-execution/skills/agentic-execution/references/start-and-resume.md#skill-identity-and-continuity) records/reconstructs exact governing source/location. Normal updates affect new Tasks. [Conditional adoption](../../plugins/general/agentic-execution/skills/agentic-execution/references/recovery/adoption.md#conditional-opportunity-and-authority) may be offered on a meaningful remaining-work benefit, never merely a new installation. One actual human decision may authorize an attempt plus safe original fallback. Compare exact revisions/contract implications before authoritative changes; required affected reviews/approval reconciliation precede an effective switch. Incompatibility is legitimate, not a backward-compatibility requirement. Recover an exact original copy in isolated authorized storage without reverting unrelated repository content; no polling or repeated unchanged-candidate offers.

Legacy Ledger/HD/RT adoption uses that existing procedure with historical versions/mappings/maxima preserved; do not rewrite old records for current helpers. Actual installation/invocation, independence, interruption/recovery and consumer integration still require appropriate verification.

Domain Skills retain their methodology/safety/wider workflow; Agentic Execution governs the bounded Task. [Composition example](../../plugins/general/agentic-execution/skills/agentic-execution/references/examples/composed-consumer.md) is fictional, not authority or experimental evidence.
