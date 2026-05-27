#!/usr/bin/env python3
"""
Read per-engineer caches and build insights.json.

Inputs (per engineer):
  .cache/echelon_<slug>.json   Echelon metrics + work history (from Phase 1)
  .cache/content_<slug>.json   PR content classification (from Phase 2)
  .cache/qaf_<slug>.json       QAF signals (from Phase 2)

Output:
  output/<scope>/insights.json with:
    - meta: scope label, date range, generated timestamp
    - squads: list of squad rollups in canonical order
    - engineers: list of per-engineer insights (values, trends, trend arrows,
      work history enriched with content class + test inclusion + CI state)
"""

import argparse
import datetime as dt
import json
import statistics
from pathlib import Path

import profiles


# Relative tolerance for trend arrow: ±5% of current value is considered flat.
TREND_FLAT_TOLERANCE = 0.05


def trend_arrow(values):
    """Return '↑', '↓', '→', or None for a list of up-to-4 chronological values.

    Compares the last value (current quarter) to the second-to-last (previous
    quarter). Returns '→' for flat inputs.

    Returns None to signal "insufficient history — suppress sparkline+arrow" when:
      - fewer than 2 values
      - all prior values are 0 and current is non-zero (artificial growth from zero-stub)
    The template hides the sparkline and arrow when this returns None.
    """
    if len(values) < 2:
        return None
    prior = values[:-1]
    curr = values[-1]
    # If everything before the current quarter is zero, we have no real history.
    # Happens when historical quarters are stubbed with zeros — avoid a fake ↑.
    if all(v == 0 for v in prior) and curr != 0:
        return None
    prev = values[-2]
    if curr == 0 and prev == 0:
        return "→"
    if prev == 0 and curr > 0:
        return "↑"
    if prev == 0 and curr < 0:
        return "↓"
    rel_delta = (curr - prev) / abs(prev)
    if abs(rel_delta) <= TREND_FLAT_TOLERANCE:
        return "→"
    return "↑" if rel_delta > 0 else "↓"


def _extract_trend(metrics_by_quarter, quarter_labels, metric_key):
    """Return a list of values for `metric_key` across the ordered quarter labels.
    Missing quarters contribute 0.
    """
    return [metrics_by_quarter.get(q, {}).get(metric_key, 0) for q in quarter_labels]


def _load_json(p):
    return json.loads(Path(p).read_text())


# ─── Ticket terminal-status set + local count helper ────────
# Echelon's `users_productivity_countCompletedTicketsByAssignee` is unreliable
# (returns 0 even for engineers with dozens of Done tickets). We use the
# work_history tickets (which Echelon also produces, and which match what
# the report's drilldown shows) as the source of truth.

TERMINAL_TICKET_STATUSES = {
    "Done", "Closed", "Resolved", "Released",
    "Cancelled", "Canceled",          # both UK and US spellings
    "Won't do", "Won’t do",      # straight (U+0027) and curly (U+2019) apostrophes
}


def compute_tickets_completed_local(work_history_tickets, since, until):
    """Count terminal-status tickets that completed within [since, until).

    `since` is inclusive, `until` is exclusive — matches the period semantics
    used elsewhere in the pipeline.

    Echelon's `users_workHistory_fetchUserTicketsByAssigneeOrReporter` already
    filters tickets by createdAt within the report period — empirically every
    ticket in the work_history was created within [since, until). So when
    `done_date` is missing (which is common for many Jira projects whose
    tickets resolve without a Resolution field set, e.g., the ENC project's
    Done tickets), trusting the period scope and counting the ticket gives
    far closer-to-truth numbers than excluding it. When `done_date` IS
    populated, prefer the strict date filter so that a January-created
    ticket whose actual close happened in March is not counted in January.
    """
    return sum(
        1 for t in (work_history_tickets or [])
        if t.get("status") in TERMINAL_TICKET_STATUSES
        and (
            (t.get("done_date") and since <= t["done_date"] < until)
            or not t.get("done_date")
        )
    )


def compute_prs_open(work_history_prs):
    """Count PRs in work_history.prs whose state is 'open'.

    Pre-2026-04-28 PR records may not have a `state` field; treat those as
    merged (the historical default).
    """
    return sum(
        1 for pr in (work_history_prs or [])
        if pr.get("state") == "open"
    )


def build_engineer_insights(roster_entry, cache_dir):
    """Build insights for a single engineer from their cache files.

    Returns a dict with keys:
      slug, name, squad, tribe, role, seniority, chip, metric_set,
      current_metrics, trend (dict: metric_key → list), trend_arrow (dict),
      qaf, content_class_counts, work_history, allocation_notes.
    """
    slug = roster_entry["slug"]
    role = roster_entry.get("role", "")
    seniority = roster_entry.get("seniority")
    profile = profiles.resolve(role, seniority)

    echelon_path = Path(cache_dir) / f"echelon_{slug}.json"
    if not echelon_path.exists():
        # Engineer skipped Phase 1. Return a stub so the report still renders.
        return {
            "slug": slug,
            "name": roster_entry.get("name", slug),
            "squad": roster_entry.get("squad", ""),
            "tribe": roster_entry.get("tribe", ""),
            "role": role,
            "seniority": seniority,
            "chip": profile["chip"],
            "metric_set": profile["metric_set"],
            "current_metrics": {},
            "trend": {},
            "trend_arrow": {},
            "qaf": {},
            "content_class_counts": {},
            "work_history": {"prs": [], "tickets": []},
            "allocation_notes": [],
            "missing_echelon_cache": True,
        }

    echelon = _load_json(echelon_path)
    current_label = echelon["current_period"]["quarter_label"]
    quarter_labels = sorted(echelon["metrics_by_quarter"].keys())

    # current metrics = values for the current quarter
    current = echelon["metrics_by_quarter"].get(current_label, {})

    # Build trend arrays and arrows for every metric we have 4 quarters of
    trend = {}
    trend_arrow_map = {}
    for mk in current.keys():
        values = _extract_trend(echelon["metrics_by_quarter"], quarter_labels, mk)
        trend[mk] = values
        trend_arrow_map[mk] = trend_arrow(values)

    # QAF signals (from compute_qaf_signals.py output)
    qaf_path = Path(cache_dir) / f"qaf_{slug}.json"
    qaf = {}
    if qaf_path.exists():
        raw = _load_json(qaf_path)
        qaf = {
            "test_inclusion_pct": raw.get("test_inclusion_rate", 0.0),
            "ci_compliance_pct": raw.get("ci_compliance_rate", 0.0),
            "description_quality_avg": raw.get("description_quality", 0.0),
            "code_pr_count": raw.get("code_pr_count", 0),
        }

    # Content classification counts (from classify_content.py output)
    content_counts = {}
    content_classified_prs = {}
    content_path = Path(cache_dir) / f"content_{slug}.json"
    if content_path.exists():
        cc = _load_json(content_path)
        content_counts = cc.get("counts", {})
        for pr in cc.get("prs", []):
            content_classified_prs[pr.get("url", "")] = pr.get("class", "")

    # Work history — PRs and tickets.
    # Echelon's `fetchUserPullRequestsWithRepository` returns merged PRs only.
    # The gh-fetch (prs_<slug>.json) has both merged AND open. So:
    #   - If Echelon work_history is empty (response-size limits), use gh-fetch
    #     wholesale.
    #   - Otherwise, keep Echelon's merged PRs as the source of truth and
    #     splice in any open PRs from gh-fetch (which Echelon never returns).
    work_history = dict(echelon.get("work_history", {"prs": [], "tickets": []}))
    prs_path = Path(cache_dir) / f"prs_{slug}.json"
    gh_prs = []
    if prs_path.exists():
        prs_data = _load_json(prs_path)
        gh_prs = prs_data.get("prs", []) or []

    def _normalize_gh_pr(pr):
        return {
            "url": pr.get("url", ""),
            "title": pr.get("title", ""),
            "repo": pr.get("repo", ""),
            "merged_at": (pr.get("mergedAt") or "")[:10],
            "state": pr.get("state", "merged"),
        }

    if not work_history.get("prs") and gh_prs:
        work_history["prs"] = [_normalize_gh_pr(pr) for pr in gh_prs]
    elif gh_prs:
        # Echelon's `state` field is always None (the endpoint doesn't expose
        # it). The gh-fetch is the authoritative source for state. Two passes:
        #   1. For PRs already in work_history, override state (and merged_at)
        #      from gh-fetch if URL matches.
        #   2. Append any gh-fetch open PRs whose URL is NOT in work_history.
        gh_by_url = {pr.get("url", ""): pr for pr in gh_prs if pr.get("url")}
        merged_prs = []
        existing_urls = set()
        for pr in work_history.get("prs", []) or []:
            url = pr.get("url", "")
            existing_urls.add(url)
            pr_out = dict(pr)
            if url in gh_by_url:
                pr_out["state"] = gh_by_url[url].get("state", pr.get("state") or "merged")
                # Echelon often returns merged_at=None; fill from gh-fetch.
                if not pr_out.get("merged_at"):
                    pr_out["merged_at"] = (gh_by_url[url].get("mergedAt") or "")[:10]
            else:
                # Echelon row not seen by gh — assume merged (historical default).
                pr_out["state"] = pr.get("state") or "merged"
            merged_prs.append(pr_out)
        # Append open PRs from gh that weren't already in work_history.
        for pr in gh_prs:
            if pr.get("state") == "open" and pr.get("url", "") not in existing_urls:
                merged_prs.append(_normalize_gh_pr(pr))
        work_history["prs"] = merged_prs
    # Enrich PRs with content classification from content_<slug>.json
    prs_enriched = []
    for pr in work_history.get("prs", []) or []:
        url = pr.get("url", "")
        pr_out = dict(pr)
        pr_out["content_class"] = content_classified_prs.get(url, "")
        prs_enriched.append(pr_out)
    work_history["prs"] = prs_enriched

    # Stale ticket count — computed locally because the Echelon endpoint has a
    # server-side SQL bug. Approximation: count non-terminal tickets in the
    # engineer's work history.
    stale_count = sum(
        1 for t in (work_history.get("tickets") or [])
        if t.get("status") and t["status"] not in TERMINAL_TICKET_STATUSES
    )
    if stale_count:
        current["stale_ticket_count"] = stale_count
        # Also update the trend entry so sparkline reflects it
        if "stale_ticket_count" in trend:
            trend["stale_ticket_count"] = trend["stale_ticket_count"][:-1] + [stale_count]
            trend_arrow_map["stale_ticket_count"] = trend_arrow(trend["stale_ticket_count"])

    # tickets_completed — compute locally from work_history. See the helper
    # docstring above for rationale. Override Echelon's value only when our
    # local count is non-zero; if locally we can't find any (e.g., no
    # done_date data), we keep Echelon's number as a safe fallback.
    local_completed = compute_tickets_completed_local(
        work_history_tickets=work_history.get("tickets") or [],
        since=echelon["current_period"]["since"],
        until=echelon["current_period"]["until"],
    )
    if local_completed > 0:
        current["tickets_completed"] = local_completed
        if "tickets_completed" in trend:
            trend["tickets_completed"] = trend["tickets_completed"][:-1] + [local_completed]
            trend_arrow_map["tickets_completed"] = trend_arrow(trend["tickets_completed"])

    # prs_open — count of open PRs in work_history (state == "open")
    open_count = compute_prs_open(work_history.get("prs") or [])
    current["prs_open"] = open_count
    if "prs_open" in trend:
        # Trend already populated from echelon cache (probably 0 for historical
        # quarters since open PRs aren't tracked there). Update current quarter
        # with the real count.
        trend["prs_open"] = trend["prs_open"][:-1] + [open_count]
        trend_arrow_map["prs_open"] = trend_arrow(trend["prs_open"])
    else:
        # No trend entry yet — initialize with zeros for prior quarters and
        # the real value for current.
        trend["prs_open"] = [0, 0, 0, open_count]
        trend_arrow_map["prs_open"] = trend_arrow(trend["prs_open"])

    return {
        "slug": slug,
        "name": roster_entry.get("name", slug),
        "squad": roster_entry.get("squad", ""),
        "tribe": roster_entry.get("tribe", ""),
        "role": role,
        "seniority": seniority,
        "chip": profile["chip"],
        "metric_set": profile["metric_set"],
        "current_metrics": current,
        "trend": trend,
        "trend_arrow": trend_arrow_map,
        "qaf": qaf,
        "content_class_counts": content_counts,
        "work_history": work_history,
        "allocation_notes": [],
    }


def squad_rollup(engineer_insights):
    """Compute a squad rollup from a list of engineer-insight dicts.

    Uses sums for counts, medians for cycle time, and averages for QAF rates.
    Empty list returns a zeroed rollup.
    """
    def _current(e, k, default=0):
        return e.get("current_metrics", {}).get(k, default)

    def _qaf(e, k, default=0.0):
        return e.get("qaf", {}).get(k, default)

    if not engineer_insights:
        return {
            "squad_prs_merged": 0,
            "squad_tickets_completed": 0,
            "squad_avg_cycle_time_hrs": 0,
            "squad_stale_ticket_count": 0,
            "squad_test_inclusion_pct": 0.0,
            "squad_ci_compliance_pct": 0.0,
            "squad_description_quality_avg": 0.0,
        }

    cycle_times = [_current(e, "avg_cycle_time_hrs") for e in engineer_insights
                   if _current(e, "avg_cycle_time_hrs") > 0]
    test_incls = [_qaf(e, "test_inclusion_pct") for e in engineer_insights
                  if _qaf(e, "test_inclusion_pct") > 0]
    ci_rates = [_qaf(e, "ci_compliance_pct") for e in engineer_insights
                if _qaf(e, "ci_compliance_pct") > 0]
    desc_qs = [_qaf(e, "description_quality_avg") for e in engineer_insights
               if _qaf(e, "description_quality_avg") > 0]

    return {
        "squad_prs_merged":              sum(_current(e, "prs_merged") for e in engineer_insights),
        "squad_tickets_completed":       sum(_current(e, "tickets_completed") for e in engineer_insights),
        "squad_stale_ticket_count":      sum(_current(e, "stale_ticket_count") for e in engineer_insights),
        "squad_avg_cycle_time_hrs":      round(statistics.median(cycle_times), 2) if cycle_times else 0,
        "squad_test_inclusion_pct":      round(sum(test_incls) / len(test_incls), 2) if test_incls else 0.0,
        "squad_ci_compliance_pct":       round(sum(ci_rates) / len(ci_rates), 2) if ci_rates else 0.0,
        "squad_description_quality_avg": round(sum(desc_qs) / len(desc_qs), 2) if desc_qs else 0.0,
    }


def load_allocation_notes(path):
    """Load data/allocation-notes.yaml → dict of slug → list of note strings."""
    p = Path(path)
    if not p.exists():
        return {}
    import yaml
    data = yaml.safe_load(p.read_text()) or {}
    return data.get("notes", {}) or {}


def main():
    p = argparse.ArgumentParser(description="Build squad-quality-report insights.json")
    p.add_argument("--roster", required=True, help="Path to output/roster.json")
    p.add_argument("--cache-dir", required=True, help="Path to .cache/")
    p.add_argument("--scope-label", required=True, help="e.g., 2026-q2-qa-tribe")
    p.add_argument("--since", required=True)
    p.add_argument("--until", required=True)
    p.add_argument("--allocation-notes", default=None)
    p.add_argument("--output", required=True, help="Path to output/<scope>/insights.json")
    args = p.parse_args()

    roster_data = _load_json(args.roster)
    # Roster file shape changed in 2026-04-28: now {period, engineers}.
    # Stay backward compatible with the old flat-array form.
    if isinstance(roster_data, dict) and "engineers" in roster_data:
        roster = roster_data["engineers"]
    else:
        roster = roster_data
    notes = load_allocation_notes(args.allocation_notes) if args.allocation_notes else {}

    engineers = []
    for entry in roster:
        e = build_engineer_insights(entry, args.cache_dir)
        e["allocation_notes"] = notes.get(e["slug"], []) or []
        engineers.append(e)

    # Squad rollups, grouped by squad in order of first appearance
    by_squad = {}
    for e in engineers:
        by_squad.setdefault(e["squad"], []).append(e)
    squads = []
    for squad_name, members in by_squad.items():
        squads.append({
            "name": squad_name,
            "engineer_count": len(members),
            "engineer_slugs": [m["slug"] for m in members],
            **squad_rollup(members),
        })

    out = {
        "meta": {
            "scope_label": args.scope_label,
            "since": args.since,
            "until": args.until,
            "generated": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"),
            "engineer_count": len(engineers),
            "squad_count": len(squads),
        },
        "squads": squads,
        "engineers": engineers,
    }

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(out, indent=2, ensure_ascii=False))
    print(f"Wrote insights for {len(engineers)} engineers, {len(squads)} squads → {out_path}")


if __name__ == "__main__":
    main()
