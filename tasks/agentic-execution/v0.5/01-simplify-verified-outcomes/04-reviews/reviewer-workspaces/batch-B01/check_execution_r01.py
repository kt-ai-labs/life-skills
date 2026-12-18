"""Read-only B01 Execution identity and focused static checks; no suite replay."""

import hashlib
import importlib.util
import json
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

import check_submission_r02 as prior

SUBMITTED = "5f50289a1072c894a9bd8da08effa759ae0f8bf6"
ROOT, TASK = prior.ROOT, prior.TASK


def visible(text):
    # Match the existing integration test's operational-document link method.
    fence, lines = None, []
    for line in text.splitlines():
        marker = re.match(r"^\s*(`{3,}|~{3,})", line)
        if marker:
            if fence is None:
                fence = marker[1][0]
            elif fence == marker[1][0]:
                fence = None
        elif fence is None:
            lines.append(line)
    return "\n".join(lines)


def anchors(text):
    used, result = {}, set()
    for title in re.findall(r"^#{1,6} (.*)$", visible(text), re.M):
        slug = re.sub(r"[^\w\s-]", "", title.lower()).replace(" ", "-")
        count = used.get(slug, 0)
        used[slug] = count + 1
        result.add(slug + (f"-{count}" if count else ""))
    return result


def main():
    result = {}
    assert prior.git("rev-parse", "HEAD").decode().strip() == SUBMITTED
    collections = {}
    for kind, name, count in (("human", "human-decisions.md", 20),
                              ("agentic", "agentic-decisions.md", 12),
                              ("ledger", "task-ledger.md", 68),
                              ("risk", "risk-tripwires.md", 3)):
        path = TASK / name
        submitted = prior.blob(SUBMITTED, path)
        old_doc, old, _ = prior.records.parse(submitted, kind)
        live_doc, live, _ = prior.records.parse(path.read_bytes(), kind)
        assert len(old) == count
        for identity, record in old.items():
            assert old_doc.record(record.heading) == live_doc.record(live[identity].heading)
        collections[kind] = {"submitted": len(old), "live": len(live),
                             "later": sorted(live.keys() - old.keys())}
    result["histories"] = collections

    sources = prior.entries(SUBMITTED, prior.SKILL)
    assert sources == prior.entries(prior.PERFORMED, prior.SKILL)
    assert sources == prior.entries(prior.DEFINITION, prior.SKILL)
    assert sources == prior.entries(prior.SUBMITTED, prior.SKILL)
    installed = prior.entries(SUBMITTED, prior.INSTALLED)
    assert prior.tree(prior.GOVERNING, prior.SKILL) == prior.tree(SUBMITTED, prior.INSTALLED)
    for mapping in (sources, installed):
        for path, object_id in mapping.items():
            data = (ROOT / path).read_bytes()
            assert hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest() == object_id
    result["trees"] = {"candidate": prior.tree(SUBMITTED, prior.SKILL),
                       "governing_installed": prior.tree(SUBMITTED, prior.INSTALLED)}
    evidence = TASK / "05-results/evidence/B01"
    for name in ("README.md", "source-inputs.sha256"):
        path = evidence / name
        assert path.read_bytes() == prior.blob(SUBMITTED, path)
        assert path.read_bytes() == prior.blob(prior.PERFORMED, path)
        assert path.read_bytes() == prior.blob(prior.SUBMITTED, path)
    hashes = {}
    for line in (evidence / "source-inputs.sha256").read_text().splitlines():
        digest, path = line.split("  ", 1)
        assert path in sources
        assert hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == digest
        hashes[path] = digest
    changed = set(prior.git("diff", "--name-only", prior.BASE, SUBMITTED,
                           "--", prior.SKILL).decode().splitlines())
    assert set(hashes) == changed and len(hashes) == 12
    result["changed_source_hashes_matched"] = len(hashes)

    for name in ("task-brief.md", "task-plan.md", "request.md"):
        path = TASK / "01-task" / name
        assert path.read_bytes() == prior.blob(SUBMITTED, path)
        assert path.read_bytes() == prior.blob(prior.SUBMITTED, path)
    for name, digest in (("B01-planning-r01.md", "f70f5a10ff3f7d5283aa55093f5a74801896d3f665b162cfb15444e08949b639"),
                         ("B01-planning-r02.md", "40976174370aa16d9d75ceb6078a34459d422835a1a787391932ba936e8c5914")):
        path = TASK / "04-reviews/02-execution/batches" / name
        assert path.read_bytes() == prior.blob(SUBMITTED, path)
        assert hashlib.sha256(path.read_bytes()).hexdigest() == digest
    for name in ("human-decisions.md", "agentic-decisions.md", "risk-tripwires.md"):
        path = TASK / name
        assert prior.blob(SUBMITTED, path) == prior.blob(prior.SUBMITTED, path)
    path = TASK / "03-execution/execution-plan.md"
    data = path.read_bytes()
    assert data == prior.blob(SUBMITTED, path)
    plan = prior.Markdown(data)
    assert sum(h.level == 2 and h.title == "Current Batch" for h in plan.headings) == 1
    steps = [h for h in plan.headings if h.level == 4 and re.match(r"E\d+ \|", h.title)]
    assert len(steps) == 3
    for revision in (prior.BASE, prior.SUBMITTED):
        old = prior.Markdown(prior.blob(revision, path))
        old_steps = {h.title: h for h in old.headings if h.level == 4 and re.match(r"E\d+ \|", h.title)}
        for step in steps:
            fields, _ = prior.records.metadata(plan.content(step))
            old_fields, _ = prior.records.metadata(old.content(old_steps[step.title]))
            assert fields["Status"].startswith("Performed;")
            for name in ("Inputs", "Action", "Completion", "Evidence", "Mapping"):
                assert fields[name] == old_fields[name]
    result["current_steps_unchanged_substance"] = [h.title for h in steps]

    measures = {}
    for label, revision in (("B05", prior.GOVERNING), ("B01", SUBMITTED)):
        markdown = {p: int(prior.git("cat-file", "-s", oid)) for p, oid in
                    prior.entries(revision, prior.SKILL).items() if p.endswith(".md")}
        operational = {p: size for p, size in markdown.items()
                       if not p.startswith(prior.SKILL + "/references/examples/")}
        measures[label] = {"entrypoint_bytes": markdown[prior.SKILL + "/SKILL.md"],
                           "operational_files": len(operational), "operational_bytes": sum(operational.values()),
                           "markdown_files": len(markdown), "markdown_bytes": sum(markdown.values())}
    assert measures["B01"]["entrypoint_bytes"] <= 9000
    assert measures["B01"]["operational_bytes"] <= measures["B05"]["operational_bytes"]
    result["source_measures"] = measures

    # Call only fixture-free assertions. TestCase setup would write outside this workspace.
    module_path = ROOT / prior.SKILL / "tests/test_skill_integration.py"
    spec = importlib.util.spec_from_file_location("b01_static_integration", module_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    methods = ("test_compact_entrypoint_retains_routes_to_governing_owners",
               "test_necessity_cues_reference_one_shared_test")
    for name in methods:
        getattr(module.SkillIntegrationTests(name), name)()
    result["direct_static_assertion_methods_passed_no_setup_or_suite"] = list(methods)

    references = 0
    paths = [ROOT / prior.SKILL / "SKILL.md"]
    paths += sorted((ROOT / prior.SKILL / "references").rglob("*.md"))
    paths += [TASK / "01-task/task-brief.md", TASK / "01-task/task-plan.md",
              TASK / "03-execution/execution-plan.md", evidence / "README.md"]
    for path in paths:
        for destination in re.findall(r"\]\(([^)]+)\)", visible(path.read_text())):
            link = urlsplit(destination)
            if link.scheme or destination.startswith("<"):
                continue
            target = (path.parent / unquote(link.path)).resolve() if link.path else path
            if "private-evidence" in target.parts:
                continue
            assert target.is_relative_to(ROOT) and target.exists(), (path, destination)
            if link.fragment and target.suffix == ".md":
                assert unquote(link.fragment) in anchors(target.read_text()), (path, destination)
            references += 1
    result["ordinary_canonical_and_submission_links_matched"] = references
    prior.git("diff", "--check", prior.BASE, SUBMITTED, "--", prior.SKILL, str(TASK.relative_to(ROOT)))
    result["scoped_submitted_diff_check"] = "passed"
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
