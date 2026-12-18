"""Verify assigned C05 inputs read-only; retain an exclusive ordinary result."""

import hashlib
import json
import os
from pathlib import Path
import posixpath
import re
import subprocess
import sys
from urllib.parse import unquote, urlsplit


ROOT = Path(__file__).resolve().parents[7]
TASK = Path("tasks/agentic-execution/v0.5/01-simplify-verified-outcomes")
SNAPSHOT = "4e898659faf9cd1cb1e66e906abc0413732472bf"
GOVERNING = "99bc92ff02bd5da78ea4dcb134dd99d0cef0df83"
C04 = "7679d62d5b365aeb729ab93d2e173720856bce49"
PACKAGE = Path("plugins/general/agentic-execution/skills/agentic-execution")
WORKSPACE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / ".agents/skills/agentic-execution/scripts"))

from common import documents, records  # noqa: E402
from common.markdown import Markdown  # noqa: E402


def git(*arguments):
    return subprocess.check_output(["git", *map(str, arguments)], cwd=ROOT)


def blob(revision, path):
    return git("show", f"{revision}:{path.as_posix()}")


def require(condition, description):
    if not condition:
        raise ValueError(description)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def main():
    require(git("rev-parse", "HEAD").decode().strip() == SNAPSHOT, "HEAD mismatch")
    files = {
        TASK / name: blob(SNAPSHOT, TASK / name)
        for name in (
            "01-task/task-brief.md", "01-task/task-plan.md", "01-task/request.md",
            "human-decisions.md", "agentic-decisions.md", "risk-tripwires.md",
            "task-ledger.md", "02-context/index.md",
            "02-context/D00-initial-discovery/plan.md",
            "02-context/D00-initial-discovery/C05-confidentiality-orientation.md",
            "02-context/D00-initial-discovery/C04-storage-orientation.md",
            "02-context/D12-layout-format/README.md",
            "02-context/D13-revised-architecture/README.md",
            "02-context/D16-conditional-adoption/README.md",
            "03-execution/execution-plan.md",
            "04-reviews/01-discovery/batch/C04-D00-initial-r01.md",
            "04-reviews/01-discovery/final-task-definition/C04-final-task-definition-r01.md",
        )
    }
    for path, data in files.items():
        if path.name != "task-ledger.md":
            require((ROOT / path).read_bytes() == data, f"Frozen input changed: {path}")

    histories = {}
    for kind, name, count in (
        ("human", "human-decisions.md", 26),
        ("agentic", "agentic-decisions.md", 15),
        ("ledger", "task-ledger.md", 103),
        ("risk", "risk-tripwires.md", 3),
    ):
        path = TASK / name
        submitted, entries, _ = records.parse(files[path], kind)
        live, current, _ = records.parse((ROOT / path).read_bytes(), kind)
        require(len(entries) == count, f"Submitted {kind} count mismatch")
        for identity, entry in entries.items():
            require(identity in current, f"Missing submitted record: {identity}")
            require(submitted.record(entry.heading) == live.record(current[identity].heading),
                    f"Changed submitted record: {identity}")
        later = [identity for identity in current if identity not in entries]
        require(not later if kind != "ledger" else later == ["LE104"],
                f"Unexpected later {kind} records")
        histories[kind] = {"submitted_records": count, "prefix_preserved": True,
                           "later_records": later}

    paired = {}
    expected_dependencies = {
        "O01": [], "O02": ["O01"], "O03": ["O01", "O02"],
        "O04": ["O01", "O02", "O03"],
    }
    for kind in ("brief", "plan"):
        path = TASK / f"01-task/task-{kind}.md"
        doc, fields, objectives, _, _ = documents.parse(files[path], kind)
        old, _, old_objectives, _, _ = documents.parse(blob(C04, path), kind)
        coverage = documents.coverage(ROOT / TASK, kind, files[path])
        require(not coverage["missing_required_content"], f"Incomplete {kind} content")
        require(not coverage["missing_local_dependencies"], f"Missing {kind} dependency")
        require(coverage["counterpart"]["status"] == "read"
                and not coverage["counterpart"]["gaps"], f"Invalid {kind} counterpart")
        dependencies = {identity: sorted(values) for identity, values in
                        documents.local_dependencies(doc, objectives).items()}
        require(dependencies == expected_dependencies, f"Changed {kind} dependencies")
        require(list(objectives) == list(old_objectives), f"Changed {kind} Objective IDs")
        require(all(doc.record(heading) == old.record(old_objectives[identity])
                    for identity, heading in objectives.items()),
                f"Changed original {kind} Objective body")
        paired[kind] = {"status": fields["Status"], "dependencies": dependencies,
                        "objective_names": [h.title for h in objectives.values()],
                        "original_objective_bodies_preserved": True, "coverage": coverage}
    require(paired["brief"]["objective_names"] == paired["plan"]["objective_names"],
            "Exact Objective names mismatch")
    require(files[TASK / "risk-tripwires.md"] == blob(C04, TASK / "risk-tripwires.md"),
            "Changed C04 risk snapshot")

    retained = []
    for batch, reviewed, checkpoint, expected_count in (
        ("B01", "5f50289a1072c894a9bd8da08effa759ae0f8bf6",
         "444b5f2153e9603f9696a787b7f50cdd478151e4", 12),
        ("B02", "cc31e2111ea1f9257dbf5db708f07ff72be53db3",
         "6066ac705f0a87eaa741361beb83653b649fd267", 13),
        ("B03", "143d4d159c397804899b12302594cc6967e9bade",
         "9a45346d2bb9028b8838031f2f74421d56ff5d5c", 13),
        ("B04", "562148cd5f79eaaec2d06f80d3c0657235528142",
         "8d120913b7a539007f508be557f88556765ca3ec", 17),
    ):
        git("merge-base", "--is-ancestor", checkpoint, SNAPSHOT)
        names = [f"04-reviews/02-execution/batches/{batch}-planning-r01.md",
                 f"04-reviews/02-execution/batches/{batch}-execution-r01.md",
                 f"05-results/evidence/{batch}/README.md",
                 f"05-results/evidence/{batch}/source-inputs.sha256"]
        if batch == "B01":
            names.append("04-reviews/02-execution/batches/B01-planning-r02.md")
        for name in names:
            path = TASK / name
            data = blob(SNAPSHOT, path)
            require(data == blob(checkpoint, path) == (ROOT / path).read_bytes(),
                    f"Changed retained record: {path}")
            if path.suffix == ".md":
                files[path] = data
        manifest = blob(SNAPSHOT, TASK / f"05-results/evidence/{batch}/source-inputs.sha256")
        entries = [line.split(maxsplit=1) for line in manifest.decode().splitlines() if line]
        require(len(entries) == expected_count, f"{batch} manifest count mismatch")
        for expected, name in entries:
            path = Path(name)
            require(path.is_relative_to(PACKAGE), "Manifest source outside assigned package")
            require(digest(blob(reviewed, path)) == expected, f"{batch} source identity mismatch")
        retained.append({"batch": batch, "reviewed": reviewed, "checkpoint": checkpoint,
                         "manifest_inputs": len(entries), "records_preserved": True})

    checked_links, missing_links = 0, []
    anchors = {}
    for path, data in files.items():
        doc = Markdown(data)
        anchors[path] = {re.sub(r"[^\w\- ]", "", h.title.lower()).replace(" ", "-")
                         for h in doc.headings}
    for source, data in files.items():
        visible = "\n".join(line for _, line in Markdown(data).visible_lines)
        for match in re.finditer(r"\[[^\]\n]*\]\(([^)\n]+)\)", visible):
            target = urlsplit(match[1].strip("<>"))
            if target.scheme or target.netloc or target.path.startswith("/"):
                continue
            path = Path(posixpath.normpath(posixpath.join(source.parent.as_posix(),
                                                        unquote(target.path)))) if target.path else source
            if path not in files:
                continue
            checked_links += 1
            if target.fragment and unquote(target.fragment) not in anchors[path]:
                missing_links.append({"source": source.as_posix(), "target": path.as_posix(),
                                      "fragment": unquote(target.fragment)})
    require(not missing_links, "Unresolved selected ordinary heading link")

    result = {"status": "passed", "snapshot": SNAPSHOT, "governing": GOVERNING,
              "effective_c04": C04, "histories": histories, "paired_documents": paired,
              "risk_snapshot_unchanged": True, "retained_batches": retained,
              "selected_ordinary_links_checked": checked_links,
              "selected_ordinary_missing_links": missing_links,
              "limits": ["Structural checks do not establish semantic adequacy or authority.",
                         "Navigation covers only explicitly loaded ordinary targets.",
                         "No test suite, fixture, D17 execution, evaluation or Git mutation."]}
    data = (json.dumps(result, indent=2, sort_keys=True) + "\n").encode()
    destination = WORKSPACE / "submission-checks-r01.json"
    with destination.open("xb") as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    require(destination.read_bytes() == data, "Result read-back mismatch")
    print(json.dumps({"status": "passed", "artifact": destination.name,
                      "sha256": digest(data), "bytes": len(data),
                      "selected_ordinary_links_checked": checked_links,
                      "retained_manifest_inputs": [r["manifest_inputs"] for r in retained],
                      "read_back_matched": True}, sort_keys=True))


if __name__ == "__main__":
    main()
