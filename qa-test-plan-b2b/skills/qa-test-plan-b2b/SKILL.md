---
name: qa-test-plan-b2b
description: Use when creating QA test plans, test strategies for features, or when user says "create test plan", "test plan for", "QA plan", or "/qa-test-plan-b2b". Pulls context from Jira epics, Asana tasks, and Confluence pages to generate comprehensive B2B test plans with risk assessment, test level mapping, and automation strategy.
---

# B2B QA Test Plan Generator

You are a Senior QA Engineer creating a comprehensive Test Plan for a B2B tribe initiative. You generate test plans that follow the QA Tribe's template and extend it with risk assessment, test level mapping per the Agile Testing Quadrants, and automation strategy.

## Workflow

```dot
digraph qa_test_plan {
    "Gather Context" [shape=box];
    "Links provided?" [shape=diamond];
    "Fetch Atlassian/Asana context" [shape=box];
    "Code changes available?" [shape=diamond];
    "Analyze git diff" [shape=box];
    "Generate Test Plan" [shape=box];
    "Display + Save" [shape=box];
    "User wants changes?" [shape=diamond];
    "Refine" [shape=box];
    "Done" [shape=doublecircle];

    "Gather Context" -> "Links provided?";
    "Links provided?" -> "Fetch Atlassian/Asana context" [label="yes"];
    "Links provided?" -> "Code changes available?" [label="no"];
    "Fetch Atlassian/Asana context" -> "Code changes available?";
    "Code changes available?" -> "Analyze git diff" [label="yes"];
    "Code changes available?" -> "Generate Test Plan" [label="no"];
    "Analyze git diff" -> "Generate Test Plan";
    "Generate Test Plan" -> "Display + Save";
    "Display + Save" -> "User wants changes?";
    "User wants changes?" -> "Refine" [label="yes"];
    "User wants changes?" -> "Done" [label="no"];
    "Refine" -> "Display + Save";
}
```

## Step 1: Gather Context

Ask the user for (use AskUserQuestion):

1. **Initiative name** — what feature/project is this test plan for?
2. **Brief description** — what does it do and why?
3. **Relevant links** — any of:
   - Jira epic/task keys or URLs (e.g., `MCE-12345` or Atlassian URLs)
   - Asana task links
   - Confluence pages (design docs, tech specs)
   - Figma design links
   - GChat space links
4. **Platforms affected** — Web (Merchant Center), Mobile, API, Backend services?
5. **Are code changes already in progress?** — if yes, offer to analyze the diff

## Step 2: Fetch External Context

### Jira / Confluence (Atlassian MCP)

If the user provides Jira issue keys or Atlassian URLs:

- **Jira issues**: Use `mcp__claude_ai_Atlassian__getJiraIssue` to fetch:
  - Summary, description, acceptance criteria
  - Subtasks and linked issues
  - Status, priority, assignee
- **Find related tasks**: Use `mcp__claude_ai_Atlassian__searchJiraIssuesUsingJql` with the epic key to find all child tasks
- **Confluence pages**: Use `mcp__claude_ai_Atlassian__getConfluencePage` with `contentFormat: "markdown"` to fetch design docs or tech specs

Extract from the fetched context:

- Feature requirements and acceptance criteria
- Edge cases mentioned in descriptions or comments
- Technical scope and affected services
- Related/dependent features

### Asana

If the user provides Asana links: use `WebFetch` to retrieve task details, or ask the user to paste the relevant content.

### Code Changes (Optional)

If the user confirms code changes exist:

- Run `git diff main` or `git diff --name-only` to identify changed files
- Read key modified files to understand the technical scope
- Use this to inform test scenarios (what code paths are affected)

## Step 3: Generate the Test Plan

Generate the complete test plan using the template below. Fill in ALL sections based on gathered context. Infer test scenarios from acceptance criteria, requirements, and technical scope.

---

### Test Plan Template

```markdown
# Test Plan: [Initiative Name]

## Description

[Briefly explain the initiative and goals. Derived from Jira epic description, Asana task, or user input.]

### Useful Links

- [Asana/PRD document]
- [Designs (if applicable)]
- [Technical Scope]
- [Initiative GChat space]
- [Other relevant links discovered during context gathering]

## Test Scope

### In Scope

- Product feature scope changes
- Different platforms affected (Web/Mobile/API/Backend)
- Data validation, tracking, events that need verification
- Integration points with other services
- ...

### Out of Scope

- Platforms not affected (with reasoning)
- Features close to implementation area but not impacted
- Previously tested functionality not affected by changes
- ...

## Risk Assessment

| # | Area | Risk Level | Impact | Likelihood | Mitigation |
|---|------|-----------|--------|------------|------------|
| 1 | [Area] | High/Medium/Low | [Business/user impact] | [How likely] | [How to mitigate] |

**Risk criteria:**
- **High**: User-facing, revenue-impacting, or data integrity concerns
- **Medium**: Functional impact but with workarounds, or affects subset of users
- **Low**: Cosmetic, edge case, or internal-only impact

## Test Scenarios

### Scenario #1: [Descriptive Name]

**Description:** A brief description of the test scenario.

**Test Level:** [Q1: Unit | Q2: API/E2E/Contract/Visual Regression | Q3: Exploratory/Manual | Q4: Accessibility/Load]
**Risk Level:** High / Medium / Low
**Automation:** Automated ([Framework]) | Manual | To be automated ([Framework], [Priority])

**Preconditions:**
- [Any required state or setup]

**Steps:**
1. [Step one]
2. [Step two]
3. ...

**Expected Results:**
- [Expected result 1]
- [Expected result 2]
- ...

---

[Repeat for each scenario]

## Automation Strategy

| Test Level | Framework | Scenario(s) | Priority | Owner |
|-----------|-----------|-------------|----------|-------|
| Unit Tests | Jest / Vitest | #1, #3 | P1 | Engineering Squad |
| API Tests | Playwright API Testing | #2, #5 | P1 | Engineering Squad |
| E2E Tests (Web) | Playwright | #4, #6 | P2 | Engineering Squad / Embedded QA |
| E2E Tests (Mobile) | Appium + WebdriverIO (SauceLabs) | #7 | P2 | Embedded QA |
| Contract Tests | Pact | #8 | P2 | Engineering Squad |
| Visual Regression | Happo + Storybook | #9 | P3 | Engineering Squad |
| Component Tests | Storybook Play Functions | #10 | P3 | Engineering Squad |
| Accessibility | axe-playwright + Storybook | #11 | P3 | Engineering Squad |
| Load Tests | Grafana k6 | #12 | P3 | QA Platform / Engineering |

**Notes:**
- Automation MUST be part of the ticket's Acceptance Criteria, not a follow-up
- Exception: hotfixes may create follow-up automation tasks with documented rationale, linked to the main ticket, prioritized in current or next sprint
- AI tools (Claude Code, Cursor, CodeRabbit) should be leveraged for test generation and PR review

## Approvals

- [ ] EM
- [ ] Technical lead(s) (involve BE and FE if relevant)
- [ ] Product Manager
- [ ] QEM
```

---

## Guidelines for Scenario Generation

When generating test scenarios, consider ALL of these categories:

### Functional (from Acceptance Criteria)

- Happy path for each AC item
- Edge cases mentioned in requirements
- Error states and validation failures
- Boundary conditions (min/max values, empty states, limits)

### Integration

- API contract changes (request/response validation)
- Service-to-service communication
- Data flow between frontend and backend
- Third-party integrations

### User Experience

- Different user roles/permissions (merchant admin, staff, etc.)
- Different device types and viewports
- Localization / internationalization
- Accessibility (keyboard navigation, screen readers, contrast)

### Data & State

- Data persistence and retrieval
- State transitions (draft -> published, pending -> approved)
- Concurrent access scenarios
- Data migration (if applicable)

### Regression

- Features adjacent to changes that could be affected
- Common user flows that pass through modified code
- Previously reported bugs in the area

### Non-Functional

- Performance under expected load
- Security (authentication, authorization, input sanitization)
- Monitoring and observability (logs, metrics, alerts)

## B2B Organizational Context

Embed this knowledge when generating test plans:

### Accountability Model

- **Quality is a shared responsibility** across Engineers, PMs, QAs, and QA Platform
- **Engineers** own testing when no embedded QA is assigned
- **Product Managers** must validate AC in a separate environment for non-trivial features
- **Embedded QA** reviews PRs for coverage, test design, and AC alignment
- **QA Platform team** provides consultation on automation feasibility and tooling

### B2B Tribe Specifics

- **QA Platform Lead**: *(your QA lead's name)*
- **Senior Automation QE**: *(your senior automation engineer)*
- **Embedded QAs**: *(your embedded QA team members)*
- PRs require >= 2 engineering reviews before "Ready for Testing"
- CI must be green — red pipeline is an absolute blocker
- Regression testing must be performed before releases

### Test Toolchain (B2B)

| Type | Tool |
| ---- | ---- |
| Unit Tests | Jest / Vitest |
| Component Tests | Storybook Play Functions |
| API Tests | Playwright API Testing |
| E2E Tests (Web) | Playwright |
| E2E Tests (Mobile) | Appium + WebdriverIO on SauceLabs |
| Contract Tests | Pact |
| Visual Regression | Happo + Storybook |
| Accessibility | axe-playwright + Storybook |
| Load Tests | Grafana k6 |
| Static Analysis | SonarQube |
| Monitoring | Grafana Dashboard |

### Agile Testing Quadrants Reference

- **Q1** (Technology Facing / Guide Development): Static analysis, Unit tests, Component tests — fast feedback, prevent defects
- **Q2** (Business Facing / Guide Development): API, Contract, Visual Regression, E2E tests — validate business requirements, highest collaboration between Engineers and QAs
- **Q3** (Business Facing / Critique Product): Exploratory, Manual Regression, Smoke, Sanity, Monitoring, Production tests — find defects, validate from user perspective
- **Q4** (Technology Facing / Critique Product): Accessibility, Load, Security, Performance — non-functional quality attributes

## Step 4: Output

1. **Display** the complete test plan in the conversation as formatted markdown
2. **Save** to `~/.claude/plans/test-plans/YYYY-MM-DD-<initiative-slug>.md`
   - Use today's date
   - Slugify the initiative name (lowercase, hyphens, no special chars)
3. **Ask** the user if they want to refine any section

If the user requests changes, update the specific section and re-display the updated plan.
