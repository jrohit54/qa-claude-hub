---
name: help
description: "Show status, usage, and troubleshooting for claude-shell-tools. Use when the user runs /claude-shell-tools:help or asks about claude-sessions, claude-watch, or claude-explain."
allowed-tools: ["Bash"]
---

# claude-shell-tools Help

Show the current status and available commands to the user.

## Step 1: Check current status

Run these commands to gather status:

```bash
${CLAUDE_PLUGIN_ROOT}/scripts/dep-check.sh
${CLAUDE_PLUGIN_ROOT}/scripts/shell-setup.sh --check "${CLAUDE_PLUGIN_ROOT}"
LOG="${CLAUDE_WATCH_LOG:-${XDG_DATA_HOME:-$HOME/.local/share}/claude-watch/watch.log}"
echo "Log: $LOG"
wc -l "$LOG" 2>/dev/null || echo "Log not created yet"
```

## Step 2: Report to user

Present a summary like:

```
claude-shell-tools v1.0.0
─────────────────────────────
Status
  Shell integration:  ✅ configured  (or ⚠️ not configured — run /claude-shell-tools:setup)
  Dependencies:       ✅ all present  (or list missing ones)
  Watch log:          ~/.local/share/claude-watch/watch.log  (N lines)

Commands
  claude-sessions          Browse and resume recent Claude sessions (alias: cls)
    --days N               Look back N days (default: 7)
    --limit N              Max sessions (default: 100)
    --yolo / -y            Resume without confirmation prompt
    --list / -l            Plain table output, no fzf

    Session titles: use /rename <name> inside Claude to name a session.
    Named sessions appear in magenta; unnamed sessions show the short session ID.

  claude-watch             Watch Claude tool calls in real time
    --all                  Show full history then go live
    --filter <pattern>     Only show entries matching pattern
    [:N]                   While watching: explain entry #N
    [q]                    Quit

  claude-explain <cmd>     Look up docs for a command or pipeline
    Examples:
      claude-explain grep
      claude-explain "git rebase --onto main feature HEAD"
      claude-explain "find . -name '*.js' | grep -v node"

Troubleshooting
  Re-run setup:     /claude-shell-tools:setup
  Uninstall block:  ${CLAUDE_PLUGIN_ROOT}/scripts/shell-setup.sh --remove
  Reset sentinel:   rm ~/.local/share/claude-shell-tools/.configured
  Change log path:  export CLAUDE_WATCH_LOG=/your/path  (add to .zshrc)
```

Adapt the status lines based on actual dep-check.sh and shell-setup.sh --check output.
