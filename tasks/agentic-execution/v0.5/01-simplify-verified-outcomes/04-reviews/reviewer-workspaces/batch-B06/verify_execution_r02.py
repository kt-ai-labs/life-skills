"""Read-only exact-input and preserved-result applicability for B06 Execution r02.

Run from the repository root with the existing interpreter and -B. Reuse the
retained mechanical methods, not the earlier Planning main or its verdict.
No regression, fixtures, remote operations or Git mutations are performed.
"""

import json
from pathlib import Path
import sys

import verify_planning_r02 as basis


SNAPSHOT = "408a6fe1a1f5049f1ecad319cd96bd29fb46792d"
PLANNING = "2f8105df750d85699488523f9a77ac0ae28e77c0"
basis.SNAPSHOT = SNAPSHOT


def main():
    candidate = basis.paths(SNAPSHOT, basis.SOURCE)
    assert len(candidate) == 115
    actual = {
        p.relative_to(basis.ROOT)
        for p in (basis.ROOT / basis.SOURCE).rglob("*")
        if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc"
    }
    assert actual == candidate, "Live canonical inventory differs"
    for revision in (SNAPSHOT, PLANNING, basis.B07_REVIEWED, basis.B07_PRESERVED):
        assert basis.git("rev-parse", f"{revision}:{basis.SOURCE}").decode().strip() == basis.CANDIDATE_TREE
    changed = {
        Path(p.decode()) for p in basis.git(
            "diff", "--name-only", "-z", basis.PRIOR_B06, SNAPSHOT, "--", basis.SOURCE
        ).split(b"\0") if p
    }
    assert changed == basis.CHANGED

    governing = basis.paths(basis.GOVERNING, basis.INSTALLED)
    assert len(governing) == 99 and governing == basis.paths(SNAPSHOT, basis.INSTALLED)
    for path in governing:
        basis.unchanged(path, basis.GOVERNING, SNAPSHOT)
    evidence = basis.TASK / "05-results/evidence/B07"
    canonical = basis.manifest(
        evidence / "source-inputs.sha256", candidate,
        "4cb4ca23ff03074233da73fa214cf974daa61a19d7a35c2f41b4e55a5402b272",
    )
    repository = basis.manifest(
        evidence / "repository-inputs.sha256", basis.REPOSITORY_INPUTS,
        "97ade80af92a726f92fcdcee780db4b473984160017963600c6983ed871220bd",
    )
    for path in basis.REPOSITORY_INPUTS:
        basis.unchanged(path, basis.PRIOR_B06, PLANNING, SNAPSHOT)
    for name in ("01-task/task-brief.md", "01-task/task-plan.md", "risk-tripwires.md", "agentic-decisions.md"):
        basis.unchanged(basis.TASK / name, PLANNING, SNAPSHOT)
    for name in ("01-task/request.md", "human-decisions.md", "03-execution/execution-plan.md", "05-results/evidence/B06/README.md"):
        basis.unchanged(basis.TASK / name, SNAPSHOT)

    histories = {}
    for kind, filename, count in (
        ("human", "human-decisions.md", 29), ("agentic", "agentic-decisions.md", 19),
        ("ledger", "task-ledger.md", 139), ("risk", "risk-tripwires.md", 3),
    ):
        submitted_doc, submitted, _ = basis.records.parse(basis.blob(SNAPSHOT, basis.TASK / filename), kind)
        live_doc, live, _ = basis.records.parse((basis.ROOT / basis.TASK / filename).read_bytes(), kind)
        prior_doc, prior, _ = basis.records.parse(basis.blob(PLANNING, basis.TASK / filename), kind)
        assert len(submitted) == count
        for identity, item in submitted.items():
            assert submitted_doc.record(item.heading) == live_doc.record(live[identity].heading), identity
        for identity, item in prior.items():
            assert prior_doc.record(item.heading) == submitted_doc.record(submitted[identity].heading), identity
        extra = sorted(set(live) - set(submitted))
        assert extra == (["LE140"] if kind == "ledger" else [])
        if kind == "ledger":
            start = submitted_doc.section("Events", 2).start
            live_start = live_doc.section("Events", 2).start
            assert live_doc.data[live_start:].startswith(submitted_doc.data[start:])
        histories[kind] = {"submitted": count, "live": len(live), "planning_prefix_unchanged": True, "later": extra}

    paired = {}
    for kind in ("brief", "plan"):
        data = basis.blob(SNAPSHOT, basis.TASK / f"01-task/task-{kind}.md")
        coverage = basis.documents.coverage(basis.ROOT / basis.TASK, kind, data)
        assert not coverage["missing_required_content"] and not coverage["missing_local_dependencies"]
        assert coverage["counterpart"]["status"] == "read" and not coverage["counterpart"]["gaps"]
        doc, _, objectives, tools, _ = basis.documents.parse(data, kind)
        assert list(objectives) == ["O01", "O02", "O03", "O04"]
        paired[kind] = {"objectives": list(objectives), "tools": list(tools)}
    doc = basis.Markdown(basis.blob(SNAPSHOT, basis.TASK / "03-execution/execution-plan.md"))
    current = doc.section("Current Batch", 2)
    headings = [h for h in doc.headings if current.body_start <= h.start < current.stop]
    assert [h.title for h in headings if h.level == 3] == ["B06 | Consolidated Complete-Skill Audit and Candidate Preservation"]
    steps = [h for h in headings if h.level == 4]
    assert [h.title for h in steps] == ["E18 | Establish Complete Audited Candidate Readiness"]
    fields, _ = basis.metadata(doc.content(steps[0]))
    assert {"Status", "Inputs", "Action", "Correction", "Completion", "Evidence", "Mapping"} <= fields.keys()
    assert fields["Status"].startswith("Resumed under HD029")
    assert "remain unfinished" in fields["Status"]

    retained = {}
    for batch, revision in {**basis.HISTORY, "B07": basis.B07_PRESERVED}.items():
        basis.git("merge-base", "--is-ancestor", revision, SNAPSHOT)
        primary = basis.paths(revision, basis.TASK / f"05-results/evidence/{batch}")
        primary.add(basis.TASK / f"04-reviews/02-execution/batches/{batch}-execution-r01.md")
        for path in primary:
            basis.unchanged(path, revision, SNAPSHOT)
        retained[batch] = {"preservation": revision, "primary_files_unchanged": len(primary)}
    originals = {}
    for name, identity in {
        "B06-planning-r01.md": "abfc289f83da4d41e64c0a1230df2287c4b1c73fd65824c4aa8099dc2e270530",
        "B06-execution-r01.md": "4360fb6ece3823ec7da3c06d05b30ae8bd58cebb2de8fdaf92aefbb2d8b25004",
        "B06-planning-r02.md": "d1dfc07dc32ad3fc8e266a57182993193edf415752201399f2ac7d63038f4972",
        "B07-execution-r01.md": "0a0904a7ba7bacbec39d3b653a69cbf5b7728c10cd4e381ac2e47f6a98fcca6f",
    }.items():
        data = basis.unchanged(basis.TASK / "04-reviews/02-execution/batches" / name, SNAPSHOT)
        assert basis.digest(data) == identity, name
        originals[name] = identity

    operational = {p.relative_to(basis.SOURCE) for p in candidate if p.suffix == ".md" and not p.is_relative_to(basis.SOURCE / "references/examples")}
    baseline = {p.relative_to(basis.SOURCE) for p in basis.paths(basis.GOVERNING, basis.SOURCE) if p.suffix == ".md" and not p.is_relative_to(basis.SOURCE / "references/examples")}
    assert operational == baseline and len(operational) == 38
    sizes = (
        sum(len(basis.blob(basis.GOVERNING, basis.SOURCE / p)) for p in baseline),
        sum(len(basis.blob(SNAPSHOT, basis.SOURCE / p)) for p in operational),
        len(basis.blob(SNAPSHOT, basis.SOURCE / "SKILL.md")),
    )
    assert sizes == (274269, 273031, 8976)
    companion = basis.TASK / "private-evidence/reviewer-workspaces/batch-B06"
    assert (basis.ROOT / companion).is_dir() and not (basis.ROOT / companion).is_symlink()
    basis.git("check-ignore", "-q", "--no-index", companion / "fictional-execution-r02.tmp")
    assert not basis.git("ls-files", "--", companion)
    assert not basis.git("diff", "--cached", "--name-only", "--", companion)
    modules = sorted(p.stem for p in candidate if p.parent == basis.SOURCE / "tests" and p.name.startswith("test_") and p.suffix == ".py")
    full = basis.log(evidence / "regression.txt", 226, "42.606", modules,
                     "e0c44b9ea2955e4b7bbe05f5186077afd83289074b7d65afa7d337756485d18b")
    affected = basis.log(basis.TASK / "04-reviews/reviewer-workspaces/batch-B07/affected-regression-r01.txt", 37, "13.362",
                         ["test_task_records", "test_preflight", "test_skill_integration"],
                         "dc19e949286c2a6dfd43c909bcf12e1e63a45ec7665fa425d33dc82f05b33d17")
    print(json.dumps({
        "round": "B06-execution-r02", "snapshot": SNAPSHOT, "candidate_tree": basis.CANDIDATE_TREE,
        "canonical_manifest": canonical, "repository_manifest": repository,
        "changed_canonical_inputs": sorted(p.relative_to(basis.SOURCE).as_posix() for p in changed),
        "governing_files_unchanged": 99, "histories": histories, "definition_structure": paired,
        "current": {"batch": "B06", "steps": ["E18"], "status": fields["Status"]},
        "retained_primary_evidence": retained, "original_sha256": originals,
        "full_executor_regression": full, "independent_affected_regression": affected,
        "independent_boundaries": basis.boundaries(),
        "source_bytes": {"paths": 38, "baseline": sizes[0], "candidate": sizes[1], "entrypoint": sizes[2]},
        "python": sys.version.split()[0],
        "limits": "Mechanical exact-input/result applicability only; no new regression, fixtures, semantic audit verdict, behavior/efficiency proof, remote certification or gate acceptance.",
    }, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
