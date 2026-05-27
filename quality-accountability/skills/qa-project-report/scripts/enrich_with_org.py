#!/usr/bin/env python3
"""
Enrich PR data with org structure info (name, team, tribe) from org_structure.json.
Maps GitHub usernames to real names, teams, and tribes.
"""

import json
import sys
from pathlib import Path


def build_github_lookup(org_path: str) -> dict:
    """Build a lookup: github_username -> {name, email, role, team, tribe}"""
    with open(org_path) as f:
        org = json.load(f)

    lookup = {}
    for tribe in org.get("tribes", []):
        tribe_name = tribe["name"]

        for team in tribe.get("teams", []):
            team_name = team["name"]
            for member in team.get("members", []):
                gh_usernames = member.get("github_usernames", {})
                name = member.get("name", "")
                email = member.get("email", "")
                role = member.get("role", "")

                info = {
                    "name": name,
                    "email": email,
                    "role": role,
                    "team": team_name,
                    "tribe": tribe_name,
                }

                # Map both GHE and public GitHub usernames
                for source in ["ghe", "github"]:
                    username = gh_usernames.get(source, "")
                    if username:
                        lookup[username.lower()] = info

                # Map alternate usernames (same person, different accounts)
                for alt in member.get("alt_usernames", []):
                    if alt:
                        lookup[alt.lower()] = info

                # Map alternate usernames (e.g., cjkrhovjak-source → Jakub Krhovjak)
                for alt in gh_usernames.get("alt_usernames", []):
                    if alt:
                        lookup[alt.lower()] = info

    return lookup


def enrich_prs(prs: list, lookup: dict) -> list:
    """Add org info to each PR based on author's exact GitHub username.

    Every person's exact usernames (GHE and GitHub.com) must be in org_structure.json.
    No fuzzy matching — if a username is missing, it must be added to the JSON.
    """
    enriched_count = 0
    unmatched = set()
    for pr in prs:
        author = pr.get("author", "").lower()
        if author in lookup:
            pr["org"] = lookup[author]
            enriched_count += 1
        else:
            pr["org"] = None
            unmatched.add(pr.get("author", "unknown"))

    print(f"  Enriched {enriched_count}/{len(prs)} PRs with org data")
    if unmatched:
        print(f"  Unmatched authors ({len(unmatched)}): {', '.join(sorted(unmatched)[:20])}")
        if len(unmatched) > 20:
            print(f"    ... and {len(unmatched) - 20} more")

    return prs


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Enrich PR data with org structure")
    parser.add_argument("--input", required=True, help="Input JSON (from fetch_graphql.py or classified_prs.json)")
    parser.add_argument("--org", default=None, help="Path to org_structure.json")
    parser.add_argument("--output", default=None, help="Output JSON path (default: overwrite input)")
    args = parser.parse_args()

    # Find org_structure.json
    org_path = args.org
    if not org_path:
        # Look in standard locations
        candidates = [
            Path(__file__).parent.parent.parent.parent / "data" / "org_structure.json",
            Path(__file__).parent / "org_structure.json",
        ]
        for c in candidates:
            if c.exists():
                org_path = str(c)
                break
    if not org_path or not Path(org_path).exists():
        print("ERROR: org_structure.json not found. Use --org to specify path.", file=sys.stderr)
        sys.exit(1)

    print(f"=== Enriching with org data ===")
    print(f"  Org file: {org_path}")

    lookup = build_github_lookup(org_path)
    print(f"  Loaded {len(lookup)} GitHub username mappings")

    with open(args.input) as f:
        prs = json.load(f)
    print(f"  Input PRs: {len(prs)}")

    prs = enrich_prs(prs, lookup)

    output = args.output or args.input
    with open(output, "w") as f:
        json.dump(prs, f, indent=2)
    print(f"  Saved to {output}")


if __name__ == "__main__":
    main()
