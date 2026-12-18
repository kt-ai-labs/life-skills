"""Six fixed gate selections from the one Plan-owned configuration."""

import re

from common import documents, records, storage
from common.markdown import Markdown, single
from common.storage import RecordError

GATES = {
    "Discovery Batch": "Batch",
    "Execution Batch Planning": "Batch",
    "Execution Batch Acceptance": "Batch",
    "Final Task Definition": "Final Substantive",
    "Final Execution Substantive": "Final Substantive",
    "Final Execution Completeness": "Final Completeness",
}
EFFORTS = {"low", "medium", "high", "xhigh", "max"}


def parse(content):
    newline = "\r\n" if "\r\n" in content else "\n"
    doc = Markdown((content.rstrip("\r\n") + newline).encode())
    defaults, overrides, mapping, current = {}, {}, None, None
    lines = [line for _, line in doc.visible_lines]
    index = 0
    if len(doc.headings) > 1:
        raise RecordError("duplicate or unsupported profile subsection", "invalid_profile")
    for heading in doc.headings:
        if heading.level != 3 or heading.title != "Gate Overrides":
            raise RecordError("only Gate Overrides is supported inside Reviewer Profiles", "invalid_profile")
    while index < len(lines):
        line = lines[index]
        index += 1
        if re.match(r"^ {0,3}###\s+Gate Overrides\s*$", line):
            mapping, current = overrides, None
            continue
        role = re.fullmatch(r"[-*+]\s+\*\*([^*]+?)\*\*\s*:?[ \t]*(.*)", line)
        if role:
            name = role[1].rstrip(":").strip()
            mapping = defaults if mapping is not overrides else overrides
            allowed = set(GATES.values()) if mapping is defaults else set(GATES)
            if name not in allowed or name in mapping:
                raise RecordError("unknown or duplicate profile role/gate: " + name, "invalid_profile")
            current = mapping[name] = {}
            continue
        entry = re.fullmatch(r"[ \t]+[-*+]\s+([^:]+):\s*(.*)", line)
        if entry:
            if current is None:
                raise RecordError("profile harness has no role/gate", "invalid_profile")
            harness, value = single(entry[1].strip()), entry[2].strip()
            while index < len(lines) and lines[index].strip() and lines[index].startswith((" ", "\t")):
                if re.match(r"\s*[-*+]\s", lines[index]):
                    break
                value += " " + lines[index].strip()
                index += 1
            parts = value.rsplit(" ", 1)
            if len(parts) != 2 or parts[1].lower() not in EFFORTS or not parts[0].strip() or harness in current:
                raise RecordError("profile requires unique harness and complete model/effort", "invalid_profile")
            current[harness] = {"model": single(parts[0]), "effort": parts[1].lower()}
            continue
        if line.lstrip().startswith(("-", "*", "+")) or (mapping is overrides and line.strip()):
            raise RecordError("unsupported profile entry", "invalid_profile")
    if set(defaults) != set(GATES.values()) or not all(defaults.values()):
        raise RecordError("three complete role defaults are required", "invalid_profile")
    harnesses = set().union(*(set(value) for value in defaults.values()))
    if any(set(value) != harnesses for value in defaults.values()):
        raise RecordError("each configured harness requires all three defaults", "invalid_profile")
    if any(not value or not set(value) <= harnesses for value in overrides.values()):
        raise RecordError("overrides require complete configured-harness profiles", "invalid_profile")
    return {"defaults": defaults, "overrides": overrides}


def resolve(configuration, gate, harness):
    if gate not in GATES:
        raise RecordError("unknown review gate", "invalid_profile")
    role = GATES[gate]
    if harness not in configuration["defaults"][role]:
        raise RecordError("unconfigured harness", "invalid_profile")
    override = configuration["overrides"].get(gate, {}).get(harness)
    return {"gate": gate, "role": role, "harness": harness, "source": "override" if override else "default",
            **(override or configuration["defaults"][role][harness]),
            "confirmation": "not_evaluated", "installed_support": "not_evaluated",
            "effective_runtime": "not_evaluated"}


def read(task_dir, gate=None, harness=None, override=None):
    path = documents.target(task_dir, "plan", override)
    snapshot = storage.load(path)
    doc, _, _, _, _ = documents.parse(snapshot.data, "plan")
    configuration = parse(doc.content(doc.section("Reviewer Profiles", 2)))
    if (gate is None) != (harness is None):
        raise RecordError("selection requires both gate and harness", "invalid_profile")
    return {"status": "read", "operation": "profiles", "artifact": records.locator(path, task_dir),
            "source_version": storage.digest(snapshot.data), "configuration": configuration,
            "selection": resolve(configuration, gate, harness) if gate is not None else None}
