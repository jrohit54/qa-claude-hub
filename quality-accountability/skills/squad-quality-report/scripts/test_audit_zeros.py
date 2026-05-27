"""Unit tests for audit_zeros.py — the per-engineer-per-metric classifier."""
import unittest

import audit_zeros as az


class TestClassify(unittest.TestCase):

    def _eng(self, **overrides):
        base = {
            "slug": "x",
            "name": "X",
            "role": "automation-qe",
            "seniority": "senior",
            "metric_set": "automation_qe",
            "current_metrics": {
                "prs_merged": 5,
                "prs_open": 0,
                "tickets_completed": 10,
                "reviews_given": 3,
                "avg_cycle_time_hrs": 24.0,
                "stale_ticket_count": 0,
            },
            "qaf": {
                "test_inclusion_pct": 80.0,
                "ci_compliance_pct": 90.0,
                "description_quality_avg": 4.0,
                "code_pr_count": 5,
            },
            "content_class_counts": {"substantive": 2, "moderate": 3, "rollout": 0, "tooling": 0, "trivial": 0},
            "work_history": {
                "prs": [{"url": "u1", "state": "merged"}, {"url": "u2", "state": "merged"}],
                "tickets": [{"key": "K-1", "status": "Done", "done_date": "2026-03-15"}],
            },
            "_period_since": "2026-02-22",
            "_period_until": "2026-04-29",
        }
        for k, v in overrides.items():
            base[k] = v
        return base

    def test_real_activity_for_nonzero_value(self):
        e = self._eng()
        self.assertEqual(az.classify_metric(e, "prs_merged", 5), "real_activity")

    def test_na_by_profile_for_metric_not_in_profile(self):
        e = self._eng(role="manual-qa", metric_set="manual_qa")
        self.assertEqual(az.classify_metric(e, "code_churn_pct", 0), "na_by_profile")

    def test_suspicious_zero_when_workhistory_has_merged_prs_but_count_is_zero(self):
        e = self._eng(current_metrics={**self._eng()["current_metrics"], "prs_merged": 0})
        self.assertEqual(az.classify_metric(e, "prs_merged", 0), "suspicious_zero")

    def test_real_zero_when_no_merged_prs_in_workhistory(self):
        e = self._eng(
            current_metrics={**self._eng()["current_metrics"], "prs_merged": 0},
            work_history={"prs": [], "tickets": [{"key": "K-1", "status": "Done", "done_date": "2026-03-15"}]},
        )
        self.assertEqual(az.classify_metric(e, "prs_merged", 0), "real_zero")

    def test_suspicious_zero_when_cycle_time_is_zero_but_prs_were_merged(self):
        e = self._eng(current_metrics={**self._eng()["current_metrics"], "avg_cycle_time_hrs": 0.0})
        self.assertEqual(az.classify_metric(e, "avg_cycle_time_hrs", 0.0), "suspicious_zero")

    def test_real_zero_for_cycle_time_when_no_prs_merged(self):
        e = self._eng(
            current_metrics={**self._eng()["current_metrics"], "prs_merged": 0, "avg_cycle_time_hrs": 0.0},
            work_history={"prs": [], "tickets": []},
        )
        self.assertEqual(az.classify_metric(e, "avg_cycle_time_hrs", 0.0), "real_zero")

    def test_real_zero_for_blocker_resolution_when_zero(self):
        e = self._eng()
        self.assertEqual(az.classify_metric(e, "blocker_resolution_hrs", 0.0), "real_zero")

    def test_real_activity_for_qaf_metric(self):
        e = self._eng()
        self.assertEqual(az.classify_metric(e, "test_inclusion_pct", 80.0), "real_activity")


class TestHardValidations(unittest.TestCase):

    def _engineers_dict(self, henrieta_open, pawel_open, deniz_cycle, luan_merged):
        return {
            "c-hhaller": {
                "slug": "c-hhaller", "name": "Henrieta",
                "current_metrics": {"prs_open": henrieta_open},
            },
            "c-pbilos": {
                "slug": "c-pbilos", "name": "Pawel",
                "current_metrics": {"prs_open": pawel_open},
            },
            "c-dgunenc": {
                "slug": "c-dgunenc", "name": "Deniz",
                "current_metrics": {"avg_cycle_time_hrs": deniz_cycle},
            },
            "c-lsilva": {
                "slug": "c-lsilva", "name": "Luan",
                "current_metrics": {"prs_merged": luan_merged},
            },
        }

    def test_all_validations_pass_when_values_are_above_threshold(self):
        engs = self._engineers_dict(2, 1, 24.0, 8)
        violations = az.run_hard_validations(engs)
        self.assertEqual(violations, [])

    def test_henrieta_violation_when_prs_open_zero(self):
        engs = self._engineers_dict(0, 1, 24.0, 8)
        violations = az.run_hard_validations(engs)
        self.assertEqual(len(violations), 1)
        self.assertIn("c-hhaller", violations[0])
        self.assertIn("prs_open", violations[0])

    def test_pawel_violation_when_prs_open_zero(self):
        engs = self._engineers_dict(2, 0, 24.0, 8)
        violations = az.run_hard_validations(engs)
        self.assertTrue(any("c-pbilos" in v for v in violations))

    def test_deniz_violation_when_cycle_time_zero(self):
        engs = self._engineers_dict(2, 1, 0.0, 8)
        violations = az.run_hard_validations(engs)
        self.assertTrue(any("c-dgunenc" in v and "avg_cycle_time_hrs" in v for v in violations))

    def test_luan_violation_when_prs_merged_zero(self):
        engs = self._engineers_dict(2, 1, 24.0, 0)
        violations = az.run_hard_validations(engs)
        self.assertTrue(any("c-lsilva" in v and "prs_merged" in v for v in violations))

    def test_engineer_missing_from_insights_is_a_violation(self):
        engs = {"c-lsilva": {"slug": "c-lsilva", "current_metrics": {"prs_merged": 8}}}
        violations = az.run_hard_validations(engs)
        self.assertTrue(any("c-hhaller" in v for v in violations))


if __name__ == "__main__":
    unittest.main()
