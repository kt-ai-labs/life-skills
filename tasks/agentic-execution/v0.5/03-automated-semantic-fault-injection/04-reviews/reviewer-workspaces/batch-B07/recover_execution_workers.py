"""New-attempt synthetic cleanup checks; no native/model/Git execution."""

import hashlib
import importlib
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest

import probe_execution_boundaries as probe


PRIVATE = probe.PRIVATE.with_name("execution-workers02")
OUT = Path(__file__).with_name("execution-workers02.json")


def main():
    PRIVATE.mkdir(mode=0o700)
    tempfile.tempdir = str(PRIVATE)
    os.environ["TMPDIR"] = str(PRIVATE)
    sys.path.insert(0, str(probe.EVALS))
    probe.PRIVATE = PRIVATE
    native_tests = importlib.import_module("tests.test_native_inactivity")
    report = {
        "snapshot": "e1576d1cc1a241c4ee147e422af688237773ea31",
        "scope": "Model-free current-source synthetic workers/helpers only; process-status access restored; no native/model/Git execution",
        "blocked_input_error": probe.blocked_input_error(native_tests),
    }
    log = PRIVATE / "worker-tests.txt"
    names = (
        "tests.test_native_inactivity.CaptureBoundaryTests",
        "tests.test_native_inactivity.OwnedHelperTests",
    )
    with log.open("x", encoding="utf-8") as stream:
        suite = unittest.TestLoader().loadTestsFromNames(names)
        result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
    report["selected_tests"] = {
        "classes": names,
        "ran": result.testsRun,
        "failures": len(result.failures),
        "errors": len(result.errors),
        "skips": result.skipped,
        "passed": result.wasSuccessful(),
        "output_sha256": hashlib.sha256(log.read_bytes()).hexdigest(),
        "output": "private-evidence/reviewer-workspaces/batch-B07/execution-workers02/worker-tests.txt",
    }
    with OUT.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2)
        stream.write("\n")
    print(json.dumps({"output": str(OUT), "sha256": hashlib.sha256(OUT.read_bytes()).hexdigest(), **report}))


if __name__ == "__main__":
    main()
