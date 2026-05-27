"""Unit tests for fetch_github_prs.py — focuses on state tagging + dedupe.

The actual GraphQL transport is not exercised here; we test the pure
helpers (normalize_pr, merge_with_state).
"""
import unittest

import fetch_github_prs as gh


class TestNormalizePrState(unittest.TestCase):

    def _bare_pr(self, **overrides):
        d = {
            "number": 1, "title": "T", "body": "B",
            "url": "https://github.com/org/repo/pull/1",
            "author": {"login": "alice"},
            "createdAt": "2026-03-01T00:00:00Z",
            "mergedAt": None,
            "additions": 1, "deletions": 0, "changedFiles": 1,
            "repository": {"nameWithOwner": "org/repo", "owner": {"login": "org"}},
            "reviews": {"nodes": []}, "files": {"nodes": []},
            "commits": {"nodes": []},
        }
        d.update(overrides)
        return d

    def test_normalize_tags_state_merged_when_state_arg_is_merged(self):
        pr = self._bare_pr(mergedAt="2026-03-15T12:00:00Z")
        result = gh.normalize_pr(pr, state="merged")
        self.assertEqual(result["state"], "merged")

    def test_normalize_tags_state_open_when_state_arg_is_open(self):
        pr = self._bare_pr(mergedAt=None)
        result = gh.normalize_pr(pr, state="open")
        self.assertEqual(result["state"], "open")


class TestMergeWithState(unittest.TestCase):

    def _pr(self, repo, number, state):
        return {"repo": repo, "number": number, "state": state}

    def test_merge_dedupes_by_repo_and_number_keeping_first(self):
        merged = [self._pr("a/b", 1, "merged"), self._pr("a/b", 2, "merged")]
        opened = [self._pr("a/b", 1, "open"), self._pr("a/b", 3, "open")]
        result = gh.merge_with_state(merged, opened)
        # Result should be 3 PRs: (a/b,1) merged wins (came first); (a/b,2) merged; (a/b,3) open
        self.assertEqual(len(result), 3)
        keys = {(p["repo"], p["number"], p["state"]) for p in result}
        self.assertIn(("a/b", 1, "merged"), keys)
        self.assertIn(("a/b", 2, "merged"), keys)
        self.assertIn(("a/b", 3, "open"), keys)

    def test_merge_disjoint_lists(self):
        merged = [self._pr("a/b", 1, "merged")]
        opened = [self._pr("c/d", 5, "open")]
        result = gh.merge_with_state(merged, opened)
        self.assertEqual(len(result), 2)


if __name__ == "__main__":
    unittest.main()
