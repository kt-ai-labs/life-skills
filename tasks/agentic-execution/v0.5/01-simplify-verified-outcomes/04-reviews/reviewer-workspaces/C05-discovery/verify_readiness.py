"""Check assigned C05 readiness inputs without fixtures or source mutation."""

import json
import os
from pathlib import Path
import posixpath
import re
from urllib.parse import unquote, urlsplit

import verify_submission as initial
from common import documents, records
from common.markdown import Markdown


ROOT = initial.ROOT
TASK = initial.TASK
PACKAGE = initial.PACKAGE
WORKSPACE = Path(__file__).resolve().parent
SNAPSHOT = "62aa4045c48e39c2be9c0399c3bf6947edc86801"
git, blob, require, digest = initial.git, initial.blob, initial.require, initial.digest


def main():
    require(git("rev-parse", "HEAD").decode().strip() == SNAPSHOT, "HEAD mismatch")
    names = [
        "01-task/task-brief.md", "01-task/task-plan.md", "01-task/request.md",
        "human-decisions.md", "agentic-decisions.md", "risk-tripwires.md", "task-ledger.md",
        "02-context/index.md", "02-context/D00-initial-discovery/plan.md",
        "02-context/D00-initial-discovery/C05-confidentiality-orientation.md",
        "02-context/D00-initial-discovery/C04-storage-orientation.md",
        "02-context/D12-layout-format/README.md", "02-context/D13-revised-architecture/README.md",
        "02-context/D16-conditional-adoption/README.md", "02-context/D17-confidentiality-defaults/README.md",
        "03-execution/execution-plan.md", "04-reviews/01-discovery/batch/C05-D00-initial-r01.md",
        "04-reviews/01-discovery/batch/C04-D00-initial-r01.md",
        "04-reviews/01-discovery/final-task-definition/C04-final-task-definition-r01.md",
    ]
    files = {TASK / name: blob(SNAPSHOT, TASK / name) for name in names}
    for path, data in files.items():
        if path.name != "task-ledger.md":
            require((ROOT / path).read_bytes() == data, f"Frozen input changed: {path}")

    histories = {}
    for kind, name, count in (
        ("human", "human-decisions.md", 26), ("agentic", "agentic-decisions.md", 16),
        ("ledger", "task-ledger.md", 106), ("risk", "risk-tripwires.md", 3),
    ):
        path = TASK / name
        submitted, entries, _ = records.parse(files[path], kind)
        live, current, _ = records.parse((ROOT / path).read_bytes(), kind)
        old, prior, _ = records.parse(blob(initial.SNAPSHOT, path), kind)
        require(len(entries) == count, f"Submitted {kind} count mismatch")
        for identity, entry in entries.items():
            require(identity in current and submitted.record(entry.heading) == live.record(current[identity].heading),
                    f"Changed submitted record: {identity}")
        for identity, entry in prior.items():
            require(identity in entries and old.record(entry.heading) == submitted.record(entries[identity].heading),
                    f"Changed initial-round record: {identity}")
        later = [identity for identity in current if identity not in entries]
        require(later == (["LE107"] if kind == "ledger" else []), f"Unexpected later {kind} records")
        histories[kind] = {"submitted_records": count, "initial_prefix_preserved": True,
                           "submitted_prefix_preserved": True, "later_records": later}

    paired = {}
    expected_dependencies = {"O01": [], "O02": ["O01"], "O03": ["O01", "O02"], "O04": ["O01", "O02", "O03"]}
    for kind in ("brief", "plan"):
        path = TASK / f"01-task/task-{kind}.md"
        doc, fields, objectives, _, _ = documents.parse(files[path], kind)
        old, _, prior, _, _ = documents.parse(blob(initial.C04, path), kind)
        coverage = documents.coverage(ROOT / TASK, kind, files[path])
        require(not coverage["missing_required_content"] and not coverage["missing_local_dependencies"],
                f"Incomplete {kind} structure")
        require(coverage["counterpart"]["status"] == "read" and not coverage["counterpart"]["gaps"],
                f"Invalid {kind} counterpart")
        dependencies = {identity: sorted(values) for identity, values in documents.local_dependencies(doc, objectives).items()}
        require(dependencies == expected_dependencies, f"Changed {kind} dependencies")
        require(list(objectives) == list(prior) and all(doc.record(heading) == old.record(prior[identity])
                                                       for identity, heading in objectives.items()),
                f"Changed original {kind} Objective body")
        require(fields["Status"] == "Draft", f"Unexpected {kind} status")
        paired[kind] = {"status": fields["Status"], "objective_names": [h.title for h in objectives.values()],
                        "dependencies": dependencies, "original_objective_bodies_preserved": True,
                        "coverage": coverage}
    require(paired["brief"]["objective_names"] == paired["plan"]["objective_names"], "Objective names mismatch")
    require(files[TASK / "risk-tripwires.md"] == blob(initial.C04, TASK / "risk-tripwires.md"), "Changed risk snapshot")

    retained_hashes = {
        "verify_submission.py": "dbba1ec449dd3c78f1171eb9773e93a05324b814af262d9e2eb40af04758fac2",
        "submission-checks-r01.json": "bfc8c77c79f3926632ca8093c831e93dd9051e6288c83140ecb921db5ff3d021",
    }
    for name, expected in retained_hashes.items():
        data = (WORKSPACE / name).read_bytes()
        relative = (WORKSPACE / name).relative_to(ROOT)
        require(digest(data) == expected and data == blob(SNAPSHOT, relative), f"Changed retained own evidence: {name}")
    previous = json.loads((WORKSPACE / "submission-checks-r01.json").read_bytes())
    require(previous["status"] == "passed" and previous["snapshot"] == initial.SNAPSHOT, "Invalid initial result")
    original = TASK / "04-reviews/01-discovery/batch/C05-D00-initial-r01.md"
    require(digest(files[original]) == "c22f48a8285c83c62f841650cd17331ba92ffd35656a8a55f4e05116d327a642", "Changed initial original")

    retained = []
    for item in previous["retained_batches"]:
        batch = item["batch"]
        batch_names = [f"04-reviews/02-execution/batches/{batch}-planning-r01.md",
                       f"04-reviews/02-execution/batches/{batch}-execution-r01.md",
                       f"05-results/evidence/{batch}/README.md", f"05-results/evidence/{batch}/source-inputs.sha256"]
        if batch == "B01":
            batch_names.append("04-reviews/02-execution/batches/B01-planning-r02.md")
        for name in batch_names:
            path = TASK / name
            data = blob(SNAPSHOT, path)
            require(data == blob(initial.SNAPSHOT, path) == (ROOT / path).read_bytes(), f"Changed retained record: {path}")
            if path.suffix == ".md":
                files[path] = data
        retained.append({**item, "initial_result_applicable": True, "tests_rerun": False})

    expected_tree = git("rev-parse", f"{initial.GOVERNING}:{PACKAGE.as_posix()}").decode().strip()
    installed_count = 0
    for entry in git("ls-tree", "-r", "-z", initial.GOVERNING, "--", PACKAGE).split(b"\0"):
        if not entry:
            continue
        metadata, name = entry.split(b"\t", 1)
        path = Path(name.decode())
        installed = ROOT / ".agents/skills/agentic-execution" / path.relative_to(PACKAGE)
        require(git("hash-object", installed).decode().strip() == metadata.decode().split()[2], "Installed governing mismatch")
        installed_count += 1
    require(installed_count == 99, "Unexpected governing file count")
    candidate_tree = git("rev-parse", f"{SNAPSHOT}:{PACKAGE.as_posix()}").decode().strip()
    require(candidate_tree == git("rev-parse", f"562148cd5f79eaaec2d06f80d3c0657235528142:{PACKAGE.as_posix()}").decode().strip(),
            "Changed accepted candidate source")
    require(not git("diff", SNAPSHOT, "--", PACKAGE), "Candidate live source changed")

    ledger_path = (WORKSPACE / "review-ledger.md").relative_to(ROOT)
    old_ledger, prior_events, _ = records.parse(blob(SNAPSHOT, ledger_path), "review")
    live_ledger, live_events, _ = records.parse((ROOT / ledger_path).read_bytes(), "review")
    require(len(prior_events) == 5, "Unexpected submitted own Ledger prefix")
    for identity, item in prior_events.items():
        require(identity in live_events and old_ledger.record(item.heading) == live_ledger.record(live_events[identity].heading),
                f"Changed retained Review Event: {identity}")

    anchors = {}
    for path, data in files.items():
        anchors[path] = {re.sub(r"[^\w\- ]", "", h.title.lower()).replace(" ", "-") for h in Markdown(data).headings}
    checked = 0
    missing = []
    for source, data in files.items():
        visible = "\n".join(line for _, line in Markdown(data).visible_lines)
        for match in re.finditer(r"\[[^\]\n]*\]\(([^)\n]+)\)", visible):
            link = urlsplit(match[1].strip("<>"))
            if link.scheme or link.netloc or link.path.startswith("/"):
                continue
            path = Path(posixpath.normpath(posixpath.join(source.parent.as_posix(), unquote(link.path)))) if link.path else source
            if path not in files:
                continue
            checked += 1
            if link.fragment and unquote(link.fragment) not in anchors[path]:
                missing.append({"source": source.as_posix(), "target": path.as_posix(), "fragment": unquote(link.fragment)})
    require(not missing, "Unresolved selected ordinary link")

    result = {"status": "passed", "snapshot": SNAPSHOT, "initial_snapshot": initial.SNAPSHOT,
              "governing": initial.GOVERNING, "governing_tree": expected_tree, "installed_files_matched": installed_count,
              "candidate_tree": candidate_tree, "candidate_b04_unchanged": True,
              "histories": histories, "paired_documents": paired, "risk_snapshot_unchanged": True,
              "initial_original_sha256": digest(files[original]), "retained_own_evidence_sha256": retained_hashes,
              "retained_review_event_prefix": "RE001-RE005", "retained_batches": retained,
              "d17_report_sha256": digest(files[TASK / "02-context/D17-confidentiality-defaults/README.md"]),
              "selected_ordinary_links_checked": checked, "selected_ordinary_missing_links": missing,
              "limits": ["Structural checks do not establish semantic readiness, authority or confidentiality.",
                         "Navigation checks only explicitly loaded ordinary targets.",
                         "Historical manifest checks reused on unchanged inputs; no regression rerun.",
                         "No fixture, candidate implementation, external action, evaluation or Git mutation."]}
    data = (json.dumps(result, indent=2, sort_keys=True) + "\n").encode()
    destination = WORKSPACE / "readiness-checks-r01.json"
    with destination.open("xb") as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    require(destination.read_bytes() == data, "Result read-back mismatch")
    print(json.dumps({"status": "passed", "artifact": destination.name, "sha256": digest(data), "bytes": len(data),
                      "selected_ordinary_links_checked": checked, "read_back_matched": True}, sort_keys=True))


if __name__ == "__main__":
    main()
