# Squad Quality Report

A role-aware engineer-insights dashboard for any tribe or squad. Each engineer's profile (role + seniority) drives which metrics appear on their card — a Manual QA isn't shown PR throughput, and an Engineering Manager card surfaces squad rollups alongside their personal activity. The report shows raw per-engineer values plus a 4-quarter self-trend so people can see their own trajectory.

**Primary audiences:**
- Engineering Managers — preparing 1:1s and quarterly reviews
- Tribe Leads / QA Director — pattern-spotting at squad and tribe level
- The engineers themselves — visibility into their own trend over time

**Profiles and what they show:**

| Profile | Card sections |
|---|---|
| Engineering Manager | Squad rollup · Personal activity · QAF quality signals¹ · Content breakdown¹ |
| Engineer/Automation QE (Staff / Senior / Mid / Junior) | Activity · Efficiency · Effectiveness · QAF quality signals · Content breakdown · Delivery flow |
| Manual QA | Activity · Delivery flow |

¹ Hidden for EMs with zero merged PRs in the period.

## Hard constraints

- Lives alongside the other Quality Accountability Framework skills (`qa-project-report`, `qa-test-strategy-audit`) but does not modify them. It copies the QAF regex + LLM scorer; no shared runtime dependency.
- Echelon MCP is the **primary** data source. Direct GitHub fetch is used only for raw PR body + file paths (needed by QAF signals) and for open-PR state (Echelon's PR endpoint returns merged PRs only).

## How it works

Two-phase pipeline:

```
roster.yaml + org_structure.json
        │
        ▼
resolve_roster.py ────────────────►  output/roster.json
                                     (period block + engineer list)
        │
        ▼
PHASE 1 — interactive Claude session  (Echelon MCP only available here)
        │  per engineer × 4 quarters: 16 metrics + work history
        ▼
.cache/echelon_<slug>.json  (one per engineer)
        │
        ▼
PHASE 2 — offline ./run_pipeline.sh
        │  • fetch_github_prs.py     (merged + open PRs from GHE/cloud)
        │  • classify_content.py     (substantive / moderate / rollout / tooling / trivial)
        │  • score_descriptions_llm.py
        │  • compute_qaf_signals.py
        │  • build_insights.py       (engineer cards + squad rollups + trends)
        │  • generate_report_html.py (HTML + 3 CSVs)
        │  • audit_zeros.py          (hard validations + suspicious-zero report)
        ▼
output/<scope>/
   ├── report.html        ← share this with EMs
   ├── insights.json      ← structured data (programmatic consumers)
   ├── engineers.csv      ← one row per engineer
   ├── squads.csv         ← one row per squad
   ├── work_history.csv   ← one row per PR or ticket
   └── audit-zeros.md     ← per-engineer-per-metric data-quality classification
```

The pipeline is idempotent: every per-engineer cache file is keyed by slug and reused on re-runs. To force a refresh of one stage for one engineer, delete the corresponding `.cache/<stage>_<slug>.json` and re-run.

## Quick start

### 1. Install dependencies

```bash
pip3 install -r scripts/requirements.txt
```

### 2. Configure the roster

Copy `templates/roster.yaml.example` to `data/roster.yaml` and edit:

```yaml
quarter:
  label: "2026-last-2-months"   # used as the output directory name
  start: "2026-02-22"            # inclusive
  end:   "2026-04-28"            # exclusive (overridden by auto_today, see below)
  auto_today: true               # if today > end, use today's date as the until

scope:
  tribes: ["QA Tribe"]           # OR squads: [...]  OR engineers: [<slug>, ...]

jira:
  project_keys: ["QAT", "ENC", "MBNXT", "PS", "GAPI"]
```

`auto_today: true` is the recommended setting for an EM running this on Friday afternoon — they don't have to keep editing `end` to match the day they're sharing. The effective `until` is recorded in `output/roster.json` and propagates through the pipeline.

### 3. Confirm the org structure is in place

`data/org_structure.json` is a symlink to the QAF-shared file at `quality-accountability/data/org_structure.json` (the same file `qa-project-report` reads). If you cloned QA/claude-hub fresh, the symlink already resolves — verify with:

```bash
readlink -f data/org_structure.json
ls -l "$(readlink -f data/org_structure.json)"
```

Each member you scope in must have non-empty `role`, `seniority` (where applicable), `email`, `jira_user_id`, and at least one of `github_usernames.ghe` / `github_usernames.github`.

### 4. Authenticate

```bash
# Make sure you're on VPN, then:
gh auth status                                                       # both hosts should be logged in
gh api graphql --hostname github.yourcompany.com \
  -f query='{ viewer { login } }'                                    # smoke-test GHE access
```

If GHE auth is missing: `gh auth login --hostname github.yourcompany.com` (web browser flow). VPN access is required for any GHE call.

### 5. Run the pipeline

**Phase 1 (one-time per fresh roster, in a Claude session — needs MCP access):**

```
/squad-quality-report
```

This dispatches a subagent that fetches Echelon metrics for every engineer and writes one `.cache/echelon_<slug>.json` per person. See `SKILL.md` for the full subagent prompt and validation steps.

**Phase 2 (offline, repeatable, idempotent):**

```bash
./run_pipeline.sh
```

This validates Phase 1 output, fans out the per-engineer GitHub fetch + classification + scoring, builds insights, renders the HTML, and runs the audit. Exit code 0 means hard validations passed; the pipeline halts non-zero only on hard-validation failure (suspicious zeros are reported in `audit-zeros.md` but don't gate the build).

### 6. Open the report

```bash
open output/<quarter-label>/report.html
```

## What the report contains

**Squad cards** at the top — squad-level rollup tiles linking to engineer detail cards.

**Engineer cards** — one per person, structured by their profile's metric sections. Each metric row shows:
- Current-period value
- 4-point sparkline (q-3, q-2, q-1, current)
- Trend arrow (↑ / → / ↓), suppressed when there's no historical baseline (avoids fake growth from zero)

**Work history** (collapsible per engineer):
- PR table with state badges (open vs. merged), repo, title, content classification, date — open PRs sorted first
- Jira ticket table with type, status, done date

**Allocation notes** — narrative context from `data/allocation-notes.yaml`, surfaced inline on the engineer card when present (no score impact).

## Corrections workflow

For run-to-run adjustments without code changes:

| File | Purpose |
|---|---|
| `data/pr-overrides.yaml` | Override the auto-classified content class for individual PRs |
| `data/allocation-notes.yaml` | Add narrative context to an engineer card (e.g. "on-call rotation Q1") |

The corresponding `.example` files in `templates/` show the schema.

## Data-quality audit

`audit_zeros.py` runs as the last step of the pipeline and writes `output/<scope>/audit-zeros.md`. Every metric on every engineer's card is classified:

- **real_activity** — non-zero
- **real_zero** — zero, but consistent with role + work history (e.g. an EM with no merged PRs has no QAF signals, by design)
- **suspicious_zero** — zero that disagrees with cross-references (e.g. `prs_merged > 0` but `avg_cycle_time_hrs == 0`)
- **na_by_profile** — metric not on this profile's section list

A small set of **hard validations** (defined in `audit_zeros.py`) gate the pipeline — the script exits non-zero if any fail, so the EM running this knows the report has data issues. Suspicious zeros are documented in the markdown but don't fail the build (they almost always boil down to 1-PR low-statistical-power edge cases or cross-source mismatches between Echelon and gh-fetch, which the audit can't reliably distinguish from real bugs).

## Adapting to other tribes

The tool is tribe-agnostic. To run for, say, the Marketing tribe:

1. Set `scope.tribes: ["Marketing Tribe"]` in `data/roster.yaml`.
2. In `data/org_structure.json`, ensure every member of that tribe has `role`, `seniority`, `email`, `jira_user_id`, and a GitHub username.
3. Run Phase 1 + Phase 2.

If a member's role isn't one of `engineering-manager`, `automation-qe`, `manual-qa`, the renderer falls back to a Title-Cased chip and an empty metric set. To add proper rendering for a new role (e.g. `software-engineer`), extend `scripts/profiles.py`:

- `PROFILES` — chip label + metric-set id
- `METRIC_SETS` — flat list of metric keys
- `SECTIONS` — section grouping for the card layout
- `METRIC_LABELS` — display names for any new keys

## Source attribution

- **Quality Accountability Framework** (`qa-project-report`) — test-inclusion regex, CI compliance check, and PR description LLM scoring rubric (a copy of the same code, not a runtime dependency).
- **Roland Fisher's `Q1-2026-engineer-evaluation-context`** — the 5-category PR classification taxonomy in `rubrics/pr-classification.md` (substantive / moderate / rollout / tooling / trivial), the per-PR override mechanism (`data/pr-overrides.yaml`), and the allocation-notes pattern (`data/allocation-notes.yaml`).

## Where this fits in the QAF

| Skill | Scope | Touches |
|---|---|---|
| `qa-project-report` | Per-project PR quality metrics over time | Modifies its own outputs only |
| `qa-test-strategy-audit` | Repo-level test inventory and strategy alignment | Modifies its own outputs only |
| **`squad-quality-report`** *(this skill)* | Per-engineer + per-squad insights, role-aware | Reads-only from the above; writes to `output/<scope>/` |

See `SKILL.md` for the operational runbook (Phase 1 prompt, troubleshooting, cache shapes, schema).
