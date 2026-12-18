# Brief and Plan operations

Use with the [shared helper contract](../record-helpers.md). [Task artifacts](../task-artifacts.md) owns semantics/formats. Brief/Plan commands edit documents and Plan profiles, not authority, dialogue, indexes or acceptance filing. The separate [Existing Execution Plan](#existing-execution-plan) interface below addresses only its supported mutable regions.

## Commands and paths

Paths below are relative to `<governing-skill-root>/scripts/`; the first argument is existing `<task-dir>`. Brief defaults to `01-task/task-brief.md`, Plan to `01-task/task-plan.md`. `--path` selects an established authorized mapping; `--counterpart-path` selects the other document.

| Document | Entrypoints / operations                                                                                                                                      |
| -------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Brief    | `brief/init.py` with `--task-id`, `--title`; `objectives.py add/read/update/delete`; `groups.py add/read/update/delete/regroup`; `section.py read/set/delete` |
| Plan     | Same operations under `plan/`; init additionally requires `--checkpointing git\|disabled`; `tools.py add/read/update/delete`, optional `--objective` on add   |

Initialize each document explicitly. Use UTF-8, consistent LF/CRLF, final newline and ATX headings; supported Prettier wrapping is tolerated, not performed. Keep readable paragraphs/lists/links and balanced fenced examples. Raw HTML/comments, setext headings and ambiguous structural boundaries are unsupported. Preserve unrelated content and recoverable governing versions before editing drafts.

Plan init writes `## Checkpointing` as `Git` or `Disabled by human` from the required argument. Read/set it through `plan/section.py`; set takes that exact section body on STDIN and the existing region's update token. Deletion is forbidden; replacement must use one of the two supported values under the owning authority contract. Missing sections are disclosed as draft coverage gaps, not silently defaulted; reconcile historical adoption under its owning contract. No helper establishes human authorization, checks Git availability or creates a repository.

## Objectives and sections

Brief `objectives.py <task-dir> add --title TITLE` takes complete Obligation/Dependencies/References subsections on STDIN and allocates O-IDs from its header watermark. Use level-four subsections when flat, level five and `--group G01` when grouped. Plan `add O01` takes the matching Brief ID/exact name and [Plan subsections](../task-artifacts.md#task-plan--strategic-how); its Group must match Brief. Read/update/delete select global O-ID independent of Group. `update --section "Dependencies"` takes only that subsection body; complete updates use actual parent-relative levels and may change `--title`. Use tools operations for Tools & Skills and regroup to move Objectives.

`section.py <task-dir> read|set|delete "References" "Authoritative"` takes separate case-insensitive heading-path arguments, not a slash-delimited string. Address other unambiguous content sections, including consumer-template sections, similarly. Brief framing selector is `framing`; `set framing --framing "Research Question"` changes its heading. Required framing, outcome, Reviewer Profiles, Checkpointing and overall strategy are replaced, not deleted. Removing a source subsection leaves a disclosed draft gap until resolved. Header metadata/acceptance filing are not general content sections.

## Tool choices

Plan `tools.py add --title TITLE` allocates TS-IDs from the Markdown Tool ID High-Water Mark; `--objective O01` places the choice inside that Objective. Purpose/scope/constraints remain flexible Markdown. Read/update/delete select the global document-local TS-ID. Existing entries retain scope; no move/cascade operation. A tool entry does not establish availability or permission.

## Profile Resolution

`plan/profiles.py <task-dir>` validates the complete Plan-owned Reviewer Profiles section; `--path` selects an authorized Plan mapping. `--gate "Execution Batch Planning" --harness Codex` additionally selects one of the [six fixed gates](../reviewers.md#optional-gate-overrides). Both selection arguments are required together. Each configured harness needs all three defaults; optional Gate Overrides uses complete values for known gates/configured harnesses. Model is the explicit label before the final effort (`low`, `medium`, `high`, `xhigh` or `max`, case-insensitive). Invalid/unknown/duplicate/incomplete structure fails, without default fallback. Balanced fenced examples are ignored and supported formatter wrapping/LF/CRLF preserved.

The read-only receipt includes complete parsed defaults/overrides, source SHA-256 and selected gate/role/harness/model/effort with default/override source. It does not map human labels to guessed native aliases, certify confirmation/support/runtime, or change the Plan. Existing addressed Profiles updates preserve Status/unrelated bytes but can still contain incomplete drafts; resolve actual confirmation and complete valid selection before dispatch. No cached configuration or mandatory validation after every edit.

## Groups and regrouping

For the [optional full-content format](../task-artifacts.md#objective-groups), Brief `groups.py <task-dir> add --title TITLE` allocates G-ID and creates an empty draft Group; Plan `add G01` uses Brief's exact identity/title. Introducing Groups around existing flat Objectives requires explicit regroup, not add. `read G01` returns the complete Group and its token; `read` without ID returns the whole Objectives collection/token. `update G01 --title TITLE --expected-version TOKEN` renames without changing members; Plan uses Brief's title. `delete G01` needs its current token and no remaining members. These operations take no content file or Group prose.

`groups.py <task-dir> regroup --expected-version TOKEN` takes a JSON array on literal STDIN, using the **whole Objectives collection** token. Each object has an ordered `objectives` O-ID array and optional `id`/`title`. Brief allocates omitted new G IDs with required titles; existing G IDs retain titles unless explicitly changed. Plan takes existing Brief G IDs and their exact titles/membership. For example, fictional input:

```json
[
  { "title": "Prepare", "objectives": ["O01", "O02"] },
  { "title": "Conclude", "objectives": ["O03"] }
]
```

The corresponding Plan uses the allocated `id` values instead of new titles. Every existing O must appear exactly once; unknown/duplicate/omitted O IDs or invalid specifications fail before writing. `[]` restores flat presentation in current global O order. Regroup preserves complete O bytes except necessary visible heading-depth changes, ignoring fenced examples; unsupported depth fails. One existing safe replacement updates one document; no counterpart synchronization or multi-file transaction. Review/approval and uncertain-write recovery remain under their existing owners.

## Existing Execution Plan

`execution-plan/section.py <task-dir> read [REGION]` returns the complete existing `03-execution/execution-plan.md` or a level-two region and its token. `--path` selects an authorized mapping. `set REGION --expected-version TOKEN` takes literal region content on STDIN; only Current Batch, Next Batch and Remaining Overview may be set. Use level-three-or-deeper content. The helper does not initialize a missing Plan or rewrite historical regions. Updating an existing Current region uses its actual token; unchanged results preserve bytes, and other regions remain exact.

The scanner checks one `# Execution Plan` root, unambiguous regions and globally unique `### B01 | Title`/`#### E01 | Title` identities within Current/Next/Historical, with Steps belonging to a batch and at most one Current Batch. Coverage returns derived batch/Step identities, region/membership and leading recorded metadata, including Status, plus missing current identity/status fields. Partial drafts remain disclosed; labels do not establish execution, review acceptance, authority, semantic completeness or checkpoint readiness. Existing lifecycle/accepted-history obligations remain with their owners, not a new schema or state store. Stale/invalid/unsafe/uncertain write recovery uses the shared writer contract.

## Update basis and receipts

For Brief/Plan, existing-region semantic update/delete requires `--expected-version` from the actual read/receipt on which the edit is based: opaque SHA-256 of that region, not the whole file. New absent sections/subsections need no token; reconcile absence rather than blindly refresh a failed token. Unrelated edits do not invalidate a region basis. Byte-identical no-op preserves status/time; actual content mutation produces Draft and updates Last Updated while preserving Created. The sole exception is addressed Plan Reviewer Profiles configuration (including its subsections): preserve existing Status, without promoting a draft, and report `document_status_preserved`. Human confirmation and semantic compatibility remain governed by [Reviewers](../reviewers.md#recovery-and-profile-changes); the receipt establishes neither. Changing an informational approval header is not approval.

Receipts return selected/persisted Markdown and applicable region `version`; deletion returns `removed` and `selected_region_absent`, not a persisted record. Coverage identifies missing required content, empty Groups, Group identity/title/order/ordered membership, known missing O dependencies and deterministic back-edge cycle witnesses, not every possible cycle, semantic completeness or authority. Partial drafts are valid during Definition; the existing gate verifies complete one-to-one coverage, source authority and substantive sufficiency. Use full-document reading when the entire definition matters.

Delete only under actual scope authority and approval-impact rules. O/TS IDs never recycle; surviving identities remain unchanged. Declared local dependencies block Objective deletion until resolved: each item starts with its single O-ID (plain, bold, code or link), or `External:` for an outside reference; `None.` is valid. No automatic cascade, repository-wide semantic reference scan, counterpart synchronization or multi-document transaction. Assess other semantic references and governing impact separately.
