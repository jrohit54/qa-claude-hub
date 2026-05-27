---
name: lead-5-15-report
description: Draft your weekly 5/15 report from Tempo, Google Calendar, Drive transcripts, and Asana history - read-only, saves locally, no Asana writes. Requires lead-5-15-setup to be run first.
user_invocable: true
---

# 5/15 Report Drafting Skill

Draft your weekly 5/15 report by pulling data from Tempo, Google Calendar, Google Drive, and Asana.

**Prerequisite:** Run `lead-5-15-setup` first to generate your `5-15-config.md`. If the config file is missing, tell the user to run the setup skill and stop.

## CRITICAL: Read-Only Access

**You MUST NOT write, modify, or delete anything in Google Drive, Google Docs, Google Sheets, Google Calendar, Gmail, or Asana.** The only write operation permitted is saving the draft to a local markdown file (Step 7). If any MCP tool could write/modify/delete external data, do not call it.

---

## Step 0 - Load config

Read `5-15-config.md` from this skill's directory. Extract all values needed for subsequent steps:
- User name, Jira account ID
- Asana parent task GID, workspace GID, subtask naming pattern
- Team structure (groups and member names)
- Voice, style, content rules, and writing rules

If the file is missing or incomplete, stop and tell the user: "Run /lead-5-15-setup first to generate your config."

## Report Format

```text
1) What happened this week?
   [narrative]

   Team updates - [Group 1]:
   [highlights]

   Team updates - [Group 2]:
   [highlights]

2) What was planned and wasn't done?
   [items from last week's Q3 that didn't happen]

3) What are the key priorities for next week (3-5 tasks)?
   [3-5 bullet priorities]

4) Top achievement/breakthrough (include best use of AI if nothing else)
   [highlight(s)]

5) Suggestions and improvement ideas (include AI opportunity if nothing else)
   [suggestions or N/A]
```

Team update sections should match the groups defined in the config. If the user has no team, omit team update sections entirely.

---

## Steps

### Step 1 - Determine reporting period

Calculate Monday-Friday of the current week. Show the user:
```text
Reporting period: YYYY-MM-DD (Mon) - YYYY-MM-DD (Fri)
Report date: YYYY-MM-DD (Friday)
```
Ask: "Confirm this period, or specify a different week?"

If the user has team members in their config, also ask: "Do you want to pull team members' 5/15s for the team summary sections?"

### Step 2 - Parallel data gathering

Once the user confirms the period, **dispatch three subagents in parallel** using the Agent tool. Each subagent returns **raw data only** - cross-referencing happens in the main agent after all complete.

Pass each subagent the relevant config values (user name, Jira account ID, Asana GIDs, etc.) from Step 0.

**Subagent A - Tempo worklogs** (curl - no Tempo MCP available):
```bash
source ~/.env && curl -s -H "Authorization: Bearer $TEMPO_API_TOKEN" \
  "https://api.tempo.io/4/worklogs?from=FROM_DATE&to=TO_DATE&limit=1000"
```
- Paginate: check `metadata.next`, fetch subsequent pages until exhausted.
- Filter by the user's Jira account ID (from config).
- Exclude: admin/policy review entries and regular 1:1s - these are time tracking only.
- Return entries grouped by theme/initiative. Each worklog has `timeSpentSeconds`, `description`, and `issue.key`.

**Subagent B - Calendar events + Drive transcripts** (Google Workspace MCP):
- Use `listCalendarEvents` to get events for the reporting period.
- Filter out: declined events, automated entries, purely operational recurring syncs.
- Use `searchDrive` for transcripts (terms: `"transcript"`, `"Meet"`, `.vtt`, `"recording"`). Match to events by date.
- For each matched transcript, extract key discussion points, decisions, and action items involving the user.
- Return: list of calendar events (with attendees, title, date) and any transcript extracts. Do NOT classify as Covered/Uncovered - that requires Tempo data.
- **If Google Workspace MCP fails**: return a clear error message stating which service failed and why. Do not return empty results.

**Subagent C - Previous 5/15** (Asana MCP):
- Use `asana_get_tasks` to fetch subtasks of the parent task GID (from config).
- Find the most recent subtask before the current week.
- Use `asana_get_task` to read its full `notes` field.
- Return the **Q3 priorities** from that previous 5/15.

If errors occur in any subagent, read `troubleshooting.md` in this skill directory.

### Step 3 - Build coverage map + ask for context

After all subagents complete, cross-reference Tempo entries (A) against calendar events (B) to build a coverage map:
- **Covered** - event has a matching Tempo description, Drive transcript, or both
- **Uncovered** - no supporting context from any source

Present uncovered significant events and ask for brief context:
```text
I found the following meetings with no transcript or Tempo detail.
A sentence or two on each will help me draft more accurately:

1. [Event name] (date) - what was this about?
2. ...

Reply with context for each, or skip any you don't want included.
```

**Do NOT assume** a calendar-only entry is a regular 1:1 - only the user can confirm that. Wait for response before proceeding.

If Subagent B reported a Google Workspace error, identify Tempo entries that look calendar-sourced (description is just a meeting name with no detail) and present those as uncovered events instead.

### Step 4 - Fetch team members' 5/15s (if requested)

If the user said yes in Step 1, read team member names from the config's Team Structure section. Use Asana MCP to search for each member's 5/15:
- Use `asana_search_tasks` in the workspace GID (from config) with text `5/15 {Name} DATE`.
- Use `asana_get_task` to read the task's `notes` field.
- Use `asana_get_stories_for_task` to check comments - some members post content there instead.

**Validate freshness:** Fetch both current and previous week for each member. If content is identical, it's a stale clone - don't use it.

Report submission status before drafting:
```text
Team 5/15 status:
- [Name]: Submitted / Not submitted (stale clone) / WIP (updated but not marked done)
```

### Step 5 - Synthesize and draft

**You MUST read the file `writing-rules.md` located in this skill's directory before writing any draft content.** Follow every rule in that file exactly - no exceptions.

**Also apply all rules from the config file:** voice/tone, content rules, writing rules, and style notes. The config captures this user's specific preferences - follow them.

Using all gathered data, draft the full 5/15 in the report format above.

### Step 5b - Source audit

Before presenting the draft, cross-reference it against the raw source data. This catches omissions and ungrounded statements.

**Check each of these:**

1. **Tempo coverage** - For every Tempo entry that wasn't explicitly excluded, verify its theme appears in the draft. Flag any significant entry that's missing.
2. **Calendar coverage** - For every non-excluded calendar event, verify it's either in the draft or was explicitly excluded with a reason. Flag any that were silently dropped.
3. **Q2 completeness** - Compare every item from last week's Q3 against this week's Tempo logs. Verify each is either represented in Q1 (done) or Q2 (not done). Flag any that disappeared.
4. **Ungrounded statements** - Scan the draft for claims, decisions, or outcomes that don't trace back to any source data. Flag anything that looks fabricated.

**Present the audit alongside the draft as a coverage report:**
```text
Source audit:
- Tempo: X/Y entries represented (Z excluded: [reasons])
- Calendar: X/Y events covered (Z excluded: [reasons])
- Previous Q3: X/Y priorities accounted for
- Ungrounded statements: [none / list]
```

If the audit reveals gaps, fix them in the draft before presenting.

### Step 6 - Present draft for review

Show the full draft followed by the source audit report. Ask:
```text
Draft ready. Review above.

Options:
  [1] Save to file as-is
  [2] I'll edit it - paste the updated version
  [3] Re-draft a specific section (tell me which + what to change)
  [4] Cancel
```

### Step 7 - Save draft

Ensure the output directory exists (`mkdir -p ~/claude/output/515s/`), then save to `~/claude/output/515s/5-15-YYYY-MM-DD.md` (Friday date). If file exists, append with a separator. Content should be exactly the 5/15 text with no metadata.

```text
Draft saved to ~/claude/output/515s/5-15-YYYY-MM-DD.md
Copy-paste the content into Asana when ready.
```
