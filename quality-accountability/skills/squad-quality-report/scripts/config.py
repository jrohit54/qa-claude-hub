"""
Shared configuration for squad-quality-report.

Regex patterns, test-file detection, content-class enums, CodeRabbit markers,
and a few small constants. Role/seniority profile logic lives in profiles.py.
"""

import re

# ─── Content classification regex ────────────────────────────
ROLLOUT_PAT = re.compile(
    r"\b(deploy\s+.*\s+to\s+\d+|to\s+\d+\s+repos|across \d+ repos|rollout|batch update|bulk update|fleet update|global update|add workflow to)\b",
    re.I,
)

# Tooling / boilerplate patterns.
TOOLING_PAT = re.compile(
    r"(CLAUDE\.md|\.claude/|\bskills?/|\bboilerplate\b|\bskill upload\b|\bdocumentation\b"
    r"|\b(?:update|add|edit|create|refresh)\s+README)",
    re.I,
)

TRIVIAL_PAT = re.compile(
    r"\b(typo|whitespace|bump|chore|version bump|upgrade dependency|lint fix|fix comment|remove console\.log)\b",
    re.I,
)

SUBSTANTIVE_KWS = re.compile(
    r"\b(implement|introduce|add.*(?:new|support for|endpoint|service|workflow)|"
    r"refactor|migrate|integrate|feature|fix bug|resolve|optimize)\b",
    re.I,
)


def build_jira_key_regex(project_keys):
    """Build a regex that matches any of the given Jira project keys."""
    pattern = r"\b(" + "|".join(re.escape(k) for k in project_keys) + r")-\d+\b"
    return re.compile(pattern, re.I)


# ─── Size thresholds used by classify_content.py ─────────────
TRIVIAL_MAX_LOC = 20
TRIVIAL_MAX_FILES = 2
MODERATE_MIN_LOC = 30
MODERATE_MIN_FILES = 3
SUBSTANTIVE_MIN_LOC = 40
SUBSTANTIVE_MIN_FILES = 3


# ─── Test file patterns (copied from qa-project-report) ──────
TEST_FILE_RE = re.compile(
    r"("
    r"\.test\.|\.spec\.|__tests__/|/tests/|/test/"
    r"|_test\.py$|test_.*\.py$"
    r"|\.stories\."
    r"|\.pact\."
    r"|\.feature$|\.steps\.ts$"
    r"|Test\.java$|Tests\.java$|IT\.java$|Spec\.java$"
    r"|_spec\.rb$|_test\.rb$"
    r"|\.api\.test\."
    r"|\.e2e\.(ts|js)$"
    r"|\.ui\.test\.ts$|/ui-tests/|jest\.detox\.|\.detoxrc\."
    r"|\.k6\.(ts|js)$"
    r"|wdio\.conf\."
    r")",
    re.I,
)

CI_GHA_RE = re.compile(r"^\.github/workflows/")
CI_JENKINS_RE = re.compile(r"(^Jenkinsfile$|/Jenkinsfile$|^\.jenkins/|\.groovy$)", re.I)


def is_ci_file(filepath):
    return bool(CI_GHA_RE.search(filepath) or CI_JENKINS_RE.search(filepath))


def is_test_file(filepath):
    return bool(TEST_FILE_RE.search(filepath))


# ─── Code file extensions (for classifying PR type) ──────────
CODE_EXTENSIONS = {
    ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs",
    ".py", ".pyx", ".go", ".java", ".kt", ".scala",
    ".rb", ".rs", ".c", ".cpp", ".h", ".hpp",
    ".cs", ".swift", ".vue", ".svelte", ".sql",
    ".graphql", ".gql", ".proto",
}


# ─── GitHub hosts ────────────────────────────────────────────
GITHUB_COM_HOST = "github.com"
GHE_HOST = "github.yourcompany.com"


# ─── CodeRabbit auto-generated comment markers ──────────────
# Used by score_descriptions_llm.py to strip auto-generated content before
# scoring the human-written portion of the PR description.
CODERABBIT_START = "<!-- This is an auto-generated comment: release notes by coderabbit.ai -->"
CODERABBIT_END = "<!-- end of auto-generated comment: release notes by coderabbit.ai -->"
