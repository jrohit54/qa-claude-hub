# Quality Accountability Framework

A comprehensive quality engineering framework providing AI-assisted skills, documentation, and evaluation tools mapped to the 6 stages of the Quality Accountability Model (see [Executive Overview](docs/1-executive-overview.md)).

These skills are **declarative and goal-oriented** — they describe what success looks like, and the agent autonomously decides how to get there. The agent may use teams, subagents, or work directly depending on the complexity of the task.

## Prerequisites

Required for full functionality. Read-only analysis works without all three — each skill documents which prerequisites it enforces and when.

| Requirement | Setup |
|---|---|
| **Atlassian MCP** | Configure Jira + Confluence access in your Claude Code MCP settings. The Atlassian CLI does not connect properly to Confluence, so the MCP is required. |
| **GitHub CLI or GitHub MCP** | Either install and authenticate the GitHub CLI (`gh auth login`) or configure the GitHub MCP server. Either works. Must be configured for GitHub Enterprise (`github.yourcompany.com`). |
| **Agent Teams** | Required for parallel analysis. See [Agent Teams setup](https://code.claude.com/docs/en/agent-teams). |
| **Python 3.9+** | Required for `qa-project-report` and `qa-test-strategy-audit` scripts. |
| **VPN access** | Required to reach GHE and internal services. |

## Installation

```bash
/plugin install quality-accountability@qa-team
```

## Roles

Each skill supports different perspectives. The agent asks your role at the start and tailors its analysis accordingly.

- **Engineering Manager (EM)** — Team-level visibility, trends, 1:1 conversation starters
- **Product Manager (PM)** — AC ownership, feature validation, sprint readiness from a product perspective
- **QA** — Sprint readiness, gap detection, process compliance, test strategy alignment
- **Engineer** — Personal checklist, self-assessment, actionable improvement suggestions

## Skills

### SDLC Pipeline Skills

| Skill | Stage | Purpose | Audience |
|-------|-------|---------|----------|
| [`backlog-refinement`](#backlog-refinement) | 1. Backlog Refinement | Validate ticket AC, test scope, sprint readiness | Engineers, PMs, QAs, EMs |
| [`pr-standards`](#pr-standards) | 2. PR Standards | Pre-merge quality gate: AC alignment, coverage, description | Engineers, PMs, QAs |
| [`ci-ownership`](#ci-ownership) | 3. CI Ownership | Classify CI failures, root cause analysis, flaky test detection | Engineers, PMs, EMs, QAs |
| [`release-readiness`](#release-readiness) | 4. Release Readiness | Pre-release validation + regression prioritization | Engineers, PMs, EMs |
| [`production-monitoring`](#production-monitoring) | 5. Post-Deploy | Post-deploy analysis, coverage gaps, test generation | Engineers, PMs, QAs, EMs |
| [`incident-management`](#incident-management) | 6. Incident Review | Coverage gap analysis + remediation | Engineers, PMs, QAs, EMs |

### Cross-Cutting Skills

| Skill | Purpose | Audience |
|-------|---------|----------|
| [`qa-test-strategy-audit`](#qa-test-strategy-audit) | Test strategy health score per repo | QAs, EMs, Leadership |
| [`qa-project-report`](#qa-project-report) | Per-engineer quality metrics | EMs, Leadership |
| [`squad-quality-report`](#squad-quality-report) | Per-engineer + per-squad role-aware insights dashboard | EMs, Tribe Leads |

---

### `/backlog-refinement`
Ensure sprint tickets have clear descriptions, complete acceptance criteria covering edge cases, and explicitly scoped test automation at the appropriate levels (Q1–Q4).

### `/pr-standards`
Validate PRs meet quality standards: clear description, tests aligned with acceptance criteria, no coverage regression, AI-generated code flagged for review.

### `/ci-ownership`
Classify CI failures (product bug, test bug, flaky, infrastructure), identify root causes from logs, suggest fixes, and surface recurring patterns.

### `/release-readiness`
Assess release candidates: map change scope, identify relevant regression tests, prioritize high-risk areas, surface blockers, and provide a go/no-go recommendation.

### `/production-monitoring`
Analyze post-deploy production data — surface edge cases development missed, correlate issues with recent changes, categorize coverage gaps by Agile Testing Quadrant (Q1-Q4) and accountability phase, generate regression tests, and recommend the appropriate test level with organizational tooling.

### `/incident-management`
Assist root-cause analysis, identify coverage gaps that let incidents reach production, generate test scenarios, and ensure improvements are tracked.

### `/qa-test-strategy-audit`
Scan a repository to classify every test file by level (unit, API, E2E, contract, etc.), produce a distribution chart against the Google Test Pyramid, and flag missing test levels by project type.

### `/qa-project-report`
Generate per-engineer quality metrics across repositories: test inclusion rate, CI compliance, PR description quality (LLM-scored), and test level breakdown. Outputs self-contained HTML reports and CSV data.

### `/squad-quality-report`
Generate a role-aware engineer-insights dashboard for any tribe or squad. Each engineer's profile (role + seniority) drives which metrics appear on their card — Engineering Managers see squad rollups alongside personal activity, Engineers/Automation QEs see activity, efficiency, effectiveness, and QAF signals, and Manual QAs see activity and delivery flow. Integrates Echelon productivity metrics with QAF quality signals and PR content classification. Includes 4-quarter self-trends, work history (PRs + Jira tickets), and a data-quality audit. Outputs a self-contained HTML report plus structured CSV/JSON data.

## How These Skills Work

Unlike other plugins in this marketplace that use step-by-step instructions, these skills are **declarative**. Each SKILL.md describes:

- **Goal** — what success looks like
- **Data sources** — where to find information (Jira, Confluence, GitHub, monitoring tools)
- **Available actions** — what writes are possible (all require explicit user permission)
- **Constraints** — hard rules the agent must follow

The agent reads the skill and autonomously decides its approach: what to query, in what order, whether to use teams or subagents, and how to present results.

All write actions (Jira comments, Confluence pages, GitHub PR reviews) require explicit user permission before execution. Read access is always free.

Every output is tagged for traceability (e.g., `[AI-Refinement]`, `[AI-Review]`, `[AI-CI-Analysis]`, `[AI-Post-Deploy]`, `[AI-Incident-Review]`) so teams can query what the AI contributed via JQL.

## SDLC Pipeline

Each skill covers one phase of the software development lifecycle. Data flows forward through the pipeline, and coverage gaps feed back into the backlog:

```mermaid
flowchart LR
    BR(["backlog-refinement"]) -->|"AC with test scope"| PS(["pr-standards"])
    PS -->|"Coverage intent"| CI(["ci-ownership"])
    CI -->|"CI health + pass rate"| RR(["release-readiness"])
    RR -->|"Release deployed"| PM(["production-monitoring"])
    PM -->|"Escalated incidents"| IM(["incident-management"])
    PM -.->|"Coverage gap tickets"| BR
    IM -.->|"Improvement tickets"| BR
```

Each SKILL.md contains its own decision flow diagram as embedded Mermaid — these are process logic the agent follows, not just documentation.

## Documentation Layers

| Layer | Audience | Purpose |
|-------|----------|---------|
| [Executive Overview](docs/1-executive-overview.md) | CEO, CTO | Big picture, metrics, thresholds |
| [EM/Tribe Leader Guide](docs/2-em-tribe-leader-guide.md) | EMs, Tribe Leaders | Enforcement playbook |
| [PM Quality Guide](docs/3-pm-quality-guide.md) | Product Managers | AC ownership, quality role |
| [Engineer Handbook](docs/4-engineer-handbook.md) | Engineers | Daily reference |
| [Test Level Decision Tree](docs/5-test-level-decision-tree.md) | Engineers, QAs | Which test level to use when |

## Examples

Concrete before/after guidance in the [`examples/`](examples/) folder:

- [Good PR Descriptions](examples/good-pr-description.md) — scored examples (1–5 stars) with commentary
- [Good Ticket AC](examples/good-ticket-ac.md) — before/after acceptance criteria
- [AI Skill Usage](examples/ai-skill-usage.md) — detailed usage scenarios for each skill

## What's in the Box

```text
quality-accountability/
├── .claude-plugin/
│   └── plugin.json
├── README.md
├── CONTEXT.md
├── .gitignore
├── docs/
│   ├── 1-executive-overview.md
│   ├── 2-em-tribe-leader-guide.md
│   ├── 3-pm-quality-guide.md
│   ├── 4-engineer-handbook.md
│   └── 5-test-level-decision-tree.md
├── examples/
│   ├── good-pr-description.md
│   ├── good-ticket-ac.md
│   └── ai-skill-usage.md
├── data/
│   └── org_structure.json
└── skills/
    ├── backlog-refinement/
    │   └── SKILL.md
    ├── pr-standards/
    │   └── SKILL.md
    ├── ci-ownership/
    │   └── SKILL.md
    ├── release-readiness/
    │   └── SKILL.md
    ├── production-monitoring/
    │   └── SKILL.md
    ├── incident-management/
    │   └── SKILL.md
    ├── qa-project-report/
    │   ├── SKILL.md
    │   └── scripts/
    ├── qa-test-strategy-audit/
    │   ├── SKILL.md
    │   └── scripts/
    └── squad-quality-report/
        ├── README.md
        ├── SKILL.md
        ├── run_pipeline.sh
        ├── scripts/
        ├── data/
        │   └── roster.yaml
        ├── rubrics/
        └── templates/
```

## References

- [Executive Overview](docs/1-executive-overview.md) — Quality Accountability Model, metrics, rollout plan
- [B2C Test Strategy](https://yourcompany.atlassian.net/wiki/spaces/QAT/pages/81790369802/B2C+Test+Strategy)
- [B2B Test Strategy](https://yourcompany.atlassian.net/wiki/spaces/QAT/pages/82262163535/B2B+Test+Strategy)
- [QA Tribe Confluence Space](https://yourcompany.atlassian.net/wiki/spaces/QAT/)
