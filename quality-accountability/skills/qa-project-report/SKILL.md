---
name: qa-project-report
stage: cross-cutting
description: Per-engineer quality metrics — test inclusion, CI compliance, PR description quality
audience: [engineering-managers, leadership]
inputs: [repository, date_range, team_filter]
outputs: [html_report, csv_data, per_engineer_metrics]
requires: [gh CLI, python3]
user-invocable: true
argument-hint: One or more repositories with mandatory date range (e.g. next-pwa-app 2026-04-01:2026-04-30)
---

# QA Project Report

Generates per-engineer quality metrics for a repository over a date range. Produces an HTML report (self-contained, shareable) and CSV with full PR-level data including raw descriptions.

## When to Use

- Weekly quality reporting to EMs and leadership
- Quarterly reviews and individual feedback conversations
- Tracking quality trends over time

## Input

- **Repositories:** Comma-separated list of `owner/repo` (e.g., `encore/yourcompany-monorepo, merchant-experience/merchant-center-web`)
- **Date range:** start and end dates (e.g., `2025-12-18 to 2026-03-18`)
- **GitHub host (optional):** defaults to `github.yourcompany.com` for GHE

## Quick Start

### Using Claude Code Skill
```
/qa-project-report
```
Follow the prompts to provide repositories, date range, and optional filters.

### Using Claude Code CLI
```bash
# Single repo
claude --plugin-dir skills/qa-project-report -p 'Run /qa-project-report for Mobile-Next/next-pwa-app from 2026-02-25 to 2026-03-26'

# Multiple repos
claude --plugin-dir skills/qa-project-report -p 'Run /qa-project-report for Mobile-Next/next-pwa-app, merchant-experience/merchant-center-web from 2026-02-25 to 2026-03-26'
```

> **Note:** This skill requires Claude Code for LLM-based PR description scoring. There is no standalone mode.

## Metrics

### 1. % of Code PRs Including Test File Changes

**What it measures:** Whether engineers add or modify test files alongside their code changes.

**Calculation:**
- Numerator: Code PRs that include changes to at least one test file (see test file patterns in Definitions)
- Denominator: Total Code PRs (excluding config-only, docs-only, and Environment Promotion PRs)
- Test files are categorized by level: Unit, Stories, API, E2E Web, E2E Mobile, UI Mobile, BDD/Feature, Contract, Performance
- Only test levels that exist in the repository are shown (determined by repo pre-scan)

**Thresholds (Gradual):**
| Green | Yellow | Red |
|-------|--------|-----|
| >= 50% | 25-49% | < 25% |

Aspirational (6-12 months): >= 80%

### 2. % of PRs Merged with Failing CI

**What it measures:** CI discipline — whether engineers merge PRs when required checks are failing.

**Calculation:**
- Uses the GitHub `statusCheckRollup` via GraphQL on the merge commit
- Checks both the rollup state AND individual check-run conclusions
- Captures which specific checks failed (by name) from `contexts` nodes or `all_checks` fallback
- PRs with unavailable check-run data (PENDING at fetch time) are shown as "Unknown" and NOT counted as failures
- PRs where GitHub no longer retains check-run data show "CI data unavailable"

**Thresholds (Gradual):**
| Green | Yellow | Red |
|-------|--------|-----|
| <= 5% | 6-15% | > 15% |

Aspirational (6-12 months): 0%

### 3. PR Description Quality Score

**What it measures:** Quality of human-written PR descriptions — communication clarity, testing evidence, AC validation.

**Calculation:**
- Full raw PR description is preserved in the CSV
- Auto-generated content (CodeRabbit summaries) is identified but NOT stripped — the LLM evaluates the human contribution
- Each PR is scored 1-5 using the PR Description Rubric (see pr-standards skill)
- Per-engineer score is the average across all their PRs

**Thresholds (Gradual):**
| Green | Yellow | Red |
|-------|--------|-----|
| >= 3.0 | 2.0-2.9 | < 2.0 |

Aspirational (6-12 months): >= 3.5

### 4. Test Level Breakdown (Informational)

Count of PRs touching each test level. Only levels discovered in the repository via pre-scan are shown. Possible levels: Unit, Stories, API, E2E Web, E2E Mobile, UI Mobile, BDD/Feature (Web), BDD/Feature (Mobile), Contract, Performance. No threshold — this is for understanding the distribution.

## PR Classification

PRs are classified to ensure fair metrics:

| Type | Criteria | Included in Metrics? |
|------|----------|---------------------|
| Code | Changes >= 1 source file | Yes |
| Config-only | Only CI/config files (GitHub Actions, Jenkinsfile) | Excluded from test metrics |
| Docs-only | Only documentation files (.md, .txt, .rst) | Excluded from test metrics |
| Mixed | Non-code files from multiple categories (e.g., config + docs) | Excluded from test metrics |
| Environment Promotion | Deployment PRs (detected by title, branch, or body pattern) | Excluded entirely |
| Bot | Author is dependabot, renovate, etc. | Excluded entirely |

## Pipeline Architecture

```
scan_repo.py -> fetch_graphql.py -> classify_prs.py -> enrich_with_org.py -> score_descriptions_llm.py -> aggregate.py -> generate_report.py
     |                |                |                     |                      |                        |              |
 repo_scan.json  .pr_cache/     classified_prs.json   org_structure.json     llm_scores.json           aggregated.json  output/
```

0. **scan_repo.py** — Scans the repository file tree (1 API call) to discover which test levels exist (config files, test directories). Only discovered levels are shown in the report columns and methodology.
1. **fetch_graphql.py** — Fetches all merged PRs via GitHub GraphQL API (batched, ~15 calls per 400 PRs). Collects PR metadata, changed files, and CI status in single queries. Caches in `.pr_cache/`
2. **classify_prs.py** — Classifies each PR (code/config/docs/mixed/Environment Promotion), identifies test files by level (all 10 levels), detects CI changes (GitHub Actions + Jenkins), normalizes CI state (pass/fail/unknown), preserves original file paths
3. **enrich_with_org.py** — Resolves GitHub usernames to real names, squads, and tribes using `data/org_structure.json`
4. **score_descriptions_llm.py** — LLM-based scoring. Claude evaluates each PR description against the PR Description Rubric, stripping auto-generated content (CodeRabbit) and template boilerplate to assess the human-written contribution. This step requires Claude Code.
5. **aggregate.py** — Aggregates per-engineer metrics across all repos, tracking all test levels and org data (name, tribe, squad)
6. **generate_report.py** — Produces HTML report with engineer detail modals + CSV files. Uses repo scan to show only relevant test level columns.

Each step is idempotent — re-running uses cached data. To force a fresh fetch, delete `.pr_cache/`.

### GitHub API Optimization

The pipeline uses GraphQL to minimize API calls:
- **GraphQL search** fetches 25 PRs per call with files + CI status (vs 3 REST calls per PR)
- PRs with >100 files fall back to REST `files` endpoint (rare)
- Typical run: ~15 GraphQL calls + <30 REST calls for 400 PRs
- Rate limit: 5000 GraphQL calls/hour, 5000 REST calls/hour

## Output Files

- **`output/project_quality_report.html`** — Self-contained HTML report with:
  - **Summary cards:** Key metrics (engineers, PRs, test inclusion %, CI failure %, avg PR description score), test level distribution badges, CI/workflow change count
  - **Repository Comparison table** (multi-repo only): Side-by-side metrics per repo with color-coded cells, test levels discovered per repo
  - **Per-engineer table:** Color-coded cells (green/yellow/red), filterable by tribe, squad, repository, and engineer name. Columns adapt to show only test levels discovered across all analyzed repos
  - **Engineer detail modal:** Click any engineer to see per-person metrics (test %, CI %, description score with color bars), test level breakdown, and their full PR list with badges
  - **Most Frequent Failing CI Checks:** Top 10 failing checks with count and percentage. PRs where CI failed via Jenkins commit status (not GitHub Actions) show "Jenkins (commit status)" in the failed checks column
  - **Key Takeaways:** Auto-generated summary of findings
  - **PR-Level Data table:** All PRs with type/tests/CI/score badges, searchable and filterable by CI status, test status, PR type, and repository. Column sorting on all tables (click header to sort asc/desc)
  - **Methodology:** Documents test levels (only those in the analyzed repos), CI detection, scoring rubric, classification rules, thresholds
- **`output/project_quality_metrics.csv`** — Aggregated per-engineer metrics (includes all test level columns)
- **`output/project_quality_details.csv`** — Full PR-level data with raw descriptions, all test level flags, and repo column

## Methodology Transparency

The HTML report includes a "Methodology" section explaining:
- How each metric is calculated
- What patterns define test files (**only levels discovered in the analyzed repos** are listed)
- How CI status is determined (pass/fail/unknown/Jenkins)
- How PR descriptions are scored (LLM rubric)
- How PRs are classified and filtered
- What thresholds are used and why

This ensures the report is auditable and the methodology is reproducible. The methodology adapts per run — a report analyzing only Ruby repos will show different test patterns than one analyzing FE repos.

## Multi-Repository Support

The tool supports analyzing multiple repositories in a single run:
1. Pass a comma-separated list of repos (e.g., `Mobile-Next/next-pwa-app, sox-inscope/tpis`)
2. Each repo is pre-scanned independently to discover test levels
3. Each repo's PRs are fetched via GraphQL and cached independently in `.pr_cache/`
4. Test level columns in the report show the **union** of all discovered levels across repos
5. The report includes a **Repository Comparison** section with side-by-side metrics
6. Per-engineer metrics **aggregate** across all specified repos
7. Both the engineer table and PR table have a **Repository filter** dropdown
8. PR links automatically use the correct GitHub base URL per repo (github.com vs GHE)
9. The `repo_comparison.json` intermediate file contains per-repo stats used by the template

## GitHub Instance Handling

The tool is repo-agnostic and works with any GitHub or GitHub Enterprise instance. Configuration in `config.py`:
- `GITHUB_BASE_URL` — default GHE base URL (e.g., `github.yourcompany.com`)
- `PUBLIC_GITHUB_REPOS` — set of repos hosted on public `github.com`
- PR links in the report automatically use the correct base URL per repo
- The `get_github_url(repo)` function resolves the correct URL

## Org Structure Enrichment

The report resolves GitHub usernames to real names, squads, and tribes using `data/org_structure.json`:
- Built from Echelon MCP data + manual mappings
- All tribes are included (including QA Tribe)
- **Exact match only** — no fuzzy matching. Each person's exact GHE and GitHub.com usernames must be in the JSON
- Each member has `github_usernames: {ghe: "...", github: "..."}` for their primary usernames on each platform
- For people with multiple accounts (e.g., bot accounts, legacy usernames), use the `alt_usernames` array
- The HTML report includes tribe/squad dropdown filters and per-engineer detail modals
- When unmatched authors appear, their exact usernames must be added to `org_structure.json` — do not guess or strip suffixes

## Definitions

### Test File Patterns

Files matching any of these patterns are detected as test files and classified by level:

| Level | Pattern | Framework/Context |
|-------|---------|-------------------|
| Unit | `*.test.*`, `*.spec.*`, `__tests__/`, `/tests/`, `/test/` | JS/TS (Vitest, Jest) |
| Unit | `*Test.java`, `*Tests.java`, `*IT.java`, `*Spec.java` | Java (JUnit) |
| Unit | `*_spec.rb`, `*_test.rb` | Ruby (RSpec, Minitest) |
| Unit | `_test.py`, `test_*.py` | Python (pytest) |
| Stories | `*.stories.tsx`, `*.stories.ts` | Storybook (cannot distinguish play functions or Happo from filenames alone) |
| API | `/api/*.test.*`, `*.api.test.*`, `/api-tests/` | Playwright API testing, REST/GraphQL |
| E2E Web | `/e2e-web/`, `/web-e2e/`, `*.e2e.ts` (not mobile) | Playwright |
| E2E Mobile | `/mobile-expo-e2e/`, `/e2e-mobile/`, `wdio.conf.*` | Appium + WebdriverIO (Sauce Labs) |
| UI Mobile | `*.ui.test.ts`, `/ui-tests/`, `jest.detox.*`, `.detoxrc.*` | Detox |
| BDD/Feature | `*.feature`, `*.steps.ts` | Playwright-BDD or Appium BDD (classified by parent path) |
| Contract | `*.pact.*`, `/pact/`, `*PactIT.java`, `contractTest/`, `contracts/*Pact*`, `contract_tests` | Pact Consumer-Driven Contract Testing |
| Performance | `/k6/`, `*.k6.ts` | Grafana k6 |

### CI File Patterns

Files matching these patterns are detected as CI/workflow changes:

| Pattern | Platform |
|---------|----------|
| `.github/workflows/*` | GitHub Actions |
| `Jenkinsfile`, `.jenkins/*`, `*.groovy` | Jenkins |

### Source Code Extensions

Files with these extensions are considered "code" for PR classification:
`.ts`, `.tsx`, `.js`, `.jsx`, `.mjs`, `.cjs`, `.py`, `.java`, `.kt`, `.rb`, `.go`, `.rs`, `.c`, `.cpp`, `.h`, `.hpp`, `.scala`, `.groovy`, `.swift`, `.cs`, `.vue`, `.svelte`, `.sql`, `.graphql`, `.gql`, `.proto`, `.sh`, `.bash`, `.zsh`

### CI State Handling

| State | Meaning | Counted as Failure? |
|-------|---------|---------------------|
| Pass | All check-runs succeeded/skipped/neutral | No |
| Fail | At least one check-run failed/timed_out/action_required | Yes |
| Unknown | Check-run data unavailable (PENDING on merged PR) | No |

## Important Notes

- First run fetches all PR data from the API (can take 10-30 minutes for large repos). Subsequent runs use the cache.
- PR description scoring uses LLM (Claude) evaluation only. This requires running via Claude Code.
- The repo pre-scan (scan_repo.py) runs once per repo and determines which test level columns appear in the report.
- The CSV preserves full raw PR descriptions for later re-analysis with different scoring methods.
- Bot PRs (dependabot, renovate) are excluded automatically.
- The report is self-contained HTML — no external dependencies needed to view it.
- The classified PR JSON preserves the original `files` array for each PR.
- Test level classification is pattern-based and repo-agnostic — it works for any repository structure.
- Repository Comparison stats are computed dynamically from classified PR data — no static files.
- Data validation runs before report generation — warns if any repo has 0 PRs, 0 authors, or 0 description scores.
- Org structure supports `alt_usernames` for people with multiple GitHub accounts (e.g., different usernames on github.com vs GHE).
- Contract test detection uses word-boundary matching to avoid false positives (e.g., `CompactDealCard` will not match).
- Unit tests (`test_classification.py`) validate all classification regexes including false positive protection.
- Compatible with Python 3.9+.
