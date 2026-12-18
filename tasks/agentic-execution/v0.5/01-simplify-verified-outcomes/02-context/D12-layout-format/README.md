# D12 - Canonical Layout, Private Retention And Markdown

## Selected Direction

Make the existing logical layout a canonical default, with authorized explicit overrides recorded once in the existing mapping/authority owner. Add `05-results/private-evidence/` as the centralized persistent private default, available during Discovery. Preserve ordinary histories, Reviewer Ledgers/originals and source locations. Do not precreate empty trees, migrate historical Tasks or change this Task's project-authorized root `private-evidence/` override.

## Ownership And Retention

Refine existing artifact, evidence and workspace owners and examples; no storage service, second mapping registry or automatic backup/migration mechanism.

- Create private storage only under actual access/analysis/retention authority. One centralized Task location; optional Executor `execution-workspaces/<cycle-or-batch>/` and Reviewer `reviewer-workspaces/<assigned-workspace-name>/` companions. Allocate/supply private Reviewer paths and preserve ownership; ordinary Review Ledger/original remain separate. No mandatory companion Ledger.
- Before restricted Git-backed retention, use existing `git check-ignore` and `git ls-files`/scoped staging inspection to establish exclusion and actual tracked/staged state. An ignore does not remove tracked content. Missing exclusion needs authorized correction or blocked retention; no silent ignore edit, removal, history rewrite or force-add.
- Current `.gitignore` line 8 excludes both the root override and prospective nested default; scoped `git ls-files --stage` returned no entries. The prospective example was checked without creating it. This is local exclusion/index evidence, not authority, access control or remote backup.
- Where evidence must survive review/interruption/resumption, require authorized persistent storage and useful private source/revision/fingerprint/access references. Verify changed evidence before reuse. Disposable scratch may be temporary; do not substitute it for required continuity.
- Git remotely preserves only eligible committed records when authorized push succeeds. Ignored evidence remains local; machine/storage transition may lose it. Disabled supplies no exact-history/remote guarantee. Required evidence and Reviewer access remain prerequisites; resolve/block actual missing access/retention through existing contracts.
- Implementation remains in canonical project locations; Task results/reports/evidence follow purpose-appropriate numbered areas. `published/` is not publication authority. Overrides do not imply historical migration or universal compatibility.

Existing helper `--path` and workspace arguments support supplied mappings; no general mapping resolver is selected. Git/authority checks stay in workflow owners, not pure record writers. Structural preflight checks supplied paths/references, not confidentiality, future retention or permission.

## Format Evidence

B05 `common/markdown.py` supports ATX/fenced boundaries and wrapped metadata; `common/records.py` retains explicit metadata; `common/documents.py` requires flat O-records. Existing record/document/integration test bodies exercise actual Prettier, LF/CRLF, wrapped dependency/metadata, addressed edits and unrelated-byte preservation. New projection/profile/Execution Plan functions are not implemented by that source.

Ran [format_probe.py](format_probe.py) with repository-local Python and installed Prettier `3.10.2`:

```sh
.venv/bin/python tasks/agentic-execution/v0.5/01-simplify-verified-outcomes/02-context/D12-layout-format/format_probe.py
```

PASS: synthetic wrapped HD metadata including `Supersedes`, unchanged IDs/metadata, flat Objective navigation and exact names before/after formatting. PASS: nested Objective hierarchy rejected, supporting D11's no-new-hierarchy approach. LIMIT: relationship projection, profile resolution and Execution Plan semantics are not implemented/tested by this probe. Formatting uses STDIN/in-memory output; no empirical evaluation or runtime integration.

## Implementation Verification Scope

Use the existing generator/parser family. Extend only necessary structures, with deterministic compatible output and tolerant parsing of explicitly supported wrapping/whitespace/headings/lists/fences/LF/CRLF. Verify relationship targets/projections, complete role/gate profiles, Execution Plan identity/status and structural references before/after permitted formatting. Assert stable IDs, semantic content, relationship meaning and applicable authority/version identity.

Preserve append-only history, unrelated regions, exact original responses, update-token conflicts and uncertain-write recovery. Formatting changes bytes: never format frozen inputs/immutable originals or automatically invoke it after each mutation. No second formatter or mandatory runtime formatter dependency. Distinguish formatting from substantive changes and re-review actual changed meaning.

## Outcome

HD006/HD007 and formatting have a coherent feasible scope in existing owners/tests. No source/helper/layout/ignore migration implemented. D13 integrates defaults, current override, actual retention limits and new-structure regression obligations into O01-O04.

## Later Correction under HD010 and HD011

The original flat-navigation probe and nested-format rejection remain actual historical results, not a justification to refuse structural grouping. [D14](../D14-structural-objective-grouping/README.md) establishes grouped ATX/Prettier feasibility and necessary shared document-parser/writer changes. Its optional Group hierarchy and identifier convention replace the affected D11/D12 design inference; layout, private retention, formatting/preservation boundaries and the original probe's stated limits are unchanged. No candidate grouping implementation or empirical behavior is claimed.
