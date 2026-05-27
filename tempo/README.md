# Tempo — Jira Time Logger

A Claude Code skill that aggregates your daily work activity and logs time entries directly
into Jira Tempo — so logging time at the end of a busy, multi-tasking day is fast and accurate.

**Recommended workflow:** run `/tempo --day today` at the end of each workday.
Weekly catch-up runs also work — use `/tempo` or `/tempo --last`.

---

## How It Works

The skill pulls data from four sources, merges them into a chronological timeline,
then walks you through confirming time entries before logging anything to Jira.

```
git commits  ──┐
GitHub PRs   ──┼──► unified timeline ──► confirm ──► addWorklogToJiraIssue
Google Cal   ──┤       per day
Confluence   ──┘
```

**Duplicate protection:** before suggesting an entry, the skill checks whether you already
have a worklog for that ticket+day. Existing entries are shown as `⚠️ already logged` and
skipped — unless you pass `--force`.

---

## Prerequisites

Before using `/tempo`, make sure the following are set up:

| Requirement | How to verify |
|---|---|
| **Atlassian MCP** (Jira + Confluence) | Run `/mcp` and confirm `atlassian` is connected |
| **Google Calendar MCP** | Run `/mcp` and confirm `google-calendar` is connected |
| **`gh` CLI** authenticated to GHE | Run `GH_HOST=github.yourcompany.com gh auth status` |
| **Git repos** under `~/git/yourcompany/` | Adjust the path in Step 1 of the skill if yours differ |

---

## Installation

Add the QA Tribe marketplace (one-time, if not already added):

```bash
/plugin marketplace add git@github.yourcompany.com:QA/claude-hub.git
```

Install the plugin:

```bash
/plugin install tempo@qa-team
```

---

## Skills Included

### `/tempo`

```
/tempo                          # current week, Mon through today
/tempo --day today              # just today (recommended)
/tempo --day 2026-03-20         # a specific past day
/tempo --last                   # last full Mon–Fri week
/tempo --since DATE --until DATE  # custom range (YYYY-MM-DD)
/tempo --force                  # skip duplicate check
```

---

## Example Output

```
════════════════════════════════════════════════
  Tempo — Monday, 2026-03-23
════════════════════════════════════════════════

  09:00  💻 QAT-351 — fix webhook annotations in Pact tests [git · tpis]
  11:45  💻 QAT-351 — push + PR reviewed [gh · tpis#2422]
  14:00  📅 1:1 with manager (30m) [Calendar]
  15:00  📝 Confluence: Updated "Contract Testing Setup" [QAT space]
  16:30  💻 QAT-77 — add BrsProviderPactIT [git · tpis]

  ── Suggested Tempo entries ──────────────────
  [1] QAT-77   → 3h    "Provider contract test setup (commits + PR review)"
  [2] QAT-351  → 1h    "Fix webhook compatibility annotations"
                        ⚠️  Already logged — skipped (re-run with --force to override)
  [3] Meetings → 1h30  (shown for context — not logged to Jira)
```

After confirmation:

```
══ Tempo logged ════════════════════════════════
  ✅ QAT-77    3h   2026-03-23   "Provider contract test setup"
  ⏭️  QAT-351  skipped (already logged)
  ➖ Meetings  not logged (no Jira ticket)
════════════════════════════════════════════════
  1 entry logged · 1 skipped · 1 informational
```

---

## Adapting for Your Setup

The skill assumes:
- Repos live under `~/git/yourcompany/`
- Timezone is UTC-3 (Brasília)
- GitHub Enterprise host is `github.yourcompany.com`

If your setup differs, update the values in Steps 1, 2, and 3 of `skills/tempo/SKILL.md`.

---

## What's in the Box

```
tempo/
├── .claude-plugin/
│   └── plugin.json
├── README.md          ← you are here
└── skills/
    └── tempo/
        └── SKILL.md   ← full skill definition
```
