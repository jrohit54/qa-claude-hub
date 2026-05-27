---
name: e2e-skip-audit
description: "Audit all test.skip and test.fail in E2E tests — checks linked Jira/Asana ticket statuses, flags resolved/untracked issues, and outputs a unified table. Invoke with /e2e-skip-audit."
---

# E2E Skip/Fail Audit

Scans all E2E test files for `test.skip` and `test.fail` annotations, checks the status of linked Jira and Asana tickets, and produces a single actionable table.

## When to Use

**Only when explicitly invoked via `/e2e-skip-audit`.** This skill should never auto-trigger.

## Instructions

When invoked, execute the following steps in order.

### Step 0: Ask scope

Use the **AskUserQuestion** tool to ask which platform to audit. Provide exactly these 3 options (no "Recommended" label, no default):

- **Web** — scans `apps/test/web-e2e/features/` for Playwright `test.skip`/`test.fail`
- **Mobile** — scans `apps/mobile-expo/test/` for Jest/Detox skip patterns (see note below)
- **Both Web and Mobile**

> **Note on mobile E2E**: Mobile tests use Detox + Jest, not Playwright. Skipping is handled by a custom `DetoxSkipEnvironment` that programmatically skips tests at runtime based on `@intl` tags and country config — not via `test.skip()`/`test.fail()` calls. The mobile scan looks for `it.skip`, `describe.skip`, `xit`, and `xdescribe` patterns instead. Currently there is only 1 mobile test file and no skip/fail annotations — so this scan will typically return nothing.

### Step 1: Scan for skip/fail annotations

Use two targeted Grep passes to keep context small. Run both in parallel.

#### 1a. Scan `test.fail` (always included) — Web only

```
Grep:
  pattern: test\.fail
  path: apps/test/web-e2e/features/
  output_mode: content
  context: 5 lines above, 2 below
  head_limit: 0
```

Exclude matches in `test-fixture.ts` (framework utility, not a test issue).

All other `test.fail` matches are ALWAYS included in the table — no further filtering.

#### 1b. Scan `test.skip` (pre-filtered) — Web only

**First**, get the list of files with matches:

```
Grep:
  pattern: test\.skip
  path: apps/test/web-e2e/features/
  output_mode: files_with_matches
  head_limit: 0
```

**Discard** any files matching these patterns (helper/utility files):
- `**/pages/**` (e.g., `BasePage.ts`)
- `**/steps/**` (e.g., `UserAPISteps.ts`, `common.ts`)
- `**/scripts/**` (e.g., `create-test-list.js`)

**Then**, for each remaining file, do a targeted Grep within that file:

```
Grep:
  pattern: test\.skip
  path: <file path>
  output_mode: content
  -B: 5
  -A: 2
  head_limit: 0
```

Run these per-file Greps in parallel where possible.

#### 1c. Mobile E2E scan (if mobile scope selected)

Mobile uses Detox + Jest. Scan for Jest skip patterns:

```
Grep:
  pattern: (it\.skip|describe\.skip|xit|xdescribe)\s*\(
  path: apps/mobile-expo/test/ui-tests/
  output_mode: content
  -B: 3
  -A: 2
  head_limit: 0
```

If no matches found, report "No skipped/failed mobile E2E tests found" and continue with web results (if both selected).

### Step 2: Classify each match

Apply this decision tree to every match. Evaluate top-to-bottom — **first matching rule wins**.

```
1. Is the match in test-fixture.ts?
   → EXCLUDE (framework utility)

2. Is it test.fail?
   → INCLUDE (always — known bug signal)

3. Is it test.skip('Test name', {tag}, async ...)?
   (the skip IS the test definition, not a conditional inside a test body)
   → INCLUDE (permanent skip — needs ticket or cleanup)

4. Is there a ticket reference (MBNXT-* or asana.com/*/task/*)
   in the skip message or within 5 lines above?
   → INCLUDE (issue-tracked, regardless of any runtime condition)

5. Does the skip reason mention "flaky", "FIXME", "needs to be fixed",
   "to be enabled back", "to be resolved", or similar?
   → INCLUDE (untracked issue)

6. Is the skip conditional on app.locale / LOCALE_CODE / process.env /
   getBackend() / runtime data (missing deal, expired, no voucher)?
   → EXCLUDE (expected runtime behavior)

7. Anything else?
   → INCLUDE (safer to surface than to hide)
```

For each included match, extract:
- **Test name** (the string passed to `test.skip(name, ...)` or the parent `test(name, ...)`)
- **File path** (relative to `apps/test/web-e2e/`)
- **Line number**
- **Type**: `test.skip` or `test.fail`
- **Ticket ID**: Jira key or Asana task ID, or "none"
- **Reason text** from the skip/fail message or preceding comments

### Step 3: Deduplicate tickets

Build a unique list of:
- **Jira tickets**: all unique `MBNXT-XXXXX` references
- **Asana tasks**: all unique task IDs

### Step 4: Check ticket statuses

Run the Jira batch query and all Asana calls in parallel.

#### Jira tickets — single batched JQL query

Fetch all tickets in one API call:

```bash
curl -s -u "$JIRA_EMAIL:$JIRA_API_TOKEN" \
  "https://yourcompany.atlassian.net/rest/api/3/search" \
  --data-urlencode "jql=key in (MBNXT-XXXXX,MBNXT-YYYYY,...)" \
  --data-urlencode "fields=status,resolution,reporter,assignee,summary" \
  --data-urlencode "maxResults=50"
```

Parse the `issues` array and build a lookup map keyed by ticket key. Extract for each:
- `status.name`
- `resolution.name` (or "Unresolved")
- `reporter.displayName` (or "None")
- `assignee.displayName` (or "Unassigned")

If `JIRA_EMAIL` or `JIRA_API_TOKEN` are not set, warn the user and suggest `/setup-wizard`. Stop execution.

#### Asana tasks — parallel MCP calls

For each unique Asana task, use the MCP tool:

```
mcp__asana__asana_get_task(
  task_id: "<task_id>",
  include_comments: false,
  include_subtasks: false,
  opt_fields: "name,completed,assignee.name,created_by.name,completed_at"
)
```

Run all Asana calls in parallel with the Jira batch call.

If the Asana MCP tool is not available, warn the user and show "Asana unavailable" in Status column.

### Step 5: Categorize results

Assign each test to one of these four categories (in this priority order):

| Category | Row label in "Action Needed" column | Condition |
|----------|--------------------------------------|-----------|
| **Requires attention — ticket resolved but test still skipped/failed** | `Attention needed` | Jira status is `Released`, `Done`, `Closed` (resolution = `Done`, `Fixed`) **OR** Asana task `completed = true` |
| **Decide: adapt or remove — ticket Won't Do** | `Adapt or remove` | Jira resolution is `Won't Do`, `Won't Fix`, `Duplicate`, `Cannot Reproduce` |
| **Create ticket — no tracking** | `Create ticket` | No Jira or Asana ticket referenced at all |
| **OK — tracked, ticket still open** | `Tracked, OK` | Ticket exists and is still open/unresolved (Backlog, To Do, In Progress, etc.) |

**Important**: Always use the exact row labels above. Do not shorten or vary them (e.g., do not use "Attention" instead of "Attention needed", or "Tracked" instead of "Tracked, OK").

### Step 6: Output the table

Produce a **single Markdown table** grouped by category (use bold separator rows for group headers). Columns:

| Column | Description |
|--------|-------------|
| # | Sequential row number |
| Action Needed | Category label from Step 5 |
| Type | `test.skip` or `test.fail` |
| Test Name | Extracted test name |
| File | File path relative to `apps/test/web-e2e/` (short form, omit `features/` prefix if present) |
| Line | Line number |
| Ticket | Full clickable link — Jira: `[MBNXT-XXXXX](https://yourcompany.atlassian.net/browse/MBNXT-XXXXX)`, Asana: `[Asana XXXXXXXXX](https://app.asana.com/0/0/XXXXXXXXX)`, or "none" |
| Ticket Status | Status from API (e.g., "Released / Done", "Backlog", "Won't Do", "Open", "Completed (date)") |
| Reporter | From Jira `reporter.displayName` or Asana `created_by.name` |
| Assignee | From Jira `assignee.displayName` or Asana `assignee.name` |

For rows with no ticket (category "Create ticket"), show `—` for Reporter and Assignee. Include the reason from the code in the Ticket Status column if available (e.g., `Reason: "flaky — selected dates not available"`).

Sort rows: group by category in the order listed above, then by file path within each group.

End the table with a **Totals** summary line:
```
**Totals**: X attention needed, Y adapt/remove, Z create ticket, W tracked OK. ~N locale/env-based conditional skips excluded (expected runtime behavior).
```

### Error Handling

- **Jira batch query fails**: fall back to individual curl calls per ticket; if those also fail, show "API error" in Status column
- **Asana MCP unavailable**: warn user, show "Asana unavailable" in Status column
- **No `JIRA_EMAIL`/`JIRA_API_TOKEN`**: tell user to run `/setup-wizard` or set credentials in `.claude/settings.local.json`, then stop
- **No test.skip/fail found**: output "No skipped or failed E2E tests found"
- **JQL maxResults exceeded (>50 tickets)**: add `startAt` pagination or split into multiple JQL calls
