---
name: incident-management
description: Use for incident review, post-mortem, blameless retrospective, root cause analysis (RCA), "what caused the incident", incident coverage gaps, or "why did this reach production" — correlates logs, test history, CI data, and code changes to identify coverage gaps, generate test scenarios, and track improvements back to the incident. Use this skill whenever an incident, outage, retro, or production failure is mentioned, even if the user doesn't explicitly say "incident review"
user-invocable: true
argument-hint: Incident ID, Jira ticket, or description of the production failure
---

# Incident Management & Incident Review

**REACTIVE** — formal incident review and root-cause analysis after an incident has been declared. This skill supports quality accountability across the SDLC, aligned with the organization's Quality Accountability Model — specifically the AI Support responsibilities for CI failure diagnosis, coverage gap identification, and test scenario generation.

Assists root-cause analysis during incident reviews by correlating logs, test history, CI data, and code changes around the incident timeline. Identifies test coverage gaps that allowed the incident to reach production, generates test scenarios to close those gaps, and tracks improvements linked to the incident.

> **When to use this vs. `/production-monitoring`:** Use `/incident-management` for formal incident review and root-cause analysis after an incident has been declared. For routine post-deploy monitoring and early detection, use `/production-monitoring`.

**Invocation:** `/incident-management`

## Getting Started

Ask the user for:
1. **Incident identifier** — Jira ticket key, date/time window, or a description of the failure
2. **Severity** — SEV1/SEV2/SEV3 (determines investigation depth: SEV1 gets full analysis; SEV3 may need only a focused coverage check)
3. **Role perspective** — EM, PM, QA, or Engineer (determines output depth and focus)
4. **Scope** — which services, repos, or components to investigate (unless the ticket specifies them)

---

## Prerequisites

| Requirement | How to verify | If missing |
|---|---|---|
| Atlassian MCP (Jira) | `mcp__atlassian__searchJiraIssuesUsingJql` trivial query | Stop: "Atlassian MCP not configured — Jira access is required" |
| Atlassian MCP (Confluence) | `mcp__atlassian__getConfluenceSpaces` | Stop: "Confluence access unavailable — needed for post-mortem pages" |
| GitHub CLI or GitHub MCP | Run `gh auth status` for CLI, or verify GitHub MCP server is configured | Stop: "GitHub access is required — authenticate via `gh auth login` or configure GitHub MCP" |
| Agent Teams | Verify agent teams are enabled in your Claude Code configuration | If unavailable, run analysis sequentially — same depth, longer elapsed time. See [Agent Teams setup](https://code.claude.com/docs/en/agent-teams) |

---

## Goal

### Investigation Flow

```mermaid
flowchart TD
    Start(["Invoke /incident-management"]) --> Sev{"Severity?"}
    Sev -->|SEV1| Full["Full analysis"]
    Sev -->|"SEV2/3"| Focused["Focused check"]
    Full --> RCA["Build RCA hypothesis"]
    Focused --> RCA
    RCA --> Posture{"Test existed for this scenario?"}
    Posture -->|No| Missing["Missing test"]
    Posture -->|"Yes but missed it"| Blind["Blind spot"]
    Missing --> Contract{"Contract gap at service boundary?"}
    Blind --> Contract
    Contract --> Track["Generate tests + create Jira tickets"]

    style Start fill:#90EE90,stroke:#333,color:#000
    style Missing fill:#FF6B6B,stroke:#333,color:#000
    style Blind fill:#FFD700,stroke:#333,color:#000
    style Track fill:#87CEEB,stroke:#333,color:#000
```

Given a production incident (Jira ticket key, date range, or description), produce an incident review that:

1. Establishes a **root-cause hypothesis** supported by evidence from logs, CI history, code changes, and merged PRs
2. Determines the **test coverage posture** — whether no test covered the incident scenario ("missing test") or an existing test missed the specific case ("blind spot")
3. Identifies whether a **missing contract test or integration test** at a service boundary contributed to the incident
4. Generates **concrete test scenarios** at the appropriate test level to close each identified gap
5. Ensures all improvements are **tracked** as Jira tickets linked to the incident, typed by action category (prevent, mitigate, detect, or repair)

**Example hypothesis format:**
> **Root cause (medium confidence):** The cart total calculation used cached inventory prices instead of live prices after the pricing service migrated to v2 endpoints (PR #1847, merged 2026-03-10). The existing unit test for `calculateTotal()` mocked the pricing API and missed the v1→v2 response format change. — Sources: Jira INC-412, CI run #8891 (failed price validation), git blame on `cart-service/pricing.ts`

### Success Criteria

- Root-cause hypothesis is stated with supporting evidence and an explicit confidence level
- Every identified coverage gap is classified as "missing test" or "blind spot in existing test"
- Contract and integration test gaps at service boundaries are explicitly evaluated
- Test scenarios include the recommended test level (unit, integration, contract, E2E) with rationale
- Each test improvement has a tracked Jira ticket linked to the incident
- The review is tailored to the requesting role (EM, PM, QA, or Engineer)
- No individual blame is assigned — findings focus on process, coverage, and system gaps

### Agile Testing Quadrants

When identifying coverage gaps and recommending test improvements, map each to the appropriate quadrant. This ensures the team invests in the test type each gap demands.

| Quadrant | Focus | Test Types | Incident Review Focus |
|---|---|---|---|
| Q1 — Technology-facing, support the team | Fast developer feedback | Unit, component, static analysis | Missing unit/component tests for the code path that failed |
| Q2 — Business-facing, support the team | Functional verification | API, E2E, contract, integration tests | Missing contract or integration tests at service boundaries |
| Q3 — Business-facing, critique the product | Exploratory validation | Exploratory, smoke, manual regression | Scenarios that only surface through exploratory or real-world testing |
| Q4 — Technology-facing, critique the product | Non-functional requirements | Performance, security, accessibility | Load/security/resilience gaps that contributed to the incident |

---

## Role Context

Ask the user which role perspective they need. Tailor the output accordingly.

### Engineering Manager (EM)

Deliver a structured incident review summary:

- **Root cause** — concise statement of what happened and why
- **What we missed** — coverage gaps that allowed the issue to reach production
- **Systemic patterns** — similarities to past incidents (by component, label, or failure mode); flag if a prior incident generated action items that were never completed
- **Action items with owners** — each improvement mapped to a responsible team or individual (never framed as blame)
- **Impact quantification** — % of users affected, latency/error-rate change, revenue impact estimate (with confidence range if uncertain)
- **Timeline with MTTR decomposition** — key events from detection to resolution, broken into detection time, assembly time, investigation time, and mitigation time to identify which phase failed

### Product Manager (PM)

Incident review participation. Understand what happened, why it reached production, and what the business impact was. Ensure follow-up tasks are captured in the backlog and prioritized — not buried.

Prioritize:
- Business impact understanding — how many users were affected, what was the revenue impact, and how did this affect customer trust or experience?
- Root cause awareness — understand the root-cause hypothesis at a business level. You do not need to read stack traces, but you should know whether the incident was caused by a requirements gap, a missed edge case, or a technical failure
- Follow-up task prioritization — ensure improvement tickets (test coverage, process changes) created from the incident review are prioritized in the backlog, not deferred indefinitely
- AC quality feedback — if the incident traces back to missing or vague acceptance criteria, treat this as a direct input for improving how you write AC going forward
- Attend incident reviews — your presence ensures the business perspective is represented and follow-up tasks get appropriate priority

### QA

Deliver a coverage gap analysis:

- **Coverage gaps mapped to Agile Testing Quadrants** — classify each gap by quadrant (see table above) with effort estimate
- **Prioritized test list** with effort estimates (S/M/L) and recommended test level
- **Existing test assessment** — which tests existed, what they covered, and why they missed this case
- **Contract/integration test analysis** — service boundaries involved, API contracts affected, downstream dependencies impacted
- **Regression risk** — areas where similar gaps may exist

### Engineer

Deliver actionable technical findings:

- **What specifically failed** — the code path, service interaction, or data condition that triggered the incident
- **Which code changes introduced the issue** — PRs, commits, and diffs
- **PR standards assessment** — whether the introducing PR met expected standards (tests included, coverage maintained, review completed) and what process gap let the issue through
- **What tests to write** — specific scenarios with inputs, expected behavior, and affected code paths
- **Existing test blind spots** — tests that should have caught this but didn't, and why
- **Whether a contract or integration test gap contributed** — which service boundary lacked coverage

---

## Data Sources

The agent decides what to query, in what order, and whether to parallelize, based on the incident context.

### Incident Details

| Data | Tool | Notes |
|---|---|---|
| Incident ticket details + timeline | `mcp__atlassian__getJiraIssue` | Expand: changelog, renderedFields for full history |
| Related past incidents | `mcp__atlassian__searchJiraIssuesUsingJql` | Search by component, label, or similar summary |

### Post-Mortem & Documentation

| Data | Tool | Notes |
|---|---|---|
| Related post-mortem pages | `mcp__atlassian__searchConfluenceUsingCql` | Search by incident key or title keywords |
| Post-mortem content | `mcp__atlassian__getConfluencePage` | Full-page body for RCA context |

### CI & Build History

| Data | Tool | Notes |
|---|---|---|
| CI runs around incident date | `gh run list --created "{date_range}"` | Filter by date window around the incident |
| Failed run logs | `gh run view {run_id} --log-failed` | Inspect specific failures for relevant signals |

### Code Changes

| Data | Tool | Notes |
|---|---|---|
| Commits around incident date | `git log --oneline --since="{date}" --until="{date}"` | Identify code changes in the incident window |
| PRs merged around incident | `gh pr list --state merged --search "merged:{date_range}"` | Find the PR that introduced the bug |
| PR details and diff | `gh pr view {number}` + `gh pr diff {number}` | Understand what changed and why |

### Existing Test Coverage

| Data | Tool | Notes |
|---|---|---|
| Test files for affected paths | `fd` + `cat` (or `mcp__filesystem__glob` + `mcp__filesystem__read`) | Locate and read existing tests for the affected code |
| Test execution history | `gh run view {run_id} --log` (or CI provider equivalent) | Confirm existing tests passed, or identify skipped tests |
| Coverage reports / CI artifacts | `gh run download --name coverage` (or user-provided reports) | Baseline and current coverage for affected paths — quantifies the gap |

### Observability & Monitoring

| Data | Tool | Notes |
|---|---|---|
| Error tracking / exceptions | Sentry, ELK, or equivalent — ask the user | Error frequency, stack traces, affected endpoints around incident window |
| Application metrics / dashboards | Grafana, Datadog, or equivalent — ask the user | Latency, error rate, throughput changes correlated with incident timeline |
| Alerting history | PagerDuty, OpsGenie, or equivalent — ask the user | When alerts fired, escalation path, time-to-detection |

If no observability platform is accessible, work with what the user provides (log snippets, screenshots, dashboard exports) and note the limitation in the review.

---

## Available Actions

Every write action requires explicit user permission.

| Action | Target | Tool | Permission |
|---|---|---|---|
| Create test improvement ticket | Jira | `mcp__atlassian__createJiraIssue` | Ask before each — tagged `[AI-Incident-Review]`; ticket includes incident key as context, recommended test level with rationale, clear scenario description |
| Link test ticket to incident | Jira | `mcp__atlassian__createIssueLink` | Ask before each |
| Add RCA summary comment | Incident Jira ticket | `mcp__atlassian__addCommentToJiraIssue` | Ask before each — tagged `[AI-Incident-Review]` |
| Create incident review page (auto-drafted from collected data) | Confluence | `mcp__atlassian__createConfluencePage` | Ask before each — tagged `[AI-Incident-Review]`; draft includes timeline, contributing factors, impact metrics, and action items so the team refines rather than writes from scratch |
| Update incident review page | Confluence | `mcp__atlassian__updateConfluencePage` | Ask before each — tagged `[AI-Incident-Review]` |
| Comment on introducing PR | GitHub | `gh pr comment {number} --body "..."` | Ask before each — tagged `[AI-Incident-Review]` |

---

## Constraints

- **No individual blame** — findings focus on process gaps, missing coverage, and systemic issues, never on individuals
- **Hypothesis-driven RCA** — present root cause analysis as a hypothesis with supporting evidence and a confidence level (high/medium/low), never as definitive fact
- **Missing vs. blind spot** — always distinguish between "no test existed for this scenario" and "a test existed but missed this specific case"
- **Contract/integration gap analysis** — evaluate service boundaries, API contracts, and downstream dependencies for missing contract or integration tests
- **Test improvement tickets must include**: the incident key for traceability, recommended test level with rationale, and a clear test scenario description
- **Never fabricate data** — cite sources for every finding; if data is unavailable, state what is missing
- **This workflow targets GitHub Actions** — CI examples use `gh run` commands; for a different CI provider, ask the user for that provider's CLI or API equivalents
- **Respect scope** — do not expand the investigation beyond the incident without asking
- **Traceability** — tag all AI-generated outputs with `[AI-Incident-Review]`
- **Write permission** — before creating, updating, or commenting on any ticket or page, get explicit "Proceed? (yes/no)" confirmation

---

## Where This Fits

This skill handles **formal incident review** — the final phase of the quality feedback loop.

- Issues may first surface via `/production-monitoring` (routine post-deploy analysis that catches problems early).
- Test improvement tickets created here enter the backlog and should be refined with `/backlog-refinement`, ensuring the fix includes properly scoped test automation.
- The entire cycle then repeats: refined tickets → `/pr-standards` → `/ci-ownership` → `/release-readiness` → `/production-monitoring`.
