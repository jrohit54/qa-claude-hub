#!/usr/bin/env python3
"""
Resolve a roster.yaml file into a concrete list of engineers.

Reads roster.yaml and data/org_structure.json, returns a list of engineer dicts
with slug, name, squad, tribe, role, ghe_login, cloud_login, email.
"""

import argparse
import json
import sys
from pathlib import Path


def resolve_period(roster, today=None):
    """Return the effective {label, since, until} for the report run.

    If `quarter.auto_today` is true and today > quarter.end, override `until`
    with today's date. Else use the literal `end`.

    Args:
      roster: dict parsed from roster.yaml
      today: ISO-format date string (YYYY-MM-DD); defaults to datetime.date.today()

    Returns:
      dict with keys: label, since, until
    """
    quarter = roster.get("quarter", {}) or {}
    label = quarter.get("label", "")
    since = quarter.get("start", "")
    end = quarter.get("end", "")
    auto_today = bool(quarter.get("auto_today", False))

    if today is None:
        import datetime as _dt
        today = _dt.date.today().isoformat()

    until = end
    if auto_today and today > end:
        until = today

    return {"label": label, "since": since, "until": until}


def resolve(roster, org_path):
    """Resolve a roster config into a flat list of engineer dicts.

    Args:
      roster: dict parsed from roster.yaml
      org_path: path to org_structure.json

    Returns:
      list of engineer dicts, each with:
        slug, name, squad, tribe, role, ghe_login, cloud_login, email
    """
    with open(org_path) as f:
        org = json.load(f)

    scope = roster.get("scope", {}) or {}
    ignore = set(s.lower() for s in (roster.get("ignore") or []))
    explicit_slugs = scope.get("engineers")
    tribes = set(scope.get("tribes") or [])
    squads = set(scope.get("squads") or [])

    result = []
    for tribe in org.get("tribes", []):
        tribe_name = tribe["name"]
        for team in tribe.get("teams", []):
            team_name = team["name"]
            # If tribes set but this tribe not in it, skip
            if tribes and tribe_name not in tribes:
                continue
            # If squads set but this squad not in it, skip (even if tribe matches)
            if squads and team_name not in squads:
                # Allow tribe-level selection when no squads specified
                if not squads:
                    pass
                else:
                    continue
            for member in team.get("members", []):
                gh = member.get("github_usernames", {}) or {}
                ghe = gh.get("ghe", "") or ""
                cloud = gh.get("github", "") or ""
                # Slug: prefer GHE login, fall back to cloud login, then normalized name
                slug = (ghe or cloud or member["name"].lower().replace(" ", "-")).lower()
                if slug in ignore:
                    continue
                # If explicit engineers list is set, only include those
                if explicit_slugs and slug not in [s.lower() for s in explicit_slugs]:
                    continue
                result.append({
                    "slug": slug,
                    "name": member["name"],
                    "squad": team_name,
                    "tribe": tribe_name,
                    "role": member.get("role", ""),
                    "seniority": member.get("seniority"),
                    "ghe_login": ghe,
                    "cloud_login": cloud,
                    "email": member.get("email", ""),
                    "jira_user_id": member.get("jira_user_id", ""),
                    "alt_usernames": member.get("alt_usernames", []),
                })

    return result


def main():
    parser = argparse.ArgumentParser(description="Resolve roster.yaml to engineer list")
    parser.add_argument("--roster", required=True, help="Path to roster.yaml")
    parser.add_argument("--org", required=True, help="Path to org_structure.json")
    parser.add_argument("--output", default="-", help="Output path (- for stdout)")
    args = parser.parse_args()

    import yaml
    with open(args.roster) as f:
        roster = yaml.safe_load(f)

    period = resolve_period(roster)
    engineers = resolve(roster, args.org)

    out_obj = {
        "period": period,
        "engineers": engineers,
    }
    out = json.dumps(out_obj, indent=2)
    if args.output == "-":
        print(out)
    else:
        Path(args.output).write_text(out)
        print(f"Wrote {len(engineers)} engineers to {args.output} (period: {period['since']} → {period['until']})")


if __name__ == "__main__":
    main()
