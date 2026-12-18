"""Reproduce selected structural boundaries with production APIs and fictional data.

Run from the repository root with the existing interpreter and -B. Fixtures use
only the assigned ignored companion. This is not an evaluation or gate verdict.
"""

import json
from pathlib import Path
import subprocess
import sys
import tempfile


ROOT = Path.cwd()
TASK = ROOT / "tasks/agentic-execution/v0.5/01-simplify-verified-outcomes"
SKILL = ROOT / "plugins/general/agentic-execution/skills/agentic-execution"
PRIVATE = TASK / "private-evidence/reviewer-workspaces/batch-B06"
sys.dont_write_bytecode = True
sys.path.insert(0, str(SKILL / "scripts"))
sys.path.insert(0, str(SKILL / "tests"))

from common import documents, preflight, records, task_records  # noqa: E402
from test_document_cli import BRIEF, PLAN  # noqa: E402
from test_profiles import DEFAULTS  # noqa: E402


CURRENT = """# Execution Plan

## Current Batch

### B01 | Fictional result

- **Status:** In Progress
- **Objectives:** O01

#### E01 | Produce fictional result

- **Status:** Not started
- **Inputs:** Available fictional input.
- **Action:** Produce the fictional result.
- **Completion:** Fictional result checked.
- **Evidence:** Fictional result.
- **Mapping:** O01
"""


def set_section(root, kind, name, content):
    region = documents.section(root, kind, "read", [name])["record"]
    documents.section(root, kind, "set", [name], content,
                      expected_version=region["version"])


def complete_fixture(root):
    for kind in ("brief", "plan"):
        documents.initialize(root, kind, "fictional", "Fictional", checkpointing="git")
    (root / "01-task/request.md").write_text("# Request\n")
    records.initialize(root, "human")
    records.initialize(root, "agentic")
    records.initialize(root, "ledger",
                       "- **Phase:** Execution\n- **Focus:** Fictional\n- **Next:** Review\n")
    set_section(root, "brief", "framing", "Fictional problem.")
    set_section(root, "brief", "Intended Outcome", "Fictional result.")
    set_section(root, "plan", "Reviewer Profiles", DEFAULTS)
    set_section(root, "plan", "Overall strategy", "Fictional strategy.")
    documents.objective(root, "brief", "add", title="Result", content=BRIEF)
    documents.objective(root, "plan", "add", "O01", content=PLAN)
    for kind in ("brief", "plan"):
        set_section(root, kind, "References",
                    "### Authoritative\n\nFictional source.\n\n"
                    "### Context\n\nFictional context.\n")
    (root / "03-execution").mkdir()


def main():
    cases = {
        "valid_current": CURRENT,
        "current_without_steps": CURRENT.split("#### E01", 1)[0],
        "bare_step_identity": CURRENT.replace("E01 | Produce fictional result", "E01"),
        "empty_batch_status": CURRENT.replace("Status:** In Progress", "Status:**"),
        "empty_step_status": CURRENT.replace("Status:** Not started", "Status:**"),
        "missing_step_status": CURRENT.replace("- **Status:** Not started\n", ""),
        "misplaced_step": CURRENT.replace("#### E01", "### E01"),
        "unknown_objective": CURRENT.replace("Mapping:** O01", "Mapping:** O99"),
    }
    results = {}
    with tempfile.TemporaryDirectory(prefix="audit-boundaries-", dir=PRIVATE) as directory:
        root = Path(directory)
        complete_fixture(root)
        path = root / "03-execution/execution-plan.md"
        for name, content in cases.items():
            path.write_text(content)
            before = {p.relative_to(root).as_posix(): p.read_bytes()
                      for p in root.rglob("*") if p.is_file()}
            check = preflight.check(root)
            cli = subprocess.run(
                [sys.executable, "-B", str(SKILL / "scripts/task/check.py"), str(root)],
                cwd=ROOT, input="", capture_output=True, text=True, check=False,
            )
            cli_result = json.loads(cli.stdout)
            if cli.stderr or cli.returncode != check["exit_code"]:
                raise AssertionError("CLI status disagreed with the production API")
            if any(cli_result[key] != check[key]
                   for key in ("status", "exit_code", "findings", "unsupported")):
                raise AssertionError("CLI receipt disagreed with the production API")
            after = {p.relative_to(root).as_posix(): p.read_bytes()
                     for p in root.rglob("*") if p.is_file()}
            if before != after:
                raise AssertionError("Preflight changed fixture bytes")
            result = {"status": check["status"], "exit_code": check["exit_code"],
                      "findings": check["findings"], "unsupported": check["unsupported"],
                      "cli_process_returncode": cli.returncode,
                      "cli_status": cli_result["status"],
                      "cli_receipt_matched_api": True,
                      "fixture_bytes_unchanged": True}
            try:
                coverage = task_records.execution_plan(root, "read")["coverage"]
                result["coverage"] = {key: coverage[key]
                                      for key in ("batches", "steps", "missing_current_structure")}
            except ValueError as error:
                result["coverage_error"] = str(error)
            results[name] = result
    if results["valid_current"]["exit_code"] != 0:
        raise AssertionError("Valid control was not structurally checked")
    print(json.dumps({"round": "B06-execution-r01", "cases": results,
                      "limits": "Synthetic production-API and public-CLI checks only; no authority, efficacy, "
                                "platform certification, full-suite run or gate acceptance."},
                     indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
