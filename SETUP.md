# QA Claude Hub — New Company Setup Guide

This guide gets you from zero to a fully working Claude Code QA automation environment at a new company. End-to-end time: ~30–60 minutes.

---

## Windows Users (WSL2)

If you're on Windows, use the dedicated setup in `windows-setup/` — it installs everything from scratch (WSL2, Node, Python, Claude Code, Pilot) and copies all config files automatically.

```bash
# Inside WSL2 Ubuntu terminal:
git clone https://github.com/jrohit54/qa-claude-hub.git && cd qa-claude-hub/windows-setup
bash setup.sh
```

See [`windows-setup/README.md`](windows-setup/README.md) for the full step-by-step guide including SSH key setup and API token configuration.

---

## Quick Setup (TL;DR) — macOS / Linux

```bash
git clone <this-repo-url> qa-claude-hub && cd qa-claude-hub
chmod +x configure.sh && ./configure.sh
```

The wizard handles credentials, CLAUDE.md personalisation, and optional GitHub push.

---

## Step-by-Step

### 1. Prerequisites

Install these before starting:

| Tool | Install | Required For |
|------|---------|-------------|
| Claude Code CLI | `npm install -g @anthropic-ai/claude-code` | Everything |
| Node.js ≥ 18 | https://nodejs.org | Skills runtime |
| `gh` CLI | `brew install gh` | GitHub-based skills |
| Python 3.10+ | `brew install python` | Some report skills |

Authenticate Claude Code:
```bash
claude auth login
```

---

### 2. Run the Setup Wizard

```bash
./configure.sh
```

The wizard will prompt for:
- Company name, GitHub host, GitHub org
- Jira/Atlassian credentials
- Tempo token (time tracking)
- Asana credentials (project management)
- GitHub personal access token
- Your name, role, and email (for CLAUDE.md)

It creates `.env` from `.env.example` and personalises `CLAUDE.md`.

---

### 3. Configure MCP Servers

Claude Code uses MCP servers for integrations. Add these to your Claude Code settings (`~/.claude/settings.json`):

#### Atlassian (Jira + Confluence)
```json
{
  "mcpServers": {
    "atlassian": {
      "command": "npx",
      "args": ["-y", "@anthropic-ai/mcp-server-atlassian"],
      "env": {
        "ATLASSIAN_BASE_URL": "${JIRA_BASE_URL}",
        "ATLASSIAN_EMAIL": "${JIRA_EMAIL}",
        "ATLASSIAN_API_TOKEN": "${JIRA_API_TOKEN}"
      }
    }
  }
}
```

#### Google Workspace (Calendar, Drive, Gmail)
```bash
# Install Google Workspace MCP
npx @anthropic-ai/mcp-server-google-workspace auth
```

#### GitHub
```bash
gh auth login --hostname <your-github-host>
```

---

### 4. Push to Your Company GitHub

Create an empty repo at `github.com/<your-org>/qa-claude-hub`, then:

```bash
git remote add origin https://github.com/<your-org>/qa-claude-hub.git
git add -A
git commit -m "feat: initial QA Claude Hub setup"
git push -u origin main
```

---

### 5. Add as Claude Plugin Marketplace

Once pushed, register it as your team's skill marketplace:

```bash
/plugin marketplace add https://github.com/<your-org>/qa-claude-hub.git
```

Now anyone on your team can install skills:

```bash
/plugin install tempo@qa-team
/plugin install quality-accountability@qa-team
/plugin install git-guidelines@qa-team
```

---

### 6. Configure Your Global CLAUDE.md

Copy the contents of `CLAUDE.md` from this repo into your global `~/.claude/CLAUDE.md`. This gives Claude context about your role, tools, and workflow preferences.

Update these sections with your company-specific values:

```markdown
# About the User
- **Name/Role**: Your Name — Your Role at YourCompany
- **Team**: QA Team Name

# Integrations
## Jira
- Base URL: https://yourcompany.atlassian.net
- Account ID: <your-account-id>

## Asana
- Workspace GID: <your-workspace-gid>
```

---

## Plugin Inventory

### Immediately Useful (zero company-specific config)

| Plugin | What it does | Install |
|--------|-------------|---------|
| `git-guidelines` | WHY-not-WHAT commit messages and branch hygiene | `/plugin install git-guidelines@qa-team` |
| `memory-setup` | Set up Claude's persistent memory structure | `/plugin install memory-setup@qa-team` |
| `second-opinion` | Critique agent to review your approach before coding | `/plugin install second-opinion@qa-team` |
| `park-and-resume` | Save and resume Claude conversations across projects | `/plugin install park-and-resume@qa-team` |
| `share-skill` | Promote personal skills into team plugins | `/plugin install share-skill@qa-team` |
| `quality-accountability` | Full SDLC quality checks (PR, CI, release, incidents) | `/plugin install quality-accountability@qa-team` |

### Needs Jira Config

| Plugin | What it does |
|--------|-------------|
| `tempo` | Log time from git, PRs, Calendar, Confluence into Jira Tempo |
| `e2e-skip-audit` | Audit skipped E2E tests against open Jira tickets |
| `gbr-ticket-creator` | Create bug reports in Jira Service Desk |

### Needs TestRail Config

| Plugin | What it does |
|--------|-------------|
| `enhance-testrail-scenario` | Rewrite TestRail cases to a higher quality bar |

### Needs Grafana Config

| Plugin | What it does |
|--------|-------------|
| `e2e-monitoring-report` | Generate HTML reports from Grafana E2E metrics |

### Needs Asana + Tempo + Calendar Config

| Plugin | What it does |
|--------|-------------|
| `lead-5-15` | Draft weekly 5/15 status updates from Tempo/Calendar/Drive |

### Company-Specific (Adapt Before Using)

| Plugin | Original Use | How to Adapt |
|--------|-------------|--------------|
| `enc-markerio-triage` | Triage Marker.io bugs for Encore product | Replace project names in SKILL.md |
| `teamwork-qa` | QA release process | Replace release process docs with yours |
| `mobile-release-changelog` | Compare mobile release branches | Update branch naming convention in SKILL.md |

---

## Credential Reference

| Credential | Where to Get It | Used By |
|------------|----------------|---------|
| Jira API Token | https://id.atlassian.com/manage-profile/security/api-tokens | tempo, e2e-skip-audit, gbr-ticket-creator |
| Jira Account ID | Profile URL: `/jira/software/c/projects/.../boards?account_id=<ID>` | tempo |
| Tempo API Token | https://app.tempo.io/settings → API Integration | tempo |
| Asana PAT | https://app.asana.com/0/my-apps | lead-5-15, asana-formatting |
| GitHub PAT | Settings → Developer Settings → PATs (scopes: repo, read:org) | quality-accountability, e2e-skip-audit |
| Grafana API Key | Grafana → Settings → API Keys | e2e-monitoring-report |
| TestRail API Key | TestRail → My Settings → API Keys | enhance-testrail-scenario |
| Pact Broker Token | Your Pact Broker → Settings | pact plugin |

---

## Adding Your Own Skills

Use the `share-skill` wizard to promote a personal skill into a team plugin:

```bash
/plugin install share-skill@qa-team
/share-skill
```

Follow the prompts — it handles file structure, `plugin.json`, `README.md`, and the PR.

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| `plugin not found` | Ensure marketplace is added: `/plugin marketplace add <url>` |
| `403 Forbidden` on Jira | Check `JIRA_API_TOKEN` in `.env` and that your Jira email matches |
| `gh` CLI errors | Run `gh auth login --hostname <your-github-host>` |
| Tempo 403 | Token may be expired — regenerate at tempo.io/settings |
| Asana errors | PAT expires; regenerate at asana.com/0/my-apps |
| MCP server not found | Run `claude mcp list` to verify servers are registered |

---

## File Structure

```
qa-claude-hub/
├── configure.sh            ← Run this first
├── SETUP.md                ← This file
├── .env.example            ← Credential template (copy to .env)
├── CLAUDE.md               ← Global Claude instructions (copy to ~/.claude/)
├── CONTRIBUTING.md         ← How to add new plugins
├── .claude/
│   └── settings.json       ← Claude Code settings (MCP servers, permissions)
├── <plugin-name>/          ← One directory per plugin
│   ├── .claude-plugin/
│   │   └── plugin.json
│   ├── README.md
│   └── skills/
│       └── <skill-name>/
│           └── SKILL.md
└── quality-accountability/ ← Most comprehensive plugin — start here
```

---

## Updating This Repo

When skills are improved or new ones are added:

```bash
git pull origin main
```

Team members get the updates on next plugin install or via:
```bash
/plugin update @qa-team
```
