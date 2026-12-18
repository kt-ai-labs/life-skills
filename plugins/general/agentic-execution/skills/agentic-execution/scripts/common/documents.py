"""Addressed draft document edits; Markdown is the only persistent state."""

import json
import re
from urllib.parse import quote

from common import records, storage, timing
from common.markdown import Markdown, body, heading_line, metadata, metadata_text, single
from common.storage import RecordError

FRAMINGS = ("Task", "Problem", "Research Question", "Hypothesis")
CHECKPOINTING = {"git": "Git", "disabled": "Disabled by human"}
REQUIRED = {"brief": ("Obligation", "Dependencies", "References"),
            "plan": ("Dependencies", "Strategy", "Key Assumptions / Decisions", "Expected Evidence", "Verification", "References")}


def target(task_dir, kind, override=None):
    return records.target(task_dir, "ledger", override or f"01-task/task-{kind}.md")


def children(doc, parent):
    return [h for h in doc.headings if h.start >= parent.body_start and h.start < parent.stop
            and h.level == parent.level + 1]


def find(doc, parent, name, missing=False):
    found = [h for h in children(doc, parent) if h.title.casefold() == name.casefold()]
    if len(found) > 1 or not found and not missing:
        raise RecordError("missing or ambiguous addressed section: " + name, "invalid_structure")
    return found[0] if found else None


def record_id(heading, prefix, width):
    match = re.fullmatch(rf"({prefix}[0-9]{{{width},}}) \| (.+)", heading.title, re.ASCII)
    if not match or match[1] != f"{prefix}{int(match[1][len(prefix):]):0{width}d}" or int(match[1][len(prefix):]) < 1:
        raise RecordError("invalid " + prefix + " identity", "invalid_structure")
    single(match[2])
    return match[1]


def groups(doc):
    collection = find(doc, doc.headings[0], "Objectives", True)
    return {record_id(h, "G", 2): h for h in children(doc, collection)
            if h.title.startswith("G")} if collection else {}


def membership(doc, objectives):
    return {identity: [i for i, o in objectives.items() if h.body_start <= o.start < h.stop]
            for identity, h in groups(doc).items()}


def objective_group(doc, objective):
    return next((identity for identity, h in groups(doc).items()
                 if h.body_start <= objective.start < h.stop), None)


def parse(data, kind):
    doc = Markdown(data)
    if any(re.match(r"^ {0,3}#{7,}(?:\s|$)", line) for _, line in doc.visible_lines):
        raise RecordError("document headings deeper than six are unsupported", "invalid_structure")
    roots = [h for h in doc.headings if h.level == 1]
    if len(roots) != 1 or roots[0].start != 0 or roots[0].title != "Task " + kind.title():
        raise RecordError("expected one canonical document root", "invalid_structure")
    root = roots[0]
    stack, seen_paths = [], set()
    for h in doc.headings:
        while stack and stack[-1].level >= h.level:
            stack.pop()
        key = (stack[-1].start if stack else None, h.title.casefold())
        if key in seen_paths:
            raise RecordError("ambiguous document heading path", "invalid_structure")
        seen_paths.add(key)
        stack.append(h)
    sections = children(doc, root)
    header_end = sections[0].start if sections else len(data)
    fields, rest = metadata(data[root.body_start:header_end].decode())
    required = {"Task", "Title", "Status", "Created", "Last Updated", "Objective ID High-Water Mark" if kind == "brief" else "Tool ID High-Water Mark"}
    if not required <= fields.keys() or rest.strip() or kind == "plan" and "Task Brief" not in fields:
        raise RecordError("missing or ambiguous document header", "invalid_structure")
    for name in ("Created", "Last Updated"):
        if fields[name] != "unknown" and timing.precision(fields[name]) != "full":
            raise RecordError("document time requires full UTC or explicit unknown", "invalid_structure")
    if kind == "brief" and sum(h.title in FRAMINGS for h in sections) > 1:
        raise RecordError("ambiguous Brief framing", "invalid_structure")
    if kind == "plan":
        mode = find(doc, root, "Checkpointing", True)
        if mode and " ".join(doc.content(mode).split()) not in CHECKPOINTING.values():
            raise RecordError("Checkpointing must be Git or Disabled by human", "invalid_structure")
    objectives, tools, group_map = {}, {}, {}
    collection = find(doc, root, "Objectives", True)
    if collection:
        if data[collection.body_start:(children(doc, collection)[0].start if children(doc, collection) else collection.stop)].strip():
            raise RecordError("Objectives collection contains unbounded prose", "invalid_structure")
        direct = children(doc, collection)
        grouped = any(h.title.startswith("G") for h in direct)
        for container in direct if grouped else [collection]:
            if grouped:
                identity = record_id(container, "G", 2)
                if identity in group_map:
                    raise RecordError("duplicate Group identity", "invalid_structure")
                group_map[identity] = container
                first = children(doc, container)[0].start if children(doc, container) else container.stop
                if data[container.body_start:first].strip():
                    raise RecordError("Group contains unbounded prose", "invalid_structure")
            for h in children(doc, container):
                identity = record_id(h, "O", 2)
                if identity in objectives:
                    raise RecordError("duplicate Objective identity", "invalid_structure")
                objectives[identity] = h
    if kind == "plan":
        containers = [find(doc, root, "Tools & Skills", True)] + [find(doc, h, "Tools & Skills", True) for h in objectives.values()]
        for container in filter(None, containers):
            entries = children(doc, container)
            first = entries[0].start if entries else container.stop
            if data[container.body_start:first].strip():
                raise RecordError("Tools & Skills requires addressed tool sections", "invalid_structure")
            for h in entries:
                match = re.fullmatch(r"(TS[0-9]{3,}) \| (.+)", h.title, re.ASCII)
                if not match or match[1] in tools or match[1] != f"TS{int(match[1][2:]):03d}" or int(match[1][2:]) < 1:
                    raise RecordError("invalid or duplicate tool identity", "invalid_structure")
                single(match[2])
                tools[match[1]] = h
    owned = {h.start for h in objectives.values()} | {h.start for h in tools.values()} | {h.start for h in group_map.values()}
    if any(re.match(r"(?:G|O|TS)[0-9]+", h.title) and h.start not in owned for h in doc.headings):
        raise RecordError("record identity outside its canonical collection", "invalid_structure")
    watermark = "Objective ID High-Water Mark" if kind == "brief" else "Tool ID High-Water Mark"
    ids = objectives if kind == "brief" else tools
    if not re.fullmatch(r"0|[1-9][0-9]*", fields[watermark], re.ASCII) or int(fields[watermark]) < max((int(i[1:] if kind == "brief" else i[2:]) for i in ids), default=0):
        raise RecordError("invalid allocation high-water mark", "invalid_structure")
    if kind == "brief" and (group_map or "Group ID High-Water Mark" in fields):
        mark = fields.get("Group ID High-Water Mark", "")
        if not re.fullmatch(r"0|[1-9][0-9]*", mark, re.ASCII) or int(mark) < max((int(i[1:]) for i in group_map), default=0):
            raise RecordError("invalid Group allocation high-water mark", "invalid_structure")
    return doc, fields, objectives, tools, header_end


def unit(doc, h, identity=None):
    value = {"locator": h.title, "markdown": doc.record(h), "version": storage.digest(doc.data[h.start:h.end])}
    if identity:
        value["id"] = identity
    return value


def coverage(task_dir, kind, data, counterpart=None):
    doc, fields, objectives, _, _ = parse(data, kind)
    root = doc.headings[0]
    missing = []
    names = ("Intended Outcome", "Objectives") if kind == "brief" else ("Reviewer Profiles", "Checkpointing", "Overall strategy", "Objectives")
    for name in names:
        h = find(doc, root, name, True)
        if not h or not doc.content(h).strip():
            missing.append(name)
    if kind == "brief":
        framings = [h for h in children(doc, root) if h.title in FRAMINGS]
        if not framings or not doc.content(framings[0]).strip():
            missing.append("framing")
        order = [h.title for h in children(doc, root)]
        if framings and "Intended Outcome" in order and "Objectives" in order and not order.index(framings[0].title) < order.index("Intended Outcome") < order.index("Objectives"):
            missing.append("ordered framing / Intended Outcome / Objectives")
    for identity, h in objectives.items():
        for name in REQUIRED[kind]:
            block = find(doc, h, name, True)
            if not block or not doc.content(block).strip():
                missing.append(identity + "/" + name)
    for identity, members in membership(doc, objectives).items():
        if not members:
            missing.append(identity + "/Objectives")
    references = find(doc, root, "References", True)
    for name in ("Authoritative", "Context"):
        h = find(doc, references, name, True) if references else None
        if not h or not doc.content(h).strip():
            missing.append("References/" + name)
    dependencies = local_dependencies(doc, objectives)
    gaps = sorted({i for values in dependencies.values() for i in values if i not in objectives})
    other_kind = "plan" if kind == "brief" else "brief"
    path = target(task_dir, other_kind, counterpart)
    known = {"artifact": records.locator(path, task_dir), "status": "missing", "gaps": []}
    try:
        other_doc, other_fields, other, _, _ = parse(storage.load(path).data, other_kind)
        known["status"] = "read"
        if fields["Task"] != other_fields["Task"]:
            known["gaps"].append("Task identity mismatch")
        for identity in sorted(objectives.keys() | other.keys()):
            if identity not in objectives or identity not in other:
                known["gaps"].append(identity + ": missing counterpart Objective")
            elif objectives[identity].title != other[identity].title:
                known["gaps"].append(identity + ": exact name mismatch")
        actual_groups, other_groups = groups(doc), groups(other_doc)
        if bool(actual_groups) != bool(other_groups):
            known["gaps"].append("grouped/ungrouped mode mismatch")
        if list(actual_groups) != list(other_groups):
            known["gaps"].append("Group identity/order mismatch")
        for identity in sorted(actual_groups.keys() & other_groups.keys()):
            if actual_groups[identity].title != other_groups[identity].title:
                known["gaps"].append(identity + ": exact Group name mismatch")
            if membership(doc, objectives)[identity] != membership(other_doc, other)[identity]:
                known["gaps"].append(identity + ": ordered membership mismatch")
    except FileNotFoundError:
        pass
    except (OSError, ValueError):
        known["status"] = "unreadable_or_invalid"
    return {"missing_required_content": missing, "missing_local_dependencies": gaps,
            "dependency_cycles": dependency_cycles(dependencies),
            "groups": [{"id": i, "title": h.title.split(" | ", 1)[1], "objectives": membership(doc, objectives)[i]}
                       for i, h in groups(doc).items()],
            "counterpart": known, "authority": "not_evaluated", "semantic_completeness": "not_evaluated"}


def dependency_cycles(dependencies):
    """Return deterministic back-edge witnesses, not every possible cycle."""
    done, active, result = set(), [], []
    for root in sorted(dependencies):
        if root in done:
            continue
        stack = [(root, iter(sorted(dependencies[root])))]
        active.append(root)
        while stack:
            identity, edges = stack[-1]
            child = next(edges, None)
            if child is None:
                done.add(identity)
                active.pop()
                stack.pop()
            elif child in active:
                result.append(active[active.index(child):] + [child])
            elif child in dependencies and child not in done:
                active.append(child)
                stack.append((child, iter(sorted(dependencies[child]))))
    return result


def local_dependencies(doc, objectives):
    result = {}
    for identity, objective in objectives.items():
        h = find(doc, objective, "Dependencies", True)
        visible = [line for offset, line in doc.visible_lines if h and h.body_start <= offset < h.end]
        dependencies = set()
        logical_items, current = [], None
        for line in visible:
            item = re.match(r"^ {0,3}(?:[-*+]|[0-9]+[.)])\s+(.*)", line)
            if item:
                current = [item[1]]
                logical_items.append(current)
            elif line.strip() and line.startswith((" ", "\t")) and current is not None:
                current.append(line.strip())
            elif line.strip():
                current = None
                if re.search(r"\bO[0-9]{2,}\b", line, re.ASCII):
                    raise RecordError("local dependency must be an identifiable list item", "invalid_structure")
        for parts in logical_items:
            item = " ".join(parts)
            mentioned = re.findall(r"\bO[0-9]{2,}\b", item, re.ASCII)
            if not mentioned:
                continue
            if item.startswith("External:"):
                continue
            match = re.match(r"(?:(?:\*\*|__|\[|`))*(O[0-9]{2,})\b", item, re.ASCII)
            if not match or set(mentioned) != {match[1]} or match[1] != f"O{int(match[1][1:]):02d}":
                raise RecordError("ambiguous local dependency; start each item with one canonical O-ID", "invalid_structure")
            dependencies.add(match[1])
        result[identity] = dependencies
    return result


def initialize(task_dir, kind, task_id, title, override=None, counterpart=None, checkpointing=None):
    if kind == "plan" and checkpointing not in CHECKPOINTING:
        raise RecordError("Plan initialization requires checkpointing: git or disabled")
    path = target(task_dir, kind, override)
    now = timing.capture("now")["Time"]
    fields = {"Task": single(task_id), "Title": single(title), "Status": "Draft", "Created": now, "Last Updated": now}
    if kind == "brief":
        fields["Objective ID High-Water Mark"] = "0"
        sections = "## Problem\n\n## Intended Outcome\n\n## Objectives\n"
    else:
        fields["Tool ID High-Water Mark"] = "0"
        brief_path = target(task_dir, "brief", counterpart)
        fields["Task Brief"] = "[Task Brief](" + quote(records.locator(brief_path, path.parent), safe="/") + ")"
        sections = "## Reviewer Profiles\n\n## Checkpointing\n\n" + CHECKPOINTING[checkpointing] + "\n\n## Overall strategy\n\n## Objectives\n"
    text = f"# Task {kind.title()}\n\n{metadata_text(fields)}\n\n{sections}\n## References\n\n### Authoritative\n\n### Context\n"
    parse(text.encode(), kind)
    draft_coverage = coverage(task_dir, kind, text.encode(), counterpart)
    path.parent.mkdir(mode=0o700, exist_ok=True)
    try:
        storage.create(path, text.encode())
    except RecordError as exc:
        exc.artifact = records.locator(path, task_dir)
        raise
    return {"status": "initialized", "operation": "init", "artifact": records.locator(path, task_dir),
            "markdown": text, "coverage": draft_coverage,
            "verification": {"exclusive_creation": True, "read_back_matched": True}}


def finish(task_dir, kind, snapshot, after, operation, selected, identity=None, counterpart=None, removed=None, runtime_configuration=False):
    doc, fields, _, tools, header_end = parse(after, kind)
    old_tools = parse(snapshot.data, kind)[3]
    if set(tools) - old_tools.keys() and not (identity and identity.startswith("TS") and operation == "add"):
        raise RecordError("allocate new tool identities through the tool interface")
    changed = after != snapshot.data
    if changed:
        if not runtime_configuration:
            fields["Status"] = "Draft"
        fields["Last Updated"] = timing.capture("now")["Time"]
        header = (f"# Task {kind.title()}\n\n" + metadata_text(fields) + "\n\n").encode().replace(b"\n", doc.newline)
        after = header + after[header_end:]
        doc, _, _, _, _ = parse(after, kind)
    result = {"status": "unchanged" if not changed else {"add": "added", "set": "updated", "update": "updated", "regroup": "updated", "delete": "deleted"}[operation],
              "operation": operation, "artifact": records.locator(snapshot.path, task_dir),
              "coverage": coverage(task_dir, kind, after, counterpart),
              "verification": {"read_back_matched": True, "created_preserved": True}}
    if runtime_configuration:
        result["verification"]["document_status_preserved"] = True
    if removed is not None:
        result["removed"] = removed
        result["verification"]["selected_region_absent"] = True
    else:
        h = selected(doc)
        result["record"] = unit(doc, h, identity)
    if changed:
        try:
            storage.replace(snapshot, after)
        except RecordError as exc:
            exc.artifact = records.locator(snapshot.path, task_dir)
            if identity:
                exc.candidate_id = identity
            raise
    return result


def section(task_dir, kind, operation, names, content="", expected_version=None, framing=None, override=None, counterpart=None):
    path = target(task_dir, kind, override)
    snapshot = storage.load(path)
    doc, _, _, _, _ = parse(snapshot.data, kind)
    names = list(names)
    if not names:
        raise RecordError("supply an addressed section path")
    if names[0].casefold() == "framing":
        if kind != "brief" or len(names) != 1:
            raise RecordError("framing is a Brief-only logical selector")
        existing = [h.title for h in children(doc, doc.headings[0]) if h.title in FRAMINGS]
        names[0] = existing[0] if existing else framing or "Problem"
    elif kind == "brief" and names[0].casefold() in {s.casefold() for s in FRAMINGS}:
        raise RecordError("select framing through the logical framing selector")
    if names[0].casefold() in ("objectives", "tools & skills"):
        raise RecordError("use the Objective/tool interface for record collections")
    runtime_configuration = kind == "plan" and names[0].casefold() == "reviewer profiles"
    parent = doc.headings[0]
    for name in names[:-1]:
        parent = find(doc, parent, name)
    h = find(doc, parent, names[-1], True)
    if operation == "read":
        if not h:
            raise RecordError("missing addressed section", "unknown_section")
        return {"status": "read", "operation": "read", "artifact": records.locator(path, task_dir), "record": unit(doc, h),
                "coverage": coverage(task_dir, kind, snapshot.data, counterpart)}
    if h and storage.digest(snapshot.data[h.start:h.end]) != expected_version:
        raise RecordError("section changed or missing update basis", "stale_version")
    if not h and expected_version is not None:
        raise RecordError("section no longer exists", "stale_version")
    if operation == "delete":
        protected = FRAMINGS + ("Intended Outcome",) if kind == "brief" else ("Reviewer Profiles", "Checkpointing", "Overall strategy")
        if len(names) == 1 and names[0].casefold() in {s.casefold() for s in protected}:
            raise RecordError("required section must be replaced, not deleted")
        if not h:
            raise RecordError("missing addressed section", "unknown_section")
        after = snapshot.data[:h.start] + snapshot.data[h.stop:]
        return finish(task_dir, kind, snapshot, after, operation, None, counterpart=counterpart, removed=unit(doc, h), runtime_configuration=runtime_configuration)
    if operation != "set":
        raise RecordError("unsupported section operation")
    title = framing if framing else h.title if h else single(names[-1])
    if framing and (kind != "brief" or len(names) != 1 or title not in FRAMINGS or names[0] not in FRAMINGS):
        raise RecordError("invalid framing change")
    level = parent.level + 1
    replacement = (heading_line(level, title) + "\n" + body(content, level + 1) + "\n").encode().replace(b"\n", doc.newline)
    if h:
        after = snapshot.data[:h.start] + replacement + snapshot.data[h.end:]
    else:
        after = snapshot.data[:parent.stop] + doc.newline + replacement + doc.newline + snapshot.data[parent.stop:]
    new_names = names[:-1] + [title]
    def selected(parsed):
        result = parsed.headings[0]
        for name in new_names:
            result = find(parsed, result, name)
        return result
    return finish(task_dir, kind, snapshot, after, operation, selected, counterpart=counterpart, runtime_configuration=runtime_configuration)


def objective(task_dir, kind, operation, identity=None, title=None, content="", block=None, expected_version=None, override=None, counterpart=None, group_id=None):
    path = target(task_dir, kind, override)
    snapshot = storage.load(path)
    doc, fields, objectives, _, header_end = parse(snapshot.data, kind)
    container = find(doc, doc.headings[0], "Objectives")
    if operation == "add":
        group_map = groups(doc)
        if group_map:
            if group_id not in group_map:
                raise RecordError("grouped Objective add requires an existing Group", "unknown_id")
            container = group_map[group_id]
        elif group_id:
            raise RecordError("unknown Objective Group", "unknown_id")
        if kind == "brief":
            if identity:
                raise RecordError("Brief allocates the Objective ID")
            identity = f"O{int(fields['Objective ID High-Water Mark']) + 1:02d}"
        else:
            other_doc, other_fields, other, _, _ = parse(storage.load(target(task_dir, "brief", counterpart)).data, "brief")
            if identity not in other or other_fields["Task"] != fields["Task"]:
                raise RecordError("Plan needs a matching Brief Objective and Task", "unknown_id")
            actual_title = other[identity].title.split(" | ", 1)[1]
            if title and title != actual_title:
                raise RecordError("Plan name must exactly match Brief")
            if group_id != objective_group(other_doc, other[identity]):
                raise RecordError("Plan Objective Group must match Brief")
            title = actual_title
        if identity in objectives or block:
            raise RecordError("duplicate Objective or invalid add selector")
        if kind == "brief":
            fields["Objective ID High-Water Mark"] = str(int(identity[1:]))
    elif identity not in objectives:
        raise RecordError("unknown Objective", "unknown_id")
    elif group_id:
        raise RecordError("Group selector is for Objective add; use regroup to move")
    h = objectives.get(identity)
    if block and h:
        if block.casefold() == "tools & skills":
            raise RecordError("use the tool interface for Tools & Skills")
        h = find(doc, h, block, operation == "update")
    if operation == "read":
        if not h:
            raise RecordError("missing Objective subsection", "unknown_section")
        return {"status": "read", "operation": "read", "artifact": records.locator(path, task_dir), "record": unit(doc, h, identity),
                "coverage": coverage(task_dir, kind, snapshot.data, counterpart)}
    if operation in ("update", "delete"):
        if h and storage.digest(snapshot.data[h.start:h.end]) != expected_version or not h and expected_version is not None:
            raise RecordError("Objective region changed or missing basis", "stale_version")
    if operation == "delete":
        if block:
            raise RecordError("replace required Objective subsections; delete complete Objectives only")
        blockers = [i for i, deps in local_dependencies(doc, objectives).items() if i != identity and identity in deps]
        if blockers:
            raise RecordError("deletion leaves declared local dependencies: " + ", ".join(blockers), "dependent_objectives")
        after = snapshot.data[:h.start] + snapshot.data[h.stop:]
        return finish(task_dir, kind, snapshot, after, operation, None, identity, counterpart, unit(doc, h, identity))
    if operation not in ("add", "update"):
        raise RecordError("unsupported Objective operation")
    if block:
        parent = objectives[identity]
        level, heading_title = parent.level + 1, h.title if h else single(block)
    else:
        parent = container
        level = container.level + 1 if operation == "add" else objectives[identity].level
        if operation == "update":
            old_title = objectives[identity].title.split(" | ", 1)[1]
            title = title or old_title
            if kind == "plan":
                _, other_fields, other, _, _ = parse(storage.load(target(task_dir, "brief", counterpart)).data, "brief")
                if identity not in other or title != other[identity].title.split(" | ", 1)[1] or fields["Task"] != other_fields["Task"]:
                    raise RecordError("Plan name/identity must exactly match Brief")
        heading_title = identity + " | " + single(title or "")
    semantic = body(content, level + 1)
    if not block:
        parsed = Markdown((semantic + "\n").encode())
        if not parsed.headings or parsed.headings[0].start != 0 or parsed.headings[0].level != level + 1:
            raise RecordError("Objective content must start with a parent-relative subsection")
    replacement = (heading_line(level, heading_title) + "\n" + semantic + "\n").encode().replace(b"\n", doc.newline)
    after = (snapshot.data[:h.start] + replacement + snapshot.data[h.end:]) if h else (snapshot.data[:parent.stop] + doc.newline + replacement + doc.newline + snapshot.data[parent.stop:])
    if operation == "add" and kind == "brief":
        header = ("# Task Brief\n\n" + metadata_text(fields) + "\n\n").encode().replace(b"\n", doc.newline)
        after = header + after[header_end:]
    def selected(parsed):
        result = parse(parsed.data, kind)[2][identity]
        return find(parsed, result, block) if block else result
    return finish(task_dir, kind, snapshot, after, operation, selected, identity, counterpart)


def shift_objective(doc, objective, level):
    data = doc.data[objective.start:objective.end]
    delta = level - objective.level
    if not delta:
        return data
    for h in reversed([h for h in doc.headings if objective.start <= h.start < objective.end]):
        if not 1 <= h.level + delta <= 6:
            raise RecordError("regroup exceeds supported heading depth")
        start, end = h.start - objective.start, h.body_start - objective.start
        line = re.sub(rb"^( {0,3})#{1,6}(?=[ \t\r\n])", lambda m: m[1] + b"#" * (h.level + delta), data[start:end])
        data = data[:start] + line + data[end:]
    return data


def group(task_dir, kind, operation, identity=None, title=None, content="", expected_version=None, override=None, counterpart=None):
    path = target(task_dir, kind, override)
    snapshot = storage.load(path)
    doc, fields, objectives, _, header_end = parse(snapshot.data, kind)
    collection = find(doc, doc.headings[0], "Objectives")
    group_map = groups(doc)
    h = group_map.get(identity) if identity else collection
    if operation == "read":
        if h is None:
            raise RecordError("unknown Group", "unknown_id")
        result = {"status": "read", "operation": operation, "artifact": records.locator(path, task_dir),
                  "record": unit(doc, h, identity), "coverage": coverage(task_dir, kind, snapshot.data, counterpart)}
        return result
    if operation != "add" and (h is None or storage.digest(snapshot.data[h.start:h.end]) != expected_version):
        raise RecordError("Group/collection changed or missing update basis", "stale_version")
    if kind == "plan":
        other_doc, other_fields, other, _, _ = parse(storage.load(target(task_dir, "brief", counterpart)).data, "brief")
        if fields["Task"] != other_fields["Task"]:
            raise RecordError("Plan needs a matching Brief Task")
        other_groups = groups(other_doc)

    def resolved(group_id, group_title):
        if kind == "brief" and group_id is None:
            mark = int(fields.get("Group ID High-Water Mark", "0")) + 1
            fields["Group ID High-Water Mark"] = str(mark)
            group_id = f"G{mark:02d}"
        elif group_id not in (group_map if kind == "brief" else other_groups):
            raise RecordError("unknown Group identity", "unknown_id")
        if kind == "plan":
            actual = other_groups[group_id].title.split(" | ", 1)[1]
            if group_title is not None and group_title != actual:
                raise RecordError("Plan Group name must match Brief")
            group_title = actual
        elif group_title is None and group_id in group_map:
            group_title = group_map[group_id].title.split(" | ", 1)[1]
        return group_id, group_id + " | " + single(group_title or "")

    if operation == "regroup":
        if identity or title:
            raise RecordError("regroup selects the complete Objectives collection")
        def unique_object(pairs):
            value = dict(pairs)
            if len(value) != len(pairs):
                raise RecordError("duplicate regroup JSON key")
            return value
        try:
            requested = json.loads(content, object_pairs_hook=unique_object)
        except (ValueError, TypeError) as exc:
            raise RecordError("regroup requires a JSON array") from exc
        if not isinstance(requested, list):
            raise RecordError("regroup requires a JSON array")
        seen, used_groups, chunks = [], set(), []
        for item in requested:
            if (not isinstance(item, dict) or set(item) - {"id", "title", "objectives"}
                    or not isinstance(item.get("objectives"), list)
                    or "id" in item and not isinstance(item["id"], str)
                    or "title" in item and not isinstance(item["title"], str)):
                raise RecordError("invalid regroup Group specification")
            group_id, group_title = resolved(item.get("id"), item.get("title"))
            if group_id in used_groups:
                raise RecordError("duplicate regroup Group")
            used_groups.add(group_id)
            chunks.append(heading_line(3, group_title).encode().replace(b"\n", doc.newline))
            for objective_id in item["objectives"]:
                if not isinstance(objective_id, str) or objective_id not in objectives or objective_id in seen:
                    raise RecordError("regroup requires each existing Objective exactly once")
                if kind == "plan" and (objective_id not in other or objective_group(other_doc, other[objective_id]) != group_id):
                    raise RecordError("Plan Objective membership must match Brief")
                seen.append(objective_id)
                chunks.append(shift_objective(doc, objectives[objective_id], 4))
        if requested and set(seen) != set(objectives):
            raise RecordError("regroup requires each existing Objective exactly once")
        if not requested:
            if kind == "plan" and other_groups:
                raise RecordError("Plan grouping mode must match Brief")
            chunks = [shift_objective(doc, o, 3) for o in objectives.values()]
        replacement = heading_line(2, "Objectives").encode().replace(b"\n", doc.newline)
        replacement += doc.newline + (doc.newline * 2).join(chunk.rstrip(b"\r\n") for chunk in chunks)
        replacement = replacement.rstrip(b"\r\n") + doc.newline
        after = snapshot.data[:collection.start] + replacement + snapshot.data[collection.end:]
        selected = lambda d: find(d, d.headings[0], "Objectives")
    elif operation == "add":
        if not group_map and objectives:
            raise RecordError("use regroup to introduce Groups around existing flat Objectives")
        if kind == "brief" and identity:
            raise RecordError("Brief allocates new Group identities")
        identity, heading_title = resolved(identity, title)
        if identity in group_map:
            raise RecordError("duplicate Group identity")
        replacement = heading_line(3, heading_title).encode().replace(b"\n", doc.newline)
        after = snapshot.data[:collection.stop] + doc.newline + replacement + doc.newline + snapshot.data[collection.stop:]
        selected = lambda d: groups(d)[identity]
    elif operation == "update":
        if not identity:
            raise RecordError("Group update requires G-ID")
        _, heading_title = resolved(identity, title)
        after = snapshot.data[:h.start] + heading_line(3, heading_title).encode().replace(b"\n", doc.newline) + snapshot.data[h.body_start:]
        selected = lambda d: groups(d)[identity]
    elif operation == "delete":
        if not identity:
            raise RecordError("Group delete requires G-ID")
        if membership(doc, objectives)[identity]:
            raise RecordError("Group deletion requires no remaining Objectives", "dependent_objectives")
        after = snapshot.data[:h.start] + snapshot.data[h.stop:]
        selected = None
    else:
        raise RecordError("unsupported Group operation")
    if kind == "brief" and fields != parse(snapshot.data, kind)[1]:
        header = ("# Task Brief\n\n" + metadata_text(fields) + "\n\n").encode().replace(b"\n", doc.newline)
        after = header + after[header_end:]
    return finish(task_dir, kind, snapshot, after, operation, selected, identity, counterpart,
                  unit(doc, h, identity) if operation == "delete" else None)


def tool(task_dir, operation, identity=None, title=None, content="", objective_id=None, expected_version=None, override=None, counterpart=None):
    path = target(task_dir, "plan", override)
    snapshot = storage.load(path)
    doc, fields, objectives, tools, header_end = parse(snapshot.data, "plan")
    if operation == "read":
        if identity not in tools:
            raise RecordError("unknown tool", "unknown_id")
        return {"status": "read", "operation": "read", "artifact": records.locator(path, task_dir), "record": unit(doc, tools[identity], identity)}
    if operation == "add":
        if identity:
            raise RecordError("Plan allocates tool IDs")
        identity = f"TS{int(fields['Tool ID High-Water Mark']) + 1:03d}"
        if objective_id and objective_id not in objectives:
            raise RecordError("unknown tool Objective scope", "unknown_id")
        parent = objectives[objective_id] if objective_id else doc.headings[0]
        container = find(doc, parent, "Tools & Skills", True)
        level = parent.level + 2
        position = container.stop if container else parent.stop
        replacement = (heading_line(level, identity + " | " + single(title or "")) + "\n" + body(content, level + 1) + "\n").encode().replace(b"\n", doc.newline)
        if not container:
            replacement = ("#" * (level - 1) + " Tools & Skills\n\n").encode().replace(b"\n", doc.newline) + replacement
        after = snapshot.data[:position] + doc.newline + replacement + doc.newline + snapshot.data[position:]
        fields["Tool ID High-Water Mark"] = str(int(identity[2:]))
        header = ("# Task Plan\n\n" + metadata_text(fields) + "\n\n").encode().replace(b"\n", doc.newline)
        after = header + after[header_end:]
    else:
        if identity not in tools:
            raise RecordError("unknown tool", "unknown_id")
        if objective_id:
            raise RecordError("update/delete selects the existing scope by TS-ID")
        h = tools[identity]
        if storage.digest(snapshot.data[h.start:h.end]) != expected_version:
            raise RecordError("tool changed or missing basis", "stale_version")
        if operation == "delete":
            after = snapshot.data[:h.start] + snapshot.data[h.stop:]
            return finish(task_dir, "plan", snapshot, after, operation, None, identity, counterpart, unit(doc, h, identity))
        if operation != "update":
            raise RecordError("unsupported tool operation")
        replacement = (heading_line(h.level, identity + " | " + single(title or h.title.split(" | ", 1)[1])) + "\n" + body(content, h.level + 1) + "\n").encode().replace(b"\n", doc.newline)
        after = snapshot.data[:h.start] + replacement + snapshot.data[h.end:]
    return finish(task_dir, "plan", snapshot, after, operation, lambda d: parse(d.data, "plan")[3][identity], identity, counterpart)
