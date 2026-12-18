# C01 Initial Discovery Batch Review

- **Task:** 02-codex-recovery-evalkit-hardening
- **Role / Scope:** discovery-batch / C01 initial Discovery gate
- **Lineage / Round:** reviewer-01 / D00-initial-r01
- **Submitted Snapshot:** `eb967dc286e970d8bc90e7420b95a9c5bb0f80c9`
- **Submitted histories:** Task Ledger LE001-LE004; Human Decisions HD001-HD003; empty Agentic Decisions history; Risk Tripwires RT001-RT003.
- **Governing installation:** repository-local `.agents/skills/agentic-execution/`, recoverable at commit `7d14f7186cc8ccff0f55cc01e5de2fbf5003a2ed`, Skill tree `dfee4345d640ec0247e38d2acbcd51b4377d7012`.

## Decision

**Accepted (C01 initial Discovery gate; Snapshot `eb967dc286e970d8bc90e7420b95a9c5bb0f80c9`).**

The submitted framing and initial Discovery queue are proportionate, cover the material unknowns, and provide meaningful planning completion conditions. No unresolved Critical, High, or Medium finding, missing mandatory initial-gate check, or decision required at this gate prevents acceptance.

This is initial queue acceptance only. D01-D05 remain pending. It is not Discovery readiness, Final Task Definition acceptance, Human Brief acceptance, Human Plan acceptance, launch, implementation-baseline approval, or acceptance of the discontinued Task. It grants no new access, inference, configuration, publication, or lifecycle authority.

## Contract and Reviewed Versions

Applied root `AGENTS.md` and the exact governing installation's complete `SKILL.md`, `references/review-protocol.md`, `references/reviewer-workspaces.md`, `references/discovery.md`, `references/task-artifacts.md`, and required Review Ledger/response-writer contracts. Relevant timestamp, shared-helper, recovery, Task Context, Reviewer-profile, evidence/checkpoint, Agentic Decisions, and Risk Tripwires contracts informed the checks. The current canonical candidate was not adopted.

Read these submitted artifacts completely from disk:

- [Request and material dialogue](../../../01-task/request.md), [Draft Brief](../../../01-task/task-brief.md), and [Draft Plan](../../../01-task/task-plan.md).
- [D00 orientation](../../../02-context/D00-initial-discovery/README.md), [living Discovery queue](../../../02-context/D00-initial-discovery/plan.md), and [Context index](../../../02-context/index.md).
- [Human Decisions HD001-HD003](../../../human-decisions.md), [empty Agentic Decisions history](../../../agentic-decisions.md), [RT001-RT003](../../../risk-tripwires.md), and [Task Ledger submitted prefix](../../../task-ledger.md#le004--prepare-d00-initial-r01-independent-discovery-submission).

`git ls-tree` identifies all ten submitted Task files in the Snapshot. Disk comparison showed only the later Task Ledger recovery-pointer update and LE005 invocation recording; LE001-LE004 and other submitted substance were unchanged. Those later events are not part of this verdict's submitted prefix. Reviewer workspace writes are separate from the frozen submission.

`git rev-parse` verified the governing tree above and its matching canonical source at `99bc92ff02bd5da78ea4dcb134dd99d0cef0df83`. The Snapshot's current canonical Skill tree is the distinct `95327e9159ae138e1fb5a9d3fc5a4328c4bdcaa3`. Installed required review files and writer/ledger entrypoints matched governing-tree blob identities. Relevant experiment and EvalKit source blobs on disk matched the Snapshot. Tree identity establishes source identity, not baseline approval or runtime behavior.

## Initial-Gate Assessment

| Check | Assessment and evidence |
| --- | --- |
| Framing and scope fidelity | Request G01/G02 and Brief O01-O03 preserve the bounded recovery, directory confidentiality and provider transport outcome. Root-only integration, persistent session-ID registration/replacement, current-artifact restoration, independent Codex/Skill/EvalKit ownership, and the accepted stale-registration limitation are explicit. No Reviewer restoration, second state source, generic secret framework, compatibility switch, or extra lifecycle gate is proposed. |
| Orientation and proportionality | D00 is bounded source orientation, not implementation or a new experiment. Its report distinguishes marker feasibility from semantic recovery and states unverified automatic/TUI behavior. The queue seeks decision-relevant evidence rather than exhaustive research or execution of the Objectives. |
| Coverage and completion conditions | Queue D01 covers exact baseline alternatives and retained/rejected candidate scope. D02 covers existing recovery owners, authoritative artifact selection, root identity, permissions, packaging and failure behavior. D03 covers automatic/TUI and semantic recovery, controlled prior-failure regression, source/runtime identity and essential access/transport prerequisites. D04 covers recognized confidential artifacts, applicable Git ignores, pre-read ordering, valid identity/source semantics and limitations. D05 covers endpoint branches, examples/tests, unchanged constraints and the existing assurance obligations. Conditions require identifiable planning answers or an honest blocker, not merely reading files. |
| Choices and risks | Fixed Human requirements are separated from open Discovery questions and later approval. RT001-RT003 have observable authority, runtime/confounding, and sensitive-read/copy triggers with proposed bounded responses. They do not grant execution permission. The empty AD history is valid: no material autonomous baseline selection, evidence exclusion, or additional accepted limitation is established in the submitted orientation. |
| Profiles and sequence | Request Exchanges 1-2 and HD002 confirm all three Codex Reviewer roles as Sol Max; HD003 separately confirms Sol High continuation for Discovery/Definition. Queue and Plan require initial independent acceptance before D01-D05 and mandatory Discovery/Definition and distinct Human Brief/Plan acceptance plus launch before implementation or an Execution Plan. Confirmation is requested-profile authority, not self-attested runtime proof. |
| Preservation and confidentiality | Git mode and complete non-ignored Task preservation are explicit. `git check-ignore -v` and tracked/staged-file checks establish runtime, Task private storage and experiment raw-evidence exclusion. Source/diff checks found no change to the previous Task, experiment, governing Skill, or candidate implementation. Private evidence is local, not Git-backed; publication of the experiment/raw evidence is prohibited. Publication verification, separate Playwright CLI Skill removal verification and accepted local filesystem permission risk are not expanded into new operational requirements. |

D05's assurance coverage inventories existing required verification and publication boundaries; it does not perform those audits during Discovery or introduce another gate. Unknowns explicitly assigned to D01-D05 do not become missing completed results at this initial gate. They must still be investigated or resolved with evidence before readiness.

## Primary Evidence and Verification

- [Experiment registration (historical source)](../../../../../../../plugins/general/agentic-execution/evals/experiments/codex-compaction-hook/README.md#historical-sources), [lookup/identity code (historical source)](../../../../../../../plugins/general/agentic-execution/evals/experiments/codex-compaction-hook/README.md#historical-sources), and [hook (historical source)](../../../../../../../plugins/general/agentic-execution/evals/experiments/codex-compaction-hook/README.md#historical-sources): `activate.main` enforces the experimental root/child identity distinction and refuses changed persistent fields; `registration_path` hashes session/thread identity; `restore` emits only a marker for `SessionStart(source="compact")`. These are not the requested production session-ID filename, replacement, or Task Context implementation. D02 explicitly owns that distinction.
- [Live harness (historical source)](../../../../../../../plugins/general/agentic-execution/evals/experiments/codex-compaction-hook/README.md#historical-sources), [manual harness (historical source)](../../../../../../../plugins/general/agentic-execution/evals/experiments/codex-compaction-hook/README.md#historical-sources), [observer (historical source)](../../../../../../../plugins/general/agentic-execution/evals/experiments/codex-compaction-hook/README.md#historical-sources), and [mechanical tests (historical source)](../../../../../../../plugins/general/agentic-execution/evals/experiments/codex-compaction-hook/README.md#historical-sources): inspected their actual event, trust, isolation and capture paths. The live harness uses `thread/compact/start`; the existing marker path does not establish semantic recovery or automatic/TUI evidence.
- Bounded allowlisted retained result and individual hook-event checks are documented, with source identities and limits, in [private primary evidence checks](../../../private-evidence/reviewer-workspaces/C01-discovery/primary-evidence-checks.md). Restricted observations were not transferred into ordinary records. The engineering consequence is to retain preliminary root feasibility while requiring D02/D03's planned contract and controlled recovery verification.
- [snapshot.py](../../../../../../../plugins/general/agentic-execution/evals/evalkit/snapshot.py), `_capture_directory` at line 161: recursively reads file contents before any recognized-confidential-artifact or applicable Git-ignore validation. `_capture_git`, `_capture_worktree`, `content_fingerprint` and `freeze` establish the distinct selection/identity/storage contracts that O02 must preserve. [Existing snapshot tests](../../../../../../../plugins/general/agentic-execution/evals/tests/test_snapshot.py) provide the regression owner. O02's proposed sensitive-read sentinels and absent-store assertions address the actual ordering guarantee.
- [config.py](../../../../../../../plugins/general/agentic-execution/evals/evalkit/config.py), `_codex_import` at line 68: the shared explicit/imported provider branch accepts HTTP and HTTPS while checking hostname, userinfo, query and fragment. [Provider fixtures](../../../../../../../plugins/general/agentic-execution/evals/tests/test_prepare.py), `test_optional_provider_import_and_frozen_catalog_file_auth` and `test_standard_provider_and_unsupported_authentication`, and [existing examples](../../../../../../../plugins/general/agentic-execution/evals/experiment.example.toml) give applicable positive and remaining-constraint coverage. O03/D05 require HTTP rejection, including localhost, without weakening those other constraints.
- [Maintenance guidance](../../../../../../../docs/agentic-execution/README.md) already requires complete affected Skill/architecture audit and full applicable regression/reference/example/manifest/packaging checks. The Plan retains these existing duties without reopening the confidentiality architecture or treating an offline test as installed-client proof.

## Findings

No blocking findings or required corrections identified for this initial submission. No earlier findings were supplied for disposition; no finding IDs are invented.

## Pending Decisions and Obligations

- D01 must investigate alternatives and produce a justified exact baseline/retained-scope proposal. Neither the governing installation nor current canonical candidate is automatically an approved implementation baseline; the discontinued Task remains untouched and unaccepted by this Task.
- D02-D05 must resolve their technical planning questions and reflect material findings in the drafts. These are existing Discovery responsibilities, not additional Human approval gates.
- Any additional private-source access, live inference, trust/configuration change, installation, or permission expansion requires actual applicable authorization. D03 must establish permitted prior-failure inputs and safe runtime/TLS prerequisites, or retain a blocker for affected claims.
- Discovery readiness and independent Final Task Definition review remain outstanding, followed by separately identifiable Human Brief/Plan decisions and explicit launch. Publication, public merge and release remain separately reserved; neither this request nor this review supplies them.

## Access and Evidence Limits

No mandatory initial-gate input was inaccessible. No live inference, compaction, runtime registration, dependency installation, configuration change, delegation, external action, commit, push, or publication was performed. No credentials, saved transcripts or protocol logs were opened. Existing tests were inspected, not executed; their historical pass counts were not treated as this review's results.

Retained experiment reads were limited to allowlisted result and hook-event fields. Actual automatic/TUI compaction, semantic Task recovery, full shell-ID stability and the prior-failure regression were not established here. The probe's parser-rejection claim was not independently verified from the permitted fields; a root marker can originate from its separate SessionStart path and cannot prove PostCompact injection. These are disclosed limits covered by pending D02/D03, not missing results required for initial queue acceptance.

Host invocation/effective settings and native completion require the Executor's host evidence, not Reviewer self-attestation or workspace existence. Review working checks are retained in the assigned [Review Ledger](../../reviewer-workspaces/C01-discovery/review-ledger.md); this immutable original alone contains the gate verdict.
