#!/usr/bin/env python3
"""
Unit tests for PR description scoring.

Covers:
  - extract_human_content: CodeRabbit block removal, freeze bug (missing/misplaced
    end marker), HTML comment stripping, multiple blocks
  - score_description_llm: score 1-5 scenarios
  - list-format cache conversion from classify_prs.py

Run: python3 test_score_descriptions.py
"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from config import CODERABBIT_START, CODERABBIT_END
from score_descriptions_llm import extract_human_content, score_description_llm

CR_BLOCK = CODERABBIT_START + "auto-generated content" + CODERABBIT_END


class TestExtractHumanContent(unittest.TestCase):

    def test_removes_coderabbit_block(self):
        text = "intro\n" + CR_BLOCK + "\noutro"
        result = extract_human_content(text)
        self.assertNotIn(CODERABBIT_START, result)
        self.assertIn("intro", result)
        self.assertIn("outro", result)

    def test_no_coderabbit_unchanged(self):
        text = "This is a human description."
        self.assertEqual(extract_human_content(text), text)

    def test_missing_end_marker_returns_text_before_start(self):
        # The end marker is absent — original bug here caused a freeze if
        # text.find(CODERABBIT_END) returned -1 but the loop wasn't exiting.
        # Fixed: search for END anchored after START, then cut at START.
        text = "human text\n" + CODERABBIT_START + "orphan content with no end marker"
        result = extract_human_content(text)
        self.assertEqual(result, "human text")
        self.assertNotIn(CODERABBIT_START, result)

    def test_end_before_start_no_infinite_loop(self):
        # END marker appears before START marker in the raw text.
        # The original bug: text.find(CODERABBIT_END) from pos 0 found the END
        # before the START, so after slicing, START remained → infinite loop.
        # Fixed: text.find(CODERABBIT_END, start) — search only after START.
        text = CODERABBIT_END + "\nmiddle\n" + CODERABBIT_START + "\nauto content\n"
        result = extract_human_content(text)  # must terminate; hang = bug regression
        self.assertNotIn(CODERABBIT_START, result)
        self.assertIn("middle", result)

    def test_multiple_coderabbit_blocks_all_removed(self):
        text = "A\n" + CR_BLOCK + "\nB\n" + CR_BLOCK + "\nC"
        result = extract_human_content(text)
        self.assertNotIn(CODERABBIT_START, result)
        self.assertNotIn(CODERABBIT_END, result)
        self.assertIn("A", result)
        self.assertIn("B", result)
        self.assertIn("C", result)

    def test_only_coderabbit_returns_empty(self):
        self.assertEqual(extract_human_content(CR_BLOCK), "")

    def test_html_comments_stripped(self):
        text = "<!-- some note -->real content<!-- another note -->"
        self.assertEqual(extract_human_content(text), "real content")

    def test_coderabbit_block_and_html_comment_both_removed(self):
        text = "<!-- note -->human\n" + CR_BLOCK
        result = extract_human_content(text)
        self.assertEqual(result, "human")


class TestScoreDescriptionLlm(unittest.TestCase):

    def _pr(self, description, title="Fix bug", file_count=5, pr_type="code"):
        return {
            "description": description,
            "title": title,
            "file_count": file_count,
            "pr_type": pr_type,
        }

    def test_empty_body_is_score_1(self):
        score, _ = score_description_llm(self._pr(""))
        self.assertEqual(score, 1)

    def test_none_body_is_score_1(self):
        score, _ = score_description_llm({"description": None, "title": "x", "file_count": 1})
        self.assertEqual(score, 1)

    def test_trivially_short_is_score_1(self):
        score, _ = score_description_llm(self._pr("fix"))
        self.assertEqual(score, 1)

    def test_only_coderabbit_no_human_is_score_2(self):
        score, _ = score_description_llm(self._pr(CR_BLOCK))
        self.assertEqual(score, 2)

    def test_brief_structured_explanation_is_at_least_score_3(self):
        desc = "## Changes\n- Fixed the timeout issue\n- Updated retry logic to handle edge case"
        score, _ = score_description_llm(self._pr(desc))
        self.assertGreaterEqual(score, 3)

    def test_substantial_with_summary_section_is_at_least_score_4(self):
        long_body = (
            "This PR updates the timeout configuration to prevent false failures in the CI "
            "pipeline by increasing the threshold from 30s to 120s. The root cause was that "
            "the old timeout predated the service initialization sequence. "
        ) * 2  # >200 chars
        desc = "## Summary\n\n" + long_body
        score, _ = score_description_llm(self._pr(desc))
        self.assertGreaterEqual(score, 4)

    def test_summary_and_test_plan_is_score_5(self):
        desc = (
            "## Summary\n\n"
            "This PR fixes the timeout configuration to prevent false CI failures "
            "by increasing the threshold from 30s to 120s. The root cause was that "
            "the old value was set before the service was fully initialized.\n\n"
            "## Test Plan\n"
            "- [x] Unit tests pass\n"
            "- [x] Integration tests pass\n"
            "- [x] Manual smoke test on staging\n"
        )
        score, _ = score_description_llm(self._pr(desc))
        self.assertEqual(score, 5)

    def test_score_always_in_1_to_5_range(self):
        cases = [
            "",
            "fix",
            CR_BLOCK,
            "## Summary\nSome change",
            "## Summary\n\n" + "Long explanation. " * 20,
        ]
        for desc in cases:
            score, _ = score_description_llm(self._pr(desc))
            self.assertIn(score, range(1, 6), f"Score {score} out of range for: {desc[:40]!r}")


class TestListCacheConversion(unittest.TestCase):
    """Tests for the list-format cache guard added to classify_prs.py main().

    The guard converts fetch_prs.py's list output into the dict format that the
    rest of the pipeline expects:
        if isinstance(cache, list):
            cache = {f"{pr.get('repo', '')}/{pr['pr_num']}": pr for pr in cache}
    """

    @staticmethod
    def _convert(cache):
        if isinstance(cache, list):
            return {f"{pr.get('repo', '')}/{pr['pr_num']}": pr for pr in cache}
        return cache

    def test_list_converted_to_keyed_dict(self):
        prs = [
            {"pr_num": 1, "repo": "org/repo", "author": "alice"},
            {"pr_num": 2, "repo": "org/repo", "author": "bob"},
        ]
        result = self._convert(prs)
        self.assertIn("org/repo/1", result)
        self.assertIn("org/repo/2", result)
        self.assertEqual(result["org/repo/1"]["author"], "alice")

    def test_dict_format_returned_as_is(self):
        original = {"key1": {"pr_num": 1}, "key2": {"pr_num": 2}}
        result = self._convert(original)
        self.assertIs(result, original)

    def test_missing_repo_field_uses_empty_prefix(self):
        prs = [{"pr_num": 5, "author": "alice"}]
        result = self._convert(prs)
        self.assertIn("/5", result)

    def test_empty_list_gives_empty_dict(self):
        self.assertEqual(self._convert([]), {})


if __name__ == "__main__":
    unittest.main(verbosity=2)
