# Review Ledger operations

Use with [shared helper mechanics](../record-helpers.md); [Reviewer workspaces](../reviewer-workspaces.md) owns assignment, content, ownership and recovery. The Reviewer invokes the governing Skill's `scripts/review-ledger/` entrypoints. The first argument is its **existing assigned workspace**, not Task Directory. Executor allocates the directory, not the Ledger. All commands return JSON; multiline UTF-8 content uses the existing literal STDIN convention. No content file, dependency or extra gate.

| Entrypoint                   | Arguments and STDIN                                                                                                       |
| ---------------------------- | ------------------------------------------------------------------------------------------------------------------------- |
| `init.py <workspace>`        | `--task`, `--role`, `--scope`, `--lineage`, `--skill-revision` from assignment; pointer metadata on STDIN                 |
| `append.py <workspace>`      | `--title`, `--round`, `--submitted-versions`, `--time-kind` and applicable `--timestamp`/`--reason`; event prose on STDIN |
| `read.py <workspace>`        | Exactly one: RE IDs, `--last N`, `--list`, `--all` or `--pointer`; no STDIN                                               |
| `pointer-set.py <workspace>` | Pointer metadata on STDIN; preserves identity and exact historical bytes                                                  |

Optional `--path` is an already authorized **relative** Ledger mapping within the assigned workspace. Reject absolute paths, parent traversal, alternate-platform escape syntax and linked/reparse roots or descendant parents/targets; parents must already exist. Existing target safeguards also reject nonregular/hard-linked files. These checks do not authenticate the workspace argument or caller, confine arbitrary tools or provide a race-free OS sandbox. Choosing another workspace argument can bypass the intended assignment at the caller level; instructions and actual host restrictions own that boundary. Do not claim helper confinement as host enforcement.

Role/scope/lineage use the [allocation contract](../reviewer-workspaces.md#allocation-and-identity). The identity header is mechanically validated and preserved, never updated by pointer replacement. The pointer allows Assignment/Round/Submitted Versions/Focus/Next and optional Blocker, no headings or recap; max 150 words. Review Events have Time/Time Basis, applicable Timing Note, Round and Submitted Versions; code wraps literal prose in `#### Event`. Use the [compatible Markdown and time conventions](collections.md#compatible-markdown), with `# Review Ledger`, `## Current Recovery Pointer`, final `## Review Events`, `### RE001 | Title`. Factual truth, current applicability and completeness remain Reviewer responsibilities.

Init exclusively creates a fresh file; append allocates from actual valid history starting at RE001. Init returns actual Markdown and exclusive-creation/read-back verification. Append returns the actual persisted record/metadata and history-byte preservation. Reads return selected records in stored order and explicit coverage; lists omit bodies. Pointer reads/replacement return actual pointer Markdown; replacement also verifies historical/unaffected bytes. Successful receipts establish only their mechanical facts, never findings, authority or gate acceptance.

Every successful Review Ledger receipt includes the parsed immutable `identity`; artifact locators are workspace-relative even through an authorized parent-path alias. This identifies the persisted header, not authentication of the assigned Reviewer or factual verification of the supplied identity.

Reuse the shared persistence implementation unchanged: exclusive direct initialization, **direct append** (not atomic/transactional append), and same-directory atomic pointer replacement with conflict/read-back, ordinary permissions, ownership and ACL safeguards. Extended-attribute preservation is outside the contract; no xattr inspection/copying. Errors with nonzero exit report `not_written` or `uncertain` and any unverified candidate RE identity. Partial initialization/append and lost receipts require actual-byte recovery before mutation; pointer replacement preserves old or new content but an uncertain receipt still requires reconciliation. Neither exactly-once delivery nor universal crash durability is guaranteed.

Fictional shell illustration only; it establishes no actual assignment or checks:

```sh
python "<skill-root>/scripts/review-ledger/init.py" "<assigned-workspace>" \
  --task fictional --role combined-execution-batch --scope B01 \
  --lineage reviewer-01 --skill-revision "<assigned-revision>" <<'EOF'
- **Assignment:** Task Ledger submission record for fictional B01
- **Round:** B01-planning-r01
- **Submitted Versions:** assigned Snapshot or actual Disabled inputs
- **Focus:** Establish the assigned scope
- **Next:** Check primary evidence against the gate
EOF
```
