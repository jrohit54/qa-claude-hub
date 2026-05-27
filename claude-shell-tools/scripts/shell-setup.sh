#!/usr/bin/env bash
# Manage the claude-shell-tools source block in ~/.zshrc.
# Usage:
#   shell-setup.sh --install <plugin-root>   Add or update the source block
#   shell-setup.sh --remove                  Remove the source block
#   shell-setup.sh --check <plugin-root>     Check status (exits: 0=current, 1=not configured, 2=stale)

ZSHRC="${ZDOTDIR:-$HOME}/.zshrc"
BEGIN="# BEGIN claude-shell-tools"
END="# END claude-shell-tools"

case "$1" in
  --install)
    PLUGIN_ROOT="$2"
    if [[ -z "$PLUGIN_ROOT" ]]; then
      echo "ERROR: --install requires <plugin-root> argument" >&2
      exit 1
    fi

    # Remove existing block (handles both update and first install)
    if grep -q "$BEGIN" "$ZSHRC" 2>/dev/null; then
      sed -i.bak "/$BEGIN/,/$END/d" "$ZSHRC"
    fi

    ESCAPED_ROOT="$(printf '%q' "$PLUGIN_ROOT")"
    cat >> "$ZSHRC" << EOF

$BEGIN
# Path resolved at install time — re-run /claude-shell-tools:setup after plugin updates
_CSHELL=$ESCAPED_ROOT
source "\${_CSHELL}/shell/claude-sessions.zsh"
source "\${_CSHELL}/shell/claude-watch.zsh"
source "\${_CSHELL}/shell/claude-explain.zsh"
unset _CSHELL
$END
EOF

    echo "Shell integration added to $ZSHRC"
    echo "Run: source $ZSHRC"

    SENTINEL_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/claude-shell-tools"
    mkdir -p "$SENTINEL_DIR"
    echo "$PLUGIN_ROOT" > "$SENTINEL_DIR/.configured"
    ;;

  --remove)
    if grep -q "$BEGIN" "$ZSHRC" 2>/dev/null; then
      sed -i.bak "/$BEGIN/,/$END/d" "$ZSHRC"
      rm -f "${XDG_DATA_HOME:-$HOME/.local/share}/claude-shell-tools/.configured"
      echo "Shell integration removed from $ZSHRC"
    else
      echo "No claude-shell-tools block found in $ZSHRC"
    fi
    ;;

  --check)
    PLUGIN_ROOT="$2"
    if [[ -z "$PLUGIN_ROOT" ]]; then
      echo "ERROR: --check requires <plugin-root> argument" >&2
      exit 1
    fi
    SENTINEL="${XDG_DATA_HOME:-$HOME/.local/share}/claude-shell-tools/.configured"

    if ! grep -q "$BEGIN" "$ZSHRC" 2>/dev/null; then
      echo "NOT_CONFIGURED"
      exit 1
    fi

    if [[ -f "$SENTINEL" ]] && grep -Fxq "$PLUGIN_ROOT" "$SENTINEL" 2>/dev/null; then
      echo "CONFIGURED_CURRENT"
      exit 0
    else
      echo "CONFIGURED_STALE"
      exit 2
    fi
    ;;

  *)
    echo "Usage: shell-setup.sh --install <plugin-root> | --remove | --check <plugin-root>" >&2
    exit 1
    ;;
esac
