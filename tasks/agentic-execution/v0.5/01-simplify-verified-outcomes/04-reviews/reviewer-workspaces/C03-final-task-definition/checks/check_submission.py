"""Read-only mechanical checks of the assigned C03 Definition submission."""

import json
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import unquote, urlsplit


REPO = Path.cwd()
TASK = Path("tasks/agentic-execution/v0.5/01-simplify-verified-outcomes")
SNAPSHOT = "87cf4a7d5d94129b5fdbede54663e2eb483d285a"
GOVERNING = "99bc92ff02bd5da78ea4dcb134dd99d0cef0df83"
INSTALLED = Path(".agents/skills/agentic-execution")
CANONICAL = Path("plugins/general/agentic-execution/skills/agentic-execution")
sys.path.insert(0, str(REPO / INSTALLED / "scripts"))
from common import documents, records
from common.markdown import Markdown


def git(*args):
    return subprocess.check_output(["git", *args], cwd=REPO)


def submitted(path):
    return git("show", f"{SNAPSHOT}:{path.as_posix()}")


def anchors(data):
    visible = "\n".join(line for _, line in Markdown(data).visible_lines)
    used, result = {}, set()
    for title in re.findall(r"^#{1,6} (.*)$", visible, re.M):
        slug = re.sub(r"[^\w\s-]", "", title.lower()).replace(" ", "-")
        count = used.get(slug, 0)
        used[slug] = count + 1
        result.add(slug + (f"-{count}" if count else ""))
    return result


result = {"snapshot": SNAPSHOT, "documents": {}, "histories": {}}
for kind in ("brief", "plan"):
    path = TASK / f"01-task/task-{kind}.md"
    data = submitted(path)
    assert (REPO / path).read_bytes() == data, f"Changed submitted input: {path}"
    doc, _, objectives, _, _ = documents.parse(data, kind)
    coverage = documents.coverage(REPO / TASK, kind, data)
    assert not coverage["missing_required_content"], coverage
    assert not coverage["missing_local_dependencies"], coverage
    assert coverage["counterpart"]["status"] == "read", coverage
    assert not coverage["counterpart"]["gaps"], coverage
    dependencies = documents.local_dependencies(doc, objectives)

    def visit(identity, parents):
        assert identity not in parents, f"Dependency cycle: {identity}"
        for dependency in dependencies[identity]:
            visit(dependency, parents | {identity})

    for identity in objectives:
        visit(identity, set())
    result["documents"][kind] = {
        "objectives": [heading.title for heading in objectives.values()],
        "dependencies": {key: sorted(value) for key, value in dependencies.items()},
        "coverage": coverage,
    }

for kind, filename, prefix, count in (
    ("human", "human-decisions.md", "HD", 18),
    ("agentic", "agentic-decisions.md", "AD", 11),
    ("ledger", "task-ledger.md", "LE", 63),
    ("risk", "risk-tripwires.md", "RT", 3),
):
    data = submitted(TASK / filename)
    _, items, _ = records.parse(data, kind)
    assert list(items) == [f"{prefix}{number:03d}" for number in range(1, count + 1)]
    if kind != "ledger":
        assert (REPO / TASK / filename).read_bytes() == data, filename
    result["histories"][filename] = {"count": len(items), "last": list(items)[-1]}

# Apply the repository integration-test link/anchor method to ordinary core inputs.
link_sources = (
    "01-task/task-brief.md",
    "01-task/task-plan.md",
    "02-context/D00-initial-discovery/plan.md",
    "02-context/index.md",
    "02-context/D16-conditional-adoption/README.md",
)
checked = 0
for relative in link_sources:
    source = TASK / relative
    data = submitted(source)
    assert (REPO / source).read_bytes() == data, source
    visible = "\n".join(line for _, line in Markdown(data).visible_lines)
    for destination in re.findall(r"\]\(([^)]+)\)", visible):
        link = urlsplit(destination.strip("<>"))
        if link.scheme or link.netloc:
            continue
        target = ((REPO / source).parent / unquote(link.path)).resolve() if link.path else REPO / source
        relative_target = target.relative_to(REPO)
        assert "private-evidence" not in relative_target.parts, "Restricted traversal"
        assert "reviewer-workspaces" not in relative_target.parts, "Unassigned workspace traversal"
        assert target.exists(), (source, destination)
        if link.fragment and target.suffix == ".md":
            assert unquote(link.fragment) in anchors(submitted(relative_target)), (source, destination)
        checked += 1
result["ordinary_local_links"] = {"sources": len(link_sources), "checked": checked}
result["skill_trees"] = {
    "governing_canonical": git("rev-parse", f"{GOVERNING}:{CANONICAL}").decode().strip(),
    "submitted_installed": git("rev-parse", f"{SNAPSHOT}:{INSTALLED}").decode().strip(),
    "submitted_candidate": git("rev-parse", f"{SNAPSHOT}:{CANONICAL}").decode().strip(),
}
assert result["skill_trees"]["governing_canonical"] == result["skill_trees"]["submitted_installed"]
result["limits"] = "Structure, exact identities and local navigation only; no authority, behavior or gate acceptance inferred."
print(json.dumps(result, indent=2))
