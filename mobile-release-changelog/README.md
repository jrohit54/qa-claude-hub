# mobile-release-changelog

Generates a structured changelog for a mobile release by querying Jira fixVersion for the curated ticket list, then analyzing associated PRs in GitHub to verify actual code impact.

## Prerequisites

- Must be installed in the **next-pwa-app** repository (needs access to GitHub Enterprise for PR analysis)
- Atlassian MCP plugin must be authorized
- GitHub Enterprise CLI (`gh`) must be authenticated with `github.yourcompany.com`
- fixVersion must be set on MBNXT tickets (run after branch cut cleanup)

## Installation

First, add the QA Tribe marketplace (one-time):

```bash
/plugin marketplace add git@github.yourcompany.com:QA/claude-hub.git
```

Then install the plugin:

```bash
/plugin install mobile-release-changelog@qa-team
```

## Skills

### `/mobile-release-changelog`

Given a release branch name (and optionally the previous branch for comparison), produces a structured changelog with:
- **Regression Scope table** - one row per TestRail area, Changed or Not Changed
- **Detail table** - one row per ticket, only for changed areas
- **Discrepancies table** - tickets where code analysis disagreed with Jira metadata
- **Infra warning banner** - when SDK, OTA, or RN-level changes are detected

Output saved to `~/claude/output/changelogs/mbnxt-[CURRENT]-vs-[PREVIOUS].md`.

## How it works

1. Queries Jira for tickets tagged with the release's fixVersion
2. For each ticket, searches GitHub Enterprise for associated PRs
3. Analyzes PR file paths (and diffs for ambiguous paths) to determine which functional areas were actually changed
4. Maps tickets to 16 TestRail regression areas using code-derived signals as primary, Jira metadata as fallback
5. Generates the output with a discrepancies section highlighting where code impact differs from Jira metadata

Signal priority: code analysis > Jira labels > Jira components > summary text.

## What's in the box

```text
mobile-release-changelog/
├── .claude-plugin/
│   └── plugin.json
├── README.md
└── skills/
    └── mobile-release-changelog/
        └── SKILL.md
```
