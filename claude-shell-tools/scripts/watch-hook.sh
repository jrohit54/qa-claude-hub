#!/usr/bin/env bash
set -euo pipefail

LOG_FILE="${CLAUDE_WATCH_LOG:-${XDG_DATA_HOME:-$HOME/.local/share}/claude-watch/watch.log}"

INPUT=$(cat)

TOOL=$(echo "$INPUT" | jq -r '.tool_name // empty' 2>/dev/null || echo "")

if [ -z "$TOOL" ]; then
    exit 0
fi

mkdir -p "$(dirname "$LOG_FILE")"
TIMESTAMP=$(LC_TIME=en_US.UTF-8 date +"%d/%b %H:%M:%S")

case "$TOOL" in
  Bash)
    COMMAND=$(echo "$INPUT" | jq -r '.tool_input.command // empty' 2>/dev/null || echo "")
    [ -z "$COMMAND" ] && exit 0
    EXIT_CODE=$(echo "$INPUT" | jq -r '
      .tool_response |
      if type == "object" then (.exit_code // 0)
      else 0
      end
    ' 2>/dev/null || echo "0")
    COMMAND_DISPLAY="${COMMAND//$'\n'/ ↵ }"
    printf "[%s] [%s] %s\n" "$TIMESTAMP" "$EXIT_CODE" "$COMMAND_DISPLAY" >> "$LOG_FILE"
    ;;
  Edit|Write)
    FILE=$(echo "$INPUT" | jq -r '.tool_input.file_path // empty' 2>/dev/null || echo "")
    [ -z "$FILE" ] && exit 0
    printf "[%s] [%s] %s\n" "$TIMESTAMP" "$TOOL" "$FILE" >> "$LOG_FILE"
    ;;
esac
