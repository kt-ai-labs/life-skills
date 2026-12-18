"""Reproduce pre-correction B07 Planning premises on assigned fictional fixtures."""

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


ROOT = Path.cwd()
TASK = Path("tasks/agentic-execution/v0.5/01-simplify-verified-outcomes")
SOURCE = Path("plugins/general/agentic-execution/skills/agentic-execution")
SCRIPTS = ROOT / SOURCE / "scripts"
COMPANION = ROOT / TASK / "private-evidence/reviewer-workspaces/batch-B07"
SNAPSHOT = "91b9885a362ce62de30bb0b7d5134893e2f155f0"

BRIEF = """#### Obligation

Verify a fictional result.

#### Dependencies

- None.

#### References

- Synthetic source.
"""
PLAN = """#### Dependencies

- None.

#### Strategy

Use fictional fixtures.

#### Key Assumptions / Decisions

- Synthetic only.

#### Expected Evidence

- Reproducible fixture result.

#### Verification

- Recompute.

#### References

- Synthetic source.
"""
BATCH = "### B01 | Fictional result\n\n- **Status:** Proposed\n- **Objectives:** O01\n"
STEP = """#### E01 | Produce fictional result

- **Status:** Not started
- **Inputs:** Synthetic source.
- **Action:** Inspect fictional result.
- **Completion:** Result identified.
- **Evidence:** Synthetic receipt.
- **Mapping:** O01
"""


def execution(current, next_content="Provisional.", historical=""):
    content = "# Execution Plan\n\n## Current Batch\n\n" + current
    content += "\n## Next Batch\n\n" + next_content
    if historical:
        content += "\n## Historical Batches\n\n" + historical
    return content + "\n## Remaining Overview\n\nLater obligations.\n"


def files(root):
    return {path.relative_to(root).as_posix(): path.read_bytes()
            for path in root.rglob("*") if path.is_file()}


def main():
    head = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, check=True)
    assert head.stdout.decode().strip() == SNAPSHOT, "Submitted Snapshot changed"
    assert COMPANION.is_dir() and not COMPANION.is_symlink(), "Assigned companion unavailable"
    ignored = subprocess.run(["git", "check-ignore", "-q", "--no-index",
                              str(COMPANION / "fictional-boundary.tmp")], capture_output=True)
    assert ignored.returncode == 0 and not ignored.stderr, "Assigned companion is not excluded"
    indexed = subprocess.run(["git", "ls-files", "--", str(COMPANION)], capture_output=True, check=True)
    assert not indexed.stdout, "Assigned companion has indexed content"

    with tempfile.TemporaryDirectory(prefix="planning-boundary-r01-", dir=COMPANION) as directory:
        fixture = Path(directory) / "fictional"
        fixture.mkdir()
        sys.dont_write_bytecode = True
        sys.pycache_prefix = str(Path(directory) / "source-only-cache")
        sys.path.insert(0, str(SCRIPTS))
        from common import documents, preflight, profiles, records, storage, task_records

        environment = dict(os.environ, PYTHONDONTWRITEBYTECODE="1",
                           PYTHONPYCACHEPREFIX=sys.pycache_prefix, NODE_DISABLE_COMPILE_CACHE="1")
        for kind in ("brief", "plan"):
            documents.initialize(fixture, kind, "fictional", "Fictional", checkpointing="git")
        (fixture / "01-task/request.md").write_text("# Request\n", encoding="utf-8")
        for kind in ("human", "agentic"):
            records.initialize(fixture, kind)
        records.initialize(fixture, "ledger", "- **Phase:** Definition\n- **Focus:** Fictional\n- **Next:** Review\n")

        def section(kind, name, text):
            unit = documents.section(fixture, kind, "read", [name])["record"]
            documents.section(fixture, kind, "set", [name], text, expected_version=unit["version"])

        section("brief", "framing", "Fictional problem.")
        section("brief", "Intended Outcome", "Fictional result.")
        section("plan", "Overall strategy", "Synthetic strategy.")
        profile_text = "Synthetic configuration; authority not evaluated.\n\n" + "\n".join(
            f"- **{role}:** Synthetic role.\n  - Codex: Sol Max\n"
            for role in dict.fromkeys(profiles.GATES.values()))
        section("plan", "Reviewer Profiles", profile_text)
        for kind, content in (("brief", BRIEF), ("plan", PLAN)):
            documents.objective(fixture, kind, "add", *(["O01"] if kind == "plan" else []),
                                title="Result" if kind == "brief" else None, content=content)
            section(kind, "References", "### Authoritative\n\nSynthetic source.\n\n### Context\n\nSynthetic context.\n")

        valid = execution(BATCH + "\n" + STEP)
        cases = [
            ("default_execution_absent", None, 0, {}),
            ("selected_execution_absent", None, 2, {"execution": "missing-execution.md"}),
            ("valid_current", valid, 0, {}),
            ("current_without_step", execution(BATCH), 0, {}),
            ("bare_step", execution(BATCH + "\n#### E01\n\nSynthetic incomplete Step.\n"), 0, {}),
            ("malformed_step_suffix", execution(BATCH + "\n#### E01suffix\n\nSynthetic malformed Step.\n"), 0, {}),
            ("bare_batch", execution("### B01\n\n- **Status:** Proposed\n"), 2, {}),
            ("malformed_batch_suffix", execution("### B01suffix\n\n- **Status:** Proposed\n"), 2, {}),
            ("missing_step_status", valid.replace("- **Status:** Not started\n", ""), 2, {}),
            ("missing_step_inputs", valid.replace("- **Inputs:** Synthetic source.\n", ""), 2, {}),
            ("empty_step_status", valid.replace("- **Status:** Not started", "- **Status:**"), 1, {}),
            ("misplaced_step", valid.replace("#### E01", "### E01"), 1, {}),
            ("short_step_identity", valid.replace("E01 |", "E1 |"), 1, {}),
            ("missing_step_separator", valid.replace("E01 |", "E01 -"), 1, {}),
            ("unknown_mapping", valid.replace("- **Mapping:** O01", "- **Mapping:** O99"), 1, {}),
            ("no_work_current", execution("No executable work remains.\n"), 2, {}),
            ("provisional_next_only", execution("No current executable work.\n",
                 "### B02 | Future fictional result\n\n- **Status:** Provisional\n"), 2, {}),
            ("historical_only", execution("No current executable work.\n", historical=
                 "### B03 | Historical fictional result\n\n#### E03 | Historical fictional Step\n"), 2, {}),
            ("valid_current_provisional_next", execution(BATCH + "\n" + STEP,
                 "### B02 | Future fictional result\n\n- **Status:** Provisional\n"), 0, {}),
            ("valid_current_history", execution(BATCH + "\n" + STEP, historical=
                 "### B03 | Historical fictional result\n\n#### E03 | Historical fictional Step\n"), 0, {}),
            ("fenced_lookalikes", valid + "\n```markdown\n### B99\n#### E99suffix\n# Execution Plan\n```\n", 0, {}),
        ]
        path = fixture / "03-execution/execution-plan.md"
        path.parent.mkdir()
        rows = []
        for name, content, expected, mappings in cases:
            if content is not None:
                path.write_text(content, encoding="utf-8")
            before = files(fixture)
            result = preflight.check(fixture, mappings)
            arguments = [sys.executable, "-B", str(SCRIPTS / "task/check.py"), str(fixture)]
            for key, value in mappings.items():
                arguments.extend(("--" + key + "-path", value))
            cli = subprocess.run(arguments, capture_output=True, env=environment)
            assert not cli.stderr, f"Unexpected CLI stderr in {name}"
            receipt = json.loads(cli.stdout)
            assert result == receipt, f"API/CLI receipt mismatch in {name}"
            assert cli.returncode == result["exit_code"] == expected, f"Unexpected classification in {name}"
            assert files(fixture) == before, f"Preflight changed fixture bytes in {name}"

            coverage = None
            if content is not None:
                try:
                    coverage = task_records.execution_plan(fixture, "read")["coverage"]
                    record_exit = 0
                except storage.RecordError:
                    record_exit = 1
                record_cli = subprocess.run([sys.executable, "-B", str(SCRIPTS / "execution-plan/section.py"),
                                             str(fixture), "read"], capture_output=True, env=environment)
                assert record_cli.returncode == record_exit and not record_cli.stderr, f"Plan CLI mismatch in {name}"
                record_receipt = json.loads(record_cli.stdout)
                if coverage is not None:
                    assert record_receipt["coverage"] == coverage, f"Plan API/CLI coverage mismatch in {name}"
                assert files(fixture) == before, f"Plan read changed fixture bytes in {name}"

            row = {"case": name, "status": result["status"], "exit_code": result["exit_code"],
                   "findings": result["findings"], "unsupported": result["unsupported"],
                   "conditional_absent": [item["artifact"] for item in result["checked"]
                                          if item["state"] == "conditional_absent"],
                   "api_cli_agree": True, "fixture_bytes_unchanged": True}
            if coverage is not None:
                row.update(batches=[item["id"] for item in coverage["batches"]],
                           steps=[item["id"] for item in coverage["steps"]],
                           missing_current_structure=coverage["missing_current_structure"])
            else:
                row["execution_coverage"] = "absent or invalid; not claimed as checked"
            rows.append(row)

        by_name = {row["case"]: row for row in rows}
        for name in ("current_without_step", "bare_step", "malformed_step_suffix"):
            assert by_name[name]["steps"] == [] and by_name[name]["missing_current_structure"] == []
            assert by_name[name]["findings"] == [] and by_name[name]["unsupported"] == []
        assert by_name["missing_step_status"]["missing_current_structure"] == ["E01/Status"]
        assert by_name["fenced_lookalikes"]["batches"] == ["B01"]
        assert by_name["fenced_lookalikes"]["steps"] == ["E01"]
        identities = {relative: hashlib.sha256((SCRIPTS / relative).read_bytes()).hexdigest()
                      for relative in ("common/task_records.py", "common/preflight.py",
                                       "common/markdown.py", "task/check.py", "execution-plan/section.py")}
        print(json.dumps({"round": "B07-planning-r01", "snapshot": SNAPSHOT,
                          "source_sha256": identities, "cases": rows,
                          "limits": "Pre-correction Planning premises only; reproductions are not finding closure, full regression, full audit, semantic authority or installed-client behavior."},
                         indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
