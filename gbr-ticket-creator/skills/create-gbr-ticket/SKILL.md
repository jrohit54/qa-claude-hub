---
name: create-gbr-ticket
description: Use when asked to create a GBR ticket, file a B2B bug report, or raise an issue via the YourCompany internal service desk portal for merchant-facing tools (Merchant Center, AIDG, Deal Estate, Salesforce, DCT, etc.)
---

# Create GBR Ticket

## Overview

Files a B2B bug report or suggestion via the YourCompany internal Jira Service Desk (GBR portal). Gathers required fields, previews the ticket, and creates it via the API.

**Invocation:** `/create-gbr-ticket`

---

## Config

| Item | Value |
|------|-------|
| Service Desk ID | `1517` |
| Portal group | `1716` (B2B Issues) |
| Request Type | `2532` (B2B All in One Bug Reporting) |
| Jira base URL | `https://yourcompany.atlassian.net` |

**Required env vars:**
```bash
JIRA_EMAIL=<your-yourcompany-email>
JIRA_API_TOKEN=<your-jira-api-token>
```

Generate a Jira API token at: https://id.atlassian.com/manage-profile/security/api-tokens

---

## Step 1 — Credential Check

Before anything, verify credentials are available:

```bash
[ -n "$JIRA_EMAIL" ] && [ -n "$JIRA_API_TOKEN" ] && echo "ok" || echo "missing"
```

If missing, ask the user:
> "Please set `JIRA_EMAIL` and `JIRA_API_TOKEN` in your environment. Generate a token at https://id.atlassian.com/manage-profile/security/api-tokens"

Do not proceed until both are set.

---

## Step 2 — Gather Bug Details

Use context from the current conversation if already available (Slack thread, prior discussion, deal IDs, etc.). Otherwise ask the user for:

1. **Summary** — one-line title (start with a verb: Fix / Investigate / Block / Prevent)
2. **Issue Type** — Bug or Suggestion?
3. **Tool** — which system is affected? (see Tool Map below)
4. **Steps to Reproduce** — numbered steps
5. **Expected Behavior** — what should happen
6. **Actual Behavior** — what actually happens
7. **Impact** — Low / Medium / High (see Impact Guide below)
8. **Country/Region** — USA, EMEA, GLOBAL, etc.
9. **Optional:** Bug URL, SF Account ID, Merchant Permalink, B Cookie

---

## Tool Map

| Label | ID |
|-------|----|
| Merchant Center (global) | `30313` |
| MC - Campaign creation/editing (DCT/CB/CE) | `25563` |
| MC - Sponsored Listings | `25562` |
| MC - Support | `27289` |
| AIDG | `27291` |
| MIA | `27292` |
| RBAC | `25564` |
| AOG - Ads of YourCompany | `25565` |
| Gazebo - Deal Wizard | `25566` |
| DE - Deal Estate | `25567` |
| Salesforce | `25568` |
| Voucher Inventory Service (VIS) | `25569` |
| Salesloft | `25571` |
| Payments & Orders | `25572` |
| Voucher redemption (Post-Purchase) | `25573` |
| Booking Tool | `25575` |
| Unbabel | `25576` |
| Cyclops / M&M | `25577` |
| Pizza | `25578` |
| Zingtree | `25580` |
| Connectivity & Bookability | `30143` |
| Sponsored Campaigns | `31526` |

---

## Impact Guide

| Level | ID | When to use |
|-------|----|-------------|
| Low | `25203` | Single merchant / one-off case |
| Medium | `25204` | Some users or customers affected |
| High | `25205` | Many users / customers impacted |

---

## Step 3 — Build Description

Assemble the `customfield_16908` value using this template:

```text
**Steps to Reproduce:**
1. [step]
2. [step]
...

**Expected Behavior:**
[what should happen]

**Actual Behavior:**
[what actually happens]

**Example Case:**
- [deal ID / PDS ID / SF account / other identifiers]
- Reference: [URL if available]
```

---

## Step 4 — Preview

Show the assembled ticket to the user:

```text
Summary:      <value>
Issue Type:   Bug / Suggestion
Tool:         <label>
Impact:       Low / Medium / High
Region:       <value>
SF ID:        <value or N/A>
Bug URL:      <value or N/A>
---
Description:
<assembled description>
```

Ask: **"Does this look good? Type 'yes' to submit or make corrections."**

Do not proceed without confirmation.

---

## Step 5 — Create the Ticket

```bash
curl -s -X POST "https://yourcompany.atlassian.net/rest/servicedeskapi/request" \
  -H "Authorization: Basic $(echo -n "$JIRA_EMAIL:$JIRA_API_TOKEN" | base64)" \
  -H "Content-Type: application/json" \
  -H "Accept: application/json" \
  -d '{
    "serviceDeskId": "1517",
    "requestTypeId": "2532",
    "requestFieldValues": {
      "summary": "<summary>",
      "customfield_21905": {"id": "<issue_type_id>"},
      "customfield_22151": {"id": "<tool_id>"},
      "customfield_16908": "<description>",
      "customfield_22071": [{"id": "<region_id>"}],
      "customfield_22043": {"id": "<impact_id>"},
      "customfield_22076": "<bug_url_or_NA>",
      "customfield_17803": "<merchant_permalink_or_NA>",
      "customfield_10417": "<sf_id_or_NA>",
      "customfield_21902": "<bcookie_or_NA>"
    }
  }'
```

**Issue Type IDs:** Bug = `24725` | Suggestion = `24726`

**Region IDs:**

| Region | ID |
|--------|----|
| GLOBAL | `25262` |
| NAM | `25263` |
| EMEA | `25264` |
| UK | `25265` |
| USA | `25260` |
| CA | `25274` |
| FR | `25259` |
| IT | `25261` |
| ES | `25266` |
| DE | `25267` |
| PL | `25268` |
| NL | `25269` |
| BE | `25270` |
| UAE | `25271` |
| AU | `25272` |
| IE | `25273` |

---

## Step 6 — Confirm

On success, extract `issueKey` from the response and confirm:

> "GBR ticket **[GBR-XXXX](https://yourcompany.atlassian.net/browse/GBR-XXXX)** created."

If the API returns an error, show the raw error body and ask the user how to proceed.

---

## Common Mistakes

| Mistake | Fix |
|---------|-----|
| Omitting optional fields entirely | Always send `"N/A"` for optional text fields when not applicable (including `customfield_22076`) |
| Using wrong tool ID | Match label exactly from Tool Map — don't guess |
| Submitting without preview | Always show preview and wait for "yes" |
| Using personal credentials in the skill file | Always use `$JIRA_EMAIL` / `$JIRA_API_TOKEN` env vars |
