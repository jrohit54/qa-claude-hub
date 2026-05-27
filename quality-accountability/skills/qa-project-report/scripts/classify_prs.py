#!/usr/bin/env python3
"""
Step 2: Classify PRs — apply filters and categorize each PR.

Filters:
  - Environment promotion promotion PRs (excluded entirely)
  - Bot accounts (excluded entirely)

Classifications:
  - PR type: code / config-only / docs-only / ci-only / mixed-non-code
  - Test levels: unit, component, api, e2e_web, e2e_mobile_wdio, e2e_mobile_detox,
                 feature_web, feature_mobile, contract, performance
  - CI status: passing / failing / unknown + failed check names

Usage:
    python classify_prs.py [--cache-dir DIR] [--output classified_prs.json]

Outputs:
    classified_prs.json  (filtered + classified PR data)
"""

import argparse
import json
import os
import re
from pathlib import Path

from config import (
    CACHE_FILENAME,
    BOT_SUFFIXES, BOT_NAMES,
    STG_PRD_TITLE_RE, STG_PRD_HEAD_REF, STG_PRD_BASE_REF, STG_PRD_BODY_RE,
    TEST_FILE_RE, ALL_TEST_LEVELS, classify_test_level, is_ci_file,
    CODE_EXTENSIONS, DOC_EXTENSIONS, NON_CODE_DIRS, CONFIG_BASENAMES,
    CONFIG_EXTENSIONS, SOURCE_DIRS,
)


# ─── Filters ───────────────────────────────────────────────

def is_bot(login):
    """Check if a GitHub login belongs to a bot account."""
    if any(login.endswith(s) for s in BOT_SUFFIXES):
        return True
    return login.lower() in BOT_NAMES


def is_stg_prd_pr(title, body, head_ref, base_ref):
    """Check if a PR is a Environment promotion promotion (should be excluded)."""
    # Title: "STG -> PRD" anywhere
    if title and STG_PRD_TITLE_RE.search(title):
        return True
    # Branch: staging → production
    if head_ref == STG_PRD_HEAD_REF and base_ref == STG_PRD_BASE_REF:
        return True
    # Body: legacy auto-generated pattern
    if body and STG_PRD_BODY_RE.search(body):
        return True
    return False


# ─── Non-Code Classification ──────────────────────────────

def is_code_file(path):
    """Returns True if this file is actual source/test code."""
    # Check non-code directory prefixes
    for prefix in NON_CODE_DIRS:
        if path.startswith(prefix):
            return False

    basename = os.path.basename(path)
    ext = os.path.splitext(path)[1].lower()

    # Check known config filenames
    if basename in CONFIG_BASENAMES:
        return False

    # Check doc extensions
    if ext in DOC_EXTENSIONS:
        return False

    # YAML/TOML/INI files: config unless inside source dirs
    if ext in CONFIG_EXTENSIONS:
        in_source = any(path.startswith(p) for p in SOURCE_DIRS)
        return in_source

    # Lock files
    if basename.endswith(".lock") or basename.endswith("-lock.json"):
        return False

    # Check if it has a known code extension
    if ext in CODE_EXTENSIONS:
        return True

    # Files with no extension or unknown extensions: assume code-adjacent
    # (e.g., scripts, binaries, etc.)
    return True


def classify_pr_type(filenames):
    """Classify a PR based on its changed files.

    Returns one of:
      "code"            — at least one source code file
      "config-only"     — only config files (package.json, tsconfig, etc.)
      "docs-only"       — only documentation files (.md, .txt, etc.)
      "ci-only"         — only CI workflow files (.github/workflows/, Jenkinsfile, etc.)
      "mixed-non-code"  — mix of config/docs/ci but no source code
    """
    if not filenames:
        return "code"  # Default to code if we can't determine

    has_code = False
    has_config = False
    has_docs = False
    has_ci = False

    for path in filenames:
        if is_ci_file(path):
            has_ci = True
        elif is_code_file(path):
            has_code = True
        else:
            ext = os.path.splitext(path)[1].lower()
            if ext in DOC_EXTENSIONS:
                has_docs = True
            else:
                has_config = True

    if has_code:
        return "code"
    if has_ci and not has_config and not has_docs:
        return "ci-only"
    if has_docs and not has_config and not has_ci:
        return "docs-only"
    if has_config and not has_docs and not has_ci:
        return "config-only"
    return "mixed-non-code"


# ─── Test Classification ──────────────────────────────────

def classify_test_files(filenames):
    """Classify test files in a PR's changed files.

    Returns dict with:
      has_tests: bool (any test file changed)
      has_ci_changes: bool
      test_levels: set of matched test level keys
      Plus individual has_<level> booleans for each level
    """
    result = {
        "has_tests": False,
        "has_ci_changes": False,
        "test_levels": set(),
    }
    # Initialize all has_<level> fields
    for level in ALL_TEST_LEVELS:
        result[f"has_{level}"] = False

    for path in filenames:
        # CI changes (GHA + Jenkins)
        if is_ci_file(path):
            result["has_ci_changes"] = True

        # Test file detection and level classification
        level = classify_test_level(path)
        if level:
            result["has_tests"] = True
            result["test_levels"].add(level)
            result[f"has_{level}"] = True

    return result


# ─── CI State Normalization ───────────────────────────────

def normalize_ci_state(entry):
    """Normalize CI state from raw PR data.

    Returns:
      ci_state: "pass", "fail", or "unknown"
      ci_failing: bool (True only for confirmed failures)
      failed_checks: list of check names
    """
    ci_state = entry.get("ci_state", "")
    ci_failing = entry.get("ci_failing", False)
    failed_checks = entry.get("failed_checks", [])

    # If failed_checks is empty, try extracting from all_checks (GraphQL format)
    if not failed_checks:
        all_checks = entry.get("all_checks", [])
        failed_checks = [
            c["name"] for c in all_checks
            if (c.get("conclusion") or "").upper() in ("FAILURE", "TIMED_OUT", "ACTION_REQUIRED")
            and c.get("name")
        ]

    # If ci_state is PENDING or empty, the check-run data wasn't available.
    # Since these are merged PRs, PENDING just means data was unavailable.
    if ci_state.upper() in ("PENDING", ""):
        return "unknown", False, []

    # Check both the ci_failing flag AND the ci_state string value
    # (some data sources only set ci_state without ci_failing)
    if ci_failing or ci_state.upper() in ("FAILURE", "ERROR"):
        return "fail", True, failed_checks

    if ci_state.upper() == "SUCCESS":
        return "pass", False, []

    return "unknown", False, []


# ─── Main ─────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Classify PRs with filters")
    parser.add_argument("--cache-dir", default=".pr_cache", help="Cache directory")
    parser.add_argument("--output", default="classified_prs.json", help="Output file")
    args = parser.parse_args()

    cache_dir = Path(args.cache_dir)
    cache_file = cache_dir / CACHE_FILENAME

    print("=" * 60)
    print("Step 2: Classify PRs")
    print("=" * 60)

    # Load cached PR data
    if not cache_file.exists():
        print(f"  ERROR: Cache file not found: {cache_file}")
        print("  Run fetch_graphql.py first.")
        return

    with open(cache_file) as f:
        cache = json.load(f)

    # fetch_prs.py outputs a list; legacy fetch_graphql.py outputs a dict
    if isinstance(cache, list):
        cache = {f"{pr.get('repo', '')}/{pr['pr_num']}": pr for pr in cache}

    total = len(cache)
    print(f"  Loaded {total} cached PRs")

    # Process each PR
    classified = []
    excluded_bots = 0
    excluded_stg_prd = 0
    excluded_skipped = 0

    for pr_key, entry in cache.items():
        if entry.get("skipped"):
            excluded_skipped += 1
            continue

        author = entry.get("author", "")
        title = entry.get("title", "")
        body = entry.get("description", "")
        head_ref = entry.get("head_ref", "")
        base_ref = entry.get("base_ref", "")
        filenames = entry.get("filenames") or entry.get("files", [])

        # Filter: bots
        if is_bot(author):
            excluded_bots += 1
            continue

        # Filter: Environment promotion
        if is_stg_prd_pr(title, body, head_ref, base_ref):
            excluded_stg_prd += 1
            continue

        # Classify PR type
        pr_type = classify_pr_type(filenames)

        # Classify test files
        test_info = classify_test_files(filenames)

        # Whether test inclusion metric applies (only for code PRs)
        test_applicable = pr_type == "code"

        # Normalize CI state
        ci_state, ci_failing, failed_checks = normalize_ci_state(entry)

        # Convert test_levels set to sorted list for JSON serialization
        test_levels = sorted(test_info.pop("test_levels"))

        classified.append({
            "pr_num": entry["pr_num"],
            "repo": entry.get("repo", ""),
            "author": author,
            "title": title,
            "description": body,
            "head_ref": head_ref,
            "base_ref": base_ref,
            "file_count": entry.get("file_count", len(filenames)),
            "files": filenames,  # Preserve original file paths
            "pr_type": pr_type,
            "test_applicable": test_applicable,
            "test_levels": test_levels,
            **test_info,
            "ci_state": ci_state,
            "ci_failing": ci_failing,
            "failed_checks": failed_checks,
        })

    # Summary
    print(f"\n  Results:")
    print(f"    Total in cache:       {total}")
    print(f"    Excluded (skipped):   {excluded_skipped}")
    print(f"    Excluded (bots):      {excluded_bots}")
    print(f"    Excluded (Env Promotion):   {excluded_stg_prd}")
    print(f"    Classified PRs:       {len(classified)}")

    # PR type breakdown
    from collections import Counter
    type_counts = Counter(pr["pr_type"] for pr in classified)
    print(f"\n  PR Type Breakdown:")
    for ptype, count in type_counts.most_common():
        print(f"    {ptype}: {count}")

    # Test level breakdown
    level_counts = Counter()
    for pr in classified:
        for level in pr.get("test_levels", []):
            level_counts[level] += 1
    if level_counts:
        print(f"\n  Test Level Breakdown (PRs touching each level):")
        for level, count in level_counts.most_common():
            from config import TEST_LEVEL_DISPLAY
            display = TEST_LEVEL_DISPLAY.get(level, level)
            print(f"    {display}: {count}")

    # Write output
    output_path = Path(args.output)
    with open(output_path, "w") as f:
        json.dump(classified, f, indent=2)
    print(f"\n  Classified data written to: {output_path}")


if __name__ == "__main__":
    main()
