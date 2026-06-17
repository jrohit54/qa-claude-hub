#!/usr/bin/env bash
# Claude Code + Pilot setup script for WSL2 Ubuntu
# Run this from inside WSL2: bash setup.sh
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WSL_USER="$(whoami)"

echo ""
echo "======================================"
echo "  Claude Code + Pilot Setup (WSL2)"
echo "======================================"
echo ""

# ── 1. System packages ─────────────────────────────────────────────────────────
echo "[1/8] Installing system dependencies..."
sudo apt-get update -q && sudo apt-get install -y -q curl git build-essential

# ── 2. Node.js via nvm ────────────────────────────────────────────────────────
echo "[2/8] Installing nvm + Node.js LTS..."
if ! command -v nvm &>/dev/null && [ ! -d "$HOME/.nvm" ]; then
  curl -o- https://raw.githubusercontent.com/nvm-sh/nvm/v0.40.1/install.sh | bash
fi
export NVM_DIR="$HOME/.nvm"
# shellcheck disable=SC1091
[ -s "$NVM_DIR/nvm.sh" ] && source "$NVM_DIR/nvm.sh"
nvm install --lts --silent
nvm use --lts --silent
echo "   Node: $(node --version) | npm: $(npm --version)"

# ── 3. Python + uv ────────────────────────────────────────────────────────────
echo "[3/8] Installing Python + uv..."
if ! command -v uvx &>/dev/null; then
  curl -LsSf https://astral.sh/uv/install.sh | sh
  export PATH="$HOME/.cargo/bin:$PATH"
fi
echo "   uvx: $(uvx --version 2>&1 | head -1)"

# ── 4. Claude Code ────────────────────────────────────────────────────────────
echo "[4/8] Installing Claude Code..."
npm install -g @anthropic-ai/claude-code --silent
echo "   claude: $(claude --version 2>&1 | head -1)"

# ── 5. Pilot ──────────────────────────────────────────────────────────────────
echo "[5/8] Installing Pilot..."
if ! command -v pilot &>/dev/null && [ ! -f "$HOME/.pilot/bin/pilot" ]; then
  curl -fsSL https://raw.githubusercontent.com/maxritter/pilot-shell/main/install.sh | bash
  export PATH="$HOME/.pilot/bin:$PATH"
fi
echo "   pilot: $("$HOME/.pilot/bin/pilot" --version 2>&1 | head -1)"

# ── 6. .claude config ─────────────────────────────────────────────────────────
echo "[6/8] Copying Claude configuration..."
mkdir -p "$HOME/.claude/rules"

cp "$SCRIPT_DIR/CLAUDE.md"               "$HOME/.claude/CLAUDE.md"
cp "$SCRIPT_DIR/rules/"*                  "$HOME/.claude/rules/"

# settings.json — replace YOUR_WSL_USERNAME with actual username
sed "s/YOUR_WSL_USERNAME/$WSL_USER/g" \
  "$SCRIPT_DIR/settings.json.template" > "$HOME/.claude/settings.json"

echo "   Rules: $(ls "$HOME/.claude/rules/" | wc -l) files copied"
echo "   settings.json written"

# ── 7. mcp.json — replace username placeholder, leave tokens for manual fill ──
echo "[7/8] Writing mcp.json template..."
sed "s/YOUR_WSL_USERNAME/$WSL_USER/g" \
  "$SCRIPT_DIR/mcp.json.template" > "$HOME/.claude/mcp.json"

echo ""
echo "   ┌─────────────────────────────────────────────────────────────┐"
echo "   │  ACTION REQUIRED: Fill in your API tokens in mcp.json       │"
echo "   │                                                               │"
echo "   │  nano ~/.claude/mcp.json                                      │"
echo "   │                                                               │"
echo "   │  Replace:                                                     │"
echo "   │    YOUR_JIRA_API_TOKEN   → Atlassian API token               │"
echo "   │    YOUR_ASANA_TOKEN      → Asana Personal Access Token       │"
echo "   └─────────────────────────────────────────────────────────────┘"
echo ""

# Also update the Asana token placeholder in CLAUDE.md
echo "   Note: Also update YOUR_ASANA_TOKEN in ~/.claude/CLAUDE.md"

# ── 8. Shell PATH ─────────────────────────────────────────────────────────────
echo "[8/8] Updating shell PATH..."
PILOT_PATH_LINE='export PATH="$HOME/.pilot/bin:$PATH"'
UV_PATH_LINE='export PATH="$HOME/.cargo/bin:$PATH"'

for rcfile in "$HOME/.bashrc" "$HOME/.zshrc"; do
  [ -f "$rcfile" ] || continue
  grep -qF ".pilot/bin" "$rcfile" || echo "$PILOT_PATH_LINE" >> "$rcfile"
  grep -qF ".cargo/bin" "$rcfile" || echo "$UV_PATH_LINE" >> "$rcfile"
done

echo ""
echo "======================================"
echo "  Setup complete!"
echo "======================================"
echo ""
echo "Next steps:"
echo "  1. Fill in API tokens:     nano ~/.claude/mcp.json"
echo "  2. Update CLAUDE.md token: nano ~/.claude/CLAUDE.md"
echo "  3. Add SSH key to GHE:     cat ~/.ssh/id_ed25519.pub"
echo "     → https://github.groupondev.com/settings/keys"
echo "  4. Copy Google OAuth file: ~/.gmail-mcp/gcp-oauth.keys.json"
echo "  5. Open a project and run: claude"
echo ""
echo "Verify with:"
echo "  claude --version && pilot --version && probe --version"
echo ""
