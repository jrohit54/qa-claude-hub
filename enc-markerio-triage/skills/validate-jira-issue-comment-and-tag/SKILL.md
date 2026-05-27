---
name: validate-jira-issue-comment-and-tag
description: >
  Use when the user runs `/validate-jira-issue-comment-and-tag ENC-XXXX` and wants to
  automatically validate or reproduce a bug on your QA platform using the Machine
  Readable steps from an existing `[AI Generated - Steps to Reproduce]` Jira
  comment on the specified ENC ticket.
---

# Skill: validate-jira-issue-comment-and-tag

## Invocation

```
/validate-jira-issue-comment-and-tag ENC-XXXX
```

## Configuration

| Setting | Value |
|---|---|
| Jira Cloud ID | `d22269b5-12fa-4277-9276-734d96c6467d` |
| Jira project | `ENC` |
| your QA platform base URL | `https://platform.yourcompany.com` |
| playwright-cli session | `yourcompany` |
| Comment tag to find | `[AI Generated - Steps to Reproduce]` |
| Comment tag to post | `[AI-Tester]` |
| Label (reproducing) | `AI_Confirmed` |
| Label (not reproducing) | `AI_NotReproduced` |
| Screenshot filename | `AI_Tester_Evidence.png` |
| Screenshot path | `/tmp/AI_Tester_Evidence.png` |

## Required Environment Variables

Create a `.env` file in the project root or export these in the shell:

```
ATLASSIAN_EMAIL=your@email.com
ATLASSIAN_API_TOKEN=<your personal Atlassian API token>
```

Generate a token at: https://id.atlassian.com/manage-profile/security/api-tokens

## your QA platform Editor Login

- API key: stored in `QA_PLATFORM_EDITOR_API_KEY` env var (see team vault)
- User: `b2b-be-qa-platform+content-editor@yourcompany.com`

Add to `.env`:
```
QA_PLATFORM_EDITOR_API_KEY=<see secrets link below>
```

**Secrets:** Ask your QA platform lead for the passwords/API keys needed above.

Login command:

```bash
TOKEN=$(curl -s \
  -H "g-api-key: $QA_PLATFORM_EDITOR_API_KEY" \
  "https://api.yourcompany.com/user/core/me" \
  | python3 -c "import sys,json; print(json.load(sys.stdin)['token'])")

# Set token and navigate in a single run-code call.
# IMPORTANT: eval+reload does NOT work — React re-auth fires before reload completes.
# Must use run-code with goto → setItem → waitForTimeout(1000) → goto deal URL, all in one call.
playwright-cli -s=yourcompany run-code "async function(page){await page.goto('https://platform.yourcompany.com');await page.evaluate(function(t){localStorage.setItem('grpn_admin_token',t)}, '$TOKEN');await page.waitForTimeout(1000);return page.goto('<TARGET_DEAL_URL>')}"
sleep 4
playwright-cli -s=yourcompany snapshot
```

Replace `<TARGET_DEAL_URL>` with the actual deal URL from the `goto` step.

After navigation, confirm the page title is "Deal | YourCompany IQ" and URL matches — NOT the login page.

Navigate after login using `run-code` (NOT `open` — `open` resets the session):

```bash
playwright-cli -s=yourcompany run-code "async function(page){return page.goto('<url>')}"
```

## playwright-cli Rules (Critical)

| Scenario | Correct approach |
|---|---|
| Setting values, dispatching events, reading DOM state | Use `eval` |
| All clicks (React synthetic events) | Use `run-code "async function(page){return page.click('selector')}"` |
| Navigating after login | Use `run-code page.goto()` — NEVER use `open` |
| Semicolons inside `run-code` function body | NEVER — causes SyntaxError |
| Arrow functions inside `eval` | NEVER — causes "not well-serializable" error |

---

## Full Skill Flow

### Section 0 — Credentials Check

Before doing anything else, check that `QA_PLATFORM_EDITOR_API_KEY` is available by sourcing known `.env` locations:

```bash
for f in ~/.env ~/work/claude_home/jira-issues-group-validate/.env; do
  [ -f "$f" ] && source "$f" 2>/dev/null
done
[ -n "$QA_PLATFORM_EDITOR_API_KEY" ] && echo "set" || echo "missing"
```

If missing → **ask the user immediately**:
> "What is the `QA_PLATFORM_EDITOR_API_KEY` (the API key for `b2b-be-qa-platform+content-editor@yourcompany.com`)?"

Store the answer in `QA_PLATFORM_EDITOR_API_KEY`. Do not proceed until this is provided.

---

### Section 1 — Guard Check

1. Fetch the issue using Atlassian MCP:
   ```
   getJiraIssue { cloudId: "d22269b5-12fa-4277-9276-734d96c6467d", issueIdOrKey: "ENC-XXXX" }
   ```
   Include comments in the response (use `expand: "comments"` if needed, or call `getJiraIssueComments` separately).

2. Scan all comments for the tag `[AI Generated - Steps to Reproduce]`.
   - If NOT found → stop immediately with:
     > "No [AI Generated - Steps to Reproduce] comment found on ENC-XXXX. Run /generate-markerio-steps-to-reproduce first."

3. Scan all comments for the tag `[AI-Tester]`.
   - If found → stop immediately with:
     > "ENC-XXXX already has an [AI-Tester] validation comment. Skipping."

4. Extract the full text of the `[AI Generated - Steps to Reproduce]` comment. Locate the **Machine Readable (Playwright)** section within it.

---

### Section 2 — Parse Machine Readable Steps

The Machine Readable section contains numbered steps in this format:

```
1. goto: <url>
2. click: <selector>
3. fill: <selector> >> value: <text>
4. assert: <selector> >> visible
```

Parse each step into:
- Action type: `goto`, `click`, `fill`, or `assert`
- Parameters: URL, CSS selector, fill value, etc.

Store the parsed steps for execution in Section 4.

---

### Section 2b — Confirm Before Execution

Show the user the full list of parsed steps and the target URL, and **wait for explicit confirmation before touching your QA platform**.

Present the steps like this:

> **ENC-XXXX** — _[issue summary]_
> Ready to execute N steps on: https://platform.yourcompany.com/...
>
> Steps:
> 1. goto: ...
> 2. click: ...
> 3. ⚠️ fill: ... (potential data change)
> 4. assert: ...
>
> Proceed? (yes / skip)

Rules:
- Flag any `fill` step with ⚠️ as a potential data change
- **yes** → continue to Section 3
- **skip** → stop immediately, do not log in or touch the site, report "User skipped ENC-XXXX"

---

### Section 3 — Login to your QA platform as Editor

Run the login command from the "your QA platform Editor Login" section above, substituting `<TARGET_DEAL_URL>` with the `goto` URL from the parsed steps.

Confirm the page title is "Deal | YourCompany IQ" and NOT the login page. If still on the login page, abort and report a login failure.

---

### Section 4 — Execute Steps

Execute each parsed step in order. After each step, take a snapshot to observe the result.

**goto:**
```bash
playwright-cli -s=yourcompany run-code "async function(page){return page.goto('<url>')}"
sleep 3
playwright-cli -s=yourcompany snapshot
```

**click:**
```bash
playwright-cli -s=yourcompany run-code "async function(page){return page.click('<selector>')}"
sleep 1
playwright-cli -s=yourcompany snapshot
```

**fill:**
```bash
playwright-cli -s=yourcompany run-code "async function(page){return page.fill('<selector>', '<value>')}"
sleep 0.5
playwright-cli -s=yourcompany snapshot
```

**assert:**
```bash
playwright-cli -s=yourcompany run-code "async function(page){return page.isVisible('<selector>')}"
playwright-cli -s=yourcompany snapshot
```
- Capture the result (`true` or `false`). Do NOT fail execution on `false` — just record it.

**Tracking execution:**

For each step, record:
- Did the step succeed (no error thrown)?
- Did the UI respond as expected?
- Any unexpected behavior: element visible but unresponsive, pointer events intercepted by a parent, no state change after click, etc.

**Determining reproduction:**

The issue IS reproduced if the final expected state was NOT achieved — for example:
- Clicking a button had no visible effect
- The UI did not change state as expected
- An `assert` step returned `false`

The issue is NOT reproduced if all steps completed successfully and the UI behaved as expected.

---

### Section 4b — Log Steps to activity-log.md

After all steps are executed, append to `activity-log.md` in the project root. Log each step individually, then the Jira changes made:

```
## [YYYY-MM-DD HH:MM] Jira: ENC-XXXX
- Step 1 — goto: <url> — <page title observed> ✓/✗
- Step 2 — click: <selector> — <what happened: element clicked / timeout / side effect observed> ✓/✗
- Step 3 — fill: <selector> >> "<value>" — <what happened> ✓/✗
- Step 4 — assert: <selector> — true/false ✓/✗
- ...
- Observed: <summary of what was seen that confirms or denies the bug>
- Changed: Added comment `[AI Generated - Steps to Reproduce]` to ENC-XXXX
- Changed: Added comment `[AI-Tester] Issue still/NOT reproducing — YYYY-MM-DD` to ENC-XXXX
- Changed: Uploaded attachment `AI_Tester_Evidence.png` to ENC-XXXX
- Changed: Added label `AI_Confirmed` or `AI_NotReproduced` (was: <previous labels>) to ENC-XXXX
- Result: REPRODUCED ✗ / NOT REPRODUCED ✓
```

Rules:
- Mark each step ✓ (succeeded) or ✗ (failed/timeout/skipped)
- Note any unexpected side effects (e.g. wrong element matched, dropdown opened)
- Only include Jira `Changed:` lines for changes actually made in this session

---

### Section 5 — Take Screenshot

```bash
playwright-cli -s=yourcompany run-code "async function(page){return page.screenshot({path:'/tmp/AI_Tester_Evidence.png', fullPage:false})}"
```

---

### Section 6 — Post Jira Comment

Use Atlassian MCP `addCommentToJiraIssue` with `cloudId: "d22269b5-12fa-4277-9276-734d96c6467d"` and `issueIdOrKey: "ENC-XXXX"`.

**If reproducing**, post:

```
[AI-Tester] Issue still reproducing — <YYYY-MM-DD>

Automated reproduction attempt using the Machine Readable steps from the [AI Generated - Steps to Reproduce] comment.

**Environment:** your QA platform as ContentEditor (b2b-be-qa-platform+content-editor@yourcompany.com)
**Deal URL:** <url from goto step>

**Result: REPRODUCED ✗**

<describe what happened — which step failed, what the UI did, any error details>

**Evidence:** Screenshot AI_Tester_Evidence.png uploaded by AI.
```

**If not reproducing**, post:

```
[AI-Tester] Issue NOT reproducing — <YYYY-MM-DD>

Automated reproduction attempt using the Machine Readable steps from the [AI Generated - Steps to Reproduce] comment.

**Environment:** your QA platform as ContentEditor (b2b-be-qa-platform+content-editor@yourcompany.com)
**Deal URL:** <url from goto step>

**Result: NOT REPRODUCED ✓**

All steps from the Machine Readable section completed successfully. The reported behavior could not be triggered:
<list which steps passed and what was observed>

This issue may have been fixed or the fix may be environment-specific. Manual verification recommended before closing.

**Evidence:** Screenshot AI_Tester_Evidence.png uploaded by AI.
```

---

### Section 7 — Upload Screenshot

```bash
source .env 2>/dev/null || true
curl -s \
  -u "$ATLASSIAN_EMAIL:$ATLASSIAN_API_TOKEN" \
  -X POST \
  -H "X-Atlassian-Token: no-check" \
  -F "file=@/tmp/AI_Tester_Evidence.png;filename=AI_Tester_Evidence.png;type=image/png" \
  "https://api.atlassian.com/ex/jira/d22269b5-12fa-4277-9276-734d96c6467d/rest/api/3/issue/ENC-XXXX/attachments"
```

If the upload returns HTTP 401 → stop and tell the user:
> "Upload failed. Check ATLASSIAN_EMAIL and ATLASSIAN_API_TOKEN in .env. Generate a token at https://id.atlassian.com/manage-profile/security/api-tokens"

---

### Section 8 — Add Label

Fetch the current labels on the issue first to avoid wiping existing ones:

```
getJiraIssue { cloudId: "d22269b5-12fa-4277-9276-734d96c6467d", issueIdOrKey: "ENC-XXXX", fields: ["labels"] }
```

Then use Atlassian MCP `editJiraIssue` with the existing labels plus the new one appended:

- Reproducing: append `AI_Confirmed`
- Not reproducing: append `AI_NotReproduced`

Example MCP call:
```
editJiraIssue {
  cloudId: "d22269b5-12fa-4277-9276-734d96c6467d",
  issueIdOrKey: "ENC-XXXX",
  fields: { "labels": ["<existing_label_1>", "<existing_label_2>", "AI_Confirmed"] }
}
```

---

## Quick Reference

| What failed? | Fix |
|---|---|
| No `[AI Generated - Steps to Reproduce]` comment | Run `/generate-markerio-steps-to-reproduce` first |
| `[AI-Tester]` already exists on the issue | Already validated — skip, do not re-run |
| `open` resets browser session | Use `run-code page.goto()` to navigate after login |
| Click has no effect | React event issue — check if a parent element intercepts pointer events |
| 401 on screenshot upload | Check ATLASSIAN_EMAIL + ATLASSIAN_API_TOKEN in .env |
| Existing labels wiped | Fetch current labels first, then include them in the `editJiraIssue` call |
