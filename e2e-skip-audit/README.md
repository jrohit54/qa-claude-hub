# E2E Skip Audit

Audit `test.skip` and `test.fail` annotations across E2E test suites. Checks the status of every linked Jira and Asana ticket, flags stale annotations (resolved tickets, "Won't Do" closures, missing tracking), and outputs a single actionable table.

## Prerequisites

| Requirement | Notes |
|-------------|-------|
| `JIRA_EMAIL` | Set in `.claude/settings.local.json` env |
| `JIRA_API_TOKEN` | Set in `.claude/settings.local.json` env |
| Asana MCP | `mcp__asana__asana_get_task` available (optional — Asana rows show "unavailable" if missing) |

## Installation

```
/plugin install e2e-skip-audit@qa-team
```

## Skills

| Slash command | What it does |
|---------------|--------------|
| `/e2e-skip-audit` | Scan E2E tests for skip/fail annotations, check ticket statuses, output audit table |

## How It Works

1. **Asks scope** — Web (Playwright), Mobile (Detox/Jest), or Both
2. **Scans test files** — two targeted Grep passes (`test.fail` always included, `test.skip` with helper files pre-excluded)
3. **Classifies each match** — deterministic decision tree separates issue-tracked skips from expected runtime conditionals (locale, environment, data availability)
4. **Checks ticket statuses** — single batched JQL query for all Jira tickets + parallel Asana MCP calls
5. **Categorizes results** into four groups:
   - **Attention needed** — ticket resolved but test still skipped/failed
   - **Adapt or remove** — ticket closed as "Won't Do"
   - **Create ticket** — no tracking ticket at all
   - **Tracked, OK** — ticket still open
6. **Outputs a Markdown table** with test name, file, line, ticket link, status, reporter, and assignee

### Example Output

```
| # | Action Needed    | Type      | Test Name              | File                  | Line | Ticket        | Status         | Reporter | Assignee |
|---|------------------|-----------|------------------------|-----------------------|------|---------------|----------------|----------|----------|
| 1 | Attention needed | test.skip | Open deal from home    | homePage.e2e.test.ts  | 36   | MBNXT-30990   | Released / Done| J. Doe   | J. Doe   |
| 2 | Create ticket    | test.fail | Travel checkout (GAPI) | checkoutTravel.test.ts| 40   | none          | Reason: "..."  | -        | -        |
```

## What's in the Box

```
e2e-skip-audit/
├── .claude-plugin/
│   └── plugin.json
├── README.md
└── skills/
    └── e2e-skip-audit/
        └── SKILL.md
```
