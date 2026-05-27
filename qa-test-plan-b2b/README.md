# qa-test-plan-b2b

Generate comprehensive B2B test plans with risk assessment, test level mapping, and automation strategy - pulls context from Jira, Confluence, and Asana.

## Prerequisites

| Integration | Required | Purpose |
|-------------|----------|---------|
| Atlassian MCP (Jira + Confluence) | Yes | Fetch epic details, acceptance criteria, tech specs |
| Asana MCP | Optional | Pull task context from Asana links |

## Installation

```bash
/plugin install qa-test-plan-b2b@qa-team
```

## Skills

### `/qa-test-plan-b2b`

Generates a structured QA test plan for a B2B initiative. Walks you through context gathering (initiative name, links, platforms), fetches requirements from Jira/Confluence/Asana, then produces a complete test plan with:

- Risk assessment matrix (High/Medium/Low with mitigations)
- Test scenarios mapped to Agile Testing Quadrants (Q1-Q4)
- Automation strategy with framework and owner assignments
- B2B-specific organizational context and approval checklist

## How it works

1. Asks for initiative details and relevant links
2. Fetches context from Jira epics, Confluence pages, Asana tasks
3. Optionally analyzes code changes via git diff
4. Generates the full test plan following the QA Tribe template
5. Saves to `~/.claude/plans/test-plans/` and iterates on feedback

## What's in the box

```text
qa-test-plan-b2b/
├── .claude-plugin/
│   └── plugin.json
├── README.md
└── skills/
    └── qa-test-plan-b2b/
        └── SKILL.md
```
