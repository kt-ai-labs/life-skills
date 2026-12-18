# D02 - EvalKit Recovery Integration

## Question and Scope

How can existing preparation and execution install the separate production adapter
with immutable identity, native trust, Root registration and isolation? Source
investigation only; no prepared trial, configuration change or live invocation.

## Established Owner-Level Gaps

At baseline `d44a1c30475d112080214dd79984431fdc96cc86`:

- `snapshot.capture/verify_tree` require `SKILL.md`; `_prepare_into` freezes and
  installs only the selected Skill. There is no adapter selection or identity.
- `_fixture_files` includes `.codex/hooks.json`. Adding it after fixture commit and
  fingerprints must fail `verify_prepared`, as intended. Excluding it would weaken
  integrity rather than integrate it.
- `live.run_trial` verifies preparation and isolation, creates a new private home,
  copies the exact rendered config/catalog and launches the strict native client.
  No project trust or native Hook trust is prepared for that home.
- Light fixture `.gitignore` contains only `.tmp/`; production registration rejects
  an incompletely ignored runtime directory. This is an actual source mismatch.
- Production `codex/adapter.py` imports sibling `skills/agentic-execution/scripts`.
  Keeping `.agents/codex/` beside `.agents/skills/agentic-execution/` satisfies that
  layout without changing adapter architecture or creating another Skill copy.

## Concrete Proposed Integration

1. A condition may explicitly select its production recovery adapter source; absence
   means no adapter/Hook. This is a bounded component selection, not a compatibility
   switch. Freeze separate adapter bytes/modes/provenance using suitable existing
   snapshot mechanisms, validating `adapter.py` rather than pretending it is a
   Skill. Record full resolved revision and content fingerprint for each component;
   corresponding Git sources must identify the same selected revision. Explicit
   non-Git source pairs retain both immutable contents and honest provenance.
2. Install exact selected adapter under `.agents/codex/`, with the complete selected
   Skill under its existing discovery path. Extend `verify_prepared` to verify the
   frozen/installed adapter and admit only those exact declared files beside the
   Skill. Unknown extras, links, changed modes and tampering still fail. Extend
   source-path denial to adapter sources as well as Skill/tooling/config sources.
3. Generate project-local `.codex/hooks.json` before fixture commit and fingerprints.
   It calls the pinned installed production adapter with the selected available
   interpreter. Hook declaration remains a protected fingerprinted fixture. No
   global Hook, post-preparation patch or fixture exclusion.
4. Fully ignore root `.agentic-execution/` in the fixture before commit. Establish
   Root registration by having the actual root run the production register command
   with its native IDs after its Task Directory is known. An explicit bounded
   preparation instruction navigates that command; no identity override, agent
   impersonation or lifecycle/state store is added.
5. Render/verify project trust and exact native declaration trust for each fresh
   home. D03 identifies the installed API and exact trust hashes; use the supported
   inspected native mechanism, never suppression of trust checks. Fingerprint
   applicable runtime setup and verify effective trusted declaration before model
   work. Retain minimal environment and existing isolation attestation/canaries.
6. Collect native Hook/compaction/context observations when they occur, while
   retaining existing immutable protocol capture, credentials cleanup, source and
   controller/other-arm denials. Ordinary evaluation never gains forced compaction
   or a semantic injection command. Experiment-only native operations remain in
   the dedicated experiment controller.

## Required Verification

Positive/negative selected component capture/install, byte/mode identity and
correspondence; complete declaration and fixture tamper checks; unexpected adapter
files; clean absence in baseline; fresh-home project/Hook trust; correct native IDs,
Root registration and cross-session/child absence; full ignore and no tracked
runtime storage; unchanged deny precedence, evidence and credentials cleanup.
Actual installed-client checks are required, distinct from config parsing. The
matched experiment may establish native compaction/delivery for this integration;
it must not be described as an ordinary external evaluation run.

## Primary Sources and Limits

[Snapshot](../../../../../../plugins/general/agentic-execution/evals/evalkit/snapshot.py),
[Preparation](../../../../../../plugins/general/agentic-execution/evals/evalkit/prepare.py),
[Client config](../../../../../../plugins/general/agentic-execution/evals/evalkit/adapters/codex_config.py),
[Collector](../../../../../../plugins/general/agentic-execution/evals/evalkit/live.py),
[App Server](../../../../../../plugins/general/agentic-execution/evals/evalkit/adapters/codex_appserver.py),
[Adapter](../../../../../../plugins/general/agentic-execution/codex/README.md),
[Light fixture](../../../../../../plugins/general/agentic-execution/evals/scenarios/light-tool-library/scenario.json).
All were read directly. The optional RTK semantic bulk-reader was unavailable;
direct primary-source reads were used without installation or external model call.

This establishes source-level causes and an implementation proposal, not fixed
preparation, trusted installed execution or resolved external evaluation. Native
trust surface is D03; executable proof remains under approved execution. RT002
preserves identity/isolation requirements. No Core or adapter correction is needed
by the identified layout alone.

## Outcome

D02 complete: all four source-level gaps and bounded owning changes are identified.
Native capability confirmation continues in D03; no live proof is inferred.
