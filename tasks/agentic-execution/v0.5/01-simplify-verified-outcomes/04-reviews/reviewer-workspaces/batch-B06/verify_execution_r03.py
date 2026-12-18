"""Read-only B06 Execution r03 input and preserved-result applicability.

Run from the repository root with the existing interpreter and -B. The retained
utilities establish mechanical facts only; their earlier mains are not invoked.
No fixtures, regression runs, remote operations or Git mutations are performed.
"""

import json
from pathlib import Path
import sys

import verify_planning_r03 as basis


SNAPSHOT = "7734ebab748736ebd7ccf15b6f4578463f8bfc49"
PLANNING = "b05243bb687c67f1dd0d62324ff2758b14d24fe0"
basis.SNAPSHOT = SNAPSHOT


def main():
    assert basis.git("rev-parse", "HEAD").decode().strip() == SNAPSHOT
    candidate = basis.paths(SNAPSHOT, basis.SOURCE)
    assert len(candidate) == 115
    for prefix, expected in ((basis.SOURCE, candidate), (basis.INSTALLED, basis.paths(basis.GOVERNING, basis.INSTALLED))):
        live = {path.relative_to(basis.ROOT) for path in (basis.ROOT / prefix).rglob("*")
                if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".pyc"}
        assert live == expected, "Live input inventory differs"
    governing = basis.paths(basis.GOVERNING, basis.INSTALLED)
    assert len(governing) == 99 and governing == basis.paths(SNAPSHOT, basis.INSTALLED)
    for path in governing:
        basis.unchanged(path, basis.GOVERNING, SNAPSHOT)
    for revision in (SNAPSHOT, PLANNING, basis.B08_REVIEWED, basis.B08_PRESERVED):
        assert basis.git("rev-parse", f"{revision}:{basis.SOURCE}").decode().strip() == basis.CANDIDATE
    source_manifest = basis.manifest(basis.EVIDENCE / "source-inputs.sha256", candidate,
                                    "fb58bf7ded09836a37cecc3f43ba781cf5e17ea0b8c7ba2f48ed48ce469da523")
    repository_manifest = basis.manifest(basis.EVIDENCE / "repository-inputs.sha256", basis.previous.REPOSITORY_INPUTS,
                                        "97ade80af92a726f92fcdcee780db4b473984160017963600c6983ed871220bd")
    for path in basis.previous.REPOSITORY_INPUTS:
        basis.unchanged(path, basis.PRIOR_B06, basis.previous.B07_PRESERVED, PLANNING, SNAPSHOT)
    changed = {Path(name.decode()) for name in basis.git(
        "diff", "--no-ext-diff", "--name-only", "-z", basis.PRIOR_B06, SNAPSHOT, "--", basis.SOURCE
    ).split(b"\0") if name}
    assert changed == {basis.SOURCE / "scripts/common/documents.py", basis.SOURCE / "tests/test_document_cli.py",
                       basis.SOURCE / "tests/test_preflight.py"}

    histories = {}
    for kind, filename, count in (("human", "human-decisions.md", 29), ("agentic", "agentic-decisions.md", 20),
                                  ("ledger", "task-ledger.md", 152), ("risk", "risk-tripwires.md", 3)):
        submitted_doc, submitted, _ = basis.records.parse(basis.blob(SNAPSHOT, basis.TASK / filename), kind)
        live_doc, live, _ = basis.records.parse((basis.ROOT / basis.TASK / filename).read_bytes(), kind)
        prior_doc, prior, _ = basis.records.parse(basis.blob(PLANNING, basis.TASK / filename), kind)
        assert len(submitted) == count
        for identity, item in submitted.items():
            assert submitted_doc.record(item.heading) == live_doc.record(live[identity].heading), identity
        for identity, item in prior.items():
            assert prior_doc.record(item.heading) == submitted_doc.record(submitted[identity].heading), identity
        later = sorted(set(live) - set(submitted))
        assert later == (["LE153"] if kind == "ledger" else [])
        if kind == "ledger":
            start = submitted_doc.section("Events", 2).start
            live_start = live_doc.section("Events", 2).start
            assert live_doc.data[live_start:].startswith(submitted_doc.data[start:])
        histories[kind] = {"submitted": count, "planning_prefix_exact": True, "live_prefix_exact": True, "later": later}

    frozen = basis.paths(SNAPSHOT, basis.TASK) - {basis.TASK / "task-ledger.md", basis.WORKSPACE / "review-ledger.md"}
    for path in frozen:
        assert "private-evidence" not in path.relative_to(basis.TASK).parts
        basis.unchanged(path, SNAPSHOT)
    paired = {}
    for kind in ("brief", "plan"):
        data = basis.unchanged(basis.TASK / f"01-task/task-{kind}.md", PLANNING, SNAPSHOT)
        coverage = basis.documents.coverage(basis.ROOT / basis.TASK, kind, data)
        assert not coverage["missing_required_content"] and not coverage["missing_local_dependencies"]
        assert coverage["counterpart"]["status"] == "read" and not coverage["counterpart"]["gaps"]
        current = basis.documents.parse(data, kind)
        accepted = basis.documents.parse(basis.blob(basis.C05, basis.TASK / f"01-task/task-{kind}.md"), kind)
        assert list(current[2]) == ["O01", "O02", "O03", "O04"]
        for index in (2, 3):
            for identity, heading in accepted[index].items():
                assert accepted[0].record(heading) == current[0].record(current[index][identity])
        paired[kind] = {"objectives": list(current[2]), "tools": list(current[3]), "complete_pair": True}
    execution = basis.Markdown(basis.blob(SNAPSHOT, basis.TASK / "03-execution/execution-plan.md"))
    region = execution.section("Current Batch", 2)
    headings = [heading for heading in execution.headings if region.body_start <= heading.start < region.stop]
    assert [heading.title for heading in headings] == [
        "B06 | Consolidated Complete-Skill Audit and Candidate Preservation",
        "E18 | Establish Complete Audited Candidate Readiness",
    ]
    fields, _ = basis.metadata(execution.content(headings[1]))
    assert all(fields.get(name) for name in ("Status", "Inputs", "Action", "Correction", "Completion", "Evidence", "Mapping"))
    assert fields["Status"].startswith("Resumed in LE151 after renewed Planning r03")
    assert "95327e9159ae138e1fb5a9d3fc5a4328c4bdcaa3" in fields["Action"]
    assert "complete independent audit scope" in fields["Correction"]

    retained = {}
    for batch, checkpoint in basis.CHECKPOINTS.items():
        basis.git("merge-base", "--is-ancestor", checkpoint, SNAPSHOT)
        primary = basis.paths(checkpoint, basis.TASK / f"05-results/evidence/{batch}")
        primary.add(basis.TASK / f"04-reviews/02-execution/batches/{batch}-execution-r01.md")
        for path in primary:
            basis.unchanged(path, checkpoint, SNAPSHOT)
        retained[batch] = {"checkpoint": checkpoint, "primary_files_exact": len(primary)}
    originals = {}
    for name, identity in {
        "B06-planning-r01.md": "abfc289f83da4d41e64c0a1230df2287c4b1c73fd65824c4aa8099dc2e270530",
        "B06-execution-r01.md": "4360fb6ece3823ec7da3c06d05b30ae8bd58cebb2de8fdaf92aefbb2d8b25004",
        "B06-planning-r02.md": "d1dfc07dc32ad3fc8e266a57182993193edf415752201399f2ac7d63038f4972",
        "B06-execution-r02.md": "41eb150ae4daa492831e8c36f545186352f25d153baf960925686353cf474a64",
        "B06-planning-r03.md": "bcc1f644bd67b2f641009535168a4a7ee2b5da8efa2c72aedd23c3edfe1a0e3d",
        "B07-execution-r01.md": "0a0904a7ba7bacbec39d3b653a69cbf5b7728c10cd4e381ac2e47f6a98fcca6f",
        "B08-execution-r01.md": "ed0fcd251e3c60c9faaafd96ba8f1d30c96cd21fbfd226977b78bb6449e3a476",
    }.items():
        assert basis.digest(basis.unchanged(basis.TASK / "04-reviews/02-execution/batches" / name, SNAPSHOT)) == identity
        originals[name] = identity
    for name in ("verify_execution_r01.py", "verify_planning_r01.py", "verification-r01.json",
                 "execution-verification-r01.json", "affected-regression-execution-r01.txt", "review-ledger.md"):
        basis.unchanged(basis.B08_WORKSPACE / name, basis.B08_PRESERVED, SNAPSHOT)

    operational = {path.relative_to(basis.SOURCE) for path in candidate if path.suffix == ".md"
                   and not path.is_relative_to(basis.SOURCE / "references/examples")}
    baseline = {path.relative_to(basis.SOURCE) for path in basis.paths(basis.GOVERNING, basis.SOURCE)
                if path.suffix == ".md" and not path.is_relative_to(basis.SOURCE / "references/examples")}
    assert operational == baseline and len(operational) == 38
    sizes = (sum(len(basis.blob(basis.GOVERNING, basis.SOURCE / path)) for path in baseline),
             sum(len(basis.blob(SNAPSHOT, basis.SOURCE / path)) for path in operational),
             len(basis.blob(SNAPSHOT, basis.SOURCE / "SKILL.md")))
    assert sizes == (274269, 273031, 8976)
    for path in operational:
        assert basis.blob(basis.previous.B07_PRESERVED, basis.SOURCE / path) == basis.blob(SNAPSHOT, basis.SOURCE / path)
    for name in ("package.json", "package-lock.json", "pyproject.toml", ".prettierignore"):
        basis.unchanged(Path(name), basis.PRIOR_B06, SNAPSHOT)
    companion = basis.TASK / "private-evidence/reviewer-workspaces/batch-B06"
    assert (basis.ROOT / companion).is_dir() and not (basis.ROOT / companion).is_symlink()
    basis.git("check-ignore", "-q", "--no-index", companion / "fictional-execution-r03.tmp")
    assert not basis.git("ls-files", "--", basis.TASK / "private-evidence")
    assert not basis.git("diff", "--cached", "--name-only", "--", basis.TASK / "private-evidence")
    modules = sorted(path.stem for path in candidate if path.parent == basis.SOURCE / "tests"
                     and path.name.startswith("test_") and path.suffix == ".py")
    full = basis.regression(basis.EVIDENCE / "regression.txt", modules, 229, "52.934",
                            "b9dcee8af0ece369bf2fab9536718dd9a9220cd11435d70d87a8e8917302afb0")
    affected = basis.regression(basis.B08_WORKSPACE / "affected-regression-execution-r01.txt",
                                ("test_document_cli", "test_document_groups", "test_preflight", "test_record_surface",
                                 "test_skill_integration", "test_storage"), 111, "77.115",
                                "30e15f442cdc9d5a09bbf5964f9f37b801af8eed7904a9f8ee9f1280a4400c4e")
    print(json.dumps({
        "round": "B06-execution-r03", "snapshot": SNAPSHOT, "candidate_tree": basis.CANDIDATE,
        "governing_files_exact": 99, "frozen_task_files_exact": len(frozen),
        "source_manifest": source_manifest, "repository_manifest": repository_manifest,
        "changed_candidate_paths": sorted(path.relative_to(basis.SOURCE).as_posix() for path in changed),
        "histories": histories, "paired_definition": paired,
        "current": {"batch": "B06", "steps": ["E18"], "status": fields["Status"]},
        "retained_primary_evidence": retained, "original_sha256": originals,
        "full_executor_regression": full, "independent_affected_regression": affected,
        "independent_boundaries": basis.boundary_evidence(),
        "source_criteria": {"paths": 38, "baseline_bytes": sizes[0], "candidate_bytes": sizes[1], "entrypoint_bytes": sizes[2]},
        "python": sys.version.split()[0],
        "limits": "Read-only mechanical input/result applicability only; no new regression, semantic audit verdict, remote certificate, efficacy, adoption or future gate acceptance.",
    }, indent=2, sort_keys=True))


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    main()
