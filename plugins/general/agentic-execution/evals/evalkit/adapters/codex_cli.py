"""Codex CLI route (non-interactive ``codex exec``): thin adapter over the legacy, preserved ``capture.py``.

The CLI route stays available for focused capability probes. The command line is built by the legacy
module so existing evaluations keep identical behaviour; nothing is executed here.
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

_LEGACY = Path(__file__).resolve().parents[2] / "capture.py"


def _legacy():
    spec = importlib.util.spec_from_file_location("ae_legacy_capture", _LEGACY)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)  # module defines functions only; main() runs under __main__ guard
    return mod


def command(model: str, effort: str) -> list[str]:
    return _legacy().command("codex", model, effort)


def trial_command(trial: Path) -> list[str]:
    """Documented live invocation of the preserved capture script for a prepared trial (never executed here)."""
    return ["python3", str(Path(trial) / "capture.py"), "--model", "<model>", "--effort", "<effort>", "--execute-isolated"]
