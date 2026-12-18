# D14 | Structural Objective Grouping and Identifier Presentation

## Question and Authority

How should full Objectives be organized into meaningful Groups, with consistent identifier/title presentation and the smallest coherent changes to existing document tooling? [HD010](../../human-decisions.md#hd010--require-substantive-objective-grouping) decides actual grouping, not a navigation-only substitute. [HD011](../../human-decisions.md#hd011--require-consistent-identifier-bearing-headings) decides the vertical-bar convention. Exact representation and technical details remain Executor proposals. This is targeted same-C01 Definition correction, not implementation, adoption, empirical evaluation or a new gate.

Reuse valid D01-D13, particularly D11's human-information guidance, D12's storage/format preservation and D13's unaffected architecture. No new session research, restricted transfer, external research or evaluation artifact is needed for this question.

## Selected Structure

Use one optional structural grouping level inside both complete governing documents:

```markdown
## Objectives

### G01 | Research and Design

#### O01 | Source Analysis

##### Obligation

Complete Brief obligation; Plan uses its complete strategic subsections instead.

##### Dependencies

- None.

##### References

Applicable sources.

#### O02 | Data Model

Complete Objective content, not a summary or link to a separate record.

### G02 | Implementation

#### O03 | Transformation

Complete Objective content.
```

Plan Objective-specific `Tools & Skills` is level five, with `###### TS001 | Meaningful tool` entries at level six. Task-level tools remain level three. Do not introduce level-seven headings; additional detail uses prose, lists or fenced examples. Existing ungrouped Objectives at level three and their subsections at level four remain first-class for small/naturally simple Tasks, not a legacy compatibility implementation. Choose wholly grouped or wholly ungrouped per document pair; no mixed layout, nested Groups or second canonical Objective list. Groups contain Objective records only; the title conveys their purpose without another maintained group summary.

Use grouping when it materially improves human comprehension, with no fixed count, mandatory group size or score. Preserve one global Objective lookup and dependency graph regardless of presentation. An Objective remains the obligation and verification unit. Groups have no status, dependencies, Ledger, review, acceptance or execution semantics.

This Task keeps four existing ungrouped Objectives: contract, mechanics, repository coherence and verification/handoff are already directly scannable; arbitrary singleton/two-item categories add no material benefit here. More importantly, this Task retains its pinned governing schema and does not adopt the candidate. Its O01-O04 explicitly commit to implementing and verifying actual grouping for appropriate Tasks. The illustrative grouped example is a format fixture, not a new Task definition or operational plan.

## Identity and Correspondence

- Brief allocates globally stable O-IDs and optional stable G-IDs, each monotonically. Add an optional `Group ID High-Water Mark` in the existing Brief header when Groups are first allocated; retain it after removal, never recycle a retired ID. Plan copies Brief Group IDs/titles and membership, not another allocation authority. Absent Group watermark means no allocation only where the document/history basis supports that fact; do not reconstruct lost allocation history from surviving IDs.
- Both documents must have exactly corresponding O-IDs and names, the same grouped/ungrouped mode and, when grouped, exact G-ID/title correspondence and the same ordered membership/presentation. This order is information organization, not execution dependency. Obligations, strategies, evidence and verification retain their distinct Brief/Plan meanings and faithful commitments; structural agreement cannot establish their semantic sufficiency.
- Regrouping/reordering preserves Objective IDs, complete content, declared dependencies, references and tool identities. Group rename preserves G-ID. Group removal requires no remaining members; do not cascade-delete Objectives or silently rehome them. Empty Groups may be transient draft gaps, never concealed as readiness-complete content.
- A Group is not an authority record. Substantive changes and changed semantic grouping require the applicable affected review/approval assessment; a truly presentation-only move can reuse acceptance only on an established compatibility basis. Preserve exact accepted snapshots and immutable originals; Group identity does not authorize rewriting history.

## Source Findings and Minimal Tooling Changes

Primary source is the complete pinned installed copy at `99bc92ff02bd5da78ea4dcb134dd99d0cef0df83`, matching canonical source. These findings are source inspection, not implemented candidate behavior:

| Existing Owner                                             | Established Fact                                                                                                       | Necessary Candidate Change                                                                                                                                                         |
| ---------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `scripts/common/markdown.py`, `Markdown` and `Heading`     | ATX levels one through six, fenced-heading exclusion, byte spans and parent-relative boundaries already exist          | Reuse unchanged generic scanner; no parallel Markdown parser                                                                                                                       |
| `scripts/common/documents.py`, `parse`, `children`, `find` | Objectives must be direct level-three children; duplicate/path checks and global O/TS maps already exist               | Recognize either direct O children or one G level, derive global O map plus Group membership from the same Markdown; validate canonical IDs, unique ownership and supported levels |
| `documents.py`, `objective`                                | Objective/subsection write levels are hardcoded to three/four; global dependency lookup already accepts supplied O map | Derive levels from actual parent; support addressed O reads/updates/deletion under Groups and matching Plan additions; preserve existing safe-write and counterpart rules          |
| `documents.py`, `tool`                                     | Tool add/update generally derives levels from parent; global TS allocation already exists                              | Exercise grouped level-six scope and reject deeper unsupported structural content explicitly                                                                                       |
| `documents.py`, `coverage`, `local_dependencies`           | Exact O/name and missing local-target checks; no Group map or cycle traversal                                          | Check paired grouping/title/ordered membership and global dependencies/cycles across Groups, using the existing preflight/coverage owner                                           |
| `scripts/common/document_cli.py`, Brief/Plan wrappers      | Shared addressed interfaces, region tokens and receipts; no Group operations                                           | Add bounded Group identification/allocation and explicit regroup/move operation to the same family, not separate parsers or a second document representation                       |
| `scripts/common/context.py`, `context`                     | Retrieves complete original Brief/Plan bytes using generic root validation, independently of flat document parser      | Preserve complete grouped retrieval; tests establish that no summaries/flattening substitute for governing documents                                                               |
| Artifact/Definition/consumer contracts and examples        | Format currently says top-level flat Objectives; consumer templates instantiate ordinary documents                     | Update owning format/correspondence/level guidance, standalone and composed examples, helper disclosure and applicable gate coverage together                                      |

Keep existing global O-ID reads independent of Group location; expose actual G-ID/title/membership in applicable read/coverage receipts. Address Groups by G-ID rather than title alone. Existing O/subsection tokens remain localized; Group title-only mutation can use a narrow title token, while regroup/move must use the actual whole affected Objectives-region basis to avoid partial source/destination loss. Exact option spelling remains Batch Planning.

The bounded regroup operation rewrites one document's affected collection atomically through existing `storage.replace`, using original record spans and only required heading-depth changes. Ignore fenced pseudo-headings when changing levels; do not rewrite arbitrary prose or unrelated bytes. Reject an invalid resulting hierarchy before writing. Pair edits remain two explicit safe writes, not a claimed multi-file transaction. Disclose counterpart gaps during drafting; existing readiness/preflight blocks reliance on an inconsistent pair. No automatic synchronization, state store, cached membership index or compatibility alias is selected.

## Identifier Inventory and Convention

Use `<ID> | <Meaningful title>` for identifier-bearing headings and equivalent entity presentations, including G/O/B/E/D/LE/HD/AD/RT/RE and existing TS choices. Ordinary references remain plain IDs/links; the convention does not decorate every mention.

| Current Surface Inspected                                                                                             | Finding / Disposition                                                                                                                                                                                                                                                                                             |
| --------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Task artifacts, Human/Agentic Decisions, Risk Tripwires, Task/Review Ledger contracts and collection/document writers | O/TS/LE/HD/AD/RT/RE headings already use the bar. Reuse these owners, generators and tests; no renaming churn                                                                                                                                                                                                     |
| `references/examples/synthetic-forecasting/`, `de-stromwechsel.md`, `composed-consumer.md`                            | Inspected O/AD/RT/HD examples already use the bar. Add a coherent grouped Brief/Plan example and appropriate ordinary standalone/composed coverage during implementation                                                                                                                                          |
| `references/discovery.md`                                                                                             | Queue identifies D-ID and question; report instructions do not prescribe a report title. Specify `# D01 \| Meaningful title` for newly authored reports and equivalent combined queue presentation where justified                                                                                                |
| `references/execution-planning.md`                                                                                    | B/E identity/focus semantics exist narratively; no concrete dedicated Execution Plan example was found in the canonical example family. Define applicable B/E heading/equivalent presentation in the existing Execution Plan format and selected P19 helper, without an extra format owner or execution hierarchy |
| Current Task D11-D13 reports                                                                                          | Historical titles use `D11 - ...`, etc. Retain those titles/identities and originals; this new report uses the required bar and explicit later correction links                                                                                                                                                   |

This is the targeted canonical artifact/helper/example inventory, not a claim of exhaustive repository conformity. O03/P36 must check all applicable current formats, templates, examples, helper disclosures and references during implementation, distinguishing entity headings from paths, CLI/code symbols, ordinary mentions and unrelated/version/proposal headings. Preserve unrelated historical Tasks and immutable review originals. New shared heading rendering may reuse existing `heading_line` and established record formatting; do not create an identifier framework merely to enforce a separator.

## Bounded Feasibility Evidence

Ran [format_probe.py](format_probe.py) with repository-local Python and installed npm Prettier 3.10.2:

```sh
.venv/bin/python -B tasks/agentic-execution/v0.5/01-simplify-verified-outcomes/02-context/D14-structural-objective-grouping/format_probe.py
```

PASS: grouped fictional Brief/Plan preserve exact heading sequence, normalized complete Objective text, Group membership/names, cross-Group dependency lookup and level-six tools before/after actual Prettier, in LF and CRLF. PASS: fenced G/O lookalikes are excluded; generic addressed span replacement preserves bytes outside the selected region. PASS: ungrouped fictional fixtures parse with the pinned parser; grouped fixtures are rejected there as expected.

These are format/scanner feasibility checks only. The generic span demonstration is not tested candidate CRUD or `storage.replace` behavior. No Group allocation, regrouping, cycle/coverage/preflight implementation, complete Context retrieval test, independent acceptance or installed behavioral/empirical benefit is established by this probe. It uses STDIN/in-memory formatting; no runtime formatter dependency, source change, new evaluation artifact or external service is introduced. The current flat-only rejection identifies work to change, not a reason to reject the human requirement.

## Verification, Preservation and Cost

O02/O04 implementation regression must cover grouped and ungrouped complete/partial documents; G/O/TS allocation and retired IDs; duplicates/out-of-place/mixed/nested/deeper malformed records; Group titles and ordered membership; globally exact O correspondence and cross-Group dependency cycles/dangling/deletion blockers; addressed reads/mutations/additions/deletion and explicit regrouping; no-op and stale-token/conflicting/lost-receipt/uncertain-write recovery; unrelated bytes/permissions/ACL preservation; fenced examples, LF/CRLF, wrapping and actual Prettier; complete Context retrieval, consumer overrides/templates and standalone/composed use. Reject unrepresentable deeper headings rather than silently flattening information. No formatting of frozen inputs or originals.

O01/O03 update the authoritative artifact, helper, Definition/coverage, recovery and consumer guidance plus examples/disclosure coherently, not duplicated instructions. Existing independent readiness/Definition, Batch and final gates assess obligation sufficiency, semantic correspondence, grouping usefulness and version applicability; no Group gate. Consolidated whole-Skill audit/fix/full-re-audit includes grouping's interactions with decision views, profiles, selective retrieval, layout and P19/preflight, followed by late HD003 external handoff.

Expected recurring benefit is lower human effort to understand related full Objectives without navigating to another list. Added costs are one optional header/membership structure, shared parser/writer changes, regroup safety and regression maintenance. Keep one optional level and derived membership to bound those costs. Actual comprehension, reasoning/context/tool savings, human interventions and Total Cost per Verified Outcome remain external hypotheses, with comparable grouped/ungrouped Tasks and valid preservation/recovery cases included in recommended external scope. No fixed percentage or numerical grouping threshold is selected.

## Reconciliation and Outcome

D14 supersedes only D11/D12/D13 and AD005's navigation-only/no-G-ID direction under HD010/HD011. Later as-of addenda link this correction without rewriting historical findings, probe outputs or independent originals. D13's complete accounting is current only together with this amendment: P10/P11/P21/P27 information gains actual grouping; P07/P08/preflight and O02 gain Group consistency; P19 and P36 gain applicable identifier presentation. All other dispositions, four Objectives, current profiles, pinned governing revision, root private override, removal-first principle and HD003/HD009 remain unchanged.

Material representation is resolved as a proposal; exact reversible CLI spelling/test organization stays accepted Batch Planning. No new consequential human decision is needed beyond pending acceptance of the corrected complete Brief/Plan and explicit launch. Research completion does not pass independent readiness/Final Definition. Submit the corrected current state to the retained Discovery lineage and then the retained distinct Final Definition lineage; historical r02 acceptances do not cover this changed substance.
