# Engineering Manager & Tribe Leader Guide

This guide provides the tools, checklists, and frameworks EMs and Tribe Leaders need to enforce quality accountability across their squads. It complements the [Engineer Handbook](4-engineer-handbook.md) and the [Executive Overview](1-executive-overview.md).

---

## 1. Per-Stage Enforcement Checklist

The Quality Accountability Model defines 6 main stages from the development process. For each stage, the tables below specify what to verify, when to escalate, and who owns what.

**Squads without Embedded QA:** Engineers handle the Embedded QA responsibilities listed below. The correspondent QA Platform Team remains the point of contact for consultation, enablement, and Test Strategy alignment. See [QA Tribe Structure](https://yourcompany.atlassian.net/wiki/spaces/QAT/pages/82111430658/QA+Tribe+Structure).

### Stage 1 — Backlog Refinement & Sprint Planning

| What to Verify | Owner | When to Escalate |
|---|---|---|
| Every ticket has explicit, testable Acceptance Criteria | Engineers/EMs write AC during ticket creation; PM owns sign-off; use `/backlog-refinement` for AI-assisted validation. Embedded QA validates completeness. | AC is vague or missing edge cases after refinement |
| Edge cases and error scenarios are documented in the ticket | PM + Engineers + Embedded QA | Repeated tickets entering sprint without edge cases |
| Test scope is defined — which test levels are needed (unit, API, E2E, etc.) | Engineers + Embedded QA | No test scope defined and ticket is pulled into sprint |
| Automation is part of the ticket scope, not a follow-up task | EM (enforces), PM (accepts) | Engineers or PMs routinely defer automation to separate tickets |
| Sprint capacity accounts for regression testing | EM + PM | Regression work is consistently unplanned or squeezed out |

**Skill**: `/backlog-refinement` — run with EM role for sprint-level readiness view, risk distribution, and velocity-based scope validation.

**EM action**: Spot-check 2-3 tickets per sprint during planning. If AC quality is consistently low, raise with the PM directly. If it persists for 2+ sprints, escalate to Tribe Leader.

### Stage 2 — PR Standards

| What to Verify | Owner | When to Escalate |
|---|---|---|
| PR description clearly explains changes and includes steps to validate AC | Engineer | Average PR description quality score drops below 2.0 |
| PR includes tests at the appropriate level matching AC | Engineer (writes), Reviewer (validates) | Code PRs consistently ship without test files |
| At least 1 engineer validates AC during review | Reviewer | PRs are rubber-stamped without AC validation |
| No reduction in test coverage | Engineer + Reviewer | Coverage drops on consecutive PRs |
| Engineers test on local or Encore preview environment; attach screenshots/recordings | Engineer | PRs merged without evidence of local testing |
| PM validates features against AC in a separate environment (non-trivial/high-impact) | PM | PM not validating features before release; closing tickets with missing automation |
| CodeRabbit suggestions are evaluated and addressed | Engineer | Suggestions are routinely dismissed without justification |
| AI-generated code/tests are reviewed and validated before merge | Engineer + Reviewer | AI-generated code merged without human review |
| Embedded QA reviews PRs for coverage, test design, and AC alignment | Embedded QA | QA approval given without verifying AC are fully met |

**Skill**: `/pr-standards` — engineers run before requesting review; EMs use for aggregate view across squad PRs and recurring pattern detection.

**EM action**: Review the weekly `qa-project-report` for test inclusion rates and PR description quality. Address individuals below threshold within 1 week.

### Stage 3 — CI Ownership

| What to Verify | Owner | When to Escalate |
|---|---|---|
| CI pipeline is green before merge | Engineer | PRs merged with failing CI |
| Failures are investigated and fixed, not skipped or retried blindly | Engineer | Tests disabled or marked as skipped without a linked fix ticket |
| No long-term red states on main branch | EM + Engineer | Pipeline red for >4 hours |
| Flaky tests are tracked and addressed | QA Platform Team + Engineer | Flaky test count growing without resolution |

**Skill**: `/ci-ownership` — classifies failures (product bug/test bug/flaky/infra) with cited log evidence. Use with EM role for CI health dashboard, green rate trends, and recurring offenders.

**EM action**: CI red for >4 hours triggers immediate investigation. No new PRs should be merged until the pipeline is green. If the owning engineer is unavailable, the EM assigns another engineer.

### Stage 4 — Release Readiness

| What to Verify | Owner | When to Escalate |
|---|---|---|
| All failing tests are addressed before release | Engineer | Release pushed with known test failures |
| Regression testing is completed | Embedded QA + Engineer | Regression skipped due to time pressure |
| PM does not push for release if quality issues are flagged | PM | PM overrides quality flags without resolution |
| Release notes and rollback plan are documented | Engineer + EM | No rollback plan for high-risk releases |

**Skill**: `/release-readiness` — AI-assisted regression prioritization based on code churn and business criticality. Provides Go/No-Go recommendation with blocking issues.

**EM action**: Review release readiness output before approving release. If a PM pushes for release over quality objections, escalate to Tribe Leader immediately.

### Stage 5 — Monitoring (Post-Deploy)

| What to Verify | Owner | When to Escalate |
|---|---|---|
| Production monitoring results are reviewed after deploy | Engineer + Embedded QA | Monitoring failures ignored post-deploy |
| Failures are validated and reproduced | Engineer | Alert fatigue — failures dismissed without investigation |
| IMOC incidents are created when confirmed | Engineer + EM | Confirmed production issue with no incident created |
| Monitoring coverage matches critical user journeys | QA Platform Team | New critical journeys deployed without monitoring |

**Skill**: `/production-monitoring` — post-deploy analysis: correlates production issues with recent changes, identifies coverage gaps by Agile Testing Quadrant, generates regression tests. Platform-adaptive: works with Grafana, Sentry, ELK, Datadog, or any monitoring tool the team uses.

**Dashboards**: The [E2E Monitoring Dashboards](https://yourcompany.atlassian.net/wiki/spaces/QAT/pages/82399985869/) provide at-a-glance suite health. The Business Dashboard shows pass/fail per suite; the Technical Dashboard surfaces flaky tests, repeat offenders, and skipped test trends — useful for spotting quality drift between sprints.

**EM action**: Ensure on-call rotation includes monitoring review responsibility. Check weekly that monitoring alerts are being actioned, not ignored.

### Stage 6 — Incident Management & Review

| What to Verify | Owner | When to Escalate |
|---|---|---|
| Root cause is identified with code and test fixes | Engineer | Incident closed without root-cause fix |
| Coverage gap analysis is performed ("did we have coverage?", "why didn't it catch this?") | QA Platform Team + Engineer | No gap analysis in incident review |
| Follow-up automation tasks are tracked and linked to the incident | EM + QA Platform Team | Automation follow-ups not created or left untracked |
| Incident review is completed within SLA | EM | Review delayed beyond SLA |

**Skill**: `/incident-management` — post-incident coverage gap analysis. Identifies what testing was missing and recommends test additions per level. Requires access to the repo.

**EM action**: Ensure every incident review includes a coverage gap analysis. Track follow-up automation tasks in Jira and verify completion within the next sprint.

---

## 2. Sprint Planning Quality Gate

Use this checklist during sprint planning to validate that tickets meet quality standards before entering the sprint.

### AC Completeness Checklist

- [ ] **AC is present and testable** — Each acceptance criterion can be verified with a clear pass/fail outcome
- [ ] **Edge cases identified** — Error states, boundary values, empty states, and permission scenarios are documented
- [ ] **Test scope defined** — The ticket specifies which test levels are needed (unit, component, API, E2E, visual regression, contract)
- [ ] **Automation is part of the ticket, not a follow-up** — The Definition of Done includes automated tests shipping with the feature
- [ ] **Use `/backlog-refinement` skill to validate** — Run the skill against the sprint to get automated readiness assessment per ticket

### Red Flags During Planning

| Red Flag | Action |
|---|---|
| "We'll add tests later" | Block the ticket. Automation is part of the deliverable. The **only** exception is production hotfixes (see below). |
| AC says only "Feature works as expected" | Send back to PM for specific, testable criteria. |
| No edge cases listed | QA or Engineer must add edge cases before the ticket enters sprint. |
| Test scope is "E2E only" for a logic change | Challenge the test level — unit or API tests may be more appropriate. |
| AC completeness not validated before sprint | Flag to EM. Embedded QA (or Engineers in squads without QA) should validate AC in refinement. Use `/backlog-refinement` as a fallback. |

### Exception: Production Hotfixes

The "automation ships with the feature" rule has **one exception**: Production hotfixes where the urgency of restoring service prevents including tests in the same PR. No other scenario qualifies — rushed features, tight deadlines, and sprint pressure are not valid reasons.

**EM responsibilities for hotfix exceptions:**
1. Verify the PR is genuinely a Production hotfix (incident-driven, not a feature rush)
2. Ensure a follow-up Jira ticket for missing tests is created and linked **before merge**
3. Prioritize the follow-up in the current or next sprint — never let it sink to the backlog
4. Track completion and escalate if the follow-up is not closed within one sprint

---

## 3. PR Review Quality Gate

What to check beyond code correctness when reviewing or auditing PRs.

### PR Review Checklist

- [ ] **PR description explains what and why (score >= 3)** — Description is clear enough for someone unfamiliar with the ticket to understand the change
- [ ] **Test files included for code changes** — Code-only PRs without tests are flagged
- [ ] **Tests at appropriate level (not defaulting to E2E)** — Unit/component tests for logic, API tests for endpoints, E2E only for critical journeys
- [ ] **CI passing** — All pipeline checks are green before merge
- [ ] **CodeRabbit suggestions addressed** — Suggestions are either applied or dismissed with a justification comment
- [ ] **Use `/pr-standards` skill to validate** — Run the skill to get an automated quality assessment with AC alignment

### PR Quality Scoring — Description Quality

| Score | Label | Criteria |
|---|---|---|
| 1 | Empty/Meaningless | No description body, or single word ("fix", "update", "wip") |
| 2 | Minimal | Only auto-generated content (CodeRabbit), or single sentence restating title |
| 3 | Adequate | Explains what changed beyond the title, some structure, reviewer context. Jira ref with brief context counts. Proportional to change size. |
| 4 | Good | Clear what AND why, mentions testing/validation approach, well-structured. For UI: mentions visual verification. |
| 5 | Excellent | Thorough explanation + AC validation steps + testing evidence + screenshots/recordings for UI changes |

---

## 4. Reading the Quality Reports

Three reports provide complementary views of quality:

- **`/qa-project-report`** — per-engineer PR quality metrics over a time period (test inclusion, CI health, PR description quality)
- **`/qa-test-strategy-audit`** — repository-level test level inventory and distribution (what test levels exist and how they compare to industry benchmarks)
- **`/squad-quality-report`** — role-aware per-engineer + per-squad insights dashboard integrating Echelon productivity metrics, QAF quality signals, PR content classification, and 4-quarter trends (see [Squad Quality Report](#squad-quality-report-squad-quality-report) section below)

### Project Quality Report (`qa-project-report`)

Generates per-engineer metrics for a given time period and set of repositories.

| Metric | What It Measures | Why It Matters |
|---|---|---|
| **% Code PRs with test changes** | Percentage of PRs that modify source code and also include test file changes | Measures whether engineers add tests alongside their code changes |
| **% PRs merged with failing CI** | Percentage of merged PRs where CI was not green at merge time | Measures CI discipline — merging with failures erodes pipeline trust |
| **PR description quality (avg)** | Average description quality score (1-5 scale) across all PRs | Measures communication quality and review effectiveness |

**Thresholds** — gradual, designed for progressive improvement. Squads are not expected to hit green immediately.

| Metric | Green | Yellow | Red |
|---|---|---|---|
| % Code PRs with tests | >= 50% | 25-49% | < 25% |
| % PRs with failing CI | <= 5% | 6-15% | > 15% |
| Avg description quality | >= 3.0 | 2.0-2.9 | < 2.0 |

### Test Strategy Audit (`qa-test-strategy-audit`)

Scans a repository to inventory all test levels, classify every test file, and produce a distribution chart compared to industry benchmarks (Google Test Pyramid 70/20/10, Google SWE Book 80/15/5).

| Section | What It Shows |
|---|---|
| **Repository Summary** | Project type, test file counts per level, frameworks detected, missing levels |
| **Test Level Inventory** | File count per test level (Unit, Component Test, Visual Regression, API, Contract, E2E Web, E2E Mobile, UI Mobile, Performance) |
| **Distribution Chart** | Base (Unit) / Middle (Component, Visual Regression, API, Contract) / Top (E2E) percentage distribution |

Use this report when you suspect the squad is defaulting to E2E with minimal unit/API tests, or to assess overall test maturity of a repository.

### Squad Quality Report (`squad-quality-report`)

The Squad Quality Report provides **per-engineer and per-squad dashboards** aligned to role and seniority. Unlike `qa-project-report` (which focuses on PR quality metrics for a given set of repositories), the squad report integrates Echelon productivity data, QAF quality signals, PR content classification, and work history into a **cohesive view of engineer and squad performance** — tailored by role.

**Who runs it:** EMs and Tribe Leads

**When to run it:**
- Friday afternoons to prepare for the following week's 1:1s
- Quarterly to feed into review cycles
- When onboarding a new engineer or spinning up a new squad — establishes a baseline

**What you'll see:**
- **Squad cards** at the top — squad-level rollup tiles linking to engineer detail cards
- **Engineer cards** — one per person, structured by their profile's metric sections:
  - Engineering Managers: squad rollup + personal activity + QAF quality signals + content breakdown
  - Automation QEs (Staff / Senior / Mid / Junior): activity + efficiency + effectiveness + QAF signals + content breakdown + delivery flow
  - Manual QA: activity + delivery flow
- **4-quarter trend sparklines** showing trajectory per metric, with trend arrows (↑ / → / ↓)
- **Work history** — PRs (with state badges: open vs. merged, content classification) and Jira tickets per engineer
- **Allocation notes** — narrative context (e.g. "on-call rotation Q1") surfaced inline when present

**How to interpret trends:**
- Upward arrow (↑) = improvement over 4 quarters
- Flat arrow (→) = steady performance
- Downward arrow (↓) = decline — check for context (role change, temporary load shift, on-call rotation)
- Suppressed arrow = no historical baseline (honest — avoids fake growth from zero)

**Corrections workflow (no code changes required):**
- PR content classification wrong? Edit `data/pr-overrides.yaml` to override individual PRs
- Context missing from an engineer's card? Add narrative to `data/allocation-notes.yaml`
- Both are optional and reusable across runs

**Data-quality audit:**
The pipeline validates data quality in `output/<scope>/audit-zeros.md`. Every metric is classified as `real_activity`, `real_zero`, `suspicious_zero`, or `na_by_profile`. Hard validations gate the pipeline (exit non-zero on failure); suspicious zeros are warnings only — they almost always boil down to 1-PR edge cases or Echelon-vs-GitHub cross-source mismatches, not pipeline bugs.

**Skill:** `/squad-quality-report` — start in Claude Code and follow the pre-run checklist in `skills/squad-quality-report/SKILL.md`

### How to Identify Trends

1. **Week-over-week comparison** — Is the metric improving, stable, or declining? A single bad week is noise. Two consecutive weeks in the same direction is a trend.
2. **Individual patterns** — Look for engineers who are consistently in red across multiple weeks. This signals a need for a 1:1 conversation, not a broadcast message.
3. **Squad-level patterns** — If the entire squad is in yellow or red, the issue is likely systemic (unclear expectations, tooling gaps, capacity pressure) rather than individual.
4. **Test level imbalance** — Run `/qa-test-strategy-audit` on the repo to see the full test level inventory and distribution. Review findings with the QA Platform Team.

---

## 5. Escalation Framework

Clear escalation paths prevent quality issues from festering. Escalation is not blame — it is a signal that additional support or authority is needed.

### Metric-Based Escalation

| Condition | Action | Owner |
|---|---|---|
| Yellow metrics for 2+ consecutive weeks | EM addresses with the individual engineer in 1:1 | EM |
| Red metrics for 2+ consecutive weeks | EM escalates to Tribe Leader with context and proposed action plan | EM -> Tribe Leader |
| Red metrics for 4+ consecutive weeks | Tribe Leader escalates to QA Director with summary and actions taken | Tribe Leader -> QA Director |

### Incident-Based Escalation

| Condition | Action | Owner |
|---|---|---|
| CI red for > 4 hours | Immediate investigation. No new PRs merged until resolved. EM assigns an owner if the original author is unavailable. | EM |
| Production monitoring alert unactioned for > 2 hours | EM follows up with the on-call engineer. If unresolved, escalate to Tribe Leader. | EM |
| Incident review not completed within SLA | EM escalates to Tribe Leader. | EM -> Tribe Leader |
| Repeated incidents in the same area without coverage improvement | Tribe Leader raises with QA Director for systemic review. | Tribe Leader -> QA Director |

### Escalation Communication Template

When escalating, include:

1. **What**: Which metric or incident triggered the escalation
2. **Data**: Specific numbers, dates, and duration
3. **Actions taken**: What the EM has already tried
4. **Ask**: What additional support or authority is needed

> Example: "Test inclusion for Squad X has been in red (< 25%) for 3 consecutive weeks. I've had 1:1s with the two engineers with the lowest rates and identified that they lack familiarity with the API test framework. I've arranged pairing sessions with the QA Platform Team. Escalating for visibility and to request prioritization of a squad-level enablement session."

---

## 6. AI Skills Adoption

How to introduce the Quality Accountability Framework skills to your squad and drive adoption.

### Rollout Steps

| Step | Action | Details |
|---|---|---|
| 1 | **Share the [Engineer Handbook](4-engineer-handbook.md)** | Distribute the handbook to all engineers. Allow 1 week for review. |
| 2 | **Demo skills in a team meeting** | Live demo of `/backlog-refinement` during refinement and `/pr-standards` during a PR review. Seeing it in action is more effective than documentation. |
| 3 | **Set expectations** | `/pr-standards` before every merge. `/backlog-refinement` during every refinement session. Make this part of the team working agreement. |
| 4 | **Track adoption via `qa-project-report`** | Monitor quality metrics in reports. Follow up with individuals who are not meeting expectations. |

### Adoption Troubleshooting

| Issue | Resolution |
|---|---|
| Engineers forget to run skills | Add a reminder to the refinement agenda and team working agreement |
| Skills produce false positives | Report to QA Platform Team for tuning. Do not let false positives erode trust in the tools. |
| Engineers see skills as overhead | Reinforce that skills save time by catching issues earlier. Share examples where a skill caught a real gap. |
| Skills not installed in the repo | Coordinate with QA Platform Team for plugin installation |
| Low engagement after 2 weeks | Discuss in retro. Identify specific friction points and address them. |

### YourCompany IQ / AIDG: Marker.io Bug Triage

For squads working on **your QA platform** and **AIDG** internal tools, the `enc-markerio-triage` plugin automates the triage of bugs reported through Marker.io. Internal users submit issues via Marker.io with session recordings, but the volume and lack of structured information can overwhelm the team.

The plugin provides three skills:
- `/triage-encore-markerio-open-bugs` — batch triage all open ENC bugs with Marker.io links
- `/generate-markerio-steps-to-reproduce` — extract session replay and generate steps to reproduce (human + Playwright format)
- `/validate-jira-issue-comment-and-tag` — replay steps on your QA platform, post results with screenshot, label as `AI_Confirmed` or `AI_NotReproduced`

**EM action:** Ensure your engineers run `/triage-encore-markerio-open-bugs` regularly (e.g., weekly) to prevent backlog accumulation. Contact your QA platform lead for credentials and setup. See the [`enc-markerio-triage` README](https://github.yourcompany.com/QA/claude-hub/tree/main/enc-markerio-triage).

### Measuring Success

Adoption is successful when:

- Skills are used consistently (visible in `qa-project-report`)
- Test inclusion rates trend upward after adoption
- Engineers reference skill output in PR discussions
- Refinement sessions produce more complete AC with less back-and-forth
