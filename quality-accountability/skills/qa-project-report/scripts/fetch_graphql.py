#!/usr/bin/env python3
"""
Optimized PR data fetcher using GitHub GraphQL API.
Fetches PR metadata, files, and CI status in batched queries.

API Cost: ~15 GraphQL calls for 369 PRs (vs ~1100 REST calls).
"""

import argparse
import json
import os
import sys
import time
from pathlib import Path

import httpx

QUERY_TEMPLATE = """
{
  search(query: "repo:REPO is:pr is:merged merged:START..END", type: ISSUE, first: 25, after: CURSOR) {
    pageInfo {
      hasNextPage
      endCursor
    }
    issueCount
    nodes {
      ... on PullRequest {
        number
        title
        body
        author { login }
        mergedAt
        headRefName
        baseRefName
        additions
        deletions
        changedFiles
        files(first: 100) {
          nodes { path }
          pageInfo { hasNextPage }
        }
        commits(last: 1) {
          nodes {
            commit {
              oid
              statusCheckRollup {
                state
                contexts(first: 50) {
                  nodes {
                    ... on CheckRun {
                      name
                      conclusion
                      status
                    }
                  }
                }
              }
            }
          }
        }
      }
    }
  }
}
"""


def _ghe() -> bool:
    return "groupondev" in os.environ.get("GH_HOST", "")


def _api_base() -> str:
    host = os.environ.get("GH_HOST", "")
    return f"https://{host}/api/v3" if _ghe() else "https://api.github.com"


def _graphql_url() -> str:
    host = os.environ.get("GH_HOST", "")
    return f"https://{host}/api/graphql" if _ghe() else "https://api.github.com/graphql"


def _headers() -> dict:
    h = {"Accept": "application/vnd.github+json"}
    token = os.environ.get("GH_TOKEN", os.environ.get("GITHUB_TOKEN", ""))
    if token:
        h["Authorization"] = f"Bearer {token}"
    return h


def run_graphql(query: str, retries: int = 3) -> dict:
    """Execute a GraphQL query via httpx with retry."""
    url = _graphql_url()
    for attempt in range(retries):
        try:
            resp = httpx.post(url, json={"query": query}, headers=_headers(), timeout=60)
            data = resp.json()
        except Exception as e:
            print(f"  HTTP error (attempt {attempt+1}): {e}", file=sys.stderr)
            if attempt < retries - 1:
                time.sleep(5)
            continue
        if "errors" not in data:
            return data
        # Check for rate limit
        for err in data.get("errors", []):
            if "rate limit" in err.get("message", "").lower():
                wait = 60 * (attempt + 1)
                print(f"  Rate limited, waiting {wait}s...", file=sys.stderr)
                time.sleep(wait)
                continue
        # Non-rate-limit error
        print(f"  GraphQL errors: {data['errors']}", file=sys.stderr)
        if attempt < retries - 1:
            time.sleep(5)
            continue
        return data
    return {}


def fetch_all_prs(repo: str, start: str, end: str) -> list:
    """Fetch all merged PRs using paginated GraphQL search."""
    all_prs = []
    cursor = "null"
    page = 0

    while True:
        page += 1
        query = QUERY_TEMPLATE.replace("REPO", repo) \
                              .replace("START", start) \
                              .replace("END", end) \
                              .replace("CURSOR", cursor)

        print(f"  Page {page}: fetching PRs (cursor: {cursor[:20] if cursor != 'null' else 'start'})...")
        data = run_graphql(query)

        if not data or "data" not in data:
            print(f"  ERROR: No data returned on page {page}", file=sys.stderr)
            break

        search = data["data"]["search"]
        nodes = search.get("nodes", [])

        for node in nodes:
            if not node:  # null nodes from search
                continue
            pr = {
                "pr_num": node["number"],
                "title": node["title"],
                "description": node.get("body", "") or "",
                "author": node["author"]["login"] if node.get("author") else "unknown",
                "merged_at": node["mergedAt"],
                "head_ref": node.get("headRefName", ""),
                "base_ref": node.get("baseRefName", ""),
                "additions": node.get("additions", 0),
                "deletions": node.get("deletions", 0),
                "changed_files_count": node.get("changedFiles", 0),
                "files": [f["path"] for f in node.get("files", {}).get("nodes", [])],
                "files_truncated": node.get("files", {}).get("pageInfo", {}).get("hasNextPage", False),
            }

            # CI status
            commits = node.get("commits", {}).get("nodes", [])
            if commits:
                commit = commits[0]["commit"]
                pr["merge_commit_sha"] = commit["oid"]
                rollup = commit.get("statusCheckRollup") or {}
                pr["ci_state"] = rollup.get("state", "UNKNOWN")
                contexts = rollup.get("contexts", {}).get("nodes", [])
                pr["failed_checks"] = [
                    c["name"] for c in contexts
                    if c.get("conclusion") == "FAILURE"
                ]
                pr["all_checks"] = [
                    {"name": c.get("name", ""), "conclusion": c.get("conclusion", ""), "status": c.get("status", "")}
                    for c in contexts if c.get("name")
                ]
            else:
                pr["merge_commit_sha"] = ""
                pr["ci_state"] = "UNKNOWN"
                pr["failed_checks"] = []
                pr["all_checks"] = []

            all_prs.append(pr)

        total = search.get("issueCount", "?")
        print(f"  Page {page}: got {len(nodes)} PRs (total so far: {len(all_prs)}/{total})")

        if not search["pageInfo"]["hasNextPage"]:
            break
        cursor = f'"{search["pageInfo"]["endCursor"]}"'

        # Small delay between pages to be kind to the API
        time.sleep(0.5)

    return all_prs


def fetch_extra_files(repo: str, prs_with_truncated_files: list) -> dict:
    """For PRs with >100 files, fetch remaining files via REST (rare)."""
    extra = {}
    base = _api_base()
    with httpx.Client(headers=_headers()) as client:
        for pr_num in prs_with_truncated_files:
            print(f"  Fetching extra files for PR #{pr_num}...")
            files = []
            page = 1
            while True:
                resp = client.get(
                    f"{base}/repos/{repo}/pulls/{pr_num}/files",
                    params={"per_page": 100, "page": page},
                    timeout=30,
                )
                if resp.status_code != 200:
                    break
                batch = resp.json()
                if not batch:
                    break
                files.extend(f["filename"] for f in batch)
                if len(batch) < 100:
                    break
                page += 1
            extra[pr_num] = files
            time.sleep(0.5)
    return extra


def main():
    parser = argparse.ArgumentParser(description="Fetch PR data via GraphQL")
    parser.add_argument("--repos", default="groupon/groupon-monorepo", help="Comma-separated repos")
    parser.add_argument("--start", default="2026-02-25", help="Start date YYYY-MM-DD")
    parser.add_argument("--end", default="2026-03-25", help="End date YYYY-MM-DD")
    parser.add_argument("--output", default=None, help="Output JSON path")
    args = parser.parse_args()

    repos = [r.strip() for r in args.repos.split(",")]
    all_prs = []

    for repo in repos:
        print(f"\n=== Fetching PRs from {repo} ({args.start} to {args.end}) ===")
        prs = fetch_all_prs(repo, args.start, args.end)

        # Handle truncated file lists
        truncated = [p["pr_num"] for p in prs if p.get("files_truncated")]
        if truncated:
            print(f"\n  {len(truncated)} PRs have >100 files, fetching extras via REST...")
            extra = fetch_extra_files(repo, truncated)
            for pr in prs:
                if pr["pr_num"] in extra:
                    pr["files"] = extra[pr["pr_num"]]
                    pr["files_truncated"] = False

        # Tag each PR with its repo
        for pr in prs:
            pr["repo"] = repo

        all_prs.extend(prs)
        print(f"  Total from {repo}: {len(prs)} PRs")

    # Save
    output_path = args.output or str(Path(__file__).parent / ".pr_cache" / "graphql_data.json")
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w") as f:
        json.dump(all_prs, f, indent=2)
    print(f"\n=== Saved {len(all_prs)} PRs to {output_path} ===")

    # Rate limit check
    try:
        resp = httpx.get(f"{_api_base()}/rate_limit", headers=_headers(), timeout=10)
        if resp.status_code == 200:
            rl = resp.json().get("resources", {}).get("graphql", {})
            print(f"  GraphQL: {rl.get('remaining', '?')}/{rl.get('limit', '?')} remaining")
    except Exception:
        pass


if __name__ == "__main__":
    main()
