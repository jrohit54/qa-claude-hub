# Engineer Handbook — Quality Accountability Framework

## 1. PR Standards

Every PR must contain the following before requesting review.

### Required Sections

| Section | What to Include |
|---------|----------------|
| **Summary** | What changed and why. Link to the Jira ticket (e.g., `[PROJ-1234]`). Provide enough context for a reviewer who has not read the ticket. |
| **Test Plan** | What tests were added or modified. How the change was validated (automated tests, manual steps, or both). |
| **AC Validation** | Checklist of Acceptance Criteria from the ticket, each marked as verified. |
| **Screenshots** | Required for UI changes. Before/after for visual modifications. Include relevant viewports if responsive. |

### PR Description Scoring Rubric

| Score | Rating | Criteria |
|-------|--------|----------|
| **1** | Empty/Meaningless | No description, or a single word like "fix" or "update". |
| **2** | Minimal | Only auto-generated CodeRabbit content, or a single sentence restating the PR title. No context. |
| **3** | Adequate | Explains what changed. Some structure (headers or bullets). Jira reference with context beyond just the ticket number. Description is proportional to the size of the change. |
| **4** | Good | Clear what and why. Mentions testing approach. Well-structured with distinct sections. For UI changes: mentions visual verification method. |
| **5** | Excellent | Thorough explanation of what, why, and how. AC validation steps included. Testing evidence provided (test output, coverage diff). Screenshots for UI changes. Reviewer can understand the full change without reading the code first. |

**Skill**: `/pr-standards` — use it before requesting review to validate your PR against these standards.

> For detailed scored examples (1-5) with commentary, see [PR Description Examples](../examples/good-pr-description.md).
### Quick Checklist

- [ ] Summary explains what and why, with Jira link
- [ ] Tests added/modified at the appropriate level (see Section 2)
- [ ] AC from the ticket validated and listed
- [ ] Screenshots included for UI changes
- [ ] No test coverage reduction
- [ ] CodeRabbit review feedback addressed
- [ ] AI-generated code/tests reviewed and validated
- [ ] CI is green

---

## 2. Test Expectations

For every code change, include tests at the appropriate level. **Always prefer the lowest level that validates the behavior.**

### Quick Reference

| Change Type | Expected Test Level |
|------------|-------------------|
| Business logic / utility function | Unit test |
| React component behavior | Unit test (React Testing Library) |
| Component visual appearance | Component test (Storybook play function) + Visual regression (Happo) |
| API endpoint | API test or Integration test |
| Service-to-service integration (cross-repo) | Contract test (Pact) |
| Service-to-service integration (same monorepo) | Schema validation |
| External / 3rd-party API integration | API test |
| Critical user journey | E2E test (Playwright) |
| Mobile screen behavior | Mobile UI test (Detox) or E2E (Appium + WDIO) |

For the full test level guide including FE, Mobile, BE specifics, Merchant Center and MBNXT exceptions, Q3/Q4 testing, and exemptions, see the [Test Level Decision Tree](5-test-level-decision-tree.md).

### Test Level Decision Tree (Summary)

```mermaid
flowchart TD
    Start(["What did you change?"]) --> Logic{"Purely logic /<br>data transformation?"}
    Logic -->|Yes| Unit(["Unit test"])
    Logic -->|No| Component{"React component?"}
    Component -->|Yes| CompType{"What changed?"}
    CompType -->|Behavior/logic| UnitRTL(["Unit test<br>(React Testing Library)"])
    CompType -->|Visual appearance| Story(["Storybook story<br>+ Happo visual regression"])
    CompType -->|Both| Both(["Unit test +<br>Storybook + Happo"])
    Component -->|No| API{"API endpoint?"}
    API -->|Yes| APITest(["API test"])
    APITest --> Contract{"Contract with<br>another service?"}
    Contract -->|Cross-repo| Pact(["Contract test (Pact)"])
    Contract -->|Same monorepo| Schema(["Schema validation"])
    Contract -->|No| Done1(["Done"])
    API -->|No| Critical{"Critical user journey?<br>(checkout, payment, auth)"}
    Critical -->|Yes| E2E(["E2E test (Playwright)"])
    Critical -->|No| Mobile{"Mobile screen?"}
    Mobile -->|Yes| MobileTest(["Detox or<br>Appium + WDIO"])
    Mobile -->|No| QA(["Evaluate with<br>QA Platform"])

    style Start fill:#90EE90,stroke:#333,color:#000
    style Unit fill:#dbeafe,stroke:#1e40af,color:#000
    style UnitRTL fill:#dbeafe,stroke:#1e40af,color:#000
    style Story fill:#fce7f3,stroke:#9d174d,color:#000
    style Both fill:#fce7f3,stroke:#9d174d,color:#000
    style APITest fill:#fef3c7,stroke:#92400e,color:#000
    style Pact fill:#fee2e2,stroke:#991b1b,color:#000
    style Schema fill:#d1fae5,stroke:#065f46,color:#000
    style E2E fill:#ede9fe,stroke:#5b21b6,color:#000
    style MobileTest fill:#ccfbf1,stroke:#134e4a,color:#000
    style QA fill:#f3f4f6,stroke:#6b7280,color:#000
    style Done1 fill:#90EE90,stroke:#333,color:#000
```

> For before/after examples of vague vs complete Acceptance Criteria, see [Ticket AC Examples](../examples/good-ticket-ac.md).
### When NO Tests Are Needed

These exemptions apply when the change has **no behavioral impact**:

- [ ] Copy/text-only changes (no logic, no conditional rendering)
- [ ] Config changes with no behavioral impact (e.g., updating a log level)
- [ ] Documentation-only updates (README, comments, JSDoc)
- [ ] Dependency patch/minor version bumps (no API changes)
- [ ] Styling-only changes already covered by existing visual regression

### Exception: Production Hotfixes

For **Production hotfixes**, a follow-up automation task is acceptable when the urgency of the fix prevents including tests in the same PR. This is the **only** exception to the "automation ships with the feature" rule. When this exception applies:

1. The PR description must state it is a Production hotfix and explain why tests cannot be included
2. A follow-up Jira ticket for the missing tests must be created **before merging** and linked to the hotfix ticket
3. The follow-up must be prioritized in the **current or next sprint** — it cannot be deferred to the backlog
4. The EM is responsible for tracking completion of the follow-up

This exception does **not** apply to: rushed features, tight deadlines, "we'll add tests later" situations, or any non-production-incident work.

---

## 3. AI Skills Catalog

These Claude Code skills are available to support quality activities across the development lifecycle.

> For detailed usage scenarios with example invocations and outputs for each skill, see [AI Skill Usage Examples](../examples/ai-skill-usage.md).

| Skill | When to Use | How to Invoke |
|-------|------------|---------------|
| `backlog-refinement` | During backlog refinement or sprint planning. Validates AC completeness, flags missing edge cases, assesses sprint readiness. Role-aware (EM/QA/Engineer/PM). | `/backlog-refinement` + provide Jira project key and sprint |
| `pr-standards` | Before requesting PR review. Validates AC alignment, test coverage, description quality, coverage regression. | `/pr-standards` + PR number or URL |
| `ci-ownership` | When CI is red or during sprint retros. Classifies failures (product bug/test bug/flaky/infra), traces root causes from logs. | `/ci-ownership` |
| `release-readiness` | Before deploying to production. Validates release readiness and regression status. | `/release-readiness` |
| `production-monitoring` | After a deployment. Analyzes production data, surfaces edge cases missed, correlates issues with recent changes. | `/production-monitoring` |
| `incident-management` | After an incident is resolved. Performs coverage gap analysis and recommends test additions. | `/incident-management` + paste incident review doc |
| `qa-test-strategy-audit` | Quarterly or when assessing test health for a repo. Produces a test level inventory and distribution chart vs industry benchmarks. | `/qa-test-strategy-audit` |

### YourCompany IQ / AIDG Bug Triage (Marker.io)

For teams using **your QA platform** and **AIDG** internal tools, the `enc-markerio-triage` plugin automates bug triage for issues reported through Marker.io. It extracts session replays, generates steps to reproduce, and validates them automatically on your QA platform.

| Skill | When to Use | How to Invoke |
|-------|------------|---------------|
| `triage-encore-markerio-open-bugs` | Batch triage all open ENC bugs with Marker.io links. Processes in batches with confirmation per ticket. | `/triage-encore-markerio-open-bugs` |
| `generate-markerio-steps-to-reproduce` | Generate steps to reproduce from a single Marker.io session replay. Posts human-readable + Playwright-executable steps as Jira comment. | `/generate-markerio-steps-to-reproduce ENC-XXXX` |
| `validate-jira-issue-comment-and-tag` | Replay the generated steps on your QA platform, post result as Jira comment with screenshot, and label as `AI_Confirmed` or `AI_NotReproduced`. | `/validate-jira-issue-comment-and-tag ENC-XXXX` |

> **Prerequisites:** Requires Marker.io credentials, your QA platform editor API key, and Atlassian MCP. Contact your QA platform lead for access. See the [`enc-markerio-triage` README](https://github.yourcompany.com/QA/claude-hub/tree/main/enc-markerio-triage) for setup.

### MBNXT Observability (next-pwa-app)

For engineers working on **MBNXT (next-pwa-app)**, the `observability` skill by Lukas Vaic provides real-time production health checks and trend reporting across Grafana, Kibana, and Jira.

| Skill | When to Use | How to Invoke |
|-------|------------|---------------|
| `fire` | Quick production health check post-deploy or during incidents. Runs 19 parallel checks across Grafana, Kibana, and Jira with color-coded thresholds. | `/fire [NA\|EMEA\|both] [1h\|3h\|6h\|12h\|24h]` |
| `health-report` | Weekly or monthly trend analysis. Compares current vs. previous period metrics with delta changes. | `/health-report [NA\|EMEA\|both] [weekly\|monthly]` |

> **Source:** [`c-lvaic/ai-helpers`](https://github.yourcompany.com/c-lvaic/ai-helpers/tree/main/skills/observability). Contact Lukas Vaic for access and setup.

### Production Monitoring End-to-end tests Dashboards

Two Grafana dashboards track Production Monitoring E2E test suite health. Use them to spot flaky tests, skipped test debt, and suite performance trends before they become incidents.

| Dashboard | What It Shows |
|-----------|--------------|
| **Business Dashboard** | High-level pass/fail status per suite — quick health signal |
| **Technical Dashboard** | Flaky test counts, repeat offenders, skipped trends, top 5 slowest/flaky tests, per-run duration |

> **Links and panel details:** [E2E Monitoring Dashboards](https://yourcompany.atlassian.net/wiki/spaces/QAT/pages/82399985869/) on Confluence. Requires VPN access to open the Grafana dashboards.

### Skill Output Quick Guide

| Skill | Output Format |
|-------|--------------|
| `backlog-refinement` | Ready/Needs Refinement/Blocked per ticket + velocity dashboard + sprint readiness summary |
| `pr-standards` | Pass/Fail: AC-to-test mapping, coverage delta, PR contract elements, AI-code risks |
| `ci-ownership` | Failure classification (product bug/test bug/flaky/infra) + CI health dashboard + MTTR |
| `release-readiness` | Go/No-Go with blocking issues list |
| `production-monitoring` | Post-deploy analysis: findings, coverage gap matrix, generated tests, remediation plan |
| `incident-management` | Gap list with recommended test additions per test level |
| `qa-test-strategy-audit` | Test level inventory table + distribution chart (Base/Middle/Top) vs industry benchmarks |

---

## 4. Common Scenarios

### "I changed an API endpoint"

```mermaid
flowchart TD
    Start(["API endpoint changed"]) --> Schema{"Modified request/<br>response schema?"}
    Schema -->|Yes| APITest(["Add/update API test"])
    APITest --> CrossRepo{"Cross-repo<br>integration?"}
    CrossRepo -->|Yes| Pact(["Update contract test (Pact)"])
    CrossRepo -->|No| SchemaVal(["Update schema validation"])
    Schema -->|No| NewEndpoint{"New endpoint?"}
    NewEndpoint -->|Yes| NewAPI(["Add API test"])
    NewEndpoint -->|No| BugFix{"Bug fix?"}
    BugFix -->|Yes| UnitFix(["Unit test for root cause"])
    UnitFix --> BehaviorChanged{"External behavior<br>changed?"}
    BehaviorChanged -->|Yes| APIBehavior(["Add API test"])
    BehaviorChanged -->|No| Done(["Done"])

    style Start fill:#fef3c7,stroke:#92400e,color:#000
    style APITest fill:#fef3c7,stroke:#92400e,color:#000
    style NewAPI fill:#fef3c7,stroke:#92400e,color:#000
    style APIBehavior fill:#fef3c7,stroke:#92400e,color:#000
    style Pact fill:#fee2e2,stroke:#991b1b,color:#000
    style SchemaVal fill:#d1fae5,stroke:#065f46,color:#000
    style UnitFix fill:#dbeafe,stroke:#1e40af,color:#000
    style Done fill:#90EE90,stroke:#333,color:#000
```

### "I changed a React component"

```mermaid
flowchart TD
    Start(["React component changed"]) --> Behavior{"Changed<br>behavior/logic?"}
    Behavior -->|Yes| UnitRTL(["Add/update unit test<br>(React Testing Library)"])
    Behavior -->|No| Visual{"Changed visual<br>appearance?"}
    Visual -->|Yes| StoryExists{"Storybook story<br>exists?"}
    StoryExists -->|Yes| Happo(["Happo visual regression<br>catches it automatically"])
    StoryExists -->|No| AddStory(["Create Storybook story<br>→ Happo covers it"])
    Visual -->|No| NewComp{"New component?"}
    NewComp -->|Yes| NewAll(["Unit test + Storybook story<br>→ Happo covers visual"])
    NewComp -->|No| Done(["No test needed"])

    style Start fill:#dbeafe,stroke:#1e40af,color:#000
    style UnitRTL fill:#dbeafe,stroke:#1e40af,color:#000
    style Happo fill:#fce7f3,stroke:#9d174d,color:#000
    style AddStory fill:#fce7f3,stroke:#9d174d,color:#000
    style NewAll fill:#fce7f3,stroke:#9d174d,color:#000
    style Done fill:#90EE90,stroke:#333,color:#000
```

### "I'm working on a critical user journey"

```mermaid
flowchart TD
    Start(["Critical user journey"]) --> Core{"Checkout, payment,<br>or auth?"}
    Core -->|Yes| E2E(["E2E test (Playwright)<br>— mandatory"])
    Core -->|No| APILevel{"Can it be validated<br>at API level?"}
    APILevel -->|Yes| API(["Prefer API test<br>— skip E2E"])
    APILevel -->|No| FullStack(["Spans full stack /<br>user-facing flow"])
    FullStack --> E2EAdd(["Add E2E test<br>(Playwright)"])

    style Start fill:#ede9fe,stroke:#5b21b6,color:#000
    style E2E fill:#ede9fe,stroke:#5b21b6,color:#000
    style E2EAdd fill:#ede9fe,stroke:#5b21b6,color:#000
    style API fill:#fef3c7,stroke:#92400e,color:#000
```

### "I'm integrating with another service"

```mermaid
flowchart TD
    Start(["Service integration"]) --> SameRepo{"Same monorepo?"}
    SameRepo -->|Yes| Schema(["Schema validation<br>at build time"])
    SameRepo -->|No| Internal{"Internal YourCompany<br>service?"}
    Internal -->|Yes| Pact(["Contract test (Pact)"])
    Internal -->|No| External(["API test<br>(mock in CI, real in staging)"])

    style Start fill:#d1fae5,stroke:#065f46,color:#000
    style Schema fill:#d1fae5,stroke:#065f46,color:#000
    style Pact fill:#fee2e2,stroke:#991b1b,color:#000
    style External fill:#fef3c7,stroke:#92400e,color:#000
```

### "CI is red on my PR"

```mermaid
flowchart TD
    Start(["CI is red"]) --> YourTest{"Failure in<br>your tests?"}
    YourTest -->|Yes| Fix(["Fix it before<br>requesting review"])
    YourTest -->|No| Flaky{"Known flaky test?"}
    Flaky -->|Yes| QA(["Check with QA Platform<br>— do not skip/disable"])
    Flaky -->|No| Infra{"Infrastructure issue?"}
    Infra -->|Yes| Report(["Report in CI channel<br>— retry pipeline"])
    Infra -->|No| Investigate(["Run /ci-ownership<br>for root cause analysis"])

    style Start fill:#FF6B6B,stroke:#333,color:#000
    style Fix fill:#FF6B6B,stroke:#333,color:#000
    style QA fill:#FFD700,stroke:#333,color:#000
    style Report fill:#87CEEB,stroke:#333,color:#000
    style Investigate fill:#fef3c7,stroke:#92400e,color:#000
```

---

## Quick Links

| Resource | Location |
|----------|----------|
| PR Standards | Section 1 of this document |
| Test Level Quick Reference | Section 2 of this document |
| AI Skills | Section 3 of this document |
| B2C Test Strategy | [Confluence](https://yourcompany.atlassian.net/wiki/spaces/QAT/pages/81790369802/B2C+Test+Strategy) |
| B2B Test Strategy | [Confluence](https://yourcompany.atlassian.net/wiki/spaces/QAT/pages/82262163535/B2B+Test+Strategy) |
| Executive Overview | [Executive Overview](1-executive-overview.md) |
| Production Monitoring Handbook | [Confluence](https://yourcompany.atlassian.net/wiki/spaces/QAT/pages/82172477445/Production+IMOC+Monitoring+Web+end-to-end+tests+handbook) |
