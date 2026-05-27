#!/usr/bin/env python3
"""
Step 0: Scan repository to discover which test levels exist.

Uses the GitHub tree API (1 call) to list all files and match against
known test level indicators (config files, test directories, etc.).

Outputs a JSON file with discovered test levels for the report to use.

Usage:
    python scan_repo.py --repo Mobile-Next/next-pwa-app [--github-base-url https://github.yourcompany.com]
"""

import argparse
import json
import os
import sys
from pathlib import Path

import httpx

from config import REPO_SCAN_INDICATORS, VISUAL_REGRESSION_INDICATORS, TEST_LEVEL_DISPLAY


def fetch_file_tree(repo, github_base_url=None):
    """Fetch the full file tree from GitHub REST API."""
    is_ghe = github_base_url and "github.yourcompany.com" in github_base_url

    if is_ghe:
        api_base = "https://github.yourcompany.com/api/v3"
        token = os.environ.get("GHE_TOKEN", "")
    else:
        api_base = "https://api.github.com"
        token = os.environ.get("GH_COM_TOKEN", os.environ.get("GITHUB_TOKEN", ""))

    headers = {"Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"

    with httpx.Client(headers=headers) as client:
        resp = client.get(f"{api_base}/repos/{repo}", timeout=30)
        if resp.status_code != 200:
            print(f"  Warning: Could not fetch repo info ({resp.status_code}): {resp.text[:200]}", file=sys.stderr)
            return []
        branch = resp.json().get("default_branch", "main")

        resp = client.get(
            f"{api_base}/repos/{repo}/git/trees/{branch}",
            params={"recursive": "1"},
            timeout=120,
        )
        if resp.status_code != 200:
            print(f"  Warning: Could not fetch file tree ({resp.status_code}): {resp.text[:200]}", file=sys.stderr)
            return []

        try:
            return [item["path"] for item in resp.json().get("tree", [])]
        except (KeyError, ValueError) as e:
            print(f"  Warning: Invalid response from tree API: {e}", file=sys.stderr)
            return []


def scan_for_test_levels(file_paths):
    """Match file paths against test level indicators."""
    discovered = {}

    for level, indicators in REPO_SCAN_INDICATORS.items():
        found_indicators = []
        for indicator in indicators:
            for fp in file_paths:
                if indicator.startswith("*"):
                    # Wildcard match (e.g., *.stories.tsx)
                    if fp.endswith(indicator[1:]):
                        found_indicators.append(fp)
                        break
                elif indicator.endswith("/"):
                    # Directory match — must appear as a path segment
                    dir_name = indicator.rstrip("/").lower()
                    fp_lower = fp.lower()
                    if f"/{dir_name}/" in f"/{fp_lower}/" or fp_lower.startswith(f"{dir_name}/"):
                        found_indicators.append(fp)
                        break
                else:
                    # Substring match — use path-segment awareness to avoid false positives
                    fp_lower = fp.lower()
                    ind_lower = indicator.lower()
                    if ind_lower in fp_lower:
                        idx = fp_lower.index(ind_lower)
                        before = fp_lower[idx - 1] if idx > 0 else "/"
                        # CamelCase indicators (starts with uppercase) match anywhere
                        # Path-segment indicators need boundary check
                        is_camel = indicator[0].isupper()
                        if is_camel or before in ("/", ".", "-", "_", " ") or idx == 0:
                            found_indicators.append(fp)
                            break

        if found_indicators:
            discovered[level] = {
                "display_name": TEST_LEVEL_DISPLAY[level],
                "indicators": found_indicators[:3],  # Keep up to 3 examples
            }

    # Check for visual regression
    has_visual = False
    for indicator in VISUAL_REGRESSION_INDICATORS:
        for fp in file_paths:
            if indicator in fp:
                has_visual = True
                break

    if has_visual and "component" in discovered:
        discovered["component"]["has_visual_regression"] = True
        discovered["component"]["display_name"] = "Stories (with Happo visual regression)"

    return discovered


def main():
    parser = argparse.ArgumentParser(description="Scan repository for test levels")
    parser.add_argument("--repo", required=True, help="Repository (owner/name)")
    parser.add_argument("--github-base-url", default=None, help="GitHub base URL (for GHE)")
    parser.add_argument("--output", default="repo_scan.json", help="Output file")
    args = parser.parse_args()

    print("=" * 60)
    print("Step 0: Repo Pre-Scan")
    print("=" * 60)
    print(f"  Repository: {args.repo}")

    file_paths = fetch_file_tree(args.repo, args.github_base_url)
    print(f"  Files in repo: {len(file_paths)}")

    if not file_paths:
        print("  Warning: No files found. Skipping scan — all test levels will be shown.")
        result = {"repo": args.repo, "discovered_levels": {}, "all_files_count": 0}
    else:
        discovered = scan_for_test_levels(file_paths)
        result = {
            "repo": args.repo,
            "discovered_levels": discovered,
            "all_files_count": len(file_paths),
        }
        print(f"  Discovered test levels ({len(discovered)}):")
        for level, info in discovered.items():
            print(f"    {info['display_name']}: {info['indicators'][0]}")

    with open(args.output, "w") as f:
        json.dump(result, f, indent=2)
    print(f"  Saved to: {args.output}")


if __name__ == "__main__":
    main()
