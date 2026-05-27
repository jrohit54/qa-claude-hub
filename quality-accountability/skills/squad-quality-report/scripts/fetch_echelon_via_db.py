"""Echelon Direct-DB Phase 1 pilot — pure helpers.

This module does NOT make MCP calls itself. The orchestrating Claude
session calls `mcp__echelon-prod__db_executeSql` (after gating with
safe_db.is_read_only) and feeds the raw response JSON into the helpers
defined here.

Helpers:
- estimate_tokens_from_bytes(n) — approximate token count
- assemble_cache(...)          — build per-engineer cache JSON
- diff_caches(old, new)        — structured field-level diff
"""

import fetch_echelon_metrics as fem  # reuse REQUIRED_METRIC_KEYS

def estimate_tokens_from_bytes(n: int) -> int:
    """Approximate token count from byte count using a 4-bytes-per-token
    rule. Integer floor (under-claiming is safer for token comparisons).

    Caveat: 4 bytes/token is the conventional rule of thumb calibrated
    against English prose. Echelon's payload shape (numeric IDs, UUIDs,
    ISO timestamps, JSON syntax) tokenizes more densely — a 2026-05-14
    measurement against tiktoken's `cl100k_base` over real samples
    (db_executeSql responses, db_getSchema, a representative MCP
    work_history overflow) returned 2.80-3.96 bytes/token, averaging
    ~3.0. That means this heuristic *over*-estimates bytes/token by ~33%,
    i.e. it UNDER-counts real tokens by the same factor. For relative
    comparisons across paths that use the same payload shape, the ratio
    is robust to within a couple of percent — but the absolute figures
    should be treated as a lower bound. When an exact figure is needed,
    use `tiktoken.get_encoding("cl100k_base").encode(text)` or
    Anthropic's `count_tokens` endpoint directly on the cached payload.
    """
    if n < 0:
        raise ValueError(f"byte count must be non-negative, got {n}")
    return n // 4


def assemble_cache(
    engineer: dict,
    period: dict,
    current_metrics: dict,
    prs: list,
    tickets: list,
    historical_labels: list,
) -> dict:
    """Build a per-engineer cache JSON in the shape the Phase 2 pipeline
    expects (per fetch_echelon_metrics.REQUIRED_METRIC_KEYS).

    `current_metrics` must contain all 16 required metric keys.
    `historical_labels` are zero-stubbed (each metric key = 0).
    `prs` and `tickets` are pass-through (already slim-shaped).
    """
    required = fem.REQUIRED_METRIC_KEYS
    missing = [k for k in required if k not in current_metrics]
    if missing:
        raise ValueError(
            f"current_metrics missing required keys: {missing}"
        )

    current_label = period["quarter_label"]
    zero_block = {k: 0 for k in required}

    metrics_by_quarter = {label: dict(zero_block) for label in historical_labels}
    metrics_by_quarter[current_label] = {k: current_metrics[k] for k in required}

    return {
        "engineer": engineer,
        "current_period": period,
        "metrics_by_quarter": metrics_by_quarter,
        "work_history": {"prs": prs, "tickets": tickets},
    }


_FLOAT_TOL = 1e-6


def _metric_differs(a, b):
    """True if a and b should be reported as differing.
    Both numeric? compare with float tolerance. Else use ==."""
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(float(a) - float(b)) > _FLOAT_TOL
    return a != b


def diff_caches(old: dict, new: dict) -> dict:
    """Return a structured field-level diff between two engineer caches.

    Output shape:
      {
        "metrics": {metric_key: {"old": v_old, "new": v_new}, ...},
        "prs": {
            "only_in_old":   [(repo, number), ...],
            "only_in_new":   [(repo, number), ...],
            "field_diffs":   {(repo, number): [field, ...], ...},
        },
        "tickets": {
            "only_in_old":   [ticket_key, ...],
            "only_in_new":   [ticket_key, ...],
            "field_diffs":   {ticket_key: [field, ...], ...},
        },
      }

    Both caches must reference the same current_period.quarter_label.
    Only the current period's metrics are diffed (historical quarters are
    zero-stubbed identically by `assemble_cache` and not interesting).
    """
    label = old["current_period"]["quarter_label"]
    old_metrics = old["metrics_by_quarter"][label]
    new_metrics = new["metrics_by_quarter"][label]

    metric_diffs = {}
    for k in set(old_metrics) | set(new_metrics):
        a, b = old_metrics.get(k), new_metrics.get(k)
        if _metric_differs(a, b):
            metric_diffs[k] = {"old": a, "new": b}

    # PRs: keyed by url (the canonical identifier in the slim shape —
    # the slim PR shape is {url, title, repo, merged_at} with no separate
    # number field; the URL contains the PR number).
    old_prs = {p["url"]: p for p in old["work_history"]["prs"]}
    new_prs = {p["url"]: p for p in new["work_history"]["prs"]}
    old_only_prs = sorted(set(old_prs) - set(new_prs))
    new_only_prs = sorted(set(new_prs) - set(old_prs))
    pr_field_diffs = {}
    for key in set(old_prs) & set(new_prs):
        diffs = [
            f for f in set(old_prs[key]) | set(new_prs[key])
            if _metric_differs(old_prs[key].get(f), new_prs[key].get(f))
        ]
        if diffs:
            pr_field_diffs[key] = sorted(diffs)

    # Tickets: keyed by ticket key
    old_tix = {t["key"]: t for t in old["work_history"]["tickets"]}
    new_tix = {t["key"]: t for t in new["work_history"]["tickets"]}
    old_only_tix = sorted(set(old_tix) - set(new_tix))
    new_only_tix = sorted(set(new_tix) - set(old_tix))
    ticket_field_diffs = {}
    for key in set(old_tix) & set(new_tix):
        diffs = [
            f for f in set(old_tix[key]) | set(new_tix[key])
            if _metric_differs(old_tix[key].get(f), new_tix[key].get(f))
        ]
        if diffs:
            ticket_field_diffs[key] = sorted(diffs)

    return {
        "metrics": metric_diffs,
        "prs": {
            "only_in_old": old_only_prs,
            "only_in_new": new_only_prs,
            "field_diffs": pr_field_diffs,
        },
        "tickets": {
            "only_in_old": old_only_tix,
            "only_in_new": new_only_tix,
            "field_diffs": ticket_field_diffs,
        },
    }
