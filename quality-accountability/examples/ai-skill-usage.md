# AI Skill Usage Examples

**Audience**: Engineers, QAs, EMs
**Context**: These are the Claude Code skills in the Quality Accountability Framework. Each maps to a stage of the Quality Accountability Model. Invoke them via Claude Code using the `/skill-name` command. Stages 1-6 are declarative and role-aware — the agent adapts its approach based on your role (EM/QA/Engineer/PM).

---

## 1. backlog-refinement

**Purpose**: Validate sprint tickets have clear descriptions, complete AC, scoped test automation, and assess overall sprint readiness. Role-aware (EM/QA/Engineer/PM). Includes team velocity intelligence.

**How to invoke**:
```
/backlog-refinement

Then provide:
- Jira project key and sprint name/ID
- Your role (EM, QA, Engineer, or PM) for tailored output
```

**Example scenario**: During sprint planning, the team picks up ENC-4200 ("Add category filter to deal search"). Before committing, an engineer runs the skill to check if the AC is ready.

**Example output** (abbreviated):
```
=== Ticket Readiness: ENC-4200 Add category filter to deal search ===

--- Criteria Assessment ---
1. AC Present:      PASS — 2 acceptance criteria found
2. AC Unambiguous:  FAIL — "Filter works on mobile and desktop" is not specific
                           (which breakpoints? same behavior or adapted layout?)
3. Edge Cases:      FAIL — No edge cases identified. Consider: empty results,
                           slow network, invalid category
4. Test Scope:      FAIL — No test levels specified
5. Automation:      FAIL — No mention of automation as part of this ticket

--- Overall: Not Ready ---

--- Suggestions ---
1. Define mobile behavior: specify the breakpoint and whether the filter
   is collapsed or inline on smaller viewports
2. Add edge cases: empty result set, API error during filter, category
   with zero deals
3. Add test scope: unit tests for filter logic, API test for search
   endpoint with filter params, E2E for the full flow
4. Ensure automation is part of this ticket's deliverable, not a follow-up
```

**When to use**:
- Before committing a ticket to a sprint
- During backlog refinement sessions
- When reviewing a PM's newly written tickets

**When NOT to use**:
- For tickets already in progress (the AC should have been validated before work started)
- For chore tickets with no behavioral change (e.g., dependency bumps, config changes)

---

## 2. pr-standards

**Purpose**: Validate PRs before merge: description completeness, test alignment with Jira AC, coverage regressions, untested edge cases, and AI-generated code risks. Role-aware (EM/QA/Engineer/PM).

**How to invoke**:
```
/pr-standards <pr-url-or-number>

Example:
/pr-standards https://github.yourcompany.com/yourcompany/monorepo/pull/9142
/pr-standards 9142
```

**Example scenario**: An engineer opens a PR to fix a checkout pricing bug and wants to verify it meets quality standards before requesting review.

**Example output** (abbreviated):
```
=== PR Quality Check: #9142 ===
"Fix incorrect total when applying percentage promo to multi-item cart"

--- Description Quality: 4/5 ---
  Human-authored:  YES (root cause + fix explanation present)
  Jira reference:  YES (ENC-3901)
  Testing mention:  YES (unit + API tests described)
  Suggestion: Add a test plan with checkboxes for each test level to
              reach a 5/5. Consider adding screenshots if UI changed.

--- Test Changes: PASS ---
  Files changed:   8
  Test files:      3 (CartPricingService.test.ts, checkout-api.spec.ts,
                      calculate-total.spec.ts)
  Test ratio:      37.5% of changed files are tests
  Coverage delta:  +2.1% (packages/checkout)

--- CI Status: PASS ---
  All checks passing (14/14)

--- CodeRabbit Review: Reviewed ---
  3 suggestions — 1 addressed, 2 acknowledged with comments

--- Overall: PASS ---
  Ready for review. Description is strong; consider adding a test plan
  checklist to make it exemplary.
```

**When to use**:
- Before requesting PR review
- As a reviewer, to quickly assess PR quality before diving into the diff
- During EM reviews of squad PR quality

**When NOT to use**:
- For draft PRs still in progress
- For PRs that only contain documentation or config changes (the skill handles this, but the signal is low-value)

---

## 3. ci-ownership

**Purpose**: Classify every CI failure as product bug, test bug, flaky test, or infrastructure issue. Trace root causes from logs with cited evidence. Includes CI health dashboard with green rate, MTTR, and recurring offenders. Supports GitHub Actions and Jenkins.

**How to invoke**:
```
/ci-ownership

Then provide repo context. Works with:
- GitHub Actions (automatic via gh CLI)
- Jenkins (paste logs or provide file path)
```

**Example scenario**: An EM notices that CI has been red frequently in the past week and wants to understand the pattern before the squad retro.

**Example output** (abbreviated):
```
=== CI Health: yourcompany/monorepo (last 7 days) ===

--- Pipeline Summary ---
  Total runs:       312
  Pass rate:        78.2% (244/312)
  Avg red duration: 4.2 hours
  Longest red:      18 hours (Mar 19, playwright-e2e workflow)

--- Failure Breakdown ---
  playwright-e2e:     42 failures (60% of all failures)
  unit-tests:          8 failures (12%)
  lint-and-types:      6 failures (9%)
  build:              12 failures (17%)

--- Top Flaky Tests ---
  1. checkout-flow.spec.ts > "applies promo code"     — 8 failures, 6 retries passed
  2. deal-search.spec.ts > "filters by distance"       — 5 failures, 4 retries passed
  3. merchant-login.spec.ts > "handles SSO redirect"   — 4 failures, 3 retries passed

--- Trend: DEGRADING ---
  Pass rate this week (78.2%) vs last week (85.1%): -6.9 points
  Flaky test count increasing: 3 tests newly flaky this week

--- Recommendations ---
  1. URGENT: Stabilize checkout-flow.spec.ts promo code test — it accounts
     for 12% of all failures alone
  2. Investigate playwright-e2e timeout configuration — 60% of failures are
     in this workflow
  3. deal-search distance filter test likely has a race condition in
     geolocation mock setup
```

**When to use**:
- Weekly health checks (consider scheduling via `qa-project-report`)
- When CI is persistently red and you need data to prioritize fixes
- Before sprint retros to bring data on CI reliability

**When NOT to use**:
- To investigate a single CI failure (just look at the GitHub Actions logs directly)
- For repos with fewer than 10 CI runs per week (insufficient data for patterns)

---

## 4. release-readiness

**Purpose**: Pre-release validation that assesses test results, open blockers, and regression risk.

**How to invoke**:
```
/release-readiness <repo-name> [--branch release/2026-03-24]

Example:
/release-readiness yourcompany/monorepo
/release-readiness yourcompany/monorepo --branch release/2026-03-24
```

**Example scenario**: The B2C squad is preparing a Tuesday release. The EM runs the skill to verify nothing is being missed before giving the go-ahead.

**Example output** (abbreviated):
```
=== Release Readiness: yourcompany/monorepo (release/2026-03-24) ===

--- CI Status: YELLOW ---
  Main branch:        GREEN (last 5 runs passing)
  Release branch:     YELLOW (1 flaky failure in playwright-e2e,
                      passed on retry)

--- Open Blockers: 1 FOUND ---
  ENC-4310 (P2): "Checkout 500 on Travel deals with expired promo"
    Status: In Review (PR #9142 open, CI passing)
    Risk: HIGH — affects ~150 users/day in production
    Recommendation: Merge PR #9142 before release or exclude the
                    checkout promo changes from this release

--- Changes Since Last Release: 47 PRs merged ---
  High-risk areas touched:
    - packages/checkout (12 PRs) — payment flow, promo logic
    - packages/deal-search (8 PRs) — filter overhaul
    - packages/auth (3 PRs) — token refresh refactoring

--- Regression Prioritization ---
  MUST RUN:
    - Checkout: full flow with promo codes (changed this cycle)
    - Deal search: filters + pagination (major changes)
  SHOULD RUN:
    - Auth: login + session persistence (refactoring, low risk)
  CAN SKIP:
    - Merchant tools (no changes this cycle)
    - Deal management CRUD (no changes)

--- Overall: CONDITIONAL GO ---
  Release is conditionally ready. Merge PR #9142 (ENC-4310 fix) before
  cutting the release. Run MUST RUN regression scenarios after merge.
```

**When to use**:
- Before every release (ideally the day before the scheduled release)
- When deciding whether to include a late-arriving PR in a release
- When an EM or release manager needs a data-driven go/no-go decision

**When NOT to use**:
- For hotfix releases (those have their own expedited process)
- As a substitute for actual regression testing (this prioritizes what to test, it does not run tests)

---

## 5. production-monitoring

**Purpose**: Proactive post-deploy analysis — catches issues before they become formal incidents. Surfaces edge cases, correlates with recent changes, categorizes coverage gaps by quadrant, and generates regression tests.

**How to invoke**:
```
/production-monitoring

Then provide:
- Which monitoring tools are available (Sentry, Datadog, Grafana, ELK, etc.)
- Deployment timestamp or recent release tag
- Your role (EM, QA, Engineer)
```

**Example scenario**: After deploying a new checkout flow, the team wants to verify no regressions were introduced. The skill analyzes production logs across three time windows (immediate, short-term, stabilization) and correlates any anomalies with the deployed PRs.

**When to use**:
- After every deployment to production
- When monitoring dashboards show anomalies after a release
- To build a post-deploy quality baseline for the team

**When NOT to use**:
- During an active incident (use `/incident-management` instead)
- For infrastructure-only deployments with no code changes

---

## 6. incident-management

**Purpose**: Post-incident coverage gap analysis — identifies what testing was missing and recommends specific test additions.

**How to invoke**:
```
/incident-management <incident-id-or-description>

Example:
/incident-management INC-892
/incident-management "Checkout 500 errors on Travel deals with expired promos, started March 18"
```

**Example scenario**: After resolving a production incident where Travel deal checkout was returning 500 errors, the team runs the skill to identify coverage gaps and prevent recurrence.

**Example output** (abbreviated):
```
=== Incident Review: INC-892 ===
"Checkout 500 error when applying expired promo to Travel deals"

--- Incident Summary ---
  Severity:     P3
  Duration:     6 hours (detected by MBNXT NA monitoring)
  Impact:       ~150 users/day saw error pages
  Root cause:   Timezone mismatch in PromoValidationService.validateExpiry()
  Introduced:   PR #8734 (2026-02-18, timezone refactoring)

--- Coverage Gap Analysis ---

  Q1 (Unit/Component):
    GAP: PromoValidationService had unit tests for valid/expired promos,
         but none tested cross-timezone scenarios (UTC vs deal-local time)
    RECOMMENDATION: Add unit tests for validateExpiry() with timezone
                    edge cases: UTC+14, UTC-12, DST transitions

  Q2 (API/Contract/E2E):
    GAP: POST /checkout/apply-promo API tests used UTC-only timestamps
    RECOMMENDATION: Add API test cases with non-UTC timezone inputs
    GAP: No contract test between checkout service and promo service
         for the expiry validation interface
    RECOMMENDATION: Add Pact contract test for promo validation boundary

  Q3 (Exploratory/Regression):
    PARTIAL: Production monitoring caught the issue (MBNXT NA suite),
             but only after 6 hours — the Travel deal checkout scenario
             runs every 60 minutes but did not cover the promo + timezone
             combination
    RECOMMENDATION: Add a monitoring scenario for Travel deal + promo code

  Q4 (Non-functional):
    N/A for this incident

--- Could Existing Tests Have Caught This? ---
  NO — The specific combination (percentage promo + Travel deal + non-UTC
  timezone) was not covered at any test level. The refactoring PR #8734
  passed all existing tests because they all used UTC.

--- Recommended Follow-Up Tasks ---
  1. [Unit] Add timezone edge cases to PromoValidationService tests
  2. [API] Add non-UTC timezone inputs to checkout apply-promo API tests
  3. [Contract] Create Pact contract for checkout <-> promo validation
  4. [Monitoring] Add Travel + promo scenario to MBNXT NA monitoring suite
```

**When to use**:
- After any P1-P3 incident is resolved
- During incident review meetings to bring structured analysis
- When building the case for investing in contract tests or expanded monitoring

**When NOT to use**:
- During an active incident (focus on resolution first)
- For incidents caused by infrastructure issues (network, cloud provider) rather than code defects

---

## 7. qa-test-strategy-audit

**Purpose**: Evaluate a repository's test strategy health across the Agile Testing Quadrants, producing a per-quadrant score.

**How to invoke**:
```
/qa-test-strategy-audit <repo-name>

Example:
/qa-test-strategy-audit yourcompany/monorepo
/qa-test-strategy-audit yourcompany/merchant-center
```

**Example scenario**: The QA Platform team wants to assess the test strategy maturity of the merchant-center repo before planning Q2 improvements.

**Example output** (abbreviated):
```
=== Test Strategy Audit: yourcompany/merchant-center ===

--- Overall Health Score: 3.0 / 5 ---

--- Quadrant Breakdown ---

  Q1 — Technology Facing / Guide Development: 4/5
    Static analysis:  ESLint + Prettier configured, pre-commit hooks active
    Unit tests:       Jest + RTL, 847 tests, ~72% line coverage
    Component tests:  Storybook present, 45 stories, play functions on 12
    Gap: Low play function adoption on Storybook stories (27%)

  Q2 — Business Facing / Guide Development: 2/5
    API tests:        12 Playwright API tests (checkout endpoints only)
    Visual regression: NOT CONFIGURED (Happo not integrated)
    Contract tests:   NOT CONFIGURED (no Pact setup)
    E2E tests (web):  34 Playwright E2E tests
    Gap: No visual regression — UI changes are caught only by manual review
    Gap: No contract tests — service integrations are tested only via E2E

  Q3 — Business Facing / Critique Product: 3/5
    Exploratory testing: Ad-hoc, no structured sessions documented
    Regression testing:  Manual checklist exists, 28 scenarios
    Production monitoring: 8 scenarios running every 2 hours
    Gap: No structured exploratory testing cadence

  Q4 — Technology Facing / Critique Product: 3/5
    Accessibility:    axe-core configured, runs in CI on 60% of pages
    Performance:      No k6 tests configured
    Load testing:     Not set up
    Security:         Qualys scans running quarterly
    Gap: No performance baseline or load tests

--- Top 3 Recommendations ---
  1. PRIORITY: Set up Happo + Storybook visual regression — the repo
     already has 45 Storybook stories, making integration straightforward
  2. PRIORITY: Add Pact contract tests for the 3 backend service
     integrations (auth, payments, merchant-data) — currently relying
     entirely on E2E for integration confidence
  3. Add k6 browser module tests for Core Web Vitals on the merchant
     dashboard (highest-traffic page)
```

**When to use**:
- Quarterly, as part of test strategy reviews
- When onboarding a new QA to a repo (gives them a map of what exists and what is missing)
- When prioritizing QA Platform team investments for the next quarter

**When NOT to use**:
- For repos with fewer than 10 tests (the audit needs a minimum baseline to be useful)
- As a replacement for reading the actual test code (the audit identifies gaps, not code quality)

---

## 8. qa-project-report

**Purpose**: Generate per-engineer quality metrics for a squad — test inclusion rate, CI compliance, PR description quality.

**How to invoke**:
```
/qa-project-report

Then provide:
- Repositories (comma-separated): Mobile-Next/next-pwa-app, merchant-experience/merchant-center-web
- Date range: 2026-02-25 to 2026-03-26
```

**Example scenario**: An EM wants to review their squad's quality metrics before 1:1s to have data-driven conversations about engineering practices.

**Example output** (abbreviated):
```
=== Project Report: Pre-Purchase (last 30 days) ===
Repo: yourcompany/monorepo
Period: 2026-02-21 to 2026-03-23
Engineers: 6

--- Squad Summary ---
  Total code PRs:         72
  PRs with test changes:  38 (52.8%) — GREEN (>= 50%)
  PRs merged on red CI:    4 (5.6%)  — YELLOW (6-15%)
  Avg description score:  2.8 / 5    — YELLOW (2.0-2.9)

--- Per-Engineer Breakdown ---

  Engineer A (Sr. Engineer)
    PRs: 18 | Tests: 14 (77.8%) | Red CI merges: 0 | Desc avg: 3.6
    Status: GREEN across all metrics

  Engineer B (Engineer II)
    PRs: 15 | Tests: 9 (60.0%) | Red CI merges: 1 | Desc avg: 3.1
    Status: GREEN on tests, YELLOW on descriptions
    Note: Description quality improved from 2.4 last month

  Engineer C (Engineer II)
    PRs: 14 | Tests: 4 (28.6%) | Red CI merges: 2 | Desc avg: 2.1
    Status: YELLOW on tests, RED on CI compliance
    Note: 8 of 10 test-less PRs were in packages/deal-card — may
          indicate unfamiliarity with component test patterns

  Engineer D (Engineer I)
    PRs: 11 | Tests: 5 (45.5%) | Red CI merges: 1 | Desc avg: 2.5
    Status: YELLOW across all metrics

  Engineer E (Sr. Engineer)
    PRs: 8 | Tests: 4 (50.0%) | Red CI merges: 0 | Desc avg: 3.2
    Status: GREEN on all metrics

  Engineer F (Engineer I)
    PRs: 6 | Tests: 2 (33.3%) | Red CI merges: 0 | Desc avg: 2.0
    Status: YELLOW on tests, borderline on descriptions
    Note: New to squad (joined 3 weeks ago) — consider pairing on
          test-writing for first few PRs

--- Trends (vs previous 30 days) ---
  Test inclusion:      52.8% vs 41.2% (+11.6 points) — IMPROVING
  Red CI merges:        5.6% vs 8.3% (-2.7 points)   — IMPROVING
  Description quality:  2.8 vs 2.5 (+0.3)             — IMPROVING

--- Recommendations ---
  1. Engineer C: High PR volume but low test inclusion in deal-card
     package — suggest a pairing session on RTL component testing
  2. Squad-wide: Description quality is YELLOW — share the PR
     description examples doc with the squad
  3. CI compliance trending well — continue reinforcing "red = blocker"
```

**When to use**:
- Weekly or bi-weekly, to track squad quality trends
- Before 1:1s with engineers (use individual data for coaching, not policing)
- During sprint retros to celebrate improvements and identify areas for focus
- When reporting quality metrics to leadership

**When NOT to use**:
- To rank or compare engineers against each other publicly (this is a coaching tool, not a leaderboard)
- For squads with fewer than 3 engineers or fewer than 10 PRs in the period (insufficient data)
- As the sole input for performance reviews (these metrics are one signal among many)

---

## 9. enc-markerio-triage (your QA platform / AIDG)

**Purpose**: Automated triage of bugs reported through Marker.io for your company IQ and AIDG internal tools. Extracts session replays, generates steps to reproduce, and validates them on your QA platform.

**How to invoke**:
```
# Batch triage all open bugs:
/triage-encore-markerio-open-bugs

# Single ticket — generate steps to reproduce:
/generate-markerio-steps-to-reproduce ENC-2913

# Single ticket — validate steps on your QA platform:
/validate-jira-issue-comment-and-tag ENC-2913
```

**Example scenario**: The AIDG squad has 25 open Marker.io bugs in the ENC Jira project with no steps to reproduce. Running `/triage-encore-markerio-open-bugs` processes them in batches — for each, it extracts the rrweb session replay, generates human-readable and Playwright-executable steps, posts them as a Jira comment, then replays the steps on your QA platform to confirm/reject the bug.

**When to use**:
- Weekly, to keep up with incoming Marker.io bug reports
- When a specific ENC ticket has a Marker.io link but no clear steps to reproduce
- When the team wants to validate reported bugs without manual reproduction

**When NOT to use**:
- For bugs reported outside Marker.io (no session replay to extract)
- For non-ENC Jira projects

> **Prerequisites:** Requires Marker.io credentials, your QA platform editor API key, and Atlassian MCP. Contact your QA platform lead for access. See [`enc-markerio-triage` README](https://github.yourcompany.com/QA/claude-hub/tree/main/enc-markerio-triage).

---

## 10. squad-quality-report

**Purpose**: Generate a role-aware engineer-insights dashboard for any tribe or squad. Integrates Echelon productivity metrics with QAF quality signals, PR content classification, and 4-quarter trends. Each engineer's profile (role + seniority) drives which metrics appear on their card.

**How to invoke**:
```
# Phase 1 — interactive Claude session (needs Echelon MCP access):
/squad-quality-report

# Phase 2 — offline, repeatable:
./run_pipeline.sh
```

**Example scenario**: An EM wants to prepare for Friday 1:1s and an upcoming quarterly review. They configure `data/roster.yaml` to scope their squad and run the two-phase pipeline.

**Step-by-step**:
1. Edit `data/roster.yaml`: set quarter dates, scope your squad/tribe, list Jira project keys. Set `auto_today: true` so the period end adjusts automatically.
2. Run `python3 skills/squad-quality-report/scripts/resolve_roster.py` to generate `output/roster.json` and confirm all engineers have role, seniority, and GitHub usernames.
3. Run `/squad-quality-report` in Claude Code — this fetches Echelon metrics for every engineer (16 metrics × 4 quarters + work history) and writes `.cache/echelon_<slug>.json` per person.
4. Run `./run_pipeline.sh` offline — fetches GitHub PRs, classifies content, scores descriptions, computes QAF signals, builds insights, renders HTML, and runs the data-quality audit.
5. Open `output/<quarter-label>/report.html` in a browser.
6. For each engineer:
   - Review their card — metrics are tailored by role (EM sees squad rollups, Engineer/Automation QE sees efficiency/effectiveness, Manual QA sees activity/delivery)
   - Check trend arrows: ↑ improving, → stable, ↓ declining (suppressed when no historical baseline)
   - Review work history: open PRs sorted first, content classification per PR
   - Check allocation notes for any context you added
7. Read `output/<scope>/audit-zeros.md` to understand zero values — `real_zero` is expected, `suspicious_zero` warrants a spot-check.
8. If a PR was misclassified, add an override to `data/pr-overrides.yaml` and re-run Phase 2.

**Example output** (abbreviated):
```
=== Squad Quality Report: QA Tribe — 2026-last-2-months ===

--- Squad: B2C QA Platform ---
  Engineers: 4 | Avg PRs merged: 12.3 | Avg test inclusion: 68%

--- Engineer Card: Engineer A (Senior Automation QE) ---

  Activity
    PRs merged:          15        ▁▃▅█  ↑
    Tickets completed:    8        ▃▃▅█  ↑
    Reviews given:       22        ▅▅▅█  →

  Efficiency
    Avg cycle time:      18h       █▅▃▃  ↑
    Lead time:           42h       █▅▅▃  ↑
    Code churn:          8%        ▃▃▃▃  →

  Effectiveness
    First-pass approval: 82%       ▃▅▅█  ↑
    Revert rate:         0%        ▃▁▁▁  →

  QAF Quality Signals
    Test inclusion:      73%       ▃▅▅█  ↑
    CI compliance:       100%      █████  →
    Desc quality avg:    3.8       ▃▃▅█  ↑

  Content Breakdown
    Substantive: 8 | Moderate: 4 | Rollout: 2 | Tooling: 1

  Work History (15 merged, 2 open)
    [open]   next-pwa-app #412  "Add retry logic to payment flow"
    [merged] monorepo #9301     "Fix flaky checkout E2E test"  (substantive)
    ...
```

**When to use**:
- Weekly (Friday) to prepare for 1:1s with data-driven talking points
- Quarterly to feed into performance reviews and squad health assessments
- When onboarding a new engineer — establishes a baseline for future trend tracking
- When a Tribe Lead needs a cross-squad view of engineering activity and quality

**When NOT to use**:
- To rank or compare engineers against each other publicly (this is a coaching tool, not a leaderboard)
- For squads not in `org_structure.json` (engineers must have role, seniority, and GitHub usernames curated first)
- As the sole input for performance reviews (these metrics are one signal among many)
