#!/usr/bin/env python3
"""
Step 5: Generate HTML report and CSV files.

Usage:
    python generate_report.py [--classified classified_prs.json]
                              [--aggregated aggregated.json]
                              [--scores rules_scores.json]
                              [--llm-scores llm_scores.json]
                              [--output-dir ./output]
                              [--repo REPO] [--start DATE] [--end DATE]
                              [--scoring-method rules|llm]

Outputs:
    output/project_quality_report.html      (self-contained HTML report)
    output/project_quality_metrics.csv      (per-engineer summary)
    output/project_quality_details.csv      (per-PR detail with descriptions)
"""

import argparse
import csv
import json
from collections import Counter
from pathlib import Path

from jinja2 import Environment, FileSystemLoader

from config import (
    DEFAULT_REPOS, DEFAULT_START, DEFAULT_END,
    TEST_THRESHOLD_GOOD, TEST_THRESHOLD_AVG,
    CI_THRESHOLD_GOOD, CI_THRESHOLD_AVG,
    DESC_THRESHOLD_GOOD, DESC_THRESHOLD_AVG,
    GITHUB_BASE_URL,
    ALL_TEST_LEVELS, TEST_LEVEL_DISPLAY, TEST_LEVEL_PATTERNS_DESC, TEST_LEVEL_BADGE_CLASS,
)


def pct(num, denom):
    if denom == 0:
        return 0.0
    return round(num / denom * 100, 1)


def color_test(val):
    if val >= TEST_THRESHOLD_GOOD:
        return "#c6efce"
    if val >= TEST_THRESHOLD_AVG:
        return "#ffeb9c"
    return "#ffc7ce"


def color_ci(val):
    if val <= CI_THRESHOLD_GOOD:
        return "#c6efce"
    if val <= CI_THRESHOLD_AVG:
        return "#ffeb9c"
    return "#ffc7ce"


def color_desc(val):
    if val >= DESC_THRESHOLD_GOOD:
        return "#c6efce"
    if val >= DESC_THRESHOLD_AVG:
        return "#ffeb9c"
    return "#ffc7ce"


def type_badge(pr_type):
    badges = {
        "code": '<span class="badge badge-code">Code</span>',
        "config-only": '<span class="badge badge-config">Config</span>',
        "docs-only": '<span class="badge badge-docs">Docs</span>',
        "ci-only": '<span class="badge badge-ci">CI</span>',
        "mixed-non-code": '<span class="badge badge-mixed">Mixed</span>',
    }
    return badges.get(pr_type, '<span class="badge badge-code">Code</span>')




def test_badges(pr):
    """Generate HTML badge spans for all test levels found in a PR."""
    badges = ""
    for level in ALL_TEST_LEVELS:
        if pr.get(f"has_{level}"):
            css_class = TEST_LEVEL_BADGE_CLASS.get(level, "badge-unit")
            label = TEST_LEVEL_DISPLAY.get(level, level)
            badges += f'<span class="badge {css_class}">{label}</span>'
    if not badges:
        if not pr.get("test_applicable", True):
            badges = '<span class="badge badge-na">N/A</span>'
        else:
            badges = '<span class="badge badge-none">None</span>'
    return badges


def ci_badge(pr):
    """Generate CI status badge, treating PENDING as Unknown."""
    ci_state = pr.get("ci_state", "unknown")
    if ci_state == "fail" or pr.get("ci_failing"):
        return '<span class="badge badge-fail">Fail</span>'
    if ci_state == "unknown":
        return '<span class="badge badge-unknown">Unknown</span>'
    return '<span class="badge badge-pass">Pass</span>'


def main():
    parser = argparse.ArgumentParser(description="Generate HTML report and CSVs")
    parser.add_argument("--classified", default="classified_prs.json")
    parser.add_argument("--aggregated", default="aggregated.json")
    parser.add_argument("--scores", default="rules_scores.json")
    parser.add_argument("--llm-scores", default=None)
    parser.add_argument("--output-dir", default="output")
    parser.add_argument("--repos", default=DEFAULT_REPOS,
                        help="Comma-separated list of repositories")
    parser.add_argument("--start", default=DEFAULT_START)
    parser.add_argument("--end", default=DEFAULT_END)
    parser.add_argument("--scoring-method", default="rules", choices=["rules", "llm"])
    parser.add_argument("--total-fetched", type=int, default=0,
                        help="Total PRs fetched before filtering")
    parser.add_argument("--excluded-bots", type=int, default=0)
    parser.add_argument("--excluded-stg-prd", type=int, default=0)
    parser.add_argument("--repo-scan", default=None, help="Repo scan JSON (from scan_repo.py). If provided, only discovered test levels are shown.")
    args = parser.parse_args()

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    print("=" * 60)
    print("Step 5: Generate Report")
    print("=" * 60)

    # Load data
    with open(args.classified) as f:
        classified_prs = json.load(f)
    with open(args.aggregated) as f:
        engineer_rows = json.load(f)
    scores = {}
    if Path(args.scores).exists():
        with open(args.scores) as f:
            scores = json.load(f)

    # Merge LLM scores if available
    if args.llm_scores and Path(args.llm_scores).exists():
        with open(args.llm_scores) as f:
            llm_scores = json.load(f)
        for pr_key, entry in llm_scores.items():
            if pr_key in scores:
                scores[pr_key].update(entry)
            else:
                scores[pr_key] = entry

    # Parse repos list
    repos = [r.strip() for r in args.repos.split(",")]

    # Compute repo comparison stats from classified PR data + scores
    from collections import defaultdict
    repo_buckets = defaultdict(list)
    for pr in classified_prs:
        repo_buckets[pr.get("repo", "unknown")].append(pr)

    # Build a PR number → score lookup from the scores dict
    score_lookup = {}
    for pr_key, entry in scores.items():
        sc = entry.get("llm_score") or entry.get("score") or entry.get("rules_score", 0)
        if sc and sc > 0:
            score_lookup[str(pr_key)] = sc

    repo_stats = []
    for repo_name in repos:
        bucket = repo_buckets.get(repo_name, [])
        if not bucket:
            continue
        code_prs = [p for p in bucket if p.get("pr_type") == "code"]
        with_tests = [p for p in code_prs if p.get("has_tests")]
        failing_ci = [p for p in bucket if p.get("ci_failing")]
        unknown_ci = len([p for p in bucket if p.get("ci_state") == "unknown"])
        # Get scores for this repo's PRs
        desc_scores = []
        for p in bucket:
            pr_num = str(p.get("pr_num", ""))
            sc = score_lookup.get(pr_num, 0)
            if sc > 0:
                desc_scores.append(sc)
        # Collect test levels present in this repo
        repo_levels = set()
        for p in bucket:
            for lvl in ALL_TEST_LEVELS:
                if p.get(f"has_{lvl}"):
                    repo_levels.add(lvl)
        # Count unique authors
        unique_authors = len(set(p.get("author", "") for p in bucket))
        repo_stats.append({
            "repo": repo_name,
            "short_name": repo_name.split("/")[-1],
            "total_prs": len(bucket),
            "code_prs": len(code_prs),
            "unique_authors": unique_authors,
            "prs_with_tests": len(with_tests),
            "pct_with_tests": round(len(with_tests) / len(code_prs) * 100, 1) if code_prs else 0,
            "failing_ci": len(failing_ci),
            "pct_failing_ci": round(len(failing_ci) / len(bucket) * 100, 1) if bucket else 0,
            "unknown_ci": unknown_ci,
            "avg_desc_score": round(sum(desc_scores) / len(desc_scores), 1) if desc_scores else 0,
            "discovered_levels": sorted(repo_levels),
        })

    # ─── Validate repo stats before proceeding ─
    errors = []
    for rs in repo_stats:
        repo_name = rs["repo"]
        if rs["total_prs"] == 0:
            errors.append(f"{repo_name}: 0 PRs in classified data")
        if rs["unique_authors"] == 0:
            errors.append(f"{repo_name}: 0 unique authors")
        if rs["avg_desc_score"] == 0 and rs["code_prs"] > 0:
            errors.append(f"{repo_name}: avg_desc_score is 0 but has {rs['code_prs']} code PRs — LLM scores may not be merged")
    missing_repos = set(repos) - set(rs["repo"] for rs in repo_stats)
    if missing_repos:
        errors.append(f"Repos with 0 PRs (not in classified data): {missing_repos}")
    if errors:
        print(f"\n  *** DATA VALIDATION WARNINGS ***")
        for e in errors:
            print(f"    - {e}")
        print()

    # ─── Determine active test levels from actual data ─
    # Only show columns for test levels that appear in at least one PR
    repo_scan = None
    if args.repo_scan and Path(args.repo_scan).exists():
        with open(args.repo_scan) as f:
            repo_scan = json.load(f)

    # Derive active levels from the actual engineer data (most reliable)
    levels_with_data = set()
    for r in engineer_rows:
        for level in ALL_TEST_LEVELS:
            if r.get(f"prs_with_{level}", 0) > 0:
                levels_with_data.add(level)
    active_test_levels = [l for l in ALL_TEST_LEVELS if l in levels_with_data]

    if not active_test_levels:
        active_test_levels = ALL_TEST_LEVELS  # fallback if no data at all

    print(f"  Active test levels ({len(active_test_levels)} of {len(ALL_TEST_LEVELS)}): {', '.join(active_test_levels)}")

    # ─── Compute summary stats ──────────────────────────────
    num_engineers = len(engineer_rows)
    sum_prs = sum(r["total_prs"] for r in engineer_rows)
    sum_code_prs = sum(r["code_prs"] for r in engineer_rows)
    sum_non_code_prs = sum(r["non_code_prs"] for r in engineer_rows)
    sum_tests = sum(r["prs_with_tests"] for r in engineer_rows)

    # Per test level sums
    test_level_sums = {}
    for level in ALL_TEST_LEVELS:
        test_level_sums[level] = sum(r.get(f"prs_with_{level}", 0) for r in engineer_rows)

    # Legacy sums (backward compat)
    sum_unit = test_level_sums.get("unit", 0)
    sum_api = test_level_sums.get("api", 0)
    sum_e2e = (
        test_level_sums.get("e2e_web", 0)
        + test_level_sums.get("e2e_mobile_wdio", 0)
        + test_level_sums.get("e2e_mobile_detox", 0)
    )

    sum_ci_changes = sum(r["prs_with_ci_changes"] for r in engineer_rows)
    sum_failing = sum(r["prs_merged_failing_ci"] for r in engineer_rows)
    sum_unknown_ci = sum(r.get("prs_unknown_ci", 0) for r in engineer_rows)
    avg_desc_all = round(
        sum(r["avg_description_score"] for r in engineer_rows) / num_engineers, 1
    ) if num_engineers else 0

    pct_tests_all = pct(sum_tests, sum_code_prs)
    pct_failing_all = pct(sum_failing, sum_prs)
    pct_non_code = pct(sum_non_code_prs, sum_prs)

    # Top failing checks
    check_counter = Counter()
    for pr in classified_prs:
        if pr.get("ci_failing"):
            for check in pr.get("failed_checks", []):
                check_counter[check] += 1
    top_failing_checks = [
        (name, count, pct(count, sum_failing))
        for name, count in check_counter.most_common(10)
    ]

    # ─── Prepare PR detail rows ─────────────────────────────
    pr_details = []
    for pr in sorted(classified_prs, key=lambda x: -x["pr_num"]):
        pr_key = str(pr["pr_num"])
        score_entry = scores.get(pr_key, {})

        # Pick best available score
        if args.scoring_method == "llm" and "llm_score" in score_entry:
            score = score_entry["llm_score"]
            reason = score_entry.get("llm_reason", "")
        else:
            score = score_entry.get("rules_score", 0)
            reason = score_entry.get("rules_reason", "")

        pr_repo = pr.get("repo", repos[0] if len(repos) == 1 else "")
        pr_details.append({
            "pr_num": pr["pr_num"],
            "repo": pr_repo,
            "github_url": pr.get("github_host", GITHUB_BASE_URL),
            "author": pr["author"],
            "title": pr["title"],
            "pr_type": pr["pr_type"],
            "type_badge": type_badge(pr["pr_type"]),
            "test_applicable": pr.get("test_applicable", True),
            # All test level flags
            **{f"has_{level}": pr.get(f"has_{level}", False) for level in ALL_TEST_LEVELS},
            "test_levels": pr.get("test_levels", []),
            "test_badges": test_badges(pr),
            "ci_state": pr.get("ci_state", "unknown"),
            "ci_badge": ci_badge(pr),
            "ci_failing": pr.get("ci_failing", False),
            "failed_checks_str": "; ".join(pr.get("failed_checks", [])) if pr.get("failed_checks") else ("CI checks failed" if pr.get("ci_failing") else ""),
            "score": score,
            "score_reason": reason,
            "description": pr.get("description", ""),
            "tribe": pr.get("tribe", "") or (pr.get("org", {}).get("tribe", "") if pr.get("org") else ""),
            "team": pr.get("squad", "") or (pr.get("org", {}).get("team", "") if pr.get("org") else ""),
            "display_name": pr.get("author_name", "") or (pr.get("org", {}).get("name", "") if pr.get("org") else ""),
        })

    # Enrich engineer rows with org data from classified PRs (if not already set by aggregate)
    engineer_org = {}
    for pr in classified_prs:
        author = pr["author"]
        if author not in engineer_org:
            name = pr.get("author_name", "") or (pr.get("org", {}).get("name", "") if pr.get("org") else "")
            tribe = pr.get("tribe", "") or (pr.get("org", {}).get("tribe", "") if pr.get("org") else "")
            team = pr.get("squad", "") or (pr.get("org", {}).get("team", "") if pr.get("org") else "")
            if name or tribe or team:
                engineer_org[author] = {"name": name, "tribe": tribe, "team": team}

    for row in engineer_rows:
        org = engineer_org.get(row["engineer"], {})
        if not row.get("display_name"): row["display_name"] = org.get("name", "")
        if not row.get("tribe"): row["tribe"] = org.get("tribe", "")
        if not row.get("team"): row["team"] = org.get("team", "")

    # Collect unique tribes and teams for filters
    all_tribes = sorted(set(r["tribe"] for r in engineer_rows if r["tribe"]))
    all_teams = sorted(set(r["team"] for r in engineer_rows if r["team"]))

    # ─── Generate HTML ──────────────────────────────────────
    template_dir = Path(__file__).parent / "templates"
    env = Environment(loader=FileSystemLoader(str(template_dir)), autoescape=False)
    template = env.get_template("report.html")

    html = template.render(
        github_base_url=GITHUB_BASE_URL,
        repos=repos,
        repo=repos[0] if len(repos) == 1 else ", ".join(repos),
        start_date=args.start,
        end_date=args.end,
        scoring_method=args.scoring_method,
        total_classified=len(classified_prs),
        total_excluded=args.excluded_bots + args.excluded_stg_prd,
        excluded_bots=args.excluded_bots,
        excluded_stg_prd=args.excluded_stg_prd,
        num_engineers=num_engineers,
        sum_prs=sum_prs,
        sum_code_prs=sum_code_prs,
        sum_non_code_prs=sum_non_code_prs,
        sum_tests=sum_tests,
        sum_unit=sum_unit,
        sum_api=sum_api,
        sum_e2e=sum_e2e,
        test_level_sums=test_level_sums,
        test_level_display=TEST_LEVEL_DISPLAY,
        test_level_patterns_desc=TEST_LEVEL_PATTERNS_DESC,
        test_level_badge_class=TEST_LEVEL_BADGE_CLASS,
        all_test_levels=active_test_levels,
        sum_ci_changes=sum_ci_changes,
        sum_failing=sum_failing,
        sum_unknown_ci=sum_unknown_ci,
        avg_desc_all=avg_desc_all,
        pct_tests_all=pct_tests_all,
        pct_failing_all=pct_failing_all,
        pct_non_code=pct_non_code,
        top_failing_checks=top_failing_checks,
        engineer_rows=engineer_rows,
        pr_details=pr_details,
        all_tribes=all_tribes,
        all_teams=all_teams,
        all_repos=sorted(set(p.get("repo", "") for p in classified_prs if p.get("repo"))),
        repo_stats=repo_stats,
        color_test=color_test,
        color_ci=color_ci,
        color_desc=color_desc,
    )

    html_path = output_dir / "project_quality_report.html"
    with open(html_path, "w") as f:
        f.write(html)
    print(f"  HTML report: {html_path}")

    # ─── Generate Summary CSV ───────────────────────────────
    summary_csv = output_dir / "project_quality_metrics.csv"
    fieldnames = [
        "engineer", "display_name", "tribe", "team",
        "total_prs", "code_prs", "non_code_prs",
        "prs_with_tests", "pct_with_tests",
        "prs_with_unit_tests", "prs_with_api_tests", "prs_with_e2e_tests",
    ] + [f"prs_with_{level}" for level in ALL_TEST_LEVELS] + [
        "prs_with_ci_changes", "prs_merged_failing_ci", "prs_unknown_ci",
        "pct_failing_ci",
        "avg_description_score",
    ]
    with open(summary_csv, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        for r in engineer_rows:
            writer.writerow(r)
    print(f"  Summary CSV: {summary_csv}")

    # ─── Generate Detail CSV ────────────────────────────────
    detail_csv = output_dir / "project_quality_details.csv"
    detail_fields = [
        "pr_number", "repo", "author", "title", "description", "pr_type",
        "test_applicable", "has_tests", "test_levels",
    ] + [f"has_{level}" for level in ALL_TEST_LEVELS] + [
        "has_ci_changes", "ci_state", "ci_failing", "failed_checks",
        "rules_score", "rules_reason", "llm_score", "llm_reason",
    ]
    with open(detail_csv, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=detail_fields)
        writer.writeheader()
        for pr in sorted(classified_prs, key=lambda x: -x["pr_num"]):
            pr_key = str(pr["pr_num"])
            score_entry = scores.get(pr_key, {})
            row = {
                "pr_number": pr["pr_num"],
                "repo": pr.get("repo", ""),
                "author": pr["author"],
                "title": pr["title"],
                "description": pr.get("description", ""),
                "pr_type": pr["pr_type"],
                "test_applicable": pr.get("test_applicable", True),
                "has_tests": pr.get("has_tests", False),
                "test_levels": ", ".join(pr.get("test_levels", [])),
                **{f"has_{level}": pr.get(f"has_{level}", False) for level in ALL_TEST_LEVELS},
                "has_ci_changes": pr.get("has_ci_changes", False),
                "ci_state": pr.get("ci_state", "unknown"),
                "ci_failing": pr.get("ci_failing", False),
                "failed_checks": "; ".join(pr.get("failed_checks", [])),
                "rules_score": score_entry.get("rules_score", ""),
                "rules_reason": score_entry.get("rules_reason", ""),
                "llm_score": score_entry.get("llm_score", ""),
                "llm_reason": score_entry.get("llm_reason", ""),
            }
            writer.writerow(row)
    print(f"  Detail CSV: {detail_csv}")

    print(f"\n  Done! All outputs in: {output_dir}/")


if __name__ == "__main__":
    main()
