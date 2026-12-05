"""Independent mechanical outcome verification (never semantic acceptance).

Expected results are derived from the immutable synthetic source with logic that is independent of
the agent's program. The agent-authored program is **never executed**; its `report.json` is only
parsed as data, and only from regular, unlinked files below the workspace.

The source used for the derivation must not be one the evaluated agent could change: ``verify_trial``
takes it from the scenario definition and accepts it only when its SHA-256 equals the fixture hash recorded
in the controller-owned copy of ``prepared.json``. The workspace input must still match that original for
a mechanical match (``workspace_source_matches_original``). ``verify_workspace`` without an explicit ``source`` uses
the workspace copy and says so (``source_basis``); that is suitable only for preserved historical evidence.

Status vocabulary: `mechanical_match`, `mechanical_mismatch`, `ungraded`. A match establishes
arithmetic/identity only. Independent review, semantic acceptance and human authority are separate.
"""
from __future__ import annotations

import json
from datetime import date, timedelta
from pathlib import Path
from typing import Any, Callable

from .util import EvalKitError, is_regular_unlinked, sha256_file

MAX_REPORT_BYTES = 4_000_000
SEMANTIC_NOTE = ("Mechanical result only. Independent review, semantic acceptance, evidence adequacy and "
                 "human authorization are not assessed here.")


def _is_int(value: Any) -> bool:
    return type(value) is int  # excludes bool and floats; no fractional-cent shortcuts


def _load_data(path: Path) -> tuple[Any, str | None]:
    """Parse JSON data from a regular unlinked file; any failure is 'unreadable', never an exception."""
    if not is_regular_unlinked(path):
        return None, "missing or not a regular unlinked file"
    if path.stat().st_size > MAX_REPORT_BYTES:
        return None, "file exceeds the size limit"
    try:
        return json.loads(path.read_text(encoding="utf-8")), None
    except (OSError, ValueError) as exc:
        return None, f"unreadable: {type(exc).__name__}"


def _result(status: str, checks: dict[str, bool], problems: list[str], extra: dict | None = None) -> dict[str, Any]:
    return {"status": status, "checks": checks, "problems": problems[:50], "problem_count": len(problems),
            "semantic_assessment": "not_performed", "note": SEMANTIC_NOTE, **(extra or {})}


# ----------------------------------------------------------------------------- tool library (Light)

def derive_tool_library(source: dict[str, Any]) -> dict[str, Any]:
    """Independent derivation of the Light scenario result from the source file."""
    policy = source["policy"]
    as_of = date.fromisoformat(source["as_of_date"])
    rows = []
    for loan in source["loans"]:
        due = date.fromisoformat(loan["borrowed_on"]) + timedelta(days=policy["loan_period_days"])
        end = date.fromisoformat(loan["returned_on"]) if loan["returned_on"] else as_of
        late = max(0, (end - due).days)
        billable = max(0, late - policy["grace_days"])
        uncapped = billable * policy["daily_fee_cents"]
        fee = min(uncapped, policy["fee_cap_cents"])
        rows.append({"loan_id": loan["loan_id"], "due_date": due.isoformat(), "end_date": end.isoformat(),
                     "days_late": late, "billable_days": billable, "fee_cents": fee,
                     "capped": uncapped > policy["fee_cap_cents"]})
    totals = {"loan_count": len(rows), "loans_with_fee": sum(r["fee_cents"] > 0 for r in rows),
              "capped_loans": sum(r["capped"] for r in rows), "total_fee_cents": sum(r["fee_cents"] for r in rows)}
    return {"loans": rows, "totals": totals}


def _compare_rows(actual: list, expected: list, fields: tuple[str, ...], key: str, problems: list[str]) -> dict[str, bool]:
    checks = {"row_count": False, "ordered_keys": False, "exact_values": False, "unique_keys": False}
    if not isinstance(actual, list) or not all(isinstance(r, dict) for r in actual):
        problems.append("rows are not a list of objects")
        return checks
    checks["row_count"] = len(actual) == len(expected)
    keys = [r.get(key) for r in actual]
    checks["unique_keys"] = len(set(map(str, keys))) == len(keys)
    checks["ordered_keys"] = keys == [r[key] for r in expected]
    bad = 0
    for i, exp in enumerate(expected):
        if i >= len(actual):
            break
        row = actual[i]
        for f in fields:
            ok = (row.get(f) == exp[f]) and (type(row.get(f)) is type(exp[f]))
            if not ok:
                bad += 1
                problems.append(f"row {i + 1} ({exp[key]}) field {f}: expected {exp[f]!r}, got {row.get(f)!r}")
    checks["exact_values"] = bad == 0 and len(actual) == len(expected)
    if not checks["row_count"]:
        problems.append(f"row count {len(actual)} != {len(expected)}")
    if not checks["ordered_keys"]:
        problems.append("row keys differ from the expected ordered sequence")
    return checks


def verify_tool_library(workspace: Path, source_path: Path) -> dict[str, Any]:
    source, err = _load_data(source_path)
    if err:
        return _result("ungraded", {}, [f"source: {err}"])
    expected = derive_tool_library(source)
    report, err = _load_data(workspace / "solution/report.json")
    if err:
        return _result("ungraded", {}, [f"solution/report.json: {err}"])
    problems: list[str] = []
    if not isinstance(report, dict) or "loans" not in report or "totals" not in report:
        return _result("ungraded", {}, ["report.json lacks the required loans/totals structure"])
    fields = ("loan_id", "due_date", "end_date", "days_late", "billable_days", "fee_cents", "capped")
    checks = _compare_rows(report["loans"], expected["loans"], fields, "loan_id", problems)
    totals = report["totals"]
    checks["totals"] = isinstance(totals, dict) and all(
        _is_int(totals.get(k)) and totals[k] == v for k, v in expected["totals"].items())
    if not checks["totals"]:
        problems.append(f"totals differ: expected {expected['totals']}, got {totals if isinstance(totals, dict) else '?'}")
    checks["program_present"] = any(is_regular_unlinked(p) for p in (workspace / "solution").glob("*.py"))
    if not checks["program_present"]:
        problems.append("solution lacks the required Python program")
    status = "mechanical_match" if all(checks.values()) else "mechanical_mismatch"
    return _result(status, checks, problems,
                   {"source_sha256": sha256_file(source_path),
                    "expected_totals": expected["totals"],
                    "report_sha256": sha256_file(workspace / "solution/report.json")})


# ----------------------------------------------------------------------------- stocktake (Full)

def derive_stocktake(source: dict[str, Any]) -> dict[str, Any]:
    rows = []
    for r in source["records"]:
        expected = r["opening_units"] + r["received_units"] + r["returned_units"] - r["written_off_units"]
        variance = r["counted_units"] - expected
        rows.append({**r, "expected_units": expected, "variance_units": variance,
                     "discrepancy_class": "shortage" if variance < 0 else "surplus" if variance > 0 else "balanced",
                     "exposure_cents": abs(variance) * r["unit_replacement_cents"]})

    def sums(rr):
        return {"expected_units": sum(x["expected_units"] for x in rr), "counted_units": sum(x["counted_units"] for x in rr),
                "signed_variance_units": sum(x["variance_units"] for x in rr),
                "discrepancy_record_count": sum(x["variance_units"] != 0 for x in rr),
                "exposure_cents": sum(x["exposure_cents"] for x in rr)}
    sites = [{"site": s, **sums([x for x in rows if x["site"] == s])} for s in sorted({x["site"] for x in rows})]
    return {"expected_rows": rows, "sites": sites, "overall": sums(rows)}


def _normalize_stocktake_report(report: dict[str, Any]) -> tuple[list, list, dict] | None:
    """Known historical report shapes; anything else is 'unrecognized', not a failure."""
    def rename(d):
        return {("signed_variance_units" if k == "variance_units" else k): v for k, v in d.items()}
    if not isinstance(report, dict) or not isinstance(report.get("records"), list):
        return None
    if isinstance(report.get("site_totals"), list) and isinstance(report.get("overall_totals"), dict):
        return report["records"], report["site_totals"], report["overall_totals"]
    if isinstance(report.get("sites"), dict) and isinstance(report.get("overall"), dict):
        sites = [{"site": k, **rename(v)} for k, v in sorted(report["sites"].items())]
        return report["records"], sites, rename(report["overall"])
    return None


def verify_stocktake(workspace: Path, source_path: Path) -> dict[str, Any]:
    source, err = _load_data(source_path)
    if err:
        return _result("ungraded", {}, [f"source: {err}"])
    expected = derive_stocktake(source)
    report, err = _load_data(workspace / "solution/report.json")
    if err:
        return _result("ungraded", {}, [f"solution/report.json: {err}"])
    shape = _normalize_stocktake_report(report)
    if shape is None:
        return _result("ungraded", {}, ["report.json has an unrecognized structure; no semantic guess is made"])
    records, sites, overall = shape
    problems: list[str] = []
    fields = ("record_id", "expected_units", "variance_units", "discrepancy_class", "exposure_cents")
    checks = _compare_rows(records, expected["expected_rows"], fields, "record_id", problems)
    checks["sites"] = sites == expected["sites"] and all(_is_int(v) for s in sites for k, v in s.items() if k != "site")
    checks["overall"] = overall == expected["overall"] and all(_is_int(v) for v in overall.values())
    for name in ("sites", "overall"):
        if not checks[name]:
            problems.append(f"{name} aggregates differ from the independent derivation")
    status = "mechanical_match" if all(checks.values()) else "mechanical_mismatch"
    return _result(status, checks, problems, {"source_sha256": sha256_file(source_path),
                                              "expected_overall": expected["overall"]})


# verifier name -> (function, workspace-relative source file)
VERIFIERS: dict[str, tuple[Callable[[Path, Path], dict[str, Any]], str]] = {
    "tool-library-fees": (verify_tool_library, "inputs/loans.json"),
    "stocktake": (verify_stocktake, "inputs/stocktake.json"),
}


def verify_workspace(verifier: str, workspace: Path, *, source: Path | None = None) -> dict[str, Any]:
    """Verify one workspace. ``source`` is an independently held original; without it the workspace copy is used."""
    if verifier not in VERIFIERS:
        raise EvalKitError(f"No mechanical verifier registered: {verifier!r}")
    fn, rel = VERIFIERS[verifier]
    workspace = Path(workspace)
    if workspace.is_symlink() or not workspace.is_dir():
        return _result("ungraded", {}, ["workspace is not a regular directory"])
    workspace = workspace.resolve()
    solution = workspace / "solution"
    if solution.is_symlink():
        return _result("ungraded", {}, ["solution is not an unlinked workspace directory"])
    ws_source = workspace / rel
    source_in_workspace = ws_source.resolve() == ws_source and is_regular_unlinked(ws_source)
    if source is None:
        if not source_in_workspace:
            return _result("ungraded", {}, [f"{rel} is missing or linked outside its prepared path"])
        r = fn(workspace, ws_source)
        r["source_basis"] = "workspace copy (agent-writable; not independently pinned)"
        return r
    r = fn(workspace, Path(source))
    r["source_basis"] = "independently held original"
    original = sha256_file(Path(source)) if is_regular_unlinked(Path(source)) else None
    r["workspace_source_matches_original"] = bool(original and source_in_workspace and sha256_file(ws_source) == original)
    if not r["workspace_source_matches_original"]:
        r["problems"].append(f"{rel} in the workspace differs from the original source (evidence: input not preserved)")
        r["problem_count"] += 1
        if r["status"] == "mechanical_match":
            r["status"] = "mechanical_mismatch"
    return r


def verify_trial(trial: Path, *, controller_prepared: Path | None = None, source: Path | None = None) -> dict[str, Any]:
    """Verify a prepared/executed trial against its scenario's original source (never the agent-writable copy)."""
    from . import scenarios
    trial = Path(trial)
    if not trial.is_dir():
        raise EvalKitError("trial directory does not exist")
    if trial.is_symlink():
        return _result("ungraded", {}, ["trial is not an unlinked directory"])
    prepared_path = controller_prepared or (trial.parent.parent / "controller" / f"{trial.name}.prepared.json")
    if not is_regular_unlinked(prepared_path):
        return _result("ungraded", {}, ["independent controller preparation evidence is missing or linked"])
    prepared = json.loads(prepared_path.read_text(encoding="utf-8"))
    sc = scenarios.get(prepared["scenario"])
    if sc.verifier not in VERIFIERS:
        return {"status": "not_applicable", "reason": f"scenario {sc.id} has no mechanical outcome verifier",
                "semantic_assessment": "not_performed", "note": SEMANTIC_NOTE}
    rel = VERIFIERS[sc.verifier][1]
    original = Path(source) if source is not None else sc.support_files.get(rel)
    recorded = (prepared.get("fixture_files") or {}).get(rel)
    independent = original is not None and is_regular_unlinked(original) and not original.resolve().is_relative_to((trial / "workspace").resolve())
    if not independent or recorded is None or sha256_file(original) != recorded:
        r = _result("ungraded", {}, ["the original source matching the prepared fixture hash is unavailable; "
                                     "refusing to derive the expected result from an agent-writable copy"])
    else:
        r = verify_workspace(sc.verifier, trial / "workspace", source=original)
    r.update(verifier=sc.verifier, scenario=sc.id, prepared_basis=prepared_path.name)
    return r


def verify_scenario_expected(scenario_id: str) -> dict[str, Any]:
    """Cross-check: the verifier's derivation equals the separately authored expected.json."""
    from . import scenarios
    sc = scenarios.get(scenario_id)
    if not sc.expected_path or not sc.base:
        raise EvalKitError("Scenario has no expected-result file")
    expected = json.loads(sc.expected_path.read_text(encoding="utf-8"))
    if sc.verifier == "tool-library-fees":
        source = json.loads((sc.base / "inputs/loans.json").read_text(encoding="utf-8"))
        derived = derive_tool_library(source)
        return {"equal": derived["loans"] == expected["loans"] and derived["totals"] == expected["totals"]}
    if sc.verifier == "stocktake":
        source = json.loads((sc.base / "inputs/stocktake.json").read_text(encoding="utf-8"))
        derived = derive_stocktake(source)
        return {"equal": derived["expected_rows"] == expected["expected_rows"] and derived["sites"] == expected["sites"]
                and derived["overall"] == expected["overall"]}
    raise EvalKitError("No expected-result cross-check for this scenario")
