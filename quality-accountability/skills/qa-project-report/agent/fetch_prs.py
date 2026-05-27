#!/usr/bin/env python3
"""
Multi-repo PR fetcher with GHE support.

Wraps scripts/fetch_graphql.py to support:
- Multiple repos in a single run (comma-separated)
- GHE repos (github.yourcompany.com) alongside github.com repos
- Automatic GH_TOKEN routing per repo

Usage:
    python fetch_prs.py --repos owner/repo1,owner/repo2
                        --start 2026-01-01 --end 2026-03-31
                        --output ../scripts/.pr_cache/pr_data_v3.json
"""

import argparse
import json
import os
import sys
from pathlib import Path

import httpx
import yaml

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))


def _load_config():
    cfg_path = Path(__file__).parent / "config.yaml"
    try:
        with open(cfg_path) as f:
            return yaml.safe_load(f) or {}
    except FileNotFoundError:
        return {}


def _gh_env(is_ghe: bool) -> dict:
    """Return subprocess env with the correct GH_TOKEN for local runs.
    In GHA, GH_TOKEN is already injected — this is a no-op."""
    env = os.environ.copy()
    if "GH_TOKEN" not in env and "GITHUB_TOKEN" not in env:
        token = (
            env.get("GHE_TOKEN") if is_ghe
            else (env.get("GH_COM_TOKEN") or env.get("GITHUB_PERSONAL_ACCESS_TOKEN"))
        )
        if token:
            env["GH_TOKEN"] = token
    return env


def _detect_host(repo: str) -> tuple[bool, dict]:
    """Probe github.com to determine where the repo lives.
    Returns (is_ghe, env)."""
    com_env = _gh_env(is_ghe=False)
    token = com_env.get("GH_TOKEN", "")
    headers = {"Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    try:
        resp = httpx.get(f"https://api.github.com/repos/{repo}", headers=headers, timeout=15)
        # 200 = authenticated, 401/403 = exists but needs auth — all confirm github.com.
        # 401 is expected when GH_COM_TOKEN is unset; we still know the host.
        if resp.status_code in (200, 401, 403):
            print(f"  Detected host: github.com")
            return False, com_env
    except Exception:
        pass
    print(f"  Detected host: github.yourcompany.com (GHE)")
    return True, _gh_env(is_ghe=True)


def fetch_all_prs(repo: str, start: str, end: str, is_ghe: bool, env: dict) -> list:
    """Delegate to the existing fetch_graphql.py for a single repo."""
    from fetch_graphql import fetch_all_prs as _fetch, fetch_extra_files

    # fetch_graphql reads GH_HOST/GH_TOKEN from the environment to route API calls.
    prev_host = os.environ.get("GH_HOST")
    prev_token = os.environ.get("GH_TOKEN")
    try:
        if is_ghe:
            os.environ["GH_HOST"] = "github.yourcompany.com"
        os.environ["GH_TOKEN"] = env.get("GH_TOKEN", prev_token or "")
        prs = _fetch(repo, start, end)

        truncated = [p["pr_num"] for p in prs if p.get("files_truncated")]
        if truncated:
            print(f"  {len(truncated)} PRs have >100 files, fetching extras via REST...")
            extra = fetch_extra_files(repo, truncated)
            for pr in prs:
                if pr["pr_num"] in extra:
                    pr["files"] = extra[pr["pr_num"]]
                    pr["files_truncated"] = False
    finally:
        if prev_host is None:
            os.environ.pop("GH_HOST", None)
        else:
            os.environ["GH_HOST"] = prev_host
        if prev_token is None:
            os.environ.pop("GH_TOKEN", None)
        else:
            os.environ["GH_TOKEN"] = prev_token

    github_host = "https://github.yourcompany.com" if is_ghe else "https://github.com"
    for pr in prs:
        pr["repo"] = repo
        pr["github_host"] = github_host

    return prs


def main():
    parser = argparse.ArgumentParser(description="Multi-repo PR fetcher with GHE support")
    parser.add_argument("--repos", required=True)
    parser.add_argument("--start", required=True)
    parser.add_argument("--end", required=True)
    parser.add_argument("--output", default="../scripts/.pr_cache/pr_data_v3.json")
    args = parser.parse_args()

    repos = [r.strip() for r in args.repos.split(",")]
    all_prs = []

    any_ghe = False
    for repo in repos:
        print(f"\n=== Fetching PRs from {repo} ({args.start} to {args.end}) ===")
        is_ghe, env = _detect_host(repo)
        if is_ghe:
            any_ghe = True
        prs = fetch_all_prs(repo, args.start, args.end, is_ghe=is_ghe, env=env)
        print(f"  Fetched {len(prs)} PRs")
        all_prs.extend(prs)

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w") as f:
        json.dump(all_prs, f, indent=2)
    print(f"\n=== Saved {len(all_prs)} PRs to {output_path} ===")

    # Rate limit check
    rl_env = _gh_env(any_ghe)
    api_base = "https://github.yourcompany.com/api/v3" if any_ghe else "https://api.github.com"
    rl_headers = {"Accept": "application/vnd.github+json"}
    rl_token = rl_env.get("GH_TOKEN", "")
    if rl_token:
        rl_headers["Authorization"] = f"Bearer {rl_token}"
    try:
        resp = httpx.get(f"{api_base}/rate_limit", headers=rl_headers, timeout=10)
        if resp.status_code == 200:
            rl = resp.json().get("resources", {}).get("graphql", {})
            print(f"  GraphQL: {rl.get('remaining', '?')}/{rl.get('limit', '?')} remaining")
    except Exception:
        pass


if __name__ == "__main__":
    main()
