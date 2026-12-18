# Optional Observations

Observations are an optional diagnostic record that supports later analysis and improvement of this Skill. The Executor notices something diagnostically valuable, records it when practical and authorized, and continues the existing work. They are agent-authored notes, not tracing, hooks, telemetry or a runtime log. This reference is their single owner.

## Enablement

Observations are off by default. An authorized project instruction (for example in AGENTS.md: "Agentic Execution Observations: enabled.") or an explicit human direction enables or disables them for the Tasks it covers. A human direction for a Task prevails over project instructions until the human changes it; project storage and confidentiality restrictions still apply. Note such a direction as ordinary dialogue where writes are permitted, so that invocation and recovery can establish the current setting from project instructions and the recovered dialogue. When the setting cannot be established, leave capture off without asking the human for this alone; an unrecorded direction is not a Task finding. An existing record by itself does not enable capture.

The setting is diagnostic configuration: not one of the five consumer execution policies and not a lifecycle decision, so it needs no Human Decisions, Task Ledger or Plan entry, review or approval. Disabling stops further appends and preserves existing entries. Capture is available to Tasks whose governing Skill revision includes this reference, including after a normal authorized adoption; enabling it never adopts a newer revision.

## Capture

Only the Executor captures; Reviewers do not write Observations. Their own-workspace/new-original permission under [Review protocol](review-protocol.md) does not extend to this record. From authorized Task initialization until Close or abandonment, including after recovery and only where the Task's current restrictions permit writes, record diagnostically valuable positive or negative observations about Skill use, instruction clarity or efficiency, model/harness/tool behavior, human interventions, deviations, effective safeguards, recovery or external changes.

Capture is permitted brief incidental work under the Progress invariant and [Waiting and continuation](waiting-and-continuation.md#pending-work-and-waiting). Append each distinct event or recurring pattern once at the next natural boundary: after the current operation, after a dispatch and its invocation record but before entering the wait, or when consuming a result; add a later entry only when new evidence changes it. Duplicates after recovery are acceptable; no reread of the record is needed. Keep ready actions, human restrictions and genuine waits first; capture uses no extra investigation, checks, Steps, reviews or closeout sweep, and is skipped when impractical. Excess diagnostic activity is an efficiency concern unless it affects mandatory guarantees; address any material consequence under [Review protocol](review-protocol.md#assignment-and-response).

## Content

Apply [Confidentiality by Default](task-artifacts.md#confidentiality-by-default) to all diagnostic content/metadata. Do not disclose sensitive audit/correction circumstances through observations; use only permitted neutral references or skip capture. Ignored storage alone does not authorize retention.

Keep each entry concise and evidence-linked: context, what happened, impact, response and evidence references, as useful. Label the basis of each claim — observed (e.g. tool output), human report, established cause (with evidence), hypothesis or unknown — and state only what that basis supports; hidden reasoning and unobservable model settings stay unknown. Note the event time when known and different from the recording time, labelling retrospective or uncertain timing. Link authoritative Task records instead of copying them, and omit secrets, private reasoning and unrelated sensitive content. Corrections are new entries referring to the earlier IDs.

## Relationship to the Task

Observations have no governing authority; the owning Task records remain authoritative. Handle any material Task issue, however noticed, in the existing governing records and workflow. Observations authorize, require and waive nothing, and an append is not a lifecycle event: no Task Ledger event, and the timestamp capture policy does not apply. They are outside required review submissions, snapshots, checkpoints, completion evidence and recovery prerequisites. Reviewers have no duty to read, require or assess them. A missing, partial or failed record is not a Task issue, and diagnostic changes never affect acceptance or require another review, checkpoint or publication. Separate authorized Skill diagnostics may analyze them outside the Task lifecycle.

## Storage

Default: `<Task Directory>/99-observability/observations.md`, covered by the Task Directory's existing storage authorization unless project instructions say otherwise. Where they do, use an authorized alternative location or skip capture. In Git mode save an existing permitted file unchanged with the full Task directory at its ordinary commit boundary; this creates no duty to create, read, repair or validate diagnostic content. Its content remains outside acceptance claims and diagnostic edits require no extra review/checkpoint. Finish any authorized capture before the final commit, not as a post-Close append. Project-excluded files stay outside commit coverage. Sharing beyond existing project authority requires separate authorization; there is no automatic upload, cross-project collection or publication. Consumer projects own their observations.

## Append helper

Use [observations/append.py](../scripts/observations/append.py) under [Record helpers](record-helpers/collections.md), resolved relative to the governing Skill root:

```sh
python "<governing-skill-root>/scripts/observations/append.py" "<task-dir>" --create \
  --title "Early reviewer wait returns" <<'EOF'
Observed: reviewer wait returned early twice without a result; hypothesis: harness timeout. Ledger LE014.
EOF
```

Literal UTF-8 STDIN supplies concise multiline Markdown. Records use `### OBS001 | Title`, leading **Recorded At** metadata and `#### Observation`; the helper constructs the wrapper and allocates the ID. `--create` exclusively creates the absent file and immediate directory with a canonical collection and first record; it never accepts/replaces an existing empty or partial file. Current UTC is **recording time**, not occurrence time. The JSON receipt includes persisted Markdown and applicable read-back/preservation facts, not the truth of the content. Reuse that receipt without an extra clock or mechanical reread.

The shared safety/uncertain-write contract applies; after an uncertain failure or lost receipt, reconcile actual content only if choosing to resume capture, never automatically retry. Earlier entries stay as written. Skip capture when unsupported or impractical rather than introducing an ordinary manual route. Diagnostic failure creates no review, recovery or Task obligation.
