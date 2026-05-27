# gbr-ticket-creator

Create GBR (B2B bug reporting) tickets in Jira Service Desk directly from Claude Code — no browser needed.

## Install

```
/plugin install gbr-ticket-creator@qa-team
```

## Skills

### `/create-gbr-ticket`

Interactively gathers bug details, previews the ticket, and files it to the B2B Jira Service Desk portal.

**Usage:**
```
/create-gbr-ticket
```

Provide context (Slack thread, deal IDs, error logs) before invoking and the skill will pre-fill fields from it.

**Flow:**
1. Check `JIRA_EMAIL` and `JIRA_API_TOKEN` env vars
2. Gather or confirm: summary, tool, issue type, steps to reproduce, expected/actual behavior, impact, region
3. Preview full ticket
4. On confirmation → POST to Jira Service Desk API
5. Return `GBR-XXXX` link

**Supported tools:** Merchant Center, AIDG, Deal Estate, Salesforce, DCT/CB/CE, AOG, VIS, Booking Tool, and more.

**Impact levels:** Low (single user) / Medium (some users) / High (many users)

---

## Prerequisites

| Requirement | Notes |
|-------------|-------|
| `JIRA_EMAIL` | Your YourCompany Jira email (e.g. `rohjain@yourcompany.com`) |
| `JIRA_API_TOKEN` | Generate at https://id.atlassian.com/manage-profile/security/api-tokens |

Add both to your shell profile or a `.env` file at the project root.

---

## What's in the Box

```
gbr-ticket-creator/
├── .claude-plugin/
│   └── plugin.json
├── README.md
└── skills/
    └── create-gbr-ticket/
        └── SKILL.md
```
