"""
Shared configuration for qa-project-report.
All constants, patterns, and thresholds in one place.
"""

import re

# ─── Repository & Date Range ────────────────────────────────
# Single repo (legacy) or comma-separated list of repos
DEFAULT_REPOS = "groupon/groupon-monorepo"
DEFAULT_START = "2025-12-18"
DEFAULT_END = "2026-03-18"

# Legacy alias for backward compatibility
REPO = DEFAULT_REPOS

# ─── GitHub Instance ────────────────────────────────────────
# Default GHE base URL for most repos
GITHUB_BASE_URL = "https://github.groupondev.com"

# Repos hosted on public GitHub (exception to GHE default)
PUBLIC_GITHUB_REPOS = {
    "groupon/groupon-monorepo",
}

def get_github_url(repo: str) -> str:
    """Return the correct GitHub base URL for a repo."""
    if repo in PUBLIC_GITHUB_REPOS:
        return "https://github.com"
    return GITHUB_BASE_URL

# ─── Bot Detection ──────────────────────────────────────────
BOT_SUFFIXES = ("[bot]",)
BOT_NAMES = {"dependabot", "renovate", "github-actions"}

# ─── Environment Promotion Detection ──────────────────────────
# Detects automated environment promotion PRs (e.g., STG -> PRD)
# Title pattern: "STG -> PRD" anywhere (flexible whitespace)
STG_PRD_TITLE_RE = re.compile(r"STG\s*->\s*PRD", re.IGNORECASE)
# Branch pattern: head=staging, base=production
STG_PRD_HEAD_REF = "staging"
STG_PRD_BASE_REF = "production"
# Legacy body pattern
STG_PRD_BODY_RE = re.compile(r"Auto-generated PR:\s*STG\s*->\s*PRD", re.IGNORECASE)

# ─── Test File Patterns ────────────────────────────────────
# Generic test file detection (any location) — catches ALL known test patterns
TEST_FILE_RE = re.compile(
    r"("
    # JS/TS test files
    r"\.test\.|\.spec\.|__tests__/|/tests/|/test/"
    # Python test files
    r"|_test\.py$|test_.*\.py$"
    # Storybook (component + visual regression)
    r"|\.stories\."
    # Contract tests (Pact)
    r"|\.pact\."
    # BDD/Cucumber
    r"|\.feature$|\.steps\.ts$"
    # Java test files
    r"|Test\.java$|Tests\.java$|IT\.java$|Spec\.java$"
    # Ruby test files
    r"|_spec\.rb$|_test\.rb$"
    # API test patterns
    r"|\.api\.test\."
    # E2E Web patterns
    r"|\.e2e\.ts$|\.e2e\.js$"
    # E2E Mobile Detox patterns
    r"|\.ui\.test\.ts$|/ui-tests/|jest\.detox\.|\.detoxrc\."
    # Performance tests (k6)
    r"|\.k6\.ts$|\.k6\.js$"
    # wdio config (mobile E2E)
    r"|wdio\.conf\."
    r")",
    re.IGNORECASE,
)

# ─── Test Level Classification ──────────────────────────────
# Each test level is determined by path patterns, evaluated in priority order.
# The classify function checks top-to-bottom; first match wins.

# Contract tests (Pact)
# Case-sensitive for class names (Pact[A-Z]) to avoid matching "Compact", "CompactCard", etc.
# Case-insensitive only for path-based patterns that use explicit delimiters
CONTRACT_TEST_RE = re.compile(
    r"(\.pact\."               # file.pact.test.ts (dot-delimited = safe)
    r"|(?<![a-zA-Z])pact/"     # /pact/ directory (not preceded by letter = won't match "Compact/")
    r"|/contractTest/"         # /contractTest/ directory
    r"|/contracts/.*(?:Pact|Contract)"  # /contracts/ dir with Pact/Contract in name
    r"|contract[_-]tests"      # contract_tests or contract-tests directory
    r"|Pact(?:IT|Test|Tests|Spec|Verification|Provider|Consumer)\b"  # Java Pact class names (case-sensitive)
    r")"
)

# Performance tests (k6)
PERFORMANCE_TEST_RE = re.compile(r"(\.k6\.|/k6/|/k6-)", re.IGNORECASE)

# Component/Visual tests (Storybook stories)
COMPONENT_TEST_RE = re.compile(r"\.stories\.(tsx?|jsx?)$", re.IGNORECASE)

# API tests — path-based or naming convention
API_TEST_RE = re.compile(
    r"(/api/.*\.(test|spec)\.|\.api\.test\.|/api-tests?/)",
    re.IGNORECASE,
)

# E2E Web (Playwright) — path-based patterns, NOT in mobile paths
E2E_WEB_RE = re.compile(
    r"(/e2e-web/|/web-e2e/|/e2e/(?!.*mobile))",
    re.IGNORECASE,
)

# E2E Mobile WDIO (Appium + WebdriverIO) — path-based
E2E_MOBILE_WDIO_RE = re.compile(
    r"(/mobile-expo-e2e/|/e2e-mobile/|wdio\.conf\.)",
    re.IGNORECASE,
)

# E2E Mobile Detox — path-based
E2E_MOBILE_DETOX_RE = re.compile(
    r"(\.ui\.test\.ts|/ui-tests/|jest\.detox\.|\.detoxrc\.)",
    re.IGNORECASE,
)

# BDD/Feature files — classified by parent path context
FEATURE_FILE_RE = re.compile(r"(\.feature$|\.steps\.ts$)", re.IGNORECASE)

# E2E filename pattern (e.g., foo.e2e.ts)
E2E_FILENAME_RE = re.compile(r"\.e2e\.(ts|js)$", re.IGNORECASE)


def classify_test_level(filepath: str):
    """Classify a single test file into a test level.

    Returns one of:
      "contract", "performance", "component", "api",
      "e2e_web", "e2e_mobile_wdio", "e2e_mobile_detox",
      "feature_web", "feature_mobile", "unit"
    or None if the file is not a test file.
    """
    if not TEST_FILE_RE.search(filepath):
        return None

    # Contract tests (highest priority — very specific)
    if CONTRACT_TEST_RE.search(filepath):
        return "contract"

    # Performance tests (k6)
    if PERFORMANCE_TEST_RE.search(filepath):
        return "performance"

    # Component/Visual (Storybook stories)
    if COMPONENT_TEST_RE.search(filepath):
        return "component"

    # BDD/Feature files — check BEFORE E2E path matchers since .feature is
    # more specific than a path containing /e2e-web/ or /e2e-mobile/
    if FEATURE_FILE_RE.search(filepath):
        if re.search(r"mobile|appium|wdio|e2e-mobile", filepath, re.IGNORECASE):
            return "feature_mobile"
        return "feature_web"

    # E2E Mobile Detox (before generic e2e check)
    if E2E_MOBILE_DETOX_RE.search(filepath):
        return "e2e_mobile_detox"

    # E2E Mobile WDIO (Appium)
    if E2E_MOBILE_WDIO_RE.search(filepath):
        return "e2e_mobile_wdio"

    # API tests
    if API_TEST_RE.search(filepath):
        return "api"

    # E2E Web
    if E2E_WEB_RE.search(filepath):
        return "e2e_web"

    # E2E by filename (*.e2e.ts) — classify as web unless in mobile path
    if E2E_FILENAME_RE.search(filepath):
        if re.search(r"mobile|detox|wdio|appium", filepath, re.IGNORECASE):
            return "e2e_mobile_wdio"
        return "e2e_web"

    # Default: unit test
    return "unit"


# User-facing display names for test levels
TEST_LEVEL_DISPLAY = {
    "unit": "Unit",
    "component": "Stories",
    "api": "API",
    "e2e_web": "E2E Web",
    "e2e_mobile_wdio": "E2E Mobile",
    "e2e_mobile_detox": "UI Mobile",
    "feature_web": "BDD/Feature (Web)",
    "feature_mobile": "BDD/Feature (Mobile)",
    "contract": "Contract",
    "performance": "Perf",
}

# All test level keys in display order
ALL_TEST_LEVELS = list(TEST_LEVEL_DISPLAY.keys())

# Pattern descriptions for methodology section
TEST_LEVEL_PATTERNS_DESC = {
    "unit": "<code>*.test.*</code>, <code>*.spec.*</code>, <code>__tests__/</code>, <code>*Test.java</code>, <code>*_spec.rb</code>, <code>_test.py</code>",
    "component": "<code>*.stories.tsx</code>, <code>*.stories.ts</code> (Storybook)",
    "api": "Paths containing <code>/api/</code> with test markers, <code>*.api.test.*</code>",
    "e2e_web": "Paths containing <code>/e2e-web/</code>, <code>/web-e2e/</code>, <code>*.e2e.ts</code> (not in mobile paths)",
    "e2e_mobile_wdio": "Paths containing <code>/mobile-expo-e2e/</code>, <code>/e2e-mobile/</code>, <code>wdio.conf.*</code>",
    "e2e_mobile_detox": "<code>*.ui.test.ts</code>, <code>/ui-tests/</code>, <code>jest.detox.*</code>, <code>.detoxrc.*</code>",
    "feature_web": "<code>*.feature</code>, <code>*.steps.ts</code> in web E2E paths",
    "feature_mobile": "<code>*.feature</code>, <code>*.steps.ts</code> in mobile E2E paths",
    "contract": "<code>*.pact.*</code>, paths containing <code>/pact/</code> (Pact)",
    "performance": "Paths containing <code>/k6</code>, <code>*.k6.ts</code> (Grafana k6)",
}

# Badge CSS class for each test level
TEST_LEVEL_BADGE_CLASS = {
    "unit": "badge-unit",
    "component": "badge-component",
    "api": "badge-api",
    "e2e_web": "badge-e2e-web",
    "e2e_mobile_wdio": "badge-e2e-mobile-wdio",
    "e2e_mobile_detox": "badge-e2e-mobile-detox",
    "feature_web": "badge-feature",
    "feature_mobile": "badge-feature",
    "contract": "badge-contract",
    "performance": "badge-performance",
}

# ─── Repo Pre-Scan: Config files/dirs that indicate test level presence ──
# Maps test levels to file patterns that indicate the level exists in the repo
REPO_SCAN_INDICATORS = {
    "unit": ["jest.config", "vitest.config", "jest.preset", "test-setup.ts", "test-setup.mobile.tsx", ".rspec", "spec/", "src/test/java/", "src/test/", "pom.xml", "build.gradle", "tsconfig.test.json", "tsconfig.spec.json", "*.test.tsx", "*.test.ts", "*.spec.tsx", "*.spec.ts"],
    "component": [".storybook/", "*.stories.tsx", "*.stories.ts"],
    "api": ["apps/test/api/", "tests/api/", "api.test"],
    "e2e_web": ["playwright.config", "apps/test/web-e2e/", "tests/e2e-web/", "tests/e2e/"],
    "e2e_mobile_wdio": ["wdio.conf", "wdio-base.conf", "wdio-ios.conf", "wdio-android.conf", "mobile-expo-e2e/", "tests/e2e-mobile/", "wdio.saucelabs.conf"],
    "e2e_mobile_detox": [".detoxrc", "jest.detox", "ui-tests/"],
    "feature_web": ["tests/e2e-web/features/"],
    "feature_mobile": ["tests/e2e-mobile/features/"],
    "contract": ["pact/", ".pact.", "pact-broker", "pacttest", "pact.config", "pact-tests/", "contractTest/", "contract_tests", "PactIT"],
    "performance": ["k6", ".k6.ts", "k6-cwv"],
}

# Visual regression indicator (separate because it's a property of stories, not a test level)
VISUAL_REGRESSION_INDICATORS = ["happo.config"]

# ─── CI File Patterns ───────────────────────────────────────
# GitHub Actions
CI_GHA_RE = re.compile(r"^\.github/workflows/")
# Jenkins
CI_JENKINS_RE = re.compile(
    r"(^Jenkinsfile$|/Jenkinsfile$|^\.jenkins/|\.groovy$)",
    re.IGNORECASE,
)

def is_ci_file(filepath: str) -> bool:
    """Check if a file is a CI/workflow file (GHA or Jenkins)."""
    return bool(CI_GHA_RE.search(filepath) or CI_JENKINS_RE.search(filepath))


# Legacy prefixes (kept for backward compat but prefer is_ci_file)
CI_PREFIX = ".github/workflows/"

# ─── Non-Code File Classification ──────────────────────────
# Source code extensions (if a PR touches ANY of these, it's a "code" PR)
CODE_EXTENSIONS = {
    ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs",
    ".py", ".pyx",
    ".go",
    ".java", ".kt", ".scala",
    ".rb",
    ".rs",
    ".c", ".cpp", ".h", ".hpp",
    ".cs",
    ".swift",
    ".vue", ".svelte",
    ".sql",
    ".graphql", ".gql",
    ".proto",
    ".sh", ".bash", ".zsh",
    ".groovy",
}

# Documentation extensions (never code)
DOC_EXTENSIONS = {".md", ".txt", ".rst", ".adoc", ".rdoc"}

# Non-code directory prefixes
NON_CODE_DIRS = {
    ".github/",
    ".vscode/",
    ".idea/",
    "docs/",
    "doc/",
    ".husky/",
}

# Config filenames (basename match)
CONFIG_BASENAMES = {
    "package.json",
    "package-lock.json",
    "yarn.lock",
    "pnpm-lock.yaml",
    "tsconfig.json",
    "tsconfig.build.json",
    ".eslintrc",
    ".eslintrc.js",
    ".eslintrc.json",
    ".prettierrc",
    ".prettierrc.js",
    ".prettierrc.json",
    "prettier.config.js",
    "Dockerfile",
    "docker-compose.yml",
    "docker-compose.yaml",
    ".dockerignore",
    ".gitignore",
    ".gitattributes",
    ".editorconfig",
    ".env.example",
    ".env.sample",
    "Makefile",
    "Procfile",
    "renovate.json",
    ".nvmrc",
    ".node-version",
    ".python-version",
    "requirements.txt",
    "setup.py",
    "setup.cfg",
    "pyproject.toml",
    "jest.config.js",
    "jest.config.ts",
    "vitest.config.ts",
    "playwright.config.ts",
    "babel.config.js",
    "webpack.config.js",
    "vite.config.ts",
    "next.config.js",
    "next.config.mjs",
    "tailwind.config.js",
    "postcss.config.js",
    "turbo.json",
    "nx.json",
    "lerna.json",
}

# Config extensions (when NOT inside source dirs)
CONFIG_EXTENSIONS = {".yml", ".yaml", ".toml", ".ini", ".cfg", ".env"}

# Source directories (files in these with config extensions ARE code-adjacent)
SOURCE_DIRS = {"apps/", "packages/", "libs/", "src/", "services/"}


# ─── Description Scoring (Rules-Based) ─────────────────────
# CodeRabbit markers
CODERABBIT_START = "<!-- This is an auto-generated comment: release notes by coderabbit.ai -->"
CODERABBIT_END = "<!-- end of auto-generated comment: release notes by coderabbit.ai -->"

# Quality signal patterns
TESTING_KEYWORDS_RE = re.compile(
    r"\b(test|tests|tested|testing|verified|verification|validates?d?|QA|"
    r"unit\s*test|e2e|end.to.end|integration\s*test|regression|coverage)\b",
    re.IGNORECASE,
)
VISUAL_EVIDENCE_RE = re.compile(
    r"\b(screenshot|screen\s*shot|recording|screen\s*recording|"
    r"before\s*/?\s*after|visual|UI\s*change|demo)\b|"
    r"!\[.*?\]\(.*?\)|"
    r"https?://\S*\.(png|jpg|jpeg|gif|mp4|webm|mov)",
    re.IGNORECASE,
)
ACCEPTANCE_CRITERIA_RE = re.compile(
    r"\b(acceptance\s+criteria|AC\b|criteria\s+met|how\s+to\s+test|"
    r"steps?\s+to\s+(validate|verify|test|reproduce)|"
    r"validation\s+steps?|test\s+plan|what\s+to\s+check)\b",
    re.IGNORECASE,
)

# ─── HTML Report Thresholds ────────────────────────────────
# Test inclusion %
TEST_THRESHOLD_GOOD = 50
TEST_THRESHOLD_AVG = 25

# Failing CI %
CI_THRESHOLD_GOOD = 5
CI_THRESHOLD_AVG = 15

# Description score
DESC_THRESHOLD_GOOD = 3.0
DESC_THRESHOLD_AVG = 2.0

# ─── Cache ──────────────────────────────────────────────────
CACHE_FILENAME = "pr_data_v3.json"
