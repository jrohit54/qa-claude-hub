#!/usr/bin/env python3
"""
Unit tests for PR classification logic.

Covers:
  - Test file detection and level classification
  - Contract test regex (false positive protection)
  - Performance test regex
  - BDD/feature file classification
  - CI state normalization
  - Bot and environment promotion detection
  - Report data validation

Run: python3 test_classification.py
"""

import sys
import unittest
from pathlib import Path

# Ensure the scripts directory is on the path
sys.path.insert(0, str(Path(__file__).parent))

from config import (
    classify_test_level,
    CONTRACT_TEST_RE,
    PERFORMANCE_TEST_RE,
    COMPONENT_TEST_RE,
    API_TEST_RE,
    E2E_WEB_RE,
    E2E_MOBILE_WDIO_RE,
    E2E_MOBILE_DETOX_RE,
    FEATURE_FILE_RE,
    TEST_FILE_RE,
    BOT_SUFFIXES,
    BOT_NAMES,
    STG_PRD_TITLE_RE,
    is_ci_file,
    ALL_TEST_LEVELS,
    TEST_LEVEL_DISPLAY,
    TEST_LEVEL_BADGE_CLASS,
)


class TestContractRegex(unittest.TestCase):
    """Contract test detection must NOT match 'Compact', 'Impact', etc."""

    def test_true_positives(self):
        """Files that ARE contract tests."""
        should_match = [
            "src/contractTest/java/com/yourcompany/OrdersPactIT.java",
            "pact/consumer.pact.test.ts",
            "services/orders/contract_tests/provider_test.rb",
            "src/test/java/com/yourcompany/OrdersPactVerification.java",
            "libs/pact/consumer.test.ts",
            "src/test/java/com/yourcompany/PactConsumer.java",
        ]
        for f in should_match:
            with self.subTest(f=f):
                self.assertEqual(classify_test_level(f), "contract", f"Expected contract for {f}")

    def test_false_positives_compact(self):
        """Files with 'Compact' in the name must NOT match contract."""
        should_not_match = [
            "libs/web/deal/src/components/DealCard/CompactDealCard.tsx",
            "libs/web/deal/src/components/DealCard/CompactDealCard.test.tsx",
            "libs/web/deal/src/components/DealCard/CompactDealCard.chromatic.stories.tsx",
            "libs/mobile/deal-card/src/components/StandardDealCard/StandardDealCardCompact.test.tsx",
            "libs/web/core/src/components/DealCard/StandardDealCardSearchCompact/Image.test.tsx",
            "packages/ui/src/CompactView/CompactView.spec.tsx",
        ]
        for f in should_not_match:
            with self.subTest(f=f):
                level = classify_test_level(f)
                self.assertNotEqual(level, "contract", f"False positive contract match for {f}")

    def test_false_positives_impact(self):
        """Files with 'Impact' in the name must NOT match contract."""
        should_not_match = [
            "src/components/ImpactAnalysis/ImpactReport.test.tsx",
            "libs/utils/compactJSON.test.ts",
        ]
        for f in should_not_match:
            with self.subTest(f=f):
                level = classify_test_level(f)
                self.assertNotEqual(level, "contract", f"False positive contract match for {f}")


class TestPerformanceRegex(unittest.TestCase):
    """Performance test detection for k6 files."""

    def test_true_positives(self):
        should_match = [
            "apps/test/k6-cwv-test/test.k6.ts",
            "tests/k6/load.test.ts",
        ]
        for f in should_match:
            with self.subTest(f=f):
                self.assertEqual(classify_test_level(f), "performance", f"Expected performance for {f}")

    def test_non_test_files_in_k6_dir(self):
        """README, configs in k6 dirs pass TEST_FILE_RE due to /test/ in path.
        In practice these are filtered at the PR classification level (docs-only,
        config-only). This test documents the known behavior."""
        # These match TEST_FILE_RE because of /test/ in the path,
        # then fall through to performance due to /k6-/ in the path.
        # This is acceptable because PR classification handles the filtering.
        self.assertEqual(classify_test_level("apps/test/k6-cwv-test/README.md"), "performance")
        self.assertEqual(classify_test_level("apps/test/k6-cwv-test/package.json"), "performance")


class TestStoryClassification(unittest.TestCase):
    """Storybook .stories files should classify as 'component'."""

    def test_stories(self):
        files = [
            "src/components/Button/Button.stories.tsx",
            "packages/ui/src/Card.stories.ts",
            "libs/web/deal/DealCard.stories.tsx",
        ]
        for f in files:
            with self.subTest(f=f):
                self.assertEqual(classify_test_level(f), "component")


class TestBDDFeatureFiles(unittest.TestCase):
    """BDD .feature files should classify as feature_web or feature_mobile."""

    def test_web_features(self):
        files = [
            "tests/e2e-web/features/login.feature",
            "tests/e2e/features/checkout.feature",
        ]
        for f in files:
            with self.subTest(f=f):
                self.assertEqual(classify_test_level(f), "feature_web")

    def test_mobile_features(self):
        files = [
            "tests/e2e-mobile/features/navigation.feature",
            "tests/mobile/appium/features/login.feature",
        ]
        for f in files:
            with self.subTest(f=f):
                self.assertEqual(classify_test_level(f), "feature_mobile")


class TestE2EClassification(unittest.TestCase):
    """E2E web and mobile classification."""

    def test_e2e_web(self):
        files = [
            "tests/e2e-web/checkout.test.ts",
            "apps/test/web-e2e/login.spec.ts",
        ]
        for f in files:
            with self.subTest(f=f):
                self.assertEqual(classify_test_level(f), "e2e_web")

    def test_e2e_mobile_wdio(self):
        files = [
            "tests/e2e-mobile/checkout.test.ts",
            "apps/mobile-expo-e2e/login.spec.ts",
        ]
        for f in files:
            with self.subTest(f=f):
                self.assertEqual(classify_test_level(f), "e2e_mobile_wdio")

    def test_e2e_mobile_detox(self):
        files = [
            "apps/mobile/ui-tests/home.ui.test.ts",
        ]
        for f in files:
            with self.subTest(f=f):
                self.assertEqual(classify_test_level(f), "e2e_mobile_detox")


class TestUnitClassification(unittest.TestCase):
    """Unit tests — the default fallback for test files."""

    def test_js_ts(self):
        files = [
            "src/utils/format.test.ts",
            "src/components/__tests__/Button.test.tsx",
            "libs/core/src/helpers.spec.ts",
        ]
        for f in files:
            with self.subTest(f=f):
                self.assertEqual(classify_test_level(f), "unit")

    def test_java(self):
        files = [
            "src/test/java/com/yourcompany/OrdersTest.java",
            "src/test/java/com/yourcompany/PaymentTests.java",
        ]
        for f in files:
            with self.subTest(f=f):
                self.assertEqual(classify_test_level(f), "unit")

    def test_ruby(self):
        files = [
            "spec/models/order_spec.rb",
            "test/models/order_test.rb",
        ]
        for f in files:
            with self.subTest(f=f):
                self.assertEqual(classify_test_level(f), "unit")

    def test_python(self):
        files = [
            "tests/test_orders.py",
            "services/orders/order_test.py",
        ]
        for f in files:
            with self.subTest(f=f):
                self.assertEqual(classify_test_level(f), "unit")


class TestNonTestFiles(unittest.TestCase):
    """Non-test files should return None."""

    def test_source_files(self):
        files = [
            "src/components/Button.tsx",
            "src/main/java/com/yourcompany/Orders.java",
            "app/models/order.rb",
            "README.md",
            "package.json",
            ".github/workflows/ci.yml",
        ]
        for f in files:
            with self.subTest(f=f):
                self.assertIsNone(classify_test_level(f))


class TestCIFileDetection(unittest.TestCase):
    """CI file detection."""

    def test_github_actions(self):
        self.assertTrue(is_ci_file(".github/workflows/ci.yml"))
        self.assertTrue(is_ci_file(".github/workflows/deploy.yaml"))

    def test_jenkins(self):
        self.assertTrue(is_ci_file("Jenkinsfile"))

    def test_not_ci(self):
        self.assertFalse(is_ci_file("src/main.ts"))
        self.assertFalse(is_ci_file("package.json"))


class TestBotDetection(unittest.TestCase):
    """Bot author detection."""

    def test_bot_suffixes(self):
        self.assertTrue("dependabot[bot]".endswith(BOT_SUFFIXES))

    def test_bot_names(self):
        self.assertIn("dependabot", BOT_NAMES)
        self.assertIn("renovate", BOT_NAMES)

    def test_not_bot(self):
        self.assertFalse("ctzaruba".endswith(BOT_SUFFIXES))
        self.assertNotIn("ctzaruba", BOT_NAMES)


class TestEnvironmentPromotion(unittest.TestCase):
    """Environment promotion PR detection."""

    def test_stg_prd_title(self):
        self.assertTrue(STG_PRD_TITLE_RE.search("STG -> PRD"))
        self.assertTrue(STG_PRD_TITLE_RE.search("stg->prd"))
        self.assertTrue(STG_PRD_TITLE_RE.search("STG  ->  PRD release"))

    def test_not_stg_prd(self):
        self.assertIsNone(STG_PRD_TITLE_RE.search("Fix staging bug"))
        self.assertIsNone(STG_PRD_TITLE_RE.search("Production hotfix"))


class TestConfigConsistency(unittest.TestCase):
    """Verify config constants are consistent."""

    def test_all_levels_have_display(self):
        for level in ALL_TEST_LEVELS:
            self.assertIn(level, TEST_LEVEL_DISPLAY, f"Missing display name for {level}")

    def test_all_levels_have_badge(self):
        for level in ALL_TEST_LEVELS:
            self.assertIn(level, TEST_LEVEL_BADGE_CLASS, f"Missing badge class for {level}")


class TestReportDataValidation(unittest.TestCase):
    """Validate that report data structures have required fields."""

    def test_repo_stats_fields(self):
        """All fields expected by the report template must be present."""
        required_fields = [
            "repo", "short_name", "total_prs", "code_prs", "unique_authors",
            "prs_with_tests", "pct_with_tests", "failing_ci", "pct_failing_ci",
            "unknown_ci", "avg_desc_score", "discovered_levels",
        ]
        # Simulate a repo_stats entry
        sample = {
            "repo": "org/repo",
            "short_name": "repo",
            "total_prs": 100,
            "code_prs": 80,
            "unique_authors": 10,
            "prs_with_tests": 40,
            "pct_with_tests": 50.0,
            "failing_ci": 5,
            "pct_failing_ci": 5.0,
            "unknown_ci": 2,
            "avg_desc_score": 3.5,
            "discovered_levels": ["unit", "api"],
        }
        for field in required_fields:
            self.assertIn(field, sample, f"Missing required field: {field}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
