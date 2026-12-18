# D09 - Canonical Record Retrieval

## Decision

Select bounded literal complete-record filtering and compact matching-ID/title output as an optional extension of existing collection readers. Keep exact IDs, last-N, complete history and `rg` available. Defer regex, generalized queries, a duplicate index and mandatory Batch/Step metadata. This is a proposed implementation disposition, not measured tool or context savings.

## Source-Supported Comparison

B05 `scripts/common/records.py:read` loads and parses the complete collection before selecting records. It already holds exact heading boundaries, original record Markdown, IDs, titles and leading metadata; `common/cli.py` exposes IDs/list/last/all. Literal selection can reuse this parsed representation without changing canonical recording or adding another store.

| Alternative | Benefit | Cost / Boundary | Disposition |
| --- | --- | --- | --- |
| `rg` then exact-ID read | Existing flexible search, no software | Matching lines are not complete records; caller reconstructs IDs/boundaries | Retain for navigation, noncollections and complex searches |
| Literal complete-record match | Returns matching records directly, preserves scope/qualifications in each record | Small shared selector; may match prose incidental to the question | Select optional case-sensitive literal containment in record text |
| Compact matching list | Low-output navigation to full records | Must report selected/total coverage and never imply complete authority | Select same filter plus existing compact representation |
| Regex/query language | More expressive search | Escaping, error/combination semantics and maintenance | Defer until concrete value warrants it |
| New structured scope fields | Potential precise lifecycle filtering | Recording, migration, validation and semantic scope tax | Not selected; existing IDs/prose suffice initially |
| Separate index or Ledger | Faster independent store | Synchronization, authority and recovery cost | Reject |

Match the original complete parsed record, not an arbitrary line window. Preserve stored order and bytes; disclose source and total/selected coverage, zero matches and malformed-source failure. A bound limits output only after filtering and must disclose omissions. Exact option spelling and combination rules are reversible Batch Planning; begin with a small unambiguous interface rather than every possible selector combination. No universal mandatory filter use or new recording fields.

## Actual Usage Research Boundary

Targeted streaming inspection revisited authorized D02 session/artifact references and matched actual calls to tool results. Revisitable references, classification, exclusions and source-specific findings are retained only in the centralized ignored C01 workspace. This tracked recommendation relies on the public/package-source boundaries above, not transferred restricted observations. Selection is not representative; no empirical comparative trial or measured savings occurred.

## Verification And Recovery

Use shared parser regressions for matches in title/body/metadata, fenced headings, literal metacharacters, multiple/zero matches, compact/complete results, limits, record order and pre/post-Prettier boundaries. Filtering never excludes later restrictions for authority purposes; full-history/projection reconciliation under D07 and existing recovery remains required. Independent review assesses completeness for the actual question. Failed parsing or missing history cannot return a confident partial result. No query cache, semantic search, automatic applicability or lifecycle transition inference.

## Outcome

Material P27 retrieval scope is resolved; exact helper details remain reversible. D02 research was reused, not restarted. Benefits remain hypotheses for the external handoff under HD003.
