# Quality Accountability Framework — Executive Overview

## Quality Vision

YourCompany engineering ships features and automated tests together as a single deliverable — never as separate follow-ups. AI removes the friction from quality activities and helps driving quality accountability. Product Managers own acceptance criteria, and QA role evolves from test execution to quality strategy. Our goal is Quality-first Engineering, heavily supported by AI across all stages from the development process.

---

## Quality Accountability Model

Six main stages define who owns what across the development lifecycle. Each role has explicit responsibilities at every stage. For details on QA Tribe structure (QA Platform teams, Embedded QAs, enablement model), see [QA Tribe Structure](https://yourcompany.atlassian.net/wiki/spaces/QAT/pages/82111430658/QA+Tribe+Structure).

**Note:** Many squads do not have Embedded QAs. In those cases, Engineers handle the Embedded QA responsibilities listed below, and the correspondent QA Platform Team remains the point of contact for consultation, enablement, and Test Strategy alignment.

| Stage | Engineering Squad | Product Manager | Embedded QA | QA Platform Team |
|-------|-------------------|-----------------|-------------|------------------|
| **1. Backlog Refinement & Sprint Planning** | Lead discussion; draft AC during ticket creation; ensure clarity of requirements before Sprint starts; raise technical risks or unclear specs early; automation is part of ticket scope | Own AC quality and sign-off; ensure AC covers edge cases and error scenarios; explicitly acknowledge test automation as part of ticket scope; be present during refinement to answer questions | Validate AC completeness; flag missing edge cases and test scenarios; ensure automation is part of the main ticket's AC, not a follow-up | Consult on automation feasibility, tooling, and test level alignment |
| **2. PR Standards** | Include tests matching AC; clear description with validation steps; no coverage reduction; evaluate CodeRabbit reviews; validate AI-generated code/tests; test on local or preview environment | Validate features against AC in a separate environment for non-trivial/high-impact changes; raise concerns about missing behavior directly on the ticket; do not close tickets with missing required automation | Review PRs for coverage, test design, and AC alignment; approve only when AC are fully met | Review when required by CODEOWNERS or on request; support when CI or cross-squad suites are impacted |
| **3. CI Ownership** | Monitor PR-level CI and main branch builds; investigate and fix failures; keep CI green — no long-term red states | Understand that a red CI pipeline is a blocker; must not be ignored or skipped | Monitor CI status; support Engineers on failure analysis; escalate flaky or infra issues to QA Platform | Own CI workflow stability and test infrastructure; fix flaky tests and broken pipelines; respond quickly to escalations |
| **4. Release Readiness** | Own release readiness; address failing tests before release; communicate readiness to QA and stakeholders; ensure regression testing is performed | Do not push for release if Engineers or QA have flagged unresolved quality issues; participate in release readiness checks; confirm delivered scope matches AC; ensure regression testing is accounted for in Sprint planning | Ensure valid failures are analyzed and resolved before release; support Engineers in failure analysis | Maintain regression infrastructure; resolve flaky or infrastructure-related issues |
| **5. Monitoring (Post-Deploy)** | Stay aware of production monitoring results; fix product-side causes when incidents surface | Stay informed of monitoring results and understand business impact; help prioritize fixes for recurring production issues | Actively track monitoring results; validate and reproduce failures; create or trigger incidents in IMOC | Maintain monitoring pipelines and test reliability; investigate false positives or infra issues |
| **6. Incident Management & Review** | Own root-cause fixes; ensure code and tests are updated; create follow-up automation tasks if test gaps are identified | Participate in Incident Review meetings; understand root cause and business impact; ensure follow-up tasks (including test coverage) are captured in backlog and prioritized | Participate in Incident Review; add or update tests covering the incident scope; explore automation gaps ("did we have coverage?", "why didn't it catch this?"); ensure test improvements are tracked and linked to incidents | Support root-cause analysis for automation or CI issues; provide monitoring and CI history data for review |

---

## AI-Assisted Quality Skills

Each accountability stage maps to a Claude Code skill that automates or assists the quality activity.

| Stage | Skill | Purpose | Pass/Fail Output |
|-------|-------|---------|------------------|
| 1. Backlog Refinement & Sprint Planning | `backlog-refinement` | Validate ticket AC, test scope, sprint readiness | Ready/Needs Refinement/Blocked per ticket; velocity dashboard; sprint readiness summary |
| 2. PR Standards | `pr-standards` | Pre-merge quality gate: AC alignment, coverage | Pass/Fail: AC-to-test mapping, coverage delta, PR contract, AI-code review |
| 3. CI Ownership | `ci-ownership` | Classify CI failures, root cause analysis | Failure classification (product bug/test bug/flaky/infra); CI health dashboard |
| 4. Release Readiness | `release-readiness` | Pre-release validation + regression prioritization | Release readiness: Go/No-Go with blocking issues list |
| 5. Monitoring (Post-Deploy) | `production-monitoring` | Post-deploy analysis: findings, coverage gap matrix, generated tests, remediation plan |
| 6. Incident Management & Review | `incident-management` | Coverage gap analysis | Gap list with recommended test additions per test level |
| Cross-cutting | `qa-test-strategy-audit` | Repository test level inventory and distribution | Test level inventory, distribution chart (Base/Middle/Top) vs industry benchmarks |
| Cross-cutting | `qa-project-report` | Per-engineer PR quality metrics | Engineer scorecard: test inclusion %, CI compliance %, PR description quality (LLM-scored) |
| Cross-cutting | `squad-quality-report` | Role-aware per-engineer + per-squad insights dashboard | HTML report with Echelon metrics, QAF signals, 4-quarter trends, work history, and data-quality audit |
| YourCompany IQ / AIDG | [`enc-markerio-triage`](https://github.yourcompany.com/QA/claude-hub/tree/main/enc-markerio-triage) | AI-assisted triage of Marker.io bug reports | Auto-generated steps to reproduce + automated validation on your QA platform |

These skills and the Quality Accountability Framework are available in the [QA/claude-hub](github.yourcompany.com/QA/claude-hub) repository — a broader QA Tribe Marketplace of 20+ Claude Code plugins for testing, contract testing, release management, time logging, and more. Browse all: [github.yourcompany.com/QA/claude-hub](https://github.yourcompany.com/QA/claude-hub)

---

## Measurement

### Metric Thresholds

| Metric | Green | Yellow | Red | Source |
|--------|-------|--------|-----|--------|
| % Code PRs with test changes | >= 50% | 25-49% | < 25% | `qa-project-report` |
| % PRs merged with failing CI | <= 5% | 6-15% | > 15% | `qa-project-report` |
| PR description quality (1-5) | >= 3.0 | 2.0-2.9 | < 2.0 | `qa-project-report` |
| Test level distribution | Aligned with pyramid (70%+ base) | Moderate imbalance | Heavy reliance on E2E, minimal base of unit tests | `qa-test-strategy-audit` |

---

## Related Documents

| Document | Audience | Purpose |
|----------|----------|---------|
| [EM/Tribe Leader Guide](2-em-tribe-leader-guide.md) | Engineering Managers, Tribe Leaders | Enforcement playbook: per-stage checklists, how to read quality reports, individual feedback templates, escalation framework |
| [Product Manager Quality Guide](3-pm-quality-guide.md) | Product Managers | PM responsibilities at each stage, AC writing standards, relevant AI skills |
| [Engineer Handbook](4-engineer-handbook.md) | Engineers | Daily reference: PR standards, test expectations, skill catalog, decision trees |
| [Test Level Decision Tree](5-test-level-decision-tree.md) | Engineers, QAs | Which test level to use for FE, Mobile, and BE changes — including Merchant Center and MBNXT specifics |

---

## Rollout Plan

| Timeline | Milestone | Success Criteria |
|----------|-----------|------------------|
| Week 1 | Framework published; shared with QA Tribe leaders (Ece, Bogdan) | Framework repo accessible; leaders confirm receipt |
| Week 2-4 | Tribe leaders onboard squads; skills adopted per squad | Squad leads briefed; engineers using skills in daily workflow |
| Week 5+ | Weekly `qa-project-report` generated; trends tracked | Reports generated without manual intervention; week-over-week data available |
| Quarterly | Thresholds reviewed and tightened based on trend data | Written threshold update with before/after comparison; communicated to all squads |
