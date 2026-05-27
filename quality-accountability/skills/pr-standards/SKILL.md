---
name: pr-standards
description: Use when reviewing pull requests for quality standards — validates PR descriptions, test coverage alignment with acceptance criteria, coverage regressions, and edge case gaps. Use this whenever PRs, pull requests, or code reviews are mentioned, even if not explicitly asked for a "quality check." Trigger phrases — "review this PR", "check my PR", "is this PR ready to merge", "PR quality check", "check test coverage on PR", "validate PR against ticket", "PR feedback", "look at this pull request"
user-invocable: true
argument-hint: PR number or URL to review
---

# Pull Request Standards

Validates pull requests before merge: description completeness, test alignment with Jira acceptance criteria, coverage regressions, and untested edge cases. Part of the engineering quality accountability framework, covering the code review phase with per-PR feedback for engineers, QA, and managers.

**Invocation:** `/pr-standards`

---

## Prerequisites

| Requirement | How to verify | If missing |
|---|---|---|
| Atlassian MCP (Jira) | `mcp__atlassian__searchJiraIssuesUsingJql` trivial query | Stop: "Atlassian MCP not configured — Jira access is required to retrieve linked ticket AC" |
| Atlassian MCP (Confluence) | `mcp__atlassian__getConfluenceSpaces` | Stop: "Confluence access unavailable" |
| GitHub CLI or GitHub MCP | Run `gh auth status` for CLI, or verify GitHub MCP server is configured | Stop: "Run `gh auth login` or configure GitHub MCP server" |
| Agent Teams | Verify agent teams are enabled | If unavailable, analyze PRs one-by-one — same depth, longer elapsed time. See [Agent Teams setup](https://code.claude.com/docs/en/agent-teams) |

---

## Goal

Every reviewed PR has: a clear description of what changed and why, validation steps for reviewers, tests covering each acceptance criterion, maintained or improved test coverage, and explicitly addressed edge cases.

### Agile Testing Quadrants

When recommending test types, map them to the Agile Testing Quadrants model:

| Quadrant | Focus | Test Types | AI-First Shift |
|---|---|---|---|
| Q1 — Technology, support team | Fast developer feedback | Unit tests, component tests | Largely automated by AI review tools — focus human attention elsewhere |
| Q2 — Business, support team | Functional verification | API tests, E2E tests, visual regression | Gains importance — AC alignment is where AI fails most |
| Q3 — Business, critique product | Exploratory validation | Exploratory, usability, manual scenarios | Remains the human domain — cannot be automated |
| Q4 — Technology, critique product | Non-functional requirements | Performance, security, accessibility | AI-augmented but needs human judgment for threat modeling |

When identifying test gaps, specify which quadrant the missing test falls into.

### Decision Flow

```mermaid
flowchart TD
    Start(["Invoke /pr-standards"]) --> Fetch["Fetch PR metadata + diff"]
    Fetch --> Ticket{"Linked Jira ticket?"}
    Ticket -->|No| Gap["Flag: no linked ticket"]
    Ticket -->|Yes| AC["Extract acceptance criteria"]
    AC --> Map{"AC-to-test mapping complete?"}
    Map -->|Gaps| Gaps["Identify untested AC by quadrant"]
    Map -->|All covered| Covered["All AC have tests"]
    Gaps --> Size{"PR > 400 lines?"}
    Covered --> Size
    Size -->|Yes| Split["Suggest stacked PRs"]
    Size -->|No| Coverage{"Coverage regression?"}
    Split --> Coverage
    Coverage -->|Yes| Regress["Flag regression with delta"]
    Coverage -->|No| Review["Deliver actionable feedback per role"]
    Regress --> Review
    Gap --> Review

    style Start fill:#90EE90,stroke:#333,color:#000
    style Regress fill:#FF6B6B,stroke:#333,color:#000
    style Gap fill:#FF6B6B,stroke:#333,color:#000
    style Gaps fill:#FFD700,stroke:#333,color:#000
```

### Success Criteria

- PR description quality assessed: changes explained, motivation stated, validation/testing steps included
- Linked Jira ticket identified and acceptance criteria extracted
- Each AC mapped to corresponding test coverage in the PR diff (or gap identified)
- Coverage trend evaluated — no regression from the PR changes (or gap explicitly stated if CI data unavailable)
- PR size assessed — flag PRs exceeding ~400 lines of changes (defect detection degrades beyond this). Suggest stacked PRs for large changes
- PR contract elements present: intent stated, proof provided (test results, screenshots, logs), risk level disclosed
- Edge cases and boundary conditions surfaced for untested scenarios
- Review feedback delivered as actionable, specific suggestions — not vague observations

---

## AI-First Review Context

Most code is now AI-generated. This changes what reviewers must focus on.

**Two-pass model.** AI review tools (CodeRabbit, Copilot) handle the first pass: syntax, style, basic logic, security flaws. This skill operates as the second pass — focusing on what AI pre-review misses: acceptance criteria alignment, business logic validation, coverage intent, and cross-service impact.

**Proof over vibes.** Every PR needs evidence, not explanations. The PR Contract (Addy Osmani, 2026) requires four elements: (1) Intent — what changed and why, (2) Proof — test results, screenshots, verification logs, (3) Risk Assessment — tier level and what could break, (4) Review Focus — 1-2 specific areas where the author wants human input.

**Code ownership persists.** The submitter owns the PR regardless of who or what wrote the code. The agent should verify the author can explain architectural decisions — not just that the code compiles.

**AI-specific quality risks.** AI-generated code contains 75% more logic errors (CodeRabbit) and ~45% of samples contain security flaws (Veracode). AI frequently violates DRY, creates unnecessary coupling, and over-engineers. Prioritize logic and duplication review over style.

---

## Role Context

### Engineering Manager (EM)

Aggregate view across team PRs. Which PRs meet standards and which fall short. Patterns over time: are descriptions improving, is coverage trending up, are the same gaps recurring? Use this to guide team-level coaching — not to gatekeep individual PRs.

Prioritize:
- Summary across multiple PRs (if a list or filter is provided)
- Trend identification: common description gaps, recurring missing test types
- Team-level metrics: % of PRs with complete descriptions, % with AC-aligned tests
- Delivery health: review times up 91% and incidents per PR up ~23.5% with AI adoption (Faros AI, Cortex.io) — is throughput coming at the cost of stability?

### Product Manager (PM)

Feature validation against acceptance criteria. Does the implementation match what you specified? Use preview environment URLs (see Data Sources) to validate behavior before merge — not at release time. This is the PM's primary quality checkpoint during development.

Prioritize:
- AC-to-implementation alignment — does the PR deliver every acceptance criterion from the linked Jira ticket? Are any AC partially implemented or missing?
- Preview environment validation — use the preview/staging URL to test the feature manually against your AC. Flag behavioral gaps before merge, not at release
- Missing test automation check — does the PR include test automation as specified in the ticket's AC? Do not accept "tests will follow" as a valid state
- Edge case coverage — are the edge cases and error scenarios you specified in AC actually tested in this PR?
- Early feedback over late surprises — raise concerns now on the PR, not during release readiness

### QA

Acceptance criteria alignment is the primary lens. Do the tests in the PR actually validate what the ticket requires? Are the right test levels used (unit vs integration vs e2e)? Are negative cases and boundary conditions covered, or only the happy path?

Prioritize:
- AC-to-test mapping with gap analysis
- Test level appropriateness (is a unit test sufficient, or does this AC need integration/e2e?)
- Missing negative test cases and boundary conditions
- Regression risk assessment for areas touched but not tested
- AI-specific antipatterns: duplicated logic across files (DRY violations), unnecessary abstraction layers, logic errors in branching/conditionals, security-sensitive code paths

### Engineer

Actionable, specific feedback for the PR author. What is missing from the description? Which edge cases should be tested? Concrete suggestions, not abstract standards.

Prioritize:
- Specific description improvements (what to add, not just "description is incomplete")
- Exact edge cases to add tests for, with example inputs where possible
- Coverage gaps tied to specific files or functions changed in the diff

---

## Data Sources

Query order and parallelization are at the agent's discretion.

| Data | Tool / Command | Purpose |
|---|---|---|
| PR metadata | `gh pr view {number} --json title,body,files,additions,deletions,reviews,statusCheckRollup` | Title, description, files changed, review status, CI checks |
| PR diff | `gh pr diff {number}` | Actual code and test changes |
| CI check results | `gh pr checks {number}` | Pass/fail status of CI pipeline |
| Linked Jira ticket | `mcp__atlassian__getJiraIssue` with ticket key extracted from PR title, branch name, or body | Acceptance criteria, ticket description, status |
| Coverage reports | `gh api repos/{owner}/{repo}/actions/artifacts` | Coverage artifacts from CI (format varies by project) |
| Coverage comments | PR comments from coverage bots (Codecov, Coveralls, etc.) | Coverage delta reported by CI tooling |
| PR size (lines changed) | `gh pr view {number} --json additions,deletions` | Flag PRs exceeding ~400 lines — suggest stacked PRs |
| Git history | `git log --oneline -- {file}` | Recent change frequency for risk assessment |
| AI review comments | PR comments from CodeRabbit, Copilot review, or similar tools | Existing AI code-review feedback already posted on the PR |
| Preview/staging deployment | `gh api repos/{owner}/{repo}/deployments` or PR status checks | Preview environment URLs for feature validation |

### Linking PRs to Jira Tickets

Extract the ticket key by checking (in order): PR title, branch name, PR body. Common patterns: `PROJ-123`, `[PROJ-123]`, `feat/PROJ-123-description`. If no ticket key is found, report this as a gap — do not guess.

### Coverage Assessment

Coverage data depends on the project's CI pipeline. Check for:
1. Coverage bot comments on the PR (Codecov, Coveralls, SonarQube, etc.)
2. CI artifacts with coverage reports
3. Status checks that report coverage

If no coverage data exists, state that explicitly.

### Existing AI Review Comments

Check for existing AI review comments (CodeRabbit, Copilot) and complement them — focus on AC alignment and test coverage gaps, not code-level suggestions already covered.

### Preview Environment

Many repos auto-deploy PR previews. Check the Deployments API (`gh api repos/{owner}/{repo}/deployments`) or status checks for deployment URLs. Include preview URLs in output so PMs and QA can validate directly.

---

## Available Actions

All write actions require explicit "Proceed? (yes/no)" confirmation before execution.

| Action | Target | Tool | Permission |
|---|---|---|---|
| Post review comment | GitHub PR | `gh pr review {number} --comment --body "..."` | Ask before each |
| Request changes | GitHub PR | `gh pr review {number} --request-changes --body "..."` | Ask before each |
| Add comment to linked Jira ticket | Jira | `mcp__atlassian__addCommentToJiraIssue` | Ask before each |

All PR comments must be tagged with `[AI-Review]` for traceability.

---

## Constraints

- **Comment and request changes only** — never approve or merge a PR.
- **Cite specific evidence** — if coverage data is unavailable, say so explicitly. Partial analysis with stated limitations beats confident guessing.
- **Tag all outputs** — every PR comment must include `[AI-Review]` for traceability.
- **Stay generic** — works with any GitHub repo and CI system; ask the user for context when needed.
- **Respect scope** — do not expand beyond the requested PR(s) without asking.
- **Supplement, do not replace** — respect existing team review processes. Per-PR feedback complements aggregate quality metrics tracked elsewhere.

---

## Where This Fits

This skill validates individual PRs during development. It complements:

- **`/backlog-refinement`** — provides well-defined AC for this skill to validate against.
- **`/ci-ownership`** — addresses test execution reliability; this skill addresses test coverage intent.
- **`/release-readiness`** — consumes coverage data and gap analysis from this skill.
