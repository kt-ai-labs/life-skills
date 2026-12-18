# D01 - Implementation Baseline and Retention Proposal

## Question and Scope

Which exact source should anchor this new narrowly scoped Task, and what does
retention mean without inheriting the discontinued Task's acceptance?

Read-only Git tree/diff/history and focused current contracts/manifests. No
implementation replacement, checkout change, adoption or prior-Task mutation.

## Exact Sources

| Source | Recoverable Identity | Meaning |
| --- | --- | --- |
| Invoked project-local Skill | Commit `7d14f7186cc8ccff0f55cc01e5de2fbf5003a2ed`, `.agents/skills/agentic-execution/` tree `dfee4345d640ec0247e38d2acbcd51b4377d7012` | Governs this Task; matches canonical Skill at `99bc92ff02bd5da78ea4dcb134dd99d0cef0df83`. Not an automatic implementation selection. |
| Current canonical Skill | Same starting commit, `plugins/general/agentic-execution/skills/agentic-execution/` tree `95327e9159ae138e1fb5a9d3fc5a4328c4bdcaa3` | Exactly matches earlier candidate at `5320644eeb5f6950bb5e17599fdfd03cb326beb5`; not an approved baseline or accepted previous outcome. |
| EvalKit | `plugins/general/agentic-execution/evals/` tree `0a693a4994887638a474f4e69b714ff5bc33ff1f` at both source commits | Directory snapshot and provider endpoint weaknesses predate the candidate changes. |
| Snapshot implementation | Blob `8a95794eb251a5969ce1700294f2a0b4ec8f6584` | Current `evalkit/snapshot.py`; directory confidentiality weakness is unchanged between alternatives. |
| Provider configuration | Blob `6f6f0f974cbbbf6f0f50fa40379a1850af2a9361` | Current `evalkit/config.py`; HTTP allowance is unchanged between alternatives. |

Current package manifests both say `0.5.0`, an unpublished development candidate.
The label does not identify a tree, published release or Human acceptance.

## Evidence and Alternative Consequences

Actual commands: `git rev-parse` for the trees above; `git diff --stat` and
`git diff --name-status` from `99bc92f` to `7d14f71` on the canonical Skill/EvalKit;
focused diffs of Recovery, Task Context, Human Decisions, artifacts, collection/
document helpers and review protocol; current entrypoint/manifests; path-scoped
`git log`; `git ls-tree` for affected blobs.

The canonical Skill delta is 52 files, 2,609 insertions and 331 deletions. It
includes entrypoint/reference consolidation; optional full-content Objective
Groups; literal record filtering and explicit recorded HD relationships;
Request/Execution Plan operations; profile resolution/overrides; structural
preflight; private-storage/confidentiality refinements; and regression coverage.
No hook production implementation or EvalKit change is in that delta.

| Alternative | Benefit | Consequence / Limitation |
| --- | --- | --- |
| Restore canonical implementation to the governing pin first | Uses the same simpler format/mechanics as the invoked contract. | Replaces/removes the 52-file delta and requires reconciling current documentation/fixtures. This is a broad additional implementation change, not evidence that compaction, directory snapshot confidentiality or provider transport security is corrected. It may confound a comparison that simultaneously changes Skill and hook. |
| Use exact current candidate as the working substrate | Avoids unrelated rollback and permits control/treatment with identical Skill content; preserves existing source/recovery history. | The candidate is unaccepted. A fresh complete applicable Skill/architecture audit and full regressions are still required; prior review/evaluation results cannot establish new acceptance. |
| Selectively reconstruct an intermediate revision | Can remove an established harmful candidate surface. | No harmful specific surface is established by this Assignment. Selecting an arbitrary mixture would add dependencies, integration and audit cost without a demonstrated requirement. Use only if later evidence identifies a concrete affected defect. |

## Proposed Narrow Baseline and Retained Scope

**Proposal, not an approved baseline:** use canonical tree
`95327e9159ae138e1fb5a9d3fc5a4328c4bdcaa3` and unchanged EvalKit tree
`0a693a4994887638a474f4e69b714ff5bc33ff1f` at the starting commit. The independent
Definition review and Human Plan acceptance must explicitly cover this proposal.
Keep the invoked Task-governing installation unchanged; this does not adopt the
candidate for the current Task's lifecycle.

Retention has been considered by responsibility, rather than assumed from the
previous Task's status:

- Existing Group, Request/Execution Plan, profile and preflight APIs remain
  unchanged working substrate, not new requirements or mechanisms for this Task.
  Removing them is not needed to satisfy G01/G02 on currently available evidence.
- Existing HD record parsing/relationships and artifact/recovery owners may be
  reused where they demonstrably reduce restoration duplication. Their computed
  views do not determine authority, applicability or consent.
- Existing confidentiality/recording safeguards remain; this Task does not reopen
  the architecture or introduce further generic lifecycle safeguards.
- No prior Task acceptance, performance/cost claim, experimental result, release
  approval or evaluation success is retained as an accepted result of this Task.
- No newly proposed generic framework, legacy alias, subagent restoration,
  registration lifecycle/cleanup, transcript analysis or AI Task detection is
  included. A later concrete candidate defect must be dispositioned within actual
  authority, not hidden by retention or an unauthorized broad rollback.

Controlled G01 arms should share the exact selected Skill tree, scenario,
runtime/model/effort and authority inputs. Compare restoration disabled versus
enabled; comparing the old pin without restoration to the candidate with it
would not isolate the hook effect. D03 owns the exact regression and protocol.

## Limitations and Completion

This is source/necessity reasoning, not a complete candidate audit, empirical
evaluation, guarantee of valid candidate behavior or Human acceptance. The exact
prior-failure scenario is still to be established in D03 and may materially alter
the proposal. The reviewed Plan must make baseline/retention explicit and reconcile
later evidence. Original previous-Task records and failed attempts stay intact.

D01's planning completion condition is met by exact alternatives, quantified
consequences and the above justified proposal. Findings are indexed; D02/D03 can
investigate this provisional substrate without implementing or adopting it.
