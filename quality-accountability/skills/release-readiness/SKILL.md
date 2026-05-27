---
name: release-readiness
description: Use when assessing whether a release candidate is ready to ship — evaluates test coverage, failing tests, high-risk areas, unresolved blockers, and provides a risk-scored recommendation (Auto-Approve / Review / Block) with evidence. Also use for daily lightweight release health checks before standup. Trigger phrases — "are we ready to release", "release assessment", "go/no-go", "release candidate check", "regression test scope", "release blocker check", "daily release check", "morning check", "release status", "how are we looking for release", "what are the risks in this release", "can we ship this", "deploy check", "pre-deploy assessment", "should we roll this out". Use this skill proactively whenever the user mentions releases, shipping, go/no-go decisions, deployment checks, or release blockers — even if they don't explicitly say "release readiness"
user-invocable: true
argument-hint: Release version, branch, or service name to assess
---

# Release Readiness

Assesses whether a release candidate has sufficient test coverage, the team has resolved all failing tests, tests adequately cover high-risk areas, and no quality issues block the release. Produces a risk-scored recommendation (Auto-Approve / Review / Block) backed by evidence from git history, CI status, and Jira.

**Invocation:** `/release-readiness`

---

## Prerequisites

| Requirement | How to verify | If missing |
|---|---|---|
| Atlassian MCP (Jira) | `mcp__atlassian__searchJiraIssuesUsingJql` trivial query | Stop: "Atlassian MCP not configured — Jira access required" |
| Atlassian MCP (Confluence) | `mcp__atlassian__getConfluenceSpaces` | Warn: "Confluence unavailable — Confluence sections will be skipped" and continue |
| GitHub CLI or GitHub MCP | Run `gh auth status` for CLI, or verify GitHub MCP server is configured | Stop: "Run `gh auth login` or configure GitHub MCP" |
| Agent Teams | Verify agent teams are enabled | If unavailable, run queries sequentially — same analysis depth, longer elapsed time. See [Agent Teams setup](https://code.claude.com/docs/en/agent-teams) |

---

## Goal

Give stakeholders a clear, evidence-based release recommendation — covering change scope, risk profile, test coverage, CI health, and blocking issues.

### Decision Flow

```mermaid
flowchart TD
    Start(["Invoke /release-readiness"]) --> Mode{"Assessment mode?"}
    Mode -->|"--daily"| Daily["Lightweight check"]
    Mode -->|Default| Full["Full analysis"]
    Daily --> Score
    Full --> Score
    Score["Compute risk score"]
    Score --> Tier{"Risk tier?"}
    Tier -->|"0–30"| Auto(["Auto-Approve"])
    Tier -->|"31–70"| Review(["Review"])
    Tier -->|"71–100"| Block(["Block"])

    style Start fill:#90EE90,stroke:#333,color:#000
    style Auto fill:#90EE90,stroke:#333,color:#000
    style Review fill:#FFD700,stroke:#333,color:#000
    style Block fill:#FF6B6B,stroke:#333,color:#000
```

### Output Model

A three-tier model reduces decision fatigue and clarifies escalation.

| Tier | Risk Score | Meaning | Action |
|---|---|---|---|
| **Auto-Approve** | 0–30 | Low risk — routine changes with adequate coverage | Deploy using standard process |
| **Review** | 31–70 | Medium risk — notable changes or coverage gaps that need human judgment | Recommend review by QA or EM before proceeding |
| **Block** | 71–100 | High risk — failing tests, unresolved blockers, or critical coverage gaps | Resolve blocking issues before release |

The agent computes the risk score from diff size, file churn frequency, test coverage ratio, open blocker count, CI pass rate, and business criticality weighting (when provided), then explains which factors drove it.

**Scoring anchors** (to calibrate consistent output):
- 15 commits, all tests green, no open blockers, coverage above thresholds → **~15 (Auto-Approve)**
- 80 commits, 2 open blockers (non-critical), coverage at 65% (below 70% threshold), CI green → **~50 (Review)**
- 120 commits touching high-churn files, 1 unresolved Critical blocker, CI red, coverage gaps in checkout flow → **~85 (Block)**

The agent classifies every finding as **BLOCKING** (must resolve before release) or **ADVISORY** (accepted risk). Blocking findings: critical test failures, unresolved Blocker/Critical Jira issues, CI red on the release branch, security scan failures (Quadrant 4). Advisory findings: partial coverage (above zero but below threshold), flaky tests, minor Jira issues, cosmetic regressions.

### Assessment Modes

The skill operates in two modes: daily operational checks and formal release gates.

**Daily Check (lightweight):**
- Trigger: `/release-readiness --daily` or natural language ("daily check", "morning check", "release status")
- Scope: delta since yesterday by default. If the agent finds a prior `[AI-Release-Readiness-Daily]` Jira comment with a timestamp, use that as the baseline instead
- Checks:
  - New commits since last check — count, authors, files touching high-churn areas
  - CI status on the release candidate branch — pass/fail only, no deep log analysis
  - New or changed Jira blockers — Blocker/Critical with `status != Done AND (created >= "{last_check_date}" OR updated >= "{last_check_date}")` for the fix version
  - Engineering Quality Responsibilities: CI Ownership and Release Readiness rows only (see checklist below)
- Output: one-paragraph risk summary suitable for standup or Slack — "X new commits touching Y high-risk files, CI is green/red, Z open blockers"
- Optional action: post as Jira comment tagged `[AI-Release-Readiness-Daily]` on a tracking ticket

**Full Assessment (default):**
- Trigger: `/release-readiness` with no flag, or explicit `--full`
- Runs the complete analysis described in this skill — all sections, all data sources, all quadrants

### Agile Testing Quadrants

Map coverage gaps and regression areas to the four testing quadrants. These default thresholds come from the organization's B2C Test Strategy. Present the defaults in a single confirmation prompt — "I'll use these thresholds unless you say otherwise: [table]. OK?" — rather than asking about each threshold individually.

| Quadrant | Focus | Test Types | Release Gate (default threshold) |
|---|---|---|---|
| Q1 — Technology-facing, supporting the team | Fast developer feedback | Unit tests, component tests, static analysis | Line coverage meets project threshold (default: 70%) |
| Q2 — Business-facing, supporting the team | Functional verification | API tests, E2E tests, visual regression | Critical user journeys covered (default: 80%) |
| Q3 — Business-facing, critiquing the product | Exploratory validation | Exploratory testing, manual regression | Manual regression pass documented or waived with justification |
| Q4 — Technology-facing, critiquing the product | Non-functional requirements | Performance, security, accessibility, load | No unresolved P1/P2 findings from latest scan |

### Engineering Quality Responsibilities

The agent evaluates every release candidate against these five responsibilities. Each maps to a queryable data source. Present results as a pass/warn/fail matrix.

| Responsibility | What to check | Data source |
|---|---|---|
| Test Ownership | Every merged PR in the release scope included appropriate tests | Git diff: ratio of test file changes to source file changes |
| Backlog Refinement | Tickets in the release had test automation explicitly scoped in AC | Jira: AC fields of tickets in the fix version |
| PR Standards | Merged PRs passed review with coverage checks | GitHub: PR review status and CI check results |
| CI Ownership | CI was green before merge; no tests left disabled or skipped | GitHub: `gh run list` on release branch |
| Release Readiness | No failing tests at time of assessment | GitHub: current CI status on release candidate ref |

In daily check mode, the agent evaluates only CI Ownership and Release Readiness — the others require full diff analysis.

### Deployment Strategy Recommendation

Recommend not just whether to ship but how. Include this section only when the team's deployment infrastructure is known (from user input, Confluence docs, or prior conversation context). If unknown, skip with a note.

| Risk Tier | Recommended Strategy |
|---|---|
| Auto-Approve (0–30) | Full deployment using standard process |
| Review (31–70) | Canary deployment with automated rollback, or feature-flagged rollout with limited exposure (if available) |
| Block (71–100) | Resolve blocking issues first — do not deploy |

### Rollback Readiness

Every full assessment checks for evidence that the team can safely roll back the release:

- Check the diff for migration files and flag any that lack a corresponding down/rollback migration
- Check for feature flag usage gating new functionality (grep for flag patterns in changed files)
- Search Confluence for a rollback runbook or procedure
- Check whether the deployment process supports redeploying the previous release

Flag each missing or unclear safeguard as ADVISORY. Flag irreversible migrations without a feature flag as ADVISORY requiring human review — the agent lacks the domain knowledge to distinguish safe from unsafe irreversible schema changes.

### Release Trend Analysis

When historical data is available from the Release Health Dashboard or git tags, compare the current release against the trailing 3–5 releases. Require at least 3 prior releases to compute a trajectory — with fewer, skip this section and note the data gap. Flag regressions:

- **Scope trend:** commit count, file count, author count — flag significant deviations from recent releases
- **Quality trend:** bug injection rate, blocker count, CI pass rate — report whether quality is improving, stable, or degrading
- **Quality trajectory:** summarize as trending toward improvement / stable / trending toward degradation

### Success Criteria

- Map the full change scope between the two git refs (files changed, commits enumerated)
- Identify high-risk areas using both code churn frequency and business criticality
- Identify relevant regression test areas from the change scope
- Evaluate CI pipeline status on the release branch and account for all failures
- Surface unresolved bugs and blockers from Jira for the release version
- Produce a three-tier recommendation (Auto-Approve / Review / Block) with a composite risk score and specific supporting evidence
- Classify every finding as BLOCKING or ADVISORY
- Report coverage gaps and missing data sources explicitly
- Map changed areas to Agile Testing Quadrants (Q1-Q4) with per-quadrant coverage status
- Evaluate Engineering Quality Responsibilities as pass/warn/fail per item
- Recommend a deployment strategy based on the risk tier
- Assess rollback readiness — flag irreversible changes and missing safeguards
- Compare release metrics against trailing releases; report the quality trajectory
- If the user provides a business criticality source, score risk on both churn frequency and criticality weighting
- Produce daily check summaries concise enough for standup or async communication

---

## Role Context

Infer the user's role from context when possible (e.g., "are we good to ship?" suggests EM; "does this release match what we agreed?" suggests PM; "what are the coverage gaps?" suggests QA) and confirm: **"I'll tailor this for an EM perspective — correct?"** If the role is unclear, ask: **"What is your role? (EM / PM / QA / Engineer)"**

### Engineering Manager (EM)

Focus on the release decision. Present:
- Risk score and tier (Auto-Approve / Review / Block) with justification
- BLOCKING findings — what must be resolved before release
- ADVISORY findings — known risks the team can accept
- Deployment strategy recommendation (full / canary / feature-flagged)
- Rollback readiness status
- Engineering Quality Responsibilities matrix — pass/warn/fail per item
- Quality trajectory against recent releases (from Release Health Dashboard when available)

### Product Manager (PM)

Release scope validation. Does the release deliver what was agreed in the acceptance criteria? This is the PM's checkpoint to confirm that scope, quality, and readiness align before the team commits to shipping.

Prioritize:
- Scope confirmation — does the delivered scope match the acceptance criteria for every ticket in this release? Flag tickets where AC were partially delivered or de-scoped without explicit agreement
- Go/no-go participation — review the risk score, BLOCKING findings, and ADVISORY findings. Do not push for release if Engineers or QA have flagged unresolved quality issues
- Regression testing time — confirm that sprint planning accounted for regression testing. If regression was squeezed or skipped, flag it as a release risk
- Quality over deadlines — respect quality flags from Engineers and QA. A delayed release is better than a broken release that generates incidents and rework
- Business impact assessment — for ADVISORY findings, help the team assess whether the accepted risk is appropriate from a product perspective

### QA

Focus on test strategy alignment with the Agile Testing Quadrants. Present:
- **Q1 coverage assessment:** Unit/component test coverage for changed files. Are high-churn files below the project threshold? Which modules have zero Q1 coverage?
- **Q2 coverage assessment:** API and E2E test coverage for changed business flows. Which critical user journeys are affected by this release and what is their current automation status?
- **Q3 regression scope:** Based on the change scope, which areas need exploratory or manual regression testing? Prioritize by risk (churn × criticality)
- **Q4 scan results:** Are there unresolved findings from performance, security, or accessibility scans on the release candidate?
- **Failing and flaky tests:** Classify failing tests on the release branch — real failures vs flaky vs infrastructure. Cross-reference with `/ci-ownership` data if available
- **Coverage gap matrix:** For each changed area, show which quadrants have coverage and which do not — present as a table, not prose
- **Manual regression reduction:** If the project targets reduction in manual testing time (Q3), flag areas where automation could replace manual regression in this release

### Engineer

Focus on personal accountability. Present:
- Whether your changes have adequate test coverage
- Failing tests that may be your responsibility (based on commit authorship)
- Risks your changes introduce — what could break downstream
- Any open bugs linked to your commits or changed files

---

## Data Sources

The agent queries these data sources in whatever order and parallelism it chooses:

### Git

| Data | Command |
|---|---|
| Commits in release scope | `git log --oneline {previous_release}..{release_candidate_branch}` |
| Files changed | `git diff --stat {previous_release}..{release_candidate_branch}` |
| Full diff | `git diff {previous_release}..{release_candidate_branch}` |
| Code churn (file frequency) | `git log --format=format: --name-only {previous_release}..{release_candidate_branch}` — count occurrences per file |
| Authors in scope | `git log --format='%aN' {previous_release}..{release_candidate_branch}` |

### Jira (Atlassian MCP)

| Data | Tool |
|---|---|
| Open bugs for release version | `mcp__atlassian__searchJiraIssuesUsingJql` — `project = "{project_key}" AND fixVersion = "{version}" AND issuetype = Bug AND status != Done` |
| All tickets in release | `mcp__atlassian__searchJiraIssuesUsingJql` — `project = "{project_key}" AND fixVersion = "{version}"` |
| Ticket details and acceptance criteria | `mcp__atlassian__getJiraIssue` |
| Unresolved blockers | `mcp__atlassian__searchJiraIssuesUsingJql` — `project = "{project_key}" AND fixVersion = "{version}" AND priority in (Blocker, Critical) AND status != Done` |
| Bugs created during release cycle | `mcp__atlassian__searchJiraIssuesUsingJql` — `project = "{project_key}" AND fixVersion = "{version}" AND issuetype = Bug AND created >= "{branch_cut_date}"` |

### GitHub

| Data | Tool |
|---|---|
| CI status on release branch | `gh run list --branch {release_candidate_branch}` (branch refs only — tags not supported) |
| Failed workflow details | `gh run view {run_id}` |
| Failed job logs | `gh run view {run_id} --log-failed` |

### Confluence (Atlassian MCP)

| Data | Tool |
|---|---|
| Release notes / docs | `mcp__atlassian__searchConfluenceUsingCql` — `text ~ "{version}" AND type = "page"` |
| Test strategy docs | `mcp__atlassian__searchConfluenceUsingCql` — `title ~ "test plan" OR title ~ "release"` |
| Release health dashboard | `mcp__atlassian__searchConfluenceUsingCql` — `title ~ "release readiness" OR title ~ "release health" OR title ~ "{version}"` |

---

## Release Health Intelligence

The agent quantifies release health before producing the final assessment. This mirrors `/backlog-refinement`'s Team Velocity Intelligence but focuses on release-level health rather than sprint capacity.

### Release Metrics

| Metric | What it measures | How to compute |
|---|---|---|
| Release scope (commits) | Volume of change in this release | `git log --oneline {previous_release}..{release_candidate_branch} \| wc -l` |
| Release scope (files) | Breadth of change | `git diff --stat {previous_release}..{release_candidate_branch}` — file count |
| Author count | How many contributors touched this release | `git log --format='%aN' {previous_release}..{release_candidate_branch} \| sort -u \| wc -l` |
| Churn concentration | Whether risk is spread or concentrated | Top 5 most-changed files and their change frequency |
| Bug injection rate | New bugs found during the release cycle | Jira: bugs created after release branch cut date with fixVersion |
| Blocker resolution velocity | How fast blockers are being closed | Jira: average days from creation to resolution for blockers in fixVersion |

### Release Health Dashboard

When the skill runs, it should:

1. **Search for an existing release dashboard** — ask the user whether their team tracks release health on Confluence, then search the relevant space for pages titled "release readiness", "release health", or the version string.
2. **If a dashboard exists** — read it and use historical data (previous release assessments) to provide trend context. "This release has 40% more commits than the last release but the same number of blockers."
3. **If no dashboard exists** — compute the metrics above, present the results to the user, and offer to create a Confluence page. This page becomes the living release health reference.
4. **For daily checks** — offer to append a dated entry to the existing dashboard page, building a daily log of release health progression.

---

## Inputs

Ask the user for the following before starting the assessment:

| Input | Description | Example |
|---|---|---|
| Previous release ref | Git tag or branch of the last release | `v2.3.0`, `release/2.3.0` |
| Release candidate ref | Branch of the release candidate (tags not supported — `gh run list` requires a branch) | `release/2.4.0`, `release/2.4.0-rc1` |
| Jira fix version | The fixVersion string used in Jira for this release | `2.4.0` |
| Jira project key | The Jira project to query | `ENC`, `PROJ` |
| Role | EM / PM / QA / Engineer | — |
| Business criticality source (optional) | Confluence page, Jira component, or inline list ranking business areas by criticality — used for risk scoring | Confluence page ID, or inline: `"checkout=critical, search=high, admin=low"` |

If the user provides only two git refs, infer the Jira version from the ref name and ask to confirm. If the user provides a Jira version, use it directly.

Without a business criticality source, the agent uses code churn frequency as the sole risk dimension and discloses this limitation.

---

## Available Actions

The agent requests explicit user permission before executing any write action.

| Action | Target | Tool | Permission |
|---|---|---|---|
| Create release readiness report | Confluence | `mcp__atlassian__createConfluencePage` | "Create Confluence readiness report? (yes/no)" |
| Update existing readiness report | Confluence | `mcp__atlassian__updateConfluencePage` | "Update existing readiness page? (yes/no)" |
| Create release health dashboard | Confluence | `mcp__atlassian__createConfluencePage` | "Create release health page? (yes/no)" |
| Append daily check entry | Confluence | `mcp__atlassian__updateConfluencePage` | "Append daily entry to release dashboard? (yes/no)" |
| Comment on blocking tickets | Jira | `mcp__atlassian__addCommentToJiraIssue` | "Comment on {ticket} with release blocker note? (yes/no)" |
| Add release-risk labels to tickets | Jira | `mcp__atlassian__editJiraIssue` | "Add label `release-risk` to {ticket}? (yes/no)" |

All comments are tagged `[AI-Release-Readiness]` for full assessments or `[AI-Release-Readiness-Daily]` for daily checks.

---

## Where This Fits

This skill assesses release readiness at the end of the development cycle. It builds on data from:

- `/ci-ownership` — CI health of the release branch
- `/pr-standards` — coverage data from merged PRs
- `/backlog-refinement` — whether tickets had properly scoped acceptance criteria

Post-release, `/production-monitoring` picks up to watch for issues.

---

## Constraints

- **Only label and comment on tickets** — leave status and transitions untouched
- **Back every claim with evidence** — reference a specific commit, file, ticket, or CI run for every risk score and finding classification
- **Score risk on two dimensions:** code churn frequency (quantitative) and business area criticality (qualitative — from user input, Confluence docs, or the business criticality source in Inputs)
- **Verify test coverage with data** — if coverage data is unavailable, state the gap explicitly
- **Stay generic across repositories** — accept any two git refs as release scope; make no repo-specific assumptions
- **Tag all AI-generated comments** `[AI-Release-Readiness]` or `[AI-Release-Readiness-Daily]`
- **Report only verified data** — if a data source is unavailable or returns no results, say so
- **Stay within scope** — ask the user before expanding the assessment beyond the provided refs
- **Ask before every write** — "Proceed? (yes/no)" before each write action
- **Use the Agile Testing Quadrants (Q1-Q4) consistently** when mapping coverage and regression areas across all role outputs
