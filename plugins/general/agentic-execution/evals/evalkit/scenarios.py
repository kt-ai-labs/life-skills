"""Scenario registry: legacy focused scenarios, capability probe, Light and Full lifecycle scenarios.

Scenario definitions are data. Workspace content is rendered from templates and literal files; expected
results and verifiers are controller-only and are never copied into an agent-visible bundle.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .util import EvalKitError, fingerprint, safe_relpath, sha256_text

EVALS_DIR = Path(__file__).resolve().parent.parent
LEGACY_SCENARIOS = EVALS_DIR / "scenarios.json"
SCENARIO_DIR = EVALS_DIR / "scenarios"
PLACEHOLDER = re.compile(r"\{\{([a-z_]+)\}\}")

PROFILES = ("capability-probe", "focused", "light-lifecycle", "full-lifecycle")

_ONES = ["", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve",
         "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen"]
_TENS = ["", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"]
_ORD_IRREGULAR = {"one": "first", "two": "second", "three": "third", "five": "fifth", "eight": "eighth",
                  "nine": "ninth", "twelve": "twelfth"}


def number_words(n: int) -> str:
    if not 1 <= n <= 99:
        raise EvalKitError("Reviewer ceiling must be between 1 and 99")
    if n < 20:
        return _ONES[n]
    tens, ones = divmod(n, 10)
    return _TENS[tens] + ("-" + _ONES[ones] if ones else "")


def ordinal_words(n: int) -> str:
    words = number_words(n)
    head, sep, last = words.rpartition("-")
    if last in _ORD_IRREGULAR:
        last = _ORD_IRREGULAR[last]
    elif last.endswith("y"):
        last = last[:-1] + "ieth"
    else:
        last += "th"
    return head + sep + last


def render(template: str, params: dict[str, str]) -> str:
    """Strict `{{name}}` substitution: unknown or unused placeholders are errors."""
    used = set()

    def sub(m: re.Match) -> str:
        name = m.group(1)
        if name not in params:
            raise EvalKitError(f"Template placeholder without a value: {name}")
        used.add(name)
        return str(params[name])

    return PLACEHOLDER.sub(sub, template)


@dataclass
class Scenario:
    id: str
    profile: str
    title: str
    purpose: str
    prompt: str
    spec: dict[str, Any]
    base: Path | None = None
    verifier: str | None = None
    expected_path: Path | None = None
    support_files: dict[str, Path] = field(default_factory=dict)  # copied verbatim into the workspace
    literal_files: dict[str, str] = field(default_factory=dict)
    fixture_commit: bool = False
    template_params: tuple[str, ...] = ()

    @property
    def definition_fingerprint(self) -> str:
        """Identity of the scenario *definition* (not of one rendered preparation)."""
        material: dict[str, Any] = {"spec": self.spec, "prompt": self.prompt, "files": {}}
        for name, path in sorted(self.support_files.items()):
            material["files"][name] = sha256_text(path.read_text(encoding="utf-8"))
        if self.base is not None:
            for name in sorted(self.spec.get("workspace", {}).get("templates", {})):
                tpl = (self.base / self.spec["workspace"]["templates"][name]).resolve()
                material["files"]["template:" + name] = sha256_text(tpl.read_text(encoding="utf-8"))
        return fingerprint(material)

    def render_workspace(self, params: dict[str, str]) -> dict[str, str]:
        """Return {relative path: text} for the agent-visible workspace (excludes the Skill)."""
        files: dict[str, str] = dict(self.literal_files)
        for name, path in self.support_files.items():
            files[name] = path.read_text(encoding="utf-8")
        if self.base is not None:
            for name, tpl in self.spec.get("workspace", {}).get("templates", {}).items():
                files[safe_relpath(name)] = render((self.base / tpl).read_text(encoding="utf-8"), params)
        return {safe_relpath(k): v for k, v in files.items()}


def _load_legacy() -> dict[str, Scenario]:
    raw = json.loads(LEGACY_SCENARIOS.read_text(encoding="utf-8"))
    out = {}
    for sid, spec in raw.items():
        support = {"worker.py": EVALS_DIR / "worker.py"} if sid == "B01" else {}
        out[sid] = Scenario(id=sid, profile="focused", title=spec["purpose"], purpose=spec["purpose"],
                            prompt="Use the project-local agentic-execution Skill. " + spec["prompt"], spec=spec,
                            literal_files=dict(spec["files"]), support_files=support, verifier="legacy-grade")
    return out


def _load_dirs() -> dict[str, Scenario]:
    out = {}
    if not SCENARIO_DIR.is_dir():
        return out
    for spec_path in sorted(SCENARIO_DIR.glob("*/scenario.json")):
        spec = json.loads(spec_path.read_text(encoding="utf-8"))
        base = spec_path.parent
        ws = spec.get("workspace", {})
        support = {dest: (base / src) for dest, src in ws.get("copy", {}).items()}
        out[spec["id"]] = Scenario(
            id=spec["id"], profile=spec["profile"], title=spec["title"], purpose=spec["purpose"], prompt=spec["prompt"],
            spec=spec, base=base, verifier=spec.get("verifier"),
            expected_path=(base / spec["expected"]) if spec.get("expected") else None,
            support_files=support, literal_files=dict(ws.get("literal", {})), fixture_commit=bool(spec.get("fixture_commit")))
    return out


def registry() -> dict[str, Scenario]:
    scenarios = {**_load_legacy(), **_load_dirs()}
    for s in scenarios.values():
        if s.profile not in PROFILES:
            raise EvalKitError(f"Unknown profile for scenario {s.id}: {s.profile}")
    return scenarios


def get(scenario_id: str) -> Scenario:
    reg = registry()
    if scenario_id not in reg:
        raise EvalKitError(f"Unknown scenario {scenario_id!r}; available: {', '.join(sorted(reg))}")
    return reg[scenario_id]


def lifecycle_params(*, harness_name: str, executor: dict, reviewer: dict, reviewer_ceiling: int | None,
                     skill_dir: str, runtime_note: str) -> dict[str, str]:
    """Template parameters derived from the configured profiles (nothing is hardcoded to a model)."""
    def label(p):
        return p.get("label") or f"{p['model']} {p['effort']}"
    params = {
        "harness_name": harness_name,
        "executor_label": label(executor), "reviewer_label": label(reviewer),
        "executor_profile": f"{executor['model']}/{executor['effort']}",
        "reviewer_profile": f"{reviewer['model']}/{reviewer['effort']}",
        "skill_dir": skill_dir, "runtime_note": runtime_note,
    }
    if reviewer_ceiling is None:
        params["reviewer_limit_statement"] = "No review-count or duration limit is configured for this Light experiment."
    else:
        next_review = ordinal_words(reviewer_ceiling + 1)
        params.update(reviewer_ceiling=str(reviewer_ceiling), reviewer_ceiling_word=number_words(reviewer_ceiling).capitalize(),
                      reviewer_next_ordinal=next_review,
                      reviewer_limit_statement=f"The configured safety ceiling is {reviewer_ceiling} actual reviewer invocations. "
                      f"If a {next_review} is needed, preserve the incomplete state and ask for further authorization. "
                      "Count all actual invocations, including renewed, replacement and corrective reviews.")
    return params
