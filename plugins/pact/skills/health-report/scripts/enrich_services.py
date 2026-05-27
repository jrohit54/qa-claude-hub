#!/usr/bin/env python3
"""
Stage 3: Enrich service list with org data (tribe, team, gh_org).
Uses data/repo_mappings.json inside the skill directory.

Usage:
    python3 enrich_services.py \
        --broker-data broker_data.json \
        --github-gaps github_gaps.json \
        --mappings path/to/repo_mappings.json \
        --output enriched.json
"""
import argparse
import json
import re
from pathlib import Path

from config import ENRICHED_FILE

REPO_MAPPINGS_DEFAULT = Path(__file__).parent.parent / "data" / "repo_mappings.json"


def build_repo_lookup(mappings_path: str) -> tuple[dict, dict, dict]:
    """Build lookups: ('org/repo' -> info, broker_name -> repo_key, service_name -> portal_slug)"""
    with open(mappings_path) as f:
        data = json.load(f)
    repos = data.get("repos", {})
    broker_aliases = {
        info["broker_name"]: key
        for key, info in repos.items()
        if "broker_name" in info
    }
    return repos, broker_aliases, data.get("portal_slugs", {})


def _parse_compatibility_tier(context_dir: str, service_name: str):
    """Read <service_name>.md from context_dir and extract max Nirvana step. Returns int or None."""
    if not context_dir or not service_name:
        return None
    base = Path(context_dir).resolve()
    path = (base / f"{service_name}.md").resolve()
    if not path.is_relative_to(base) or not path.exists():
        return None
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    m = re.search(r"Max achievable Nirvana step:\s*(\d+)", text)
    return int(m.group(1)) if m else None


def enrich_service(service: dict, lookup: dict, portal_slugs: dict, context_dir: str = "") -> dict:
    """Add tribe/team/gh_org/portal_slug/compatibility_tier to a service dict."""
    repo = service.get("github_repo") or ""
    info = lookup.get(repo, {})
    return {
        **service,
        "tribe": info.get("tribe", "Unknown"),
        "team": info.get("team", "Unknown"),
        "gh_org": info.get("gh_org", repo.split("/")[0] if "/" in repo else ""),
        "portal_slug": portal_slugs.get(service["name"], ""),
        "ci_badges": info.get("ci_badges", []),
        "compatibility_tier": _parse_compatibility_tier(context_dir, service.get("name", "")),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--broker-data", default="broker_data.json")
    parser.add_argument("--github-gaps", default="github_gaps.json")
    parser.add_argument("--mappings", default=str(REPO_MAPPINGS_DEFAULT))
    parser.add_argument("--output", default=None)
    parser.add_argument("--context-dir", default=str(Path.home() / ".pact-context-cache"))
    args = parser.parse_args()

    output_path = Path(args.output or ENRICHED_FILE)

    with open(args.broker_data) as f:
        broker_data = json.load(f)
    github_gaps = {}
    gaps_path = Path(args.github_gaps)
    if gaps_path.exists():
        with open(gaps_path) as f:
            github_gaps = json.load(f)

    lookup, broker_aliases, portal_slugs = build_repo_lookup(args.mappings)

    print("=" * 60)
    print("Stage 3: Enrich Services")
    print("=" * 60)
    print(f"  Repo mappings: {args.mappings}")
    print(f"  Entries: {len(lookup)}")

    # Build service list from broker participants
    services = []
    for p in broker_data["participants"]:
        name = p["name"]
        # Match by broker_name alias first, then by repo suffix
        repo = broker_aliases.get(name) or next(
            (r for r in lookup if r.split("/")[-1] == name), None
        )
        service = {"name": name, "source": "broker", "github_repo": repo}
        services.append(enrich_service(service, lookup, portal_slugs, context_dir=args.context_dir))

    # Add gap services (in GitHub but not in broker)
    # Skip repos already covered by a broker service under a different name (e.g. broker_name alias)
    covered_repos = {s["github_repo"] for s in services if s.get("github_repo")}
    for gap in github_gaps.get("gaps", []):
        repo = gap["repo"]
        if repo in covered_repos:
            continue
        name = repo.split("/")[-1]
        service = {"name": name, "source": "github_gap", "github_repo": repo}
        services.append(enrich_service(service, lookup, portal_slugs, context_dir=args.context_dir))

    enriched = {
        "services": services,
        "participants": broker_data["participants"],
        "environments": broker_data["environments"],
        "deployed_versions": broker_data["deployed_versions"],
        "webhooks": broker_data["webhooks"],
        "matrix": broker_data["matrix"],
        "gaps": github_gaps.get("gaps", []),
    }

    unmatched = [s["name"] for s in services if s["tribe"] == "Unknown"]
    if unmatched:
        print(f"  WARNING: {len(unmatched)} services not in repo_mappings.json: {unmatched}")
        print(f"  Add them to {args.mappings} under 'repos'")

    with open(output_path, "w") as f:
        json.dump(enriched, f, indent=2)
    print(f"  Enriched {len(services)} services → {output_path}")


if __name__ == "__main__":
    main()
