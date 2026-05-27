"""Unit tests for fetch_echelon_metrics.py."""
import json
import tempfile
import unittest
from pathlib import Path

import fetch_echelon_metrics as fem


class TestValidate(unittest.TestCase):

    def _cache(self, quarters=None, work_history=True):
        """Build a minimal-but-valid cache dict."""
        quarters = quarters or ["2025-q3", "2025-q4", "2026-q1", "2026-q2"]
        metrics_by_quarter = {
            q: {k: 0 for k in fem.REQUIRED_METRIC_KEYS}
            for q in quarters
        }
        d = {
            "engineer": {
                "slug": "c-tsouza", "name": "Thialison Souza",
                "github_user_id": 1234, "jira_user_id": "712020:x",
            },
            "current_period": {
                "quarter_label": "2026-q2",
                "since": "2026-02-22", "until": "2026-04-22",
            },
            "metrics_by_quarter": metrics_by_quarter,
            "work_history": {"prs": [], "tickets": []} if work_history else {},
        }
        return d

    def _write(self, d):
        f = tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False)
        json.dump(d, f)
        f.close()
        return f.name

    def test_valid_cache_passes(self):
        path = self._write(self._cache())
        ok, errors = fem.validate(path)
        self.assertTrue(ok, f"expected valid, got errors: {errors}")
        self.assertEqual(errors, [])

    def test_missing_current_quarter_in_metrics_by_quarter_fails(self):
        d = self._cache(quarters=["2025-q3", "2025-q4"])  # missing 2026-q1 and 2026-q2
        path = self._write(d)
        ok, errors = fem.validate(path)
        self.assertFalse(ok)
        self.assertTrue(any("2026-q2" in e for e in errors))

    def test_missing_engineer_block_fails(self):
        d = self._cache()
        del d["engineer"]
        path = self._write(d)
        ok, errors = fem.validate(path)
        self.assertFalse(ok)
        self.assertTrue(any("engineer" in e for e in errors))

    def test_missing_required_metric_key_fails(self):
        d = self._cache()
        # Remove one required metric key from the current quarter
        del d["metrics_by_quarter"]["2026-q2"]["prs_merged"]
        path = self._write(d)
        ok, errors = fem.validate(path)
        self.assertFalse(ok)
        self.assertTrue(any("prs_merged" in e for e in errors))

    def test_work_history_block_required(self):
        d = self._cache(work_history=False)
        path = self._write(d)
        ok, errors = fem.validate(path)
        self.assertFalse(ok)
        self.assertTrue(any("work_history" in e for e in errors))


class TestQuarterLabels(unittest.TestCase):

    def test_previous_quarters_returns_4_labels(self):
        labels = fem.four_quarter_labels_ending_at("2026-q2")
        self.assertEqual(labels, ["2025-q3", "2025-q4", "2026-q1", "2026-q2"])

    def test_previous_quarters_wraps_years(self):
        labels = fem.four_quarter_labels_ending_at("2026-q1")
        self.assertEqual(labels, ["2025-q2", "2025-q3", "2025-q4", "2026-q1"])


if __name__ == "__main__":
    unittest.main()
