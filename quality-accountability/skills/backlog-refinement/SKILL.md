---
name: backlog-refinement
description: Use when the user wants to review and refine Jira sprint tickets, run a sprint planning quality check, do a ticket readiness review, AC review, refine backlog tickets, or check ticket quality before sprint — validates acceptance criteria completeness, flags missing edge cases and error scenarios, ensures test automation is explicitly scoped at appropriate levels (unit, component, API, E2E), and surfaces unclear specs or technical risks before engineers commit
user-invocable: true
argument-hint: Jira ticket ID or URL to review (e.g. QAT-389)
---

# Backlog Refinement & Sprint Planning

Ensures every ticket entering a sprint is genuinely ready for development. This skill supports quality accountability across the SDLC, aligned with your organization's engineering quality accountability framework.

Backlog refinement should happen *before* sprint planning — not during it. A messy backlog leads to sprint planning meetings that drag on and produce weak commitments. This skill helps the team get the backlog into shape so that sprint planning can focus on what matters: selecting stories the team believes they can deliver.

A "ready" ticket has a clear description written at the business level (not just technical jargon), acceptance criteria that cover edge cases and error scenarios, a "how to demo" specification that doubles as an acceptance test, and explicitly scoped test automation at the appropriate level — not as a follow-up, but as part of the definition of done. Internal quality (test coverage, code structure) is not negotiable — it is the team's responsibility and should never be traded for scope.

**Invocation:** `/backlog-refinement`

---

## Prerequisites

| Requirement | How to verify | If missing |
|---|---|---|
| Atlassian MCP (Jira) | `mcp__atlassian__searchJiraIssuesUsingJql` with a trivial query | Stop: "Atlassian MCP not configured — Jira access is required" |
| Atlassian MCP (Confluence) | `mcp__atlassian__getConfluenceSpaces` | Stop: "Confluence access unavailable — needed for spec lookups and summary pages" |
| GitHub CLI or GitHub MCP | Run `gh auth status` for CLI, or verify GitHub MCP server is configured | Stop: "Run `gh auth login` or configure the GitHub MCP server" |
| Agent Teams | Verify agent teams are enabled | If unavailable, analyze tickets one-by-one in priority order — same analysis depth, longer elapsed time. See [Agent Teams setup](https://code.claude.com/docs/en/agent-teams) |

---

## Goal

Every ticket in the target sprint has been reviewed and classified as **ready**, **needs refinement**, or **blocked**. Tickets needing refinement have concrete, actionable feedback. The user has a clear picture of sprint readiness before commitment.

### Decision Flow

```mermaid
flowchart TD
    Start(["Invoke /backlog-refinement"]) --> Role["Ask role: EM / PM / QA / Engineer"]
    Role --> Query["Query sprint tickets via Jira JQL"]
    Query --> DoR{"Passes Definition of Ready?"}
    DoR -->|"All 7 criteria met"| Ready["Ready"]
    DoR -->|"Gaps found"| Refine["Needs refinement"]
    DoR -->|"Open questions"| Blocked["Blocked"]
    Refine --> Feedback["Generate actionable feedback per ticket"]
    Feedback --> Summary["Sprint readiness summary"]

    style Start fill:#90EE90,stroke:#333,color:#000
    style Ready fill:#90EE90,stroke:#333,color:#000
    style Blocked fill:#FF6B6B,stroke:#333,color:#000
    style Refine fill:#FFD700,stroke:#333,color:#000
```

### Definition of Ready

A ticket is "ready" when it has all the following. This checklist draws from established Scrum practice (Henrik Kniberg's story-field model) and the Agile Testing Quadrants:

1. **Clear name** — a short, descriptive title (2-10 words) that developers and the product owner both understand
2. **Business-level description** — explains *why* the story exists in terms of user or business value, not just technical instructions. If a ticket says "add indexes to the Events table," ask *"but why?"* — the real goal is probably "speed up the search form in the back office"
3. **Acceptance criteria** — cover the happy path, relevant edge cases, and error/failure scenarios
4. **"How to demo"** — a concrete step-by-step description of how this story will be demonstrated at the sprint review ("Do this, then do that, then this should happen"). This doubles as pseudo-code for acceptance tests
5. **Test automation scoped in AC** — specifies which test levels apply (unit, component, API, E2E), mapped to the Agile Testing Quadrants (Q1-Q4). Test automation is part of the definition of done, not a follow-up
6. **Estimate** — the team has estimated the story (story points, T-shirt sizes, or equivalent). Stories estimated at 40+ points (or equivalent "too big") should be split
7. **No unresolved questions** — assumptions are stated, dependencies are identified, technical risks are called out

### Success Criteria

- Each ticket passes the Definition of Ready checklist above, or has specific feedback on what is missing
- Stories written in purely technical terms are flagged — the underlying business goal should be surfaced
- Large stories (high estimates, broad scope) are flagged for splitting into smaller, independently deliverable stories
- Tickets with ambiguous requirements, missing context, or unidentified technical risks are flagged with specific feedback
- Internal quality (test coverage, code structure) is never sacrificed — any ticket that implicitly cuts testing scope is flagged
- A sprint-level summary shows readiness distribution, highlights the highest-risk items, and flags whether the sprint scope is realistic given the team's recent velocity

---

## Role Context

Ask the user which role perspective they need. Tailor depth and focus accordingly.

### Engineering Manager (EM)

Sprint-level view: how many tickets are ready vs need refinement, risk distribution across the sprint, whether test scope is realistic given capacity and the team's recent velocity. Conversation starters for refinement sessions — which tickets to discuss first and why. Flags stories that are too large and should be split before planning. Trends across sprints if historical data is available. Highlights when the sprint scope exceeds what the team has historically delivered.

### Product Manager (PM)

AC ownership perspective: are the acceptance criteria you wrote actually complete? This skill gives PMs the same quality feedback engineers get — before refinement, not after sprint commitment. Surfaces gaps in edge case coverage, missing error scenarios, and tickets where test automation is vaguely mentioned rather than explicitly scoped.

Prioritize:
- AC completeness audit from the PM's own criteria — which tickets have vague or missing AC that will cause rework
- Edge case and error scenario gaps — the scenarios you should have specified but didn't
- Test automation scoping — which tickets mention "tests" without specifying the level (unit, API, E2E) or expected coverage
- "How to demo" validation — can you describe the demo steps for every ticket? If not, the story is not understood well enough to commit
- Sprint readiness from a product perspective — are you confident the team can deliver what you specified, or are there ambiguities that will surface mid-sprint?

### QA

Per-ticket AC completeness audit. Missing edge cases and error scenarios called out explicitly. Test level recommendations mapped to Agile Testing Quadrants: Q1 (unit/component — technology-facing, support the team), Q2 (functional/API — business-facing, support the team), Q3 (exploratory/usability — business-facing, critique the product), Q4 (performance/security — technology-facing, critique the product). Flags tickets where "test automation" is vaguely mentioned without specifying scope or level.

### Engineer

Actionable per-ticket suggestions: what is ambiguous in the description, which error scenarios are missing from AC, what tests to plan and at which level. For each ticket, answer the question: "How will this be demonstrated at the sprint review?" — if nobody can describe the demo steps, the story is not understood well enough. Highlights assumptions that should be validated before starting work. Identifies dependencies or technical risks not mentioned in the ticket. Flags scope misunderstandings — cases where the description could be interpreted in very different ways (e.g., "Add user" meaning a full CRUD GUI vs. a simple DB insert).

---

## Team Velocity Intelligence

Before assessing whether a sprint's scope is realistic, the agent should understand the team's actual delivery capacity. Velocity is measured from multiple angles because no single number tells the full story — especially in teams that are still maturing their process.

### Velocity Angles

| Metric | What it measures | How to compute from Jira |
|---|---|---|
| **Story points per sprint** | Raw delivery capacity in the team's estimation unit | Sum of `story_points` (or equivalent custom field) for issues in `Done` status in each closed sprint |
| **Story throughput** | Number of stories completed per sprint, regardless of size | Count of issues moved to `Done` in each closed sprint — useful when teams don't estimate or estimates are inconsistent |
| **Focus factor** | What fraction of available team time becomes delivered work | `actual velocity / available man-days`. Low focus factor (~40%) suggests heavy interruptions, context switching, or overoptimistic estimates |
| **Carry-over rate** | Stories committed but not completed — a signal of overcommitment | Count of issues in the sprint that did NOT reach `Done` by sprint end, divided by total committed |

The 2nd edition wisdom from Henrik Kniberg: *"Skip the focus factor math. Just look at how much you got done the last few sprints."* Yesterday's weather — assume next sprint looks like the last few — is the simplest and often most accurate predictor.

### Velocity Dashboard

When the skill runs, it should:

1. **Search for an existing velocity dashboard** — ask the user if their team has a Jira dashboard or Confluence page tracking velocity. Search Confluence for pages with titles containing "velocity", "sprint metrics", or "team capacity" in the relevant space.
2. **If a dashboard exists** — read it and use its data to contextualize the sprint scope assessment. Present the velocity trend to the user alongside the refinement results.
3. **If no dashboard exists** — compute velocity from the last 3-5 closed sprints using Jira data, present the results to the user, and offer to create a Confluence page with the velocity data. This page becomes the team's living velocity reference.

The velocity data feeds directly into the sprint readiness assessment: if the proposed sprint has 45 story points but the team's average velocity is 30, that should be flagged clearly.

---

## Data Sources

The agent decides what to query, in what order, and whether to parallelize based on the number of tickets and user needs.

| Data | Tool | Purpose |
|---|---|---|
| Sprint tickets | `mcp__atlassian__searchJiraIssuesUsingJql` | Fetch tickets for the target sprint by board/project |
| Individual ticket details | `mcp__atlassian__getJiraIssue` | Full description, AC, components, labels, links |
| Closed sprints (velocity) | `mcp__atlassian__searchJiraIssuesUsingJql` | Query completed issues from last 3-5 sprints: `sprint in closedSprints() AND status = Done AND project = {PROJECT}` |
| Sprint field data | `mcp__atlassian__getJiraIssue` with sprint custom field | Extract sprint name, start/end dates, and story points per completed issue |
| Related Confluence specs | `mcp__atlassian__searchConfluenceUsingCql` | Find specs, PRDs, or design docs linked to tickets |
| Velocity dashboard | `mcp__atlassian__searchConfluenceUsingCql` | Search for existing velocity/metrics pages: `title ~ "velocity" OR title ~ "sprint metrics"` |
| Spec content | `mcp__atlassian__getConfluencePage` | Read spec details to validate AC against requirements |

The user provides the Jira project key and sprint name/ID. The agent queries from there.

---

## Available Actions

Every write action requires explicit user permission before execution. Present the proposed content and ask "Proceed? (yes/no)" before each action.

| Action | Target | Tool | Permission |
|---|---|---|---|
| Add refinement feedback as comment | Jira ticket | `mcp__atlassian__addCommentToJiraIssue` | Ask before each — comment tagged `[AI-Refinement]` |
| Propose AC/description changes | Jira ticket | `mcp__atlassian__addCommentToJiraIssue` | Ask before each — post explicit diff of proposed changes, tagged `[AI-Refinement]` |
| Apply approved AC/description patch | Jira ticket | `mcp__atlassian__editJiraIssue` | Only after user confirms the proposed diff above. Ask "Apply these changes? (yes/no)" — never overwrite existing AC, only merge additions |
| Create sprint refinement summary | Confluence | `mcp__atlassian__createConfluencePage` | Ask before creating — includes readiness matrix and risk highlights |
| Create team velocity page | Confluence | `mcp__atlassian__createConfluencePage` | Ask before creating — only if no existing velocity dashboard was found. Includes velocity trend (last 3-5 sprints), story throughput, carry-over rate, and sprint scope comparison |
| Update team velocity page | Confluence | `mcp__atlassian__updateConfluencePage` | Ask before updating — appends current sprint data to existing velocity page |

---

## Constraints

- **Comment and suggest only** — never modify ticket status, assignee, or overwrite existing acceptance criteria. Only suggest additions or improvements.
- **Cite specific evidence** — reference the ticket, spec, or source for every finding. Partial analysis with stated limitations beats confident guessing.
- **Stay generic** — ask the user for project key, sprint, and any domain context needed. Assume no specific repo, CI system, or tech stack.
- **Respect scope** — analyze the requested sprint. Do not expand to other sprints or backlogs without asking.
- **Map recommendations to Agile Testing Quadrants (Q1-Q4)** — every test level recommendation must reference the appropriate quadrant with rationale.
- **Tag all outputs** with `[AI-Refinement]` for traceability.
- **Adapt execution order to the sprint** — assess ticket count, complexity, and the user's role to decide the most effective approach.

---

## Where This Fits

This skill sits at the start of the SDLC pipeline. Its outputs — refined tickets with test-scoped acceptance criteria — feed into `/pr-standards` (which validates that PRs deliver what the AC specified) and `/release-readiness` (which assesses whether tested tickets are ready for release). Improvement tickets generated by `/incident-management` re-enter the backlog and should be refined with this skill before entering a sprint.
