#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────────────────────────
# QA Claude Hub — New Company Setup Wizard
# Run this once when setting up at a new company.
# ─────────────────────────────────────────────────────────────────────────────
set -euo pipefail

GREEN='\033[0;32m' YELLOW='\033[1;33m' CYAN='\033[0;36m' BOLD='\033[1m' NC='\033[0m'
ok()   { echo -e "${GREEN}✓${NC} $*"; }
info() { echo -e "${CYAN}→${NC} $*"; }
ask()  { echo -e "${YELLOW}?${NC} $*"; }

echo -e "${BOLD}╔══════════════════════════════════════════════╗${NC}"
echo -e "${BOLD}║   QA Claude Hub — Company Setup Wizard       ║${NC}"
echo -e "${BOLD}╚══════════════════════════════════════════════╝${NC}"
echo ""
echo "This wizard creates your .env file and updates key config."
echo "All fields marked [required] must be filled."
echo "Press Enter to skip optional fields."
echo ""

# ── Helpers ───────────────────────────────────────────────────────────────────
prompt() {
  local key="$1" label="$2" default="${3:-}" required="${4:-}"
  ask "$label${default:+ [default: $default]}${required:+ (required)}: "
  read -r value
  value="${value:-$default}"
  if [[ -z "$value" && -n "$required" ]]; then
    echo "  ⚠ This field is required. Please re-run and provide a value."
    exit 1
  fi
  eval "$key='$value'"
}

set_env() {
  local key="$1" val="$2"
  if [[ -f .env ]]; then
    if grep -q "^${key}=" .env; then
      sed -i.bak "s|^${key}=.*|${key}=${val}|" .env && rm -f .env.bak
    else
      echo "${key}=${val}" >> .env
    fi
  fi
}

# ── Step 1: Copy .env ─────────────────────────────────────────────────────────
echo -e "${BOLD}── Step 1: Environment File ───────────────────${NC}"
if [[ -f .env ]]; then
  ask ".env already exists. Overwrite? [y/N]: "
  read -r overwrite
  [[ "$overwrite" =~ ^[Yy]$ ]] && cp .env.example .env && ok "Copied .env.example → .env"
else
  cp .env.example .env
  ok "Copied .env.example → .env"
fi
echo ""

# ── Step 2: Company Identity ──────────────────────────────────────────────────
echo -e "${BOLD}── Step 2: Company Identity ───────────────────${NC}"
prompt COMPANY_NAME    "Company name (e.g. Acme Corp)"    "" required
prompt GITHUB_HOST     "GitHub host"                       "github.com"
prompt GITHUB_ORG      "GitHub org/username"               "" required
prompt QA_TEAM         "QA team name"                      "QA Tribe"

set_env COMPANY_NAME    "$COMPANY_NAME"
set_env COMPANY_GITHUB_HOST "$GITHUB_HOST"
set_env COMPANY_GITHUB_ORG  "$GITHUB_ORG"
set_env QA_TEAM_NAME    "$QA_TEAM"
ok "Company identity saved"
echo ""

# ── Step 3: Jira / Atlassian ──────────────────────────────────────────────────
echo -e "${BOLD}── Step 3: Jira / Atlassian ───────────────────${NC}"
info "Get your API token: https://id.atlassian.com/manage-profile/security/api-tokens"
prompt JIRA_URL        "Jira base URL (e.g. https://acme.atlassian.net)"  "" required
prompt JIRA_EMAIL      "Jira email"                                        "" required
prompt JIRA_TOKEN      "Jira API token"                                    ""
prompt JIRA_ACCT_ID    "Jira account ID (from your Jira profile URL)"      ""

set_env JIRA_BASE_URL    "$JIRA_URL"
set_env JIRA_EMAIL       "$JIRA_EMAIL"
set_env JIRA_API_TOKEN   "$JIRA_TOKEN"
set_env JIRA_ACCOUNT_ID  "$JIRA_ACCT_ID"
ok "Jira config saved"
echo ""

# ── Step 4: Tempo ─────────────────────────────────────────────────────────────
echo -e "${BOLD}── Step 4: Tempo (optional) ───────────────────${NC}"
info "Get token: https://app.tempo.io/settings -> API Integration"
prompt TEMPO_TOKEN "Tempo API token (skip if not using Tempo)" ""
[[ -n "$TEMPO_TOKEN" ]] && set_env TEMPO_API_TOKEN "$TEMPO_TOKEN" && ok "Tempo token saved" || info "Skipped"
echo ""

# ── Step 5: Asana ─────────────────────────────────────────────────────────────
echo -e "${BOLD}── Step 5: Asana (optional) ───────────────────${NC}"
info "Get token: https://app.asana.com/0/my-apps"
prompt ASANA_TOKEN   "Asana personal access token (skip if not using Asana)" ""
prompt ASANA_WS_GID  "Asana workspace GID (from Asana URL)" ""
prompt ASANA_USR_GID "Asana user GID" ""
if [[ -n "$ASANA_TOKEN" ]]; then
  set_env ASANA_PERSONAL_TOKEN  "$ASANA_TOKEN"
  set_env ASANA_WORKSPACE_GID   "$ASANA_WS_GID"
  set_env ASANA_USER_GID        "$ASANA_USR_GID"
  ok "Asana config saved"
else
  info "Skipped"
fi
echo ""

# ── Step 6: GitHub token ──────────────────────────────────────────────────────
echo -e "${BOLD}── Step 6: GitHub Token ───────────────────────${NC}"
info "Create PAT: Settings → Developer Settings → Personal Access Tokens"
info "Scopes needed: repo, read:org, read:user"
prompt GH_TOKEN "GitHub PAT" ""
[[ -n "$GH_TOKEN" ]] && set_env GITHUB_TOKEN "$GH_TOKEN" && ok "GitHub token saved" || info "Skipped"
echo ""

# ── Step 7: Claude.md update ──────────────────────────────────────────────────
echo -e "${BOLD}── Step 7: Personalise CLAUDE.md ─────────────${NC}"
prompt USER_NAME   "Your name"                     "" required
prompt USER_ROLE   "Your role (e.g. SDET, QA Lead)" "QA Engineer"
prompt USER_EMAIL  "Your work email"                "" required

# Inject into CLAUDE.md
if [[ -f CLAUDE.md ]]; then
  PERSONAL_BLOCK="# About the User\n- **Name/Role**: $USER_NAME — $USER_ROLE at $COMPANY_NAME\n- **Email**: $USER_EMAIL\n- **Team**: $QA_TEAM\n"
  # Prepend personal block if not already there
  if ! grep -q "About the User" CLAUDE.md; then
    echo -e "$PERSONAL_BLOCK\n$(cat CLAUDE.md)" > CLAUDE.md
  fi
  ok "CLAUDE.md personalised"
fi
echo ""

# ── Step 8: Plugin marketplace remote ─────────────────────────────────────────
echo -e "${BOLD}── Step 8: Plugin Marketplace Remote ─────────${NC}"
REPO_URL="https://${GITHUB_HOST}/${GITHUB_ORG}/qa-claude-hub.git"
info "To use this repo as your skill marketplace, run:"
echo ""
echo "   /plugin marketplace add ${REPO_URL}"
echo ""
prompt PUSH_NOW "Push to GitHub now? You must have an empty repo ready at ${REPO_URL}. [y/N]" "N"
if [[ "$PUSH_NOW" =~ ^[Yy]$ ]]; then
  git remote add origin "$REPO_URL"
  git add -A
  git commit -m "feat: initial QA Claude Hub setup for $COMPANY_NAME"
  git push -u origin main
  ok "Pushed to $REPO_URL"
fi
echo ""

# ── Done ──────────────────────────────────────────────────────────────────────
echo -e "${BOLD}╔══════════════════════════════════════════════╗${NC}"
echo -e "${BOLD}║            Setup Complete!                   ║${NC}"
echo -e "${BOLD}╚══════════════════════════════════════════════╝${NC}"
echo ""
echo -e "Next steps:"
echo -e "  1. Review ${CYAN}.env${NC} and fill any remaining optional tokens"
echo -e "  2. Read ${CYAN}SETUP.md${NC} for MCP server configuration"
echo -e "  3. Add this repo as your Claude skill marketplace:"
echo -e "     ${CYAN}/plugin marketplace add ${REPO_URL}${NC}"
echo -e "  4. Install your first skill: ${CYAN}/plugin install tempo@qa-team${NC}"
echo -e "  5. Copy ${CYAN}CLAUDE.md${NC} content into your project's CLAUDE.md"
echo ""
