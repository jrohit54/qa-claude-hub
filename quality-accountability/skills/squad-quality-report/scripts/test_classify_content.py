"""Unit tests for classify_content.py — PR classification rubric."""
import unittest
import classify_content
import config


class TestClassifyContent(unittest.TestCase):
    def _pr(self, **kwargs):
        """Build a PR dict with defaults."""
        defaults = {
            "url": "https://github.com/org/repo/pull/1",
            "title": "",
            "body": "",
            "additions": 10,
            "deletions": 5,
            "changedFiles": 1,
            "files": [{"path": "src/foo.ts"}],
        }
        defaults.update(kwargs)
        return defaults

    def setUp(self):
        self.jira_re = config.build_jira_key_regex(["ENC", "MBNXT", "QAT"])
        self.overrides = {}

    def test_trivial_typo_without_jira(self):
        pr = self._pr(title="Fix typo in README", additions=2, deletions=0, changedFiles=1)
        result = classify_content.classify_one(pr, self.jira_re, self.overrides)
        self.assertEqual(result, "trivial")

    def test_trivial_bumped_to_moderate_when_jira_linked(self):
        pr = self._pr(title="chore: MBNXT-123 bump version", additions=2, deletions=0)
        result = classify_content.classify_one(pr, self.jira_re, self.overrides)
        self.assertEqual(result, "moderate")

    def test_substantive_feature_with_jira(self):
        pr = self._pr(title="implement checkout retry logic ENC-456",
                      additions=200, deletions=50, changedFiles=8)
        result = classify_content.classify_one(pr, self.jira_re, self.overrides)
        self.assertEqual(result, "substantive")

    def test_rollout_pattern(self):
        pr = self._pr(title="Deploy linting workflow to 45 repos",
                      additions=100, deletions=0, changedFiles=45)
        result = classify_content.classify_one(pr, self.jira_re, self.overrides)
        self.assertEqual(result, "rollout")

    def test_tooling_claude_md(self):
        pr = self._pr(title="Update CLAUDE.md with new project context",
                      additions=50, deletions=10, changedFiles=2)
        result = classify_content.classify_one(pr, self.jira_re, self.overrides)
        self.assertEqual(result, "tooling")

    def test_moderate_size_fallback(self):
        pr = self._pr(title="Update timeout config for downstream service",
                      additions=30, deletions=10, changedFiles=3)
        result = classify_content.classify_one(pr, self.jira_re, self.overrides)
        self.assertEqual(result, "moderate")

    def test_pr_override_wins(self):
        pr = self._pr(title="Fix typo", additions=2, deletions=0)
        overrides = {"https://github.com/org/repo/pull/1": "substantive"}
        result = classify_content.classify_one(pr, self.jira_re, overrides)
        self.assertEqual(result, "substantive")


if __name__ == "__main__":
    unittest.main()
