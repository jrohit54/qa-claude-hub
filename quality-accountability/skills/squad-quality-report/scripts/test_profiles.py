"""Unit tests for profiles.py."""
import unittest

import profiles


class TestResolveProfile(unittest.TestCase):

    def test_engineering_manager(self):
        p = profiles.resolve("engineering-manager", None)
        self.assertEqual(p["chip"], "Engineering Manager")
        self.assertEqual(p["metric_set"], "em")

    def test_em_ignores_seniority(self):
        p = profiles.resolve("engineering-manager", "senior")  # stray seniority
        self.assertEqual(p["chip"], "Engineering Manager")
        self.assertEqual(p["metric_set"], "em")

    def test_staff_automation_qe(self):
        p = profiles.resolve("automation-qe", "staff")
        self.assertEqual(p["chip"], "Staff Automation QE")
        self.assertEqual(p["metric_set"], "automation_qe")

    def test_senior_automation_qe(self):
        p = profiles.resolve("automation-qe", "senior")
        self.assertEqual(p["chip"], "Senior Automation QE")

    def test_mid_automation_qe_has_no_prefix(self):
        p = profiles.resolve("automation-qe", "mid")
        self.assertEqual(p["chip"], "Automation QE")

    def test_junior_automation_qe(self):
        p = profiles.resolve("automation-qe", "junior")
        self.assertEqual(p["chip"], "Junior Automation QE")

    def test_manual_qa(self):
        p = profiles.resolve("manual-qa", None)
        self.assertEqual(p["chip"], "Manual QA")
        self.assertEqual(p["metric_set"], "manual_qa")

    def test_unknown_role_fallback_title_cases_the_role(self):
        p = profiles.resolve("product-manager", None)
        self.assertEqual(p["chip"], "Product Manager")
        self.assertEqual(p["metric_set"], "unknown")

    def test_principal_engineer(self):
        p = profiles.resolve("engineer", "principal")
        self.assertEqual(p["chip"], "Principal Engineer")
        self.assertEqual(p["metric_set"], "automation_qe")

    def test_staff_engineer(self):
        p = profiles.resolve("engineer", "staff")
        self.assertEqual(p["chip"], "Staff Engineer")
        self.assertEqual(p["metric_set"], "automation_qe")

    def test_senior_engineer(self):
        p = profiles.resolve("engineer", "senior")
        self.assertEqual(p["chip"], "Senior Engineer")
        self.assertEqual(p["metric_set"], "automation_qe")

    def test_mid_engineer_has_no_prefix(self):
        p = profiles.resolve("engineer", "mid")
        self.assertEqual(p["chip"], "Engineer")
        self.assertEqual(p["metric_set"], "automation_qe")

    def test_junior_engineer(self):
        p = profiles.resolve("engineer", "junior")
        self.assertEqual(p["chip"], "Junior Engineer")
        self.assertEqual(p["metric_set"], "automation_qe")

    def test_engineer_no_seniority_falls_back_to_engineer_chip(self):
        p = profiles.resolve("engineer", None)
        self.assertEqual(p["chip"], "Engineer")
        self.assertEqual(p["metric_set"], "automation_qe")

    def test_engineer_unrecognized_seniority_falls_back_to_engineer_chip(self):
        # If org_structure has a freeform seniority we don't model, we
        # fall through to the (engineer, None) entry rather than the
        # title-cased fallback.
        p = profiles.resolve("engineer", "weird-value")
        self.assertEqual(p["chip"], "Engineer")
        self.assertEqual(p["metric_set"], "automation_qe")


class TestMetricSets(unittest.TestCase):

    def test_em_metric_set_contains_squad_rollup_and_personal(self):
        keys = set(profiles.METRIC_SETS["em"])
        # Squad rollups must be present
        self.assertIn("squad_prs_merged", keys)
        self.assertIn("squad_tickets_completed", keys)
        self.assertIn("squad_avg_cycle_time_hrs", keys)
        # Personal activity
        self.assertIn("prs_merged", keys)
        self.assertIn("tickets_completed", keys)
        self.assertIn("reviews_given", keys)

    def test_automation_qe_metric_set_includes_qaf_signals(self):
        keys = set(profiles.METRIC_SETS["automation_qe"])
        self.assertIn("prs_merged", keys)
        self.assertIn("code_churn_pct", keys)
        self.assertIn("test_inclusion_pct", keys)
        self.assertIn("ci_compliance_pct", keys)
        self.assertIn("description_quality_avg", keys)
        self.assertIn("content_class_counts", keys)

    def test_manual_qa_metric_set_excludes_pr_and_code_metrics(self):
        keys = set(profiles.METRIC_SETS["manual_qa"])
        self.assertNotIn("prs_merged", keys)
        self.assertNotIn("code_churn_pct", keys)
        self.assertNotIn("avg_cycle_time_hrs", keys)
        self.assertNotIn("test_inclusion_pct", keys)
        # Must include non-code activity
        self.assertIn("tickets_completed", keys)
        self.assertIn("jira_comments", keys)
        self.assertIn("review_comments", keys)

    def test_prs_open_is_in_em_metric_set_after_prs_merged(self):
        keys = profiles.METRIC_SETS["em"]
        self.assertIn("prs_open", keys)
        # Must come immediately after prs_merged
        idx_merged = keys.index("prs_merged")
        idx_open = keys.index("prs_open")
        self.assertEqual(idx_open, idx_merged + 1)

    def test_prs_open_is_in_automation_qe_metric_set_after_prs_merged(self):
        keys = profiles.METRIC_SETS["automation_qe"]
        self.assertIn("prs_open", keys)
        idx_merged = keys.index("prs_merged")
        idx_open = keys.index("prs_open")
        self.assertEqual(idx_open, idx_merged + 1)

    def test_prs_open_is_not_in_manual_qa_metric_set(self):
        # Manual QA card has no PR-related metrics
        self.assertNotIn("prs_open", profiles.METRIC_SETS["manual_qa"])

    def test_prs_open_label_is_set(self):
        self.assertEqual(profiles.METRIC_LABELS.get("prs_open"), "Open PRs")

    def test_prs_open_in_em_activity_section_after_prs_merged(self):
        sections = profiles.SECTIONS["em"]
        # Find the section containing prs_merged
        section = next((s for s in sections if "prs_merged" in s[1]), None)
        self.assertIsNotNone(section, "Personal activity section not found")
        keys = section[1]
        idx_merged = keys.index("prs_merged")
        self.assertEqual(keys[idx_merged + 1], "prs_open")

    def test_prs_open_in_automation_qe_activity_section_after_prs_merged(self):
        sections = profiles.SECTIONS["automation_qe"]
        section = next((s for s in sections if "prs_merged" in s[1]), None)
        self.assertIsNotNone(section, "Activity section not found")
        keys = section[1]
        idx_merged = keys.index("prs_merged")
        self.assertEqual(keys[idx_merged + 1], "prs_open")

    def test_all_metric_set_keys_are_unique_lists(self):
        for name, keys in profiles.METRIC_SETS.items():
            self.assertEqual(len(keys), len(set(keys)), f"Duplicates in {name}")


if __name__ == "__main__":
    unittest.main()
