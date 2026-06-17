# Claude Code + Pilot Setup for Windows (WSL2)

This folder contains everything needed to replicate Rohit's Claude Code + Pilot setup on a new Windows machine.

---

## Prerequisites

### Step 1 — Enable WSL2

Open PowerShell **as Administrator** and run:

```powershell
wsl --install
```

Restart when prompted. Then open **Ubuntu** from the Start menu and complete the Linux user setup.

> All remaining steps run inside the **WSL2 Ubuntu terminal**, not PowerShell.

---

## Installation Steps

### Step 2 — Install Node.js via nvm

```bash
curl -o- https://raw.githubusercontent.com/nvm-sh/nvm/v0.40.1/install.sh | bash
source ~/.bashrc
nvm install --lts
nvm use --lts
node --version  # should print v22.x or higher
```

### Step 3 — Install Python + uv

```bash
sudo apt update && sudo apt install -y python3 python3-pip curl git
curl -LsSf https://astral.sh/uv/install.sh | sh
source ~/.bashrc
uvx --version  # verify uvx works
```

### Step 4 — Install Claude Code

```bash
npm install -g @anthropic-ai/claude-code
claude --version  # verify installation
```

### Step 5 — Install Pilot

```bash
curl -fsSL https://raw.githubusercontent.com/maxritter/pilot-shell/main/install.sh | bash
source ~/.bashrc
pilot --version  # verify pilot works
```

Pilot installs these tools into `~/.pilot/bin/`:
- `pilot` — main CLI
- `codegraph` — code knowledge graph
- `probe` — semantic code search
- `rtk` — token-optimized CLI proxy

### Step 6 — Copy Configuration Files

```bash
# Create the .claude directory
mkdir -p ~/.claude/rules

# Clone this repo if you haven't already
git clone git@github.groupondev.com:QA/claude-hub.git ~/claude-hub
cd ~/claude-hub/windows-setup

# Copy config files
cp CLAUDE.md ~/.claude/CLAUDE.md
cp settings.json.template ~/.claude/settings.json
cp mcp.json.template ~/.claude/mcp.json
cp rules/* ~/.claude/rules/
```

### Step 7 — Fill in API Tokens

Edit `~/.claude/mcp.json` and replace ALL placeholder values:

```bash
nano ~/.claude/mcp.json
```

Replace these:
| Placeholder | Where to find it |
|---|---|
| `YOUR_JIRA_API_TOKEN` | Atlassian account → Security → API Tokens |
| `YOUR_ASANA_TOKEN` | Asana → My Profile → Apps → Personal Access Tokens |
| `YOUR_GOOGLE_OAUTH_JSON_PATH` | Copy `~/.gmail-mcp/gcp-oauth.keys.json` from your Mac |

### Step 8 — Set Up SSH Key for Groupon GitHub Enterprise

```bash
# Generate SSH key (if you don't have one)
ssh-keygen -t ed25519 -C "rohjain@groupon.com"
cat ~/.ssh/id_ed25519.pub
```

Add the public key to your profile at: `https://github.groupondev.com/settings/keys`

Then verify:
```bash
ssh -T git@github.groupondev.com
```

### Step 9 — Set Up Google OAuth (Gmail + Calendar MCP)

Copy your OAuth credentials file from Mac to WSL:

In PowerShell on Windows (run separately):
```powershell
# Copy from Mac via USB or cloud, then into WSL:
# Or just recreate via Google Cloud Console
```

In WSL:
```bash
mkdir -p ~/.gmail-mcp
# Place your gcp-oauth.keys.json here:
# ~/.gmail-mcp/gcp-oauth.keys.json
```

### Step 10 — Install Plugins

Launch Claude Code once to trigger plugin installation:

```bash
cd ~/claude-hub
claude
```

The plugins defined in `settings.json` will auto-install on first launch:
- `superpowers`, `code-review`, `feature-dev`, `pr-review-toolkit`, `code-simplifier` (official)
- `lead-5-15`, `enc-markerio-triage`, `quality-accountability` (from qa-tribe GHE repo)
- `chrome-devtools-mcp` (from ChromeDevTools GitHub)
- `skill-foundry` (from skillstack)

> Requires VPN for `qa-tribe` plugins (GHE access).

---

## Verification

After setup, run this checklist inside any project directory:

```bash
claude --version          # Claude Code is installed
pilot --version           # Pilot is installed
probe --version           # Probe is available
codegraph --version       # CodeGraph is available
rtk --version             # RTK is available
uvx mcp-atlassian --help  # Atlassian MCP works
```

Then open a project and verify the statusline shows Pilot info at the bottom.

---

## What's NOT included (fill in manually)

| File | Secret |
|---|---|
| `~/.claude/mcp.json` | Jira, Confluence, Asana API tokens |
| `~/.gmail-mcp/gcp-oauth.keys.json` | Google OAuth credentials |

---

## Troubleshooting

**WSL2 is too slow accessing Windows files** — always work under `~/` (Linux filesystem), not `/mnt/c/`.

**`probe` not found** — run `source ~/.bashrc` or restart the terminal after Pilot install.

**Plugins fail to install** — check VPN is connected (required for GHE plugins).

**`uvx` not found** — run `source ~/.bashrc` after uv install, or use the full path `~/.cargo/bin/uvx`.
