"""Independent corrected-source B07 boundaries; fictional fixtures stay assigned."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from verify_execution_r01 import (
    COMPANION, ROOT, SNAPSHOT, SOURCE, TASK, WORKSPACE,
    blob, companion_check, digest, git, verify_tree,
)


SCRIPTS = ROOT / SOURCE / "scripts"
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
    result = "# Execution Plan\n\n## Current Batch\n\n" + current
    result += "\n## Next Batch\n\n" + next_content
    if historical:
        result += "\n## Historical Batches\n\n" + historical
    return result + "\n## Remaining Overview\n\nLater obligations.\n"


def files(root):
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob("*") if p.is_file()}


def run(arguments, environment, content=None):
    result = subprocess.run([sys.executable, "-B", *map(str, arguments)], input=content,
                            cwd=ROOT, env=environment, capture_output=True, timeout=60)
    assert not result.stderr, "Unexpected production CLI stderr"
    return result.returncode, json.loads(result.stdout)


def main():
    assert git("rev-parse", "HEAD").decode().strip() == SNAPSHOT, "Submitted HEAD changed"
    companion_check()
    candidate = verify_tree(SNAPSHOT, SOURCE, SOURCE)
    rows, rejected_sets = [], []
    with tempfile.TemporaryDirectory(prefix="execution-boundary-r01-", dir=ROOT / COMPANION) as directory:
        root = Path(directory) / "fictional"
        root.mkdir()
        sys.dont_write_bytecode = True
        sys.pycache_prefix = str(Path(directory) / "fresh-bytecode")
        sys.path.insert(0, str(SCRIPTS))
        from common import documents, preflight, profiles, records, storage, task_records
        from common.markdown import Markdown

        environment = dict(os.environ, TMPDIR=directory, PYTHONDONTWRITEBYTECODE="1",
                           PYTHONPYCACHEPREFIX=sys.pycache_prefix, NODE_DISABLE_COMPILE_CACHE="1")
        for kind in ("brief", "plan"):
            documents.initialize(root, kind, "fictional", "Fictional", checkpointing="git")
        (root / "01-task/request.md").write_text("# Request\n", encoding="utf-8")
        for kind in ("human", "agentic"):
            records.initialize(root, kind)
        records.initialize(root, "ledger", "- **Phase:** Definition\n- **Focus:** Fictional\n- **Next:** Review\n")

        def section(kind, name, text):
            unit = documents.section(root, kind, "read", [name])["record"]
            documents.section(root, kind, "set", [name], text, expected_version=unit["version"])

        section("brief", "framing", "Fictional problem.")
        section("brief", "Intended Outcome", "Fictional result.")
        section("plan", "Overall strategy", "Synthetic strategy.")
        profile_text = "Synthetic configuration; authority not evaluated.\n\n" + "\n".join(
            f"- **{role}:** Synthetic role.\n  - Codex: Sol Max\n"
            for role in dict.fromkeys(profiles.GATES.values()))
        section("plan", "Reviewer Profiles", profile_text)
        for kind, content in (("brief", BRIEF), ("plan", PLAN)):
            documents.objective(root, kind, "add", *(["O01"] if kind == "plan" else []),
                                title="Result" if kind == "brief" else None, content=content)
            section(kind, "References", "### Authoritative\n\nSynthetic source.\n\n### Context\n\nSynthetic context.\n")

        valid = execution(BATCH + "\n" + STEP)
        history = (BATCH + "\n" + STEP).replace("B01", "B03").replace("E01", "E03")
        cases = [
            ("default_execution_absent", None, 0, None, {}),
            ("explicit_execution_absent", None, 2, "selected artifact is absent", {"execution": "alternate.md"}),
            ("explicit_valid_mapping", valid, 0, None, {"execution": "alternate.md"}),
            ("valid_current", valid, 0, None, {}),
            ("current_without_step", execution(BATCH), 2, "B01/Step identity", {}),
            ("current_without_step_next_has_step", execution(BATCH, history), 2, "B01/Step identity", {}),
            ("current_without_step_fenced_step", execution(BATCH + "\n```markdown\n" + STEP + "```\n"),
             2, "B01/Step identity", {}),
            ("no_work_current", execution("No executable work remains.\n"), 2, "Current Batch/identity", {}),
            ("no_work_without_horizons", "# Execution Plan\n\nNo executable work remains.\n", 2,
             "Current Batch/identity", {}),
            ("provisional_next_only", "# Execution Plan\n\n## Next Batch\n\n### B02 | Provisional\n", 2,
             "Current Batch/identity", {}),
            ("historical_only", "# Execution Plan\n\n## Historical Batches\n\n" + history, 2,
             "Current Batch/identity", {}),
            ("valid_current_provisional_next", execution(BATCH + "\n" + STEP, "### B02 | Provisional\n"), 0, None, {}),
            ("valid_current_history", execution(BATCH + "\n" + STEP, historical=history), 0, None, {}),
            ("fenced_malformed_lookalikes", valid + "\n```markdown\n### B01suffix\n#### E01\n# Other\n```\n", 0, None, {}),
            ("tilde_fenced_malformed_lookalikes", valid + "\n~~~markdown\n### B01\n#### E01suffix\n~~~\n", 0, None, {}),
            ("missing_batch_status", valid.replace("- **Status:** Proposed\n", ""), 2, "B01/Status", {}),
            ("missing_step_status", valid.replace("- **Status:** Not started\n", ""), 2, "E01/Status", {}),
            ("empty_batch_status", valid.replace("- **Status:** Proposed", "- **Status:**"), 1, "nonempty", {}),
            ("empty_step_status", valid.replace("- **Status:** Not started", "- **Status:**"), 1, "nonempty", {}),
            ("duplicate_step_status", valid.replace("- **Status:** Not started", "- **Status:** Not started\n- **Status:** Pending"),
             1, "duplicate metadata field", {}),
            ("misplaced_step", valid.replace("#### E01", "### E01"), 1, "misplaced Step", {}),
            ("step_without_batch", execution(STEP), 1, "misplaced Step", {}),
            ("misplaced_batch", valid.replace("### B01", "#### B01"), 1, "misplaced batch", {}),
            ("duplicate_step", execution(BATCH + "\n" + STEP + "\n" + STEP), 1, "misplaced Step", {}),
            ("duplicate_batch", execution(BATCH + "\n" + STEP + "\n" + BATCH), 1, "misplaced batch", {}),
            ("multiple_current_batches", execution(BATCH + "\n" + STEP + "\n### B02 | Second\n"), 1,
             "more than one Current Batch", {}),
            ("batch_outside_region", valid + "\n## Unrelated\n\n### B03 | Misplaced\n", 1, "outside its region", {}),
            ("unknown_step_mapping", valid.replace("- **Mapping:** O01", "- **Mapping:** O99"), 1, "O99", {}),
            ("unknown_batch_objective", valid.replace("- **Objectives:** O01", "- **Objectives:** O99"), 1, "O99", {}),
            ("empty_present_plan", "", 1, "unterminated Markdown", {}),
            ("missing_final_newline", valid.rstrip("\n"), 1, "unterminated Markdown", {}),
            ("unclosed_fence", valid + "\n```markdown\n#### E01\n", 1, "unclosed fenced code", {}),
            ("deeper_than_six", valid + "\n####### E02 | Unsupported\n", 1, "deeper than six", {}),
            ("nonidentity_subheading", valid + "\n##### Evidence Notes\n\nFictional note.\n", 0, None, {}),
        ]
        for field, value in (("Inputs", "Synthetic source."), ("Action", "Inspect fictional result."),
                             ("Completion", "Result identified."), ("Evidence", "Synthetic receipt."), ("Mapping", "O01")):
            cases.append(("missing_step_" + field.lower(), valid.replace(f"- **{field}:** {value}\n", ""),
                          2, "E01/" + field, {}))
        for prefix, title in (("B", "Fictional result"), ("E", "Produce fictional result")):
            for suffix, malformed in (("bare", prefix + "01"), ("suffix", prefix + "01suffix"),
                                      ("tight_pipe", prefix + "01|Title"), ("empty_title", prefix + "01 |"),
                                      ("short", prefix + "1 | Title"), ("zero", prefix + "00 | Title"),
                                      ("noncanonical_padding", prefix + "001 | Title"),
                                      ("wrong_separator", prefix + "01 - Title")):
                cases.append(("malformed_" + prefix + "_" + suffix,
                              valid.replace(prefix + "01 | " + title, malformed), 1, "invalid " + prefix + " identity", {}))

        execution_path = root / "03-execution/execution-plan.md"
        execution_path.parent.mkdir()
        alternate = root / "alternate.md"
        for newline in ("LF", "CRLF"):
            for name, content, expected, reason, mappings in cases:
                for path in (execution_path, alternate):
                    if path.exists():
                        path.unlink()
                path = root / mappings.get("execution", "03-execution/execution-plan.md")
                if content is not None:
                    data = content.encode()
                    path.write_bytes(data.replace(b"\n", b"\r\n") if newline == "CRLF" else data)
                before = files(root)
                result = preflight.check(root, mappings)
                arguments = [SCRIPTS / "task/check.py", root]
                for key, value in mappings.items():
                    arguments.extend(("--" + key + "-path", value))
                cli_code, cli_result = run(arguments, environment)
                assert result == cli_result and cli_code == result["exit_code"] == expected, name
                if reason:
                    assert reason in str(result["findings"]), name
                assert files(root) == before, "Preflight changed fixture bytes: " + name
                assert "semantic completeness" in result["not_evaluated"] and "authority and consent" in result["not_evaluated"]

                coverage, api_error = None, None
                try:
                    read = task_records.execution_plan(root, "read", override=mappings.get("execution"))
                    coverage = read["coverage"]
                except (storage.RecordError, FileNotFoundError) as error:
                    api_error = type(error).__name__
                arguments = [SCRIPTS / "execution-plan/section.py", root, "read"]
                if "execution" in mappings:
                    arguments.extend(("--path", mappings["execution"]))
                plan_code, plan_result = run(arguments, environment)
                assert plan_code == (1 if api_error else 0), "Plan API/CLI exit differs: " + name
                if coverage is not None:
                    assert read == plan_result, "Plan API/CLI receipt differs: " + name
                    assert all(coverage[field] == "not_evaluated" for field in
                               ("authority", "semantic_completeness", "review_acceptance"))
                assert files(root) == before and not (root / ".git").exists(), "Plan read changed fixture: " + name
                row = {"case": name, "newlines": newline, "preflight_status": result["status"], "preflight_exit": cli_code,
                       "plan_read_exit": plan_code, "api_cli_agree": True, "all_fixture_bytes_unchanged": True,
                       "findings": result["findings"], "unsupported": result["unsupported"],
                       "conditional_absent": [item["artifact"] for item in result["checked"] if item["state"] == "conditional_absent"]}
                if coverage is not None:
                    row.update(batches=[item["id"] for item in coverage["batches"]],
                               steps=[item["id"] for item in coverage["steps"]],
                               missing_current_structure=coverage["missing_current_structure"])
                else:
                    row["plan_api_error_type"] = api_error
                rows.append(row)

            execution_path.write_bytes(valid.encode().replace(b"\n", b"\r\n") if newline == "CRLF" else valid.encode())
            token = task_records.execution_plan(root, "read", "Current Batch")["record"]["version"]
            no_op = BATCH + "\n" + STEP
            variants = (("malformed_candidate", no_op.replace("E01 | Produce fictional result", "E01suffix"), token),
                        ("duplicate_candidate", no_op + "\n" + STEP, token),
                        ("peer_boundary_candidate", "# Injected root\n", token),
                        ("stale_token", no_op.replace("Not started", "Performed"), "0" * 64))
            for name, content, basis in variants:
                before = files(root)
                try:
                    task_records.execution_plan(root, "set", "Current Batch", content, basis)
                except storage.RecordError:
                    pass
                else:
                    raise AssertionError("Invalid candidate unexpectedly accepted")
                code, receipt = run([SCRIPTS / "execution-plan/section.py", root, "set", "Current Batch",
                                     "--expected-version", basis], environment, content.encode())
                assert code == 1 and receipt["error"]["write_state"] == "not_written", name
                assert files(root) == before, "Rejected set changed fixture bytes: " + name
                rejected_sets.append({"case": name, "newlines": newline, "api_cli_reject": True,
                                      "cli_exit": code, "write_state": "not_written", "all_fixture_bytes_unchanged": True})

            before = files(root)
            result = task_records.execution_plan(root, "set", "Current Batch", no_op, token)
            code, receipt = run([SCRIPTS / "execution-plan/section.py", root, "set", "Current Batch",
                                 "--expected-version", token], environment, no_op.encode())
            assert result == receipt and code == 0 and result["status"] == "unchanged"
            assert files(root) == before, "No-op changed fixture bytes"
            rejected_sets.append({"case": "valid_no_op", "newlines": newline, "api_cli_agree": True,
                                  "cli_exit": code, "status": "unchanged", "all_fixture_bytes_unchanged": True})

        by_case = {(row["case"], row["newlines"]): row for row in rows}
        for newline in ("LF", "CRLF"):
            assert by_case["current_without_step", newline]["missing_current_structure"] == ["B01/Step identity"]
            assert by_case["current_without_step_next_has_step", newline]["missing_current_structure"] == ["B01/Step identity"]
            assert by_case["current_without_step_fenced_step", newline]["steps"] == []
            for name in ("no_work_current", "no_work_without_horizons", "provisional_next_only", "historical_only"):
                assert by_case[name, newline]["preflight_status"] == "partial"
                assert by_case[name, newline]["missing_current_structure"] == ["Current Batch/identity"]
            for name in ("fenced_malformed_lookalikes", "tilde_fenced_malformed_lookalikes"):
                assert by_case[name, newline]["batches"] == ["B01"] and by_case[name, newline]["steps"] == ["E01"]
            assert "execution" in by_case["default_execution_absent", newline]["conditional_absent"]

        discovery = (ROOT / SOURCE / "references/discovery.md").read_bytes()
        doc = Markdown(discovery)
        owner = doc.content(doc.section("Each Assignment", 2))
        instruction = "Title new reports `# DNN | Meaningful title`; use the same ID/title pair in queue presentations. Preserve historical identities and reports."
        assert instruction in owner and discovery.decode().count(instruction) == 1, "Discovery owner cue missing or duplicated"
        source_hashes = {name: digest((SCRIPTS / name).read_bytes()) for name in
                         ("common/task_records.py", "common/preflight.py", "common/markdown.py", "common/documents.py",
                          "task/check.py", "execution-plan/section.py")}

    assert verify_tree(SNAPSHOT, SOURCE, SOURCE) == candidate, "Boundary checks changed canonical source"
    result = {"round": "B07-execution-r01", "snapshot": SNAPSHOT, "candidate_tree": candidate["tree"],
              "source_sha256": source_hashes, "read_cases": rows, "set_cases": rejected_sets,
              "discovery": {"owner": "references/discovery.md / Each Assignment", "cue_sha256": digest(discovery),
                            "new_report_and_matching_queue_titles": True, "historical_exclusion_explicit": True},
              "canonical_unchanged": True,
              "limits": "Synthetic production API/CLI and owning-source evidence only; not semantic no-work certification, actor adherence, installed-client behavior, full independent regression, complete B06 audit or empirical evaluation"}
    content = (json.dumps(result, indent=2, sort_keys=True) + "\n").encode()
    path = ROOT / WORKSPACE / "boundary-results-r01.json"
    with path.open("xb") as destination:
        destination.write(content)
    assert path.read_bytes() == content
    print(json.dumps({"round": result["round"], "snapshot": SNAPSHOT, "read_cases": len(rows),
                      "set_cases": len(rejected_sets), "all_api_cli_agree": True, "all_fixture_bytes_unchanged": True,
                      "source_sha256": source_hashes, "discovery": result["discovery"], "canonical_unchanged": True,
                      "artifact": (WORKSPACE / path.name).as_posix(), "sha256": digest(content), "limits": result["limits"]},
                     indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
