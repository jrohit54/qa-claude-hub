# Lead 5/15 Report

A Claude Code skill pair for Engineering Managers, Directors, and other leadership roles to draft their weekly 5/15 reports. Pulls data from Tempo, Google Calendar, Google Drive transcripts, and Asana, then synthesizes it into a draft matching your writing style.

**This skill is built for the leadership perspective.** It focuses on people management, cross-team alignment, capacity planning, hiring, initiative coordination, and strategic priorities - not on individual ticket work, PRs merged, or sprint metrics. If you're an IC looking to automate your 5/15, this skill won't fit well since it's tuned for the kinds of activities leads report on (managing people, driving alignment, unblocking teams, handling escalations).

Two skills work together:

- **`lead-5-15-setup`** - Run once. Verifies your integrations, reads your past 5/15 submissions to learn your voice and preferences, and generates a config file.
- **`lead-5-15-report`** - Run weekly. Gathers data, drafts your 5/15, audits the draft against source data, and saves a local markdown file you can copy-paste into Asana.

## Prerequisites

You need three integrations configured before running setup:

**Tempo API token:**
1. In Jira, go to Tempo -> Settings -> API Integration
2. Generate a personal API token
3. Add it to `~/.env`:
   ```bash
   TEMPO_API_TOKEN=your_token_here
   ```

**Google Workspace MCP:**
1. Install and authenticate:
   ```bash
   npx google-workspace-mcp accounts add work
   ```
2. Ensure the MCP server is configured in your Claude Code settings (`.mcp.json`)

**Asana MCP:**
1. Configure the Asana MCP server in your Claude Code settings
2. Ensure you have access to the workspace containing your 5/15 tasks

## Installation

First, add the QA Tribe marketplace (one-time):

```bash
/plugin marketplace add https://github.com/<your-org>/qa-claude-hub.git
```

Then install the plugin:

```bash
/plugin install lead-5-15@qa-team
```

## Getting started

### 1. Run setup (once)

```bash
/lead-5-15-setup
```

Claude will:
- Verify all three integrations are working (and guide you through fixing any that aren't)
- Ask your name, Jira account ID, and team structure (direct reports and how they're grouped)
- Find your 5/15 parent task in Asana and read your last 5-10 submissions
- Extract your writing voice, structure patterns, and content preferences
- Generate a `5-15-config.md` file and ask you to review it before saving

The config captures everything the report skill needs to write like you: your tone, what you include/exclude, how you organize sections, and characteristic phrases from your actual writing.

### 2. Run the report (weekly)

```bash
/lead-5-15-report
```

Claude will:
- Confirm the reporting period (defaults to current week)
- Fetch Tempo worklogs, calendar events, Drive transcripts, and your previous 5/15 in parallel
- Ask you for context on any meetings that have no transcript or Tempo detail
- Optionally pull your team members' 5/15 submissions (with staleness detection)
- Draft the full 5/15 in your voice
- Run a source audit verifying every Tempo entry and calendar event is accounted for
- Present the draft with a coverage report for your review
- Save the approved draft to `~/claude/output/515s/5-15-YYYY-MM-DD.md`

## What's in the box

```text
lead-5-15/
├── .claude-plugin/
│   └── plugin.json
├── README.md                     # This file
└── skills/
    ├── lead-5-15-setup/
    │   └── SKILL.md              # Onboarding (integration check + style extraction + config)
    └── lead-5-15-report/
        ├── SKILL.md              # Weekly report (data gathering + drafting + audit)
        ├── writing-rules.md      # Section-level writing guidelines
        └── troubleshooting.md    # Common errors and fixes
```

After setup, a `5-15-config.md` file is saved to your `lead-5-15-report/` skill directory. This is your personal config - it's not checked in and you can edit it anytime.

## Updating your config

If your team structure changes, your writing style evolves, or you want to adjust what gets included/excluded, you have two options:

- **Edit directly:** Open the `5-15-config.md` file in your plugin install location and modify any section
- **Re-run setup:** Run `/lead-5-15-setup` again to regenerate from scratch

## Read-only safety

Both skills are strictly read-only across all external systems. They will never create, modify, or delete anything in Asana, Google Drive, Google Calendar, Gmail, or Jira. The only write operation is saving the draft as a local markdown file.
