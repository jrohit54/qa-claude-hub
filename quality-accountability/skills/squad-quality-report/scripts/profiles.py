"""
Profile system for squad-quality-report.

Maps (role, seniority) → chip label and metric-set identifier.
Holds the METRIC_SETS catalogue: the list of metric keys that each profile's
engineer card should render. The HTML template reads METRIC_SETS[p["metric_set"]]
to know what to show — no role conditionals in the template.
"""

# ─── (role, seniority) → profile chip + metric-set id ────────
PROFILES = {
    ("engineering-manager", None): {"chip": "Engineering Manager",    "metric_set": "em"},
    ("automation-qe",       "staff"):  {"chip": "Staff Automation QE",    "metric_set": "automation_qe"},
    ("automation-qe",       "senior"): {"chip": "Senior Automation QE",   "metric_set": "automation_qe"},
    ("automation-qe",       "mid"):    {"chip": "Automation QE",          "metric_set": "automation_qe"},
    ("automation-qe",       "junior"): {"chip": "Junior Automation QE",   "metric_set": "automation_qe"},
    ("manual-qa",           None):     {"chip": "Manual QA",              "metric_set": "manual_qa"},
    ("engineer",            "principal"): {"chip": "Principal Engineer",  "metric_set": "automation_qe"},
    ("engineer",            "staff"):     {"chip": "Staff Engineer",      "metric_set": "automation_qe"},
    ("engineer",            "senior"):    {"chip": "Senior Engineer",     "metric_set": "automation_qe"},
    ("engineer",            "mid"):       {"chip": "Engineer",            "metric_set": "automation_qe"},
    ("engineer",            "junior"):    {"chip": "Junior Engineer",     "metric_set": "automation_qe"},
    ("engineer",            None):        {"chip": "Engineer",            "metric_set": "automation_qe"},
}


def resolve(role, seniority):
    """Return the chip and metric-set id for (role, seniority).

    Seniority is meaningful for `automation-qe` and `engineer`. For
    `engineering-manager` and `manual-qa`, seniority is ignored
    (normalized to None before the lookup).

    For `engineer`, an unrecognized seniority falls through to the
    `(engineer, None)` entry (chip "Engineer") rather than the
    title-cased fallback — engineers without a curated seniority still
    get a real metric set.

    Unknown roles get a Title-Cased fallback chip and metric_set="unknown".
    """
    seniority_aware_roles = ("automation-qe", "engineer")
    normalized_seniority = seniority if role in seniority_aware_roles else None
    key = (role, normalized_seniority)
    if key in PROFILES:
        return dict(PROFILES[key])
    # Engineer with an unrecognized seniority — fall back to (engineer, None)
    if role == "engineer":
        return dict(PROFILES[("engineer", None)])
    # Fallback for roles we don't model (e.g., a new tribe adds "product-manager")
    return {
        "chip": (role or "").replace("-", " ").title(),
        "metric_set": "unknown",
    }


# ─── Metric-set catalogue ────────────────────────────────────
# Each list is ordered — renderers use this order for sections on the card.
# Keys match the metric keys used in .cache/echelon_<slug>.json and qaf_<slug>.json.

_EM_METRIC_SET = [
    # Squad rollups (aggregated across the EM's squad)
    "squad_prs_merged",
    "squad_tickets_completed",
    "squad_avg_cycle_time_hrs",
    "squad_test_inclusion_pct",
    "squad_ci_compliance_pct",
    "squad_description_quality_avg",
    "squad_stale_ticket_count",
    # Personal activity
    "prs_merged",
    "prs_open",
    "tickets_completed",
    "reviews_given",
    "avg_review_turnaround_hrs",
    "jira_comments",
    # Personal QAF signals (shown only when prs_merged > 0 for the current period)
    "test_inclusion_pct",
    "ci_compliance_pct",
    "description_quality_avg",
    "content_class_counts",
]

_AUTOMATION_QE_METRIC_SET = [
    # Activity
    "prs_merged",
    "prs_open",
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
    # QAF signals
    "test_inclusion_pct",
    "ci_compliance_pct",
    "description_quality_avg",
    "content_class_counts",
    # Delivery flow
    "stale_ticket_count",
    "blocker_resolution_hrs",
]

_MANUAL_QA_METRIC_SET = [
    # Activity
    "tickets_completed",
    "jira_comments",
    "review_comments",
    "reviews_given",
    # Delivery flow
    "stale_ticket_count",
    "concurrent_task_index",
]

METRIC_SETS = {
    "em":            _EM_METRIC_SET,
    "automation_qe": _AUTOMATION_QE_METRIC_SET,
    "manual_qa":     _MANUAL_QA_METRIC_SET,
    "unknown":       [],
}


# ─── Section grouping for the engineer card ──────────────────
# Drives the section headings in the sectioned-report card layout.
# (role, metric_set) → [(section_title, [metric_keys])]

_EM_SECTIONS = [
    ("Squad rollup", [
        "squad_prs_merged",
        "squad_tickets_completed",
        "squad_avg_cycle_time_hrs",
        "squad_test_inclusion_pct",
        "squad_ci_compliance_pct",
        "squad_description_quality_avg",
        "squad_stale_ticket_count",
    ]),
    ("Personal activity", [
        "prs_merged",
        "prs_open",
        "tickets_completed",
        "reviews_given",
        "avg_review_turnaround_hrs",
        "jira_comments",
    ]),
    # Section below is rendered only when the engineer merged >=1 PR in the current period.
    ("QAF quality signals", [
        "test_inclusion_pct",
        "ci_compliance_pct",
        "description_quality_avg",
    ]),
    ("Content breakdown", ["content_class_counts"]),
]

_AUTOMATION_QE_SECTIONS = [
    ("Activity", [
        "prs_merged",
        "prs_open",
        "tickets_completed",
        "reviews_given",
        "review_comments",
        "jira_comments",
    ]),
    ("Efficiency", [
        "avg_cycle_time_hrs",
        "median_cycle_time_hrs",
        "lead_time_hrs",
        "concurrent_task_index",
        "avg_review_turnaround_hrs",
    ]),
    ("Effectiveness", [
        "code_churn_pct",
        "avg_comments_per_pr",
        "revert_rate",
        "first_pass_approval_rate",
    ]),
    ("QAF quality signals", [
        "test_inclusion_pct",
        "ci_compliance_pct",
        "description_quality_avg",
    ]),
    ("Content breakdown", ["content_class_counts"]),
    ("Delivery flow", [
        "stale_ticket_count",
        "blocker_resolution_hrs",
    ]),
]

_MANUAL_QA_SECTIONS = [
    ("Activity", [
        "tickets_completed",
        "jira_comments",
        "review_comments",
        "reviews_given",
    ]),
    ("Delivery flow", [
        "stale_ticket_count",
        "concurrent_task_index",
    ]),
]

SECTIONS = {
    "em":            _EM_SECTIONS,
    "automation_qe": _AUTOMATION_QE_SECTIONS,
    "manual_qa":     _MANUAL_QA_SECTIONS,
    "unknown":       [],
}


# ─── Metric display names ────────────────────────────────────
# The template uses this map for the human-friendly label next to each metric value.

METRIC_LABELS = {
    # Activity
    "prs_merged":                   "PRs merged",
    "prs_open":                     "Open PRs",
    "tickets_completed":            "Tickets completed",
    "reviews_given":                "Reviews given",
    "review_comments":              "Review comments",
    "jira_comments":                "Jira comments",
    # Efficiency
    "avg_cycle_time_hrs":           "Avg cycle time (h)",
    "median_cycle_time_hrs":        "Median cycle time (h)",
    "lead_time_hrs":                "Lead time (h)",
    "concurrent_task_index":        "Concurrent WIP index",
    "avg_review_turnaround_hrs":    "Avg review turnaround (h)",
    # Effectiveness
    "code_churn_pct":               "Code churn %",
    "avg_comments_per_pr":          "Avg comments per PR",
    "revert_rate":                  "Revert rate",
    "first_pass_approval_rate":     "First-pass approval rate",
    # QAF
    "test_inclusion_pct":           "Test inclusion %",
    "ci_compliance_pct":            "CI compliance %",
    "description_quality_avg":      "Description quality avg (1–5)",
    "content_class_counts":         "Content classification",
    # Delivery flow
    "stale_ticket_count":           "Stale ticket count",
    "blocker_resolution_hrs":       "Blocker resolution (h)",
    # Squad rollups
    "squad_prs_merged":             "Squad PRs merged",
    "squad_tickets_completed":      "Squad tickets completed",
    "squad_avg_cycle_time_hrs":     "Squad avg cycle time (h)",
    "squad_test_inclusion_pct":     "Squad test inclusion %",
    "squad_ci_compliance_pct":     "Squad CI compliance %",
    "squad_description_quality_avg": "Squad description quality avg",
    "squad_stale_ticket_count":     "Squad stale ticket count",
}
