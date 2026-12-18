"""Collection contracts and sufficient read-back receipts."""

from dataclasses import dataclass
import os
from pathlib import Path
import re

from common.markdown import Markdown, body, heading_line, metadata, metadata_text, single
from common import review, storage, timing
from common.storage import RecordError

SPECS = {
    "ledger": ("LE", "Task Ledger", "Events", "task-ledger.md", (), ("Event",)),
    "human": ("HD", "Human Decisions", "Decisions", "human-decisions.md",
              ("Actor", "Scope", "Disposition"), ("Decision", "Basis")),
    "agentic": ("AD", "Agentic Decisions", "Decisions", "agentic-decisions.md",
                ("Phase", "Scope"), ("Decision", "Rationale")),
    "risk": ("RT", "Risk Tripwires", "Risks", "risk-tripwires.md",
             ("Scope", "Status"), ("Risk", "Trigger", "Response")),
    "observations": ("OBS", "Observations", "Observations", "99-observability/observations.md",
                     ("Recorded At",), ("Observation",)),
}


@dataclass
class Record:
    identity: str
    title: str
    heading: object
    fields: dict


POINTER_FIELDS = {
    "ledger": ({"Phase", "Focus", "Next"}, {"Pending", "Blocker", "Suspended"}),
    "review": ({"Assignment", "Round", "Submitted Versions", "Focus", "Next"}, {"Blocker"}),
}

RELATIONSHIPS = ("Supersedes", "Revokes", "Refines", "Conflicts With")


def relationships(items):
    """Validate only explicit earlier-HD links; scope and consent are not inferred."""
    seen, links = set(), []
    for identity, item in items.items():
        used = set()
        for name, value in item.fields.items():
            normalized = re.sub(r"[^a-z]", "", name.lower())
            canonical = {re.sub(r"[^a-z]", "", key.lower()): key for key in RELATIONSHIPS}
            if name not in RELATIONSHIPS:
                if normalized in canonical or normalized.startswith(("supersed", "revok", "refin", "conflict")):
                    raise RecordError("unsupported HD relationship field: " + name, "invalid_relationship")
                continue
            targets = re.split(r"[\s,]+", value.strip())
            if (not targets or any(not re.fullmatch(r"HD[0-9]{3,}", target) for target in targets)
                    or len(targets) != len(set(targets)) or used.intersection(targets)
                    or not set(targets) <= seen):
                raise RecordError("HD relationships need distinct existing earlier targets: " + identity,
                                  "invalid_relationship")
            used.update(targets)
            links.extend({"id": identity, "relationship": name, "target": target} for target in targets)
        seen.add(identity)
    return links


def recorded_effective(items):
    links = relationships(items)
    replacements, exclusions = {}, {}
    for link in links:
        if link["relationship"] in ("Supersedes", "Revokes"):
            exclusions.setdefault(link["target"], []).append(link)
        if link["relationship"] == "Supersedes":
            replacements.setdefault(link["target"], []).append(link["id"])
    # Earlier-only edges make this reverse pass acyclic, without recursive depth limits.
    tips = {}
    for identity in reversed(items):
        tips[identity] = set().union(*(tips[i] for i in replacements[identity])) if identity in replacements else (
            set() if identity in exclusions else {identity})
    warnings, retain = [], set()
    for identity, successors in replacements.items():
        if len(tips[identity]) > 1:
            warnings.append({"kind": "competing_replacements", "id": identity,
                             "alternatives": sorted(tips[identity])})
            retain.add(identity)
    for link in links:
        if link["relationship"] == "Conflicts With":
            left, right = tips[link["id"]], tips[link["target"]]
            if left and right and (left != right or len(left) != 1):
                warnings.append({"kind": "declared_conflict", **link})
                retain.update((link["id"], link["target"]))
    excluded = [{"id": i, "witnesses": exclusions[i]} for i in items if i in exclusions and i not in retain]
    excluded_ids = {item["id"] for item in excluded}
    return {"ids": [i for i in items if i not in excluded_ids], "excluded": excluded,
            "relationships": links, "warnings": warnings,
            "undeclared_relationship_ids": [i for i, item in items.items()
                                            if not set(RELATIONSHIPS).intersection(item.fields)],
            "authority": "not_evaluated", "applicability": "not_evaluated",
            "atomicity_conditions_and_scope": "not_evaluated"}


def spec(kind):
    return review.SPEC if kind == "review" else SPECS[kind]


def pointer(value, kind="ledger"):
    body(value, 7)
    values, rest = metadata(value)
    required, optional = POINTER_FIELDS[kind]
    if rest.strip() or not required <= values.keys() or not values.keys() <= required | optional:
        raise RecordError("pointer requires " + "/".join(sorted(required)) + " and only permitted conditional fields")
    if len(value.split()) > 150:
        raise RecordError("pointer exceeds the 150-word budget")
    return metadata_text(values)


def parse(data, kind):
    prefix, title, marker, _, required, blocks = spec(kind)
    doc = Markdown(data)
    if not doc.headings or doc.headings[0].start != 0 or doc.headings[0].level != 1 or doc.headings[0].title != title:
        raise RecordError("unexpected collection title", "invalid_structure")
    section = doc.section(marker, 2)
    if section.stop != len(data) or any(h.level == 1 for h in doc.headings[1:]):
        raise RecordError("collection must be the final top-level section", "invalid_structure")
    preamble_end = section.start
    if kind in POINTER_FIELDS:
        recovery = doc.section("Current Recovery Pointer", 2)
        if recovery.stop != section.start:
            raise RecordError("pointer must immediately precede Events", "invalid_structure")
        pointer(doc.content(recovery), kind)
        preamble_end = recovery.start
        if kind == "review":
            fields, rest = metadata(data[doc.headings[0].body_start:recovery.start].decode("utf-8"))
            if rest.strip():
                raise RecordError("unexpected Review Ledger identity content", "invalid_structure")
            review.identity(fields)
    records, last = {}, 0
    candidates = [h for h in doc.headings if h.level == 3 and h.start > section.start]
    first = candidates[0].start if candidates else section.stop
    if data[section.body_start:first].strip():
        raise RecordError("unexpected content before collection records", "invalid_structure")
    prefixes = "LE|HD|AD|RT|OBS" + ("|RE" if kind == "review" else "")
    for h in doc.headings:
        if h.start < section.start and re.match(r"(?:" + prefixes + r")\d+\b", h.title):
            raise RecordError("record outside canonical collection", "invalid_structure")
    identity_pattern = r"[*_`]*(?:" + prefixes + r")[0-9]+(?![A-Za-z0-9])"
    for offset, line in doc.visible_lines:
        if offset >= preamble_end:
            break
        if (re.match(r"^\s*(?:(?:[-*+]|[0-9]+[.)])\s+)+(?:\[[ xX]\]\s+)?" + identity_pattern, line)
                or re.match(r"^\s*" + identity_pattern + r"[*_`]*\s*(?:\||[-\u2013\u2014])", line)
                or (line.lstrip().startswith("|") and re.search(r"\|\s*" + identity_pattern, line))):
            raise RecordError("record outside canonical collection", "invalid_structure")
    for h in candidates:
        match = re.fullmatch(re.escape(prefix) + r"([0-9]{3,}) \| (.+)", h.title)
        if not match:
            raise RecordError("expected an ID | Title record heading", "invalid_structure")
        number, title = int(match[1]), single(match[2])
        identity = f"{prefix}{number:03d}"
        if match[1] != f"{number:03d}" or number <= last or (last and number != last + 1):
            raise RecordError("duplicate, nonmonotonic or gapped record ID", "invalid_structure")
        if kind == "review" and not last and number != 1:
            raise RecordError("Review Events must start at RE001", "invalid_structure")
        fields, semantic = metadata(doc.content(h))
        if not set(required) <= fields.keys():
            raise RecordError("missing required record metadata", "invalid_structure")
        if kind == "observations":
            if timing.precision(fields["Recorded At"]) != "full":
                raise RecordError("recording time must have full precision", "invalid_structure")
        elif kind != "risk":
            timing.validate(fields)
        body(semantic, 4)
        semantic_doc = Markdown((semantic.replace("\r\n", "\n").strip("\n") + "\n").encode())
        if not semantic_doc.headings or semantic_doc.headings[0].start != 0 or semantic_doc.headings[0].level != 4:
            raise RecordError("semantic content must start with a level-four section", "invalid_structure")
        for name in blocks:
            if not semantic_doc.content(semantic_doc.section(name, 4)).strip():
                raise RecordError("empty semantic section: " + name, "invalid_structure")
        records[identity] = Record(identity, title, h, fields)
        last = number
    if kind == "human":
        relationships(records)
    return doc, records, f"{prefix}{last + 1:03d}"


def target(task_dir, kind, override=None):
    if kind == "review":
        return review.target(task_dir, override)
    task_dir = Path(task_dir).absolute()
    if not task_dir.is_dir():
        raise RecordError("Task Directory must already exist", "unsafe_target")
    path = Path(override) if override else Path(spec(kind)[3])
    return path.absolute() if path.is_absolute() else task_dir / path


def locator(path, task_dir, kind=None):
    root = Path(task_dir).resolve() if kind == "review" else Path(task_dir).absolute()
    return os.path.relpath(path, root).replace(os.sep, "/")


def result_record(doc, item, version=False):
    result = {"id": item.identity, "title": item.title, "locator": item.heading.title,
              "metadata": item.fields, "markdown": doc.record(item.heading)}
    if version:
        result["version"] = storage.digest(doc.data[item.heading.start:item.heading.end])
    return result


def binding(doc, kind):
    if kind != "review":
        return {}
    fields, _ = metadata(doc.data[doc.headings[0].body_start:doc.section("Current Recovery Pointer", 2).start].decode("utf-8"))
    return {"identity": review.identity(fields)}


def initialize(task_dir, kind, content="", override=None, identity=None):
    if kind == "review":
        task_dir = review.directory(task_dir)
    path = target(task_dir, kind, override)
    _, title, marker, _, _, _ = spec(kind)
    text = f"# {title}\n\n"
    if kind == "review":
        text += metadata_text(review.identity(identity or {})) + "\n\n"
    if kind in POINTER_FIELDS:
        text += "## Current Recovery Pointer\n\n" + pointer(content, kind) + "\n\n"
    text += f"## {marker}\n"
    data = text.encode("utf-8")
    doc, _, _ = parse(data, kind)
    try:
        storage.create(path, data)
    except RecordError as exc:
        exc.artifact = locator(path, task_dir, kind)
        raise
    return {**binding(doc, kind), "status": "initialized", "operation": "init", "artifact": locator(path, task_dir, kind),
            "markdown": text, "verification": {"read_back_matched": True, "exclusive_creation": True}}


def add(task_dir, kind, title, semantic, fields, override=None, create=False):
    if kind == "review":
        task_dir = review.directory(task_dir)
    path = target(task_dir, kind, override)
    single(title)
    body(semantic, 4)
    try:
        snapshot = storage.load(path)
    except FileNotFoundError:
        if kind != "observations" or not create:
            raise
        fields = {"Recorded At": timing.capture("now")["Time"]}
        text = "# Observations\n\n## Observations\n\n"
        text += heading_line(3, "OBS001 | " + title) + f"\n{metadata_text(fields)}\n\n#### Observation\n\n{body(semantic, 4)}\n"
        doc, items, _ = parse(text.encode(), kind)
        try:
            path.parent.mkdir(mode=0o700, exist_ok=True)
            storage.create(path, text.encode())
        except RecordError as exc:
            exc.artifact, exc.candidate_id = locator(path, task_dir), "OBS001"
            raise
        return {"status": "appended", "operation": "append", "artifact": locator(path, task_dir),
                "record": result_record(doc, items["OBS001"]),
                "verification": {"read_back_matched": True, "exclusive_creation": True}}
    doc, _, identity = parse(snapshot.data, kind)
    if kind == "observations":
        fields = {"Recorded At": timing.capture("now")["Time"]}
    if kind in POINTER_FIELDS or kind == "observations":
        semantic = "#### " + spec(kind)[5][0] + "\n\n" + body(semantic, 4)
    text = heading_line(3, identity + " | " + title) + f"\n{metadata_text(fields)}\n\n{body(semantic, 4)}\n"
    record_bytes = text.encode("utf-8").replace(b"\n", doc.newline)
    suffix = (b"" if snapshot.data.endswith(doc.newline * 2) else doc.newline) + record_bytes
    after = snapshot.data + suffix
    parsed, records, _ = parse(after, kind)
    try:
        storage.append(snapshot, suffix)
    except RecordError as exc:
        exc.artifact = locator(path, task_dir, kind)
        exc.candidate_id = identity
        raise
    return {**binding(parsed, kind), "status": "appended", "operation": "append", "artifact": locator(path, task_dir, kind),
            "record": result_record(parsed, records[identity], kind == "risk"),
            "verification": {"read_back_matched": True, "history_bytes_preserved": True}}


def read(task_dir, kind, identities=(), last=None, listing=False, all_records=False, override=None, only_pointer=False,
         contains=None, limit=None, effective=False):
    if effective and (kind != "human" or identities or last is not None or all_records or only_pointer
                      or contains is not None or limit is not None):
        raise RecordError("--recorded-effective is an HD-only selector; only --list may be combined")
    if kind == "review":
        task_dir = review.directory(task_dir)
    path = target(task_dir, kind, override)
    snapshot = storage.load(path)
    doc, records, _ = parse(snapshot.data, kind)
    if effective:
        projection = recorded_effective(records)
        payload = [result_record(doc, records[i]) for i in projection.pop("ids")]
        if listing:
            for item in payload:
                del item["markdown"]
        return {"status": "read", "operation": "read", "artifact": locator(path, task_dir, kind),
                "source_version": storage.digest(snapshot.data), "selection": "recorded-effective",
                "coverage": {"total_records": len(records), "selected_records": len(payload),
                             "parsed_prefix": list(records), "full_collection": not projection["excluded"] and not listing,
                             **projection}, "records": payload}
    if contains is not None:
        if not isinstance(contains, str) or not contains or identities or last is not None or all_records or only_pointer:
            raise RecordError("--contains needs a nonempty literal and cannot combine with IDs/last/all/pointer")
    if limit is not None and (contains is None or not isinstance(limit, int) or isinstance(limit, bool) or limit <= 0):
        raise RecordError("positive --limit requires --contains")
    if only_pointer:
        h = doc.section("Current Recovery Pointer", 2)
        return {**binding(doc, kind), "status": "read", "operation": "read", "artifact": locator(path, task_dir, kind),
                "selection": "pointer", "markdown": doc.record(h)}
    if contains is None and sum((bool(identities), last is not None, listing, all_records)) != 1:
        raise RecordError("choose IDs, --last, --list, --all or --contains")
    if last is not None and last <= 0:
        raise RecordError("--last must be positive")
    if len(identities) != len(set(identities)) or set(identities) - records.keys():
        raise RecordError("duplicate or unknown requested ID", "unknown_id")
    selected = list(records)
    if identities:
        selected = [i for i in selected if i in identities]
    elif last is not None:
        selected = selected[-last:]
    if contains is not None:
        selected = [i for i in selected if contains in doc.record(records[i].heading)]
    matched = len(selected)
    if limit is not None:
        selected = selected[:limit]
    payload = [result_record(doc, records[i], kind == "risk") for i in selected]
    if listing:
        for item in payload:
            del item["markdown"]
    return {**binding(doc, kind), "status": "read", "operation": "read", "artifact": locator(path, task_dir, kind),
            "selection": {"ids": list(identities), "last": last, "list": listing, "all": all_records,
                          **({"contains": contains, "limit": limit} if contains is not None else {})},
            "coverage": {"total_records": len(records), "selected_records": len(selected),
                         **({"matched_records": matched, "omitted_matches": matched - len(selected)} if contains is not None else {}),
                         "full_collection": len(selected) == len(records) and not listing}, "records": payload}


def update_risk(task_dir, identity, title, semantic, fields, expected_version, override=None):
    path = target(task_dir, "risk", override)
    snapshot = storage.load(path)
    doc, items, _ = parse(snapshot.data, "risk")
    if identity not in items:
        raise RecordError("unknown requested ID", "unknown_id")
    h = items[identity].heading
    old = snapshot.data[h.start:h.end]
    if storage.digest(old) != expected_version:
        raise RecordError("risk section changed; read and reconcile", "stale_version")
    text = heading_line(3, identity + " | " + single(title)) + f"\n{metadata_text(fields)}\n\n{body(semantic, 4)}\n"
    replacement = text.encode().replace(b"\n", doc.newline)
    after = snapshot.data[:h.start] + replacement + snapshot.data[h.end:]
    parsed, items, _ = parse(after, "risk")
    if after != snapshot.data:
        try:
            storage.replace(snapshot, after)
        except RecordError as exc:
            exc.artifact, exc.candidate_id = locator(path, task_dir), identity
            raise
    return {"status": "unchanged" if after == snapshot.data else "updated", "operation": "update",
            "artifact": locator(path, task_dir), "record": result_record(parsed, items[identity], True),
            "verification": {"read_back_matched": True, "unaffected_bytes_preserved": True}}


def set_pointer(task_dir, content, override=None, kind="ledger"):
    if kind == "review":
        task_dir = review.directory(task_dir)
    path = target(task_dir, kind, override)
    snapshot = storage.load(path)
    doc, _, _ = parse(snapshot.data, kind)
    h = doc.section("Current Recovery Pointer", 2)
    replacement = ("## Current Recovery Pointer\n\n" + pointer(content, kind) + "\n").encode().replace(b"\n", doc.newline)
    after = snapshot.data[:h.start] + replacement + snapshot.data[h.end:]
    parsed, _, _ = parse(after, kind)
    if after != snapshot.data:
        try:
            storage.replace(snapshot, after)
        except RecordError as exc:
            exc.artifact = locator(path, task_dir, kind)
            raise
    return {**binding(parsed, kind), "status": "unchanged" if after == snapshot.data else "updated", "operation": "pointer-set",
            "artifact": locator(path, task_dir, kind), "markdown": parsed.record(parsed.section("Current Recovery Pointer", 2)),
            "verification": {"read_back_matched": True, "history_bytes_preserved": True,
                             "unaffected_bytes_preserved": True}}
