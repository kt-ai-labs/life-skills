"""Synthetic offline regressions for descriptive native cost calculations."""

import unittest

import analyze_manual_pair as analysis


class MetricsTests(unittest.TestCase):
    def rows(self):
        rows = []
        for index in range(4):
            def event(kind, **values):
                return {"type": "event_msg", "timestamp": f"2026-01-01T00:00:{index * 10:02d}Z",
                        "payload": {"type": kind, **values}}
            rows.append(event("task_started", turn_id=str(index)))
            rows.append({"type": "response_item", "timestamp": rows[-1]["timestamp"],
                         "payload": {"type": "function_call", "name": "exec_command",
                                     "arguments": '{"cmd":"cat task-a/01-task/task-brief.md"}'}})
            token = event("token_count", info={"total_token_usage": {"input_tokens": (index + 1) * 10,
                                                                      "output_tokens": index + 1}})
            rows.extend((token, token))
            rows.append(event("task_complete", turn_id=str(index), duration_ms=1000))
        return rows

    def test_duplicate_usage_is_not_double_counted(self):
        result = analysis.metrics(self.rows())
        self.assertEqual(result["tokens"], {"input_tokens": 40, "output_tokens": 4})
        self.assertEqual([t["tokens"]["input_tokens"] for t in result["turns"]], [10] * 4)
        self.assertEqual(result["tool_calls"], 4)

    def test_compaction_separated_from_active_model_tool_turns(self):
        result = analysis.metrics(self.rows())
        self.assertEqual(result["non_compaction_turn_seconds"], 3)
        self.assertEqual(result["post_compaction_turn_seconds"], 2)
        self.assertEqual(result["manual_compaction_turn_seconds"], 1)

    def test_explicit_reads_and_repeats(self):
        result = analysis.metrics(self.rows())
        self.assertEqual(result["post_compaction_cat_reads"], {"01-task/task-brief.md": 2})
        self.assertEqual(result["repeat_cat_reads_after_first"], 3)
        self.assertEqual(analysis.cat_reads('rg --files task-a/01-task/task-brief.md'), [])
        self.assertEqual(analysis.cat_reads("python helper.py <<'EOF'\nHuman's response\nEOF"), [])
        self.assertEqual(analysis.cat_reads('cat "a b" x.md'), ["a b", "x.md"])

    def test_decreasing_usage_rejected(self):
        with self.assertRaises(ValueError):
            analysis.usage_delta({"input_tokens": 2}, {"input_tokens": 3})

    def test_relative_reads_use_explicit_workdir(self):
        rows = self.rows()
        for row in rows:
            if row["type"] == "response_item":
                row["payload"]["arguments"] = '{"cmd":"cat 01-task/task-brief.md", "workdir":"/fixture/project/task-a"}'
        self.assertEqual(analysis.metrics(rows)["explicit_cat_reads"], {"01-task/task-brief.md": 4})

    def test_missing_turn_or_completion_rejected(self):
        with self.assertRaises(ValueError):
            analysis.metrics(self.rows()[:-1])
        with self.assertRaises(ValueError):
            analysis.metrics(self.rows()[:5])

    def test_completion_identity_rejected(self):
        rows = self.rows()
        rows[-1]["payload"]["turn_id"] = "different"
        with self.assertRaises(ValueError):
            analysis.metrics(rows)


if __name__ == "__main__":
    unittest.main()
