"""Synthetic production document boundary checks for B06 Execution r02.

Run from the repository root with the existing interpreter and -B. All fixture
files are confined by instruction to the assigned ignored companion. This is
mechanical regression evidence, not agent behavior or semantic acceptance.
"""

import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[7]
TASK = ROOT / "tasks/agentic-execution/v0.5/01-simplify-verified-outcomes"
SOURCE = ROOT / "plugins/general/agentic-execution/skills/agentic-execution"
PRIVATE = TASK / "private-evidence/reviewer-workspaces/batch-B06"
sys.path.insert(0, str(SOURCE / "scripts"))
sys.path.insert(0, str(SOURCE / "tests"))

from common import documents, preflight, records, storage
from test_document_cli import BRIEF, PLAN
from test_profiles import DEFAULTS


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    assert PRIVATE.is_dir() and not PRIVATE.is_symlink()
    subprocess.run(["git", "check-ignore", "-q", "--no-index", str(PRIVATE / "fictional.tmp")],
                   cwd=ROOT, check=True)
    indexed = subprocess.run(["git", "ls-files", "--", str(PRIVATE)], cwd=ROOT,
                             capture_output=True, check=True)
    assert not indexed.stdout
    staged = subprocess.run(["git", "diff", "--cached", "--name-only", "--", str(PRIVATE)],
                            cwd=ROOT, capture_output=True, check=True)
    assert not staged.stdout
    sources = {
        path.relative_to(ROOT).as_posix(): sha(path.read_bytes())
        for path in (SOURCE / "scripts/common/documents.py",
                     SOURCE / "scripts/common/preflight.py",
                     SOURCE / "scripts/common/markdown.py",
                     SOURCE / "scripts/task/check.py",
                     SOURCE / "scripts/brief/section.py",
                     SOURCE / "scripts/plan/section.py",
                     SOURCE / "tests/test_document_cli.py",
                     SOURCE / "tests/test_profiles.py")
    }
    results = []
    with tempfile.TemporaryDirectory(dir=PRIVATE, prefix="document-boundary-r02-") as directory:
        root = Path(directory)
        for kind in ("brief", "plan"):
            documents.initialize(root, kind, "fictional", "Fictional", checkpointing="git")
        for kind, name, content in (
            ("brief", "framing", "Fictional problem.\n"),
            ("brief", "Intended Outcome", "Fictional verified result.\n"),
            ("plan", "Overall strategy", "Verify the fictional result.\n"),
            ("plan", "Reviewer Profiles", DEFAULTS),
            ("brief", "References", "### Authoritative\n\nSynthetic input.\n\n### Context\n\nSynthetic context.\n"),
            ("plan", "References", "### Authoritative\n\nSynthetic input.\n\n### Context\n\nSynthetic context.\n"),
        ):
            unit = documents.section(root, kind, "read", [name])["record"]
            documents.section(root, kind, "set", [name], content, unit["version"])
        documents.objective(root, "brief", "add", title="Result", content=BRIEF)
        documents.objective(root, "plan", "add", "O01", content=PLAN)
        (root / "01-task/request.md").write_bytes(b"# Request\n")
        records.initialize(root, "human")
        records.initialize(root, "agentic")
        records.initialize(root, "ledger", "- **Phase:** Definition\n- **Focus:** Fictional\n- **Next:** Review\n")
        assert preflight.check(root)["exit_code"] == 0
        baseline = {path: path.read_bytes() for path in root.rglob("*") if path.is_file()}
        cases = (
            ("bare_objective", "brief", "### O02\n\n" + BRIEF, False),
            ("suffix_objective", "brief", "### O02suffix\n\n" + BRIEF, False),
            ("bare_group", "brief", "### G01\n\nFictional Group.\n", False),
            ("suffix_group", "brief", "### G01suffix\n\nFictional Group.\n", False),
            ("bare_tool", "plan", "### TS001\n\nFictional tool.\n", False),
            ("suffix_tool", "plan", "### TS001suffix\n\nFictional tool.\n", False),
            ("canonical_misplaced_objective", "brief", "### O02 | Second\n\n" + BRIEF, True),
            ("canonical_misplaced_group", "brief", "### G01 | Group\n\nFictional.\n", True),
            ("canonical_misplaced_tool", "plan", "### TS001 | Tool\n\nFictional.\n", True),
            ("ordinary_heading", "brief", "### Notes for O02\n\nFictional detail.\n", False),
            ("fenced_reserved_headings", "brief", "```markdown\n### O02\n### G01suffix\n### TS001\n```\n", False),
        )
        for name, kind, content, expected_rejection in cases:
            for path, data in baseline.items():
                path.write_bytes(data)
            before = {path: path.read_bytes() for path in baseline}
            try:
                receipt = documents.section(root, kind, "set", ["Notes"], content)
                outcome = {"operation": "persisted", "status": receipt["status"],
                           "coverage": receipt["coverage"]}
            except storage.RecordError as error:
                assert expected_rejection, (name, str(error))
                assert before == {path: path.read_bytes() for path in baseline}
                results.append({"case": name, "kind": kind, "operation": "rejected",
                                "code": error.code, "write_state": error.write_state,
                                "reason": str(error), "unchanged": True})
                continue
            assert not expected_rejection, name
            after = {path: path.read_bytes() for path in baseline}
            actual = preflight.check(root)
            process = subprocess.run([sys.executable, "-B", str(SOURCE / "scripts/task/check.py"),
                                      str(root)], capture_output=True, check=False)
            assert not process.stderr
            public = json.loads(process.stdout)
            assert public == actual and process.returncode == actual["exit_code"]
            assert after == {path: path.read_bytes() for path in baseline}
            assert actual["exit_code"] == 0 and not actual["findings"] and not actual["unsupported"]
            data = (root / f"01-task/task-{kind}.md").read_bytes()
            _, _, objectives, tools, _ = documents.parse(data, kind)
            results.append({"case": name, "kind": kind, **outcome,
                            "preflight_status": actual["status"], "public_cli_exit": process.returncode,
                            "findings": actual["findings"], "unsupported": actual["unsupported"],
                            "inventoried_objectives": list(objectives), "inventoried_tools": list(tools),
                            "read_checks_unchanged": True})
    assert all((ROOT / path).read_bytes() and sha((ROOT / path).read_bytes()) == value
               for path, value in sources.items())
    print(json.dumps({"round": "B06-execution-r02",
                      "snapshot": "408a6fe1a1f5049f1ecad319cd96bd29fb46792d",
                      "method": "Existing document set/parse/coverage and production preflight API/public CLI; synthetic inputs only.",
                      "source_sha256": sources, "results": results,
                      "limits": "No candidate mutation, Git mutation, regression-suite rerun, agent evaluation or authority/runtime certificate."},
                     indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
