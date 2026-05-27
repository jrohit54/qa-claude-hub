# Test Level Decision Tree

A guide for your company engineers to select the right test level for every change. Always prefer the **lowest appropriate test level** — don't default to E2E when a unit or API test suffices.

---

## Frontend (FE) Projects

Test levels in order of preference (top = fastest feedback, lowest cost):

| Priority | Test Level | Tool | When to Use |
|----------|-----------|------|-------------|
| 1 | Unit tests | Vitest / React Testing Library | Component logic, utilities, hooks, pure functions |
| 2 | Component tests | Storybook play functions | Component interactions, state transitions, user events within a component |
| 3 | Visual regression tests | Happo + Storybook | UI consistency across browsers and viewports |
| 4 | End-to-end tests | Playwright | Critical user journeys only |

### Storybook Requirement

Component tests and visual regression tests both require Storybook stories. Creating a story is part of the development work — not a separate task.

**Story granularity matters:** Stories should be at the component/feature level, not overly granular. Write one story per meaningful component state, not one per prop combination. This optimizes Happo quota and keeps the test suite maintainable.

### Merchant Center Exception

Merchant Center uses **Playwright + playwright-bdd** with `.feature` files (Gherkin syntax). Mobile tests share the same `.feature` layer using `@mobile` tags. Since MC is a PWA and the mobile apps are thin wrappers, mobile tests focus on main flows and platform-specific particularities only.

---

## Mobile Projects

| Priority | Test Level | Tool | When to Use |
|----------|-----------|------|-------------|
| 1 | Unit tests | Framework-specific (Jest, etc.) | Component/screen logic, utilities |
| 2 | Mobile UI tests | Detox | Screen rendering, behaviors, navigation. Faster execution, runs on emulators/simulators — use for medium/low priority scenarios |
| 3 | E2E tests | Appium + WebdriverIO on Sauce Labs | Critical flows only. Slow, runs on real mobile devices — reserve for high priority scenarios |

### MBNXT Dual Approach

MBNXT uses both Detox and Appium+WDIO:

- **Appium + WebdriverIO** (Sauce Labs real devices): Critical scenarios. Slower but runs on real devices.
- **Detox**: Expanding coverage for medium/low priority scenarios. Faster execution cycle.

### Merchant Center Mobile

Uses `.feature` files with `@mobile` tags, executed via Appium + WebdriverIO. Scope is limited to main flows and platform-specific particularities.

---

## Backend (BE) Projects

| Priority | Test Level | Tool | When to Use |
|----------|-----------|------|-------------|
| 1 | Unit tests | Varies by stack (see below) | Function/method logic, business rules |
| 2 | Integration tests | Varies by stack (see below) | Component interactions within a single service, database queries, external calls |
| 3 | Contract tests | Pact (Consumer-Driven) | Cross-repo service boundaries |

### Integration Test Tooling by Stack

| Stack | Tooling |
|-------|---------|
| Encore (TypeScript) | Vitest with Encore test support |
| Java | JUnit + Spring Boot Test / Testcontainers (confirm per repo) |
| Ruby on Rails | RSpec / Minitest (confirm per repo) |

---

## Decision Flowchart

Use this flow to determine the right test level for your change:

```mermaid
flowchart TD
    Start(["What did you change?"]) --> Logic{"Business logic /<br>utility function?"}
    Logic -->|Yes| Unit(["Unit test"])
    Logic -->|No| Comp{"React component?"}
    Comp -->|Yes| CompType{"What aspect?"}
    CompType -->|Visual| Story(["Storybook story<br>+ Happo"])
    CompType -->|Behavior/logic| UnitRTL(["Unit test (RTL)"])
    CompType -->|User interaction| PlayFn(["Storybook play function"])
    Comp -->|No| BE{"Backend service<br>change?"}
    BE -->|Yes| BEUnit(["Unit + integration test<br>(stack-native)"])
    BEUnit --> BEContract{"Cross-repo<br>dependency?"}
    BEContract -->|Yes| Pact(["Add contract test (Pact)"])
    BEContract -->|No| BEDone(["Done"])
    BE -->|No| Integration{"Service<br>integration?"}
    Integration -->|Same repo| Schema(["Schema validation /<br>integration test"])
    Integration -->|Internal cross-repo| PactInt(["Contract test (Pact)"])
    Integration -->|External 3rd party| APIOnly(["API test<br>(mock in CI)"])
    Integration -->|No| Critical{"Critical user journey?"}
    Critical -->|Yes| E2E(["E2E test (Playwright)"])
    Critical -->|No| Mobile{"Mobile screen?"}
    Mobile -->|Critical flow| WDIO(["Appium + WDIO<br>(Sauce Labs)"])
    Mobile -->|Medium/low priority| Detox(["Detox"])
    Mobile -->|No| QA(["Evaluate with<br>QA Platform"])

    style Start fill:#90EE90,stroke:#333,color:#000
    style Unit fill:#dbeafe,stroke:#1e40af,color:#000
    style UnitRTL fill:#dbeafe,stroke:#1e40af,color:#000
    style BEUnit fill:#dbeafe,stroke:#1e40af,color:#000
    style Story fill:#fce7f3,stroke:#9d174d,color:#000
    style PlayFn fill:#fce7f3,stroke:#9d174d,color:#000
    style Pact fill:#fee2e2,stroke:#991b1b,color:#000
    style PactInt fill:#fee2e2,stroke:#991b1b,color:#000
    style Schema fill:#d1fae5,stroke:#065f46,color:#000
    style APIOnly fill:#fef3c7,stroke:#92400e,color:#000
    style E2E fill:#ede9fe,stroke:#5b21b6,color:#000
    style WDIO fill:#ccfbf1,stroke:#134e4a,color:#000
    style Detox fill:#ccfbf1,stroke:#134e4a,color:#000
    style BEDone fill:#90EE90,stroke:#333,color:#000
```

---

## Test Exemptions

Not every change requires new tests. Use this table to determine if tests are needed:

| Change Type | Tests Needed? | Reason |
|-------------|---------------|--------|
| Copy/text only | No | No behavior change |
| Config (no behavior impact) | No | No functional change |
| Documentation only | No | No code change |
| Dependency bump (patch/minor) | No | Low risk, covered by existing tests |
| Styling with existing visual regression | No new tests | Existing Happo stories already cover it |
| Major dependency upgrade | Yes | Risk of breaking changes |
| Feature flag toggle (no new code) | No | Existing tests should cover both states |
| New feature / behavior change | Yes | Always |
| Bug fix | Yes | Add a test that would have caught the bug |

---

## Beyond the Test Pyramid: Q3 and Q4

The test levels above (unit, integration, component, API, E2E, contract) fall within **Q1** (technology-facing, guide development) and **Q2** (business-facing, guide development) of the [Agile Testing Quadrants](https://lisacrispin.com/2011/11/08/using-the-agile-testing-quadrants/) model. These are the tests engineers write as part of every ticket.

Q3 and Q4 cover additional quality dimensions that complement the test pyramid. For details on our test strategy and how quadrants are defined, see [B2C Test Strategy](https://yourcompany.atlassian.net/wiki/spaces/QAT/pages/81790369802/B2C+Test+Strategy) and [B2B Test Strategy](https://yourcompany.atlassian.net/wiki/spaces/QAT/pages/82262163535/B2B+Test+Strategy).

### Q3 — Exploratory Testing

Exploratory testing complements automated tests by uncovering edge cases and usability issues that scripted tests miss.

**AI-Assisted Exploration (Web):** Use the [Playwright MCP server](https://github.com/anthropics/anthropic-quickstarts/tree/main/mcp-playwright) with Claude Code to perform AI-driven exploratory testing. Claude can navigate the application, interact with elements, and identify visual/functional anomalies without manual scripting.

**When to explore:**
- New features before release — validate behavior beyond the happy path
- Complex multi-step flows — checkout, account creation, deal interactions
- After major refactors — verify no unintended side effects

---

### Q4 — Non-Functional Tests

### Accessibility Tests

Ensure pages and components meet [WCAG](https://www.w3.org/WAI/standards-guidelines/wcag/) guidelines. Use `@axe-core/playwright` as recommended in [Playwright's accessibility testing docs](https://playwright.dev/docs/accessibility-testing).

**Minimum requirement:** Zero violations with **critical** or **serious** impact. Moderate and minor violations should be tracked and addressed progressively.

**Implementation approach:**
- Integrate axe-core assertions into existing Playwright E2E tests for critical pages
- For component-level checks, use [Storybook accessibility addon](https://storybook.js.org/docs/writing-tests/accessibility-testing) with axe-core
- Run accessibility audits in CI to catch regressions

### Page Performance

Measure [Core Web Vitals](https://developers.google.com/search/docs/appearance/core-web-vitals) (LCP, FID/INP, CLS) during development using the [Grafana k6 browser module](https://grafana.com/docs/k6/latest/using-k6-browser/).

**Reference implementation:** The MBNXT app (`Mobile-Next/next-pwa-app`) has a [k6 Core Web Vitals workflow](https://github.yourcompany.com/Mobile-Next/next-pwa-app/blob/main/apps/test/k6-cwv-test/README.md) that runs via GitHub Actions on PRs or manually. Use this as the template for other projects.

### Load Tests

Measure how pages and backend APIs behave under expected and peak traffic using [Grafana k6](https://grafana.com/docs/k6/latest/).

**Reference implementation:** The [load-test repository](https://github.yourcompany.com/Mobile-Next/load-test) contains k6 scripts that test pages and basic flows at 4-5x regular traffic. These are typically run before peak seasons in coordination with MBNXT Platform and Cloud teams.

---

## Key Principles

1. **One test level per behavior.** Avoid testing the same behavior at multiple levels. If a unit test covers the logic, don't duplicate it in an E2E test.
2. **E2E is the last resort.** E2E tests are slow, flaky, and expensive. Use them only for critical user journeys that cannot be validated at a lower level.
3. **Automation is part of the ticket.** Tests are included in the Acceptance Criteria, not filed as follow-up work.
4. **Red pipeline = blocker.** A failing test must be investigated and fixed before merging or releasing.
