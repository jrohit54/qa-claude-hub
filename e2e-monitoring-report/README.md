# E2E Monitoring Report

Generate a self-contained HTML dashboard report showing the health of all E2E production monitoring suites, powered by Grafana Prometheus metrics.

## Prerequisites

| Requirement | Notes |
|-------------|-------|
| Grafana MCP | `gf-prod-us-central1-mcp` connected in Claude Code — see [Grafana MCP Server - Usage Guidelines](https://yourcompany.atlassian.net/wiki/spaces/EO/pages/82729271320/Grafana+MCP+Server+-+Usage+Guidelines) for setup instructions |
| Thanos Querier | Datasource UID `bdr94pj4npuyoa` accessible via the MCP (included by default) |

## Installation

```
/plugin install e2e-monitoring-report@qa-team
```

## Skills

| Slash command | What it does |
|---------------|--------------|
| `/generate-report` | Query Grafana for all monitoring suites and produce an HTML report |

## How It Works

1. **Discovers all suites** — queries Prometheus for every `suite` label that had data in the time range
2. **Collects metrics** — success rate, run count, flaky tests, repeat offenders (3+ flakes), avg duration, skipped tests
3. **Identifies repeat offender tests** — lists every test that flaked 3+ times, grouped by suite
4. **Ranks top 10 flakiest and slowest tests** across all suites
5. **Generates key takeaways** — severity-tagged findings based on the data
6. **Produces an HTML report** — dark-themed dashboard with cards, tables, and scrollable offender lists

### Usage

```
/generate-report
```

You'll be asked for:
- **Time range** — e.g., `7d`, `14d`, `30d` (default: `30d`)
- **Output path** — where to save the HTML file

### Example Output Sections

- **Summary Stats** — total suites, total runs, avg success rate, total repeat offender tests
- **Suite Health Overview** — grouped by MBNXT NA, MBNXT INTL, INTL Legacy, IMOC, 3PIP, Merchant Center
- **Top 10 Flakiest Tests** — with suite and platform columns
- **Top 10 Slowest Tests** — with suite and platform columns
- **Repeat Offenders** — scrollable cards per suite, showing test name, platform, and flake count
- **Key Takeaways** — prioritized findings with HIGH/MEDIUM/LOW/INFO severity

## What's in the Box

```
e2e-monitoring-report/
├── .claude-plugin/
│   └── plugin.json
├── README.md
├── skills/
│   └── generate-report/
│       └── SKILL.md
└── templates/
    └── report.html
```
