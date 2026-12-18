# Shared deterministic helper contract

Read this shared contract and only the operation page needed now; reuse reliably current guidance. Use scripts from the actual governing Skill root for supported ordinary mutations. Python owns mechanical formatting, ID allocation, persistence and reported read-back checks. The Executor owns Task semantic content, materiality, authority, temporal provenance, approval impact and recoverable governing versions; the Reviewer owns its Review Ledger, authorized working artifacts and original review content. Markdown is authoritative; JSON is an operation response, never permission or independent acceptance.

## Choose an operation

| Need                                                                                         | Operation contract                                                       |
| -------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------ |
| Initialize, append/read records or Request exchanges, update risks or set the Ledger pointer | [Collections](record-helpers/collections.md)                             |
| Initialize/edit Brief/Plan, or read/set existing Execution Plan regions                      | [Documents](record-helpers/documents.md)                                 |
| Retrieve complete working Brief/Plan and current pointer                                     | [Task Context](record-helpers/context.md)                                |
| Check selected cross-artifact structure without mutation                                     | [Task preflight](record-helpers/context.md#bounded-structural-preflight) |
| Reviewer writes its assigned original                                                        | [Original review response](record-helpers/review-response.md)            |
| Reviewer initializes/maintains its assigned recovery Ledger                                  | [Review Ledger](record-helpers/review-ledger.md)                         |
| Uncertain write, lost receipt, unsupported history or authorized repair                      | [Exceptional recovery](record-helpers/recovery.md)                       |

The interfaces require Python 3.12+ and the standard library; no installation, Git, database or runtime formatter. Invoke scripts directly from any working directory; `--help` gives argument spelling. Collection/document commands take an existing `<task-dir>` and default to their operation page's paths. `--path` is an established authorized mapping, relative to Task Directory or absolute, not path discovery or authorization. Context and review writing have their own path arguments.

## Literal input

Use short structured arguments and direct literal UTF-8 STDIN for multiline content. No intermediate content file or short-body argument is needed. A quoted macOS-shell heredoc preserves literal content; an executable fictional example is in [Collections](record-helpers/collections.md#literal-input-and-time).

On Windows use an established UTF-8 STDIN mechanism for the actual Python/PowerShell combination. A single-quoted here-string with explicit UTF-8 pipeline encoding is a candidate, not verified Windows capability. Establish literal quotes, dollar signs, backticks, Unicode and CRLF behavior before relying on it. STDIN avoids argv exposure, not harness logging or disclosure restrictions.

## Receipts and failures

Success reports actual `status`, `operation`, artifact location and applicable verification facts. Operation pages define their payloads. **A verified successful receipt is sufficient for the mechanical facts it actually checks.** Do not allocate IDs, reconstruct headings, acquire another timestamp, or reread/Git-check unchanged content solely to reconfirm those facts. Read when semantics or an update basis are not reliably available; semantic understanding, authority, reviewed scope, recoverability and external outcomes remain separate.

Structured errors on stdout with nonzero exit distinguish `not_written` from `uncertain`. An uncertain write or lost receipt may already have changed the target: preserve evidence and follow [Exceptional recovery](record-helpers/recovery.md) before further affected mutation, not an automatic retry. A candidate ID in an uncertain error is unverified. Optional Observation failure may be skipped without a governing recovery obligation.

## Writer and host boundaries

Task collections and governing documents have one sequential Executor writer; each Review Ledger has its assigned Reviewer writer. Reviewer writes only authorized own-workspace artifacts and its assigned new original; Executor does not author or alter independent Events/findings. Reconcile authorized human/editor/tool/formatter changes before further writes. Parent-path authorization and actual host access restrictions remain caller responsibilities; Review Ledger relative-path validation is not caller authentication or a host sandbox. Target checks reject linked/reparse/hard-linked files and unsafe mutations. Direct append preserves existing bytes but is not atomic/transactional append. Replacement checks the empty same-directory temporary file's ownership, ACL and file flags before writing content or broadening permissions; it then applies the original ordinary permissions before synchronization and atomic `os.replace()`, and verifies content and access controls. Owner/group, mode, file flags and ACL safeguards remain; changes to the target's protected flags are conflicts, and ACL differences or unavailable inspection block replacement rather than weaken access. Linux uses the system POSIX ACL library (`libacl`); macOS and Windows use their native ACL/security APIs. Windows ACLs are not POSIX mode bits.

Extended file attributes are outside the Task Record persistence contract: helpers do not enumerate, copy, compare or delete them, and their presence alone does not block replacement. The operating system may lose or reassign them on replacement; preservation is not guaranteed. OS-enforced restrictions still apply. Native filesystem tests use synthetic fixtures and run only on supported platforms; simulated coverage is not an actual platform run. These checks are not locks, exactly-once delivery, a path sandbox, unsynchronized multi-writer safety or universal durability. External formatting changes bytes and must respect reviewed/frozen versions; helpers never run a formatter.
