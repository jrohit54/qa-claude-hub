---
name: production-monitoring
description: Analyzes production logs and monitoring data after deployment — surfaces edge cases development missed, correlates issues with recent code changes, categorizes coverage gaps by Agile Testing Quadrant (Q1-Q4) and accountability phase, generates regression tests, and recommends the appropriate test level with organizational tooling. Use this skill whenever the user mentions post-deploy analysis, production issues, deployment health, monitoring results, error spikes after release, coverage gaps found in production, or wants to understand what broke and why — even if they phrase it casually like "anything weird after that deploy?" or "check prod after we shipped". Also use when the user asks to generate tests from production findings or wants to trace a production issue back to a PR.
user-invocable: true
argument-hint: Service name or deploy reference to analyse (e.g. api-lazlo-sox, deploy SHA)
---

# Production Monitoring & Post-Deploy Analysis

**Proactive** post-deploy analysis per the Engineering Quality Accountability Model — catching issues before they become formal incidents. Helps the whole team understand the business impact of production issues and prioritize remediation.

> **This skill vs. `/incident-management`:** This skill handles routine post-deploy monitoring and early issue detection. `/incident-management` handles formal incident review and root-cause analysis after a declared incident.

**Invocation:** `/production-monitoring`

---

## Prerequisites

| Requirement | How to verify | If missing |
|---|---|---|
| Atlassian MCP (Jira) | `mcp__atlassian__searchJiraIssuesUsingJql` trivial query | Stop: "Atlassian MCP not configured — required for ticket creation and linking" |
| Atlassian MCP (Confluence) | `mcp__atlassian__getConfluenceSpaces` | Stop: "Confluence access unavailable — required for analysis reports" |
| GitHub CLI or GitHub MCP | Run `gh auth status` for CLI, or verify GitHub MCP server is configured | Stop: "Run `gh auth login` to authenticate, or configure GitHub MCP server" |
| Agent Teams | Verify agent teams are enabled in Claude Code settings | If unavailable, analyze issues one-by-one — same depth, longer elapsed time. See [Agent Teams setup](https://code.claude.com/docs/en/agent-teams) |

---

## Goal

Produce a complete post-deploy production analysis that maps every production issue to its probable originating change, categorizes coverage gaps by Agile Testing Quadrant and accountability phase, generates regression tests to close each gap, and creates actionable tickets for tracking remediation.

### Success Criteria

- The analysis documents every anomaly or error pattern from production logs with frequency, severity, and affected users/endpoints
- Each issue correlates with a specific recent deployment, PR, or commit — with a stated confidence level (high/medium/low) and supporting evidence
- Coverage gaps are categorized by gap type, Agile Testing Quadrant (Q1-Q4), and the accountability phase that should have caught the gap
- The analysis quantifies business impact: error rates, affected user count, revenue impact estimates
- Regression tests are generated for every confirmed coverage gap — complete, runnable test files that follow the project's existing patterns
- Actionable Jira tickets exist for every confirmed coverage gap, linked to the originating issue
- The user has a clear, prioritized remediation plan with effort estimates

### Agile Testing Quadrants

When categorizing coverage gaps and recommending tests, map each recommendation to the appropriate quadrant. This ensures the team invests in the test type each gap demands.

| Quadrant | Focus | Test Types | Org Tooling |
|---|---|---|---|
| Q1 — Tech-facing, support the team | Fast dev feedback, catch regressions early | Unit, component, static analysis | Jest, RTL, ESLint, Prettier, Storybook play functions |
| Q2 — Business-facing, support the team | Functional verification against AC | API, E2E, visual regression, mobile UI | Playwright, Happo, Detox, Appium, WebdriverIO, Sauce Labs |
| Q3 — Business-facing, critique the product | Real-world validation, user perspective | Exploratory, smoke, sanity, production tests, monitoring | Sentry, ELK, TestRail, Playwright, Expy |
| Q4 — Tech-facing, critique the product | Non-functional quality attributes | Performance, load, accessibility, security | Grafana k6, k6 browser module, axe-core, Qualys |

Every coverage gap identified must specify which quadrant it falls into. This prevents the common failure mode of recommending only unit tests (Q1) when the gap is actually in production observability (Q3) or performance under load (Q4).

### Output Structure

Present the analysis in this order:

1. **Deployment Summary** — what was deployed, when, change scope (PRs, commits, files)
2. **Production Quality Baseline** — metrics comparison (pre-deploy vs post-deploy) across three analysis windows:
   - *Immediate* (first 5 minutes) — crash loops, startup failures, HTTP 5xx spikes
   - *Short-term* (first hour) — elevated error rates, latency regression, resource consumption changes
   - *Stabilization* (24 hours) — gradual drift, intermittent failures, edge case accumulation
3. **Findings** — each issue classified across these dimensions:
   - Description + frequency + severity + affected users/endpoints
   - Correlated change (PR/commit + confidence level)
   - Business impact estimate
   - Temporal pattern: spike (sudden onset) vs. drift (gradual) vs. intermittent (comes and goes)
   - Blast radius: single endpoint vs. service-wide vs. cross-service
   - Novelty: known pattern (seen before) vs. first occurrence
4. **Coverage Gap Matrix** — table with one row per gap: gap type, quadrant, recommended test, org tooling, effort estimate, accountability phase, initiative alignment
5. **Generated Tests** — runnable test files for each confirmed gap (presented for review)
6. **Remediation Plan** — prioritized list of actions with owners and effort estimates
7. **Trend Analysis** — how this deployment compares to recent ones (if historical data available)

---

## Coverage Gap Categorization

When identifying coverage gaps, classify each along two dimensions for structured, repeatable analysis.

### Classification Flow

```mermaid
flowchart TD
    Start(["Production issue detected"]) --> Exists{"Test exists?"}
    Exists -->|No| Missing(["Missing test"])
    Exists -->|Yes| Caught{"Test caught the failure?"}
    Caught -->|No| Blind(["Blind spot"])
    Caught -->|Yes| Level{"Right quadrant Q1–Q4?"}
    Level -->|No| Wrong(["Wrong level"])
    Level -->|Yes| Obs{"Monitoring exists?"}
    Obs -->|No| NoObs(["Missing observability"])
    Obs -->|Yes| OK(["Adequately covered"])
    Missing --> Phase["Map to SDLC phase"]
    Blind --> Phase
    Wrong --> Phase
    NoObs --> Phase

    style Start fill:#90EE90,stroke:#333,color:#000
    style Missing fill:#FF6B6B,stroke:#333,color:#000
    style Blind fill:#FFD700,stroke:#333,color:#000
    style Wrong fill:#FFD700,stroke:#333,color:#000
    style NoObs fill:#87CEEB,stroke:#333,color:#000
    style OK fill:#90EE90,stroke:#333,color:#000
```

### Gap Type

| Type | Meaning | Example |
|---|---|---|
| **Missing test** | No test exists for this scenario at any level | A new API endpoint deployed with zero test coverage |
| **Blind spot** | Tests exist but miss the specific failure mode | Unit tests cover the happy path but not the null-input edge case that caused the production error |
| **Wrong level** | Tests exist but at the wrong quadrant for the risk | A UI rendering bug covered only by a unit test (Q1) when it needed a visual regression test (Q2) |
| **Missing observability** | No monitoring or alerting for this failure mode | A silent data corruption with no error log, metric, or alert — the issue was found by a user report |

### Per-Gap Specification

For each gap, specify:

1. **Gap type** — missing test, blind spot, wrong level, or missing observability
2. **Quadrant** — Q1/Q2/Q3/Q4 from the table above
3. **Recommended test type** within that quadrant
4. **Org tooling** that applies
5. **Effort estimate** — S (<1 day), M (1-3 days), L (>3 days)
6. **Accountability phase** — where in the SDLC this gap should have been caught (see below)
7. **Initiative alignment** — which organizational initiative this connects to, if applicable

---

## Accountability Model Connection

Production issues trace back to gaps in earlier SDLC phases. When analyzing findings, map each gap to the phase that should have caught it:

| Phase | Skill | What should have caught it |
|---|---|---|
| Backlog Refinement | `/backlog-refinement` | AC missing edge cases, test scope not specified |
| PR Standards | `/pr-standards` | Tests not aligned with AC, coverage regression merged |
| CI Ownership | `/ci-ownership` | Flaky test masked a real failure, pipeline gap |
| Release Readiness | `/release-readiness` | Known risk area released without adequate regression |
| **Production Monitoring** | **this skill** | No observability for this failure mode |
| Incident Management | `/incident-management` | (escalation target — not a prevention phase) |

### Engineering/Product Quality Responsibilities

Map production findings to the organization's shared ownership model:

- **Test Ownership** — Engineers own test coverage for their code. A production gap traceable to a specific PR means the author wrote insufficient tests. This signals where the team can strengthen testing standards.
- **Backlog Refinement** — Was the scenario covered in acceptance criteria? If not, the gap originated before development started. PMs should ensure AC covers edge cases and error scenarios.
- **PR Standards** — Did the PR review process catch the coverage gap? If reviewers merged the PR without tests for the affected scenario, the review process needs strengthening.
- **CI Ownership** — Did the pipeline run the relevant tests? Did the team skip them, mark them flaky, or misconfigure them for the affected area?
- **Release Readiness** — Did the team know this area carried risk? Did regression testing cover the change scope?

### Organizational Initiatives Alignment

When creating coverage gap tickets, tag each with its relevant organizational initiative:

| Initiative | When to tag |
|---|---|
| Reduce QA Bottleneck | Gap should be covered by engineering-owned automated tests, not manual QA |
| CI Pipeline Improvements | Gap relates to missing or misconfigured pipeline checks |
| Frontend Unit Tests & Coverage Enforcement | Gap is in frontend code with zero or insufficient Q1 coverage |
| Backend Coverage Analysis & Enforcement | Gap is in backend code below the organization's coverage target |
| Visual Regression Testing | Gap is a UI rendering issue that visual regression testing would catch |

---

## Role Context

Ask the user their role before tailoring output. If unclear, provide all perspectives.

### Engineering Manager (EM)

Business impact summary: which issues affect users, severity classification, whether the team is addressing them. Trend analysis: is post-deploy quality improving or degrading over recent releases?

Prioritize:
- Team-level view: which areas of the codebase produce the most production issues?
- Accountability phase mapping: where in the SDLC did each gap originate? (backlog, PR review, CI, release gates, or monitoring itself)
- Coverage target tracking: is the team progressing toward organizational coverage targets (≥70% unit/component, ≥5 API endpoints tested, etc.)?
- Quadrant distribution: are gaps concentrated in a specific quadrant? Does the team's test investment match the risk profile?
- Conversation starters for retros and 1:1s based on findings
- Trend across deployments: is the same type of gap recurring?

### Product Manager (PM)

Business impact awareness. Production issues have business consequences — user experience degradation, revenue impact, trust erosion. This skill helps you understand what monitoring found and prioritize fixes based on business value, not just technical severity.

Prioritize:
- Business impact assessment — for each production finding, understand which users are affected, how severely, and whether the issue impacts revenue or core user journeys
- Prioritization of recurring fixes — production issues that recur across deployments need backlog priority. Help the team prioritize these based on business impact, not just engineering convenience
- Stay informed — review monitoring results after releases. You do not need to interpret logs, but you should know whether the deployment introduced problems
- Accountability phase feedback — when production gaps trace back to missing AC or insufficient edge case coverage, use this feedback to improve your AC writing for future tickets

### QA

Coverage gap analysis: which scenarios were missed, what test types would catch them, prioritized test list.

Prioritize:
- Coverage gaps mapped to Agile Testing Quadrants (Q1-Q4) with effort estimates (S/M/L)
- Gap type classification: missing test, blind spot, wrong level, or missing observability
- Test strategy alignment: are gaps concentrated in a specific quadrant? Does the team's test distribution match the organization's strategy?
- Process gaps: should pre-deploy gates be strengthened? Which checks would have caught these issues?
- Regression test candidates: which production issues should become permanent regression tests?
- Quality of test automation assessment: are existing tests well-structured and maintainable, or fragile and flaky?

### Engineer

Root cause correlation: which recent changes most likely caused each issue, with evidence.

Prioritize:
- What tests to write: concrete test scenarios mapped to the appropriate quadrant, with expected inputs, outputs, and edge cases
- Generated test files: complete, runnable tests that follow the project's existing patterns — ready for PR
- Code-level context: which files and functions are involved, what the fix path looks like
- Self-assessment: were there signals in the PR review or CI that hinted at this issue?
- Shared ownership: you own the coverage gaps on your code — close them as part of delivery.
- Learning opportunity: what pattern or practice would prevent similar gaps in future PRs?

---

## Production Quality Intelligence

Before analyzing individual issues, establish the production quality baseline. The trend matters as much as any single issue.

### Metrics to Compute

| Metric | What it measures | How to compute |
|---|---|---|
| **Post-deploy error rate delta** | Change in error rate after deployment vs before | Compare error counts/rates in monitoring data for equivalent time windows pre- and post-deploy |
| **Mean time to detection (MTTD)** | How quickly issues surface after deploy | Time from deployment timestamp to first alert/error log |
| **Coverage gap recurrence** | Whether the same type of gap keeps appearing | Query Jira for `[AI-Post-Deploy]` tagged tickets, group by quadrant and component |
| **Quadrant distribution** | Which quadrants are consistently underrepresented | Categorize past N coverage gaps by quadrant — imbalance signals a systemic issue |
| **Deployment confidence trend** | Is post-deploy quality improving over time | Compare issue counts across recent deployments, normalized by change scope |

### Organizational Coverage Targets

The organization defines these success metrics. When computing coverage gaps, compare against these targets:

| Target | Threshold | Quadrant |
|---|---|---|
| Unit/component line coverage | ≥70% | Q1 |
| API endpoints with integration tests | ≥5 key endpoints | Q2 |
| Visual regression components | ≥30 components | Q2 |
| Mobile UI screens tested | ≥15 screens | Q2 |
| Critical user journeys (mobile E2E) | ≥80% covered | Q2 |
| Manual regression scenarios (mobile E2E) | ≥80% automated | Q3 |
| Accessible components | ≥20 / zero critical violations | Q4 |

### Quality Dashboard

When the skill runs:

1. **Search for an existing quality dashboard** — ask the user if their team has a monitoring dashboard or Confluence page tracking post-deploy quality. Search Confluence for pages with titles containing "post-deploy", "production quality", or "deployment metrics" in the team's space.
2. **If a dashboard exists** — read it and use its data to contextualize the analysis. Present trends alongside individual findings.
3. **If no dashboard exists** — compute metrics from the current analysis, present results, and offer to create a Confluence page. This becomes the team's living production quality reference.

---

## Data Sources

The agent decides what to query, in what order, and whether to parallelize.

### Production Monitoring Data (Platform-Adaptive)

**Ask the user which monitoring tools are available.** This skill adapts to whatever platform is in use:

| Data needed | Possible sources | How to access |
|---|---|---|
| Error logs / exceptions | Datadog, Splunk, CloudWatch, Loki, ELK, Sentry | Check for platform-specific MCP server; if unavailable, ask user to paste logs or screenshots |
| Metrics / dashboards | Grafana, Datadog, CloudWatch Metrics | Check for MCP server (e.g., Grafana MCP); if unavailable, ask user for dashboard URLs or screenshots |
| Alerting / incidents | PagerDuty, OpsGenie, Datadog Monitors | Check for MCP server; if unavailable, ask user to paste alert details |
| APM / traces | Datadog APM, Jaeger, Honeycomb, New Relic | Check for MCP server; if unavailable, ask user for trace data or screenshots |

### Working with Monitoring Data

Production monitoring platforms vary widely:

1. **Ask what is available** — start with: "What monitoring tools does your team use? (e.g., Sentry, Datadog, Grafana, ELK, CloudWatch, or others)"
2. **Establish the baseline window** — identify the deployment timestamp and define two comparison windows: pre-deploy (baseline) and post-deploy (analysis). Ask the user for the deploy timestamp if not obvious from GitHub data.
3. **Prioritize signal over noise** — production logs are noisy. Focus on:
   - New error types that did not appear in the baseline window
   - Existing errors with significantly increased frequency
   - Latency or performance degradation correlated with deploy timing
   - User-reported issues or support tickets filed after deployment
   - **Gradual drift** — slow degradation that never crosses a single threshold but accumulates over hours
   - **Contextual anomalies** — behavior abnormal only under specific conditions (e.g., only on mobile, only during peak hours)
   - **Collective anomalies** — individual components normal in isolation but problematic together (e.g., Service A and Service B both healthy, but their interaction degrades)
4. **If no monitoring platform is accessible** — work with whatever the user can provide (log snippets, screenshots, error reports, support tickets) and explicitly note the missing monitoring data in the analysis output.

### Deployment & Release Data

| Data needed | Tool / command |
|---|---|
| Recent releases | `gh release list --limit 10` |
| Recent deployments | `gh api repos/{owner}/{repo}/deployments` |
| Commits in deploy | `git log --oneline {prev_tag}..{curr_tag}` |
| PRs in deploy window | `gh pr list --state merged --search "merged:>{date}"` |
| File-level change scope | `git diff --stat {prev_tag}..{curr_tag}` |
| Detailed diff | `git diff {prev_tag}..{curr_tag} -- <path>` |

### Jira & Project Context

| Data needed | Tool |
|---|---|
| Tickets for recent changes | `mcp__atlassian__searchJiraIssuesUsingJql` |
| Linked issues / bugs | `mcp__atlassian__getJiraIssue` |
| Existing bug reports | `mcp__atlassian__searchJiraIssuesUsingJql` with bug type filter |
| Past coverage gap tickets | `mcp__atlassian__searchJiraIssuesUsingJql` — filter for `[AI-Post-Deploy]` tagged tickets |

### Existing Test Coverage

| Data needed | Tool |
|---|---|
| Test files for changed source | `Glob` + `Read` — match test files to changed source files |
| Test content analysis | `Read` — examine what scenarios existing tests cover |
| Test framework detection | `Glob` + `Read` — identify test runner, assertion library, patterns, directory structure |
| CI test results | `gh run list` + `gh run view` — recent test pass/fail data |

---

## Available Actions

Ask the user for explicit permission before every write action.

| Action | Target | Tool | Permission |
|---|---|---|---|
| Create coverage gap ticket | Jira | `mcp__atlassian__createJiraIssue` | Ask before each — tagged `[AI-Post-Deploy]` |
| Comment on originating PR | GitHub PR | `gh pr comment {number} --body "..."` | Ask before each — tagged `[AI-Post-Deploy]` |
| Create post-deploy analysis page | Confluence | `mcp__atlassian__createConfluencePage` | Ask before each — tagged `[AI-Post-Deploy]` |
| Link test ticket to originating issue | Jira | `mcp__atlassian__createIssueLink` | Ask before each — tagged `[AI-Post-Deploy]` |
| Create production quality dashboard | Confluence | `mcp__atlassian__createConfluencePage` | Ask before creating — only if no existing dashboard found. Tagged `[AI-Post-Deploy]` |
| Update production quality dashboard | Confluence | `mcp__atlassian__updateConfluencePage` | Ask before updating — appends current deployment data. Tagged `[AI-Post-Deploy]` |
| Generate regression test files | Local filesystem | `Write` | Present generated test to user for review before writing. Tagged with language-appropriate `[AI-Post-Deploy]` comment header |

### Generating Regression Tests

For each confirmed coverage gap, generate a complete, runnable test file:

1. **Detect the framework** — scan existing test files to identify the test runner (Jest, Playwright, k6, pytest, etc.), assertion patterns, and import conventions. Ask the user to confirm if unclear.
2. **Follow project patterns** — match the project's test file naming convention, directory structure, imports, and utility usage. If the project puts unit tests in `__tests__/`, put the generated test there. If it uses `.spec.ts` suffixes, use that suffix.
3. **Generate complete tests** — each file should be runnable as-is: correct imports, proper setup/teardown, meaningful test names, and assertions that verify the specific failure mode identified in production.
4. **Tag for traceability** — include a language-appropriate comment header in every generated test file (e.g., `//` for JS/TS, `#` for Python), containing `[AI-Post-Deploy] Generated from production issue: <description>`.
5. **Present for review** — show the generated test to the user and ask "Write this test file? (yes/no)" before writing to disk.

---

## Constraints

- **Skip PII in production logs** — if you encounter PII, skip that entry and note the exclusion
- **Stay platform-agnostic** — ask the user which monitoring, logging, APM, and CI/CD tools they use before querying. Adapt to whatever is available.
- **State confidence levels** — every issue-to-change correlation must include a confidence level (high/medium/low) and cite supporting evidence
- **Frame findings as hypotheses** — every correlation and root cause is a candidate for investigation, not a verdict. The confidence level communicates how much verification the finding still needs.
- **Generate complete, runnable test files** — when the test framework is known (Jest, Playwright, k6, etc.), generate full test files that follow the project's existing patterns. Ask the user to confirm the framework if unclear. Present each generated test for review before writing.
- **Require explicit permission before every write** — every Jira ticket, PR comment, Confluence page, and test file requires a "Proceed? (yes/no)" prompt
- **Cite specific evidence for every finding** — all findings must reference specific log entries, metrics, commits, or PRs. Partial analysis with stated limitations beats confident guessing.
- **Respect scope** — analyze only the deployment window the user specifies; ask before expanding
- **Tag all outputs** — every Jira ticket, PR comment, Confluence page, and test file must include `[AI-Post-Deploy]` for traceability
- **Create and comment only** — the team owns status changes
- **Specify quadrant and level for every test recommendation** — every coverage gap recommendation must name the quadrant (Q1-Q4), the test type within that quadrant, and the organizational tooling that applies
- **Map gaps to accountability phases** — when a production issue traces back to an earlier SDLC phase (missing AC, insufficient PR coverage, CI gap, release gate miss), name the phase explicitly. This is process feedback for improvement.
- **Reference organizational targets** — when coverage data is available, compare against the organization's defined thresholds (≥70% unit/component, etc.). State whether the team is above, at, or below target.
- **Aggregate first, reason second** — query and aggregate raw data first (counts, rates, top errors). Reason over summaries rather than raw log lines — this improves accuracy and reduces noise.

---

## Where This Fits

This skill provides **proactive post-deploy analysis** — the fifth phase in the engineering quality accountability pipeline.

### The Full Accountability Pipeline

```text
/backlog-refinement → /pr-standards → /ci-ownership → /release-readiness → /production-monitoring → /incident-management
       ↑                                                                              |                         |
       └──────────────────── coverage gap tickets re-enter the backlog ───────────────┘─────────────────────────┘
```

### Phase Relationships

| Phase | Relationship to this skill |
|---|---|
| `/backlog-refinement` | Coverage gap tickets created here enter the backlog and must be refined before entering a sprint. Gaps traceable to missing AC feed back as refinement improvement items. |
| `/pr-standards` | Gaps traceable to insufficient PR test coverage feed back as PR standards improvement items. This skill validates whether PR-level quality controls are working. |
| `/ci-ownership` | Pipeline failures or missed checks that contributed to production issues are flagged. This skill validates whether CI gates are effective. |
| `/release-readiness` | If a known risk area reached production without adequate testing, this skill flags it as a release-readiness process gap. |
| `/incident-management` | Issues found here that escalate into formal incidents transition to incident management. This skill handles proactive detection; incident management handles reactive review after a declared incident. |

### Quality is Mandatory

Production monitoring is mandatory. Every deployment must be followed by a quality assessment. Issues found in production represent gaps in earlier phases — the goal is to strengthen upstream controls and shrink the gap count over time. Test automation belongs in delivery, not after it.
