"""Scoped token accounting with explicit reconciliation (KR03, KR04).

Definitions (from the independent trace research; never changed to fit numbers):

* ``input_tokens`` *includes* ``cached_input_tokens``; nominal uncached input = input - cached. It is
  not a monetary charge.
* ``reasoning_output_tokens`` are *within* ``output_tokens`` where the native flag says so; never added.
* ``token_count`` updates are **cumulative** per native context; repeated updates are never summed.
* Per-response ``token_usage_record`` rows are unique by response id; the complete sum includes the
  compaction responses that the cumulative series omits.
* Parent and child/reviewer contexts are separate scopes. No cross-context total is claimed.
* Unknown is not zero: a record with a missing/invalid field is excluded and reported, never imputed.
"""
from __future__ import annotations

from collections import Counter
from typing import Any, Iterable

FIELDS = ("input_tokens", "cached_input_tokens", "cache_write_input_tokens", "output_tokens",
          "reasoning_output_tokens", "total_tokens")
DERIVED = ("nominal_uncached_input",)


def counters(value: Any) -> dict[str, int] | None:
    """Strictly validated counter dict, or None when any required field is missing/invalid."""
    if not isinstance(value, dict):
        return None
    out = {}
    for k in FIELDS:
        v = value.get(k)
        if type(v) is not int or v < 0:
            return None
        out[k] = v
    if out["cached_input_tokens"] > out["input_tokens"]:
        return None
    out["nominal_uncached_input"] = out["input_tokens"] - out["cached_input_tokens"]
    return out


def zero() -> dict[str, int]:
    return {k: 0 for k in (*FIELDS, *DERIVED)}


def add(a: dict[str, int], b: dict[str, int]) -> dict[str, int]:
    return {k: a[k] + b[k] for k in (*FIELDS, *DERIVED)}


def sub(a: dict[str, int], b: dict[str, int]) -> dict[str, int]:
    return {k: a[k] - b[k] for k in (*FIELDS, *DERIVED)}


def total(items: Iterable[dict[str, int]]) -> dict[str, int]:
    acc = Counter()
    for item in items:
        acc.update(item)
    return {k: acc.get(k, 0) for k in (*FIELDS, *DERIVED)}


class ContextUsage:
    """Incremental accountant for ONE native context (feed events in file order)."""

    def __init__(self) -> None:
        self.responses: dict[Any, dict[str, int]] = {}
        self.response_turn: dict[Any, Any] = {}
        self.response_order: list[Any] = []
        self.rows = 0
        self.duplicates = 0
        self.conflicts: list[dict[str, Any]] = []
        self.unkeyed = 0
        self.invalid_rows: list[int] = []
        self.compactions: list[dict[str, Any]] = []
        self._compacted_keys: set[Any] = set()
        self._last_key: Any = None
        self.cumulative: list[tuple[int, dict[str, int]]] = []  # (line, counters) per token_count update
        self.reasoning_flag: bool | None = None
        self.resets: list[dict[str, Any]] = []
        self._segment_last: dict[str, int] | None = None
        self._closed_segments: list[dict[str, int]] = []

    # -- feeds
    def response(self, line: int, usage: Any, response_id: Any, turn_id: Any = None) -> None:
        self.rows += 1
        value = counters(usage)
        if value is None:
            self.invalid_rows.append(line)
            return
        key = response_id
        if key is None:
            self.unkeyed += 1
            key = ("unkeyed-line", line)  # duplicates of unkeyed rows are undetectable: disclosed in coverage
        if key in self.responses:
            if self.responses[key] != value:
                self.conflicts.append({"response_id": str(response_id), "line": line})
            else:
                self.duplicates += 1
        else:
            self.responses[key] = value
            self.response_turn[key] = turn_id
            self.response_order.append(key)
        self._last_key = key

    def cumulative_update(self, line: int, total_usage: Any, includes_reasoning: Any) -> None:
        value = counters(total_usage)
        if value is None:
            self.invalid_rows.append(line)
            return
        if self._segment_last is not None and any(value[k] < self._segment_last[k] for k in FIELDS):
            self.resets.append({"line": line, "before_total_tokens": self._segment_last["total_tokens"],
                                "after_total_tokens": value["total_tokens"]})
            self._closed_segments.append(self._segment_last)
        self._segment_last = value
        self.cumulative.append((line, value))
        if isinstance(includes_reasoning, bool):
            self.reasoning_flag = includes_reasoning

    def compaction(self, line: int, response_id: Any = None) -> None:
        """Associate a compaction with its response: explicit id when native data has one, else the preceding response."""
        if response_id is not None and response_id in self.responses:
            key, how = response_id, "explicit_response_id"
        elif self._last_key is not None:
            key, how = self._last_key, "preceding_response"
        else:
            self.compactions.append({"line": line, "correlation": "unknown", "response_id": None})
            return
        self.compactions.append({"line": line, "correlation": how, "response_id": str(key) if not isinstance(key, tuple) else None})
        self._compacted_keys.add(key)

    # -- result
    def result(self) -> dict[str, Any]:
        complete = total(self.responses.values())
        compaction_sum = total(self.responses[k] for k in self._compacted_keys if k in self.responses)
        final = None
        if self._segment_last is not None:
            final = total([*self._closed_segments, self._segment_last])  # resets: segments add up
        out: dict[str, Any] = {
            "unique_responses": len(self.responses), "usage_rows": self.rows, "duplicate_rows": self.duplicates,
            "conflicting_duplicates": self.conflicts, "unkeyed_rows": self.unkeyed, "invalid_rows": self.invalid_rows,
            "response_usage_sum": complete, "final_token_count_series": final,
            "cumulative_updates": len(self.cumulative), "counter_resets": self.resets,
            "compaction_response_sum": compaction_sum, "compactions_observed": len(self.compactions),
            "compaction_correlation": [c["correlation"] for c in self.compactions],
            "reasoning_in_output_flag": self.reasoning_flag,
        }
        if final is not None:
            diff = sub(complete, final)
            out["difference_response_minus_cumulative"] = diff
            out["difference_explained_by_compaction"] = all(diff[k] == compaction_sum[k] for k in (*FIELDS, *DERIVED))
        else:
            out["difference_explained_by_compaction"] = None
        coverage = []
        if self.invalid_rows:
            coverage.append("records with missing/invalid counters excluded (unknown is not zero)")
        if self.unkeyed:
            coverage.append("unkeyed rows counted by line; duplicates among them are undetectable")
        if self.conflicts:
            coverage.append("conflicting duplicate response ids: first occurrence kept")
        if not self.responses:
            coverage.append("no per-response usage observed")
        if final is None:
            coverage.append("no cumulative counter observed; reconciliation unavailable")
        elif not out["difference_explained_by_compaction"]:
            coverage.append("response usage and cumulative usage do not reconcile with observed compactions")
        if self.reasoning_flag is None:
            coverage.append("reasoning inclusion flag not observed (unknown)")
        out["coverage_notes"] = coverage
        out["coverage"] = "complete" if not coverage else "partial"
        return out

    def usage_for_turn(self, turn_id: Any) -> dict[str, int] | None:
        keys = [k for k in self.response_order if self.response_turn.get(k) == turn_id]
        return total(self.responses[k] for k in keys) if keys else None
