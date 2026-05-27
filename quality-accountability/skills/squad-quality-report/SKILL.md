---
name: squad-quality-report
description: Present a non-evaluative, role-aware insights dashboard for any tribe or squad. Trigger phrases — "squad quality report", "run the squad report", "generate the engineer insights report", "compare squad reports between periods", "period-over-period squad comparison", "show how the squads improved from <period A> to <period B>".
---

# Squad Quality Report — Runbook

A role-aware engineer-insights dashboard. Each engineer's profile (role + seniority) drives which metrics appear on their card; the report shows raw per-engineer values plus a 4-quarter self-trend.

**Audience:** Engineering Managers and Tribe Leads. You can run this end-to-end without code changes — the only customization is `data/roster.yaml` (scope) and a one-time curation of `role` + `seniority` in `data/org_structure.json` for the engineers you scope in.

**Invocation:** `/squad-quality-report`

## Hard constraints

- Lives alongside `qa-project-report` in the QAF; copies its regex + LLM scorer but never modifies it.
- Echelon MCP is the primary data source. GitHub direct fetch only for raw PR body + file paths needed by QAF signals, and for open-PR state.

## Pre-run checklist

Run each command and confirm the output:

| Check | Command | Expected |
|---|---|---|
| `gh` CLI authenticated to github.com | `gh auth status` | "Logged in to github.com" |
| GHE access (on VPN) | `gh api graphql --hostname github.yourcompany.com -f query='{ viewer { login } }'` | `{"data":{"viewer":{"login":"<your-login>"}}}` |
| Python deps | `pip3 install -r scripts/requirements.txt` | "already satisfied" or fresh install OK |
| Roster filled in | `cat data/roster.yaml` | Quarter label, dates, `auto_today` flag, scope (tribes/squads/engineers), Jira project keys |
| Org structure linked | `ls -l data/org_structure.json` | Shows symlink target |
| Roles + seniority + GitHub usernames curated for all scoped engineers | `python3 scripts/resolve_roster.py --roster data/roster.yaml --org data/org_structure.json` | Each row has non-empty `role`, (where applicable) `seniority`, and at least one of `ghe_login` / `cloud_login` |

If the GHE check fails, you're either off-VPN or `gh` isn't authenticated against GHE — see Troubleshooting → "GHE access fails".

## Pipeline overview

```
roster.yaml
   ↓
resolve_roster.py        → output/roster.json
                            (period block = label/since/until,
                             with auto_today applied if today > end)
   ↓
PHASE 1 — interactive Claude session
   for each engineer:
       Echelon MCP fetches → .cache/echelon_<slug>.json
       (16 metrics × 4 quarters + work history)
   validate
   ↓
PHASE 2 — offline ./run_pipeline.sh
   GitHub direct fetch (merged + open PRs; QAF signal inputs)
   classify, score, compute QAF signals
   build_insights        → output/<scope>/insights.json
                           (splices open PRs into work_history,
                            computes prs_open from state field)
   render                → output/<scope>/report-<tribe>.html (one per tribe) + 3 single-file CSVs
   audit_zeros           → output/<scope>/audit-zeros.md
                           (hard validations gate the pipeline;
                            suspicious zeros are warnings)
```

## Phase 1 — fetch Echelon data (Claude session only)

Phase 1 builds one `.cache/<period>/echelon_<slug>.json` per scoped
engineer. The cache shape is canonical (validated by
`fetch_echelon_metrics.py`); only the *how to populate it* changed in
the migration from granular MCP to DB-first hybrid.

The migration: **12 metrics + `work_history.tickets` + `work_history.prs`
come from batched SQL via `mcp__echelon-prod__db_executeSql`. 4 metrics
remain on existing MCP endpoints (hybrid).**

This drops Phase 1 token consumption by ~82% at production scope (34
engineers × 2 periods).

### Setup

Resolve the roster once. This produces `output/roster.json` with
`jira_user_id` and `github_user_id` per engineer — both needed for the
SQL queries.

```bash
python3 scripts/resolve_roster.py \
    --roster data/roster.yaml \
    --org data/org_structure.json \
    --output output/roster.json
```

If `.cache/db_schema.json` doesn't exist yet (first run on this
machine), the orchestrator must fetch it once. See "DB introspection
(one-time)" below.

### DB introspection (one-time, idempotent)

The orchestrator fetches Echelon's SQL guidance and the schema once
per machine. Skip if `.cache/db_schema.json` already exists.

1. Call `mcp__echelon-prod__db_systemPrompt()`. Save the response text
   into the top of `docs/db_metric_definitions.md` (or refresh it
   there) — the SQL authoring rules and anti-patterns it contains are
   the canonical reference.
2. Call `mcp__echelon-prod__db_status()`. Confirm the response
   indicates a read-only role. If it doesn't, halt the procedure
   and escalate to the user.
3. Call `mcp__echelon-prod__db_getSchema(domains=['github','jira',
   'teams','mappings'])`. Save the response to
   `.cache/db_schema.json`.

To refresh after an Echelon schema change: `rm .cache/db_schema.json`
and re-run the three calls above.

### Fetch metrics — DB-first hybrid

For each metric and each work-history shape, the orchestrator:

1. Selects the SQL template from
   `docs/db_metric_definitions.md` → "Batched production queries".
2. Substitutes the cohort's id list (`:jira_ids` or `:gh_ids` —
   built from `output/roster.json`) and the period dates (`:since`,
   `:until` — from `output/roster.json`'s period block).
3. Validates the substituted SQL via `safe_db.is_read_only(sql)`
   before sending. If the validator returns `(False, reason)`, **fix
   the SQL** — do not bypass the gate.
4. Calls `mcp__echelon-prod__db_executeSql(sql=..., explanation=...)`.
5. Parses `data.rows` from the response and stores the per-engineer
   values keyed by `jira_user_id` or `github_user_id`.

**Default batching:** issue one query for the entire cohort. Works
comfortably up to ~150 engineers.

**Fallback (only if a batched query truncates at Echelon's auto-
`LIMIT 10000` or fails for size reasons):** issue one query per
tribe. Use `tribe_slugs.tribes_in_insights({"engineers": roster})` to
enumerate tribes, then run the same SQL with the per-tribe `IN`-list.
The largest tribe in our current org is ~30 engineers — guaranteed
safe at this granularity.

### MCP fallback — the 4 unreproducible metrics

These four metrics could not be reproduced in SQL during the pilot
(formulas depend on pre-computed Echelon data or time-series
snapshots). They stay on the existing granular MCP endpoints, one
call per engineer:

| Metric | MCP endpoint |
|---|---|
| `concurrent_task_index` | `mcp__echelon-prod__users_metrics_getConcurrentTaskIndex` |
| `lead_time_hrs` | `mcp__echelon-prod__users_productivity_getTicketPRLeadTimeData` (return value averaged) |
| `code_churn_pct` | `mcp__echelon-prod__users_codeMetrics_calculatePRCodeChurnMultiple` |
| `avg_review_turnaround_hrs` | `mcp__echelon-prod__users_metrics_getAvgReviewTurnaround` |

For each engineer in the roster, call each of the four endpoints with
the engineer's identity + the period range, and record the returned
value into the engineer's cache.

### Period-bounded caveat

The migrated Phase 1 produces **strictly period-bounded**
`work_history.prs` (and the derived `avg_cycle_time_hrs`,
`median_cycle_time_hrs`, `avg_comments_per_pr`). The previous MCP
`users_workHistory_*` endpoints used a sliding-window fetch which
could include PRs merged shortly after the period end. Per the pilot
spec decision, period-bounded SQL is more correct — but re-running an
already-reported period will produce values slightly different from
the prior MCP-path report for the metrics above on engineers whose
PRs straddled the period boundary. This is expected, documented, and
not a regression.

### Cache shape

The per-engineer JSON shape is unchanged — `fetch_echelon_via_db.assemble_cache(...)`
produces it directly. See `scripts/fetch_echelon_metrics.py`
for the validator (`REQUIRED_METRIC_KEYS`, `REQUIRED_TOP_LEVEL`, etc.).

### Validate

After populating all engineer caches:

```bash
for slug in $(python3 -c "import json; print(' '.join(e['slug'] for e in json.load(open('output/roster.json'))['engineers']))"); do
  python3 scripts/fetch_echelon_metrics.py \
      validate .cache/<period-label>/echelon_${slug}.json
done
```

Each call should print `OK`. If any prints `FAIL`, halt — the next
phase will not produce correct insights.

## Phase 2 — offline pipeline

Once Phase 1 is complete, from the squad-quality-report directory:

```bash
./run_pipeline.sh
```

This fans out:
- `fetch_github_prs.py` per engineer — runs **two** GraphQL queries: one for merged PRs in the period, one for currently open PRs authored by the engineer. Tags each PR with `state: "merged" | "open"` and writes the merged result to `.cache/prs_<slug>.json`. Skipped for engineers with no GitHub login (writes an empty PR file).
- `classify_content.py` (substantive / moderate / rollout / tooling / trivial)
- `score_descriptions_llm.py` (1–5 description score)
- `compute_qaf_signals.py` (test inclusion %, CI compliance %, description quality avg)
- `build_insights.py` — per-engineer insights + squad rollups + trend arrows. Computes `tickets_completed` locally from work history (because Echelon's endpoint undercounts), and `prs_open` from the spliced work_history (Echelon's PR endpoint is merged-only — gh-fetch open PRs are URL-merged in here).
- `generate_report_html.py` — writes one `report-<tribe-slug>.html` per tribe present in `insights.json` (e.g. `report-b2c.html`, `report-b2b.html`, `report-cos.html`) + 3 single-file CSVs (`engineers.csv`, `squads.csv`, `work_history.csv` — each carries a `tribe` column for ad-hoc filtering).
- `audit_zeros.py` — classifies every metric on every engineer's card (real_activity / real_zero / suspicious_zero / na_by_profile), runs hard validations, writes `output/<scope>/audit-zeros.md`. Exits non-zero on hard-validation failure (the pipeline halts via `set -e`); suspicious zeros are warnings only.

Idempotent — every cache stage skips work that's already done. To force a refresh: delete the relevant cache file (e.g. `rm .cache/qaf_<slug>.json`).

## Optional — period-over-period comparison

The skill includes an optional tool, `compare_periods.py`, for taking
two existing `insights.json` files (already produced by the standard
pipeline for two different periods) and producing one comparison HTML
per tribe.

**This is NOT part of `run_pipeline.sh`.** It's a deliberate,
post-pipeline step the user invokes manually when they want a diff
view ("how did the situation improve since January?").

### Prerequisites

Both periods must already have an `insights.json` under
`output/<period-label>/`. The comparison tool does NOT re-run Phase 1
or Phase 2; it operates only on existing data.

### Invocation

```bash
python3 scripts/compare_periods.py \
    --baseline output/2026-january/insights.json \
    --current  output/2026-april/insights.json \
    --output-dir output/2026-jan-vs-apr
```

### Output

Three per-tribe HTMLs under `--output-dir`:

- `compare-b2c.html` — squads in B2C Experience Tribe
- `compare-b2b.html` — squads in B2B Experience Tribe
- `compare-cos.html` — squads in Core Operation Services Tribe

Each report shows per-squad metric deltas with traffic-light coloring,
flat-zone thresholds, and a summary count of improved / regressed /
flat metrics across all squads in the tribe.

### Idempotency

Safe to re-run. Each invocation overwrites the per-tribe HTMLs.

## Outputs

In `output/<scope>/`:

| File | What it is |
|---|---|
| `report-<tribe-slug>.html` | One self-contained dashboard per tribe (e.g. `report-b2c.html`, `report-b2b.html`, `report-cos.html`). Slugs come from `tribe_slugs.slug_for_tribe()`. Each report shows only the engineers and squads belonging to that tribe — open the file matching the tribe you want to share. |
| `insights.json` | Structured data (per-engineer + per-squad) — single file across all tribes; the data backbone consumed by the renderer, the optional comparison tool, and any downstream consumer. |
| `engineers.csv` | Flat per-engineer metrics, one row per engineer, single file across all tribes — has a `tribe` column for ad-hoc filtering. |
| `squads.csv` | Per-squad rollups — single file across all tribes. |
| `work_history.csv` | One row per PR or ticket — single file across all tribes. |
| `audit-zeros.md` | Per-engineer-per-metric classification of every value: `real_activity`, `real_zero`, `suspicious_zero`, `na_by_profile`. Used to spot data-flow bugs vs. legitimate zeros. Single file across all tribes (cross-tribe data-quality view). |

Open the tribe report you want to share:
```bash
open output/<scope>/report-b2c.html
# or report-b2b.html, report-cos.html
```

## Troubleshooting

### "All GitHub-side metrics are 0 for an engineer who clearly ships PRs"

Almost always a `github_user_id == 0` in their cache. Echelon stores some employees' GitHub `email` field as `null`, so the email lookup misses them. `resolve_roster.py` carries the Jira-based fallback (it looks up `users_identity_getGithubUsersByJiraUser` for any engineer whose email-based lookup returns 0). If you see a fresh `github_user_id == 0` after running `resolve_roster.py`, the fallback was also empty for that engineer — patch their `github_user_id` directly in `data/org_structure.json`. The 5 known cases in QA Tribe at the time of writing — Deniz Günenç, Igor Ferro Parreira, Luan Silva, Tamara Ferreira, Pavithra Hegde — were already resolved this way.

### "Engineer's PR fetch returned 0 PRs; QAF signals are all None"

The engineer probably has no GitHub username in `org_structure.json` (`github_usernames.ghe` and `github_usernames.github` both empty). `run_pipeline.sh` writes an empty `prs_<slug>.json` for those people, which means QAF signals can't be computed. Find their GHE handle (often hiding in an `alt_usernames` array on that member entry — historical leftover) and move it into `github_usernames.ghe`. Then:

1. Re-run `resolve_roster.py` — note the new slug (will switch from `name-fallback` to `c-<handle>`).
2. Rename `.cache/echelon_<old-slug>.json` → `.cache/echelon_<new-slug>.json` and update the internal `engineer.slug` field, OR re-run Phase 1 for that engineer.
3. Delete any stale `prs_*`, `content_*`, `qaf_*`, `llm_scores_*` cache files for both old and new slugs.
4. Re-run `./run_pipeline.sh`.

### "Tickets completed shows 0 even for active engineers"

Echelon's `users_productivity_countCompletedTicketsByAssignee` undercounts for some users (Paulo Goncalves and Ramses Almeida, among others). The report compensates by computing `tickets_completed` locally from `work_history.tickets` (terminal status with `done_date` in period) inside `build_insights.py`. If the local count comes out 0 too, check that work history was actually fetched in Phase 1 — the cache's `work_history.tickets` array shouldn't be empty.

### "Stale ticket count looks low"

Echelon's native `users_metrics_getStaleTicketCount` has a server-side SQL bug (verified). The report falls back to a local approximation: count of non-terminal tickets in `work_history.tickets`. This is a floor (not a strict "stale for 7+ days" measure). The "About this report" panel in the rendered HTML documents this.

### "Sparkline shows no arrow for some metric"

By design. When all prior quarters are zero (i.e., we don't have real historical data), the trend arrow is suppressed rather than showing artificial growth from zero. This means the historical backfill for those quarters wasn't done. To fix: run the historical-quarter Phase 1 fetch for the missing labels (or accept the suppression — it's the honest behavior).

### "Blocker resolution = 0 for everyone"

Likely accurate — these engineers had no `Blocked → Resolved` status transitions in the period. The Echelon endpoint is healthy; it's just that QA engineers don't typically have tickets moving through Blocked. Spot-check by manually inspecting a known engineer's Jira board.

### "GHE access fails"

You're either off-VPN or `gh` isn't authenticated against `github.yourcompany.com`. Steps:

1. Confirm VPN is connected.
2. Run `gh auth status` — both `github.com` and `github.yourcompany.com` should show "Logged in".
3. If GHE is missing or the token expired: `gh auth login --hostname github.yourcompany.com` (web browser flow). Token scopes needed: `repo`, `read:org`.
4. Re-test: `gh api graphql --hostname github.yourcompany.com -f query='{ viewer { login } }'`

### "Pipeline fails — engineer's Echelon cache missing"

`run_pipeline.sh` validates every roster engineer has a `.cache/echelon_<slug>.json`. If one is missing, the script names it and exits. Re-run Phase 1 for that single engineer (you don't have to re-fetch the others).

### "Pipeline fails on hard validation"

`audit_zeros.py` defines a small set of hard validations (e.g. specific engineers must have `prs_open >= 1`, certain QEs must have non-zero cycle time). If any fail, the pipeline halts. Read `output/<scope>/audit-zeros.md` — the failing rule and current value are listed under `## Hard validations`. Common causes:

- Phase 1 was run with `roster.yaml`'s `since/until` set to a window that doesn't capture the expected activity. Adjust dates and re-run Phase 1 for that engineer.
- An engineer's GitHub username was missing/wrong in `org_structure.json` (see "Engineer's PR fetch returned 0 PRs" above).
- Hard-validation rules pinned to old slugs after a slug rename — update the slug list at the top of `audit_zeros.py`.

### "Suspicious zeros in audit-zeros.md — should I worry?"

The audit flags a value as suspicious when a zero disagrees with cross-references (e.g. `prs_merged > 0` but `avg_cycle_time_hrs == 0`). These are warnings, not pipeline failures. The most common explanations:

1. **1-PR low statistical power** — engineer merged a single PR with same created_at/merged_at, or no comments, etc. The zero is real but noisy.
2. **Echelon vs gh-fetch mismatch** — Echelon's q2 metrics for an engineer were `None`, build_insights filled `prs_merged` from the gh-fetch, but the PR isn't in Echelon's work_history (so cycle/lead time can't be computed from work_history). Fix: re-run Phase 1 for that engineer once GitHub-user-ID resolution succeeds.
3. **Genuine data bug** — investigate the underlying Echelon endpoint by hand.

If a suspicious zero is a real bug worth gating future runs on, promote it to a hard validation in `audit_zeros.py`'s `HARD_VALIDATIONS` list.

## Adapting to other tribes

The tool is tribe-agnostic. To run for, e.g., the Marketing Tribe:

1. Edit `data/roster.yaml`'s `scope.tribes` to include the new tribe.
2. In `data/org_structure.json`, ensure every member of that tribe has:
   - `role` set to one of: `engineering-manager`, `automation-qe`, `manual-qa`, `engineer` (or extend `profiles.py` to add new role values), or any role you want shown.
   - `seniority` set to `staff | senior | mid | junior | null` (only for non-EM roles).
   - Valid `email` and `jira_user_id`.
3. Run the full Phase 1 + Phase 2 pipeline. The report renders the new engineers using their profile.

For role values not in `profiles.py`, you'll see a fallback chip (`Title-Cased Role`) and an empty metric set. To add proper rendering, extend `profiles.PROFILES`, `profiles.METRIC_SETS`, and `profiles.SECTIONS` for the new role.

## Where this fits in the toolkit

- `qa-project-report` (unchanged): per-project PR quality metrics. This skill copies its regex + LLM scorer but does not reference it at runtime.
- `qa-test-strategy-audit` (unchanged): repo-level test inventory.
- `squad-quality-report` (this skill): per-engineer + squad insights across any tribe or squad.
