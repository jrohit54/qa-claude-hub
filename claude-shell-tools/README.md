# claude-shell-tools

Shell tools for Claude Code — session browser and live tool call watcher.

## Installation

```bash
/plugin install claude-shell-tools@qa-team
```

## Prerequisites

- zsh (required)
- fzf, python3, jq, less, tput (required — installed automatically by setup)
- tldr (optional, recommended — installed automatically by setup)

## Skills

### `/claude-shell-tools:setup`

Set up shell integration and dependencies. Run this after installing the plugin — it installs missing deps and appends a guarded block to your `.zshrc`.

After setup, run `source ~/.zshrc` (or open a new terminal) to activate.

### `/claude-shell-tools:help`

Show current status, available commands, flags, and troubleshooting steps. Use when something isn't working or you want a quick reference.

## Usage

```zsh
claude-sessions          # fzf session picker
cls --yolo               # resume without confirmation prompt
claude-watch             # live tool call stream
claude-watch --all       # show history + go live
claude-explain grep      # look up docs for grep
```

### claude-sessions keybindings

| Key | Action |
|-----|--------|
| `Enter` | Resume selected session |
| `alt-s` | Toggle sort (last activity / created) |
| `alt-m` | Toggle message column (first / last) |
| `alt-p` | Jump to parent session (forked sessions only) |
| `alt-r` | Refresh session list |
| `?` | Toggle help panel |
| `Esc` | Cancel |

## Changelog

### 1.2.0
- `cls`: added `alt-r` to refresh the session list in place without restarting CLS

### 1.1.0
- `claude-watch`: cursor stability and OSC8 hyperlink escape fixes

## Uninstall

Run `/claude-shell-tools:help` for uninstall instructions, or manually:

```bash
~/.claude/plugins/cache/qa-tribe/claude-shell-tools/*/scripts/shell-setup.sh --remove
```

## What's in the box

```text
claude-shell-tools/
├── .claude-plugin/
│   └── plugin.json
├── README.md
├── hooks/
│   └── hooks.json
├── scripts/
│   ├── dep-check.sh
│   ├── dep-install.sh
│   ├── first-run-check.sh
│   ├── sessions-list.sh
│   ├── sessions-preview.sh
│   └── watch-hook.sh
├── shell/
│   ├── claude-explain.zsh
│   ├── claude-sessions.zsh
│   └── claude-watch.zsh
└── skills/
    ├── help/
    │   └── SKILL.md
    └── setup/
        └── SKILL.md
```
