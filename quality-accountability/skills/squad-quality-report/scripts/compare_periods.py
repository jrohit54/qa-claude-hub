#!/usr/bin/env python3
"""
Compare two squad-quality-report insights.json files (baseline vs current)
and produce a single self-contained HTML page with per-squad metric deltas.

Used to answer "how did the situation improve since January?" by running the
pipeline twice (once per period) and stitching the squad rollups together.
"""

import argparse
import datetime as _dt
import json
from pathlib import Path

import tribe_slugs

# ─── Improvement direction per metric ───────────────────────────────
# Higher-is-better metrics improve when the value goes up.
# Lower-is-better metrics improve when the value goes down.

_HIGHER_BETTER = {
    "squad_prs_merged",
    "squad_tickets_completed",
    "squad_test_inclusion_pct",
    "squad_ci_compliance_pct",
    "squad_description_quality_avg",
}

_LOWER_BETTER = {
    "squad_avg_cycle_time_hrs",
    "squad_stale_ticket_count",
}


def improvement_direction(metric_key):
    """Return 'higher_better' or 'lower_better' for the given metric.

    Unknown metrics default to higher_better — a safe default that avoids
    crashing on metrics added later that we haven't classified yet.
    """
    if metric_key in _LOWER_BETTER:
        return "lower_better"
    return "higher_better"


# Flat-zone thresholds: a change is "flat" if it's below BOTH the relative
# pct threshold AND the absolute threshold.
_FLAT_PCT = 2.0
_FLAT_ABS = 0.5


def delta(baseline, current, metric_key):
    """Compute a structured delta between baseline and current values.

    Returns a dict with:
      direction:  "improved" | "regressed" | "flat"
      arrow:      "↑" | "→" | "↓"   (always points to "improved" direction)
      abs_change: signed numeric delta
      pct_change: signed % delta, or None if baseline is 0 (or both 0)
    """
    abs_change = current - baseline

    if baseline == 0:
        pct_change = None
    else:
        pct_change = round(100.0 * abs_change / baseline, 2)

    # Flatness check:
    # - If pct is defined and below the relative threshold → flat (noise).
    # - If pct is undefined (baseline=0) and absolute change is tiny → flat.
    # The abs threshold only applies when pct is unavailable; when pct is
    # available it takes precedence (avoids masking a real % move just because
    # the raw number is small, e.g. 3.0→3.2 description quality at 6.7%).
    if pct_change is not None:
        is_flat = abs(pct_change) < _FLAT_PCT
    else:
        is_flat = abs(abs_change) < _FLAT_ABS
    if is_flat:
        return {
            "direction": "flat",
            "arrow": "→",
            "abs_change": abs_change,
            "pct_change": pct_change,
        }

    direction_better = improvement_direction(metric_key)
    if direction_better == "higher_better":
        improved = abs_change > 0
    else:  # lower_better
        improved = abs_change < 0

    return {
        "direction": "improved" if improved else "regressed",
        "arrow": "↑" if improved else "↓",
        "abs_change": abs_change,
        "pct_change": pct_change,
    }


def qaf_color(metric_key, value):
    """Classify a QAF metric value as green / yellow / red per the published
    Quality Accountability Framework thresholds.

    Non-QAF metrics return "neutral" (the comparison page colors them by
    delta direction instead, not by absolute value).
    """
    if metric_key == "squad_test_inclusion_pct":
        if value >= 50: return "green"
        if value >= 25: return "yellow"
        return "red"

    if metric_key == "squad_ci_compliance_pct":
        # Our metric is green-rate (% PRs merged with green CI). Higher is
        # better. The QAF thresholds are stated for the inverse (% with
        # failing CI), so we flip:
        #   ≤5% failing  ⇒ ≥95% green-rate  ⇒ green
        #   6–15% failing ⇒ 85–94% green-rate ⇒ yellow
        #   >15% failing ⇒ <85% green-rate ⇒ red
        if value >= 95: return "green"
        if value >= 85: return "yellow"
        return "red"

    if metric_key == "squad_description_quality_avg":
        if value >= 3.0: return "green"
        if value >= 2.0: return "yellow"
        return "red"

    return "neutral"


COMPARE_METRICS = [
    # (key, label, format_kind)  — format_kind drives the template render
    ("squad_prs_merged",              "PRs merged",                 "count"),
    ("squad_tickets_completed",       "Tickets completed",          "count"),
    ("squad_avg_cycle_time_hrs",      "Avg cycle time (h)",         "hours"),
    ("squad_test_inclusion_pct",      "Test inclusion %",           "pct"),
    ("squad_ci_compliance_pct",       "CI compliance %",            "pct"),
    ("squad_description_quality_avg", "Description quality (1–5)",  "score"),
    ("squad_stale_ticket_count",      "Stale ticket count",         "count"),
]


def _index_squads(insights):
    """Map squad name → squad rollup dict from an insights.json payload."""
    return {s["name"]: s for s in insights.get("squads", [])}


def _tribe_for_squad(insights, squad_name):
    """Find a tribe label for the squad by inspecting any engineer in it."""
    for e in insights.get("engineers", []):
        if e.get("squad") == squad_name:
            return e.get("tribe", "")
    return ""


def _row_for(metric_key, label, baseline_squad, current_squad, missing_in):
    """Build a single metric row with baseline, current, delta, and colors."""
    b_val = baseline_squad.get(metric_key, 0) if baseline_squad else 0
    c_val = current_squad.get(metric_key, 0) if current_squad else 0
    return {
        "key": metric_key,
        "label": label,
        "baseline": b_val,
        "current":  c_val,
        "delta":    delta(b_val, c_val, metric_key),
        "baseline_color": qaf_color(metric_key, b_val) if baseline_squad else "neutral",
        "current_color":  qaf_color(metric_key, c_val) if current_squad else "neutral",
    }


# format_kind per metric — used by format_value to pick a renderer
_FORMAT_KIND = {key: kind for (key, _label, kind) in COMPARE_METRICS}


def format_value(row, which="baseline"):
    """Render a metric value for display in the comparison table.

    `which` is "baseline" or "current". Format kind is looked up by metric
    key from COMPARE_METRICS.
    """
    val = row[which]
    kind = _FORMAT_KIND.get(row["key"], "count")
    if kind == "count":
        return str(int(val))
    if kind == "hours":
        return f"{val:.1f}"
    if kind == "pct":
        return f"{int(round(val))}%"
    if kind == "score":
        return f"{val:.1f}"
    return str(val)


def format_delta(d):
    """Render a delta dict for display.

    - flat: "flat"
    - has pct: "+50%" / "-27%"
    - no pct (baseline=0, abs change > 0): "+5 (from 0)"
    """
    if d["direction"] == "flat":
        return "flat"
    if d["pct_change"] is None:
        # Baseline was 0; show absolute change with provenance
        sign = "+" if d["abs_change"] > 0 else "-"
        return f"{sign}{abs(d['abs_change']):g} (from 0)"
    sign = "+" if d["pct_change"] > 0 else "-"
    return f"{sign}{int(round(abs(d['pct_change'])))}%"


def build_squad_blocks(baseline_insights, current_insights):
    """Build the per-squad comparison blocks for the template.

    Order: squads from the baseline first (in their baseline order), then any
    squads that appear only in current. A squad missing in either period is
    flagged with `missing_in_baseline` / `missing_in_current` so the template
    can render placeholders.
    """
    baseline_squads = _index_squads(baseline_insights)
    current_squads  = _index_squads(current_insights)

    ordered_names = []
    seen = set()
    for s in baseline_insights.get("squads", []):
        if s["name"] not in seen:
            ordered_names.append(s["name"]); seen.add(s["name"])
    for s in current_insights.get("squads", []):
        if s["name"] not in seen:
            ordered_names.append(s["name"]); seen.add(s["name"])

    blocks = []
    for name in ordered_names:
        b = baseline_squads.get(name)
        c = current_squads.get(name)
        # Tribe — prefer current if available, fall back to baseline
        tribe = _tribe_for_squad(current_insights, name) or _tribe_for_squad(baseline_insights, name)
        rows = [
            _row_for(metric_key, label, b, c, None)
            for (metric_key, label, _kind) in COMPARE_METRICS
        ]
        blocks.append({
            "squad": name,
            "tribe": tribe,
            "baseline_engineer_count": (b or {}).get("engineer_count", 0),
            "current_engineer_count":  (c or {}).get("engineer_count", 0),
            "missing_in_baseline": b is None,
            "missing_in_current":  c is None,
            "rows": rows,
        })
    return blocks


def summarize(blocks):
    """Tally improved / regressed / flat across all rows of all blocks."""
    improved = regressed = flat = 0
    for b in blocks:
        for row in b["rows"]:
            d = row["delta"]["direction"]
            if d == "improved":  improved  += 1
            elif d == "regressed": regressed += 1
            else:                  flat      += 1
    return {"improved": improved, "regressed": regressed, "flat": flat}


def blocks_by_tribe(blocks: list) -> dict:
    """Group squad-comparison blocks by their `tribe` field.

    Returns dict: tribe_name → list of blocks (preserving order within a
    tribe). Blocks with an empty tribe field are grouped under "" so they
    don't crash the renderer; the caller decides how to handle that case
    (a single "unknown.html" output, log a warning, etc.).
    """
    grouped = {}
    for b in blocks:
        grouped.setdefault(b.get("tribe", "") or "", []).append(b)
    return grouped


def render_html(baseline_insights, current_insights, blocks, tribe=None):
    """Render the comparison HTML using the Jinja template.

    If `tribe` is provided, it appears in the page title and h1 — used
    by the per-tribe rendering loop in main().
    """
    from jinja2 import Environment, FileSystemLoader, StrictUndefined

    template_dir = Path(__file__).parent / "templates"
    env = Environment(loader=FileSystemLoader(str(template_dir)),
                      undefined=StrictUndefined,
                      autoescape=True)
    env.globals["format_value"] = format_value
    env.globals["format_delta"] = format_delta

    template = env.get_template("compare.html.j2")
    bm = baseline_insights["meta"]
    cm = current_insights["meta"]
    return template.render(
        baseline_label=bm["scope_label"],
        baseline_since=bm["since"],
        baseline_until=bm["until"],
        current_label=cm["scope_label"],
        current_since=cm["since"],
        current_until=cm["until"],
        blocks=blocks,
        summary=summarize(blocks),
        generated=_dt.datetime.now(_dt.UTC).isoformat(timespec="seconds"),
        tribe=tribe,
    )


def main():
    p = argparse.ArgumentParser(
        description="Compare two squad-quality-report insights.json files "
                    "and produce one comparison HTML per tribe.")
    p.add_argument("--baseline", required=True, help="Baseline insights.json (e.g. January)")
    p.add_argument("--current",  required=True, help="Current insights.json (e.g. April)")
    p.add_argument("--output-dir", required=True,
                   help="Directory where compare-<tribe-slug>.html files are written")
    args = p.parse_args()

    baseline = json.loads(Path(args.baseline).read_text())
    current  = json.loads(Path(args.current).read_text())

    blocks = build_squad_blocks(baseline, current)
    grouped = blocks_by_tribe(blocks)

    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    overall_summary = summarize(blocks)
    print(f"Squads compared: {len(blocks)}")
    print(f"Improved metrics: {overall_summary['improved']}")
    print(f"Regressed metrics: {overall_summary['regressed']}")
    print(f"Flat metrics: {overall_summary['flat']}")

    # One HTML per tribe present in either period (sorted for deterministic
    # output order). Empty-tribe blocks (if any data gap) go to compare-unknown.html.
    for tribe_name in sorted(grouped.keys()):
        slug = tribe_slugs.slug_for_tribe(tribe_name) if tribe_name else "unknown"
        html = render_html(baseline, current, grouped[tribe_name], tribe=tribe_name or None)
        out_path = out_dir / f"compare-{slug}.html"
        out_path.write_text(html)
        print(f"Wrote {out_path}  ({len(grouped[tribe_name])} squads)")


if __name__ == "__main__":
    main()
