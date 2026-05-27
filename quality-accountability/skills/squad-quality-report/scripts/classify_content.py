#!/usr/bin/env python3
"""
Classify every merged PR into one of five categories:
substantive / moderate / rollout / tooling / trivial.

Priority order (first match wins):
  1. PR_OVERRIDES (explicit director correction)
  2. ROLLOUT_PAT (batch/fleet-wide titles)
  3. TOOLING_PAT (CLAUDE.md, skills, boilerplate)
  4. TRIVIAL guard (keyword + no Jira + tiny size)
  5. SUBSTANTIVE_KWS (feature keywords + large OR Jira-linked)
  6. Size fallback (30+ LOC or 3+ files) → moderate
  7. Default → trivial
"""

import argparse
import json
import sys
from pathlib import Path

import config


CONTENT_CLASSES = ["substantive", "moderate", "rollout", "tooling", "trivial"]


def classify_one(pr, jira_key_re, pr_overrides):
    """Classify a single PR dict. Returns one of CONTENT_CLASSES.

    Args:
      pr: dict with keys url, title, body, additions, deletions, changedFiles
      jira_key_re: compiled regex matching Jira keys (e.g. ENC-\\d+)
      pr_overrides: dict of {pr_url: class} — wins over heuristics
    """
    url = pr.get("url", "")
    if url in pr_overrides:
        return pr_overrides[url]

    title = pr.get("title", "") or ""
    body = pr.get("body", "") or ""
    loc = (pr.get("additions", 0) or 0) + (pr.get("deletions", 0) or 0)
    files = pr.get("changedFiles", 0) or 0
    has_jira = bool(jira_key_re.search(title) or jira_key_re.search(body))

    # 2. Rollout
    if config.ROLLOUT_PAT.search(title):
        return "rollout"

    # 3. Tooling
    if config.TOOLING_PAT.search(title):
        return "tooling"

    # 4. Trivial guard: keyword AND no Jira AND tiny
    if config.TRIVIAL_PAT.search(title):
        if not has_jira and loc < config.TRIVIAL_MAX_LOC and files <= config.TRIVIAL_MAX_FILES:
            return "trivial"
        # Jira-linked trivial-keyword PR → moderate (ticket signals intent)
        if has_jira:
            return "moderate"

    # 5. Substantive: feature keyword AND (large OR Jira-linked)
    if config.SUBSTANTIVE_KWS.search(title):
        is_large = loc >= config.SUBSTANTIVE_MIN_LOC or files >= config.SUBSTANTIVE_MIN_FILES
        if is_large or has_jira:
            return "substantive"

    # 6. Size fallback
    if loc >= config.MODERATE_MIN_LOC or files >= config.MODERATE_MIN_FILES:
        return "moderate"

    # 7. Default
    return "trivial"


def classify_prs(prs, project_keys, pr_overrides=None):
    """Classify a list of PR dicts. Returns (classified_prs, counts)."""
    jira_re = config.build_jira_key_regex(project_keys)
    overrides = pr_overrides or {}
    counts = {c: 0 for c in CONTENT_CLASSES}
    classified = []
    for pr in prs:
        cls = classify_one(pr, jira_re, overrides)
        classified.append({**pr, "class": cls})
        counts[cls] += 1
    return classified, counts


def main():
    parser = argparse.ArgumentParser(description="Classify PR content")
    parser.add_argument("--input", required=True, help="Path to prs_<slug>.json")
    parser.add_argument("--output", required=True, help="Path to content_<slug>.json")
    parser.add_argument("--project-keys", required=True, nargs="+", help="Jira project keys")
    parser.add_argument("--overrides", help="Path to pr-overrides.yaml (optional)")
    args = parser.parse_args()

    data = json.loads(Path(args.input).read_text())
    prs = data.get("prs", [])

    pr_overrides = {}
    if args.overrides and Path(args.overrides).exists():
        import yaml
        pr_overrides = yaml.safe_load(Path(args.overrides).read_text()).get("overrides", {}) or {}

    classified, counts = classify_prs(prs, args.project_keys, pr_overrides)

    out = {
        **data,
        "counts": counts,
        "prs": classified,
    }
    Path(args.output).write_text(json.dumps(out, indent=2))
    print(f"  Classified {len(classified)} PRs")
    for c in CONTENT_CLASSES:
        print(f"    {c}: {counts[c]}")


if __name__ == "__main__":
    main()
