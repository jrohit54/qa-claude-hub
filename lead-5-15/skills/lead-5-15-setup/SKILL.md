---
name: lead-5-15-setup
description: One-time onboarding for the 5/15 report skill - verifies integrations, extracts writing style from past reports, and generates a config file.
user_invocable: true
---

# 5/15 Setup Skill

Run this once before using the `lead-5-15-report` skill. It verifies your integrations work, learns your writing style from past 5/15 submissions, and generates a config file that the report skill reads at runtime.

## CRITICAL: Read-Only Access

**You MUST NOT write, modify, or delete anything in Google Drive, Google Docs, Google Sheets, Google Calendar, Gmail, or Asana.** The only write operation permitted is saving `5-15-config.md` locally.

---

## Phase 1 - Verify integrations

Test each integration and report status. For any that fail, guide the user through setup.

**Tempo API:**
```bash
source ~/.env && LAST_MONDAY=$(if date -v-Mon +%F 2>/dev/null; then :; else date -d 'last monday' +%Y-%m-%d; fi) && \
  curl -s -H "Authorization: Bearer $TEMPO_API_TOKEN" \
  "https://api.tempo.io/4/worklogs?from=$LAST_MONDAY&to=$(date +%Y-%m-%d)&limit=1"
```
- If 401: "Your Tempo API token is expired or missing. Generate one in Jira -> Tempo -> API Integration, then add `TEMPO_API_TOKEN=<token>` to `~/.env`."
- If connection error: "Can't reach Tempo API. Check your network or VPN."
- If 200: Tempo is working.

**Google Workspace MCP:**
- Try `listCalendarEvents` for today's date.
- If error or no response: "Google Workspace MCP isn't connected. Run `npx google-workspace-mcp accounts add work` to authenticate."
- If success: Google Workspace is working.

**Asana MCP:**
- Try `asana_list_workspaces`.
- If error: "Asana MCP isn't connected. Check your MCP server configuration for the Asana server."
- If success: Asana is working.

Report status:
```text
Integration status:
- Tempo API: [OK / FAILED - reason]
- Google Workspace MCP: [OK / FAILED - reason]
- Asana MCP: [OK / FAILED - reason]
```

If any integration failed, help the user fix it before proceeding. All three must be working to continue.

---

## Phase 2 - Gather user context

### 2a - Basic info

Ask the user (one question at a time):

1. "What's your full name as it appears in your 5/15 submissions?" (used for Asana task naming and searching)
2. "What's your Jira account ID? You can find it in Jira -> Profile -> Account ID, or I can search for it if you tell me your Jira email."
   - If they provide an email, use the Atlassian MCP or Tempo API to look up their account ID.
3. "Do you lead a team? If so, list your direct reports and how they're grouped (e.g., Web QA: Alice, Bob; Mobile QA: Carol, Dave). If not, just say no."

### 2b - Find 5/15 parent task

Search Asana for the user's 5/15 submissions:
- Use `asana_search_tasks` with text `5/15 {user's name}` to find their submissions.
- Identify the parent task GID by checking `asana_get_task` on one of the found tasks and reading its `parent` field.
- Also note the workspace GID from the task data.

If no tasks found, ask: "I couldn't find your past 5/15 submissions in Asana. Can you share a link to one of your past 5/15 tasks?"

### 2c - Extract writing style from past 5/15s

Read the last 5-10 5/15 submissions (most recent first):
- Use `asana_get_task` on each subtask to read the `notes` field.
- Use `asana_get_stories_for_task` to check comments (some people post content as comments).
- Skip any that are empty or stale clones (identical to the previous week).

Analyze across all submissions for:

**Voice patterns:**
- Formality level (casual, conversational, professional, formal)
- Person (first person "I", third person)
- Characteristic phrases or expressions the user repeats
- 3-5 direct quotes that capture the user's natural writing style

**Structure patterns:**
- How Q1 is organized (thematic, chronological, by project)
- Whether they lead with leadership/people context or technical work
- How they handle team updates (detailed bullets, narrative, brief highlights)
- Q4/Q5 tone (brief, reflective, detailed)

**Content preferences:**
- What types of activities they consistently include
- What they consistently exclude (routine meetings, admin, etc.)
- How they handle "planned but not done" (honest, brief, detailed)
- How specific their Q3 priorities are

---

## Phase 3 - Generate config

Generate `5-15-config.md` using the template below, populated with everything gathered in Phase 2.

Present the full config to the user:
```text
Here's your generated config based on your last [N] 5/15 submissions.
Review it and let me know if anything needs adjusting - especially:
- The voice examples (do these sound like you?)
- The exclusion rules (anything missing or wrong?)
- Team structure (anyone missing or mis-grouped?)
```

Wait for the user to review and request changes. Apply any edits they ask for.

Once approved, save to the skill directory as `5-15-config.md`:
```text
Config saved to [skill directory]/5-15-config.md
You're all set. Run /lead-5-15-report to generate your first report.
```

---

## Config Template

```markdown
---
name: 5-15-config
generated_by: lead-5-15-setup
generated_on: YYYY-MM-DD
---

## User
- **Name:** [full name]
- **Jira Account ID:** [account ID]

## Asana
- **Parent Task GID:** [GID of the parent task containing 5/15 subtasks]
- **Workspace GID:** [workspace GID]
- **Subtask naming pattern:** 5/15 - [Name] - YYYY-MM-DD

## Tempo
- **API Token env var:** TEMPO_API_TOKEN (read from ~/.env)
- **API Base URL:** https://api.tempo.io/4

## Team Structure
[If no team, write "No direct reports."]

### [Group 1 name]
- [Name]
- [Name]

### [Group 2 name]
- [Name]

## Voice & Style

**Tone:** [casual / conversational / professional / formal]
**Person:** [first / third]
**Characteristic phrases:**
- "[quote 1]"
- "[quote 2]"
- "[quote 3]"

**Style notes:**
- [observation about how they structure Q1]
- [observation about team updates style]
- [observation about Q4/Q5 approach]
- [any other distinctive patterns]

## Content Rules

**Always include:**
- [pattern observed from past reports]

**Always exclude:**
- [pattern observed, e.g., "routine 1:1s unless notable"]
- [pattern observed, e.g., "recurring meeting attendance"]

## Writing Rules
- Never mention time spent on specific activities (no durations).
- Use bullet points for sub-items, not inline numbered lists.
- Each distinct activity gets its own line for scannability.
[Add any user-specified rules here]
```
