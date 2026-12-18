# Evidence, versions and checkpoints

Markdown and existing artifact owners remain authoritative; no state DB, archive, Git wrapper or checkpoint file. Apply [Confidentiality by Default](task-artifacts.md#confidentiality-by-default) to content and metadata before persistence.

## Checkpointing mode

The Plan selects exactly `Git` or `Disabled by human`. Recommend Git; local Git suffices, with no remote requirement. If Git is absent, ask whether the human will prepare it and resume or explicitly disable preservation. Do not initialize Git or silently disable it. [Storage setup](task-artifacts.md#private-or-temporary-storage-setup) owns authorized private-location/exclusion configuration, not general Git management.

A mode change needs an actual Human Decision and addressed Plan update. Honor restrictions immediately; during active review defer submitted Plan edits until Freeze ends or the invocation is safely reconciled. Retain the round's real mode/version. Git-to-Disabled keeps existing commits; Disabled-to-Git starts with actual current content, not invented history. Reconcile effects on relied-on evidence and stricter obligations under [Changes](changes-and-corrections.md); an unchanged review is not invalidated by mode alone. Neither mode waives independent verification, authority or necessary primary evidence.

**Git:** Local commits are the sole Snapshot/Checkpoint mechanism. The **entire Task Directory** is the preservation unit: include all non-ignored new, modified and deleted files plus relevant eligible work outside it. First isolate restricted/non-tracked working material in authorized ignored or outside-repository temporary storage, or legitimately remove disposable files; selective staging cannot leave non-ignored Task artifacts behind. Never commit restricted material for completeness, force-add private files, discard necessary evidence or change immutable originals. Inspect scoped content, filenames and commit metadata before the commit; preserve unrelated working changes and existing staging with scoped staging/commit as needed. A worktree may have a `.git` file; several authorized repositories may need several commit identities. Project exclusions remain binding. Ignored files are not Git-preserved; establish actual authorized source/version and retention limits. Missing necessary evidence/access blocks affected reliance.

**Disabled:** No Snapshot, Checkpoint or surrogate archive/hash/monitoring workflow. The human owns file retention/version history; exact historical recovery and hidden-edit detection are not guaranteed. Keep ordinary records, originals, Freeze and independent/human gates. Use available files, known changes and sources without routine hidden-edit searches or repeated assurances. Region tokens still protect writes, not history. Missing mandatory evidence/authority remains blocking.

## Evidence

Map actual evidence to Plan obligations/O-IDs and Steps/batches. Retain necessary outputs or retrievable sources, executed code/data versions, inputs/parameters, commands/methods, results and limitations. Failures and valid negative/inconclusive outcomes are evidence; absent checks are not passed. Distinguish summaries from primary evidence and latest files from actually executed source.

Use portable relative references or permitted durable identities. Necessary exact private locations/details belong in authorized private storage with neutral ordinary references. Establish authorized access/transfer, useful versions/fingerprints and actual retention before reliance; a digest or ignored path is neither preservation nor transferable evidence. Do not publish private evidence to make review easier. Temporary loss or inaccessible mandatory evidence needs an actual resolution, not a false recoverability claim.

Existing permitted [Observations](observability.md#relationship-to-the-task) accompany ordinary complete-directory preservation but are outside required evidence/review/recovery claims. Their presence creates no diagnostic validation or extra commit duty.

## Identifying reviewed content

Before each Git review, commit a **Snapshot** identifying all submitted eligible records/work/evidence. Reuse an existing commit only if it identifies the actual submission, not dirty changes. Identify governing sources, effective Brief/Plan, submitted HD/AD/LE prefixes and governing/live Risk Tripwires versions or justified absence. Save only necessary source material not already recoverable at an authorized revision. Preparation is not acceptance. Disabled identifies actual available paths/scope/versions without claiming historical preservation.

**Freeze** Executor changes to submitted content until actual review completion or safe reconciliation. Reviewer may write only its assigned new original and authorized workspace. Mutable recovery state and actual later lifecycle appends remain distinct from the submitted prefix; record real invocation/decision/restriction events rather than suppressing them to preserve a hash. Ordinary own-workspace writes do not invalidate the review. Evidence referenced by originals needs identifiable retention; a later gate relying on it submits its actual version/prefix. Follow [Submission](review-submission.md), not a second runtime envelope.

Before advancement, assess changed **claims and dependencies**, not file hashes or a metadata label:

| Difference                                                                                                       | Treatment                                                                                                                   |
| ---------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------- |
| Accurate invocation/response/acceptance records, approval of unchanged presented content, ordinary Close records | Verify the actual later facts and preserve the submitted prefix; no renewed review solely for recording.                    |
| Presentation/navigation repair retaining meaning, access and evidence                                            | Reuse acceptance on an established compatibility basis; record material rationale without synchronized summaries.           |
| New/corrected execution, verification, evidence, tracking or obligation claim, or blocking omission              | Reconcile affected scope/dependencies and obtain required affected acceptance before reliance.                              |
| Changed substantive result, governing input/definition, authority or material risk                               | Stop affected reliance; use Changes/corrections and actual required authority/revalidation. Restrictions apply immediately. |

Receipts establish their actual mechanics, not substantive truth, human authority, preserved versions or independent acceptance. Unchanged acceptances survive only while their basis remains valid. Missing necessary submitted content blocks reliance. Keep governing/live risk and post-submission histories distinct; do not invent future review/closure events or rewrite strategic/index/history narratives merely to synchronize state.

## Checkpoints

After accepted **Execution Batch** review in Git, persist the actual original, acceptance/dispositions/events and operational state, then create/reuse a scoped **Checkpoint**. Verify the accepted result and **all non-ignored Task files/changes** are retained, with no staged, unstaged or non-ignored untracked Task changes left. Unrelated repository work may remain. Only then advance. Later truthful lifecycle records can make Checkpoint differ from Snapshot without changing accepted substance. Retire the Reviewer after preservation.

Definition/Planning or negative review needs no separate Checkpoint; preserve response/records at the next required Snapshot. Corrections get an identifiable new submission. Failed Git leaves preservation pending: retain actual evidence, report the blocker and reconcile before retry or an authorized mode change. Interrupted work may recover a matching existing commit, never substitute another result or infer success. Historical checkpoints remain; substantive historical corrections use new batch/version identities.

The **final Checkpoint** follows both final reviews, actual Final Human Acceptance and persisted Close records under [Final acceptance](final-acceptance.md#4-close). Capture real closure checks before committing, verify complete eligible preservation, then declare Completed in the handoff. Failure remains pending; a precommit terminal label is not completion. Disabled needs ordinary verified persistence, not a Checkpoint.

Do not append a commit's own success/hash to Task files afterward and create a recursive commit loop. Git history and the verified handoff establish actual preservation; later ordinary work may reference a prior checkpoint. [Task Ledger](task-ledger.md) records lifecycle facts, not proof of its own recording.

**Push is separate** unless actual human/project authority requires it with checkpointing. Never infer push/publication permission from Git mode or acceptance; use non-force updates, reconcile concurrent changes and respect the finite authorized scope. Report verified local/remote state separately. Apply confidentiality before commits as well as authorized publication, without a routine full-history audit or per-commit report. Git cleanliness, structural checks and private visibility do not certify semantic confidentiality or deletion from hosting caches/backups. Newly demonstrated blocking deviations still require independent closure through the existing correction/final protocol, not recursive preservation of unchanged substance.
