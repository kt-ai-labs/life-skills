"""Run reviewed Git-free regressions, with raw output only in own private storage."""

import json
import os
from pathlib import Path
import subprocess
import sys


REPO = Path(__file__).resolve().parents[7]
TASK = REPO / "tasks/agentic-execution/v0.5/03-automated-semantic-fault-injection"
PLUGIN = REPO / "plugins/general/agentic-execution"
PRIVATE = TASK / "private-evidence/reviewer-workspaces/batch-B04-reviewer-02"
SKILL = PLUGIN / "skills/agentic-execution"
FILTERED_SUITE = """
import sys, unittest
loader = unittest.TestLoader()
suite = loader.discover(sys.argv[1], pattern='test_*.py')
def cases(group):
    for item in group:
        if isinstance(item, unittest.TestSuite):
            yield from cases(item)
        else:
            yield item
selected = unittest.TestSuite(t for t in cases(suite) if 'test_checkpointing.' not in t.id())
result = unittest.TextTestRunner(verbosity=2).run(selected)
sys.exit(not result.wasSuccessful())
"""
REVIEWER_FIXTURE_SUITE = """
import os, pathlib, tempfile, unittest
from unittest.mock import patch
import test_reviewer_cli as tests
factory = tempfile.TemporaryDirectory
def confined(*args, **kwargs):
    expected = tests.cli.TASK / 'private-evidence/execution-workspaces/B04'
    if kwargs.get('dir') != expected:
        raise RuntimeError('Unexpected temporary fixture mapping')
    kwargs['dir'] = pathlib.Path(os.environ['TMPDIR'])
    return factory(*args, **kwargs)
with patch.object(tests.tempfile, 'TemporaryDirectory', confined):
    suite = unittest.defaultTestLoader.loadTestsFromModule(tests)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
sys_exit = __import__('sys').exit
sys_exit(not result.wasSuccessful())
"""


def source_bytes():
    return {path: path.read_bytes() for root in (SKILL, PLUGIN / "evals", PLUGIN / "codex")
            for path in root.rglob("*") if path.is_file() and "__pycache__" not in path.parts
            and path.suffix not in (".pyc", ".pyo")}


def main():
    before = source_bytes()
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "TMPDIR": str(PRIVATE), "HOME": str(PRIVATE)}
    attempts = (
        ("skill-git-free", [sys.executable, "-B", "-c", FILTERED_SUITE, str(SKILL / "tests")], PLUGIN),
        ("semantic-model-free", [sys.executable, "-B", "-m", "unittest", "tests.test_semantic_fault", "-v"], PLUGIN / "evals"),
        ("reviewer-helper-model-free", [sys.executable, "-B", "-m", "unittest", "test_reviewer_cli", "-v"], TASK / "03-execution"),
    )
    helper_only = sys.argv[1:] == ["--helper-fixture-only"]
    probes_only = sys.argv[1:] == ["--probes-only"]
    if sys.argv[1:] and not (helper_only or probes_only):
        raise ValueError("Only --helper-fixture-only and --probes-only are supported")
    if helper_only:
        attempts = (("reviewer-helper-confined-fixture", [sys.executable, "-B", "-c", REVIEWER_FIXTURE_SUITE],
                     TASK / "03-execution"),)
    elif probes_only:
        workspace = Path(__file__).resolve().parent
        attempts = (("controller-probes", [sys.executable, "-B", str(workspace / "probe_controller.py")], REPO),
                    ("boundary-probes", [sys.executable, "-B", str(workspace / "probe_boundaries.py")], REPO))
    results = []
    for name, command, cwd in attempts:
        output = PRIVATE / (name + ".txt")
        with output.open("xb") as stream:
            result = subprocess.run(command, cwd=cwd, env=env, capture_output=True, timeout=180)
            stream.write(result.stdout + result.stderr)
        summary = [line for line in (result.stdout + result.stderr).decode("utf-8", errors="replace").splitlines()
                   if line.startswith(("Ran ", "OK", "FAILED"))]
        results.append({"name": name, "command": command, "cwd": str(cwd),
                        "exit": result.returncode, "summary": summary})
    unchanged = before == source_bytes()
    report = {"results": results, "sources_unchanged": unchanged,
              "excluded": "Git-mutating checkpoint fixtures; no native/model/replay or full EvalKit invocation"}
    report_name = ("helper-fixture-checks.json" if helper_only else
                   "probe-checks.json" if probes_only else "independent-checks.json")
    with (PRIVATE / report_name).open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2)
        stream.write("\n")
    print(json.dumps(report))
    return int(not unchanged or any(result["exit"] for result in results))


if __name__ == "__main__":
    sys.exit(main())
