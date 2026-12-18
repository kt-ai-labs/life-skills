"""Read-only historical product-body correspondence for B06 Execution r02."""

import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import unquote, urlsplit


ROOT = Path(__file__).resolve().parents[7]
SOURCE = ROOT / "plugins/general/agentic-execution/skills/agentic-execution"
SNAPSHOT = "408a6fe1a1f5049f1ecad319cd96bd29fb46792d"
HISTORY = "957a0348200b36a5f161268faecd1434f989713a"
BACKLOG = Path("docs/agentic-execution/product-backlog.md")
sys.path.insert(0, str(SOURCE / "scripts"))

from common.markdown import Markdown


def git_blob(revision, path):
    return subprocess.run(
        ["git", "--no-optional-locks", "show", f"{revision}:{path.as_posix()}"],
        cwd=ROOT, capture_output=True, check=True,
    ).stdout


def sha(data):
    return hashlib.sha256(data).hexdigest()


def normalized(text, parent):
    data = (text.rstrip() + "\n").encode()
    doc = Markdown(data)
    replacements = []
    for offset, line in doc.visible_lines:
        for match in re.finditer(r"(?<!!)\[[^\]\n]+\]\(([^()\s]+)\)", line):
            link = urlsplit(match[1])
            if link.scheme or link.netloc:
                continue
            target = (parent / unquote(link.path)).resolve()
            name = target.relative_to(ROOT).as_posix()
            value = name + ("#" + unquote(link.fragment) if link.fragment else "")
            start = offset + len(line[:match.start(1)].encode())
            stop = offset + len(line[:match.end(1)].encode())
            replacements.append((start, stop, value.encode()))
    for start, stop, value in reversed(replacements):
        data = data[:start] + value + data[stop:]
    return data.decode().strip()


def main():
    data = (ROOT / BACKLOG).read_bytes()
    assert data == git_blob(SNAPSHOT, BACKLOG), "Current backlog differs from submission"
    current = Markdown(data)
    sections = {h.title: h for h in current.headings if h.level == 2}
    annotations = {line for line in data.decode().splitlines()
                   if line.startswith("**Historical basis:**")}
    results = []
    for version, selected in (("0.5", None), ("0.4", {"P10", "P11", "P13"}),
                              ("0.3", {"P14.1", "P14.2", "P14.3", "P14.4", "P16"})):
        path = Path(f"docs/agentic-execution/v{version}/proposal.md")
        historical_data = git_blob(HISTORY, path)
        historical = Markdown(historical_data)
        count = 0
        for heading in historical.headings:
            identity = re.match(r"^(P[0-9]{2}(?:\.[0-9]+)?)(?:\s|$)", heading.title)
            if heading.level != 2 or not identity or selected and identity[1] not in selected:
                continue
            assert heading.title in sections, "Historical heading absent: " + heading.title
            old = historical.content(heading).strip()
            new = current.content(sections[heading.title]).strip()
            for annotation in annotations:
                new = new.removesuffix(annotation).rstrip()
            old = normalized(old, ROOT / path.parent)
            new = normalized(new, ROOT / BACKLOG.parent)
            if identity[1] == "P37":
                new = new.replace("_effective accepted Definition_", "*effective accepted Definition*")
            assert old == new, "Substantive body differs: " + heading.title
            count += 1
        assert count == (30 if selected is None else len(selected))
        results.append({"version": version, "bodies": count, "source_sha256": sha(historical_data),
                        "correspondence": "Exact after relocated visible-link targets and explicit historical annotations; P37 italic delimiter equivalent."})
    assert data == (ROOT / BACKLOG).read_bytes()
    print(json.dumps({"round": "B06-execution-r02", "snapshot": SNAPSHOT,
                      "historical_revision": HISTORY, "backlog_sha256": sha(data), "results": results,
                      "limits": "Historical content correspondence only; current dispositions require semantic audit. No fixtures, source writes, Git mutations, external action or empirical evaluation."},
                     indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
