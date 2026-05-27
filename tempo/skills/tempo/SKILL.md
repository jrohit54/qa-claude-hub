---
name: tempo
description: Aggregate daily/weekly work activity from git, GitHub PRs, Google Calendar, and Confluence, then log time entries directly into Jira Tempo. Run at end of day for best results.
user_invocable: true
---

# /tempo — Jira Tempo Time Logger

Aggregate your work activity for a given period and log time entries directly into Jira Tempo.
Pulls data from git commits, GitHub PRs, Google Calendar meetings, and Confluence page edits.

## When to Run

**Recommended: end of each workday.** Running daily keeps context fresh and reduces the
Friday catch-up problem. Weekly runs work too but require more time to review.

## Usage

```bash
/tempo                          # interactive mode: show current week timetable, then ask questions
/tempo --day today              # parametrized: just today (skip interactive questions)
/tempo --day 2026-03-20         # parametrized: a specific past day
/tempo --last                   # parametrized: last full Mon–Fri week
/tempo --since 2026-03-18 --until 2026-03-20   # parametrized: custom range
/tempo --force                  # skip duplicate check, re-offer already-logged entries
/tempo --from 09:00 --to 18:00  # custom grid display hours (can combine with other args)
```

## Prerequisites

- Google Calendar MCP configured and authenticated
- Atlassian MCP configured and authenticated (Jira + Confluence)
- `gh` CLI authenticated to GitHub Enterprise
- Git repos cloned locally (configure paths in your CLAUDE.md)

---

## Two Modes

### Interactive mode (no arguments)

Default when `/tempo` is run without arguments. Shows the current Tempo state first, then asks
questions before doing any expensive data collection.

### Parametrized mode (with arguments)

When any argument is passed, skip interactive questions and go straight to data collection.
All parameters from interactive mode are available as flags.

---

## Execution Steps

### Step 0 — Parse arguments

Read the args passed after `/tempo`:
- `--day today` or `--day YYYY-MM-DD` → set `since` and `until` to that single day
- `--last` → set `since` to last Monday, `until` to last Friday
- `--since DATE --until DATE` → use as-is
- `--force` → set `force_mode = true`
- `--from HH:MM` → grid display start (default `07:00`)
- `--to HH:MM` → grid display end (default `22:00`)
- **No arguments** → set `interactive_mode = true`, `since` = this week's Monday, `until` = today

**Timezone rule**: Tempo stores and displays all times as **UTC — offset is ignored**.
- Submit `started` using the desired display hour with `+0000`: `2026-03-23T09:00:00.000+0000`
- Calendar events and git commits include the user's local timezone offset (e.g. `09:00-03:00` for BRT, `09:00+01:00` for CET) — extract the local hour and send it as `+0000`, regardless of timezone: a 09:00 local meeting → `T09:00:00.000+0000` for any user
- When reading existing worklogs from the Tempo MCP, the returned time IS the display time — use as-is
- This rule is timezone-agnostic: no hardcoded offsets anywhere in the skill

---

### Step 1 — Fetch all existing Tempo worklogs for the period (Tempo MCP)

Call `retrieveWorklogs` with `from: <since>` and `to: <until>` (format `YYYY-MM-DD`).

> **Why Tempo MCP, not JQL**: `worklogAuthor = currentUser()` JQL misses all entries submitted via
> the Tempo UI (ADMIN-*, MTG-*, any ticket logged through the app). The Tempo MCP returns the
> authenticated user's worklogs directly, covering both Jira and Tempo UI submissions.

Parse returned worklogs — each entry has: `issue.key`, `startDate`, `startTime`, `timeSpentSeconds`, `description`.

Build list `existing_entries`:
```
{ ticket, summary, started_datetime, duration_seconds, comment }
```

Where `started_datetime` = `startDate` + `T` + `startTime` (already in display time — use as-is).

Use this list to:
- Mark `already_logged` for any ticket+day combination (skip in suggestions unless `--force`)
- Populate the timetable grid
- Drive start time staggering for new entries

> If `--force` is passed: still fetch and show existing entries in the grid, but treat them as
> not logged (re-offer them for confirmation).

---

### Step 2 — Fetch calendar events (Google Calendar MCP)

Call `gcal_list_events` with:
- `timeMin`: `<since>T00:00:00` in local timezone
- `timeMax`: `<until>T23:59:59` in local timezone

Filter the results:
- Exclude all-day events (no `dateTime` field)
- Exclude events shorter than 15 minutes
- Exclude events where `myResponseStatus` is `declined`

For each meeting, record: summary, start datetime, end datetime, duration.

---

### Step 3 — Render timetable (current state)

Build a 2D grid with:
- **Rows**: 30-min slots from `--from` (default `07:00`) to `--to` (default `22:00`)
- **Columns**: each day in the period, header format: `Mon / 23`, `Tue / 24`, etc.

**Important**: always compute the actual weekday name from the date — never assume.

Cell contents:
- `[TICKET Xh] ✅` — existing Tempo worklog (spans the logged duration)
- `📅 Event (Xm)` — calendar event (spans event duration)
- *(empty)* — free slot

Example for a single day:

```
════════════════════════════════════════════════════════
  Tempo — Mon / 23
════════════════════════════════════════════════════════

         Mon / 23
07:00  │                      │
07:30  │                      │
08:00  │                      │
08:30  │                      │
09:00  │ 📅 QA Daily (30m)    │
09:30  │                      │
10:00  │ [QAT-77 1h]  ✅      │
10:30  │ [QAT-77 1h]  ✅      │
11:00  │                      │
...
16:00  │ [ADMIN-13 2h] ✅     │
16:30  │ [ADMIN-13 2h] ✅     │
17:00  │                      │
```

Legend: ✅ logged in Tempo · 📅 calendar event

---

### Step 4 — Interactive questions (interactive mode only)

**Skip this step entirely if any argument was passed (parametrized mode).**

After rendering the timetable, ask:

```
Deseja buscar nova atividade para sugerir lançamentos? [s/n] (padrão: s)
```

- If `n` → go to Step 4a (summary and exit)
- If `s` / Enter → continue

```
Qual período? hoje / semana atual / semana passada / data específica (padrão: semana atual)
```

Parse the answer and set `since`/`until` accordingly. Accept natural inputs like:
- `hoje` or `today` → today only
- `semana atual` / Enter → current Monday through today (already loaded)
- `semana passada` / `last` → last Monday through Friday
- `2026-03-20` or `20/03` → that specific date
- `2026-03-18 a 2026-03-20` → custom range

```
Horário de exibição? (padrão: 07:00–22:00)
```

Accept inputs like `09:00–18:00`, `9-18`, or Enter for default.

**Step 4a — If user answered `n` to activity search:**
Show a compact summary of what's already logged and exit:
```
Nenhuma atividade buscada. Estado atual do Tempo para a semana:
  ✅ QAT-77    1h   Mon / 23   "Provider contract testing — PR update"
  ✅ ADMIN-13  2h   Mon / 23   "Claude config and /tempo skill development"
```

---

### Step 5 — Collect git commits (Bash)

For every local git repo directory (configure in your CLAUDE.md):

```bash
for repo in ~/git/yourcompany/*/; do
  git -C "$repo" log \
    --since="<since> 00:00:00" \
    --until="<until> 23:59:59" \
    --author="<your-username>" \
    --format="%ai|%H|%s|%D" \
    --all 2>/dev/null \
  | sed "s|^|$(basename $repo)|"
done
```

From each commit message, extract Jira ticket IDs using regex `[A-Z][A-Z0-9]+-[0-9]+`
(e.g., `QAT-351`, `GRPN-123`). If no ticket ID found, group under repo name as "no ticket".

---

### Step 6 — Collect GitHub PRs (Bash)

```bash
GH_HOST=<your-github-host> gh search prs \
  --author @me \
  --updated ">=<since>" \
  --json number,title,url,createdAt,updatedAt,state,repository \
  --limit 30
```

Filter client-side: keep PRs where `updatedAt` falls within the period (≤ `until`).
Extract ticket IDs from PR titles using the same regex.

---

### Step 7 — Collect Confluence edits (Atlassian MCP)

Call `searchConfluenceUsingCql` with:
```sql
contributor = currentUser() AND lastModified >= "<since>" AND lastModified <= "<until>" ORDER BY lastModified DESC
```

For each result, note: page title, space, URL, and last modified timestamp.

---

### Step 8 — Build suggestions and re-render timetable

Merge all activity into suggested Tempo entries, grouped by ticket+day.

**ADMIN ticket guidance** — when an activity has no project ticket:

| Activity type | Suggested ticket | Notes |
|---|---|---|
| 1:1s, company meetings, perf reviews | **ADMIN-1** | Not for standups/sprint ceremonies |
| Standups, sprint planning, retros | Project's **Daily Business** ticket | Part of sprint work |
| Training / self-study / onboarding | **ADMIN-2** | |
| Out of office / sick / personal leave | **ADMIN-4** | Employees only, not hourly contractors |
| Team leadership / management | **ADMIN-7** | EMs and PMs primarily |
| Emails, GChat, Coupa, Workday, Tempo itself | **ADMIN-13** | General admin catch-all |
| Code review / PR review (no project ticket) | **ADMIN-13** | General admin catch-all |
| Passive on-call | **ADMIN-17** | |
| Active on-call | **ADMIN-18** | |
| Asana tasks without a Jira ticket | **ADMIN-19** | Primarily Global IT / designers |
| Candidate interviews / resume reviews | **ADMIN-130** | Managers, TLs, Principal Engineers |

For calendar events: if the event title contains "standup", "daily", "sprint", "retro", "planning" → note it as sprint ceremony (no ADMIN suggestion, should go to project Daily Business). For other meetings → suggest ADMIN-1 with the meeting name as the description.

Reference: https://yourcompany.atlassian.net/wiki/spaces/TIMETRACK/pages/80482599055

**10h/ticket policy** — before including any ticket in suggestions, call `getJiraIssue` with `fields: ["timespent"]` to get the total historical worklog. If `timeSpentSeconds >= 36000` (10h):
- Skip the suggestion
- Warn: `⚠️ TICKET-XX already has Xh logged total — YourCompany 10h policy: open a new ticket to continue logging`

**PR URLs in suggested descriptions** — when building a description, append any related PR URL found in Step 6:

Format: `"<activity description> — <PR URL>"` e.g.:
`"Provider contract testing — state handlers for GAPI interactions — https://github.example.com/org/repo/pull/123"`

**Start time auto-assignment** for each suggested entry:
1. Ticket found in git commits → use the timestamp of the **earliest commit** for that ticket on that day
2. Ticket found only in PRs → use the PR's `updatedAt` time (rounded to nearest 30 min)
3. No time signal → place immediately after the **latest occupied slot** on that day (existing Tempo entry or calendar event)
4. Two entries with the same proposed start time → stagger: place the second after the first ends

Re-render the timetable adding `[? TICKET]` blocks for suggested (unconfirmed) entries:

```
         Mon / 23
07:00  │                      │
...
09:00  │ 📅 QA Daily (30m)    │
09:30  │                      │
10:00  │ [QAT-77 1h]  ✅      │  ← already logged
10:30  │ [QAT-77 1h]  ✅      │
...
16:00  │ [? ADMIN-13 2h]      │  ← suggested
16:30  │ [? ADMIN-13 2h]      │
17:00  │                      │

── Suggested Tempo entries ──────────────────────────
[1] QAT-77   → 1h  start: 10:00  "Provider contract testing — PR update"
              ⚠️  Already logged — skipped (use --force to override)
[2] ADMIN-13 → 2h  start: 16:00  "Claude config and /tempo skill development"
```

Legend: ✅ logged · 📅 calendar · `[? …]` suggested (pending confirmation)

---

### Step 9 — Confirm entries interactively

For each suggested entry (excluding `already_logged` ones unless `--force`):

```
Entry [2]: ADMIN-13 — 2h — start: 16:00 — "Claude config and /tempo skill development"
  → Confirm? Or adjust: duration, start time, or description.
  Examples: y | 1.5h | 14:00 | 14:00 2h Updated description | n
  (if editing description, keep the PR URL if present)
```

Accepted responses:
- `y` / Enter → confirm as-is
- `2h` → update duration only
- `14:00` → update start time only
- `14:00 2h New description` → update all three
- `n` / `skip` → skip this entry

Collect all confirmed entries before logging any of them.

---

### Step 10 — Log to Jira Tempo (Atlassian MCP)

For each confirmed entry, call `addWorklogToJiraIssue`:
- `issueIdOrKey`: ticket ID (e.g., `QAT-77`)
- `timeSpentSeconds`: confirmed hours × 3600
- `started`: confirmed start time as desired display hour with `+0000`, e.g. `2026-03-23T09:00:00.000+0000`
- `comment`: confirmed description

Before logging, warn if the entry would overlap with an existing worklog on the same ticket+day.
Log entries one at a time. Report success or failure for each.

---

### Step 11 — Write marker file

After at least one entry is successfully logged, write today's date to the marker file:

```bash
date +%Y-%m-%d > ~/.claude/tempo-last-logged
```

If no entries were logged (all skipped or cancelled), do not write the marker.

> **Session-start reminder hook**: pair this marker file with a `SessionStart` hook that reminds
> you to log time on weekdays after a certain hour if no entry has been logged yet. The hook
> script checks `~/.claude/tempo-last-logged` and prints a one-line reminder if today's date is
> not present.

---

### Step 12 — Final summary

Print a compact summary. Always include full clickable URLs for tickets and PRs:

```
══ Tempo logged ════════════════════════════════
  ✅ ADMIN-13  2h   2026-03-23   "Claude config and /tempo skill development"
               https://your-jira.atlassian.net/browse/ADMIN-13
  ⏭️  QAT-77   skipped (already logged)
               https://your-jira.atlassian.net/browse/QAT-77
  ➖ Meetings  not logged (no Jira ticket)
  ─────────────────────────────────────────────
  Week total: Xh (Mon–Fri)
  ⚠️  Below 40h — Xh remaining to log
════════════════════════════════════════════════
  1 entry logged · 1 skipped · 1 informational
```

Or if week total is complete:
```
  ✅ 40h logged for the week
```

If any entry failed to log, show the error and suggest retrying with `/tempo --force`.

---

## Notes for Edge Cases

- **No commits found**: inform the user and continue to Calendar/Confluence steps
- **Ticket not found in Jira**: warn and skip that entry; do not crash
- **MCP not authenticated**: stop and tell the user which MCP needs authentication
- **Timezone**: Tempo stores and displays all times in UTC (offset ignored). Extract the local hour from calendar events and git commits (which include the user's local offset) and send it as `+0000`. Works for any timezone — no hardcoded offsets.
- **Multiple tickets in one commit**: associate the commit with all extracted ticket IDs
- **Day of week in grid header**: always compute the actual weekday name from the date — never assume
