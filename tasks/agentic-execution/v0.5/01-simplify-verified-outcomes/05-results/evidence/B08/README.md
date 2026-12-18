# B08 | Document Ownership Correction Evidence

Implementation verification under [B08 Planning](../../../04-reviews/02-execution/batches/B08-planning-r01.md), not empirical evaluation or complete-audit acceptance. AD020/LE141 and [B06-execution-r02](../../../04-reviews/02-execution/batches/B06-execution-r02.md) establish B06-EX-003 and the existing correction lifecycle.

## Correction and Necessity

The existing document ownership guard now recognizes numeric G/O/TS-prefixed visible headings before requiring the bar separator. Misplaced bare/suffix forms cannot silently escape inventory/coverage. The same owner rejects canonical misplaced forms; ordinary mentions and balanced fenced examples remain usable. Only `scripts/common/documents.py`, `tests/test_document_cli.py` and `tests/test_preflight.py` change. No new parser, gate, framework, compatibility layer, state or instruction is added.

Two new document tests cover public/API mutations, no-write failure, literal retrieval and ordinary/fenced controls in LF/CRLF. One new preflight test exercises 44 flat/grouped LF/CRLF cases through direct parse/coverage and production API/public CLI, preserving fixture bytes. Existing suites retain full grouping, allocation, correspondence/dependency, retrieval, safe-write/recovery and integration coverage.

Omission leaves an explicitly accepted O02 structural ownership/coverage guarantee incomplete. This is a localized structural correction, not proof of data loss, semantic gate bypass or a defective actual C05 pair. Prior B06-EX-001/002 corrections and historical acceptances remain valid.

## Actual Verification

Focused Executor runs under repository-local Python `-B`, completed exit 0, no skips:

- `test_document_cli.py`: 27 tests in 14.150s, OK.
- `test_preflight.py`: 10 tests in 6.276s, OK.

Full changed-candidate regression completed with exit 0: **229 tests in 52.934s, OK, skipped=1**, retained in [regression.txt](regression.txt). The skip is native Linux POSIX ACL coverage on macOS, not a native Linux or Windows pass. Command:

```sh
.venv/bin/python -B -m unittest discover -s plugins/general/agentic-execution/skills/agentic-execution/tests -v
```

The full suite includes existing grouping, integration, references/package, formatting, storage/authority and preservation regression. No unchanged historical suite is relabelled as current verification. Scoped whitespace checks pass. No operational Markdown changed: the same **38** paths total **273031 <=274269 UTF-8 bytes** against governing baseline `99bc92ff02bd5da78ea4dcb134dd99d0cef0df83`; entrypoint remains **8976 <=9000**. No source owner is relocated or guarantee waived.

[Source manifest](source-inputs.sha256) covers all **115** canonical inputs; [repository manifest](repository-inputs.sha256) covers the same **ten** affected repository/product/package inputs, unchanged from B07. Both were verified against actual files after regression. They identify tested content; the submitted Snapshot supplies Git recovery.

| Artifact                 | SHA-256                                                            |
| ------------------------ | ------------------------------------------------------------------ |
| source-inputs.sha256     | `fb58bf7ded09836a37cecc3f43ba781cf5e17ea0b8c7ba2f48ed48ce469da523` |
| repository-inputs.sha256 | `97ade80af92a726f92fcdcee780db4b473984160017963600c6983ed871220bd` |
| regression.txt           | `b9dcee8af0ece369bf2fab9536718dd9a9220cd11435d70d87a8e8917302afb0` |

## Dependents and Limits

Historical B02 document/grouping, B03 retrieval/Context and B04 composed-preflight evidence retain their original versions. Current dependent reliance must use B08 corrected-source regression/identity. Unchanged decision/profile/storage/authority and product/package inputs retain their established basis; no blanket historical rerun is required. B07's full suite remains historical once this candidate changes.

Whole-B08 independent Execution and complete private preservation remain pending. Original B06/E18 stays suspended until correction acceptance/preservation, renewed Planning and COMPLETE Skill/affected-architecture re-audit; patch-only acceptance cannot substitute. HD003/HD009 external handoff/suspension and all final gates remain unfinished. Static/synthetic evidence establishes actual checked mechanics, not model adherence, installed-client behavior, semantic confidentiality/compatibility or lower Total Cost per Verified Outcome. No empirical evaluation or evaluation-specific artifact is created.
