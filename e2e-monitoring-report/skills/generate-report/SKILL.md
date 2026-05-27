---
name: generate-report
description: >
  Generate an E2E production monitoring HTML report from Grafana Prometheus metrics. Shows suite health, flaky tests, repeat offenders, and key takeaways for all monitoring suites. Trigger phrases — "e2e monitoring report", "generate monitoring report", "production monitoring report", "e2e report", "monitoring health report"
user-invocable: true
compatibility: "Requires the Grafana MCP server (gf-prod-us-central1-mcp) connected with access to the thanos-querier Prometheus datasource. Setup guide: https://yourcompany.atlassian.net/wiki/spaces/EO/pages/82729271320/Grafana+MCP+Server+-+Usage+Guidelines"
allowed-tools: ["mcp__gf-prod-us-central1-mcp__query_prometheus", "mcp__gf-prod-us-central1-mcp__list_prometheus_label_values", "Bash", "Read", "Write"]
metadata:
  version: "1.0.0"
  author: "Stefan Teixeira"
  lastUpdated: "2026-04-07"
  dependencies:
    - Grafana MCP (gf-prod-us-central1-mcp)
---

# E2E Production Monitoring Report Generator

Generates a self-contained HTML dashboard report showing the health of all E2E production monitoring suites.

**Type: Rigid.** Follow all pipeline stages in exact order. Do not skip stages or reorder queries.

## Input

Ask the user for:
1. **Time range** — how far back to query (e.g., `7d`, `14d`, `30d`). Default: `30d`.
2. **Output path** — where to save the HTML report. Default: `reports/e2e-monitoring-report-<today>.html` in the current working directory.

Store the time range as `$RANGE` (e.g., `30d`) for use in all PromQL queries below.

## Constants

- **Grafana datasource UID**: `bdr94pj4npuyoa` (thanos-querier)
- **Query type**: `instant` for all queries
- **End time**: `now`

## Stage 1: Discover All Suites

Run this PromQL query to discover all suites that had data in the given time range:

```promql
count by (suite) (count_over_time(custom_e2e_run_status[$RANGE]))
```

This returns all suite names and their run counts. Store the results as a list of `{suite, runs}`.

**Suite grouping rules** — assign each suite to a group based on its name:
| Pattern | Group |
|---------|-------|
| `NA` | MBNXT NA |
| `MBNXT_*` | MBNXT INTL |
| `INTL_LEGACY` | INTL Legacy |
| `IMOC` | IMOC |
| `3PIP*` | 3PIP |
| `DESKTOP` | Merchant Center |
| Everything else | Other |

## Stage 2: Query Suite Health Metrics

Run these 4 PromQL queries (all use `by (suite)` to get results for all suites in a single query):

### 2a. Success rate per suite
```promql
(sum by (suite) (avg_over_time(custom_e2e_tests_passed[$RANGE])) / sum by (suite) (avg_over_time(custom_e2e_tests_total[$RANGE]))) * 100
```

### 2b. Unique flaky test count per suite
```promql
count by (suite) (count by (test_name, suite) (count_over_time(custom_e2e_test_result{status="flaky"}[$RANGE])))
```

### 2c. Repeat offender count per suite (tests with 3+ flakes)
```promql
count by (suite) (sum by (test_name, suite) (count_over_time(custom_e2e_test_result{status="flaky"}[$RANGE])) >= 3)
```

### 2d. Average duration per suite (in seconds)
```promql
avg by (suite) (avg_over_time(custom_e2e_duration_seconds[$RANGE]))
```

### 2e. Current skipped tests per suite (always uses 7d lookback)
```promql
max by (suite) (last_over_time(custom_e2e_tests_skipped[7d]))
```

Run queries 2a–2e in parallel. Merge all results by suite name into a single data structure:
```json
{
  "suite": "<name>",
  "group": "<group from Stage 1>",
  "success": <number>,
  "runs": <number from Stage 1>,
  "skipped": <number or null>,
  "uniqueFlaky": <number>,
  "repeatOffenders": <number>,
  "avgDuration": <number in seconds>
}
```

If a suite has no data for a particular metric, use `null`.

## Stage 3: Query Repeat Offender Test Names

Run this single PromQL query to get ALL repeat offenders across ALL suites:

```promql
sort_desc(sum by (test_name, test_suite, suite) (count_over_time(custom_e2e_test_result{status="flaky"}[$RANGE])) >= 3)
```

This returns test names, platforms (`test_suite` label: `chromium`, `android-Chrome`, or `parallel-tests`), suite names, and flake counts.

Group the results into a map keyed by suite:
```json
{
  "<suite>": [
    ["<test_name>", "<test_suite>", <flake_count>],
    ...
  ]
}
```

Sort each suite's list by flake count descending.

**IMPORTANT**: If this query returns a large result set, the Grafana MCP may truncate it. In that case, split into multiple queries by suite pattern:
- `suite=~"NA|INTL_LEGACY|IMOC"`
- `suite=~"3PIP.*|DESKTOP|TEST"`
- `suite=~"MBNXT_.*"`

## Stage 4: Query Top 10 Flakiest Tests

```promql
topk(10, sum by (test_name, test_suite, suite) (count_over_time(custom_e2e_test_result{status="flaky"}[$RANGE])))
```

Store as:
```json
[
  {"rank": 1, "name": "<test_name>", "platform": "<test_suite>", "suite": "<suite>", "count": <number>},
  ...
]
```

## Stage 5: Query Top 10 Slowest Tests

```promql
topk(10, max by (test_name, test_suite, suite) (max_over_time(custom_e2e_test_duration_seconds[$RANGE])))
```

Store as:
```json
[
  {"rank": 1, "name": "<test_name>", "platform": "<test_suite>", "suite": "<suite>", "duration": <number>},
  ...
]
```

## Stage 6: Generate Key Takeaways

Analyze the collected data and generate 5–8 takeaways. For each takeaway, assign a severity (`high`, `medium`, `low`, `info`) based on these rules:

- **HIGH**: Suites with success rate < 50%, or individual tests with 100+ flakes
- **MEDIUM**: Suites between 50–75% success, or systemic patterns across multiple suites
- **LOW**: Positive findings (suites above 90%), or minor concerns
- **INFO**: Low-volume suites (<20 runs) or test/development suites

Takeaway generation rules:
1. Identify the worst-performing suites and their dominant failure patterns
2. Identify extreme outlier tests (top flakers by a significant margin)
3. Identify cross-suite patterns (same test failing across multiple MBNXT markets)
4. Note the healthiest suites
5. Flag low-volume or potentially inactive suites

## Stage 7: Generate HTML Report

Read the HTML template from `${SKILL_BASE_DIR}/templates/report.html`.

The template contains placeholder markers that must be replaced:
- `/*__SUITE_HEALTH__*/` — replace with the `suiteHealth` JSON array from Stage 2
- `/*__REPEAT_OFFENDERS__*/` — replace with the `repeatOffenders` JSON object from Stage 3
- `/*__TOP_FLAKY__*/` — replace with the `topFlaky` JSON array from Stage 4
- `/*__TOP_SLOW__*/` — replace with the `topSlow` JSON array from Stage 5
- `/*__TAKEAWAYS__*/` — replace with the `takeaways` JSON array from Stage 6
- `__DATE_RANGE_LABEL__` — replace with human-readable date range (e.g., "March 8 – April 7, 2026 (30 days)")
- `__GENERATED_DATE__` — replace with today's date (e.g., "April 7, 2026")
- `__RANGE_DAYS__` — replace with the numeric range (e.g., "30")

Write the final HTML to the output path.

## Stage 8: Open the Report

```bash
# macOS
open "<output_path>"

# Linux
xdg-open "<output_path>" 2>/dev/null || echo "Report saved to: <output_path>"
```

Tell the user the report is ready and provide the file path.

## Determinism Notes

This skill produces deterministic results because:
1. All suite names are **discovered dynamically** from Prometheus (Stage 1), not hardcoded
2. All metrics use the **same time range** and **instant queries** at the `now` endpoint
3. Suite grouping follows a **fixed pattern-matching table**
4. Repeat offender threshold is **fixed at 3+ flakes**
5. The HTML template is **static** — only the data JSON blocks change
6. Takeaways follow **explicit severity rules** based on numeric thresholds

Anyone running this skill with the same time range on the same day will get the same results.
