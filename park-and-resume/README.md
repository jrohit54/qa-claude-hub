# Park and Resume

A skill bundle for bookmarking Claude Code conversations and resuming them later - even across different projects.

## What it does

- **`/park`** - Saves a snapshot of your current work (where you left off, next steps, key decisions) to `~/claude/parked/` with the session ID for full context recovery
- **`/continue`** - Lists or fuzzy-matches parked topics and reloads the context so you can pick up where you left off

## Why

Claude Code sessions are ephemeral. When you need to switch context mid-task, you lose the thread. These skills capture just enough context to resume without re-explaining everything, and the session ID lets you recover the full conversation if needed.

Parked topics are cross-project by design - you can park a topic in one repo and resume it in another.

## Prerequisites

Create the parked topics directory:

```bash
mkdir -p ~/claude/parked/done
```

## Installation

```bash
/plugin install park-and-resume@qa-team
```

## Usage

```bash
# Bookmark current work
/park testrail optimization

# List all parked topics
/continue

# Resume by keyword
/continue testrail
```

Completed topics are archived to `~/claude/parked/done/` with the completion date appended - nothing is ever deleted.

## Directory structure

```text
~/claude/parked/
├── testrail-scenario-optimization.md
├── ai-agent-carousel-fix.md
└── done/
    └── memory-consolidation-done-2026-03-14.md
```
