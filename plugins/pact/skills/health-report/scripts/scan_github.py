#!/usr/bin/env python3
"""
Stage 2: Scan GitHub repos for Pact file patterns.
Identifies services with contract tests not registered in the Pact Broker.

Usage:
    GH_HOST=github.yourcompany.com python3 scan_github.py \
        --repos sox-inscope/tpis,sox-inscope/other-service \
        --broker-data broker_data.json \
        --output github_gaps.json
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

from config import PACT_FILE_RE, GITHUB_CACHE_FILE

REPO_MAPPINGS_DEFAULT = Path(__file__).parent.parent / "data" / "repo_mappings.json"


def list_repo_files(org_repo: str, github_host: str = "github.yourcompany.com") -> list:
    """Return flat list of file paths in a repo using gh CLI."""
    result = subprocess.run(
        ["gh", "api", f"repos/{org_repo}/git/trees/HEAD?recursive=1",
         "--jq", ".tree[].path"],
        capture_output=True, text=True,
        env={"GH_HOST": github_host, **__import__("os").environ},
    )
    if result.returncode != 0:
        print(f"  WARNING: Could not fetch file tree for {org_repo}: {result.stderr[:100]}", file=sys.stderr)
        return []
    return [line for line in result.stdout.strip().split("\n") if line]


def detect_pact_files(file_list: list) -> bool:
    """Return True if any file matches Pact file patterns."""
    return any(PACT_FILE_RE.search(f) for f in file_list)


def find_gaps(scanned: list, broker_participants: list, broker_aliases: dict) -> list:
    """Return repos that have Pact files but are NOT in the Pact Broker.

    broker_aliases maps repo ('org/repo') -> broker participant name,
    resolving cases where the GitHub repo name differs from the broker name
    (e.g. sox-inscope/tpis -> third-party-inventory-service).
    """
    broker_names_lower = {name.lower() for name in broker_participants}
    gaps = []
    for item in scanned:
        if not item["has_pact_files"]:
            continue
        repo = item["repo"]
        # Check via explicit alias first, then by repo name suffix
        aliased_name = broker_aliases.get(repo, "").lower()
        repo_name = repo.split("/")[-1].lower()
        if aliased_name in broker_names_lower or repo_name in broker_names_lower:
            continue
        gaps.append(item)
    return gaps


def main():
    parser = argparse.ArgumentParser(description="Scan GitHub repos for Pact gaps")
    parser.add_argument("--repos", default="", help="Comma-separated org/repo list")
    parser.add_argument("--broker-data", default="broker_data.json")
    parser.add_argument("--mappings", default=str(REPO_MAPPINGS_DEFAULT))
    parser.add_argument("--output", default=None)
    parser.add_argument("--github-host", default="github.yourcompany.com")
    parser.add_argument("--no-cache", action="store_true")
    args = parser.parse_args()

    output_path = Path(args.output or GITHUB_CACHE_FILE)
    if output_path.exists() and not args.no_cache:
        print(f"  Using cached GitHub gap data: {output_path}")
        return

    repos = [r.strip() for r in args.repos.split(",") if r.strip()]

    with open(args.broker_data) as f:
        broker_data = json.load(f)
    broker_participants = [p["name"] for p in broker_data["participants"]]

    # Load broker aliases from repo_mappings to resolve name mismatches
    broker_aliases = {}
    mappings_path = Path(args.mappings)
    if mappings_path.exists():
        with open(mappings_path) as f:
            mappings = json.load(f)
        broker_aliases = {
            repo: info["broker_name"]
            for repo, info in mappings.get("repos", {}).items()
            if "broker_name" in info
        }

    print("=" * 60)
    print("Stage 2: GitHub Gap Analysis")
    print("=" * 60)

    scanned = []
    for repo in repos:
        print(f"  Scanning {repo}...")
        files = list_repo_files(repo, args.github_host)
        has_pact = detect_pact_files(files)
        pact_files = [f for f in files if PACT_FILE_RE.search(f)]
        scanned.append({
            "repo": repo,
            "has_pact_files": has_pact,
            "pact_files": pact_files[:10],  # first 10 matches
        })
        status = "has Pact files" if has_pact else "no Pact files"
        print(f"    {status} ({len(pact_files)} matches)")

    gaps = find_gaps(scanned, broker_participants, broker_aliases)
    print(f"\n  Gaps found: {len(gaps)} repos with Pact files not in broker")

    output = {"scanned": scanned, "gaps": gaps}
    with open(output_path, "w") as f:
        json.dump(output, f, indent=2)
    print(f"  Saved to: {output_path}")


if __name__ == "__main__":
    main()
