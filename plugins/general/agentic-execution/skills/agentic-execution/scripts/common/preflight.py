"""Read-only composition of selected existing record contracts, not a lifecycle engine."""

from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

from common import documents, profiles, records, storage, task_records
from common.markdown import Markdown, metadata
from common.storage import RecordError

DEFAULTS = {"request": "01-task/request.md", "brief": "01-task/task-brief.md", "plan": "01-task/task-plan.md",
            "human": "human-decisions.md", "agentic": "agentic-decisions.md", "ledger": "task-ledger.md",
            "risk": "risk-tripwires.md", "execution": "03-execution/execution-plan.md"}


def anchors(doc):
    result, counts = set(), {}
    for heading in doc.headings:
        slug = re.sub(r"[^\w -]", "", heading.title.lower()).replace(" ", "-")
        count = counts.get(slug, 0)
        result.add(slug + ("-" + str(count) if count else ""))
        counts[slug] = count + 1
    return result


def check(task_dir, mappings=None, witnesses=None):
    root = Path(task_dir).absolute()
    mappings = mappings if mappings is not None else {}
    witnesses = witnesses if witnesses is not None else {}
    if not isinstance(mappings, dict):
        raise RecordError("artifact mappings must be an object")
    if set(mappings) - (DEFAULTS.keys() | {"review", "original"}):
        raise RecordError("unknown artifact mapping")
    if not isinstance(witnesses, dict) or set(witnesses) - {"artifacts", "review_identity", "review_submission", "dispatch"}:
        raise RecordError("unsupported structural witnesses")
    for name, value in witnesses.items():
        if not isinstance(value, dict if name in ("artifacts", "review_identity", "dispatch") else str):
            raise RecordError("invalid structural witness shape: " + name)
    selected = {name: (root / Path(path)).absolute() for name, path in {**DEFAULTS, **mappings}.items()}
    if len(set(selected.values())) != len(selected):
        raise RecordError("artifact mappings must be distinct")
    checked, findings, unsupported, loaded = [], [], [], {}

    def finding(state, name, reason):
        findings.append({"state": state, "artifact": name, "reason": reason})

    for name, path in selected.items():
        try:
            snapshot = storage.load(path)
            data = snapshot.data
            if name in ("brief", "plan"):
                doc = documents.parse(data, name)[0]
                coverage = documents.coverage(root, name, data, selected["plan" if name == "brief" else "brief"])
                for field in ("missing_required_content", "missing_local_dependencies", "dependency_cycles"):
                    if coverage[field]:
                        finding("missing" if field == "missing_required_content" else "invalid", name,
                                {field: coverage[field]})
                if coverage["counterpart"]["status"] != "read" or coverage["counterpart"]["gaps"]:
                    finding("invalid" if coverage["counterpart"]["gaps"] else "missing", name, coverage["counterpart"])
                if name == "plan" and doc.content(doc.section("Reviewer Profiles", 2)).strip():
                    profiles.parse(doc.content(doc.section("Reviewer Profiles", 2)))
            elif name == "request":
                doc = task_records.parse(data, "Request")
            elif name == "execution":
                doc = task_records.parse(data, "Execution Plan")
                coverage = task_records.execution_coverage(doc)
                if coverage["missing_current_structure"]:
                    finding("missing", name, coverage["missing_current_structure"])
            elif name == "original":
                doc = Markdown(data)
                unsupported.append({"artifact": name, "reason": "flexible original verdict and substance are not evaluated"})
            else:
                doc, items, _ = records.parse(data, name)
                if name == "human":
                    view = records.recorded_effective(items)
                    if view["warnings"]:
                        unsupported.append({"artifact": name, "reason": view["warnings"]})
            loaded[path.resolve()] = (name, doc)
            checked.append({"artifact": name, "path": records.locator(path, root),
                            "state": "checked", "version": storage.digest(data)})
        except FileNotFoundError:
            if name in ("risk", "execution") and name not in mappings:
                checked.append({"artifact": name, "state": "conditional_absent", "applicability": "not_evaluated"})
            else:
                finding("missing", name, "selected artifact is absent")
        except (OSError, ValueError) as exc:
            finding("unreadable" if isinstance(exc, OSError) else "invalid", name,
                    "file could not be read" if isinstance(exc, OSError) else str(exc))

    for path, (name, doc) in loaded.items():
        if name == "execution" and selected["brief"].resolve() in loaded:
            objectives = documents.parse(loaded[selected["brief"].resolve()][1].data, "brief")[2]
            coverage = task_records.execution_coverage(doc)
            for item in coverage["steps"]:
                if item["region"] != "Current Batch":
                    continue
                for field in ("Inputs", "Action", "Completion", "Evidence", "Mapping"):
                    if not item["metadata"].get(field):
                        finding("missing", name, item["id"] + "/" + field)
            for item in coverage["batches"] + coverage["steps"]:
                for field in ("Objectives", "Mapping"):
                    unknown = set(re.findall(r"\bO[0-9]{2,}\b", item["metadata"].get(field, ""))) - objectives.keys()
                    if unknown:
                        finding("invalid", name, {item["id"] + "/" + field: sorted(unknown)})
        unselected = 0
        # Deliberately bounded inline local links; never read an unselected target.
        for _, line in doc.visible_lines:
            for match in re.finditer(r"(?<!!)\[[^\]\n]+\]\(([^()\s]+)\)", line):
                link = urlsplit(match[1])
                if link.scheme or link.netloc:
                    continue
                target = (path.parent / unquote(link.path)).resolve() if link.path else path
                if target not in loaded:
                    unselected += 1
                    continue
                if link.fragment and unquote(link.fragment) not in anchors(loaded[target][1]):
                    finding("invalid", name, "unresolved selected anchor: " + match[1])
            if re.search(r"\]\[(?:[^\]]*)\]|\]\([^)]*\s|\]\([^)]*\(", line):
                unselected += 1
        if unselected:
            unsupported.append({"artifact": name, "reason": "unselected or unsupported local link targets",
                                "count": unselected})

    for path, expected in witnesses.get("artifacts", {}).items():
        if not isinstance(path, str) or not isinstance(expected, str) or not re.fullmatch(r"[0-9a-f]{64}", expected):
            raise RecordError("artifact witness requires path and SHA-256")
        target = (root / path).resolve()
        if target not in loaded:
            unsupported.append({"artifact": path, "reason": "witness target not selected or unreadable"})
        elif storage.digest(loaded[target][1].data) != expected:
            finding("invalid", loaded[target][0], "artifact witness mismatch")
    review = loaded.get(selected.get("review", root).resolve())
    for key in ("review_identity", "review_submission"):
        if key not in witnesses:
            continue
        if review is None:
            finding("missing", "review", "supplied " + key + " requires selected Review Ledger")
            continue
        doc = review[1]
        header, _ = metadata(doc.data[doc.headings[0].body_start:doc.section("Current Recovery Pointer", 2).start].decode())
        if key == "review_identity":
            if not witnesses[key] or set(witnesses[key]) - header.keys():
                raise RecordError("review identity witness requires known identity fields")
            if any(header[name] != value for name, value in witnesses[key].items()):
                finding("invalid", "review", "Review Ledger identity witness mismatch")
        else:
            pointer, _ = metadata(doc.content(doc.section("Current Recovery Pointer", 2)))
            if pointer["Submitted Versions"] != witnesses[key]:
                finding("invalid", "review", "explicit submitted-versions witness mismatch")
    if "dispatch" in witnesses:
        dispatch = witnesses["dispatch"]
        if set(dispatch) != {"gate", "harness", "model", "effort"} or not all(isinstance(v, str) for v in dispatch.values()):
            raise RecordError("dispatch witness requires gate/harness/model/effort")
        plan = loaded.get(selected["plan"].resolve())
        if plan:
            try:
                selection = profiles.resolve(profiles.parse(plan[1].content(plan[1].section("Reviewer Profiles", 2))),
                                             dispatch["gate"], dispatch["harness"])
                if any(selection[key] != dispatch[key] for key in ("model", "effort")):
                    finding("invalid", "plan", "requested dispatch differs from selected profile")
            except ValueError as exc:
                finding("invalid", "plan", str(exc))
        else:
            finding("missing", "plan", "dispatch requires selected Plan")
    invalid = any(item["state"] in ("invalid", "unreadable") for item in findings)
    partial = bool(findings or unsupported)
    return {"status": "invalid" if invalid else "partial" if partial else "checked", "operation": "check",
            "exit_code": 1 if invalid else 2 if partial else 0, "scope": "selected working files, not effective authority",
            "checked": checked, "findings": findings, "unsupported": unsupported,
            "not_evaluated": ["semantic completeness", "authority and consent", "event truth and lifecycle",
                              "review verdict/independence", "checkpoint eligibility/privacy", "runtime support"]}
