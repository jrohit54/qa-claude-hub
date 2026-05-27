#!/usr/bin/env bash
# SessionStart hook: shows setup instructions if shell integration is not configured.
# Silent once everything is set up. Detects version mismatch after plugin updates.

PLUGIN_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SENTINEL="${XDG_DATA_HOME:-$HOME/.local/share}/claude-shell-tools/.configured"
ZSHRC="${ZDOTDIR:-$HOME}/.zshrc"
BEGIN="# BEGIN claude-shell-tools"

# Helper: check if shell block is present with current plugin root
_is_current() {
  grep -q "$BEGIN" "$ZSHRC" 2>/dev/null && \
  [[ -f "$SENTINEL" ]] && \
  grep -Fxq "$PLUGIN_ROOT" "$SENTINEL" 2>/dev/null
}

# Already fully configured with current version — run silent dep check
if _is_current; then
  MISSING_REQUIRED=()
  while IFS= read -r line; do
    [[ "$line" == MISSING_REQUIRED* ]] && MISSING_REQUIRED+=("${line#MISSING_REQUIRED }")
  done < <("$PLUGIN_ROOT/scripts/dep-check.sh" 2>/dev/null)

  if [[ ${#MISSING_REQUIRED[@]} -gt 0 ]]; then
    printf "\n  claude-shell-tools: required deps missing: %s\n" "${MISSING_REQUIRED[*]}"
    printf "  Run /claude-shell-tools:setup to install them.\n\n"
  fi
  exit 0
fi

# Detect stale config (plugin was updated, path changed)
if grep -q "$BEGIN" "$ZSHRC" 2>/dev/null && [[ -f "$SENTINEL" ]]; then
  printf "\n  claude-shell-tools: plugin updated — shell paths need refresh\n"
  printf "  Run /claude-shell-tools:setup to update, or edit ~/.zshrc manually.\n\n"
  exit 0
fi

# First run or shell integration missing — collect status
MISSING_REQUIRED=()
MISSING_OPTIONAL=()
while IFS= read -r line; do
  if [[ "$line" == MISSING_REQUIRED* ]]; then
    MISSING_REQUIRED+=("${line#MISSING_REQUIRED }")
  elif [[ "$line" == MISSING_OPTIONAL* ]]; then
    MISSING_OPTIONAL+=("${line#MISSING_OPTIONAL }")
  fi
done < <("$PLUGIN_ROOT/scripts/dep-check.sh" 2>/dev/null)

shell_configured=0
grep -q "$BEGIN" "$ZSHRC" 2>/dev/null && shell_configured=1

status_lines=()
[[ ${#MISSING_REQUIRED[@]} -gt 0 ]] && status_lines+=("Missing (required): ${MISSING_REQUIRED[*]}")
[[ ${#MISSING_OPTIONAL[@]} -gt 0 ]] && status_lines+=("Missing (optional): ${MISSING_OPTIONAL[*]}")
[[ $shell_configured -eq 0 ]] && status_lines+=("Shell integration:  not configured")

[[ ${#status_lines[@]} -eq 0 ]] && exit 0

printf "\n┌─────────────────────────────────────────────────────────────┐\n"
printf "│  claude-shell-tools: setup required                         │\n"
printf "├─────────────────────────────────────────────────────────────┤\n"
for line in "${status_lines[@]}"; do
  printf "│  %-59s│\n" "$line"
done
printf "│                                                             │\n"
printf "│  Auto:   run /claude-shell-tools:setup                     │\n"
printf "│  Manual: add to ~/.zshrc:                                   │\n"
printf "│    source \"%s/shell/claude-sessions.zsh\"  │\n" "$PLUGIN_ROOT"
printf "│    source \"%s/shell/claude-watch.zsh\"     │\n" "$PLUGIN_ROOT"
printf "│    source \"%s/shell/claude-explain.zsh\"   │\n" "$PLUGIN_ROOT"
printf "└─────────────────────────────────────────────────────────────┘\n\n"
