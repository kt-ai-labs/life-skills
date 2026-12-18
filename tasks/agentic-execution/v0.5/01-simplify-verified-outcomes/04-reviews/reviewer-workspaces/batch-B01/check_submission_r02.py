"""Read-only B01 Planning r02 identity, reuse and structural checks."""

import ast
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[7]
TASK = ROOT / "tasks/agentic-execution/v0.5/01-simplify-verified-outcomes"
SKILL = "plugins/general/agentic-execution/skills/agentic-execution"
INSTALLED = ".agents/skills/agentic-execution"
SUBMITTED = "3bebd9780ce4c30059aff06118ae56ac5775978f"
DEFINITION = "87cf4a7d5d94129b5fdbede54663e2eb483d285a"
PERFORMED = "ffab3813ff5c0901a2cde0aa08c1f81409608e3c"
BASE = "772d94f2676c8cc7013e22f48afe083b47a154d8"
GOVERNING = "99bc92ff02bd5da78ea4dcb134dd99d0cef0df83"
sys.path.insert(0, str(ROOT / INSTALLED / "scripts"))
from common import documents, records
from common.markdown import Markdown


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def blob(revision, path):
    return git("show", f"{revision}:{path.relative_to(ROOT)}")


def tree(revision, directory):
    return git("rev-parse", f"{revision}:{directory}").decode().strip()


def entries(revision, directory):
    result = {}
    for line in git("ls-tree", "-rz", revision, "--", directory).split(b"\0"):
        if line:
            metadata, path = line.split(b"\t", 1)
            result[path.decode()] = metadata.split()[2].decode()
    return result


def sections(data):
    doc = Markdown(data)
    return {h.title: data[h.start:h.end] for h in doc.headings if h.level == 2}


def anchors(data):
    used, result = {}, set()
    for heading in Markdown(data).headings:
        slug = re.sub(r"[^\w\s-]", "", heading.title.lower()).replace(" ", "-")
        count = used.get(slug, 0)
        used[slug] = count + 1
        result.add(slug + (f"-{count}" if count else ""))
    return result


def main():
    result = {}
    assert git("rev-parse", "HEAD").decode().strip() == SUBMITTED
    collections = {}
    for kind, name, count in (("human", "human-decisions.md", 20),
                              ("agentic", "agentic-decisions.md", 12),
                              ("ledger", "task-ledger.md", 66),
                              ("risk", "risk-tripwires.md", 3)):
        path = TASK / name
        submitted = blob(SUBMITTED, path)
        old_doc, old, _ = records.parse(submitted, kind)
        live_doc, live, _ = records.parse(path.read_bytes(), kind)
        assert len(old) == count
        for identity, record in old.items():
            current = live[identity]
            assert old_doc.record(record.heading) == live_doc.record(current.heading)
        collections[kind] = {"submitted": len(old), "live": len(live),
                             "later": sorted(live.keys() - old.keys())}
    result["histories"] = collections
    risk = TASK / "risk-tripwires.md"
    assert blob(BASE, risk) == blob(DEFINITION, risk) == blob(SUBMITTED, risk) == risk.read_bytes()

    coverage, dependencies = {}, {}
    for kind in ("brief", "plan"):
        path = TASK / f"01-task/task-{kind}.md"
        data = path.read_bytes()
        assert data == blob(SUBMITTED, path)
        old, current = sections(blob(DEFINITION, path)), sections(data)
        assert set(current) - set(old) == {"Effective C03 Acceptance"}
        assert all(current[name] == value for name, value in old.items())
        parsed, _, objectives, _, _ = documents.parse(data, kind)
        assessed = documents.coverage(TASK, kind, data)
        assert not assessed["missing_required_content"]
        assert not assessed["missing_local_dependencies"]
        assert not assessed["counterpart"]["gaps"]
        coverage[kind] = assessed
        dependencies[kind] = {key: sorted(value) for key, value in
                              documents.local_dependencies(parsed, objectives).items()}
    assert dependencies["brief"] == dependencies["plan"] == {
        "O01": [], "O02": ["O01"], "O03": ["O01", "O02"],
        "O04": ["O01", "O02", "O03"]}
    result["coverage"] = coverage
    result["dependencies"] = dependencies

    sources = entries(SUBMITTED, SKILL)
    assert sources == entries(PERFORMED, SKILL) == entries(DEFINITION, SKILL)
    installed = entries(SUBMITTED, INSTALLED)
    for prefix, mapping in ((SKILL, sources), (INSTALLED, installed)):
        for path, object_id in mapping.items():
            data = (ROOT / path).read_bytes()
            assert hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest() == object_id
    assert tree(GOVERNING, SKILL) == tree(SUBMITTED, INSTALLED)
    result["trees"] = {"governing_installed": tree(SUBMITTED, INSTALLED),
                       "performed_definition_submitted_candidate": tree(SUBMITTED, SKILL)}
    evidence = TASK / "05-results/evidence/B01"
    for name in ("README.md", "source-inputs.sha256"):
        path = evidence / name
        assert path.read_bytes() == blob(PERFORMED, path) == blob(DEFINITION, path) == blob(SUBMITTED, path)
    hashes = {}
    for line in (evidence / "source-inputs.sha256").read_text().splitlines():
        digest, path = line.split("  ", 1)
        assert path in sources
        assert hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == digest
        hashes[path] = digest
    changed = set(git("diff", "--name-only", BASE, SUBMITTED, "--", SKILL).decode().splitlines())
    assert set(hashes) == changed and len(hashes) == 12
    result["source_hashes_matched"] = len(hashes)
    counts = {}
    for path in sources:
        if path.startswith(SKILL + "/tests/") and path.endswith(".py"):
            parsed = ast.parse((ROOT / path).read_text())
            counts[path] = sum(isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
                               and node.name.startswith("test_") for node in ast.walk(parsed))
    assert sum(counts.values()) == 164
    result["static_test_method_count_not_execution"] = sum(counts.values())

    measures = {}
    for label, revision in (("B05", GOVERNING), ("B01", SUBMITTED)):
        markdown = {path: git("cat-file", "-s", object_id) for path, object_id in
                    entries(revision, SKILL).items() if path.endswith(".md")}
        operational = {path: size for path, size in markdown.items()
                       if not path.startswith(SKILL + "/references/examples/")}
        measures[label] = {"entrypoint_bytes": int(markdown[SKILL + "/SKILL.md"]),
                           "operational_files": len(operational),
                           "operational_bytes": sum(map(int, operational.values())),
                           "markdown_files": len(markdown),
                           "markdown_bytes": sum(map(int, markdown.values()))}
    result["source_measures"] = measures

    primary = [TASK / "01-task/request.md", TASK / "03-execution/execution-plan.md",
               TASK / "04-reviews/02-execution/batches/B01-planning-r01.md",
               TASK / "04-reviews/01-discovery/batch/C03-readiness-r01.md",
               TASK / "04-reviews/01-discovery/final-task-definition/C03-final-task-definition-r01.md"]
    primary += [TASK / f"02-context/{directory}/README.md" for directory in
                ("D13-revised-architecture", "D14-structural-objective-grouping",
                 "D15-work-necessity", "D16-conditional-adoption")]
    assert all(path.read_bytes() == blob(SUBMITTED, path) for path in primary)
    old_original = primary[2].read_bytes()
    assert hashlib.sha256(old_original).hexdigest() == "f70f5a10ff3f7d5283aa55093f5a74801896d3f665b162cfb15444e08949b639"
    plan_path = TASK / "03-execution/execution-plan.md"
    plan = Markdown(plan_path.read_bytes())
    assert sum(h.level == 2 and h.title == "Current Batch" for h in plan.headings) == 1
    steps = [h for h in plan.headings if h.level == 4 and re.match(r"E\d+ \|", h.title)]
    assert len(steps) == 3
    for step in steps:
        fields, _ = records.metadata(plan.content(step))
        assert {"Status", "Inputs", "Action", "Completion", "Evidence", "Mapping"} <= fields.keys()
        assert fields["Status"].startswith("Performed;")
    references = 0
    for path in [TASK / "01-task/task-brief.md", TASK / "01-task/task-plan.md", plan_path]:
        visible = "\n".join(line for _, line in Markdown(path.read_bytes()).visible_lines)
        for destination in re.findall(r"\]\(([^)]+)\)", visible):
            link = urlsplit(destination)
            if link.scheme or destination.startswith("<"):
                continue
            target = (path.parent / unquote(link.path)).resolve() if link.path else path
            if "private-evidence" in target.parts:
                continue
            assert target.is_relative_to(ROOT) and target.exists(), destination
            if link.fragment and target.suffix == ".md":
                assert unquote(link.fragment) in anchors(target.read_bytes()), destination
            references += 1
    result["ordinary_definition_plan_links_matched"] = references
    result["current_performed_steps"] = [h.title for h in steps]
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
