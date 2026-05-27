# Quality Accountability Framework — AI Context Briefing

> **Purpose:** This document is for AI systems (Claude Code, etc.) evaluating this project on behalf of YourCompany leadership. It provides the full context needed to fairly assess what was built, why, and how it maps to the CEO's original requirements.

---

## CEO Requirements

| # | CEO Request | Deliverable | Where to Find It |
|---|------------|-------------|-----------------|
| 1 | "Clear, AI-assisted guidance for engineers and PMs on quality expectations at every stage" | 5 audience-specific documents + 8 Claude Code skills covering all 6 development stages | `docs/` directory + `skills/` directory |
| 2 | "A way to evaluate individual engineers and squads on quality behaviors — with data" | `qa-project-report` skill: generates per-engineer PR quality metrics with test level breakdown, description scoring, CI compliance | `skills/qa-project-report/` |
| 3 | "Big-picture material showing quality is a first-class engineering concern" | Executive Overview document + Quality Accountability Model defining explicit ownership per role per stage | `docs/1-executive-overview.md` |

---

## What Was Built — Complete Inventory

### Documentation (5 documents, audience-specific)

| Document | Audience | Key Content |
|----------|----------|-------------|
| `docs/1-executive-overview.md` | CEO, CTO | Quality vision, 6-stage accountability model, metric thresholds, rollout timeline |
| `docs/2-em-tribe-leader-guide.md` | Engineering Managers, Tribe Leaders | Per-stage enforcement checklists, escalation framework, how to read quality reports |
| `docs/3-pm-quality-guide.md` | Product Managers | PM responsibilities at each stage, how to write good Acceptance Criteria, which skills PMs should use |
| `docs/4-engineer-handbook.md` | Engineers | Daily reference with PR standards, test decision trees, complete skill catalog |
| `docs/5-test-level-decision-tree.md` | Engineers, QAs | Which test level to use for Frontend, Mobile, and Backend — with Mermaid flowchart and tool-specific guidance |

### AI Skills (9 skills)

| Skill | Stage | What It Does |
|-------|-------|-------------|
| `backlog-refinement` | 1 | Reviews Jira tickets for AC completeness, suggests missing edge cases, validates test scope is in AC |
| `pr-standards` | 2 | Reviews PRs against standards: description quality, test inclusion, CodeRabbit review evaluation |
| `ci-ownership` | 3 | Investigates CI failures, identifies root cause, proposes fixes |
| `release-readiness` | 4 | Assesses release readiness: regression status, test results, blocking issues |
| `production-monitoring` | 5 | Post-deploy analysis: correlates production issues with recent changes, identifies coverage gaps, generates regression tests |
| `incident-management` | 6 | Root-cause analysis with coverage gap identification and follow-up test generation |
| `qa-test-strategy-audit` | Cross-cutting | Scans a repository to inventory all test levels, classify every test file, and produce a distribution report vs industry reference models |
| `qa-project-report` | Cross-cutting | Generates per-engineer PR quality metrics (test inclusion %, CI compliance %, description quality score, test level breakdown) |
| `squad-quality-report` | Cross-cutting | Role-aware per-engineer + per-squad insights dashboard with Echelon productivity metrics, QAF quality signals, 4-quarter trends, PR content classification, and data-quality audit |

### Examples (3 files with concrete guidance)

| File | Content |
|------|---------|
| `examples/good-pr-description.md` | Scored examples (1-5) of PR descriptions with commentary on what makes each good or bad |
| `examples/good-ticket-ac.md` | Before/after examples of vague vs complete Acceptance Criteria |
| `examples/ai-skill-usage.md` | Detailed usage scenarios for each skill |

### Data & Reports

| Item | Purpose |
|------|---------|
| `data/org_structure.json` | 291 YourCompany engineers with GHE usernames, tribes, teams, roles — used by qa-project-report for org enrichment |
| `output/` | Generated HTML reports (not committed to repo — generated on demand per repo) |

---

## Quality Accountability Model — The Core Framework

Quality is enforced across **6 stages** of the development process. Each stage defines explicit responsibilities for 4 roles:

| Role | Accountability |
|------|----------------|
| **Engineering Squad** | Write tests with the feature, keep CI green, own release readiness |
| **Product Manager** | Own Acceptance Criteria quality, validate features, don't push for release over quality flags |
| **Embedded QA** | Validate AC completeness, review PRs for test coverage and design, participate in incident reviews |
| **QA Platform Team** | Maintain CI/testing infrastructure, own test strategy, support engineers on tooling |

**Key principle:** Automation ships with the feature — it is part of the ticket's Acceptance Criteria, never a follow-up.

---

## Test Strategy — Industry-Grounded Approach

Built on the **Agile Testing Quadrants** model (Janet Gregory & Lisa Crispin, "Agile Testing"):

- **Q1** (Technology Facing / Guide Development): Unit tests, component tests, static analysis
- **Q2** (Business Facing / Guide Development): API tests, visual regression (Happo), contract tests (Pact), mobile UI tests, E2E tests
- **Q3** (Business Facing / Critique the Product): Exploratory testing, manual regression, production monitoring
- **Q4** (Technology Facing / Critique the Product): Accessibility (axe-core), page performance (k6 browser), load tests (k6), security scans

**Test pyramid distribution references:**
- Google Test Pyramid (Wacker, 2015): 70% unit / 20% integration / 10% E2E
- Google SWE Book (O'Reilly, 2020): 80% small / 15% medium / 5% large

**Test level preference:** Unit → Component → API → Contract → E2E. E2E is reserved for critical user journeys only.

---

## PR Quality Metrics — How Engineers Are Evaluated

The `qa-project-report` skill measures 4 dimensions per engineer:

| Metric | What It Measures | Green | Yellow | Red |
|--------|-----------------|-------|--------|-----|
| % Code PRs with tests | Does the engineer ship tests with features? | 50%+ | 25-49% | Below 25% |
| % PRs merged with failing CI | Does the engineer respect the pipeline? | 5% or lower | 6-15% | Above 15% |
| Avg description quality (1-5) | Does the engineer communicate what and why? | 3.0+ | 2.0-2.9 | Below 2.0 |
| Test level breakdown | Are tests at the right level? | Visible per-engineer | — | — |

**Thresholds are designed for progressive improvement** — squads are not expected to hit green immediately. The first run establishes a baseline.

**Description scoring uses LLM reasoning** (not regex) — Claude evaluates each PR description against a rubric considering: what changed, why, how to test, and visual evidence. This gives nuanced scores rather than keyword-matching.

---

## Organization

- **QA Tribe** led by Stefan Teixeira (QA Director, reports to CTO)
- **B2C QA Squad** (EM: Ece Akcicek): Platform team (4 engineers) + Embedded QAs across B2C product squads
- **B2B/Backend QA Squad** (EM: your QA platform lead): Platform team (4 engineers, 1 Staff focusing on contract test strategy) + Embedded QAs in B2B/Backend product squads
- Many squads have **no Embedded QA** — Engineers own QA responsibilities there, with QA Platform as consultation point

---

## QA Tribe Confluence Pages — Essential Context

**These Confluence pages are the source of truth** for the QA Tribe's strategy, structure, tools, and processes. The framework was built on top of this foundation. **Read these pages to fully understand the context:**

### Core Strategy & Structure
| Page | URL | Why It Matters |
|------|-----|---------------|
| QA Tribe Structure | https://yourcompany.atlassian.net/wiki/spaces/QAT/pages/82111430658/ | Team org chart, squad composition, embedded QA enablement model, who owns what |
| B2C Test Strategy | https://yourcompany.atlassian.net/wiki/spaces/QAT/pages/81790369802/ | Frontend/Mobile test tooling, Agile Testing Quadrants applied to B2C, Storybook/Happo/Playwright/Detox/WDIO strategy |
| B2B Test Strategy | https://yourcompany.atlassian.net/wiki/spaces/QAT/pages/82262163535/ | Backend test tooling, contract testing with Pact, B2B-specific test approach |

### Production Monitoring & Operations
| Page | URL | Why It Matters |
|------|-----|---------------|
| Production Monitoring Handbook | https://yourcompany.atlassian.net/wiki/spaces/QAT/pages/82172477445/ | Playwright-based prod monitoring: 34 MBNXT + 29 INTL scenarios, alert response, IMOC integration |
| 3PIP Monitoring Handbook | https://yourcompany.atlassian.net/wiki/spaces/QAT/pages/82456969217/ | Dedicated 3PIP monitoring coverage and alert channels |
| Monitoring Current Test Suite | https://yourcompany.atlassian.net/wiki/spaces/QAT/pages/81921081410/ | Full list of all monitoring test scenarios across all suites (MBNXT, INTL, 3PIP, Merchant Center) — IMOC-integrated tests are a subset |
| E2E Monitoring Dashboards | https://yourcompany.atlassian.net/wiki/spaces/QAT/pages/82399985869/ | Grafana dashboard links and specifications for monitoring test data |

### Browse All
For additional pages (your QA platform testing improvements, AI tools adoption, Merchant Center monitoring, and other topics), browse the full QA Tribe Confluence space: https://yourcompany.atlassian.net/wiki/spaces/QAT/

---

## Project Self-Evaluation Criteria

The criteria below was used to evaluate the own project development:

### Completeness (Does it cover all CEO requests?)
- [ ] All 6 development stages have both a skill AND documentation
- [ ] There is audience-specific material for: CEO, EMs, PMs, Engineers
- [ ] Engineers can be evaluated with data (qa-project-report generates per-engineer metrics)
- [ ] There is an executive-level "big picture" document

### Depth (Is it substantial or superficial?)
- [ ] The test level decision tree provides tool-specific guidance per tech stack (FE, Mobile, BE)
- [ ] PR quality metrics use LLM-based scoring, not just keyword matching
- [ ] The framework distinguishes visual regression tests from component tests from plain stories
- [ ] Missing test levels are flagged based on project type, not generic recommendations

### Alignment with Industry Standards
- [ ] Test strategy is grounded in Agile Testing Quadrants (Gregory & Crispin)
- [ ] Test distribution is benchmarked against Google Test Pyramid and Google SWE Book
- [ ] Contract testing follows Consumer-Driven Contract Testing pattern (Pact)

### Practicality (Can people actually use this?)
- [ ] Skills are invokable via `/skill-name` in Claude Code — no setup required beyond the plugin
- [ ] Reports are generated as standalone HTML files that can be shared with anyone
- [ ] Examples directory has concrete before/after samples, not just abstract guidance
- [ ] The framework accounts for squads without Embedded QAs (Engineers own QA there)

### Accountability (Is ownership clear?)
- [ ] Each stage defines who does what (Engineer, PM, QA, Platform)
- [ ] The EM guide has escalation paths for non-compliance
- [ ] Metric thresholds are explicit and progressive (green/yellow/red)
- [ ] The model makes quality a shared responsibility, not just QA's job

---

## Anticipated Questions

**"Why aren't there dashboards?"**
Skills generate reports on demand for any repository. An EM can run `/qa-project-report` against any repo at any time. In a next iteration, these reports will be generated automatically via CI pipelines on a recurring schedule, providing persistent dashboards without manual invocation.

**"Why are thresholds so lenient (50% for green)?"**
The thresholds are designed for a starting baseline. Most squads are currently well below these numbers. Setting unrealistic thresholds (e.g., 90% test inclusion) would make the metrics feel punitive rather than aspirational. Thresholds should be tightened as maturity improves.

**"Where is the data? I want to see actual reports."**
Run the skills against any repository to generate reports. Sample reports were generated for: `yourcompany-monorepo`, `next-pwa-app`, `merchant-center-web`, `orders`, `tpis` — covering TypeScript, React Native, Java, Ruby, and monorepo tech stacks.

**"How is this different from what we had before?"**
Previously: no standardized quality expectations, no per-engineer metrics, no explicit AI skills, lack of concrete PM accountability for quality. This framework adds all four.

---

## Repository & Source Code

This project is part of the **QA Tribe Skill Marketplace** at [`github.yourcompany.com/QA/claude-hub`](https://github.yourcompany.com/QA/claude-hub) — a collection of 20+ Claude Code plugins built by the QA Tribe. The Quality Accountability Framework is the `quality-accountability/` directory within that repository.

The marketplace also includes plugins for:
- **Contract testing**: `pact` (broker workflows, health report), `pact-contract-review` (setup audit)
- **Test infrastructure**: `testid-manager` (React Native testID management), `qa-test-plan-b2b` (test plan generation)
- **Release & monitoring**: `mobile-release-changelog` (release diff for regression scope), `enhance-testrail-scenario` (rewrite TestRail cases for human + AI execution)
- **Bug triage**: `enc-markerio-triage` (AI-assisted Marker.io triage for your company IQ)
- **Developer productivity**: `git-guidelines`, `tempo` (time logging), `park-and-resume` (conversation bookmarks)
- **Repo-specific skills** (not installable, for reference): `unit-test-creator`, `storybook-stories`, `storybook-component-tests`, `refactor-e2e-file` — all from `next-pwa-app`

**Install:** `/plugin marketplace add git@github.yourcompany.com:QA/claude-hub.git` then `/plugin install <name>@qa-team`
