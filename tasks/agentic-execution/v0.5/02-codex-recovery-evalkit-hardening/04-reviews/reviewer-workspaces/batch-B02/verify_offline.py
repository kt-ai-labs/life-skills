"""Run only inspected offline checks with reviewer-owned temporary storage."""

from contextlib import redirect_stdout
from datetime import datetime, timezone
import importlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

OWN = Path(__file__).resolve().parent
TASK = OWN.parents[2]
REPO = TASK.parents[3]
PRIVATE = TASK / "private-evidence/reviewer-workspaces/batch-B02"
SCRATCH = PRIVATE / "offline-scratch"
SCRATCH.mkdir(exist_ok=True)
for key in ("TMPDIR", "TMP", "TEMP"):
    os.environ[key] = str(SCRATCH)
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
tempfile.tempdir = str(SCRATCH)
sys.path.insert(0, str(TASK / "05-results/evidence"))
import verify_b02

verify_b02.PRIVATE = SCRATCH
sys.path.insert(0, str(REPO / "plugins/general/agentic-execution/codex"))


def main():
    results = {"time": datetime.now(timezone.utc).isoformat(), "temporary_root": str(SCRATCH)}
    for name in ("test_b02", "test_adapter"):
        module = importlib.import_module(name)
        suite = unittest.defaultTestLoader.loadTestsFromModule(module)
        with (PRIVATE / (name + ".log")).open("w") as stream:
            result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
        results[name] = {"tests": result.testsRun, "passed": result.wasSuccessful(),
                         "failures": len(result.failures), "errors": len(result.errors)}
    layout = importlib.import_module("verify_layout")
    capture = io.StringIO()
    with redirect_stdout(capture):
        layout.main()
    results["layout"] = json.loads(capture.getvalue())
    command = ["git", "diff", "--check", "--", str(TASK.relative_to(REPO))]
    checked = subprocess.run(command, cwd=REPO, capture_output=True, text=True)
    results["whitespace"] = {"exit": checked.returncode, "stdout": checked.stdout, "stderr": checked.stderr}
    (PRIVATE / "offline-checks.json").write_text(json.dumps(results, indent=2) + "\n")
    print(json.dumps(results, indent=2))
    return 0 if all(results[name]["passed"] for name in ("test_b02", "test_adapter")) and not checked.returncode else 1


if __name__ == "__main__":
    raise SystemExit(main())
