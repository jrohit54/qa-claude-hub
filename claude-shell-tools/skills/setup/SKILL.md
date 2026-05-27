---
name: setup
description: "Set up claude-shell-tools shell integration and dependencies. Use when the user runs /claude-shell-tools:setup or asks to set up claude-sessions or claude-watch."
allowed-tools: ["Bash"]
---

# claude-shell-tools Setup

You are setting up shell integration for the claude-shell-tools plugin. Follow these steps exactly.

## Step 1: Check dependencies

Run the dependency checker:

```bash
${CLAUDE_PLUGIN_ROOT}/scripts/dep-check.sh
```

Parse the output:
- Lines starting with `MISSING_REQUIRED` — must be installed before continuing
- Lines starting with `MISSING_OPTIONAL` — recommended but not blocking

## Step 2: Install missing dependencies

If there are MISSING_REQUIRED items, run:

```bash
${CLAUDE_PLUGIN_ROOT}/scripts/dep-install.sh <dep1> [dep2] ...
```

List each missing dep as an argument. If there are MISSING_OPTIONAL items (typically `tldr`), ask the user if they want to install them too before running.

## Step 3: Configure shell integration

Run shell-setup.sh with the plugin root:

```bash
${CLAUDE_PLUGIN_ROOT}/scripts/shell-setup.sh --install "${CLAUDE_PLUGIN_ROOT}"
```

This appends a guarded block to your Zsh rc file (`${ZDOTDIR:-$HOME}/.zshrc`). If a block already exists (e.g., stale after a plugin update), it replaces it.

## Step 4: Tell the user what to do next

After the script succeeds, tell the user:

> Setup complete! To activate in your current terminal:
> ```zsh
> source "${ZDOTDIR:-$HOME}/.zshrc"
> ```
> Then you can use:
> - `claude-sessions` (or `cls`) — browse and resume sessions
> - `claude-watch` — watch Claude's tool calls in real time
> - `claude-explain <command>` — look up docs for any command

If the user is on WSL and has multiple terminals open, remind them to source in each one or open a new terminal.
