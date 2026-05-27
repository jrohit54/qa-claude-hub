#!/usr/bin/env python3
"""
Schema declaration + cache validator for .cache/echelon_<slug>.json.

This module does NOT make Echelon MCP calls itself — MCP tools are only
available inside a Claude session. The session (following SKILL.md Phase 1)
writes the cache file directly using its Write tool. This module serves as
the single source of truth for the file shape, and is imported by
build_insights.py to read metrics by key consistently.

Run it as a CLI to validate a written cache:

    python3 fetch_echelon_metrics.py validate .cache/echelon_c-tsouza.json
"""

import argparse
import json
import sys
from pathlib import Path


# Required metric keys per quarter — must align with profiles.py METRIC_LABELS
# (minus content_class_counts + squad_* which are computed by build_insights.py,
# not fetched from Echelon). Boolean or count metrics default to 0; rate
# metrics default to 0.0.
REQUIRED_METRIC_KEYS = [
    # Activity
    "prs_merged",
    "tickets_completed",
    "reviews_given",
    "review_comments",
    "jira_comments",
    # Efficiency
    "avg_cycle_time_hrs",
    "median_cycle_time_hrs",
    "lead_time_hrs",
    "concurrent_task_index",
    "avg_review_turnaround_hrs",
    # Effectiveness
    "code_churn_pct",
    "avg_comments_per_pr",
    "revert_rate",
    "first_pass_approval_rate",
    # Delivery flow
    "stale_ticket_count",
    "blocker_resolution_hrs",
]


REQUIRED_TOP_LEVEL = ["engineer", "current_period", "metrics_by_quarter", "work_history"]
REQUIRED_ENGINEER_KEYS = ["slug", "name"]  # github_user_id / jira_user_id are nice-to-have
REQUIRED_CURRENT_PERIOD_KEYS = ["quarter_label", "since", "until"]


_MONTH_TO_QUARTER = {
    "january": 1, "february": 1, "march": 1,
    "april": 2, "may": 2, "june": 2,
    "july": 3, "august": 3, "september": 3,
    "october": 4, "november": 4, "december": 4,
}


def four_quarter_labels_ending_at(current_label):
    """Given a period label, return the 4 labels ending at that period.

    Supports two label formats:
    - Quarter labels like '2026-q2' — returns the quarter plus its 3 predecessors.
    - Month labels like '2026-january' — returns the 3 quarters preceding the
      month's containing quarter, then the month label itself as the current
      period. e.g. '2026-january' -> ['2025-q3', '2025-q4', '2026-q1', '2026-january'].

    Uses a simple linear 1-indexed quarter model: '<year>-q<1..4>'. Earlier
    quarters wrap into the previous year.
    """
    if "-q" in current_label:
        year, q = current_label.split("-q")
        year = int(year)
        q = int(q)
        labels = []
        for back in range(3, -1, -1):
            quarters_back = back
            yr = year
            qtr = q - quarters_back
            while qtr <= 0:
                qtr += 4
                yr -= 1
            labels.append(f"{yr}-q{qtr}")
        return labels

    # Month-format label like '2026-january'
    year_str, month_name = current_label.split("-", 1)
    year = int(year_str)
    month_lower = month_name.lower()
    if month_lower not in _MONTH_TO_QUARTER:
        raise ValueError(
            f"Unrecognized period label format: {current_label!r} "
            f"(expected '<year>-q<1..4>' or '<year>-<monthname>')"
        )
    containing_q = _MONTH_TO_QUARTER[month_lower]
    labels = []
    # The 2 quarters preceding the containing quarter, then the containing
    # quarter, then the month label itself as the current period.
    for back in range(2, -1, -1):
        yr = year
        qtr = containing_q - back
        while qtr <= 0:
            qtr += 4
            yr -= 1
        labels.append(f"{yr}-q{qtr}")
    labels.append(current_label)
    return labels


def validate(cache_path):
    """Validate a .cache/echelon_<slug>.json file.

    Returns (ok: bool, errors: list[str]). ok is True only if errors is empty.
    """
    errors = []
    try:
        d = json.loads(Path(cache_path).read_text())
    except Exception as e:
        return False, [f"cannot read/parse {cache_path}: {e}"]

    # Top-level keys
    for k in REQUIRED_TOP_LEVEL:
        if k not in d:
            errors.append(f"missing top-level key: {k}")

    # Engineer block
    eng = d.get("engineer", {})
    for k in REQUIRED_ENGINEER_KEYS:
        if k not in eng:
            errors.append(f"engineer.{k} is missing")

    # Current period
    cp = d.get("current_period", {})
    for k in REQUIRED_CURRENT_PERIOD_KEYS:
        if k not in cp:
            errors.append(f"current_period.{k} is missing")

    # 4 quarters ending at current_period.quarter_label must all appear in
    # metrics_by_quarter with every REQUIRED_METRIC_KEY.
    current_label = cp.get("quarter_label")
    if current_label:
        expected = four_quarter_labels_ending_at(current_label)
        mbq = d.get("metrics_by_quarter", {})
        for q in expected:
            if q not in mbq:
                errors.append(f"metrics_by_quarter missing quarter: {q}")
                continue
            for mk in REQUIRED_METRIC_KEYS:
                if mk not in mbq[q]:
                    errors.append(f"metrics_by_quarter.{q}.{mk} is missing")

    # Work history block
    wh = d.get("work_history")
    if wh is None:
        errors.append("missing work_history block")
    else:
        if "prs" not in wh:
            errors.append("work_history.prs is missing")
        if "tickets" not in wh:
            errors.append("work_history.tickets is missing")

    return (len(errors) == 0), errors


def main():
    p = argparse.ArgumentParser(description="Validate squad-quality-report Echelon cache files")
    sub = p.add_subparsers(dest="cmd", required=True)
    vp = sub.add_parser("validate", help="Validate a single cache file")
    vp.add_argument("cache_path", help="Path to .cache/echelon_<slug>.json")
    args = p.parse_args()

    if args.cmd == "validate":
        ok, errors = validate(args.cache_path)
        if ok:
            print(f"OK  {args.cache_path}")
            sys.exit(0)
        else:
            print(f"FAIL  {args.cache_path}")
            for e in errors:
                print(f"  - {e}")
            sys.exit(1)


if __name__ == "__main__":
    main()
