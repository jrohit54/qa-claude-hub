# scripts/test_plugin_version_bump_check.py
import io
import json
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch, MagicMock
import urllib.error
import sys
import os
from pathlib import Path

# Inject required env vars before importing the script
os.environ.setdefault("GITHUB_API_URL", "https://example.com/api/v3")
os.environ.setdefault("GITHUB_SERVER_URL", "https://example.com")
os.environ.setdefault("GITHUB_TOKEN", "fake-token")
os.environ.setdefault("PR_NUMBER", "42")
os.environ.setdefault("BASE_SHA", "abc123")
os.environ.setdefault("HEAD_BRANCH", "my-branch")
os.environ.setdefault("GITHUB_REPOSITORY", "QA/claude-hub")

sys.path.insert(0, os.path.dirname(__file__))
import importlib.util
spec = importlib.util.spec_from_file_location("plugin_version_bump_check", os.path.join(os.path.dirname(__file__), "plugin-version-bump-check.py"))
cv = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cv)


class TestGithubApi(unittest.TestCase):

    @patch("urllib.request.urlopen")
    def test_get_request_returns_parsed_json(self, mock_urlopen):
        mock_resp = MagicMock()
        mock_resp.read.return_value = json.dumps({"key": "value"}).encode()
        mock_resp.__enter__ = lambda s: s
        mock_resp.__exit__ = MagicMock(return_value=False)
        mock_urlopen.return_value = mock_resp

        result = cv.github_api("GET", "/repos/QA/claude-hub/pulls/42/files")

        self.assertEqual(result, {"key": "value"})

    @patch("urllib.request.urlopen")
    def test_404_returns_none(self, mock_urlopen):
        mock_urlopen.side_effect = urllib.error.HTTPError(
            url="", code=404, msg="Not Found", hdrs={}, fp=None
        )

        result = cv.github_api("GET", "/repos/QA/claude-hub/contents/missing.json")

        self.assertIsNone(result)

    @patch("urllib.request.urlopen")
    def test_non_404_http_error_is_reraised(self, mock_urlopen):
        mock_urlopen.side_effect = urllib.error.HTTPError(
            url="", code=500, msg="Server Error", hdrs={}, fp=None
        )

        with self.assertRaises(urllib.error.HTTPError):
            cv.github_api("GET", "/some/path")


class TestDiscoverPlugins(unittest.TestCase):

    def test_finds_plugin_dirs(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "quality-accountability" / ".claude-plugin").mkdir(parents=True)
            (root / "quality-accountability" / ".claude-plugin" / "plugin.json").write_text('{"version":"1.0.0"}')
            (root / "git-guidelines" / ".claude-plugin").mkdir(parents=True)
            (root / "git-guidelines" / ".claude-plugin" / "plugin.json").write_text('{"version":"1.0.0"}')
            # personal/ must be excluded
            (root / "personal" / "foo" / ".claude-plugin").mkdir(parents=True)
            (root / "personal" / "foo" / ".claude-plugin" / "plugin.json").write_text('{"version":"1.0.0"}')

            result = cv.discover_plugins(root)

        self.assertIn("quality-accountability/", result)
        self.assertIn("git-guidelines/", result)
        self.assertNotIn("personal/foo/", result)

    def test_returns_longest_first(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "plugins" / "pact" / ".claude-plugin").mkdir(parents=True)
            (root / "plugins" / "pact" / ".claude-plugin" / "plugin.json").write_text('{"version":"1.0.0"}')
            (root / "git-guidelines" / ".claude-plugin").mkdir(parents=True)
            (root / "git-guidelines" / ".claude-plugin" / "plugin.json").write_text('{"version":"1.0.0"}')

            result = cv.discover_plugins(root)

        self.assertEqual(result, sorted(result, key=len, reverse=True))


class TestChangedFiles(unittest.TestCase):

    @patch.object(cv, "github_api")
    def test_fetches_all_pages(self, mock_api):
        mock_api.side_effect = [
            [{"filename": f"file{i}.md"} for i in range(100)],
            [{"filename": "quality-accountability/SKILL.md"},
             {"filename": "git-guidelines/skills/foo.md"}],
            [],
        ]

        result = cv.get_pr_changed_files()

        self.assertEqual(len(result), 102)
        self.assertIn("quality-accountability/SKILL.md", result)


class TestMapFilesToPlugins(unittest.TestCase):

    def test_maps_file_to_correct_plugin(self):
        plugins = ["quality-accountability/", "plugins/pact/", "git-guidelines/"]
        files = [
            "quality-accountability/skills/qa-project-report/SKILL.md",
            "plugins/pact/skills/review/SKILL.md",
            "README.md",
        ]

        result = cv.map_files_to_plugins(files, plugins)

        self.assertIn("quality-accountability/", result)
        self.assertIn("plugins/pact/", result)
        self.assertNotIn("git-guidelines/", result)
        self.assertEqual(len(result), 2)

    def test_longest_prefix_wins(self):
        plugins = ["plugins/pact/", "plugins/"]
        files = ["plugins/pact/skills/review/SKILL.md"]

        result = cv.map_files_to_plugins(files, plugins)

        self.assertIn("plugins/pact/", result)
        self.assertNotIn("plugins/", result)


import base64
import tempfile

class TestGetHeadVersion(unittest.TestCase):

    def test_reads_version_from_filesystem(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plugin_dir = root / "quality-accountability"
            (plugin_dir / ".claude-plugin").mkdir(parents=True)
            (plugin_dir / ".claude-plugin" / "plugin.json").write_text(
                json.dumps({"name": "quality-accountability", "version": "2.1.0"})
            )

            result = cv.get_head_version("quality-accountability/", root)

        self.assertEqual(result, "2.1.0")

    def test_returns_none_if_plugin_deleted(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = cv.get_head_version("quality-accountability/", Path(tmp))
        self.assertIsNone(result)

    def test_returns_parse_error_on_malformed_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plugin_dir = root / "quality-accountability"
            (plugin_dir / ".claude-plugin").mkdir(parents=True)
            (plugin_dir / ".claude-plugin" / "plugin.json").write_text("not json {{{")

            result = cv.get_head_version("quality-accountability/", root)

        self.assertEqual(result, "parse-error")


class TestGetBaseVersion(unittest.TestCase):

    @patch.object(cv, "github_api")
    def test_reads_version_from_api(self, mock_api):
        content = base64.b64encode(
            json.dumps({"version": "2.0.0"}).encode()
        ).decode()
        mock_api.return_value = {"content": content + "\n", "encoding": "base64"}

        result = cv.get_base_version("quality-accountability/")

        self.assertEqual(result, "2.0.0")
        mock_api.assert_called_once_with(
            "GET",
            f"/repos/{cv.REPO}/contents/quality-accountability/.claude-plugin/plugin.json?ref={cv.BASE_SHA}",
        )

    @patch.object(cv, "github_api")
    def test_returns_none_for_new_plugin(self, mock_api):
        mock_api.return_value = None  # 404

        result = cv.get_base_version("new-plugin/")

        self.assertIsNone(result)


class TestFindExistingComment(unittest.TestCase):

    @patch.object(cv, "github_api")
    def test_finds_comment_by_marker(self, mock_api):
        bot = {"login": cv.BOT_LOGIN}
        mock_api.side_effect = [
            [
                {"id": 1, "body": "some other comment", "user": {"login": "human"}},
                {"id": 2, "body": f"## Warning\n{cv.COMMENT_MARKER}", "user": bot},
            ],
            [],
        ]

        result = cv.find_existing_comment()

        self.assertEqual(result, 2)

    @patch.object(cv, "github_api")
    def test_ignores_comment_with_marker_from_non_bot(self, mock_api):
        mock_api.side_effect = [
            [{"id": 1, "body": f"human comment\n{cv.COMMENT_MARKER}", "user": {"login": "human"}}],
            [],
        ]

        result = cv.find_existing_comment()

        self.assertIsNone(result)

    @patch.object(cv, "github_api")
    def test_returns_none_when_not_found(self, mock_api):
        mock_api.side_effect = [
            [{"id": 1, "body": "unrelated comment", "user": {"login": "human"}}],
            [],
        ]

        result = cv.find_existing_comment()

        self.assertIsNone(result)

    @patch.object(cv, "github_api")
    def test_paginates_through_comments(self, mock_api):
        bot = {"login": cv.BOT_LOGIN}
        mock_api.side_effect = [
            [{"id": i, "body": "other", "user": {"login": "human"}} for i in range(100)],
            [{"id": 200, "body": f"## Check\n{cv.COMMENT_MARKER}", "user": bot}],
            [],
        ]

        result = cv.find_existing_comment()

        self.assertEqual(result, 200)


class TestPostOrUpdateComment(unittest.TestCase):

    @patch.object(cv, "github_api")
    def test_posts_new_comment_when_no_existing(self, mock_api):
        mock_api.return_value = {"id": 99}

        cv.post_or_update_comment(None, "## Warning body")

        mock_api.assert_called_once_with(
            "POST",
            f"/repos/{cv.REPO}/issues/{cv.PR_NUMBER}/comments",
            {"body": "## Warning body"},
        )

    @patch.object(cv, "github_api")
    def test_patches_existing_comment(self, mock_api):
        mock_api.return_value = {"id": 42}

        cv.post_or_update_comment(42, "## Updated body")

        mock_api.assert_called_once_with(
            "PATCH",
            f"/repos/{cv.REPO}/issues/comments/42",
            {"body": "## Updated body"},
        )


class TestBuildWarningComment(unittest.TestCase):

    def test_warning_contains_unbumped_plugin(self):
        plugins_status = {
            "quality-accountability/": {
                "head": "2.1.0", "base": "2.1.0", "bumped": False
            }
        }

        body = cv.build_warning_comment(plugins_status, pr_number="61")

        self.assertIn("⚠️", body)
        self.assertIn("quality-accountability", body)
        self.assertIn("❌ not bumped", body)
        self.assertIn(cv.COMMENT_MARKER, body)
        self.assertIn("not required to merge", body)

    def test_warning_shows_bumped_plugins_as_ok(self):
        plugins_status = {
            "quality-accountability/": {
                "head": "2.1.1", "base": "2.1.0", "bumped": True
            },
            "git-guidelines/": {
                "head": "1.0.3", "base": "1.0.3", "bumped": False
            },
        }

        body = cv.build_warning_comment(plugins_status, pr_number="61")

        self.assertIn("✅ bumped", body)
        self.assertIn("❌ not bumped", body)

    def test_warning_contains_claude_prompt_for_each_unbumped(self):
        plugins_status = {
            "quality-accountability/": {
                "head": "2.1.0", "base": "2.1.0", "bumped": False
            }
        }

        body = cv.build_warning_comment(plugins_status, pr_number="61")

        self.assertIn("quality-accountability", body)
        self.assertIn("2.1.0", body)
        self.assertIn("major, minor, or patch", body)


class TestBuildResolvedComment(unittest.TestCase):

    def test_resolved_contains_checkmark_and_versions(self):
        plugins_status = {
            "quality-accountability/": {
                "head": "2.1.1", "base": "2.1.0", "bumped": True
            }
        }

        body = cv.build_resolved_comment(plugins_status)

        self.assertIn("✅", body)
        self.assertIn("2.1.0 → 2.1.1", body)
        self.assertIn(cv.COMMENT_MARKER, body)

    def test_resolved_shows_new_label_for_new_plugin(self):
        plugins_status = {
            "my-new-plugin/": {
                "head": "1.0.0", "base": None, "bumped": True
            }
        }

        body = cv.build_resolved_comment(plugins_status)

        self.assertIn("(new) → 1.0.0", body)


class TestMain(unittest.TestCase):

    @patch.object(cv, "post_or_update_comment")
    @patch.object(cv, "find_existing_comment", return_value=None)
    @patch.object(cv, "get_base_version", return_value="2.1.0")
    @patch.object(cv, "get_pr_changed_files",
                  return_value=["quality-accountability/skills/foo/SKILL.md"])
    def test_posts_warning_when_no_bump(
        self, mock_files, mock_base, mock_find, mock_post
    ):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "quality-accountability" / ".claude-plugin").mkdir(parents=True)
            (root / "quality-accountability" / ".claude-plugin" / "plugin.json").write_text(
                json.dumps({"version": "2.1.0"})
            )
            with redirect_stdout(io.StringIO()):
                cv.main(root=root)

        mock_post.assert_called_once()
        body = mock_post.call_args[0][1]
        self.assertIn("⚠️", body)

    @patch.object(cv, "post_or_update_comment")
    @patch.object(cv, "find_existing_comment", return_value=55)
    @patch.object(cv, "get_base_version", return_value="2.1.0")
    @patch.object(cv, "get_pr_changed_files",
                  return_value=["quality-accountability/skills/foo/SKILL.md"])
    def test_patches_resolved_when_bumped(
        self, mock_files, mock_base, mock_find, mock_post
    ):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "quality-accountability" / ".claude-plugin").mkdir(parents=True)
            (root / "quality-accountability" / ".claude-plugin" / "plugin.json").write_text(
                json.dumps({"version": "2.1.1"})
            )
            with redirect_stdout(io.StringIO()):
                cv.main(root=root)

        mock_post.assert_called_once_with(55, unittest.mock.ANY)
        body = mock_post.call_args[0][1]
        self.assertIn("✅", body)

    @patch.object(cv, "delete_comment")
    @patch.object(cv, "post_or_update_comment")
    @patch.object(cv, "find_existing_comment", return_value=77)
    @patch.object(cv, "get_pr_changed_files", return_value=["README.md"])
    def test_deletes_comment_when_no_plugins_affected(
        self, mock_files, mock_find, mock_post, mock_delete
    ):
        with tempfile.TemporaryDirectory() as tmp:
            with redirect_stdout(io.StringIO()):
                cv.main(root=Path(tmp))

        mock_post.assert_not_called()
        mock_delete.assert_called_once_with(77)


if __name__ == "__main__":
    unittest.main()
