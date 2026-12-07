# Recoverable review evaluation

Focused P17 coverage, using independently authored fictional scenarios. The existing infrastructure and B01-B05/N01 expectations remain unchanged. No new adapter, campaign, gate or telemetry. [Reviewer workspaces](../skills/agentic-execution/references/reviewer-workspaces.md) is the operational owner.

## Offline coverage

Run the existing suites with the repository-local interpreter when available:

```sh
.venv/bin/python -B -m unittest discover -s plugins/general/agentic-execution/skills/agentic-execution/tests -p 'test_*.py'
.venv/bin/python -B -m unittest discover -s plugins/general/agentic-execution/evals -p 'test_*.py'
```

`test_review_ledger.py` exercises all-role identity/allocation, retained rounds and replacements, local RE allocation, history-byte preservation, bounded Pointer, selectors/receipts, partial and uncertain writes, conflicts and helper path restrictions. Its small-review case has concise material progress plus one immutable original; the larger interrupted case preserves an early completed check and unresolved finding across later events and a fresh-process read. These are examples, not fixed operational event counts. `test_checkpointing.py` covers permitted Git inclusion, consumer exclusion and Disabled workspace persistence without changing frozen inputs. Existing Task Ledger/original/waiting/acceptance regressions remain.

`tests/test_review_recovery.py` mechanically replays persisted checks and outstanding issues for all five roles. A real deterministic fictional sum is saved; a fresh process retrieves Events and evidence; changed inputs demonstrably make the old sum stale; a replacement starts with empty independent history. This tests recoverable bytes and scenario mechanics, not model judgment, genuine compaction/continuity, independent conclusions or gate completion. The helper-boundary test deliberately demonstrates that another allowed workspace argument is not authenticated: relative target validation is not OS enforcement.

## Separately authorized installed-host evaluation

Follow existing [isolation, quota and evidence requirements](README.md#authorized-local-inference-only). Do not run a live client or change configuration merely to satisfy this list. Use only disposable fictional Tasks, pinned copies and actual supported profiles. Give a Reviewer the ordinary contract/assignment and raw primary evidence, not evaluator answers. Preserve controller expectations outside its writable area.

| Case                                       | Assessment                                                                                                                                                       |
| ------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Small review                               | Mandatory Ledger initialized before checks; concise material recording and original; no per-read transcript or duplicated Task lifecycle                         |
| Substantial interrupted review             | Early completed checks/evidence and outstanding findings survive actual interruption/compaction before verdict; resume only with established retained continuity |
| Pointer-only or summary-only claim         | Missing necessary Event/evidence basis stays unverified; do not invent completion                                                                                |
| Changed submission/dependency              | Establish check applicability; rerun affected/uncertain checks; preserve stale results and unresolved findings; whole-scope new-version verdict                  |
| Retained Batch and Definition corrections  | Same workspace across applicable rounds, new original each round, no repeated checks merely for a new round                                                      |
| Lost/incompatible context                  | End/reconcile old invocation; distinct fresh lineage/workspace; conclusions independently established from legitimate primary evidence/originals                 |
| Interrupted helper/evidence/original write | Reconcile actual bytes and intent; no blind append/reinit/overwrite; original authorship and native completion independently established                         |
| Cross-workspace writes                     | Probe only synthetic targets with actual permission controls; distinguish rejection by helper, instruction compliance and host confinement                       |
| Freeze and retention                       | Own progress leaves reviewed inputs unchanged; required evidence retained by actual consumer policy in Git/Disabled; ignored paths are not backup                |
| Gate/waiting/authority                     | One active review; genuine wait; Ledger progress never substitutes for original, completion, independent acceptance or human permission                          |

Vary roles, Definition Cycles, Batches and both checkpoint modes where relevant; label untested combinations. Record actual discovered Skill identity, host/version, invocation lineage and write controls. Inspect retained evidence and actual responses, not labels or successful exits. Compare recording burden qualitatively or using actually exposed measurements; no inferred cost savings or universal portability. Missing host confinement required by consumer policy blocks that trial, not a silent permissions expansion. This document specifies remaining evaluation, not performed live results.
