# Reusable Behavioral Evaluation Infrastructure — agreed scope for Agentic Execution 0.4

**Status:** Agreed research-tool development scope, 2026-12-02. Implementation and live experiment execution require a separate launch instruction. This is a development brief, not an operational Skill contract or a new release gate.

## 1. Intended Outcome

Enable reproducible, observable and resource-efficient behavioral evaluations of Agentic Execution across supported environments, Skill snapshots, model profiles and runtime configurations.

Substantially reduce manual controller effort by transferring as many reliably deterministic responsibilities as practical to reusable software infrastructure while preserving experimental integrity, independent verification and human authority.

Enable consistent measurement, historical replay and meaningful comparison of experimental results without requiring new campaign-specific tooling for already supported evaluation scenarios.

The intended product is a focused research tool for Agentic Execution, not a general evaluation platform. Its design is grounded in the completed experiments and independent trace analysis. Add capabilities when demonstrated needs justify them.

## 2. Research basis and release direction

The experimental 0.3.2 changes are intended to be incorporated into 0.4.0 rather than released separately. Preserve the 0.3.2 development branch as a recoverable experimental reference point. Main remains unchanged until separately authorized. Inspect actual Git ancestry and reconcile the development branches before implementation; this document does not authorize a merge, rebase or release.

The existing [v0.4 proposal](proposal.md) records earlier research candidates. Its assumption of a separate 0.3.2 release is superseded by the direction above. Its remaining candidates still require architectural reassessment, not automatic implementation.

Historical trace analysis, its metrics, findings F01–F21, recommendations A01–A12 and script inventory belong in the private research project. Preserve their original contents and source revisions there; select explicit local evidence paths for replay. Public infrastructure must not depend on access to that project.

These are research findings and recommendations, not automatically approved changes to the operational Skill. One complete native lifecycle pair does not establish an isolated causal Skill effect. Preserve the historical publications, corrected accounting and their respective measurement boundaries.

Core principles:

- Outcome Integrity — enforce.
- Execution Efficiency — optimize.
- Waiting is a runtime responsibility, not a reasoning responsibility.
- Deterministic where possible, agentic where valuable.
- Human attention and total cost per verified outcome matter more than local token savings.

## 3. Key Results

| ID   | Required result                                                                                                                                                                                                     |
| ---- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| KR01 | Reproducible preparation of isolated experiments from explicitly selected scenarios, immutable Skill snapshots and runtime configurations.                                                                          |
| KR02 | Deterministic software owns routine preparation, collection, correlation, waiting, exact response capture, mechanical checks and reporting wherever feasible; semantic decisions remain with the appropriate actor. |
| KR03 | Preserve complete available experimental evidence with explicit provenance, identities, coverage, integrity checks and recoverable boundaries.                                                                      |
| KR04 | Automatically generate consistent resource metrics and comparative reports, including token accounting and measurement limitations.                                                                                 |
| KR05 | Replay preserved historical traces offline and reproduce independently established metrics using documented definitions.                                                                                            |
| KR06 | Run a supported experiment on a different computer without modifying infrastructure source code; only configuration, supported dependencies and authorized local setup may differ.                                  |
| KR07 | Compare Skill snapshots, Executor/Reviewer profiles and runtime configurations without hardcoded experimental arms or model IDs.                                                                                    |
| KR08 | Establish actual Codex runtime integration through an authorized live Lifecycle Evaluation or a separately authorized bounded smoke test, distinct from offline tests.                                              |
| KR09 | Keep a clear adapter boundary for eventual Claude Code support without implementing a new Claude Code integration in this task.                                                                                     |
| KR10 | Accept committed and uncommitted Skill sources without requiring a commit or modifying the source checkout.                                                                                                         |
| KR11 | Freeze, fingerprint and compare the effective Baseline and Candidate Skill contents and relevant dependencies, retaining provenance where available.                                                                |
| KR12 | Provide a reusable Light Lifecycle Experiment exercising all applicable genuine lifecycle guarantees, with a much smaller substantive workload.                                                                     |
| KR13 | Compare new runs with compatible historical results without rerunning the historical experiments; report differences in conditions and metric coverage.                                                             |

## 4. Placement and scope boundaries

Keep development-only infrastructure inside the existing plugin-level directory:

`plugins/general/agentic-execution/evals/`

Operational Skill files remain separate. Public evaluation code, synthetic scenarios/tests and neutral examples stay here. Historical results, actual configuration, raw runs, research and development reviews belong in a private data project. Preserve them before removing redundant public-checkout copies; raw runs are excluded from Git and formatting.

A possible internal organization is a small Python core, runtime adapters, scenarios, tests, results and ignored runs. Choose actual modules, packages, configuration format and entrypoints according to implementation needs. Avoid unnecessary dependency, packaging or directory complexity. Prefer a simple CLI and documented reproducible commands. Python standard-library logic is preferred where practical; justify additional dependencies.

The existing separate Agentic Execution, Browser Research and de-stromwechsel plugins remain separate. No plugin consolidation, shared repository-wide evaluation infrastructure or separate Evaluation Skill. Keep reusable logic reasonably isolated but extract common infrastructure only when actual reuse justifies it.

In scope: Agentic Execution evaluations, offline replay, Codex integration, portable configuration, scenario preparation, evidence, analysis, verification, reporting and the Light Lifecycle scenario.

Out of scope: changes to the operational Skill, a universal workflow engine, implementation of the complete 0.4 architecture, new Claude Code integration, other Skill evaluation suites, web UI/dashboard, automatic public publication, and a new large behavioral campaign. Preserve existing legacy evaluation functionality; do not silently remove or break existing supported paths.

## 5. Functional responsibilities

The following are responsibility boundaries, not a mandatory module count.

1. **Preparation:** assemble equivalent synthetic fixtures, exact snapshots, isolated destinations and controller-owned manifests; validate configuration, fingerprints, permissions and preflight conditions before inference.
2. **Codex runtime adapter:** support the relevant actual client routes, including persistent App Server sessions for full lifecycle runs and compatibility with existing CLI evidence. Capture requests, events, effective profiles, invocation lineage, interruption and authorized continuation. Do not silently retry or change configurations. A future Claude Code adapter should be able to use the core without Codex-specific logic spreading through it; no speculative full abstraction or new Claude Code implementation now.
3. **Event supervisor:** perform passive waiting and material-event filtering below model reasoning wherever the host permits. Handle child completion, error, human input, cancellation, deadlines, duplicate events, interruption and reconciliation with explicit capability limits. Never lose meaningful events or infer permission or acceptance. Normal native wake was demonstrated only by a targeted probe; failure/race paths and external controller wake remain unverified. If a host still returns control on liveness-only events, disclose and measure that limitation rather than claim it is solved.
4. **Evidence and trace collection:** preserve raw protected captures, source boundaries, exact native reviewer responses, response hashes, event identity, timestamps and provenance. Distinguish attempts, retained contexts, terminal status, verdict and actual reviewed scope. Preserve content, not just hashes or summaries. Use appropriate isolation and controller-owned evidence protection.
5. **Normalization, metrics and analysis:** correlate actual events, maintain explicit source and schema versions, provide scoped resource accounting and targeted evidence extraction. Distinguish unknown, unobservable and unclassified cases. Use deterministic parsing and safe offline replay rather than repeatedly loading raw traces into a model.
6. **Evidence verification and grading:** independently derive expected synthetic outcomes; mechanically verify ordered records, multiplicity, exact arithmetic, version identity and evidence integrity. Never execute returned agent-authored programs in offline assessment. Do not equate mechanical success, completed turns or role labels with semantic acceptance, reviewer independence or authority.
7. **Reporting:** generate comparable private quantitative reports, coverage, evidence inventory, configuration differences and integrity dispositions from structured results. Keep semantic findings, interpretations and hypotheses separately identified. A narrow human/controller decision interface supplies actual questions and provenance-linked responses; no automatic semantic verdicts or publication.

## 6. Skill snapshots and comparison configuration

Compare actual effective Skill contents, not merely Git history or version labels. Accept Baseline and Candidate sources independently: Git commit, branch, tag, local uncommitted source tree or local complete Skill directory. Main is a useful default comparison reference, not a required baseline. The same snapshot may be used for both conditions when studying model or runtime differences.

Resolve Git references once during preparation and record the full commit identity when available. Capture the effective local contents, including relevant uncommitted additions, modifications and deletions. Freeze a complete copy of the authorized Skill and necessary in-scope dependencies with a deterministic content manifest/fingerprint. A Git SHA alone cannot identify uncommitted content. Detect inconsistent capture or changed source during preparation. Do not include unrelated repository changes, secrets, private files or irrelevant evaluation artifacts. Preserve package licenses and supported discovery semantics. Verify actual evaluated copies against the frozen manifest.

Provide a content-level comparison of Baseline and Candidate snapshots, identifying added, removed and changed relevant files. Record Git provenance and dirty-source status separately from effective content identity. Do not require a commit, stash, checkout alteration or publication to evaluate local edits.

Configurable experiment metadata includes a neutral optional environment name, scenario identity, selected snapshots, harness/version and capabilities, requested/effective Executor and Reviewer profiles and efforts, controller profile where observable, runtime paths, evidence storage, isolation, deadlines, and experimental strategy or order when applicable. Do not hardcode a machine, account, binary location or model identifier. Validate supported profiles rather than infer them from labels. Keep neutral environment names local unless their publication is explicitly authorized.

Comparison reports must surface material configuration and source differences. Comparing a new condition against a historical run with different environment, model, batch strategy, interruptions or runtime cannot establish an isolated causal effect. Reuse compatible historical measurements with their original definitions and coverage; do not silently pool incompatible results.

## 7. Supported experiment profiles

| Profile                       | Purpose and scope                                                                                                                                                                                                                                          |
| ----------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Capability Probe              | Target a single runtime capability, such as automatic wake, failure, cancellation or delivery. Typically minutes; keep separate from natural Task behavior.                                                                                                |
| Focused Behavioral Evaluation | Evaluate a specific contract obligation or decision, using existing B01–B05 and N01 scenarios and evidence. Preserve their original limitations and expected outcomes.                                                                                     |
| Light Lifecycle Experiment    | New, small independently authored synthetic Task with a simple verifiable output; genuine applicable Discovery, Definition, execution, independent reviews, Final Substantive and Completeness reviews, delegated or actual human acceptance, and closure. |
| Full Lifecycle Experiment     | Support the existing synthetic Stocktake Reconciliation scenario, including actual lifecycle, strategy selection, independent verification and acceptance.                                                                                                 |

The Light scenario should aim for roughly one to two hours per complete Task with the Luna Max Executor / Sol High Reviewer configuration as a design target, not a guaranteed duration or forced cutoff. Reduce substantive complexity, not mandatory guarantees. Do not hardcode one batch or a maximum number of reviews merely to reach the time target. Actual duration is an experimental measurement; design and document expected result and independent verifier before execution. Preserve the existing Full scenario and historical fixtures without retroactively changing expectations.

Allow comparisons using different explicitly supported model profiles (for example Luna Max versus Terra Low Executor with the same Sol High Reviewer) or identical snapshots with different configurations. These are illustrative research configurations, not mandated model selections or authorizations to consume inference quota.

## 8. Required measurement and reporting coverage

Use the independently corrected definitions and source limitations of the published research. Collect the following wherever observable, with explicit coverage and missing-value handling:

| Group                 | Measures                                                                                                                                                   |
| --------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Token accounting      | Input, cached input, nominal uncached input, output, reasoning inclusion, compaction response usage, observed response/turn/context counters and coverage. |
| Actors                | Executor, each Reviewer invocation/context, Controller; actor-scoped resource and activity totals.                                                         |
| Execution             | Turns, responses, outer tool calls and distinguishable nested operations.                                                                                  |
| Reviews               | Actual dispatches, attempts, contexts, interruptions, terminal responses, verdicts, triggers and acceptance scope where evidenced.                         |
| Lifecycle             | Phases, batches, checkpoints, authority and acceptance states.                                                                                             |
| Context and artifacts | Compactions, observable reads, repeated actor/path/version reads, content exposure where defensible, artifact count, size and growth.                      |
| Waiting               | Blocking waits, pending and child-active intervals, transport callbacks, material events and continuation paths.                                           |
| Recovery              | Actual interruptions, compaction, resumptions, reconciled state and unresolved uncertainty.                                                                |
| Time                  | Wall span, active-turn duration, observable wait/idle intervals with separate clocks and overlap boundaries.                                               |
| Controller            | Inference, tool calls, transport calls, decisions, interventions and explicit measurement windows.                                                         |
| Integrity             | Substantive verification, evidence fidelity, independent review, human authority and unresolved obligations.                                               |
| Information Value     | Operation purpose, necessity, avoidability, evidence, confidence and classification coverage when assessed.                                                |

Cached input is included in input; reasoning may be included in output. Reconcile per-response usage with cumulative counters, including compaction responses and resets. Do not double count or assume actor totals are nonoverlapping. Do not arbitrarily allocate tokens from a mixed response to individual operations. Do not sum overlapping time intervals or infer monetary costs without a defensible basis. Repeated reads are not automatically redundant. Mechanical counts are not semantic assessments. Show unclassified quantities and unavailable evidence.

Generate machine-readable metrics and readable comparative reports, with absolute values and meaningful deltas, per actor/phase/invocation where evidence permits. Keep measurement definitions and compatibility visible. Report unsuccessful, interrupted and ungraded runs as such. Include comparison against previous saved results without requiring the original experiments to run again.

## 9. Reuse and preservation

Inspect existing tracked evaluation code and all three generations of preserved experimental/analytical assets: the initial macOS campaign, the native lifecycle campaign/runtime adaptations, and the independent trace analysis. Use the published script inventory and infrastructure requirements to locate useful logic; the separately authorized local launch may supply precise protected evidence locations. Read source before importing or running helpers; many historical scripts are mutating or launch inference.

Reuse proven parsing, accounting, correlation, capture, supervision, verification and reporting logic rather than copying all historical scripts into production modules. Remove campaign-specific assumptions from reusable code. Preserve historical scripts, snapshots, manifests and publications unchanged. Do not regenerate or modify historical Task records. New derived analysis or replay outputs belong in separate destinations.

## 10. Verification and acceptance

**Technical implementation:** supported scenario preparation, snapshot pinning including uncommitted sources, Codex adapter, supervisor, evidence, metrics, verification and reporting are usable through documented commands. The future Claude Code boundary is identifiable. Existing evaluation paths are maintained or explicitly and compatibly migrated.

**Deterministic verification:** unit and integration tests cover the published infrastructure requirements, including response/compaction accounting, repeated cumulative counters, exact response persistence, interrupted/retained attempts, missing or duplicate events, out-of-order events, capture boundaries, failed preflight, snapshot identity, portable configuration and independent expected-result checks. Historical replay processes the preserved actual traces and reproduces the corrected metrics for compatible scopes. Explain any discrepancies rather than fitting expected numbers. Tests establish mechanics, not live model behavior.

**Operational verification:** establish actual Codex runtime integration through an authorized live Lifecycle Evaluation or a separately authorized bounded smoke test. Capability Probes are optional targeted investigations, not prerequisites for Lifecycle Evaluations. Unverified automatic wake does not prevent a Lifecycle Evaluation when an effective native blocking fallback is available under the governing waiting contract. Preserve mandatory isolation, authorization, evidence integrity and runtime profile verification. Record actual integration evidence and limitations; declare KR08 satisfied only when sufficient live evidence exists. Do not automatically launch the Light or Full comparative campaign as part of implementation. The final portability acceptance criterion is a supported synthetic experiment on a different computer with the same infrastructure source, using selected profiles and a generated comparative report without new campaign-specific tooling. The implementing agent may complete technical verification and deliver a ready-to-test result before this human acceptance; do not claim the cross-computer test has occurred until evidenced.

**Research sufficiency:** stop when the supported evaluation scenarios can be prepared, executed, supervised, captured, measured and compared without reimplementing already supported mechanics. Prioritize material defects and unresolved guarantees over cosmetic changes or repeated verification. Document limitations of actual host capabilities and any deferred acceptance checks.

## 11. Development launch and continuity

Use a fresh development session with the local repository and authorized access to preserved assets. No Agentic Execution self-installation or activation for this infrastructure assignment. The separate launch prompt should direct the developer to this document as the durable agreed scope, the research publication, applicable repository instructions and actual local evidence inventory.

Suggested execution strategy: focused orientation and technical design; implementation; deterministic tests; historical replay; independent review of the affected architecture and implementation; correction and affected verification; final delivery with actual limitations and evidence. Avoid imposing the full operational lifecycle or duplicating Task artifacts. No additional review loops for cosmetic-only changes. Live inference, integration of branches, implementation commits and publication follow the explicit launch authorization, not this document.

After context compaction, interruption or resumption, reread this brief and the applicable repository instructions, recover the actual current Git/source state, implementation decisions, verified results, pending checks and review status from durable local records, then continue the next authorized action. Retain the same intended outcome, scope and acceptance criteria. Keep a concise recoverable progress record in an appropriate local location; do not require a parallel lifecycle ledger. Recompute affected or uncertain measurements and rerun affected verification when evidence or source changes; reuse verified results whose basis remains valid. Do not restart completed implementation or replay merely because context changed. Do not silently weaken criteria or expand authority.

A future dogfooding task may use a separately pinned governing Agentic Execution Skill distinct from the Skill being evaluated or developed; that is not part of this assignment.

## 12. Public information boundaries

Apply the repository's AGENTS.md to every branch, file, example, test, commit and report. Use only independently authored synthetic inputs and evidence explicitly eligible for public distribution. Keep raw traces, native identifiers, private paths, configuration, account/authentication data, unrelated context and protected derived datasets local. Information from non-public contexts is excluded even if anonymized, aggregated or generalized. Environment names and other metadata require independent publication eligibility; use neutral fictional examples. Separate collection, analysis and publication authorization. Do not automatically publish results. Preserve evidence and report limitations truthfully.

## 13. Subsequent tasks

After infrastructure implementation and acceptance, separately define Agentic Execution 0.4 architecture using the prior proposals, 0.3.2 experimental development and the independent research recommendations. Prioritize exact response capture, truthful runtime recovery facts, material-event supervision, acceptance impact, concise authoritative state, progressive disclosure, deterministic records, proportionate batch/review strategy, human attention and behavioral regression. Native goal integration remains an untested optional research direction. These are inputs to a later architectural decision, not additional implementation scope here.
