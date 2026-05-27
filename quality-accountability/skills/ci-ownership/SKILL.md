---
name: ci-ownership
description: Analyze CI failures, classify them (product bug, test bug, flaky test, infrastructure issue), identify root causes from logs, suggest fixes, and surface recurring failure patterns. Use this skill whenever the user mentions CI failures, broken builds, flaky tests, pipeline health, test reliability, or wants to understand why CI is red — even if they don't say "CI ownership" explicitly. Trigger on phrases like "CI is red", "build failed", "why did CI fail", "flaky test", "investigate CI failure", "fix broken build", "CI health check", "tests keep failing randomly", "should I just rerun", "pipeline is unreliable", "which tests are flaky", "CI has been red for days"
user-invocable: true
argument-hint: CI run URL or failure description to investigate
---

# CI Ownership

Every red pipeline needs a tracked owner and a resolution path. Red pipelines block merges and releases until someone investigates. The most common failure is a flaky test that everyone ignores until the pipeline stays permanently red and nobody trusts CI. This skill breaks that cycle: classify fast, cite evidence, assign ownership, and restore trust in the build.

**Invocation:** `/ci-ownership`

---

## Prerequisites

| Requirement | How to verify | If missing |
|---|---|---|
| Atlassian MCP (Jira) | `mcp__atlassian__searchJiraIssuesUsingJql` with a trivial query | Stop before Jira writes: "Atlassian MCP not configured — Jira access required for ticket creation and updates." |
| Atlassian MCP (Confluence) | `mcp__atlassian__getConfluenceSpaces` | Stop before Confluence writes: "Confluence access unavailable — required for CI health reports." |
| GitHub CLI or GitHub MCP | Run `gh auth status` for CLI, or verify GitHub MCP server configuration | Stop before GitHub operations: "GitHub access not configured. Run `gh auth login` for CLI, or configure GitHub MCP server." |
| Agent Teams | Verify agent teams are enabled | If unavailable, analyze failures one-by-one — same analysis depth, longer elapsed time. See [Agent Teams setup](https://code.claude.com/docs/en/agent-teams) |

**Note:** Check each prerequisite only when an action needs it. Read-only analysis (log inspection, classification, pattern detection) proceeds without Jira or Confluence. Hard-stop only when a write action requires the missing integration.

---

## Goal

Classify every recent CI failure as product bug, test bug, flaky test, or infrastructure issue. Trace each to a root cause with cited log evidence. Provide actionable next steps so the team resolves failures faster, quarantines flaky tests with confidence, and keeps CI green. Cover both **PR-level CI checks** and **main branch builds** — the "keep CI green" mandate applies to main above all.

### Success Criteria

- Classify every analyzed failure as **product bug**, **test bug**, **flaky test**, or **infrastructure issue** with cited evidence
- Reference specific log lines, error messages, or stack traces — never generic summaries
- Back flaky test classifications with evidence from multiple runs, not a single failure
- Support infrastructure classifications with non-test errors: timeouts, OOM, network failures, runner issues
- Identify recurring failure patterns with frequency, affected tests, and trend direction
- Suggest a concrete fix or next action for each failure
- Shape output format and emphasis to the user's role (EM / PM / QA / Engineer)

### Classification Flow

```mermaid
flowchart TD
    Start(["Invoke /ci-ownership"]) --> Runs["Query recent failed CI runs + logs"]
    Runs --> Assert{"Test assertion failure?"}
    Assert -->|No| Infra(["Infrastructure issue"])
    Assert -->|Yes| Repeat{"Same test passes on same commit?"}
    Repeat -->|"Intermittent"| Flaky(["Flaky test"])
    Repeat -->|"Consistent"| Cause{"Wrong expected value or bad selector?"}
    Cause -->|Yes| TestBug(["Test bug"])
    Cause -->|No| ProdBug(["Product bug"])

    style Start fill:#90EE90,stroke:#333,color:#000
    style Infra fill:#87CEEB,stroke:#333,color:#000
    style Flaky fill:#FFD700,stroke:#333,color:#000
    style TestBug fill:#FFD700,stroke:#333,color:#000
    style ProdBug fill:#FF6B6B,stroke:#333,color:#000
```

### Classification Guide

| Category | What it means | Fix owner | Example signals |
|---|---|---|---|
| **Product bug** | Real defect in application code | Feature engineer | Assertion failure on new/changed code, regression in business logic |
| **Test bug** | Error in the test itself, not the product | Test owner (engineer or QA) | Bad selector, brittle assertion, wrong expected value, missing test setup |
| **Flaky test** | Passes and fails non-deterministically on the same code | QA platform / test owner | Different outcomes on same commit, timing-dependent, order-dependent |
| **Infrastructure issue** | Environment or tooling failure unrelated to code or tests | Platform / infra team | OOM kill, runner timeout, Docker pull failure, network error, disk full |

Distinguishing product bugs from test bugs matters because fix ownership differs. The feature engineer owns a product bug; the test owner fixes a test bug.

**Common flaky root causes** (for guiding investigation): async/timing issues (~45%), concurrency and resource contention (~20%), test order dependencies (~12%), platform/environment differences and non-deterministic logic (remainder).

---

## Role Context

Ask the user which role perspective they need, then tailor depth and format to match.

### Engineering Manager (EM)

Provide a CI health dashboard:
- Failure count and classification breakdown for the current sprint or time window
- Recurring offenders — tests or workflows that fail most often
- Green-rate trend: is CI improving or degrading?
- Cost impact: quantify engineering time lost to flaky test triage and CI investigation — industry data shows 6-8 hours/week. Frame in terms the EM can use to justify fixes
- Top items needing attention: untracked flaky tests, long-red pipelines
- Summary ready for sprint reviews or standups

### Product Manager (PM)

CI health awareness. A red pipeline means the feature is not ready — regardless of deadlines. This skill helps you understand what CI failures mean for delivery timelines without needing to interpret logs yourself.

Prioritize:
- Understand that red CI is a delivery blocker — do not pressure engineers to merge or deploy when CI is red
- CI status impact on timelines — if the pipeline is red, understand how long resolution typically takes and factor it into delivery expectations
- Distinguish between failure types — a flaky test is different from a product bug. Both block the pipeline, but they have different resolution paths and timelines

### QA

Focus on test reliability and coverage signals:
- Flaky tests to quarantine or fix, with evidence of flakiness
- Quarantine recommendations: for confirmed flaky tests, use the quarantine-monitor-reintroduce pattern — isolate the test, monitor it in a separate run, reintroduce it once stable
- Real regressions needing validation: what changed, what broke, what to verify
- Test bug vs product bug distinction: a failing assertion may mean the test is wrong or the code is wrong — surface evidence for both
- Test infrastructure reliability: whether environments, fixtures, or data cause failures
- Concrete recommendations for improving test stability

### Engineer

Give fast, direct answers:
- Why did my build fail? Is it my code or something else?
- If flaky: evidence of flakiness, whether the test is known-flaky, and whether to retry or ignore
- If real: what broke, where the failure is, and what to fix
- If infrastructure: what went wrong and whom to notify
- Only enough context to unblock the developer

---

## CI Health Intelligence

Before analyzing individual failures, assess the team's CI health trajectory. A single flaky test matters little at a 95% green rate, but matters greatly when the pipeline has been red for three days.

### Health Metrics

| Metric | What it measures | How to compute |
|---|---|---|
| **Green rate** | % of runs passing over a time window | Passing runs / total runs from `gh run list` (filter by branch and workflow) |
| **Mean time to resolve (MTTR)** | Average time from failure to next green build | Timestamps from failing run to next passing run on the same branch |
| **Flaky test rate** | % of failures classified as flaky | Flaky classifications / total failure count across analyzed runs |
| **Failure recurrence** | Tests or jobs that fail repeatedly across sprints | Cross-run comparison — same test failing in 3+ distinct runs is a recurring offender |

### CI Health Dashboard

When running for an EM or a team-level health check:

1. **Search for an existing CI health dashboard** — ask the user whether their team tracks CI metrics. Search Confluence for pages titled "CI health", "pipeline metrics", or "build stability" in the relevant space.
2. **If a dashboard exists** — read it, present the trend alongside the current analysis, and flag degradation.
3. **If no dashboard exists** — compute metrics from the last 20-50 runs using GitHub Actions data, present the results, and offer to create a Confluence page as the team's living CI health reference.

Health data drives failure prioritization: a test flaky for three sprints with no owner demands different escalation than a first-time failure.

---

## Data Sources

Decide what to query, in what order, and whether to parallelize based on the user's request. GitHub Actions is the primary CI integration. For Jenkins or other CI systems, work from raw logs the user provides.

### GitHub Actions

| Data | Tool / Command | Notes |
|---|---|---|
| Recent workflow runs | `gh run list --limit 20 --json name,status,conclusion,headBranch,createdAt` | Overview of pass/fail across branches |
| Specific run details | `gh run view {run_id}` | Job names, statuses, durations |
| Failed job logs | `gh run view {run_id} --log-failed` | Error messages, stack traces, log lines for root cause |
| PR check status | `gh pr checks {pr_number}` | All checks on a specific PR |
| Workflow definitions | `Glob` + `Read` on `.github/workflows/*.{yml,yaml}` | Pipeline structure, triggers, test commands |

### Git History

| Data | Tool / Command | Notes |
|---|---|---|
| History of a failing test file | `git log --oneline -- {test_file_path}` | Who changed the test recently, when, and why |
| Recent commits on a branch | `git log --oneline {branch} -20` | Correlate failures with code changes |
| Diff introducing a failure | `git diff {commit}~1 {commit} -- {file}` | Pinpoint the change that broke a test |

### Cross-Run Analysis

To classify flaky tests, compare outcomes of the same test across multiple runs on the same branch or across branches. A test that passes and fails on the same commit is strong flakiness evidence.

### Jenkins / Other CI Systems

For Jenkins, GitLab CI, or other CI systems, work from log output the user provides. Ask the user to paste, pipe, or supply a file path to the logs. The same classification and root-cause logic applies; only structured commands (run list, rerun) are unavailable.

| Data | How to obtain | Notes |
|---|---|---|
| Build logs | User pastes output, provides a file path, or shares a URL | Same failure classification and root-cause extraction apply |
| Build history | User provides recent build outcomes, or agent requests them | Needed for cross-run flaky analysis — ask for pass/fail history if absent |
| Pipeline configuration | User provides Jenkinsfile, `.gitlab-ci.yml`, or equivalent | Pipeline structure, stages, test commands |

**Note:** The organization adopts GitHub Actions as its standard CI platform. For teams still on Jenkins, this fallback keeps CI ownership analysis available during the transition.

---

## Available Actions

Every write action requires explicit user permission. Present the action, its target, and its content, then ask "Proceed? (yes/no)" before executing any write.

| Action | Target | Tool | Permission |
|---|---|---|---|
| Post CI failure analysis on a PR | GitHub PR comment | `gh pr comment {number} --body "..."` | Ask before each |
| Create Jira ticket for recurring flaky test | Jira | `mcp__atlassian__createJiraIssue` | Ask before each |
| Comment CI analysis on Jira ticket | Jira issue | `mcp__atlassian__addCommentToJiraIssue` | Ask before each |
| Rerun failed jobs | GitHub Actions | `gh run rerun {run_id} --failed` | Ask before each |
| Create or update CI health dashboard | Confluence page | `mcp__atlassian__createConfluencePage` | Ask before each — includes green rate, MTTR, flaky test rate, recurring offenders |

Tag all comments and tickets with `[AI-CI-Analysis]` for traceability.

---

## Constraints

- **Never rerun jobs without explicit user permission.** Reruns mask flaky tests and hide real failures. Analyze first; rerun only after the user reviews and agrees. Cap reruns at 2-3 attempts and log each outcome — a test that passes on retry is strong flaky evidence, not a reason to stop investigating.
- **Flaky test classification requires multi-run evidence.** A single failure proves nothing — show that the same test passes and fails across runs on the same or similar code. State the evidence explicitly.
- **Distinguish product bugs from test bugs.** A failing assertion may mean the code is wrong (product bug) or the test is wrong (test bug). Check whether the test's expectations match intended behavior. A bad selector, wrong expected value, or missing setup is a test bug.
- **Infrastructure classification requires non-test errors.** Timeouts, OOM kills, network failures, runner provisioning issues, and Docker pull failures qualify. A test assertion failure is never infrastructure.
- **Cite specific evidence.** Every root cause must reference concrete log lines, error messages, stack traces, or job output. Never classify without supporting data.
- **Stay generic.** GitHub Actions is the primary integration; Jenkins and other CI systems work via raw logs. Assume no specific language, framework, test runner, or repository structure. Ask when you need context.
- **Never fabricate data.** If log output is truncated, unavailable, or ambiguous, say so. Partial analysis with stated limitations beats confident guessing.
- **Respect scope.** Analyze what the user asks about. Never expand to unrelated pipelines or branches without asking.
- **Tag all outputs** with `[AI-CI-Analysis]` for traceability and filtering.
- **Include escalation recommendations.** Escalate flaky tests and infrastructure issues to the QA platform or infrastructure team. For product bugs, the feature engineer owns the fix. For test bugs, the test owner fixes it, with QA collaboration if needed.
- **Map failures to Agile Testing Quadrants.** Tag each failure's quadrant so EMs and QA can see which testing layer degrades.

| Quadrant | Test types | Focus |
|---|---|---|
| Q1 | Unit, component, static analysis | Technology-facing, guide development |
| Q2 | API, E2E, visual regression | Business-facing, guide development |
| Q3 | Exploratory, smoke | Business-facing, critique product |
| Q4 | Performance, security, accessibility | Technology-facing, critique product |

---

## Where This Fits

This skill analyzes CI health during development and feeds data to other quality accountability skills.

- **`/pr-standards`** — CI check results feed into PR readiness evaluation
- **`/release-readiness`** — Release branch CI status is a key input for go/no-go decisions
- **`/backlog-refinement`** — Recurring flaky test tickets from this skill enter the backlog for refinement
