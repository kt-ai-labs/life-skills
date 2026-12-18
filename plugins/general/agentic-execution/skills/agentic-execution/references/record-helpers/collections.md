# Record collections and Ledger pointer

Use with the [shared helper contract](../record-helpers.md). All script paths below are relative to `<governing-skill-root>/scripts/`; the first argument is the existing `<task-dir>`.

## Commands

| Artifact / default                                         | Entrypoints                                                | Required metadata / STDIN                                                                                                                                                           |
| ---------------------------------------------------------- | ---------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Ledger / `task-ledger.md`                                  | `ledger/init.py`, `append.py`, `read.py`, `pointer-set.py` | Init/pointer-set: permitted [pointer fields](../task-ledger.md#current-recovery-pointer) on STDIN. Append: `--title`, time options; event prose on STDIN.                           |
| Human Decisions / `human-decisions.md`                     | `human-decisions/init.py`, `append.py`, `read.py`          | Append: `--title`, `--actor`, `--scope`, `--disposition`, time options; `#### Decision` and `#### Basis` on STDIN.                                                                  |
| Agentic Decisions / `agentic-decisions.md`                 | `agentic-decisions/init.py`, `append.py`, `read.py`        | Append: `--title`, `--phase`, `--scope`, time options; `#### Decision` and `#### Rationale` on STDIN.                                                                               |
| Risk Tripwires / `risk-tripwires.md`                       | `risk-tripwires/init.py`, `add.py`, `read.py`, `update.py` | Add/update: `--title`, `--scope`, `--status`; `#### Risk`, `#### Trigger`, `#### Response` on STDIN. Update also takes RT-ID and `--expected-version` from the actual read/receipt. |
| Optional Observations / `99-observability/observations.md` | `observations/append.py`, `read.py`                        | Append: `--title`, prose on STDIN; `--create` permits fresh creation on first append. Recorded At is generated.                                                                     |

Ledger/HD/AD/RT init exclusively creates the canonical file, never replacing or accepting an existing empty/partial file. Initialize required histories during authorized bootstrap before D00; RT only when needed. Init invents no event or decision. Observation create-on-first-append is the sole combined creation path. Reconcile interrupted initialization rather than repeating blindly.

## Compatible Markdown

Use UTF-8, consistent LF or CRLF, a final newline and ATX headings. Prettier wrapping of metadata/list items is tolerated, not performed. Collections have one canonical title (`# Task Ledger`, `# Human Decisions`, `# Agentic Decisions`, `# Risk Tripwires`, `# Observations`) and final `## Events`, `## Decisions`, `## Risks` or `## Observations` section. Ledger has `## Current Recovery Pointer` immediately before Events.

Each record is `### LE001 | Meaningful title` (HD/AD/RT/OBS respectively), leading metadata and semantic `####` sections. Titles that would change their ATX boundary, such as a trailing space followed by `#`, are rejected before writing. Ledger/OBS wrap prose in `#### Event`/`#### Observation`; do not supply that wrapper. Decision/risk content starts with its required nonempty sections; deeper sections are allowed. A risk has Scope/Status metadata and `#### Risk`, `#### Trigger`, `#### Response`; [Risk Tripwires](../risk-tripwires.md) owns its meaning and authority.

Keep paragraphs, lists, links and inline formatting readable. Balanced fenced examples may contain literal headings without creating records. Raw HTML/comments, setext headings, hidden/ambiguous boundaries, duplicate/nonmonotonic/gapped active IDs and incomplete tails are rejected. Do not place actual record identities outside their owning collection. Full structure is checked for ambiguity, but only selected content is returned. Historical formats are not automatically converted.

## Literal input and time

Fictional macOS-shell example, not a real decision:

```sh
python "<governing-skill-root>/scripts/agentic-decisions/append.py" "<task-dir>" \
  --title "Use a common comparison basis" --phase Definition --scope O01/O02 \
  --time-kind now <<'EOF'
#### Decision

Proposed: compare the candidates on identical inputs; not yet exercised.

#### Rationale

Preserve comparability. Literal text such as `$VALUE`, `$(example)` and backticks
must not be expanded by the shell. Link actual evidence in a real Task.
EOF
```

Ledger/HD/AD require `--time-kind`: `now` for a contemporaneous Executor-controlled transition; `captured --timestamp "YYYY-MM-DD HH:mm:ssZ"` for reliable already-captured event time; `observed` for receipt/observation now or supplied earlier full UTC; `historical --timestamp ...` for supported recovered full/partial/`unknown` time, with `--reason` for partial/unknown. Receipts return persisted Time/Time Basis and optional Timing Note. [Timestamp policy](../timestamp-policy.md) owns temporal semantics; code cannot certify historical contemporaneity. Reuse returned time for the same event; capture earlier only when the actual boundary precedes persistence. RT generates no event timestamp. OBS Recorded At is recording time, not occurrence time.

## Selective reads and receipts

`read.py` takes exactly one selector: one/multiple IDs, `--last N`, `--list` or `--all`; Ledger also accepts `--pointer` alone. Multiple IDs return in stored order. Lists return IDs/titles/structural metadata without bodies. Last-N/list are navigation, not complete authority assessment: selected HD approvals do not exclude later revocation. Expand reads when required; reconcile later AD dispositions and governing versus live RT content.

Record receipts contain `record`/`records` with `id`, `title`, `locator`, `metadata`, `markdown`; RT also has `version`. Pointer returns Markdown without an invented record ID. Reuse the actual persisted content and verified mechanical facts under the shared contract; read semantic content/update tokens only when needed.

### Literal record filtering

Collection `read.py <task-dir> --contains LITERAL` optionally returns complete records containing that case-sensitive literal anywhere in original Markdown, including title, metadata and fenced examples. `--list` gives the existing compact ID/title/metadata payload; positive `--limit N` bounds output after filtering. Do not combine with IDs, last/all/pointer. Empty literals and invalid limits fail. Coverage reports total/selected/matched records and omitted matches; zero matches is an empty result, not missing history. The whole collection parses before selection. Exact-ID/whole-history reads and `rg` remain available; matching records alone never establish complete authority or semantic applicability.

### Explicit Human Decision Relationships

HD append optionally takes `--supersedes HD001 HD002`, `--revokes`, `--refines` or `--conflicts-with` in the same form. Metadata stores those canonical fields as comma-separated IDs. Targets must be distinct known earlier HD IDs, with no self/forward/dangling or contradictory link to the same target. Complete canonical history is checked before append/read; unsupported relationship spellings fail rather than masquerade as absence. All historical bytes remain exact. The author establishes actual whole-choice scope and authority under [Human Decisions](../human-approvals.md#human-decisions-history), not the metadata validator.

`human-decisions/read.py <task-dir> --recorded-effective` optionally computes full retained records; only `--list` may combine for compact output. It returns source SHA-256, complete parsed prefix, retained records, excluded IDs with explicit supersession/revocation witnesses, declared relationships and unresolved warnings. No recency/prose inference, expiry or fulfilled exclusion. Refinements and legacy/conditional choices remain; undeclared relationship IDs expose incomplete semantic coverage, not a corruption finding. Competing replacement branches retain their predecessor and alternatives without choosing a winner; a later explicit whole-choice resolution can replace the alternatives. Declared conflicts remain visible until their replacement structure resolves them. Later revocation of a replacement does not silently restore earlier authority. Excluded originals remain available through exact-ID/full-history reads. A successful view is not complete authority, applicability, atomicity or consent; expand histories and independently reconcile material uncertainty.

### Request append

`request/append.py <task-dir> --speaker Human|Executor --title TITLE --time-kind KIND` uses the same time options and literal STDIN. Default `01-task/request.md` must exist with one `# Request` root; `--path` selects an authorized mapping. `--create` exclusively creates an absent file in an existing parent. It never initializes over existing/partial content. Each exchange is a level-two speaker/title heading with time metadata and supplied prose; any supplied headings start at level three. Repeated titles are permitted. Existing history bytes and newline style remain exact; balanced fenced examples do not create boundaries. Unsupported histories retain their applicable authorized recovery route, not automatic conversion. The author normalizes faithful content under [the recording policy](../task-artifacts.md#human-intent-language-and-recording-policy); the helper establishes neither consent nor a Human Decision.
