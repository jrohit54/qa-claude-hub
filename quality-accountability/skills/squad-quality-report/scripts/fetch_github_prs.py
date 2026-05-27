#!/usr/bin/env python3
"""
Fetch all merged PRs authored by a given user in a date range, across any repo.

Uses the GitHub GraphQL search API:
  query: "author:<login> is:pr is:merged merged:<start>..<end>"

Works for both github.com and github.yourcompany.com (via --hostname flag on gh).

Output per engineer: prs_<slug>.json with fields needed by downstream scripts.
"""

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path


OPEN_QUERY_TEMPLATE = """
{
  search(query: "author:LOGIN is:pr is:open updated:START..END", type: ISSUE, first: 25, after: CURSOR) {
    pageInfo { hasNextPage endCursor }
    issueCount
    nodes {
      ... on PullRequest {
        number
        title
        body
        url
        author { login }
        createdAt
        mergedAt
        additions
        deletions
        changedFiles
        repository { nameWithOwner owner { login } }
        reviews(first: 20) { nodes { state author { login } } }
        files(first: 100) { nodes { path } pageInfo { hasNextPage } }
        commits(last: 1) {
          nodes {
            commit {
              oid
              statusCheckRollup {
                state
                contexts(first: 50) {
                  nodes {
                    ... on CheckRun { name conclusion status }
                    ... on StatusContext { context state }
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

QUERY_TEMPLATE = """
{
  search(query: "author:LOGIN is:pr is:merged merged:START..END", type: ISSUE, first: 25, after: CURSOR) {
    pageInfo { hasNextPage endCursor }
    issueCount
    nodes {
      ... on PullRequest {
        number
        title
        body
        url
        author { login }
        createdAt
        mergedAt
        additions
        deletions
        changedFiles
        repository { nameWithOwner owner { login } }
        reviews(first: 20) { nodes { state author { login } } }
        files(first: 100) { nodes { path } pageInfo { hasNextPage } }
        commits(last: 1) {
          nodes {
            commit {
              oid
              statusCheckRollup {
                state
                contexts(first: 50) {
                  nodes {
                    ... on CheckRun { name conclusion status }
                    ... on StatusContext { context state }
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


def run_graphql(query, hostname=None, retries=3):
    cmd = ["gh", "api", "graphql", "-f", f"query={query}"]
    if hostname:
        cmd += ["--hostname", hostname]
    for attempt in range(retries):
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode == 0:
            data = json.loads(result.stdout)
            if "errors" not in data:
                return data
            for err in data.get("errors", []):
                if "rate limit" in err.get("message", "").lower():
                    wait = 60 * (attempt + 1)
                    print(f"  Rate limited, waiting {wait}s...", file=sys.stderr)
                    time.sleep(wait)
                    continue
            print(f"  GraphQL errors: {data['errors']}", file=sys.stderr)
            if attempt < retries - 1:
                time.sleep(5)
                continue
            return data
        else:
            print(f"  gh CLI error (attempt {attempt+1}): {result.stderr[:200]}", file=sys.stderr)
            if attempt < retries - 1:
                time.sleep(5)
    return {}


def fetch_prs_authored(login, start, end, hostname=None):
    """Fetch merged PRs by author across any repo they touched."""
    all_prs = []
    cursor = "null"
    page = 0
    while True:
        page += 1
        query = (
            QUERY_TEMPLATE
            .replace("LOGIN", login)
            .replace("START", start)
            .replace("END", end)
            .replace("CURSOR", cursor)
        )
        data = run_graphql(query, hostname=hostname)
        if not data or "errors" in data:
            break
        search = data.get("data", {}).get("search", {})
        prs = search.get("nodes", [])
        all_prs.extend(prs)
        print(f"  Page {page}: got {len(prs)} PRs (total {len(all_prs)}/{search.get('issueCount', '?')})",
              file=sys.stderr)
        page_info = search.get("pageInfo", {})
        if not page_info.get("hasNextPage"):
            break
        cursor = '"' + page_info["endCursor"] + '"'
    return all_prs


def fetch_prs_open(login, start, end, hostname=None):
    """Fetch open PRs by author updated in the date range."""
    all_prs = []
    cursor = "null"
    page = 0
    while True:
        page += 1
        query = (
            OPEN_QUERY_TEMPLATE
            .replace("LOGIN", login)
            .replace("START", start)
            .replace("END", end)
            .replace("CURSOR", cursor)
        )
        data = run_graphql(query, hostname=hostname)
        if not data or "errors" in data:
            break
        search = data.get("data", {}).get("search", {})
        prs = search.get("nodes", [])
        all_prs.extend(prs)
        print(f"  [open] Page {page}: got {len(prs)} (total {len(all_prs)}/{search.get('issueCount', '?')})",
              file=sys.stderr)
        page_info = search.get("pageInfo", {})
        if not page_info.get("hasNextPage"):
            break
        cursor = '"' + page_info["endCursor"] + '"'
    return all_prs


def fetch_reviews_given(login, start, end, hostname=None):
    """Count PRs where this user gave a review in the date range.

    Uses the GraphQL search API (not `gh search prs`) so that GHE calls
    route through the same --hostname mechanism as the PR search.
    """
    query_string = f'is:pr reviewed-by:{login} updated:{start}..{end}'
    total = 0
    cursor = "null"
    while True:
        q = (
            "{ search(query: \"" + query_string + "\", type: ISSUE, first: 50, after: "
            + cursor + ") { issueCount pageInfo { hasNextPage endCursor } nodes { ... on PullRequest { number } } } }"
        )
        data = run_graphql(q, hostname=hostname)
        if not data or "errors" in data:
            print(f"  reviews search failed", file=sys.stderr)
            return total
        search = data.get("data", {}).get("search", {})
        nodes = search.get("nodes", [])
        total += len(nodes)
        page_info = search.get("pageInfo", {})
        if not page_info.get("hasNextPage"):
            break
        cursor = '"' + page_info["endCursor"] + '"'
        # Search API caps results at 1000; bail early if we hit it
        if total >= 1000:
            break
    return total


def normalize_pr(pr, state="merged"):
    """Normalize a GraphQL PR node into a flat dict for downstream scripts.

    Args:
      pr: raw GraphQL node from the search query.
      state: one of "merged" | "open" — added as a top-level field on the result
             so build_insights.py and the work-history table can distinguish.
    """
    reviews = pr.get("reviews", {}).get("nodes", []) or []
    files = [f.get("path", "") for f in (pr.get("files", {}).get("nodes") or [])]
    commits = pr.get("commits", {}).get("nodes") or []
    ci_state = None
    failed_checks = []
    if commits:
        rollup = commits[0].get("commit", {}).get("statusCheckRollup") or {}
        ci_state = rollup.get("state")
        for ctx in (rollup.get("contexts", {}).get("nodes") or []):
            name = ctx.get("name") or ctx.get("context")
            conc = (ctx.get("conclusion") or ctx.get("state") or "").upper()
            if conc in ("FAILURE", "TIMED_OUT", "ACTION_REQUIRED", "ERROR") and name:
                failed_checks.append(name)
    return {
        "number": pr.get("number"),
        "title": pr.get("title", ""),
        "body": pr.get("body", "") or "",
        "url": pr.get("url"),
        "author": (pr.get("author") or {}).get("login", ""),
        "createdAt": pr.get("createdAt"),
        "mergedAt": pr.get("mergedAt"),
        "additions": pr.get("additions", 0),
        "deletions": pr.get("deletions", 0),
        "changedFiles": pr.get("changedFiles", 0),
        "repo": (pr.get("repository") or {}).get("nameWithOwner", ""),
        "org": ((pr.get("repository") or {}).get("owner") or {}).get("login", ""),
        "files": files,
        "reviewers_given_count_on_this_pr": sum(
            1 for r in reviews if r.get("state") in ("APPROVED", "CHANGES_REQUESTED", "COMMENTED")
        ),
        "ci_state": ci_state,
        "ci_failing": ci_state in ("FAILURE", "ERROR"),
        "failed_checks": failed_checks,
        "state": state,
    }


def merge_with_state(merged_prs, open_prs):
    """Combine merged and open PR lists, deduping by (repo, number).

    First-seen wins. Callers should pass merged first when a PR could be
    in both lists (e.g., a PR that was open at the start of the period
    but merged before the end), to prefer the terminal state.
    """
    seen = set()
    out = []
    for pr in (merged_prs or []) + (open_prs or []):
        key = (pr.get("repo"), pr.get("number"))
        if key in seen:
            continue
        seen.add(key)
        out.append(pr)
    return out


def main():
    parser = argparse.ArgumentParser(description="Fetch PRs by author across all repos")
    parser.add_argument("--login", required=True, help="GitHub username")
    parser.add_argument("--start", required=True, help="Start date (inclusive, YYYY-MM-DD)")
    parser.add_argument("--end", required=True, help="End date (exclusive, YYYY-MM-DD)")
    parser.add_argument("--hostname", default=None, help="GitHub hostname (omit for github.com)")
    parser.add_argument("--output", required=True, help="Output JSON path")
    parser.add_argument("--slug", required=True, help="Engineer slug (for output metadata)")
    args = parser.parse_args()

    print(f"  Fetching merged PRs authored by {args.login} on {args.hostname or 'github.com'}", file=sys.stderr)
    raw_merged = fetch_prs_authored(args.login, args.start, args.end, hostname=args.hostname)
    merged_prs = [normalize_pr(p, state="merged") for p in raw_merged]

    print(f"  Fetching open PRs authored by {args.login}", file=sys.stderr)
    raw_open = fetch_prs_open(args.login, args.start, args.end, hostname=args.hostname)
    open_prs = [normalize_pr(p, state="open") for p in raw_open]

    prs = merge_with_state(merged_prs, open_prs)
    reviews_given = fetch_reviews_given(args.login, args.start, args.end, hostname=args.hostname)

    out = {
        "engineer": {"slug": args.slug, "login": args.login, "host": args.hostname or "github.com"},
        "period": {"since": args.start, "until": args.end},
        "prs": prs,
        "reviews_given": reviews_given,
    }
    Path(args.output).write_text(json.dumps(out, indent=2))
    print(f"  Wrote {len(prs)} PRs + {reviews_given} reviews given → {args.output}", file=sys.stderr)


if __name__ == "__main__":
    main()
