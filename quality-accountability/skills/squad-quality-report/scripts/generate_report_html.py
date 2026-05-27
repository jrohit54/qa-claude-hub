#!/usr/bin/env python3
"""
Render insights.json → report.html + engineers.csv + squads.csv + work_history.csv.
"""

import argparse
import csv
import json
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

import profiles
import tribe_slugs


TEMPLATE_DIR = Path(__file__).parent / "templates"


def _sparkline_svg(values, width=60, height=14, pad=1):
    """Return a tiny inline SVG polyline sparkline for the given values."""
    if not values:
        return ""
    lo, hi = min(values), max(values)
    span = hi - lo if hi != lo else 1
    n = len(values)
    points = []
    for i, v in enumerate(values):
        x = pad + (i * (width - 2 * pad)) / max(n - 1, 1)
        y = height - pad - ((v - lo) * (height - 2 * pad)) / span
        points.append(f"{x:.1f},{y:.1f}")
    last = values[-1]
    last_x = pad + ((n - 1) * (width - 2 * pad)) / max(n - 1, 1)
    last_y = height - pad - ((last - lo) * (height - 2 * pad)) / span
    return (
        f'<svg width="{width}" height="{height}" viewBox="0 0 {width} {height}" '
        f'role="img" aria-label="sparkline" xmlns="http://www.w3.org/2000/svg">'
        f'<polyline fill="none" stroke="#8b949e" stroke-width="1" points="{" ".join(points)}"/>'
        f'<circle cx="{last_x:.1f}" cy="{last_y:.1f}" r="1.6" fill="#1f2328"/>'
        f'</svg>'
    )


def _format_value(key, value):
    """Human-readable formatting of a metric value for the template."""
    if value is None:
        return "—"
    if isinstance(value, float):
        # Percentages and rates go to 1 decimal; counts/indexes go to 2.
        if key.endswith("_pct") or key.endswith("_rate") or key.endswith("_avg"):
            return f"{value:.1f}"
        return f"{value:.2f}".rstrip("0").rstrip(".")
    return str(value)


def _sections_for(engineer):
    """Pick the SECTIONS list for this engineer's metric set."""
    return profiles.SECTIONS.get(engineer["metric_set"], [])


def _lookup_metric(engineer, metric_key):
    """Fetch a metric value from the right place for the engineer."""
    if metric_key.startswith("squad_"):
        # Squad rollups are on the engineer's squad entry, not here — handled
        # separately in the card context. Return 0 as a safe default.
        return engineer.get("current_metrics", {}).get(metric_key, 0)
    if metric_key in ("test_inclusion_pct", "ci_compliance_pct", "description_quality_avg"):
        return engineer.get("qaf", {}).get(metric_key, 0)
    if metric_key == "content_class_counts":
        return engineer.get("content_class_counts", {})
    return engineer.get("current_metrics", {}).get(metric_key, 0)


def partition_insights_by_tribe(insights: dict, tribe_name: str) -> dict:
    """Return a new insights dict containing only engineers/squads belonging
    to `tribe_name`.

    - `engineers` is filtered to those whose `tribe` field equals
      `tribe_name`.
    - `squads` is filtered to those that have at least one engineer in
      the filtered list (membership determined by squad name).
    - `meta` is preserved verbatim (carries the original scope label
      of the whole run; the tribe scoping is reflected in the output
      filename, not in meta).
    - The input dict is not mutated (engineer/squad dicts are shared
      by reference, not copied — by convention callers do not mutate
      engineer/squad fields after partitioning; `main()` runs the
      `_enrich_engineers_with_squad_rollups()` enrichment ONCE on the
      full insights before this function is called, so partitioned
      engineers already carry the merged `squad_*` keys).
    """
    engineers = [e for e in insights.get("engineers", [])
                 if e.get("tribe") == tribe_name]
    squad_names = {e["squad"] for e in engineers}
    squads = [s for s in insights.get("squads", []) if s["name"] in squad_names]
    return {
        "meta": insights["meta"],
        "squads": squads,
        "engineers": engineers,
    }


def _enrich_engineers_with_squad_rollups(insights):
    """Merge squad rollups into each engineer's current_metrics so EM cards
    can read squad_prs_merged / squad_* from the same path. Mutates engineers."""
    squads_by_name = {s["name"]: s for s in insights["squads"]}
    for e in insights["engineers"]:
        rollup = squads_by_name.get(e["squad"], {})
        for k, v in rollup.items():
            if k.startswith("squad_"):
                e["current_metrics"][k] = v


def render_html_for_tribe(insights, html_out, tribe=None):
    """Render the report HTML for the given (already partitioned) insights
    dict. If `tribe` is provided, it appears in the page title and h1.
    """
    engineers_by_slug = {e["slug"]: e for e in insights["engineers"]}

    env = Environment(
        loader=FileSystemLoader(str(TEMPLATE_DIR)),
        autoescape=select_autoescape(["html"]),
    )
    env.globals["format_value"] = _format_value
    env.globals["sparkline_svg"] = _sparkline_svg
    env.globals["lookup_metric"] = _lookup_metric
    env.globals["sections_for"] = _sections_for
    env.globals["metric_labels"] = profiles.METRIC_LABELS

    template = env.get_template("report.html.j2")
    html = template.render(
        meta=insights["meta"],
        squads=insights["squads"],
        engineers=insights["engineers"],
        engineers_by_slug=engineers_by_slug,
        insights_json=json.dumps(insights, ensure_ascii=False),
        tribe=tribe,
    )
    Path(html_out).parent.mkdir(parents=True, exist_ok=True)
    Path(html_out).write_text(html)
    print(f"Wrote HTML: {html_out}")


def write_csvs(insights, engineers_csv, squads_csv, work_history_csv):
    """Write the three CSV files. CSVs are single-file (all tribes) — each
    row carries a `tribe` column so consumers can filter ad-hoc."""
    # engineers.csv — one row per engineer, flat columns
    eng_fields = [
        "slug", "name", "squad", "tribe", "role", "seniority", "chip",
        "prs_merged", "tickets_completed", "reviews_given", "review_comments",
        "jira_comments", "avg_cycle_time_hrs", "median_cycle_time_hrs",
        "lead_time_hrs", "concurrent_task_index", "avg_review_turnaround_hrs",
        "code_churn_pct", "avg_comments_per_pr", "revert_rate",
        "first_pass_approval_rate", "stale_ticket_count", "blocker_resolution_hrs",
        "test_inclusion_pct", "ci_compliance_pct", "description_quality_avg",
        "content_substantive", "content_moderate", "content_rollout",
        "content_tooling", "content_trivial",
    ]
    with open(engineers_csv, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=eng_fields)
        w.writeheader()
        for e in insights["engineers"]:
            row = {k: "" for k in eng_fields}
            row["slug"] = e["slug"]; row["name"] = e["name"]
            row["squad"] = e["squad"]; row["tribe"] = e["tribe"]
            row["role"] = e["role"]; row["seniority"] = e.get("seniority") or ""
            row["chip"] = e["chip"]
            for k, v in (e.get("current_metrics") or {}).items():
                if k in row:
                    row[k] = v
            for k, v in (e.get("qaf") or {}).items():
                if k in row:
                    row[k] = v
            for cls in ("substantive", "moderate", "rollout", "tooling", "trivial"):
                row[f"content_{cls}"] = (e.get("content_class_counts") or {}).get(cls, 0)
            w.writerow(row)

    # squads.csv — one row per squad
    squad_fields = ["name", "engineer_count", "squad_prs_merged",
                    "squad_tickets_completed", "squad_avg_cycle_time_hrs",
                    "squad_test_inclusion_pct", "squad_ci_compliance_pct",
                    "squad_description_quality_avg", "squad_stale_ticket_count"]
    with open(squads_csv, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=squad_fields)
        w.writeheader()
        for s in insights["squads"]:
            w.writerow({k: s.get(k, "") for k in squad_fields})

    # work_history.csv — one row per PR or ticket
    wh_fields = ["engineer_slug", "kind", "url_or_key", "title", "date", "repo_or_type", "content_class", "status"]
    with open(work_history_csv, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=wh_fields)
        w.writeheader()
        for e in insights["engineers"]:
            for pr in (e.get("work_history") or {}).get("prs", []) or []:
                w.writerow({
                    "engineer_slug": e["slug"], "kind": "pr",
                    "url_or_key": pr.get("url", ""), "title": pr.get("title", ""),
                    "date": pr.get("merged_at", ""), "repo_or_type": pr.get("repo", ""),
                    "content_class": pr.get("content_class", ""), "status": "merged",
                })
            for t in (e.get("work_history") or {}).get("tickets", []) or []:
                w.writerow({
                    "engineer_slug": e["slug"], "kind": "ticket",
                    "url_or_key": t.get("key", ""), "title": t.get("summary", ""),
                    "date": t.get("done_date", ""), "repo_or_type": t.get("type", ""),
                    "content_class": "", "status": t.get("status", ""),
                })

    print(f"Wrote CSVs: {engineers_csv}, {squads_csv}, {work_history_csv}")


def main():
    p = argparse.ArgumentParser(description="Render squad-quality-report HTML (one per tribe) + CSVs")
    p.add_argument("--insights", required=True, help="Path to insights.json")
    p.add_argument("--output-dir", required=True,
                   help="Directory where report-<tribe-slug>.html and engineers.csv / squads.csv / work_history.csv are written")
    args = p.parse_args()

    insights = json.loads(Path(args.insights).read_text())
    _enrich_engineers_with_squad_rollups(insights)

    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    # One HTML per tribe present in the insights. Sorted for deterministic
    # output order so the printed-file lines don't shuffle between runs.
    tribes = tribe_slugs.tribes_in_insights(insights)
    if not tribes:
        raise SystemExit(
            "No tribes found in insights.json — every engineer must have a non-empty `tribe` field."
        )
    for tribe in tribes:
        slug = tribe_slugs.slug_for_tribe(tribe)
        partitioned = partition_insights_by_tribe(insights, tribe)
        render_html_for_tribe(
            partitioned,
            html_out=str(out_dir / f"report-{slug}.html"),
            tribe=tribe,
        )

    # CSVs are single-file (every row already carries the `tribe` column).
    write_csvs(
        insights,
        engineers_csv=str(out_dir / "engineers.csv"),
        squads_csv=str(out_dir / "squads.csv"),
        work_history_csv=str(out_dir / "work_history.csv"),
    )


if __name__ == "__main__":
    main()
