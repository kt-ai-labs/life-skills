"""Bounded Markdown/Prettier feasibility only; no candidate implementation."""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[6]
sys.path.insert(0, str(ROOT / ".agents/skills/agentic-execution/scripts"))
from common import documents
from common.markdown import Markdown
from common.storage import RecordError


def fixture(kind, grouped):
    allocation = (
        "- **Objective ID High-Water Mark:** 3\n"
        if kind == "brief"
        else "- **Tool ID High-Water Mark:** 1\n- **Task Brief:** [Brief](task-brief.md)\n"
    )
    header = (
        f"# Task {kind.title()}\n\n- **Task:** fictional-format\n"
        "- **Title:** Fictional Format\n- **Status:** Draft\n"
        "- **Created:** 2026-01-01 00:00:00Z\n"
        "- **Last Updated:** 2026-01-01 00:00:00Z\n" + allocation
    )
    framing = (
        "## Problem\n\nFictional problem.\n\n## Intended Outcome\n\nFictional result.\n"
        if kind == "brief"
        else "## Reviewer Profiles\n\nFictional configuration, not confirmation.\n\n"
        "## Checkpointing\n\nGit\n\n## Overall strategy\n\nFictional strategy.\n"
    )
    level = 4 if grouped else 3
    content = "\n## Objectives\n\n"
    for number, title in ((1, "Source Analysis"), (2, "Data Model"), (3, "Transformation")):
        if grouped and number in (1, 3):
            content += "### " + ("G01 | Research and Design" if number == 1 else "G02 | Implementation") + "\n\n"
        content += "#" * level + f" O{number:02d} | {title}\n\n"
        for name in documents.REQUIRED[kind]:
            content += "#" * (level + 1) + f" {name}\n\n"
            if name == "Dependencies":
                content += "- None.\n\n" if number == 1 else f"- O{number - 1:02d} - Fictional required result with enough supporting text to exercise the installed formatter's actual wrapping while retaining one dependency identity.\n\n"
            else:
                content += f"Fictional {name.lower()} for O{number:02d}.\n\n"
        if kind == "plan" and number == 2:
            content += "#" * (level + 1) + " Tools & Skills\n\n"
            content += "#" * (level + 2) + " TS001 | Fictional Tool\n\n"
            content += "Fictional purpose, not tool availability or permission.\n\n"
        if number == 1:
            content += "```markdown\n### G99 | Fenced Example\n#### O99 | Not a Record\n```\n\n"
    return (header + "\n" + framing + content +
            "## References\n\n### Authoritative\n\nFictional input.\n\n"
            "### Context\n\nSynthetic format only.\n").encode()


def inspect(data):
    """Inspect this fixed fixture with actual generic spans, not a new parser."""
    doc = Markdown(data)
    parent = doc.section("Objectives", 2)
    groups = documents.children(doc, parent)
    assert [h.title for h in groups] == ["G01 | Research and Design", "G02 | Implementation"]
    mapping, all_objectives = {}, {}
    for group in groups:
        objectives = documents.children(doc, group)
        mapping[group.title] = tuple(h.title for h in objectives)
        for objective in objectives:
            identity = objective.title.split(" | ", 1)[0]
            assert objective.level == 4 and identity not in all_objectives
            assert all(h.level == 5 for h in documents.children(doc, objective))
            all_objectives[identity] = objective
    assert list(all_objectives) == ["O01", "O02", "O03"]
    assert documents.local_dependencies(doc, all_objectives) == {
        "O01": set(), "O02": {"O01"}, "O03": {"O02"},
    }
    tools = [h for h in doc.headings if h.title.startswith("TS001 |")]
    assert not tools or tools[0].level == 6
    return mapping, tuple(h.title for h in doc.headings), tuple(
        " ".join(doc.record(h).split()) for h in all_objectives.values()
    )


def formatted(data, newline):
    return subprocess.run(
        [str(ROOT / "node_modules/.bin/prettier"), "--parser", "markdown",
         "--prose-wrap", "always", "--end-of-line", newline],
        input=data, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True,
    ).stdout


version = subprocess.run(
    [str(ROOT / "node_modules/.bin/prettier"), "--version"],
    stdout=subprocess.PIPE, check=True, text=True,
).stdout.strip()
for kind in ("brief", "plan"):
    flat = fixture(kind, False)
    documents.parse(flat, kind)
    grouped = fixture(kind, True)
    before = inspect(grouped)
    for newline in ("lf", "crlf"):
        source = grouped if newline == "lf" else grouped.replace(b"\n", b"\r\n")
        result = formatted(source, newline)
        assert inspect(source) == before == inspect(result)
        doc = Markdown(source)
        span = doc.section("O02 | Data Model", 4)
        renamed = source[span.start:span.end].replace(b"Data Model", b"Revised Model", 1)
        changed = source[:span.start] + renamed + source[span.end:]
        assert changed[:span.start] == source[:span.start]
        assert changed[span.start + len(renamed):] == source[span.end:]
        assert Markdown(changed).section("O02 | Revised Model", 4)
    try:
        documents.parse(grouped, kind)
    except RecordError:
        pass
    else:
        raise AssertionError("Pinned flat-only parser unexpectedly accepts Groups")

assert inspect(fixture("brief", True))[0] == inspect(fixture("plan", True))[0]
print(f"PASS: actual Prettier {version}; LF/CRLF grouped Brief/Plan heading and content preservation")
print("PASS: exact Group membership and Objective names; cross-Group dependency lookup; level-six tool")
print("PASS: fenced lookalikes excluded; generic addressed spans preserve unrelated bytes")
print("PASS: ungrouped fixtures accepted; pinned document parser rejects Groups as expected")
print("LIMIT: no candidate CRUD, allocation, cycle/coverage/preflight or behavioral verification")
