#!/usr/bin/env python3
"""
Step 4: Aggregate PR metrics per engineer.

Reads classified PRs and scores, produces per-engineer summary.

Usage:
    python aggregate.py [--classified classified_prs.json]
                        [--scores rules_scores.json]
                        [--llm-scores llm_scores.json]
                        [--output aggregated.json]

Outputs:
    aggregated.json  (per-engineer aggregated metrics)
"""

import argparse
import json
from collections import defaultdict
from pathlib import Path

from config import ALL_TEST_LEVELS, TEST_LEVEL_DISPLAY


def pct(num, denom):
    if denom == 0:
        return 0.0
    return round(num / denom * 100, 1)


def aggregate(classified_prs, scores):
    """Aggregate metrics per engineer."""
    engineers = defaultdict(lambda: {
        "total_prs": 0,
        "code_prs": 0,
        "non_code_prs": 0,
        "prs_with_tests": 0,
        **{f"prs_with_{level}": 0 for level in ALL_TEST_LEVELS},
        "prs_with_ci_changes": 0,
        "prs_failing_ci": 0,
        "prs_unknown_ci": 0,
        "desc_scores": [],
        "repos": set(),
    })

    for pr in classified_prs:
        author = pr["author"]
        eng = engineers[author]
        eng["total_prs"] += 1
        if pr.get("repo"):
            eng["repos"].add(pr["repo"])
        # Org data (take last seen — should be consistent)
        if pr.get("author_name"):
            eng["display_name"] = pr["author_name"]
        if pr.get("tribe"):
            eng["tribe"] = pr["tribe"]
        if pr.get("squad"):
            eng["team"] = pr["squad"]
        if pr.get("role"):
            eng["role"] = pr.get("role", "")

        # PR type tracking
        if pr["pr_type"] == "code":
            eng["code_prs"] += 1
        else:
            eng["non_code_prs"] += 1

        # Test inclusion (only for code PRs)
        if pr.get("test_applicable", True):
            if pr.get("has_tests"):
                eng["prs_with_tests"] += 1
            # Count each test level
            for level in ALL_TEST_LEVELS:
                if pr.get(f"has_{level}"):
                    eng[f"prs_with_{level}"] += 1

        # CI changes
        if pr.get("has_ci_changes"):
            eng["prs_with_ci_changes"] += 1

        # CI status (all PRs)
        ci_state = pr.get("ci_state", "unknown")
        if ci_state == "fail" or pr.get("ci_failing"):
            eng["prs_failing_ci"] += 1
        elif ci_state == "unknown":
            eng["prs_unknown_ci"] += 1

        # Description score
        pr_key = str(pr["pr_num"])
        if pr_key in scores:
            # Prefer LLM score if available, fall back to rules
            score_entry = scores[pr_key]
            score = score_entry.get("llm_score") or score_entry.get("rules_score", 0)
            eng["desc_scores"].append(score)

    # Build summary rows
    rows = []
    for name, m in sorted(engineers.items(), key=lambda x: -x[1]["total_prs"]):
        avg_desc = round(sum(m["desc_scores"]) / len(m["desc_scores"]), 1) if m["desc_scores"] else 0
        row = {
            "engineer": name,
            "display_name": m.get("display_name", ""),
            "tribe": m.get("tribe", ""),
            "team": m.get("team", ""),
            "role": m.get("role", ""),
            "repos": sorted(m["repos"]),
            "total_prs": m["total_prs"],
            "code_prs": m["code_prs"],
            "non_code_prs": m["non_code_prs"],
            "prs_with_tests": m["prs_with_tests"],
            "pct_with_tests": pct(m["prs_with_tests"], m["code_prs"]),
            # All test levels
            **{f"prs_with_{level}": m[f"prs_with_{level}"] for level in ALL_TEST_LEVELS},
            # Legacy aliases for backward compatibility
            "prs_with_unit_tests": m["prs_with_unit"],
            "prs_with_api_tests": m["prs_with_api"],
            "prs_with_e2e_tests": (
                m["prs_with_e2e_web"]
                + m["prs_with_e2e_mobile_wdio"]
                + m["prs_with_e2e_mobile_detox"]
            ),
            "prs_with_ci_changes": m["prs_with_ci_changes"],
            "prs_merged_failing_ci": m["prs_failing_ci"],
            "prs_unknown_ci": m["prs_unknown_ci"],
            "pct_failing_ci": pct(m["prs_failing_ci"], m["total_prs"]),
            "avg_description_score": avg_desc,
        }
        rows.append(row)

    return rows


def main():
    parser = argparse.ArgumentParser(description="Aggregate per-engineer metrics")
    parser.add_argument("--classified", default="classified_prs.json")
    parser.add_argument("--scores", default="rules_scores.json")
    parser.add_argument("--llm-scores", default=None, help="LLM scores file (optional)")
    parser.add_argument("--output", default="aggregated.json")
    args = parser.parse_args()

    print("=" * 60)
    print("Step 4: Aggregate Metrics")
    print("=" * 60)

    with open(args.classified) as f:
        classified_prs = json.load(f)

    scores = {}
    if Path(args.scores).exists():
        with open(args.scores) as f:
            scores = json.load(f)

    # Merge LLM scores if available
    if args.llm_scores and Path(args.llm_scores).exists():
        print(f"  Loading LLM scores from: {args.llm_scores}")
        with open(args.llm_scores) as f:
            llm_scores = json.load(f)
        for pr_key, llm_entry in llm_scores.items():
            if pr_key in scores:
                scores[pr_key].update(llm_entry)
            else:
                scores[pr_key] = llm_entry
        print(f"  Merged {len(llm_scores)} LLM scores")

    rows = aggregate(classified_prs, scores)

    # Print summary
    total_prs = sum(r["total_prs"] for r in rows)
    total_code = sum(r["code_prs"] for r in rows)
    total_noncode = sum(r["non_code_prs"] for r in rows)
    total_with_tests = sum(r["prs_with_tests"] for r in rows)
    total_failing = sum(r["prs_merged_failing_ci"] for r in rows)
    avg_desc = round(sum(r["avg_description_score"] for r in rows) / len(rows), 1) if rows else 0

    print(f"\n  Engineers:        {len(rows)}")
    print(f"  Total PRs:        {total_prs} ({total_code} code, {total_noncode} non-code)")
    print(f"  With tests:       {total_with_tests} ({pct(total_with_tests, total_code)}% of code PRs)")
    print(f"  Failing CI:       {total_failing} ({pct(total_failing, total_prs)}%)")
    print(f"  Avg desc score:   {avg_desc}/5")

    # Test level breakdown
    print(f"\n  Test Level Breakdown:")
    for level in ALL_TEST_LEVELS:
        level_total = sum(r[f"prs_with_{level}"] for r in rows)
        if level_total > 0:
            display = TEST_LEVEL_DISPLAY.get(level, level)
            print(f"    {display}: {level_total}")

    with open(args.output, "w") as f:
        json.dump(rows, f, indent=2)
    print(f"\n  Aggregated data written to: {args.output}")


if __name__ == "__main__":
    main()
