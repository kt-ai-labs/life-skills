"""Bounded current-artifact mechanics; no lifecycle or authority inference."""

import re

from common import documents, records, storage, timing
from common.markdown import Markdown, body, heading_line, metadata, metadata_text, single
from common.storage import RecordError


def target(task_dir, name, override=None):
    return records.target(task_dir, "ledger", override or name)


def parse(data, title):
    doc = Markdown(data)
    if title == "Execution Plan" and any(re.match(r"^ {0,3}#{7,}(?:\s|$)", line) for _, line in doc.visible_lines):
        raise RecordError("Execution Plan headings deeper than six are unsupported", "invalid_structure")
    roots = [h for h in doc.headings if h.level == 1]
    if len(roots) != 1 or roots[0].start != 0 or roots[0].title != title:
        raise RecordError("expected one canonical " + title + " root", "invalid_structure")
    children = documents.children(doc, roots[0])
    if title == "Execution Plan" and len({h.title.casefold() for h in children}) != len(children):
        raise RecordError("ambiguous top-level region", "invalid_structure")
    return doc


def append_request(task_dir, speaker, title, content, fields, override=None, create=False):
    if speaker not in ("Human", "Executor"):
        raise RecordError("speaker must be Human or Executor")
    timing.validate(fields)
    section = heading_line(2, speaker + " | " + single(title))
    section += "\n" + metadata_text(fields) + "\n\n" + body(content, 3) + "\n"
    path = target(task_dir, "01-task/request.md", override)
    if create:
        after = ("# Request\n\n" + section).encode()
        doc = parse(after, "Request")
        storage.create(path, after)
    else:
        snapshot = storage.load(path)
        old = parse(snapshot.data, "Request")
        suffix = (b"" if snapshot.data.endswith(old.newline * 2) else old.newline)
        suffix += section.encode().replace(b"\n", old.newline)
        doc = parse(snapshot.data + suffix, "Request")
        storage.append(snapshot, suffix)
    return {"status": "created" if create else "appended", "operation": "append",
            "artifact": records.locator(path, task_dir),
            "record": documents.unit(doc, documents.children(doc, doc.headings[0])[-1]),
            "verification": {"read_back_matched": True,
                             "exclusive_creation" if create else "history_bytes_preserved": True}}


def execution_coverage(doc):
    regions = {h.title: h for h in documents.children(doc, doc.headings[0])}
    batches, steps, missing = {}, {}, []
    for heading in doc.headings:
        match = re.match(r"^([BE])[0-9]+", heading.title)
        if not match:
            continue
        prefix = match[1]
        identity = documents.record_id(heading, prefix, 2)
        owner = next((name for name, region in regions.items()
                      if region.body_start <= heading.start < region.stop), None)
        if owner not in ("Current Batch", "Next Batch", "Historical Batches"):
            raise RecordError("batch/Step outside its region", "invalid_structure")
        if prefix == "B":
            if heading.level != 3 or identity in batches:
                raise RecordError("duplicate or misplaced batch", "invalid_structure")
            batches[identity] = {"heading": heading, "region": owner}
        else:
            parent = next((i for i, item in batches.items()
                           if item["heading"].body_start <= heading.start < item["heading"].stop), None)
            if heading.level != 4 or parent is None or identity in steps:
                raise RecordError("duplicate or misplaced Step", "invalid_structure")
            steps[identity] = {"heading": heading, "batch": parent, "region": owner}
    current = [i for i, item in batches.items() if item["region"] == "Current Batch"]
    if len(current) > 1:
        raise RecordError("more than one Current Batch", "invalid_structure")
    if not current:
        missing.append("Current Batch/identity")
    elif not any(item["batch"] == current[0] for item in steps.values()):
        missing.append(current[0] + "/Step identity")
    payload = {}
    for name, items in (("batches", batches), ("steps", steps)):
        payload[name] = []
        for identity, item in items.items():
            heading = item["heading"]
            fields, _ = metadata(doc.content(heading))
            if item["region"] == "Current Batch" and "Status" not in fields:
                missing.append(identity + "/Status")
            payload[name].append({"id": identity, "title": heading.title.split(" | ", 1)[1],
                                  **{key: value for key, value in item.items() if key != "heading"},
                                  "metadata": fields})
    return {**payload, "missing_current_structure": missing, "authority": "not_evaluated",
            "semantic_completeness": "not_evaluated", "review_acceptance": "not_evaluated"}


def execution_plan(task_dir, operation, region=None, content="", expected_version=None, override=None):
    path = target(task_dir, "03-execution/execution-plan.md", override)
    snapshot = storage.load(path)
    doc = parse(snapshot.data, "Execution Plan")
    coverage = execution_coverage(doc)
    heading = doc.section(region, 2) if region is not None else doc.headings[0]
    if operation == "read":
        return {"status": "read", "operation": operation, "artifact": records.locator(path, task_dir),
                "record": documents.unit(doc, heading), "coverage": coverage}
    if operation != "set" or region not in ("Current Batch", "Next Batch", "Remaining Overview"):
        raise RecordError("set requires Current Batch, Next Batch or Remaining Overview")
    if storage.digest(snapshot.data[heading.start:heading.end]) != expected_version:
        raise RecordError("region changed or missing update basis", "stale_version")
    replacement = (heading_line(2, region) + "\n" + body(content, 3) + "\n").encode().replace(b"\n", doc.newline)
    after = snapshot.data[:heading.start] + replacement + snapshot.data[heading.end:]
    parsed = parse(after, "Execution Plan")
    coverage = execution_coverage(parsed)
    result = {"status": "unchanged" if after == snapshot.data else "updated", "operation": operation,
              "artifact": records.locator(path, task_dir), "record": documents.unit(parsed, parsed.section(region, 2)),
              "coverage": coverage, "verification": {"read_back_matched": True, "unaffected_bytes_preserved": True}}
    if after != snapshot.data:
        storage.replace(snapshot, after)
    return result
