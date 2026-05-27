"""Unit tests for fetch_echelon_via_db pure helpers."""
import unittest

import fetch_echelon_via_db as fdb


class TestEstimateTokensFromBytes(unittest.TestCase):
    def test_zero_bytes_zero_tokens(self):
        self.assertEqual(fdb.estimate_tokens_from_bytes(0), 0)

    def test_four_bytes_one_token(self):
        # ~4 bytes per token approximation, integer floor
        self.assertEqual(fdb.estimate_tokens_from_bytes(4), 1)

    def test_one_thousand_bytes_two_hundred_fifty_tokens(self):
        self.assertEqual(fdb.estimate_tokens_from_bytes(1000), 250)

    def test_rounds_down_not_up(self):
        # 7 / 4 = 1.75 → 1 (integer floor; under-claiming is safer
        # for token comparisons)
        self.assertEqual(fdb.estimate_tokens_from_bytes(7), 1)

    def test_negative_input_raises(self):
        with self.assertRaises(ValueError):
            fdb.estimate_tokens_from_bytes(-1)


class TestAssembleCache(unittest.TestCase):

    def _engineer(self):
        return {
            "slug": "dtiwary",
            "name": "Deepak Tiwary",
            "github_user_id": 12345,
            "jira_user_id": "712020:1a8ce726-2276-43a3-ab80-37e3e70e6a12",
        }

    def _period(self):
        return {
            "quarter_label": "2026-january",
            "since": "2026-01-01",
            "until": "2026-02-01",
        }

    def _current_metrics(self):
        # All 16 keys per REQUIRED_METRIC_KEYS in fetch_echelon_metrics.py
        return {
            "prs_merged": 8, "tickets_completed": 11, "reviews_given": 12,
            "review_comments": 30, "jira_comments": 7,
            "avg_cycle_time_hrs": 20.5, "median_cycle_time_hrs": 18.0,
            "lead_time_hrs": 36.0, "concurrent_task_index": 1.7,
            "avg_review_turnaround_hrs": 4.2,
            "code_churn_pct": 3.5, "avg_comments_per_pr": 1.2,
            "revert_rate": 0.0, "first_pass_approval_rate": 0.85,
            "stale_ticket_count": 2, "blocker_resolution_hrs": 0,
        }

    def test_top_level_keys(self):
        cache = fdb.assemble_cache(
            engineer=self._engineer(),
            period=self._period(),
            current_metrics=self._current_metrics(),
            prs=[], tickets=[],
            historical_labels=["2025-q3", "2025-q4", "2026-q1"],
        )
        self.assertEqual(
            set(cache.keys()),
            {"engineer", "current_period", "metrics_by_quarter", "work_history"},
        )

    def test_current_period_block(self):
        cache = fdb.assemble_cache(
            engineer=self._engineer(),
            period=self._period(),
            current_metrics=self._current_metrics(),
            prs=[], tickets=[],
            historical_labels=["2025-q3", "2025-q4", "2026-q1"],
        )
        self.assertEqual(cache["current_period"]["quarter_label"], "2026-january")
        self.assertEqual(cache["current_period"]["since"], "2026-01-01")
        self.assertEqual(cache["current_period"]["until"], "2026-02-01")

    def test_metrics_by_quarter_includes_current_label(self):
        cache = fdb.assemble_cache(
            engineer=self._engineer(),
            period=self._period(),
            current_metrics=self._current_metrics(),
            prs=[], tickets=[],
            historical_labels=["2025-q3", "2025-q4", "2026-q1"],
        )
        self.assertIn("2026-january", cache["metrics_by_quarter"])
        self.assertEqual(
            cache["metrics_by_quarter"]["2026-january"]["prs_merged"], 8,
        )

    def test_historical_quarters_are_zero_stubbed(self):
        cache = fdb.assemble_cache(
            engineer=self._engineer(),
            period=self._period(),
            current_metrics=self._current_metrics(),
            prs=[], tickets=[],
            historical_labels=["2025-q3", "2025-q4", "2026-q1"],
        )
        for label in ("2025-q3", "2025-q4", "2026-q1"):
            block = cache["metrics_by_quarter"][label]
            # Every required metric key is present and equals 0
            for k in (
                "prs_merged", "tickets_completed", "reviews_given",
                "review_comments", "jira_comments",
                "avg_cycle_time_hrs", "median_cycle_time_hrs",
                "lead_time_hrs", "concurrent_task_index",
                "avg_review_turnaround_hrs", "code_churn_pct",
                "avg_comments_per_pr", "revert_rate",
                "first_pass_approval_rate",
                "stale_ticket_count", "blocker_resolution_hrs",
            ):
                self.assertIn(k, block, f"{label} missing {k}")
                self.assertEqual(block[k], 0, f"{label}.{k} should be 0")

    def test_work_history_passthrough(self):
        prs = [{"url": "u1", "repo": "r/x", "title": "t", "merged_at": "2026-01-15T00:00:00Z"}]
        tickets = [{"key": "K-1", "summary": "s", "type": "Task", "status": "Done", "done_date": "2026-01-20"}]
        cache = fdb.assemble_cache(
            engineer=self._engineer(),
            period=self._period(),
            current_metrics=self._current_metrics(),
            prs=prs, tickets=tickets,
            historical_labels=["2025-q3", "2025-q4", "2026-q1"],
        )
        self.assertEqual(cache["work_history"]["prs"], prs)
        self.assertEqual(cache["work_history"]["tickets"], tickets)

    def test_validates_via_existing_fetch_echelon_metrics_validator(self):
        # The assembled cache must pass the canonical validator.
        import json, tempfile, fetch_echelon_metrics as fem
        cache = fdb.assemble_cache(
            engineer=self._engineer(),
            period=self._period(),
            current_metrics=self._current_metrics(),
            prs=[], tickets=[],
            historical_labels=["2025-q3", "2025-q4", "2026-q1"],
        )
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(cache, f)
            path = f.name
        ok, errors = fem.validate(path)
        self.assertTrue(ok, f"validator errors: {errors}")

    def test_missing_metric_key_raises(self):
        bad = dict(self._current_metrics())
        del bad["prs_merged"]
        with self.assertRaises(ValueError) as cm:
            fdb.assemble_cache(
                engineer=self._engineer(),
                period=self._period(),
                current_metrics=bad,
                prs=[], tickets=[],
                historical_labels=["2025-q3", "2025-q4", "2026-q1"],
            )
        self.assertIn("prs_merged", str(cm.exception))


class TestDiffCaches(unittest.TestCase):

    def _base(self):
        return {
            "engineer": {"slug": "dtiwary"},
            "current_period": {"quarter_label": "2026-january", "since": "x", "until": "y"},
            "metrics_by_quarter": {
                "2026-january": {
                    "prs_merged": 8, "tickets_completed": 11, "reviews_given": 12,
                    "review_comments": 30, "jira_comments": 7,
                    "avg_cycle_time_hrs": 20.5, "median_cycle_time_hrs": 18.0,
                    "lead_time_hrs": 36.0, "concurrent_task_index": 1.7,
                    "avg_review_turnaround_hrs": 4.2,
                    "code_churn_pct": 3.5, "avg_comments_per_pr": 1.2,
                    "revert_rate": 0.0, "first_pass_approval_rate": 0.85,
                    "stale_ticket_count": 2, "blocker_resolution_hrs": 0,
                },
            },
            "work_history": {
                "prs": [{"repo": "r/x", "url": "u1", "merged_at": "2026-01-15T00:00:00Z"}],
                "tickets": [{"key": "K-1", "status": "Done", "done_date": "2026-01-20"}],
            },
        }

    def test_identical_caches_no_diffs(self):
        a = self._base()
        b = self._base()
        diff = fdb.diff_caches(a, b)
        self.assertEqual(diff["metrics"], {})
        self.assertEqual(diff["prs"]["only_in_old"], [])
        self.assertEqual(diff["prs"]["only_in_new"], [])
        self.assertEqual(diff["tickets"]["only_in_old"], [])
        self.assertEqual(diff["tickets"]["only_in_new"], [])

    def test_metric_diff_surfaced(self):
        a = self._base()
        b = self._base()
        b["metrics_by_quarter"]["2026-january"]["prs_merged"] = 9
        diff = fdb.diff_caches(a, b)
        self.assertIn("prs_merged", diff["metrics"])
        self.assertEqual(diff["metrics"]["prs_merged"], {"old": 8, "new": 9})

    def test_rounding_tolerance_suppresses_tiny_float_diff(self):
        # Under the float tolerance (1e-6), the diff should be suppressed
        a = self._base()
        b = self._base()
        a["metrics_by_quarter"]["2026-january"]["avg_cycle_time_hrs"] = 20.50000001
        diff = fdb.diff_caches(a, b)
        self.assertNotIn("avg_cycle_time_hrs", diff["metrics"])

    def test_pr_set_difference_surfaced(self):
        a = self._base()
        b = self._base()
        b["work_history"]["prs"].append(
            {"repo": "r/y", "url": "u2", "merged_at": "2026-01-20T00:00:00Z"}
        )
        diff = fdb.diff_caches(a, b)
        self.assertEqual(diff["prs"]["only_in_old"], [])
        self.assertEqual(len(diff["prs"]["only_in_new"]), 1)
        self.assertEqual(diff["prs"]["only_in_new"][0], "u2")

    def test_ticket_set_difference_surfaced(self):
        a = self._base()
        b = self._base()
        a["work_history"]["tickets"].append({"key": "K-2", "status": "Done", "done_date": "2026-01-22"})
        diff = fdb.diff_caches(a, b)
        self.assertEqual(diff["tickets"]["only_in_old"], ["K-2"])
        self.assertEqual(diff["tickets"]["only_in_new"], [])

    def test_pr_field_value_difference_surfaced(self):
        a = self._base()
        b = self._base()
        b["work_history"]["prs"][0]["merged_at"] = "2026-01-15T01:00:00Z"
        diff = fdb.diff_caches(a, b)
        self.assertIn("u1", diff["prs"]["field_diffs"])
        self.assertIn("merged_at", diff["prs"]["field_diffs"]["u1"])

    def test_pr_order_does_not_matter(self):
        a = self._base()
        b = self._base()
        # Add two PRs in different orders
        a["work_history"]["prs"].append({"repo": "r/y", "url": "u2", "merged_at": "2026-01-20T00:00:00Z"})
        b["work_history"]["prs"].insert(0, {"repo": "r/y", "url": "u2", "merged_at": "2026-01-20T00:00:00Z"})
        diff = fdb.diff_caches(a, b)
        self.assertEqual(diff["prs"]["only_in_old"], [])
        self.assertEqual(diff["prs"]["only_in_new"], [])
        self.assertEqual(diff["prs"]["field_diffs"], {})


if __name__ == "__main__":
    unittest.main()
