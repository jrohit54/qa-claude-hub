#!/usr/bin/env python3
"""
Test Strategy Audit — Repository Test Level Inventory & Distribution.

Scans a repository to identify all test levels, classify each test file,
analyze story files for visual regression (Happo) and component tests (play functions),
parse CI workflows, and produce structured JSON for report generation.

Usage:
    python3 audit_repo.py --repo Mobile-Next/next-pwa-app --github-base-url https://github.groupondev.com
    python3 audit_repo.py --repo groupon/groupon-monorepo
"""

import argparse
import base64
import json
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

# ─── Constants ────────────────────────────────────────────────────────────────

STORY_SAMPLE_MAX = 0  # 0 = read ALL stories (no sampling)

# ─── Test File Detection ──────────────────────────────────────────────────────

# File-level markers: the file itself IS a test (by name or extension)
TEST_FILE_MARKER_RE = re.compile(
    r"(\.test\.|\.spec\."
    r"|_test\.py$|test_.*\.py$"
    r"|\.stories\.(tsx?|jsx?)$"
    r"|\.pact\."
    r"|\.feature$|\.steps\.ts$"
    r"|Test\.java$|Tests\.java$|IT\.java$|Spec\.java$"
    r"|_spec\.rb$|_test\.rb$"
    r"|\.api\.test\."
    r"|\.e2e\.(ts|js)$"
    r"|\.ui\.test\.ts$"
    r"|\.k6\.(ts|js)$)",
    re.IGNORECASE,
)

# Code extensions — files in test directories must have one of these to count
CODE_EXTENSIONS_RE = re.compile(
    r"\.(tsx?|jsx?|mjs|cjs|py|rb|java|kt|scala|go|rs|feature)$",
    re.IGNORECASE,
)

# Directory markers: file lives in a test directory (but must also be a code file)
TEST_DIR_RE = re.compile(r"(__tests__/|/tests/|/test/|/ui-tests/)", re.IGNORECASE)


def is_test_file(fp):
    """Check if a file is a test file — either by name marker or by being code inside a test dir."""
    if TEST_FILE_MARKER_RE.search(fp):
        return True
    if TEST_DIR_RE.search(fp) and CODE_EXTENSIONS_RE.search(fp):
        return True
    return False

# Contract: path-based (case-insensitive) + Java class-name (case-SENSITIVE).
# The Pact[A-Z] pattern must be case-sensitive to avoid matching inside
# compound words like "CompactCard" where "pactC" would falsely match.
CONTRACT_PATH_RE = re.compile(
    r"(\.pact\."               # file.pact.test.ts (dot-delimited)
    r"|(?<![a-zA-Z])pact/"     # /pact/ directory (not preceded by letter)
    r"|/contractTest/"         # /contractTest/ directory
    r"|/contracts/.*(?:Pact|Contract)"
    r"|contract[_-]tests"      # contract_tests or contract-tests
    r")"
)
CONTRACT_CLASS_RE = re.compile(
    r"(?:Pact(?:IT|Test|Tests|Spec|Verification|Provider|Consumer|Config)\b)"
    r"|(?:Provider.*Pact|Consumer.*Pact)",
)

# Performance (k6): only actual test files in k6 directories
PERF_RE = re.compile(r"(\.k6\.(ts|js)$|/k6/.*\.(test|spec)\.(ts|js)$|/k6-.*\.(test|spec)\.)", re.IGNORECASE)

# Stories
STORIES_RE = re.compile(r"\.stories\.(tsx?|jsx?)$", re.IGNORECASE)

# BDD feature files
FEATURE_RE = re.compile(r"(\.feature$|\.steps\.ts$)", re.IGNORECASE)
MOBILE_CONTEXT_RE = re.compile(r"(e2e-mobile|mobile.*e2e|/wdio\b|appium)", re.IGNORECASE)

# Detox
DETOX_RE = re.compile(r"(\.ui\.test\.ts|/ui-tests/.*\.test\.|jest\.detox\.|\.detoxrc\.)", re.IGNORECASE)

# WDIO/Appium — only actual test/config directories, not lone config files
WDIO_DIR_RE = re.compile(r"(/mobile-expo-e2e/|/e2e-mobile/)", re.IGNORECASE)
WDIO_CONF_RE = re.compile(r"wdio\.conf\.", re.IGNORECASE)

# API
API_RE = re.compile(r"(/api/.*\.(test|spec)\.|\.api\.test\.|/api-tests?/)", re.IGNORECASE)

# E2E Web
E2E_WEB_RE = re.compile(r"(/e2e-web/|/web-e2e/|/e2e/(?!.*mobile))", re.IGNORECASE)
E2E_FILENAME_RE = re.compile(r"\.e2e\.(ts|js)$", re.IGNORECASE)


def classify_test_level(fp):
    """Classify a file path into a test level. Returns level key or None."""
    if not is_test_file(fp):
        return None

    # Contract (highest priority — very specific patterns)
    if CONTRACT_PATH_RE.search(fp) or CONTRACT_CLASS_RE.search(fp):
        return "contract"

    # Performance (k6)
    if PERF_RE.search(fp):
        return "performance"

    # Stories (classified as "stories" — subcategorized later by content analysis)
    if STORIES_RE.search(fp):
        return "stories"

    # BDD .feature files → fold into e2e_web / e2e_mobile_wdio
    # (BDD is an abstraction layer over Playwright/WDIO, not a separate level)
    if FEATURE_RE.search(fp):
        if MOBILE_CONTEXT_RE.search(fp):
            return "e2e_mobile_wdio"
        return "e2e_web"

    # Detox UI Mobile
    if DETOX_RE.search(fp):
        return "e2e_mobile_detox"

    # WDIO/Appium E2E Mobile — only actual test files in mobile directories
    if WDIO_DIR_RE.search(fp):
        if TEST_FILE_MARKER_RE.search(fp):
            return "e2e_mobile_wdio"
        return None  # config/helper file in mobile dir, not a test

    # wdio.conf alone = config file, not a test → skip
    if WDIO_CONF_RE.search(fp):
        return None

    # API tests — only files with test markers in API paths
    if API_RE.search(fp):
        return "api"

    # E2E Web — only actual test files (*.test.*, *.spec.*, *.e2e.*), not helpers/config
    if E2E_WEB_RE.search(fp):
        if TEST_FILE_MARKER_RE.search(fp):
            return "e2e_web"
        return None  # config/helper/data file in e2e dir, not a test

    # *.e2e.ts → web unless mobile context
    if E2E_FILENAME_RE.search(fp):
        if re.search(r"(mobile|detox|wdio|appium)", fp, re.IGNORECASE):
            return "e2e_mobile_wdio"
        return "e2e_web"

    # Default: unit (only if this file has a test marker in its name)
    if TEST_FILE_MARKER_RE.search(fp):
        return "unit"

    # File is in a test directory but has no test marker — it's a helper, not a test
    return None


TEST_LEVEL_DISPLAY = {
    "unit": "Unit",
    "stories": "Stories",
    "visual_regression": "Visual Regression",
    "component_test": "Component Test",
    "api": "API",
    "e2e_web": "E2E Web",
    "e2e_mobile_wdio": "E2E Mobile",
    "e2e_mobile_detox": "UI Mobile",
    "contract": "Contract",
    "performance": "Performance",
}

# Pyramid tier mapping for distribution chart
TIER_BASE = {"unit"}
TIER_MIDDLE = {"component_test", "visual_regression", "api", "contract"}
TIER_TOP = {"e2e_web", "e2e_mobile_wdio", "e2e_mobile_detox"}
TIER_SUPPLEMENTARY = {"performance"}
# "stories" without play/happo are NOT counted in the pyramid — they're documentation


# ─── Project Type Detection ───────────────────────────────────────────────────

def detect_project_type(file_paths):
    """Detect primary tech stack from file tree."""
    fp_lower = [f.lower() for f in file_paths]

    def has_any(*patterns):
        return any(re.search(p, f) for p in patterns for f in fp_lower)

    has_tsx = has_any(r"\.tsx$", r"\.jsx$")
    has_detox = has_any(r"\.detoxrc", r"jest\.detox")
    has_pom = has_any(r"pom\.xml$")
    has_gradle = has_any(r"build\.gradle$")
    has_gemfile = has_any(r"^gemfile$", r"/gemfile$")
    has_package = has_any(r"^package\.json$", r"/package\.json$")

    # Use file count thresholds to distinguish real stacks from utility scripts.
    # A handful of .py scripts in a Ruby project doesn't make it a Python project.
    MIN_STACK_FILES = 10

    def count_ext(*patterns):
        return sum(1 for f in fp_lower if any(re.search(p, f) for p in patterns))

    go_count = count_ext(r"\.go$")
    rb_count = count_ext(r"\.rb$")
    py_count = count_ext(r"\.py$")
    java_count = count_ext(r"\.java$", r"\.kt$", r"\.scala$")

    has_go = go_count >= MIN_STACK_FILES
    has_rb = rb_count >= MIN_STACK_FILES
    has_python = py_count >= MIN_STACK_FILES
    has_java = has_pom or has_gradle or java_count >= MIN_STACK_FILES

    # Count distinct backend stacks (package.json alone doesn't count —
    # it's tooling in Java/Ruby projects, not a separate stack).
    backend_stacks = sum([has_java, has_rb, has_python, has_go])

    # True monorepo: multiple distinct stacks or frontend + backend together
    # Check for multiple app/package directories as a monorepo signal
    has_apps_dir = any(re.search(r"^apps/[^/]+/", f) for f in fp_lower)
    has_packages_dir = any(re.search(r"^packages/[^/]+/", f) for f in fp_lower)
    has_multi_apps = has_apps_dir and has_packages_dir

    if backend_stacks >= 2 or (backend_stacks >= 1 and has_tsx):
        return "monorepo"
    # Frontend monorepo with multiple apps/packages AND mobile tests (e.g., next-pwa-app)
    if has_multi_apps and has_detox and has_tsx:
        return "monorepo"
    # Java/Kotlin
    if has_java:
        return "java"
    # Ruby
    if has_rb:
        return "ruby"
    # TypeScript/JavaScript frontend
    if has_package and has_tsx:
        return "frontend"
    if has_package:
        return "nodejs"
    if has_python:
        return "python"
    if has_go:
        return "go"
    return "unknown"


# Expected levels per project type — aligned with test-level-decision-tree.md
EXPECTED_LEVELS = {
    "frontend": {
        "required": ["unit", "stories", "e2e_web"],
        "recommended": ["component_test", "visual_regression"],
        "nice_to_have": ["api", "contract"],
    },
    "mobile": {
        "required": ["unit"],
        "recommended": ["e2e_mobile_wdio", "e2e_mobile_detox"],
        "nice_to_have": ["stories"],
    },
    "java": {
        "required": ["unit"],
        "recommended": ["api"],
        "nice_to_have": ["contract"],
    },
    "ruby": {
        "required": ["unit"],
        "recommended": ["api"],
        "nice_to_have": ["contract"],
    },
    "nodejs": {
        "required": ["unit"],
        "recommended": ["api"],
        "nice_to_have": ["contract"],
    },
    "python": {
        "required": ["unit"],
        "recommended": ["api"],
        "nice_to_have": [],
    },
    "go": {
        "required": ["unit"],
        "recommended": ["api"],
        "nice_to_have": [],
    },
    "monorepo": {
        "required": ["unit"],
        "recommended": ["api"],
        "nice_to_have": ["contract", "e2e_web"],
    },
    "unknown": {
        "required": ["unit"],
        "recommended": [],
        "nice_to_have": [],
    },
}


# ─── GitHub API Helpers ───────────────────────────────────────────────────────

GHE_HOSTNAME = "github.groupondev.com"


def _gh_api(endpoint, is_ghe, jq_filter=None, timeout=90):
    """Run a gh api call, adding --hostname for GHE repos."""
    cmd = ["gh", "api", endpoint]
    if is_ghe:
        cmd += ["--hostname", GHE_HOSTNAME]
    if jq_filter:
        cmd += ["--jq", jq_filter]
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)


def fetch_file_tree(repo, is_ghe):
    print(f"  Fetching file tree for {repo}...", flush=True)
    branch_r = _gh_api(f"repos/{repo}", is_ghe, jq_filter=".default_branch", timeout=30)
    branch = branch_r.stdout.strip() or "main"
    result = _gh_api(
        f"repos/{repo}/git/trees/{branch}?recursive=1",
        is_ghe,
        jq_filter='[.tree[] | select(.type == "blob") | .path]',
    )
    if result.returncode != 0:
        print(f"  Warning: tree fetch failed: {result.stderr.strip()[:200]}", file=sys.stderr)
        return []
    try:
        paths = json.loads(result.stdout)
        return [p for p in paths if isinstance(p, str)]
    except json.JSONDecodeError:
        print(f"  Warning: invalid JSON from tree API", file=sys.stderr)
        return []


def fetch_file_content(repo, path, is_ghe):
    """Fetch a single file's content via GitHub contents API."""
    result = _gh_api(f"repos/{repo}/contents/{path}", is_ghe, jq_filter=".content // empty", timeout=60)
    if result.returncode != 0 or not result.stdout.strip():
        return None
    try:
        b64 = result.stdout.strip().replace("\\n", "").replace("\n", "")
        return base64.b64decode(b64).decode("utf-8", errors="replace")
    except Exception:
        return None


# ─── Story Content Analysis ──────────────────────────────────────────────────

HAPPO_RE = re.compile(r"""happo\s*:\s*(true|\{)""", re.IGNORECASE)
PLAY_FN_RE = re.compile(r"""\bplay\s*:\s*(async\s*)?\(""")


def _batch_grep_stories(story_paths, repo, is_ghe, pattern, label):
    """Use GitHub search code API to find stories matching a pattern.

    Server-side search — one API call instead of N content fetches.
    Returns list of matching file paths, or None if search API fails.
    """
    search_query = f"{pattern} repo:{repo}"
    try:
        result = _gh_api(
            f"search/code?q={search_query}&per_page=100",
            is_ghe,
            jq_filter='[.items[].path]',
            timeout=60,
        )
    except subprocess.TimeoutExpired:
        return None

    if result.returncode != 0:
        print(f"    Search API failed for '{label}', falling back to content API", file=sys.stderr, flush=True)
        return None

    try:
        paths = json.loads(result.stdout)
        story_set = set(story_paths)
        return [p for p in paths if p in story_set]
    except (json.JSONDecodeError, KeyError):
        return None


def analyze_stories(story_paths, repo, is_ghe):
    """Detect visual regression (happo) and component tests (play functions) in stories.

    Uses GitHub search code API for speed (2 API calls instead of N).
    Falls back to individual content reads if search API fails.

    Returns: {
        "total": int,
        "sampled": int,
        "with_happo": int,
        "with_play": int,
        "happo_files": [str],
        "play_files": [str],
    }
    """
    result = {
        "total": len(story_paths),
        "sampled": len(story_paths),
        "with_happo": 0,
        "with_play": 0,
        "happo_files": [],
        "play_files": [],
    }

    if not story_paths:
        return result

    # ── Fast path: batch grep via GitHub search code API ──
    happo_matches = _batch_grep_stories(story_paths, repo, is_ghe, "happo", "happo")
    play_matches = _batch_grep_stories(story_paths, repo, is_ghe, "play+async", "play")

    if happo_matches is not None and play_matches is not None:
        result["with_happo"] = len(happo_matches)
        result["happo_files"] = happo_matches[:5]
        result["with_play"] = len(play_matches)
        result["play_files"] = play_matches[:5]
        return result

    # ── Slow fallback: read each file individually ──
    print(f"    Falling back to individual file reads ({len(story_paths)} files)...", flush=True)
    read_failures = 0
    for i, fp in enumerate(story_paths):
        if (i + 1) % 50 == 0:
            print(f"    Progress: {i+1}/{len(story_paths)} (happo={result['with_happo']}, play={result['with_play']})", flush=True)
        try:
            content = fetch_file_content(repo, fp, is_ghe)
        except Exception as e:
            read_failures += 1
            if read_failures <= 3:
                print(f"    Warning: failed to read {fp}: {e}", flush=True)
            continue
        if not content:
            continue

        if HAPPO_RE.search(content):
            result["with_happo"] += 1
            if len(result["happo_files"]) < 5:
                result["happo_files"].append(fp)

        if PLAY_FN_RE.search(content):
            result["with_play"] += 1
            if len(result["play_files"]) < 5:
                result["play_files"].append(fp)

    if read_failures:
        print(f"    {read_failures} files could not be read (timeout or error)", flush=True)

    return result


# ─── CI Summary (lightweight — just count workflows, no content reading) ─────

def summarize_ci(file_paths):
    """Count CI workflow files without reading their content."""
    gha = [fp for fp in file_paths if fp.startswith(".github/workflows/") and fp.endswith((".yml", ".yaml"))]
    has_jenkinsfile = any("Jenkinsfile" in fp for fp in file_paths)
    return {"total_workflows": len(gha), "has_jenkinsfile": has_jenkinsfile}


# ─── Missing Level Analysis ──────────────────────────────────────────────────

def analyze_missing_levels(discovered_levels, project_type, story_analysis, has_bdd):
    """Determine missing levels based on the Test Level Decision Tree.

    Returns: {"required_missing": [...], "recommended_missing": [...]}
    """
    expectations = EXPECTED_LEVELS.get(project_type, EXPECTED_LEVELS["unknown"])
    effective = set(discovered_levels)

    # BDD .feature files are already folded into e2e_web/e2e_mobile_wdio
    # Story subcategories
    if story_analysis["with_happo"] > 0:
        effective.add("visual_regression")
    if story_analysis["with_play"] > 0:
        effective.add("component_test")

    # For mobile: either wdio OR detox satisfies mobile E2E
    if project_type == "mobile":
        mobile_e2e_present = "e2e_mobile_wdio" in effective or "e2e_mobile_detox" in effective
        required_missing = []
        for lv in expectations["required"]:
            if lv == "e2e_mobile_wdio" and mobile_e2e_present:
                continue
            if lv == "e2e_mobile_detox" and mobile_e2e_present:
                continue
            if lv not in effective:
                required_missing.append(lv)
        recommended_missing = [lv for lv in expectations["recommended"] if lv not in effective]
    else:
        required_missing = [lv for lv in expectations["required"] if lv not in effective]
        recommended_missing = [lv for lv in expectations["recommended"] if lv not in effective]

    # Special case: if frontend project has Happo configured but very few stories
    # with happo: true, still recommend visual regression expansion
    if project_type in ("frontend", "monorepo"):
        vr_count = story_analysis.get("with_happo", 0)
        total_stories = story_analysis.get("total", 0)
        if total_stories > 20 and vr_count < total_stories * 0.1:
            if "visual_regression" not in recommended_missing and "visual_regression" not in required_missing:
                recommended_missing.append("visual_regression")

    return {
        "required_missing": required_missing,
        "recommended_missing": recommended_missing,
    }


# ─── Monorepo Package Analysis ────────────────────────────────────────────────

# Common top-level dirs that contain packages/apps in a monorepo
PACKAGE_DIRS = ("apps/", "packages/", "services/", "libs/")

# Minimum source files for a package to be "significant"
MIN_PACKAGE_SOURCE_FILES = 20


def analyze_monorepo_packages(file_paths, level_counts_by_package=None):
    """Detect significant FE packages in a monorepo and check their test coverage.

    Returns list of:
      {"name": str, "type": "frontend"|"backend", "source_files": int, "test_files": int,
       "has_unit": bool, "has_stories": bool, "has_component_test": bool, "has_visual_regression": bool}
    """
    packages = defaultdict(lambda: {
        "source_files": 0, "test_files": 0,
        "tsx_count": 0, "ts_count": 0, "py_count": 0, "java_count": 0, "rb_count": 0, "go_count": 0,
        "has_unit": False, "has_stories": False, "has_storybook_dir": False,
    })

    for fp in file_paths:
        # Extract package name: apps/foo/bar.ts → apps/foo
        parts = fp.split("/")
        if len(parts) < 3:
            continue
        prefix = parts[0] + "/"
        if prefix not in PACKAGE_DIRS:
            continue
        pkg_name = f"{parts[0]}/{parts[1]}"

        pkg = packages[pkg_name]
        fp_lower = fp.lower()

        # Count source files by extension
        if re.search(r"\.(tsx|jsx)$", fp_lower):
            pkg["tsx_count"] += 1
            pkg["source_files"] += 1
        elif re.search(r"\.ts$", fp_lower) and not re.search(r"\.(test|spec|stories)\.", fp_lower):
            pkg["ts_count"] += 1
            pkg["source_files"] += 1
        elif re.search(r"\.py$", fp_lower):
            pkg["py_count"] += 1
            pkg["source_files"] += 1
        elif re.search(r"\.java$", fp_lower):
            pkg["java_count"] += 1
            pkg["source_files"] += 1
        elif re.search(r"\.rb$", fp_lower):
            pkg["rb_count"] += 1
            pkg["source_files"] += 1
        elif re.search(r"\.go$", fp_lower):
            pkg["go_count"] += 1
            pkg["source_files"] += 1

        # Check test presence
        level = classify_test_level(fp)
        if level:
            pkg["test_files"] += 1
            if level == "unit":
                pkg["has_unit"] = True
            elif level == "stories":
                pkg["has_stories"] = True

        # Storybook directory
        if ".storybook/" in fp:
            pkg["has_storybook_dir"] = True

    # Classify packages and filter to significant ones
    result = []
    for name, pkg in sorted(packages.items()):
        if pkg["source_files"] < MIN_PACKAGE_SOURCE_FILES:
            continue

        # Determine package type
        if pkg["tsx_count"] >= 10 or (pkg["tsx_count"] >= 5 and pkg["has_storybook_dir"]):
            pkg_type = "frontend"
        elif pkg["java_count"] >= 10:
            pkg_type = "backend_java"
        elif pkg["rb_count"] >= 10:
            pkg_type = "backend_ruby"
        elif pkg["py_count"] >= 10:
            pkg_type = "backend_python"
        elif pkg["go_count"] >= 10:
            pkg_type = "backend_go"
        elif pkg["ts_count"] >= 10:
            pkg_type = "backend_ts"
        else:
            pkg_type = "other"

        result.append({
            "name": name,
            "type": pkg_type,
            "source_files": pkg["source_files"],
            "test_files": pkg["test_files"],
            "has_unit": pkg["has_unit"],
            "has_stories": pkg["has_stories"],
            "has_storybook_dir": pkg["has_storybook_dir"],
            "test_ratio": round(pkg["test_files"] / pkg["source_files"] * 100, 1) if pkg["source_files"] else 0,
        })

    return result


# ─── Main Audit Logic ────────────────────────────────────────────────────────

def run_audit(repo, is_ghe):
    print(f"\n{'='*60}", flush=True)
    print(f"Auditing: {repo}", flush=True)
    print(f"{'='*60}", flush=True)

    result = {
        "repo": repo,
        "is_ghe": is_ghe,
        "github_base_url": "https://github.groupondev.com" if is_ghe else "https://github.com",
        "error": None,
        "project_type": "unknown",
        "all_files_count": 0,
        "test_files_count": 0,
        "level_counts": {},
        "level_examples": {},
        "story_analysis": {},
        "ci_summary": {},
        "missing_levels": {},
        "has_bdd": False,
        "frameworks_detected": [],
    }

    # ── Step 1: Fetch file tree ──
    file_paths = fetch_file_tree(repo, is_ghe)
    if not file_paths:
        result["error"] = "Could not fetch file tree"
        return result

    result["all_files_count"] = len(file_paths)
    print(f"  Total files: {len(file_paths)}", flush=True)

    # ── Step 2: Detect project type ──
    project_type = detect_project_type(file_paths)
    result["project_type"] = project_type
    print(f"  Project type: {project_type}", flush=True)

    # ── Step 3: Classify all test files ──
    level_counts = defaultdict(int)
    level_examples = defaultdict(list)
    story_paths = []

    for fp in file_paths:
        level = classify_test_level(fp)
        if level:
            level_counts[level] += 1
            if len(level_examples[level]) < 5:
                level_examples[level].append(fp)
            if level == "stories":
                story_paths.append(fp)

    result["test_files_count"] = sum(level_counts.values())
    result["level_counts"] = dict(level_counts)
    result["level_examples"] = dict(level_examples)

    print(f"  Test files: {result['test_files_count']}", flush=True)
    for level, count in sorted(level_counts.items(), key=lambda x: -x[1]):
        print(f"    {TEST_LEVEL_DISPLAY.get(level, level)}: {count}", flush=True)

    # ── Step 4: Detect BDD usage ──
    has_bdd = any(fp.endswith(".feature") for fp in file_paths)
    result["has_bdd"] = has_bdd
    if has_bdd:
        print(f"  BDD .feature files detected", flush=True)

    # ── Step 5: Analyze stories for happo + play functions ──
    print(f"  Analyzing {len(story_paths)} story files (sample up to {STORY_SAMPLE_MAX})...", flush=True)
    story_analysis = analyze_stories(story_paths, repo, is_ghe)
    result["story_analysis"] = story_analysis

    if story_analysis["with_happo"] > 0:
        # Extrapolate if sampled
        if story_analysis["sampled"] < story_analysis["total"]:
            est = int(story_analysis["with_happo"] / story_analysis["sampled"] * story_analysis["total"])
            print(f"    Visual regression (happo): {story_analysis['with_happo']}/{story_analysis['sampled']} sampled → ~{est} estimated", flush=True)
        else:
            print(f"    Visual regression (happo): {story_analysis['with_happo']}/{story_analysis['total']}", flush=True)
    else:
        print(f"    Visual regression (happo): none detected", flush=True)

    if story_analysis["with_play"] > 0:
        if story_analysis["sampled"] < story_analysis["total"]:
            est = int(story_analysis["with_play"] / story_analysis["sampled"] * story_analysis["total"])
            print(f"    Component tests (play fn): {story_analysis['with_play']}/{story_analysis['sampled']} sampled → ~{est} estimated", flush=True)
        else:
            print(f"    Component tests (play fn): {story_analysis['with_play']}/{story_analysis['total']}", flush=True)
    else:
        print(f"    Component tests (play fn): none detected", flush=True)

    # ── Step 6: Detect frameworks ──
    fp_lower = [f.lower() for f in file_paths]
    frameworks = []
    framework_checks = [
        ("Vitest", r"vitest\.config"),
        ("Jest", r"jest\.config"),
        ("React Testing Library", r"@testing-library/react"),
        ("Playwright", r"playwright\.config"),
        ("Playwright-BDD", r"playwright-bdd|\.feature$"),
        ("Storybook", r"\.storybook/"),
        ("Happo", r"happo\.config"),
        ("Detox", r"\.detoxrc"),
        ("Appium/WebdriverIO", r"wdio\.conf"),
        ("Pact", r"pact\.(config|broker)|\.pact\."),
        ("k6", r"/k6/|\.k6\."),
        ("JUnit", r"src/test/java/"),
        ("RSpec", r"\.rspec|spec/"),
        ("pytest", r"pytest\.ini|conftest\.py"),
    ]
    for name, pattern in framework_checks:
        if any(re.search(pattern, f, re.IGNORECASE) for f in fp_lower):
            frameworks.append(name)
    result["frameworks_detected"] = frameworks
    print(f"  Frameworks: {', '.join(frameworks) if frameworks else 'none detected'}", flush=True)

    # ── Step 7: CI summary (lightweight) ──
    ci = summarize_ci(file_paths)
    result["ci_summary"] = ci
    ci_label = f"{ci['total_workflows']} GHA workflows"
    if ci["has_jenkinsfile"]:
        ci_label += " + Jenkinsfile"
    print(f"  CI: {ci_label}", flush=True)

    # ── Step 8: Project category flags for report ──
    result["has_frontend"] = project_type in ("frontend", "mobile", "monorepo")

    # ── Step 9: Monorepo package analysis ──
    package_analysis = []
    if project_type == "monorepo":
        package_analysis = analyze_monorepo_packages(file_paths)
        result["package_analysis"] = package_analysis
        fe_packages = [p for p in package_analysis if p["type"] == "frontend"]
        be_packages = [p for p in package_analysis if p["type"].startswith("backend")]
        if package_analysis:
            print(f"  Significant packages: {len(package_analysis)} ({len(fe_packages)} FE, {len(be_packages)} BE)", flush=True)
            for pkg in package_analysis:
                flag = " ⚠️ LOW" if pkg["test_ratio"] < 10 else ""
                print(f"    {pkg['name']}: {pkg['type']} — {pkg['source_files']} src, {pkg['test_files']} tests ({pkg['test_ratio']}%){flag}", flush=True)

    # ── Step 10: Missing level analysis ──
    discovered = set(level_counts.keys())
    missing = analyze_missing_levels(discovered, project_type, story_analysis, has_bdd)

    # For monorepos: check FE packages specifically
    if project_type == "monorepo" and package_analysis:
        fe_pkgs = [p for p in package_analysis if p["type"] == "frontend"]
        undertest_fe = [p for p in fe_pkgs if p["test_ratio"] < 10]
        if undertest_fe:
            pkg_names = ", ".join(p["name"] for p in undertest_fe)
            # FE packages need unit tests, stories, component tests, visual regression
            if not all(p["has_unit"] for p in undertest_fe):
                if "unit" not in missing["recommended_missing"]:
                    missing["recommended_missing"].append("unit")
            if not all(p["has_stories"] for p in undertest_fe):
                if "stories" not in missing["recommended_missing"]:
                    missing["recommended_missing"].append("stories")
            if "component_test" not in missing["recommended_missing"]:
                missing["recommended_missing"].append("component_test")
            if "visual_regression" not in missing["recommended_missing"]:
                missing["recommended_missing"].append("visual_regression")
            result["undertest_fe_packages"] = [p["name"] for p in undertest_fe]
            print(f"  ⚠️  Undertested FE packages: {pkg_names}", flush=True)

    result["missing_levels"] = missing

    if missing["required_missing"]:
        print(f"  Required missing: {', '.join(TEST_LEVEL_DISPLAY.get(l, l) for l in missing['required_missing'])}", flush=True)
    if missing["recommended_missing"]:
        print(f"  Recommended missing: {', '.join(TEST_LEVEL_DISPLAY.get(l, l) for l in missing['recommended_missing'])}", flush=True)

    # ── Step 11: Compute distribution tiers ──
    # Only count actual tests in the pyramid (not plain stories without play/happo)
    pyramid_counts = {}
    for level, count in level_counts.items():
        if level == "stories":
            continue  # stories are subcategorized below
        pyramid_counts[level] = count

    # Add subcategorized story counts
    if story_analysis["sampled"] > 0 and story_analysis["total"] > 0:
        ratio = story_analysis["total"] / story_analysis["sampled"] if story_analysis["sampled"] > 0 else 1
        vr_count = int(story_analysis["with_happo"] * ratio)
        ct_count = int(story_analysis["with_play"] * ratio)
        if vr_count > 0:
            pyramid_counts["visual_regression"] = vr_count
        if ct_count > 0:
            pyramid_counts["component_test"] = ct_count

    base_total = sum(v for k, v in pyramid_counts.items() if k in TIER_BASE)
    middle_total = sum(v for k, v in pyramid_counts.items() if k in TIER_MIDDLE)
    top_total = sum(v for k, v in pyramid_counts.items() if k in TIER_TOP)
    supp_total = sum(v for k, v in pyramid_counts.items() if k in TIER_SUPPLEMENTARY)
    pyramid_total = base_total + middle_total + top_total + supp_total

    result["distribution"] = {
        "pyramid_counts": pyramid_counts,
        "pyramid_total": pyramid_total,
        "base": {"count": base_total, "pct": round(base_total / pyramid_total * 100, 1) if pyramid_total else 0},
        "middle": {"count": middle_total, "pct": round(middle_total / pyramid_total * 100, 1) if pyramid_total else 0},
        "top": {"count": top_total, "pct": round(top_total / pyramid_total * 100, 1) if pyramid_total else 0},
        "supplementary": {"count": supp_total, "pct": round(supp_total / pyramid_total * 100, 1) if pyramid_total else 0},
    }

    print(f"\n  Distribution (pyramid files only, excl. plain stories):", flush=True)
    print(f"    Base (Unit):   {base_total} ({result['distribution']['base']['pct']}%)", flush=True)
    print(f"    Middle (Comp/VR/API/Contract): {middle_total} ({result['distribution']['middle']['pct']}%)", flush=True)
    print(f"    Top (E2E):     {top_total} ({result['distribution']['top']['pct']}%)", flush=True)
    if supp_total:
        print(f"    Supplementary (Perf): {supp_total}", flush=True)

    return result


# ─── Entry Point ──────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Audit repository test strategy")
    parser.add_argument("--repo", required=True, help="owner/repo")
    parser.add_argument("--github-base-url", default=None,
                        help="GHE base URL (omit for public github.com)")
    parser.add_argument("--output", default=None, help="Output JSON file")
    args = parser.parse_args()

    is_ghe = bool(args.github_base_url and "github.groupondev.com" in args.github_base_url)

    audit = run_audit(args.repo, is_ghe)

    output_path = args.output or f"audit_{args.repo.replace('/', '_')}.json"
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(audit, f, indent=2)
    print(f"\nAudit saved to: {output_path}")


if __name__ == "__main__":
    main()
