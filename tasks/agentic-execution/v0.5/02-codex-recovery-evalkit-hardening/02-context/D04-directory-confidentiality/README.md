# D04 - Directory Snapshot Confidentiality Proposal

## Question and Primary Evidence

How does directory capture reject contamination before reading contents while
preserving complete selected-Skill identity and existing source semantics?

Reused the fully read current `evalkit/snapshot.py` and `tests/test_snapshot.py`;
inspected `tests/synth.py`, capture/storage ordering in `prepare.py`, existing
authentication-state naming in EvalKit source and evidence exclusions, and installed
`git check-ignore -h`. No real confidential file, authentication state, Git
configuration contents or secret value was read. No new test or production patch
was executed during Discovery.

Current `_capture_directory` enumerates and reads bytes twice; it validates entry
types/default excludes and consistency, not recognized confidential names or
Git ignores. `freeze` calls capture before creating fingerprint storage. Git
captures committed blobs; worktree captures tracked plus untracked-not-ignored
files. `content_fingerprint` uses sorted path/SHA-256/executable-bit rows, independent
of provenance. These existing owners must remain.

## Bounded Recognized Artifacts

Proposed recognition applies to source-root name and relevant relative components
within the selected source, not arbitrary private ancestors outside that source.
Use deterministic case-normalized basename/path classes, no content inspection:

- `private-evidence/`, including an empty recognized directory and when it is the
  selected root itself; `.auth/` as a recognized authentication-state directory.
- `.env` and `.env.*`, including nominal examples. A recognized name is rejected
  without trying to decide whether its contents are harmless.
- `auth.json`, `credentials.json`, `cookies.json`, `auth-state.json`,
  `*.auth-state.json`, and bounded browser-state naming families
  `storage-state*.json`, `storage_state*.json`, and `storageState*.json`.
  `.auth/` covers generic state filenames inside that recognized directory.

The existing evidence packer already recognizes `auth.json` and `.env` variants;
that supports naming but is not a directory-capture validator. Do not import its
broader archive-exclusion policy as a generic secret framework. Unknown filenames
or secret-looking contents are outside this protection boundary; `state.json`
alone is too generic to reject every ordinary Skill fixture.

## Pre-read Validation and Capture

1. Validate the existing source root and entry types; produce a deterministic
   complete inventory of directory entries and actual capture candidates without
   reading their contents. Respect existing non-Skill/default exclusion semantics;
   do not traverse excluded Git metadata as Skill content. Recognized relevant
   confidential directories are rejected, not silently pruned.
2. Validate every candidate against recognized path/name classes and applicable
   Git ignores before **any** selected file content is read. A contaminated
   directory source fails as a whole, with bounded safe diagnostics and no secret
   values. No filtered "complete Skill" snapshot or new exclusion rule is created.
3. Read only the validated fixed candidate inventory, not a fresh recursive walk
   that could discover new unvalidated files. Keep existing ordinary-file/link
   checks and consistency comparison. Repeat inventory/validation for the existing
   consistency pass; detected changed names/types/content fail capture.
4. Preserve existing file records, executable-bit meaning, fingerprint algorithm,
   freeze/install verification and all Git/worktree selection behavior. Snapshot
   storage receives content only after successful capture.

Exact small helper decomposition/error wording belongs to Batch Planning. There
is no AI scan, reusable secret-classification framework, compatibility alias,
configuration switch, new lifecycle gate or permission normalization.

## Applicable Git Ignore Boundary

For a source inside a Git worktree, use native Git discovery and a NUL-delimited
ignore query over would-be captured paths, respecting nested `.gitignore`,
`.git/info/exclude`, configured global exclusions, negations and actual tracked
versus ignored semantics. A tracked file merely matching an ignore pattern is
not Git-ignored; recognized-name checks still apply independently. Do not use
`--no-index` to silently redefine that requirement.

**Important existing-wrapper constraint:** snapshot `_git` sets
`GIT_CONFIG_GLOBAL` and `GIT_CONFIG_SYSTEM` to the null device. Blindly reusing it
for this new validation would omit applicable global ignore configuration. The
directory-only ignore query must honor the source's applicable ignore rules while
remaining read-only/noninteractive/no-optional-locks. Preserve the existing wrapper
and source semantics for Git/worktree capture rather than globally changing them.

A definitely non-Git directory remains a directory source. Unexpected discovery,
permission, malformed-rule or ignore-query failures fail closed rather than be
treated as "not in Git" or "not ignored". Document availability of native Git
where worktree-aware validation is required. Ignore configuration is validation
input, not part of selected Skill content identity; it may affect source eligibility
without changing a valid fingerprint. Do not copy configuration or private path
contents into manifests for reproducibility.

## Focused Synthetic Regression Matrix

- Each recognized file/directory class, selected recognized root, empty/nested
  private evidence, `.env` variants and authentication/browser state.
- Git-ignored capture candidates under root/nested rules, info/global excludes,
  ignored parent directories, negation and clean tracked/not-ignored cases.
- A default-excluded non-Skill entry is not a captured candidate; preserve existing
  default exclusions and explicitly test their interaction with recognition.
- Mock sensitive `read_bytes`/copy sentinels and assert **none** is reached for any
  contaminated source; include a legitimate file sorted before the contaminated
  path to prove validation is complete before reading, not per-file interleaving.
- `freeze` on a rejected source creates no fingerprint store entry and copies no
  source contents. Clean directory/Git/worktree sources with equal effective
  content have equal fingerprints and retain existing mode/freeze/install behavior.
- Unknown non-benign Git errors, symlinks/special files, changed inventories and
  existing consistency cases fail safely without relaxing other source paths.

Use existing standard-library unittest/mocks and synthetic Git builders. Keep
private working artifacts in the Task's excluded workspace; a clean source fixture
must not accidentally inherit the outer repository's private-evidence ignore
rules (use a self-contained synthetic repository or an explicit non-Git test
stub as appropriate). Synthetic tests do not establish universal filesystem races
or secret-detection completeness.

## Protection Boundary and Completion

This protects stable directory sources against recognized artifacts and applicable
ignored capture candidates. It is not a secret-value scanner, confidentiality
certificate, transactional directory snapshot or adversarial concurrent-path
defense. Unknown renamed secrets, malicious modification after validation or
ordinary-file content changes into unrecognized sensitive data remain outside the
name/ignore boundary. Existing consistency checks detect observed changes, not
proof that sensitive data was never available in all races. Retain the accepted
local permission risk; add no permission contract or migration.

D04's planning completion condition is met: deterministic recognition, complete
pre-read ordering, Git applicability, identity preservation, focused tests and
limitations are specified. Implementation and actual regression execution remain
after reviewed Definition, Human approval and launch. D03's separate missing input
still blocks overall readiness.
