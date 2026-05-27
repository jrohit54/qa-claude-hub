# enc-markerio-triage

Automates the full ENC bug triage pipeline: Marker.io session replay → steps to reproduce → automated validation on your QA platform.

## Install

```
/plugin install enc-markerio-triage@qa-team
```

## Skills

### `/triage-encore-markerio-open-bugs`

Orchestrates the full pipeline across all open ENC bugs. Queries Jira for bugs that have a Marker.io link but no `[AI-Tester]` comment yet, then runs the two skills below on each one in sequence.

**Usage:**
```
/triage-encore-markerio-open-bugs
```
No arguments. Prompts for batch size (default 10), then asks for confirmation before executing each ticket.

**Flow:**
1. JQL query → count matching issues → confirm batch size
2. Per ticket: generate STR (if missing) → preview steps → validate on your QA platform
3. Batch summary after each batch; prompts to continue

---

### `/generate-markerio-steps-to-reproduce`

Pulls the rrweb session replay from a Marker.io issue linked in a Jira ticket, parses user interactions, and posts a `[AI Generated - Steps to Reproduce]` comment with two formats: human-readable prose and machine-executable Playwright steps.

**Usage:**
```
/generate-markerio-steps-to-reproduce ENC-2913
```

**Output:** Jira comment tagged `[AI Generated - Steps to Reproduce]` containing:
- **Human Readable** — numbered prose with Expected / Actual
- **Machine Readable (Playwright)** — `goto` / `click` / `fill` / `assert` steps

**Skips if:** ticket already has `[AI Generated - Steps to Reproduce]` comment, or Marker.io session replay is empty.

---

### `/validate-jira-issue-comment-and-tag`

Reads the Machine Readable steps from an existing `[AI Generated - Steps to Reproduce]` comment, replays them on your QA platform as a ContentEditor, posts a `[AI-Tester]` comment with the result, uploads a screenshot, and adds a label.

**Usage:**
```
/validate-jira-issue-comment-and-tag ENC-2913
```

**Output:**
- Jira comment tagged `[AI-Tester]` — result + observed behavior
- Screenshot `AI_Tester_Evidence.png` attached to the ticket
- Label: `AI_Confirmed` (reproduced) or `AI_NotReproduced`

**Skips if:** no `[AI Generated - Steps to Reproduce]` comment exists, or `[AI-Tester]` already present.

---

## Typical Workflow

```
# Triage everything at once (recommended):
/triage-encore-markerio-open-bugs

# Or handle a single ticket manually:
/generate-markerio-steps-to-reproduce ENC-2913
/validate-jira-issue-comment-and-tag ENC-2913
```

## Prerequisites

| Requirement | Notes |
|---|---|
| `MARKER_EMAIL` / `MARKER_PASSWORD` | Marker.io account — ask your QA platform lead |
| `ANTHROPIC_API_KEY` | Optional — Claude generates steps inline if not set |
| `ATLASSIAN_EMAIL` + `ATLASSIAN_API_TOKEN` | For screenshot upload — generate at id.atlassian.com |
| `QA_PLATFORM_EDITOR_API_KEY` | your QA platform ContentEditor account — ask your QA platform lead |
| `playwright-cli` | Must be installed and in `$PATH` |
| Atlassian MCP | Must be configured in Claude Code |

All credentials go in a `.env` file at the project root.
