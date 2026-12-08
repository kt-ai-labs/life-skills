# Multi-Agent Execution 0.1 — Self-organizing agentic teams

**Status:** Exploratory proposal / brain dump, 2026-12-08. Not an approved implementation scope, operational contract, or release commitment.

## Executive summary

**Coordination is necessary. A continuously reasoning coordinator is not.**

Explore a separate Multi-Agent Execution consumer of Agentic Execution: autonomous, preferably interchangeable Executors pull eligible Work Items from a shared, adaptive plan. Deterministic mechanisms enforce claims, dependencies, resource exclusions and lifecycle transitions. A Planner/Replanner performs semantic planning only where it has information value. Independent Reviewers correct plans before execution and results after execution; they also assess whether verified findings invalidate the remaining plan. Risk-based routing avoids invoking a Replanner for ordinary progress.

The intended outcome is a trustworthy integrated result with lower **Total Cost per Verified Outcome** and minimal human attention, not maximum concurrency or minimum raw execution time. The primary evaluation questions are whether a practically usable system reliably completes real work under a stated budget, and what obtaining a verified result actually costs, including unsuccessful attempts.

Evaluate this on a small, deliberately selected corpus of real, substantial, long-horizon tasks, including cross-disciplinary work. The primary unit of evaluation is the **deployed agentic system** (harness, models, effort, native search and tools, Skills, persistence and recovery), not an isolated LLM. First compare execution from a frozen Task Definition; then compare the complete lifecycle from an authentic initial request, using a reproducible, evidence-grounded user-response protocol for discovery and decisions. Synthetic fixtures remain useful for testing individual mechanisms; simulated responses can support replay of real work, but neither substitutes for evidence of reliable real-world execution. **The research target is not merely the ability to solve tasks, but the ability to carry work through to a verified outcome under realistic conditions.**

**Centralized intent. Decentralized execution. Independent verification. Deterministic coordination. Risk-driven adaptation.**

The key hypothesis is that shared durable state and pull-based allocation can replace routine LLM-to-LLM management. This is not a claim that hierarchies are always inferior, that the approach is novel, or that its cost advantage is established. Closely related research already exists (especially DeLM and LATTE); the research opportunity concerns the combination of decentralization, verified progress, adaptive planning and recoverability.

## 1. Design principles

| Principle | Consequence |
| --- | --- |
| Outcome integrity | All work contributes to the approved overall outcome; verify integration and completeness, not just individual items. |
| Self-organization | Workers select eligible work through a shared contract rather than receiving continuous instructions from a manager. |
| Interchangeability | Prefer workers with comparable capabilities, tools and access for eligible items; preserve state so another qualified worker can resume. Equal quality is not assumed. |
| Two-stage independent verification | Preserve planning review and post-execution review, each with a correction loop. Earlier defects can propagate; acceptance of a plan does not establish correct execution. |
| Human authority | Preserve approval, scope, privacy, pause/stop, reserved decisions and final acceptance. |
| Deterministic where possible | No model calls merely to select an eligible item, record progress, resolve known dependencies or route a structured risk assessment. |
| Progressive disclosure and information value | Start with outcomes, decisions and relevant changes; expose details by stable reference. Reason, research or communicate further only when it can materially change a decision or result. |
| Recovery and continuity | Persist sufficient state, provenance and accepted versions to resume after interruption, replace a worker or reconcile changed conditions. |

Start with a small pool of capable Executors, not an unrestricted swarm or a replica of a human corporate hierarchy. Human self-managing teams are inspiration, not a requirement to reproduce Scrum roles and ceremonies. Cross-functionality does not require identical expertise among humans; comparable AI worker capabilities are a separate engineering hypothesis.

### Relationship to Agentic Execution

Reuse the [Agentic Execution Skill](../../../plugins/general/agentic-execution/skills/agentic-execution/SKILL.md) and its governing lifecycle instead of reimplementing definition, planning, reviews, corrections, evidence or recovery. A Work Item can become a bounded delegated Task, or another explicitly supported unit of composition; research the smallest correct boundary. The parent consumer owns cross-item coordination and overall integration, not the internal lifecycle of a delegated Task. Preserve existing standalone execution.

No change to Agentic Execution 0.4/0.5 or plugin implementation is authorized here. See [repository engineering principles](../../../AGENTS.md).

## 2. Architecture at a glance

```mermaid
flowchart TD
    H["Human / authorized intent"] --> P["Planner: discovery and coarse decomposition"]
    P --> S["Versioned shared plan, evidence and Work Items"]
    S <--> D["Deterministic claim / readiness protocol"]
    D <--> X1["Executor A: native lifecycle"]
    D <--> X2["Executor B: native lifecycle"]
    D <--> X3["Executor N: native lifecycle"]
    X1 --> V["Independent reviews and verified results"]
    X2 --> V
    X3 --> V
    V --> R["Deterministic admission and risk routing"]
    R -->|Low| S
    R -->|Medium| I["Bounded impact assessment"]
    I -->|No material change| S
    I -->|Replan needed| RP["On-demand Replanner"]
    R -->|High| RP
    RP -->|Reviewed, authorized plan revision| S
    S -->|All applicable work verified| F["Integrated outcome and final independent verification"]
    F --> H
```

Conceptual diagram: each Executor has its own planning and execution review gates. The shared review node is not a centralized manager or single final gate. Risk routing and result admission may be atomic state transitions rather than separate processes.

| Component | Responsibility |
| --- | --- |
| Planner | Understand intent, investigate uncertainties, derive coarse Work Items, priorities, assumptions, dependencies and integration obligations. May delegate focused research when needed; does not micromanage execution. |
| Shared plan / state | Canonical, versioned coordination substrate: Work Items, evidence references, readiness, claims, verified outcomes, risk dispositions and plan changes. |
| Claim protocol / dispatcher | Deterministically reserve eligible work; enforce concurrency, priority, authority and resource constraints. Could be a helper called by workers rather than a running service. |
| Executor | Pull work, plan local batches, request independent reviews, execute natively, correct findings, checkpoint and preserve evidence. |
| Independent Reviewer | Verify applicable plans and outcomes, retain independent evidence and assess plan-impact risk without modifying the parent plan. |
| Impact Assessor | Optional, short, focused semantic assessment for material uncertainty; decide whether wider planning is warranted, not perform general supervision. |
| Replanner | On demand, reconcile verified evidence with remaining objectives, assumptions, Work Items and dependencies; propose a bounded plan revision. May delegate targeted investigations. |
| Integration / final verification | Assemble the complete result and check cross-item consistency, coverage and overall outcome using applicable independent and human acceptance requirements. |

## 3. Work Items and autonomous execution

### 3.1 Coarse plan and pull-based coordination

Parent discovery and planning establish enough context to make sound allocation decisions without doing all future detailed batch planning. A Work Item specifies its objective, expected evidence or output, prerequisites, relevant assumptions, priority, authorization and known conflicts/resource boundaries. Link to evidence instead of copying discovery wholesale.

A candidate readiness rule: the item remains authorized and unclaimed; required predecessor outputs have been verified and admitted at compatible versions; unresolved risk does not block the item; required resources are available; concurrency and budget constraints permit work. A deterministic transaction claims it and binds the worker to the effective plan/item revision. Priority applies among eligible items, not as permission to bypass prerequisites.

If no item is ready, genuinely wait, suspend or exit according to host capabilities; do not generate filler work or repeatedly reason about the empty queue. Distinguish temporary lack of work, deadlock, exhausted budget and overall completion.

A dependency-aware work pool is the conceptual model; FIFO queues, DAGs, event-driven activation, local file-backed state or transactional storage are implementation options, not decisions. A separate dispatcher service may be unnecessary.

Illustrative states: blocked → ready → claimed → in progress → locally verified → admitted. Rejected, suspended, invalidated and superseded outcomes need explicit dispositions. Local verification alone must not release downstream work before parent-level admission and applicable risk checks. The exact states and their mapping to the existing lifecycle remain open.

### 3.2 Preserve both verification gates

```mermaid
flowchart TD
    C["Claim eligible Work Item"] --> BP["Local batch planning"]
    BP --> PR{"Independent planning review"}
    PR -->|Changes required| BP
    PR -->|Accepted| E["Native execution"]
    E --> BR{"Independent batch review"}
    BR -->|Changes required| FIX["Correct work"]
    FIX --> BR
    BR -->|Accepted| CP["Verified checkpoint + plan-impact assessment"]
    CP --> N{"More authorized local batches?"}
    N -->|Yes, ready| BP
    N -->|No| O["Publish verified Work Item outcome"]
```

Plan review is preventive; execution review is detective and corrective. Neither can replace the other. If execution correction changes the accepted plan materially, return to the applicable planning gate, not merely to result review. The diagram abstracts required authority, task-definition and final gates; the governing Agentic Execution contract remains authoritative.

Investigate reuse of independent reviewer context across planning and result review for the same Work Item or batch. Existing recoverable Reviewer Workspaces and correction rounds are a starting point, not evidence that cross-role reuse is already supported. Preserve role-specific obligations, original reports, reviewed versions, independence and recovery; test whether reuse creates anchoring or confirmation bias. Retain the ability to use a fresh Reviewer when warranted.

### 3.3 Durable shared state, not manager conversations

Publish meaningful state transitions and compact evidence references. A worker consumes the relevant current plan slice, dependency results, constraints and required local context; the entire team's transcripts are not its default input. Detailed records remain available for correction, review and recovery. No routine status summaries to a manager, repeated paraphrasing or peer-to-peer chatter are presumed necessary.

## 4. Risk-driven adaptive replanning

### 4.1 Reuse the reviewer's information

A Reviewer accepting the completed batch has already examined the approved method and actual evidence. Give it a proportionate view of parent discovery, relevant assumptions, dependency edges and pending Work Items. Ask it to assess whether new verified evidence changes those assumptions, dependencies, required outputs or parallelization opportunities. Do not ask it to redesign the parent plan.

This is distinct from whether the work was done correctly: an accepted negative research finding can invalidate the remaining plan, while a corrected execution defect may have no wider impact. Reuse the Reviewer Workspace where safe, but do not assume it knows the whole latest plan. Incomplete or stale relevant context must not silently become Low risk.

Prefer a concise structured addition to existing review evidence (or a linked small record if separation is required), not a second lengthy report. Illustrative fields only:

```yaml
plan_impact:
  assessed_plan_revision: P03
  risk: high
  affected_work_items: [W04, W07]
  affected_assumptions: [A03]
  evidence_refs: [E12]
  rationale: >
    Verified evidence invalidates an assumption used by two pending items.
  coverage_limitations: []
```

No new schema or required record is approved. Evidence references, affected identities, plan revision and concise rationale should be sufficient for a downstream decision without reconstructing the review.

### 4.2 Deterministic risk routing

| Plan-impact risk | Candidate action |
| --- | --- |
| Low | Admit eligible verified progress and update known readiness mechanically; no additional LLM call. |
| Medium | Temporarily hold potentially affected work; invoke a bounded, focused LLM impact assessment. Clear the hold only with an evidenced disposition or escalate to replanning. |
| High | Hold affected work and invoke the Replanner directly. |
| Missing, stale, invalid or insufficient assessment | Do not default to Low; block affected admission or release and obtain an adequate assessment. |

Review findings severity and plan-impact risk are different classifications. A Changes Required verdict triggers the applicable correction loop; preserve any early impact signal and reassess it after correction. Do not admit unaccepted evidence as verified. Urgent safety or authority concerns follow their applicable gates regardless of risk label.

When an accepted result merely satisfies a known prerequisite, no Replanner is needed. When new information may change work dependencies, priorities, assumptions or scope, resolve uncertainty at the lowest sufficient cost. Multiple impact signals may justify a single coalesced replan; avoid concurrent inconsistent updates.

### 4.3 Safe plan changes and running work

A Replanner integrates verified outcomes and updates the remaining plan, including new or obsolete items, dependencies and opportunities for parallel execution. It does not silently rewrite accepted historical evidence, alter authorized objectives, or change instructions behind the back of an active Executor. Material plan changes receive appropriate independent planning verification and any required human authorization before admission.

Hold potentially affected pending items and explicitly determine whether running items can safely continue, must checkpoint and suspend, or require later reconciliation. Keep unaffected authorized work moving if safe. Use revision-aware claims and admission, a conservative affected-set fallback when scope is uncertain, and a bounded mechanism for pause/stop and recovery. The precise protocol and scope of holds are research questions.

## 5. Why not a continuously reasoning manager?

Human organizations often rely on managers to allocate work, coordinate specialists, collect updates and resolve uncertainty. Those functions should not automatically translate into a permanent LLM role. Manager calls, duplicated context, repeated reporting and reasoning by subordinate agents can add substantial direct and indirect costs; magnitude and net benefit depend on the workload.

Separate semantic planning from mechanical allocation. Use autonomous Executors for actual work; independent Reviewers for quality and early plan-impact signals; deterministic helpers for state and routine routing; an on-demand Replanner for substantive adaptation. Preserve human attention for consequential decisions rather than routine supervision.

Importantly, removing the designated manager is not sufficient. In unrestricted conversational teams, an agent may assume a coordination role, reproducing the hierarchy dynamically. Whether that occurs and at what cost is an empirical question. The proposed architecture should not depend on spontaneous leadership or on workers voluntarily refraining from managerial behavior: the protocol assigns bounded responsibilities and exposes only authorized state transitions. A transactional shared store is a centralized infrastructure component, not a centralized reasoning agent. Avoid unsupported claims of fully decentralized infrastructure or formally enforced model behavior.

The motivation is a research hypothesis, not a quantified finding. Establish controlled, publication-eligible evidence comparing the same workload with and without a reasoning manager, including the overhead induced in workers as well as the manager's own tokens.

## 6. State of the art — preliminary scan, 2026-12-08

**The direction is already an active research area.** Do not invest in re-creating existing coordination mechanisms without examining their code, guarantees and evaluations. The following is a selective scan of public papers, project pages and implementation documentation, not a systematic review or a claim of novelty.

| Approach | Relevant overlap | Distinction / question for this proposal |
| --- | --- | --- |
| [DeLM — Decentralized Multi-Agent Systems with Shared Context](https://arxiv.org/abs/2606.10662) (June 2026, preprint; [project](https://yuzhenmao.github.io/DeLM/), [code](https://github.com/yuzhenmao/DeLM)) | Asynchronous task claims, shared context, parallel independent sessions, compact reusable progress, no main agent coordinating routine execution. Authors report gains in accuracy and speed over hierarchical and native-subagent baselines. | Closest managerless analogue. Examine verification/admission semantics, task-queue updates, correction propagation, solution selection and cost. It does not establish our mandatory pre/post independent review contract, plan-impact escalation or human-authority guarantees. |
| [LATTE — Improving the Efficiency of Language Agent Teams with Adaptive Task Graphs](https://arxiv.org/abs/2605.06320) (May 2026, preprint) | Shared evolving dependency graph, eligible-work claims, scoped context, explicit graph operations and coordination metrics. | Hybrid: a Lead retains graph-wide semantic responsibilities, monitoring, reassignment and verification decisions. Study whether a deterministic protocol plus review-triggered planning can replace routine Lead activity without losing consistency. |
| [Drop the Hierarchy and Roles: How Self-Organizing LLM Agents Outperform Designed Structures](https://arxiv.org/abs/2603.28990) (March 2026, preprint) | Compares eight coordination protocols across models and team sizes, including emergent self-organization. | Examine actual emergent roles, leadership, stability and model dependence; distinguish removing prescribed hierarchy from preventing reliance on an emergent manager. |
| [AgentNet: Decentralized Evolutionary Coordination for LLM-based Multi-Agent Systems](https://proceedings.neurips.cc/paper_files/paper/2025/hash/9a379c1b05793d1c42dc832269834515-Abstract-Conference.html) (NeurIPS 2025) | Decentralized coordination, dynamic network topology and evolving specialist expertise. | More emphasis on specialization and routing than interchangeable Executors consuming a verified shared plan. Examine evaluation and transferability. |
| [Claude Code Agent Teams](https://code.claude.com/docs/en/agent-teams) (living documentation) | Native sessions, shared task list, self-claims, dependencies, direct messages. | Explicit team lead remains. Potential runtime substrate; test whether the intended managerless protocol is supported without undermining native recovery or authority. |
| [Superpowers: subagent-driven development](https://github.com/obra/superpowers/blob/main/skills/subagent-driven-development/SKILL.md) and [dispatching parallel agents](https://github.com/obra/superpowers/blob/main/skills/dispatching-parallel-agents/SKILL.md) (living Skills) | Plan-driven delegation, independent review practices, integration and parallel dispatch for independent investigations. | Dispatch and integration are directed by a controlling session; the subagent-driven implementation workflow currently prescribes sequential implementation. Review practices differ by workflow; do not characterize all Superpowers workflows as only having one final gate. |

These sources make a generic novelty claim about managerless task claiming or shared plans untenable. Instead, investigate a more specific question:

> Can a bounded, pull-based team of autonomous LLM Executors achieve independently verified, recoverable outcomes with lower total cost and human attention than comparable sequential or manager-led execution, by replacing routine coordination with deterministic protocols and triggering semantic replanning from review-derived risk?

Distinguish architecture (state and control responsibilities), allocation protocol (claim/dispatch), organizational behavior (whether managerial roles emerge), assurance (verification and authority) and empirical economics. Compare published results only within their actual workloads, models, budgets and evaluation criteria. Research preprints and project claims are not independently replicated evidence.

## 7. Research agenda and evaluation

Two complementary research work packages are proposed. WP1 is independently valuable even if the managerless architecture in WP2 does not outperform alternatives.

- **WP1 — Real-world Long-horizon Agentic Execution Benchmark:** develop a reusable methodology and corpus for assessing deployed agentic ecosystems, from autonomous execution with a prepared Task Definition to the complete interactive lifecycle, including intent discovery, native information retrieval, model/effort choices and the division of work between Executors and independent Reviewers.
- **WP2 — Self-organizing Multi-Agent Execution:** evaluate deterministic work claiming and review-triggered adaptive replanning against sequential and manager-led execution, using the WP1 methodology.

### Stage A — understand before implementing

Read the nearest prior art first; inspect accessible code and active Skills, including version-pinned behavior. Build a comparison of control ownership, dependency model, state admission, independent verification, plan changes, worker replacement, human authority and cost. Identify reusable mechanisms and missing guarantees. Examine how self-managing human teams handle bounded autonomy, expertise overlap and escalation without assuming human organizational practices transfer directly.

Inspect the actual evaluation unit in each prior study: distinct problems versus repeated runs, synthetic versus real work, duration, available context, evaluation method, permitted delegation, and whether execution, recovery and instruction adherence were observed end to end. A large number of short runs can provide useful controlled evidence without establishing long-horizon reliability.

### WP1 — Real-world Long-horizon Agentic Execution Benchmark

#### Corpus: depth and realism before count

Start with a small pilot, then consider approximately 10–20 substantial, distinct real problems across mathematical/statistical research, software engineering, data engineering and other suitable applied research or engineering domains. This is a candidate scale, not a statistical adequacy claim or mandatory target. Prioritize task diversity, information value and reproducible assessment over the headline number of runs.

Select real research or engineering work that has already been completed and can be reconstructed at its original decision boundary, using only sources and artifacts explicitly eligible for the intended research and publication. Include tasks with genuine imperfect data, missing or inconsistent evidence, methodological uncertainty, unexpected discoveries, technical constraints and consequential intermediate decisions. The work should demand sustained execution, not just a single answer or a prescribed recipe. Prefer tasks taking hours or longer where the phenomenon under study requires it. Include a subset with genuinely parallelizable independent work and nontrivial dependencies and integration obligations for WP2; not every real task should be parallelized.

Stage corpus expansion deliberately: begin with substantial real single-domain tasks to establish domain-specific baseline reliability and economics; then add naturally cross-disciplinary tasks to assess transfer, evidence integration and the limits of general-purpose ecosystem claims. These are complementary task categories, not a requirement to simplify real uncertainty or to force every case into one domain. For example, a publication-eligible product-research task might require market and competitor research, technical feasibility research, hands-on verification, synthesis and a defensible recommendation that reconciles business needs with technical constraints. This is an illustrative task type, not a disclosed private project or a preselected benchmark case. Such tasks expose the quality of native web search, source selection, research judgment, integration, planning and execution together.

Use synthetic fixtures for isolated mechanical checks, reproducible fault injection and controlled comparisons where they add information. Do not treat performance on synthetic fixtures as sufficient evidence of reliable execution in real projects.

#### Phase 1 — execution-only: prepare a replayable task, not a scripted solution

1. Reconstruct the genuine starting problem, authorized scope, environment, tool access, source data and relevant information that would have been available at the selected starting boundary. Preserve realistic imperfections rather than smoothing away the problems under study.
2. Use completed human/domain-expert work to establish reference evidence, independently defensible outcome criteria and known pitfalls. The reference result need not be the only valid solution; assess correctness and uncertainty using the actual problem and evidence.
3. With domain-expert oversight and a capable reference model at high available reasoning effort, prepare and independently review the Task Definition. Pilot execution to discover missing context, missing authority or ambiguous instructions. Refine the definition so the Executor can make routine substantive decisions without asking the human to perform the work or reconstruct information already known at task start.
4. Distinguish legitimate initial knowledge and delegated decision authority from hindsight-only findings. Do not leak the reference solution, later discoveries, expert corrections or exact decision paths into the frozen input. Do not insert a detailed execution plan or step-by-step solution: planning, investigation and decisions during execution are part of what is being tested. Permit coarse decomposition to be produced by each architecture under its own measured execution lifecycle.
5. Freeze a versioned Task Definition, allowed resources and environment snapshot, evaluation obligations, budget/stop conditions and intervention policy. Separate benchmark preparation and pilot runs from scored execution; use independent instances and, when feasible, held-out tasks or variants to assess generalization. If an input defect is found during scoring, document it, version the case and re-run affected comparisons instead of silently changing conditions for one system.
6. Run fresh isolated execution sessions from the same authorized input. The reference model is a preparation aid, not ground truth or a permanent supervisor. Record its effective model/effort and preparation cost separately. Independent expert/evidence-based validation must not be replaced by the reference model's opinion.

The Task Definition should specify intended outcome, discovery evidence, constraints, relevant assumptions, permitted methods or decision boundaries, acceptance criteria and explicit human-reserved decisions. Sufficient context means enough to investigate and decide autonomously, not that every uncertainty or future discovery is resolved in advance.

#### Phase 2 — full-lifecycle replay: discover intent and define the task

Execution-only experiments isolate how well systems execute already defined work; they do not establish how well a deployed system discovers intent, resolves ambiguity or prepares a sound Task Definition. Extend the benchmark to start from the authentic initial request, without providing the frozen Phase 1 definition to the system under test. Exercise its native discovery, research, clarification, definition, planning, execution, correction, verification and final acceptance workflow.

The underlying problem, data imperfections, known facts, user constraints and decisions must come from real work. **Simulate the interaction where necessary, not the underlying problem.** A reproducible user-response mechanism is a methodological aid; it is not assumed to be a perfect substitute for a human.

##### Build an evidence-grounded question/answer graph

- Reconstruct the initial user intent, available knowledge, preferences, actual decisions, conditional decisions, and unresolved matters from publication-eligible project records and authorized domain-expert input. Preserve the distinction between what was known at the beginning, what was discovered later, and what the user actually decided.
- During benchmark preparation, conduct exploratory Task Definition dialogues with diverse capable models/harnesses and the domain expert. Collect actual questions, plausible paraphrases, compound questions, alternative dialogue branches, follow-ups and relevant answers; have the expert periodically review consequential distinctions and responses. Different models may discover different missing information or ask different questions. Do not prescribe a single ideal question sequence.
- Curate a graph (or a simpler equivalent representation if sufficient) of canonical intents/questions, answer propositions, provenance, authority, applicability conditions and state transitions. Track what has already been disclosed, which decisions are established, and which questions become answerable only after an evidenced event. An equivalent question in the same relevant state should receive the same semantic answer, even when phrased differently. Genuinely different context or options may warrant different answers.
- Reuse the same underlying facts and authorized decisions across systems. A retrieval or semantic-matching layer (potentially RAG plus a bounded LLM) may map novel wording to the canonical record and compose a context-appropriate reply. Prefer direct deterministic lookup where possible. If a model generates wording, constrain it to the authorized evidence and answer policy; do not allow it to invent new facts, supply the eventual solution, or make unauthorized human decisions. Cross-provider generation and adjudication are candidates for reducing dependency on one model family, not guarantees of neutrality.
- Preserve legitimate ambiguity: respond with uncertainty, request clarification, or use a pre-authorized conditional decision when the record supports it. For a truly uncovered material question, use an explicit out-of-coverage disposition or a controlled human adjudication; log it, assess the impact on comparability, and version the benchmark if the answer corpus changes. Do not automatically classify a novel useful question as a defect in the tested system.
- Keep answer records, final reference evidence and evaluation criteria separate from the system under test. Reveal only information and decisions that the simulated user would be entitled and able to provide at that dialogue state. Prevent retrieval leakage of later discoveries or evaluator answers. User responses must not replace the system's own research, intent inference or delegated reasoning.

The graph may grow to hundreds or even roughly a thousand question/answer instances if justified, but coverage of consequential intents and state-dependent branches is more important than a numerical target. Deduplicate semantic variants; stop expanding when further preparation has low expected information value. Validate the response mechanism on held-out paraphrases, alternative branches, legitimate unknowns and deliberately misleading or premature questions. Freeze and version the policy, evidence, retrieval corpus, mapping/generation configuration and adjudication rules before scored runs. Record response traces and mapping uncertainty. Use human validation of critical cases and sample ordinary responses; cross-model checks alone do not establish fidelity.

A secondary experiment could examine realistic user ambiguity, incomplete answers or inconsistent statements and the system's ability to recognize and resolve them. Keep these conditions distinct from the main reproducible response policy, and use only evidence-grounded or explicitly labeled controlled variants. Do not treat all real users as perfectly informed or assume an exhaustive simulation of human behavior.

##### Assess discovery and Task Definition, not question count alone

Evaluate whether the system infers intent from available context, uncovers material ambiguities and missing evidence, asks proportionate questions, distinguishes delegated choices from reserved human decisions, captures actual answers faithfully and produces a coherent, independently reviewable Task Definition without overfitting to a reference dialogue. A well-supported alternative definition or approach may be valid. Record omitted consequential questions, redundant questions, false assumptions, premature certainty, correction rounds, unnecessary attention and time/cost. Evaluate both the definition and the resulting verified outcome; a polished definition is not proof of correct execution.

Use the same underlying user-response policy for applicable later clarifications, approvals and final acceptance, while preserving required independent evaluation and actual research authorization. No simulated consent grants real-world authority. Sandbox or otherwise bound side effects in the experimental environment.

Measure simulated interactions and actual expert intervention separately. A scripted or model-mediated user is a proxy for human attention, not a measurement of actual human time. Use selected expert-observed runs to assess fidelity and quantify limitations before claiming real-world reductions in attention.

#### Unit of evaluation: the deployed agentic ecosystem

The primary practical comparison is between usable end-to-end system configurations, not between isolated model APIs. The harness, native web search/index and retrieval, browser, coding and data tools, context management/compaction, persistence, agent invocation and waiting, Skill adherence, recovery, model/effort and role allocation all affect the result. A better native search service or more reliable tool integration is a legitimate system-level advantage. Do not remove capabilities merely to make isolated LLMs appear comparable.

Use two complementary experimental tracks:

| Track | Treatment and controls | What the result supports |
| --- | --- | --- |
| Native ecosystem comparison (primary) | Same real task boundary, intended outcome, authorized resources, evaluation criteria and intervention/stop policy. Each system uses its supported native harness, search and tools, and documented configuration. | Practical effectiveness, cost and reliability of the complete system as tested; not attribution to the underlying model alone. |
| Controlled component/architecture comparison (secondary) | Hold harness, models, search/tools or other relevant factors constant where feasible; vary a specified component, reasoning effort, role allocation or coordination protocol. Optional common frozen evidence/search replay to isolate retrieval from reasoning. | Bounded causal or mechanistic insights, subject to the actual experimental controls. |

Document effective runtime and model versions, settings, Skills, search/tool availability, environment, budgets, dates, source provenance and observable capabilities. Native live web results may differ across providers and times: interleave or pair runs in reasonably comparable time windows, preserve query/result/source traces where authorized, and record material source changes and outages. Evaluate evidence relevance, coverage, credibility and reproducibility against the task's needs rather than demanding identical search results. Distinguish discoverable evidence from inaccessible information and do not infer search-index quality solely from one run. A common frozen corpus can improve repeatability in the secondary track, but must not replace native retrieval in the main ecosystem evaluation.

Compare real configured products under documented capability and authority boundaries. Differences in price, entitlement, missing tools and unsupported lifecycle features are relevant findings; distinguish these from transient outages, experimental setup defects and model behavior. Report subscription allowance consumption and API/token costs only in the units actually observed; do not fabricate conversions. Report the configuration and task corpus, not a universal vendor or model ranking.

#### What is actually being measured

Treat the native-ecosystem track as a practical comparative product evaluation: a repeatable, transparent methodology on representative real workloads, not a claim of exhaustive coverage or laboratory-perfect reproducibility. Publish the exact task population, configurations, run conditions, limitations and uncertainty. Interpret findings by workload category and configuration; a result on a limited corpus is informative without establishing universal superiority. Prioritize ecological validity while retaining enough experimental control and repeatability to support the stated conclusions. Controlled synthetic and component tests complement, rather than replace, this practical evaluation.

Evaluate the ability to sustain the governing Skill and complete real work independently, not isolated reasoning ability or speed of producing output. Observe instruction/contract adherence, persistence across context compaction where it occurs, appropriate tool use, substantive decisions under uncertainty, evidence quality, correction loops, interruption/recovery, and independently verified completion.

During scored runs, distinguish:

- Necessary human escalation for reserved authority, genuinely unresolved material ambiguity, unavailable access or safety constraints.
- Avoidable requests for information already available, delegated decisions or routine next steps; distinguish these from benchmark-definition defects.
- Independent Reviewer findings and ordinary Executor-owned correction.
- Reviewer or stronger agent taking over substantive execution, supplying the actual solution or repeatedly directing routine work. Record this as role drift and attribute the actual work and resource cost to the responsible role; an apparent cheap Executor must not receive credit for work done by an expensive substitute.
- Unauthorized action, unsupported success claims, abandoned or incomplete work, and verified outcomes.

Do not penalize legitimate human-authority escalation or required independent review. The objective is minimal **avoidable** human attention while retaining correctness and authority, not autonomy at any cost. A configuration that cannot complete an authorized Task is not productive merely because it generates tokens quickly or has low nominal inference prices.

Compare selected native ecosystem configurations and, in controlled comparisons, Executor/Reviewer models and reasoning efforts. Use the same frozen task inputs for Phase 1 and the same authentic starting request, frozen user-response policy and outcome obligations for Phase 2. Record effective models, runtime/harness, tool capabilities and all role-specific cost. Where practical in component comparisons, change one experimental factor at a time; use paired comparisons and repeated runs to characterize variability. Separate per-task findings, aggregate results and limitations. Report completion and verified quality alongside elapsed time and total cost, including failed attempts, corrective work, review, recovery, coordination, integration and human attention. Track preparation/evaluation costs separately from execution costs. A small corpus with repeated runs can support useful bounded conclusions; repetition does not replace task diversity or justify universal model rankings.

##### Primary endpoints: reliability and economics

Report both primary endpoints together; an inexpensive incomplete run must not appear better than a verified completion.

| Endpoint | Proposed operationalization |
| --- | --- |
| Verified completion reliability | Proportion of eligible initiated runs reaching an independently verified outcome within the declared resource, time and authority boundaries. Report counts, uncertainty and failure dispositions by task category and configuration. Separate autonomous completion with permitted independent review from completion requiring substantive rescue or role takeover. |
| Total Cost per Verified Outcome | Total observed cost across all comparable initiated attempts (including failed, interrupted and repeated work), divided by the number of independently verified outcomes achieved. Report cost of successful runs separately and the distribution of costs, not just averages. Where zero verified outcomes are produced, report zero completions and resources consumed; the ratio is undefined, not zero. |

Use predeclared budget and stopping conditions. Record allowance exhaustion and incomplete work as outcomes, not missing observations; distinguish infrastructure failures, benchmark defects, safety/authority stops and inability to complete. Include cost of all relevant agents and tools, correction, coordination, recovery, integration and human intervention. Preserve elapsed time and active human attention as separate measures rather than inventing a monetary valuation; only combine them into monetary cost under a documented valuation model, with sensitivity analysis. For subscription products, report actual subscription expenditure, observed allowance consumption, reset windows and delivered outcomes over the specified observation period; do not infer per-run monetary cost from opaque percentage limits. Where metered charges are available, report actual attributable charges and currency. Separate consumer-facing costs from unobservable provider compute costs. Compare like-for-like units and disclose when a direct monetary comparison is not identifiable.

Publish per-case results as well as workload-category aggregates, with denominators, run counts, budget conditions and uncertainty. The preferred decision is a configuration that delivers adequate verified reliability and lower total cost for the intended workload, not a universal model leaderboard. No fixed composite score, weighting or required sample size is approved here.

### WP2 — smallest discriminating architecture experiment

Select publication-eligible real tasks from WP1 with genuine parallelizable work, dependencies, unexpected discoveries and integration obligations. Compare:

1. Sequential Agentic Execution baseline.
2. Manager-led parallel execution with equivalent required verification and authority.
3. Pull-based deterministic coordination with the same verification and fixed initial plan.
4. Pull-based coordination plus review-triggered risk assessment and adaptive replanning.

Where feasible, compare or reuse DeLM/LATTE as additional baselines after establishing comparable workloads and controls. For controlled architecture comparisons keep model, effort, tools, budget, outcome requirements and gate obligations comparable; distinguish architectural from harness differences. For native ecosystem comparisons retain the native capabilities as treatment variables and limit attribution accordingly. Test a minimal worker pool before scaling. Use a simple pilot to estimate variance and inference cost before committing to a larger campaign. Do not require a fully crossed design or arbitrary number of runs if it adds cost without sufficient information value.

Measure verified outcome quality and completion, escaped defects, rework, intervention burden, elapsed time, token and tool cost, coordination overhead by role, worker idle time, redundant execution, resource conflicts, recovery and budget exhaustion. Count Reviewer/Planner/manager calls separately. Track emergent manager behavior (e.g., persistent agent-to-agent assignment, status collection, global decision centralization) and whether it is required for progress. Include unsuccessful and interrupted runs; do not report only survivors or conflate raw token usage with total cost.

Use targeted synthetic fault scenarios in addition to the real-work corpus: duplicate claim, worker death, stale result, competing replans, false-Low impact assessment, failed review, missing evidence, incompatible changes, starvation, blocked graph, budget exhaustion and human pause/stop. A coordination policy is not a proven guarantee until failure and recovery behavior have been tested.

### Stage C — decision and possible funded research

Advance only if evidence shows sufficient information value and a credible route to improved Total Cost per Verified Outcome without sacrificing integrity, authority, independent verification or recovery. Consider a research proposal or external funding application only after surveying prior art, identifying defensible research gaps, specifying hypotheses and estimating compute, engineering, task curation, expert validation and evaluation costs. Potential deliverables: a reproducible cross-disciplinary real-world long-horizon benchmark, task preparation and evidence-grounded interactive replay protocols, native ecosystem evaluation methodology, an open coordination protocol, prototype consumer and empirical evaluation. No funding opportunity or eligibility has been investigated or claimed.

## 8. Open questions (defer implementation decisions)

| Question | Why it matters |
| --- | --- |
| What is the smallest Work Item/Task composition boundary? | Avoid duplicate lifecycle ownership or expensive per-item ceremony. |
| How are claims atomic, revocable and recoverable? | Prevent double execution and stale workers publishing after reassignment. Investigate leases, fencing and idempotent admission where justified. |
| How are artifact write conflicts prevented? | Dependencies alone do not ensure resource independence; evaluate isolation and integration mechanisms. |
| How much parent context does a Reviewer need? | Balance reliable risk detection with minimal added context cost; test false-Low and false-High rates. |
| When can reviewed results be shared early? | Information value versus propagation of unverified or superseded findings. |
| When should an active worker suspend after a replan signal? | Preserve useful work while preventing downstream reliance on invalidated assumptions. |
| Can management re-emerge through informal communication or role drift? | Test stability of bounded role permissions and the costs of emergent leadership. |
| How is global completion established? | Verify all applicable obligations, integration, final acceptance and unresolved risks, not an empty ready queue. |
| Which host capabilities are necessary? | Native waiting, invocation, independent reviewer identity, interruption, wake-up and portability require evidence. |
| What is the right level of concurrency? | More agents can increase cost, conflicts and attention; adapt only with evidence. |

## 9. To Read — prioritized, public access

Read selectively in this order; the purpose is to improve the research decisions, not to complete a literature checklist. Links were located during the preliminary scan on 2026-12-08. Preprints are freely accessible via arXiv; living code/docs may change. The classic HBR article has a publicly reachable third-party copy; its redistribution license was not established. Prefer the publisher or library where necessary. Full systematic reading, citation chasing and implementation audits remain future work.

### P1 — closest technical work and conceptual foundation

1. **Mao & Mirhoseini (2026), [Decentralized Multi-Agent Systems with Shared Context (DeLM)](https://arxiv.org/abs/2606.10662).** Closest existing architecture: shared context, asynchronous claims and no main coordinating agent. Read the protocol, admission/correction rules and evaluation; inspect [open implementation](https://github.com/yuzhenmao/DeLM). Highest priority for avoiding duplication.
2. **Mieczkowski et al. (2026), [Improving the Efficiency of Language Agent Teams with Adaptive Task Graphs (LATTE)](https://arxiv.org/abs/2605.06320).** Dynamic dependency graph, scoped context and explicit mutation operations. Particularly useful for separating the necessary consistency functions from the Lead's semantic work.
3. **[Drop the Hierarchy and Roles: How Self-Organizing LLM Agents Outperform Designed Structures](https://arxiv.org/abs/2603.28990) (2026).** Comparative experiments with organizational protocols. Examine spontaneous role formation, coordination cost and the distinction between emergent and deliberately bounded organization.
4. **Takeuchi & Nonaka (1986), [The New New Product Development Game](https://hbr.org/1986/01/the-new-new-product-development-game) ([publicly reachable copy](https://damiantgordon.com/Methodologies/Papers/The%20New%20Product%20Development%20Game.pdf)).** Classic account of autonomous, overlapping, cross-functional product-development teams, organizational learning and subtle control. Read for the conditions supporting self-organization, not for a prescription to reproduce Scrum.
5. **Schwaber & Sutherland (2020), [The Scrum Guide](https://scrumguides.org/scrum-guide).** Primary source for self-managing, cross-functional teams, small-team structure, accountabilities and empirical inspection/adaptation. Distinguish Scrum Master accountability from line management; Scrum does not require identical expertise.

### P2 — implementation patterns and deeper theoretical context

6. **[Claude Code Agent Teams](https://code.claude.com/docs/en/agent-teams).** Current practical task-claiming, dependency and team communication mechanisms; determine what can be reused and what still requires a lead.
7. **[Superpowers subagent-driven development](https://github.com/obra/superpowers/blob/main/skills/subagent-driven-development/SKILL.md) / [parallel dispatch](https://github.com/obra/superpowers/blob/main/skills/dispatching-parallel-agents/SKILL.md).** Compare actual lifecycle, delegation, verification and integration rather than marketing labels.
8. **Yang et al. (2025), [AgentNet](https://proceedings.neurips.cc/paper_files/paper/2025/hash/9a379c1b05793d1c42dc832269834515-Abstract-Conference.html).** Decentralized routing, specialization and adaptive topology; contrast with a bounded pool of interchangeable Executors.
9. **Heylighen (2016), [Stigmergy as a universal coordination mechanism I](https://pespmc1.vub.ac.be/Papers/StigmergyICognSystems.pdf).** University-hosted copy. Explains indirect coordination through traces left in a shared medium; useful conceptual lens for progress events and work readiness.
10. **Nii (1986), [Blackboard Systems, Part One](https://dblp.org/rec/journals/aim/Nii86.html).** Bibliographic entry with an open-access electronic edition indicated. Classical shared problem-state architecture and its control choices; compare with shared evidence and rule-driven scheduling. Verify the available full-text edition before deeper study.

### P3 — broaden only if it changes the design

11. **[LLM-Based Multi-Agent Orchestration: A Survey of Frameworks, Communication Protocols, and Emerging Patterns](https://www.mdpi.com/1999-5903/18/6/326) (2026).** Broad taxonomy and framework comparison; useful for locating alternative approaches, not a substitute for checking primary implementations.
12. **[LLM-Based Multi-Agent Blackboard System for Information Discovery in Data Science](https://arxiv.org/abs/2510.01285) (2025).** Domain-specific shared-state agent research identified through DeLM's references; examine verification and control ownership before drawing comparisons.
13. **Distributed task scheduling and work stealing.** Follow LATTE's references for classical scheduling, atomic claims, dynamic dependency graphs and resource constraints. Research only mechanisms relevant to the initial prototype.

---

This document preserves the current idea and research direction. No implementation, release, migration, new service, experiment spend or funding application is authorized by it.
