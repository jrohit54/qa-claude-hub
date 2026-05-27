---
name: triage-encore-markerio-open-bugs
description: Use when the user wants to automatically triage open ENC/DL/MCE bugs that have a Marker.io session replay — queries Jira, generates steps to reproduce, and validates each issue in batch
---

# Triage Encore Marker.io Open Bugs

## Overview

Orchestrates `generate-markerio-steps-to-reproduce` and `validate-jira-issue-comment-and-tag` across all open bugs in ENC, DL, and MCE projects with Marker.io links that have not yet been processed. Processes issues in batches with one user confirmation per ticket before any execution.

**Invocation:** `/triage-encore-markerio-open-bugs`

**Secrets:** Ask your QA platform lead for the passwords/API keys needed.

---

## Section 1 — Query & Count

Fetch matching issues via Atlassian MCP:

```
searchJiraIssues:
  cloudId: "d22269b5-12fa-4277-9276-734d96c6467d"
  jql: >
    project in (ENC, DL, MCE)
    AND issuetype in (Bug, Task)
    AND status = "To Do"
    AND text ~ "Open in Marker.io"
    AND comment !~ "[AI Generated - Steps to Reproduce]"
    ORDER BY created ASC
  fields: ["summary", "description", "comment", "status"]
  maxResults: 500
```

Count the results. Present to the user:

> "Found **X** open bugs with Marker.io links not yet processed.
> Run all at once, or process in batches of 10?"

Wait for user choice before proceeding.

---

## Section 2 — Per-issue Processing Loop

Process issues in the selected batch size. For each issue:

### Step A — Route

Scan the issue's comments for `[AI Generated - Steps to Reproduce]`.

- **Found** → extract the **Machine Readable (Playwright)** section from that comment into memory → skip to Step C
- **Not found** → go to Step B

### Step B — Generate Steps

Invoke the `generate-markerio-steps-to-reproduce` skill for this ticket.

When the skill posts the `[AI Generated - Steps to Reproduce]` comment, the Machine Readable steps are already present in Claude's context. Capture them into memory — **do not re-read from Jira**.

If the generate skill reports an empty session replay or no Marker.io link → log as skipped with reason → move to next issue.

### Step C — Validate

Invoke the `validate-jira-issue-comment-and-tag` skill for this ticket.

The skill will show the parsed steps, ask for confirmation, and wait for the user's "yes" or "skip" before touching your QA platform. If the user skips → log as "user skipped" → move to next issue.

### Step D — Log result

Record for the batch summary:
- Ticket key
- Outcome: `reproduced ✗` / `not reproduced ✓` / `skipped (reason)`

---

## Section 3 — Circuit Breaker

Track errors by type (e.g. `markerio_fetch`, `claude_api`, `jira_post`). If the same error type occurs 3 times in a row → stop the entire batch and report:

> "Aborting: <error_type> failed 3 times. Fix the issue and re-run."

This prevents cascading failures (e.g. expired credentials) from processing an entire queue with bad data.

---

## Section 4 — Batch Wrap-up

After all issues in the current batch are processed, report:

> "Batch complete:
> - ✗ Reproduced: X
> - ✓ Not reproduced: Y
> - ⏭ Skipped: Z
>
> **N issues remaining.** Continue with next batch of 10? (yes / no)"

If no more issues remain, report final totals and stop.

---

## Skip Conditions

| Condition | Action |
|---|---|
| No Marker.io link found in description | Skip, log reason |
| Session replay is empty (no rrweb events) | A "manual review required" comment is posted automatically; log as processed |
| `hasSessionReplay: false` | Same as above — comment posted, log as processed |
| User selects "skip" at confirmation step | Skip, log as "user skipped" |

---

## Quick Reference

| What failed? | Fix |
|---|---|
| JQL returns 0 results | Check projects = ENC/DL/MCE, status = "To Do", description has "Open in Marker.io" link |
| Generate skill skips (empty replay) | Comment was posted; ticket is processed — move on |
| Validate skill fails login | your QA platform session may be stale — re-run login from `validate-jira-issue-comment-and-tag` Section 3 |
| Circuit breaker trips on `markerio_fetch` | MARKER_SESSION expired — refresh via `tsx src/index.ts extractCookie` |
| Circuit breaker trips on `claude_api` | Check LITELLM_API_KEY |
| User wants to stop mid-batch | Say "stop" — log what was completed, exit cleanly |
