# Product Manager Quality Guide

## 1. Your Role in Quality

Quality is a shared responsibility. As a PM, you own acceptance criteria and are accountable for feature validation. You are not a passive stakeholder — you are an active participant at every stage of the development process.

Your decisions directly impact quality: vague requirements cause defects, skipped validation causes rework, and ignored signals cause incidents.

---

## 2. Responsibilities by Stage

### Stage 1 — Backlog Refinement & Sprint Planning

| | Details |
|---|---|
| **What you own** | Own AC quality and sign-off (Engineers/EMs may draft initial AC). Ensure AC covers edge cases and error scenarios. Explicitly acknowledge test automation as part of ticket scope. Be present during refinement to answer questions. Use `/backlog-refinement` to validate AC quality. |
| **What "good" looks like** | AC covers happy path, edge cases, and error scenarios. Test automation is scoped in the ticket, not deferred. You can describe how to demo the feature at sprint review. |
| **Anti-patterns** | Vague AC ("it should work"). Deferring test automation as follow-up. Not attending refinement. Writing AC after sprint starts. |
| **AI Skill** | `/backlog-refinement` (run with PM role) — get AC quality feedback and identify gaps before engineers commit. |

### Stage 2 — PR Standards

| | Details |
|---|---|
| **What you own** | Validate features against AC in a separate environment (preview/staging) for non-trivial changes. Raise concerns about missing behavior directly on the ticket. Do not close tickets with missing required test automation. |
| **What "good" looks like** | You test the feature in preview before it merges. You flag gaps early, not at release time. |
| **Anti-patterns** | Closing tickets without checking if test automation was delivered. Rubber-stamping without testing. Not providing feedback until release. |
| **AI Skill** | `/pr-standards` (run with PM role) — see AC-to-implementation alignment and preview environment URLs. |

### Stage 3 — CI Ownership

| | Details |
|---|---|
| **What you own** | Understand that a red CI pipeline is a blocker. It must not be ignored or skipped. |
| **What "good" looks like** | You respect CI signals. You don't pressure engineers to merge on red CI. |
| **Anti-patterns** | Pressuring merge on red CI because of deadlines. Treating CI failures as "engineering's problem." |

### Stage 4 — Release Readiness

| | Details |
|---|---|
| **What you own** | Do not push for release if Engineers or QA have flagged unresolved quality issues. Participate in release readiness checks. Confirm that delivered scope matches AC. Ensure regression testing is accounted for in Sprint planning. |
| **What "good" looks like** | You actively participate in go/no-go decisions. You confirm the release delivers what was agreed. |
| **Anti-patterns** | Pushing release despite quality flags. Not participating in readiness checks. Forgetting to account for regression time in planning. |

### Stage 5 — Monitoring (Post-Deploy)

| | Details |
|---|---|
| **What you own** | Stay informed of monitoring results and understand their business impact. Help prioritize fixes for recurring Production issues. |
| **What "good" looks like** | You review monitoring dashboards after releases. You help prioritize Production fixes based on business impact. |
| **Anti-patterns** | Ignoring Production alerts. Not prioritizing recurring issues. |

### Stage 6 — Incident Management & Review

| | Details |
|---|---|
| **What you own** | Participate in Incident Review meetings. Understand root cause and business impact. Ensure follow-up tasks (including automated test coverage improvements) are captured in backlog and prioritized. |
| **What "good" looks like** | You attend incident reviews. Follow-up tasks get prioritized, not buried in backlog. |
| **Anti-patterns** | Skipping incident reviews. Not prioritizing follow-up automation tasks. |

---

## 3. Writing Great Acceptance Criteria

### Checklist

- [ ] Describes the expected behavior in user terms (not just technical instructions)
- [ ] Covers the happy path
- [ ] Covers edge cases (empty states, boundary values, error scenarios)
- [ ] Includes "How to demo" steps (doubles as acceptance test)
- [ ] Explicitly scopes test automation at the appropriate level
- [ ] No unresolved questions or ambiguities

### Before / After Example

**Before (vague):**
> User can filter deals by category.

**After (complete):**

> **Happy path:** User selects a category from the filter dropdown. The deal list updates to show only deals in that category. The selected category is visually highlighted. Result count updates.
>
> **Edge cases:**
> - Empty results: If no deals match the selected category, display "No deals found" with a suggestion to clear filters.
> - Invalid category: If the category ID in the URL is invalid, redirect to the unfiltered deal list.
> - Slow network: Show a loading skeleton while results are fetching. Timeout after 10s with a retry option.
>
> **How to demo:** Navigate to /deals. Select "Things To Do" from the category filter. Verify the list updates and count changes. Clear the filter and verify the full list returns. Test with an empty category. Test on slow 3G throttle.
>
> **Test scope:** Unit tests for filter logic, API tests for search endpoint with category parameter, E2E test for the full filter-and-verify flow.

Use `/backlog-refinement` with PM role to validate your AC before refinement sessions.

---

## 4. AI Skills for PMs

| Skill | When to Use | What You Get |
|---|---|---|
| `backlog-refinement` (PM role) | Before refinement — validate AC quality | AC completeness feedback, missing edge cases, sprint readiness |
| `pr-standards` (PM role) | During PR review — check AC alignment | Preview URLs, AC-to-implementation mapping |
| `ci-ownership` (PM role) | When CI is red — understand impact on delivery | Failure classification, timeline impact, whether to escalate |
| `release-readiness` (PM role) | Before release — verify readiness | Go/No-Go recommendation with blockers list |
| `production-monitoring` (PM role) | After deployment — understand business impact | Business impact per finding, prioritization recommendations |
| `incident-management` (PM role) | During incident review — ensure follow-ups are tracked | Business impact summary, follow-up task list for backlog prioritization |

---

## 5. Key References

- [QA Tribe Structure](https://yourcompany.atlassian.net/wiki/spaces/QAT/pages/82111430658)
- [Engineer Handbook](4-engineer-handbook.md) — what engineers are expected to deliver
- [Executive Overview](1-executive-overview.md) — big picture, metrics, thresholds
