# Brief and Plan operations

Use with the [shared helper contract](../record-helpers.md). [Task artifacts](../task-artifacts.md) owns document semantics, required sections and formats. These commands edit document content and Plan runtime configuration; they do not approve content or edit Execution Plan, original dialogue, indexes or acceptance filing.

## Commands and paths

Paths below are relative to `<governing-skill-root>/scripts/`; the first argument is existing `<task-dir>`. Brief defaults to `01-task/task-brief.md`, Plan to `01-task/task-plan.md`. `--path` selects an established authorized mapping; `--counterpart-path` selects the other document.

| Document | Entrypoints / operations                                                                                                                                    |
| -------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Brief    | `brief/init.py` with `--task-id`, `--title`; `objectives.py add/read/update/delete`; `section.py read/set/delete`                                           |
| Plan     | Same operations under `plan/`; init additionally requires `--checkpointing git\|disabled`; `tools.py add/read/update/delete`, optional `--objective` on add |

Initialize each document explicitly. Use UTF-8, consistent LF/CRLF, final newline and ATX headings; supported Prettier wrapping is tolerated, not performed. Keep readable paragraphs/lists/links and balanced fenced examples. Raw HTML/comments, setext headings and ambiguous structural boundaries are unsupported. Preserve unrelated content and recoverable governing versions before editing drafts.

Plan init writes `## Checkpointing` as `Git` or `Disabled by human` from the required argument. Read/set it through `plan/section.py`; set takes that exact section body on STDIN and the existing region's update token. Deletion is forbidden; replacement must use one of the two supported values under the owning authority contract. Missing sections are disclosed as draft coverage gaps, not silently defaulted; reconcile historical adoption under its owning contract. No helper establishes human authorization, checks Git availability or creates a repository.

## Objectives and sections

Brief `objectives.py <task-dir> add --title TITLE` takes complete `#### Obligation`, `#### Dependencies`, `#### References` content on STDIN and allocates O-IDs from its Markdown Objective ID High-Water Mark. Plan `add O01` takes the matching Brief ID and exact name, with the required [Plan subsections](../task-artifacts.md#task-plan--strategic-how). Read/update/delete select O-ID. `update --section "Dependencies"` takes only that subsection body; complete updates include subsections and may change `--title`. Use tools operations, not Objective-subsection editing, for Tools & Skills.

`section.py <task-dir> read|set|delete "References" "Authoritative"` takes separate case-insensitive heading-path arguments, not a slash-delimited string. Address other unambiguous content sections, including consumer-template sections, similarly. Brief framing selector is `framing`; `set framing --framing "Research Question"` changes its heading. Required framing, outcome, Reviewer Profiles, Checkpointing and overall strategy are replaced, not deleted. Removing a source subsection leaves a disclosed draft gap until resolved. Header metadata/acceptance filing are not general content sections.

## Tool choices

Plan `tools.py add --title TITLE` allocates TS-IDs from the Markdown Tool ID High-Water Mark; `--objective O01` places the choice inside that Objective. Purpose/scope/constraints remain flexible Markdown. Read/update/delete select the global document-local TS-ID. Existing entries retain scope; no move/cascade operation. A tool entry does not establish availability or permission.

## Update basis and receipts

Existing-region semantic update/delete requires `--expected-version` from the actual read/receipt on which the edit is based: opaque SHA-256 of that region, not the whole file. New absent sections/subsections need no token; reconcile absence rather than blindly refresh a failed token. Unrelated edits do not invalidate a region basis. Byte-identical no-op preserves status/time; actual content mutation produces Draft and updates Last Updated while preserving Created. The sole exception is addressed Plan Reviewer Profiles configuration (including its subsections): preserve existing Status, without promoting a draft, and report `document_status_preserved`. Human confirmation and semantic compatibility remain governed by [Reviewers](../reviewers.md#recovery-and-profile-changes); the receipt establishes neither. Changing an informational approval header is not approval.

Receipts return selected/persisted Markdown and applicable region `version`; deletion returns `removed` and `selected_region_absent`, not a persisted record. Coverage identifies missing required content, known local dependencies and counterpart gaps, not semantic completeness or authority. Partial drafts are valid during Definition; the existing gate verifies complete one-to-one coverage, source authority and substantive sufficiency. Use full-document reading when the entire definition matters.

Delete only under actual scope authority and approval-impact rules. O/TS IDs never recycle; surviving identities remain unchanged. Declared local dependencies block Objective deletion until resolved: each item starts with its single O-ID (plain, bold, code or link), or `External:` for an outside reference; `None.` is valid. No automatic cascade, repository-wide semantic reference scan, counterpart synchronization or multi-document transaction. Assess other semantic references and governing impact separately.
