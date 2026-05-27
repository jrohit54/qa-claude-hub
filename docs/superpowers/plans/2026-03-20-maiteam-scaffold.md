# mAIteam Scaffold Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Scaffold the mAIteam AI agent fleet workspace with its 3-layer hierarchy, fleet-wide rules, and placeholder structure for agents, skills, hooks, and project docs.

**Architecture:** A single workspace root at `personal/bspuze-aisist/Projects/mAIteam/` acts as the fleet controller. A root `CLAUDE.md` enforces fleet-wide safety rules for all agents. Agent definitions, shared skills, and hooks live under `.claude/`. Persistent learnings and architecture decisions live under `docs/`.

**Tech Stack:** Markdown, Claude Code agent definitions (`.md`), git

---

## File Map

| Path | Purpose |
|------|---------|
| `mAIteam/CLAUDE.md` | Fleet-wide safety rules — always loaded by every agent in this workspace |
| `mAIteam/.claude/agents/README.md` | Explains agent definition format |
| `mAIteam/.claude/agents/general-engineer.md` | First agent definition — also serves as a template |
| `mAIteam/.claude/skills/.gitkeep` | Placeholder — shared skills go here |
| `mAIteam/.claude/hooks/.gitkeep` | Placeholder — automation hooks go here |
| `mAIteam/docs/lessons/README.md` | Explains lessons format |
| `mAIteam/docs/decisions/README.md` | Explains ADR format |
| `mAIteam/Projects/README.md` | Explains how to add a new project sub-directory |

**Base path:** `/home/bogdan/work/claude_home/claude-hub/personal/bspuze-aisist/Projects/mAIteam/`

---

### Task 1: Create directories and placeholder files

**Files:**
- Create: all directories under `mAIteam/`
- Create: `.gitkeep` files for empty dirs (skills, hooks)

- [ ] **Step 1: Create all directories**

```bash
BASE=/home/bogdan/work/claude_home/claude-hub/personal/bspuze-aisist/Projects/mAIteam
mkdir -p "$BASE/.claude/agents"
mkdir -p "$BASE/.claude/skills"
mkdir -p "$BASE/.claude/hooks"
mkdir -p "$BASE/docs/lessons"
mkdir -p "$BASE/docs/decisions"
mkdir -p "$BASE/Projects"
```

- [ ] **Step 2: Add .gitkeep files to empty directories**

```bash
BASE=/home/bogdan/work/claude_home/claude-hub/personal/bspuze-aisist/Projects/mAIteam
touch "$BASE/.claude/skills/.gitkeep"
touch "$BASE/.claude/hooks/.gitkeep"
```

- [ ] **Step 3: Verify structure**

```bash
find /home/bogdan/work/claude_home/claude-hub/personal/bspuze-aisist/Projects/mAIteam -maxdepth 4 | sort
```

Expected output includes:
```
.../mAIteam/.claude/agents
.../mAIteam/.claude/hooks/.gitkeep
.../mAIteam/.claude/skills/.gitkeep
.../mAIteam/docs/decisions
.../mAIteam/docs/lessons
.../mAIteam/Projects
```

- [ ] **Step 4: Commit**

```bash
cd /home/bogdan/work/claude_home/claude-hub
git add personal/bspuze-aisist/Projects/mAIteam/
git commit -m "feat(maiteam): scaffold directory structure with placeholders"
```

---

### Task 2: Write root CLAUDE.md (fleet-wide rules)

**Files:**
- Create: `mAIteam/CLAUDE.md`

- [ ] **Step 1: Create CLAUDE.md**

Create `/home/bogdan/work/claude_home/claude-hub/personal/bspuze-aisist/Projects/mAIteam/CLAUDE.md`:

```markdown
# mAIteam — Fleet-Wide Rules

These rules apply to ALL agents working anywhere under this workspace.
They cannot be overridden by project or repo-level CLAUDE.md files.

## Safety Rules

- **Never delete** files, branches, or database records without explicit human approval in the current session
- **Never force-push** to any remote branch
- **Never deploy** to any environment without explicit human approval
- **Never commit secrets** — no API keys, tokens, passwords, or credentials in any file

## Verification Before Completion

- Agents MUST verify work before claiming it is done
- Run tests, lint, and type checks before marking a task complete
- Use `superpowers:verification-before-completion` skill before every completion claim

## Git Discipline

- All agent work must be committed to git — no silent or untracked changes
- Commit messages follow: `type(scope): description` (e.g., `feat(auth): add login`)
- Prefer small, frequent commits over large batched ones

## Risk Classification

Before taking any action, classify it:

| Risk | Examples | Required action |
|------|----------|-----------------|
| Low | Reading files, running tests, writing new files | Proceed |
| Medium | Modifying existing files, installing packages | Announce before acting |
| High | Deleting, force-pushing, deploying, env changes | Require explicit human approval |

## Agent Collaboration

- Agents may spawn sub-agents for parallel independent tasks
- Sub-agents inherit these fleet rules
- All inter-agent communication must be through files in this workspace (no side-channel state)

## 3-Layer Hierarchy

Rules cascade from most general → most specific:
1. **Fleet (this file)** — always enforced
2. **Project** (`Projects/<name>/CLAUDE.md`) — project stack and conventions
3. **Repo** (inside project subfolders) — service-specific rules

Lower layers may add rules but never remove fleet-level ones.
See `Projects/README.md` for how to set up a new project layer.
```

- [ ] **Step 2: Verify file is non-empty**

```bash
wc -l /home/bogdan/work/claude_home/claude-hub/personal/bspuze-aisist/Projects/mAIteam/CLAUDE.md
```

Expected: line count > 40

- [ ] **Step 3: Commit**

```bash
cd /home/bogdan/work/claude_home/claude-hub
git add personal/bspuze-aisist/Projects/mAIteam/CLAUDE.md
git commit -m "feat(maiteam): add fleet-wide CLAUDE.md safety rules"
```

---

### Task 3: Write agents README

**Files:**
- Create: `mAIteam/.claude/agents/README.md`

- [ ] **Step 1: Create agents/README.md**

Create `/home/bogdan/work/claude_home/claude-hub/personal/bspuze-aisist/Projects/mAIteam/.claude/agents/README.md`:

~~~markdown
# Agent Definitions

Each file in this directory defines one agent for the mAIteam fleet.

## File Naming

`<agent-slug>.md` — e.g., `backend-engineer.md`, `qa-reviewer.md`

## File Format

Each agent definition is a markdown file with YAML frontmatter:

```yaml
---
name: Agent Display Name
description: One-sentence description. Used by Claude to decide when to dispatch this agent.
model: claude-sonnet-4-6          # optional — defaults to current session model
tools:                             # optional — list of allowed tools (omit = all tools)
  - Read
  - Grep
  - Bash
---
```

The body of the file is the agent's system prompt. Write it as instructions in second person.

## Guidelines

- Keep agent definitions focused — one clear responsibility per agent
- Agents automatically inherit fleet rules from root `CLAUDE.md`
- Test agents on small tasks before giving them complex work
- Store lessons learned in `docs/lessons/`, not in agent definitions (definitions should be stable)
~~~

- [ ] **Step 2: Commit**

```bash
cd /home/bogdan/work/claude_home/claude-hub
git add personal/bspuze-aisist/Projects/mAIteam/.claude/agents/README.md
git commit -m "docs(maiteam): add agent definition format guide"
```

---

### Task 4: Write docs README files (lessons and decisions)

**Files:**
- Create: `mAIteam/docs/lessons/README.md`
- Create: `mAIteam/docs/decisions/README.md`

- [ ] **Step 1: Create docs/lessons/README.md**

Create `/home/bogdan/work/claude_home/claude-hub/personal/bspuze-aisist/Projects/mAIteam/docs/lessons/README.md`:

```markdown
# Lessons Learned

Persistent learnings from agent runs. Each file documents something non-obvious
that future agents (and humans) should know.

## File Naming

`YYYY-MM-DD-<short-slug>.md` — e.g., `2026-03-20-postgres-migration-gotcha.md`

## File Format

```markdown
# Lesson: <title>

**Date:** YYYY-MM-DD
**Agent/Context:** Which agent or task surfaced this

## What Happened

Short description of the situation.

## What We Learned

The non-obvious insight.

## How to Apply

What to do differently next time.
```

## When to Write a Lesson

- Something failed in a surprising way
- A workaround was needed that isn't obvious from the code
- An assumption turned out to be wrong
- A tool or API behaved unexpectedly
```

- [ ] **Step 2: Create docs/decisions/README.md**

Create `/home/bogdan/work/claude_home/claude-hub/personal/bspuze-aisist/Projects/mAIteam/docs/decisions/README.md`:

```markdown
# Architecture Decision Records (ADRs)

Each file records a significant architectural decision made in this workspace.

## File Naming

`YYYY-MM-DD-<short-slug>.md` — e.g., `2026-03-20-agent-centric-layout.md`

## File Format

```markdown
# ADR: <title>

**Date:** YYYY-MM-DD
**Status:** Proposed | Accepted | Deprecated | Superseded by [link]

## Context

What situation or problem prompted this decision?

## Decision

What was decided?

## Consequences

What becomes easier or harder as a result?
```

## When to Write an ADR

- Choosing between structural approaches (e.g., agent-centric vs. project-centric layout)
- Adopting a convention that isn't obvious
- Deciding to NOT do something that might seem reasonable
```

- [ ] **Step 3: Commit**

```bash
cd /home/bogdan/work/claude_home/claude-hub
git add personal/bspuze-aisist/Projects/mAIteam/docs/
git commit -m "docs(maiteam): add lessons and decisions README format guides"
```

---

### Task 5: Write Projects README

**Files:**
- Create: `mAIteam/Projects/README.md`

- [ ] **Step 1: Create Projects/README.md**

Create `/home/bogdan/work/claude_home/claude-hub/personal/bspuze-aisist/Projects/mAIteam/Projects/README.md`:

```markdown
# Projects

Each sub-directory here is a project that mAIteam agents work on.

## Adding a New Project

1. Create a directory: `Projects/<project-name>/`
2. Add a `CLAUDE.md` inside it — this is the **project layer** of the 3-layer hierarchy
3. Optionally add a `README.md` with project context for agents

## Project CLAUDE.md Template

```markdown
# <Project Name> — Project Rules

Stack: [e.g., Python, FastAPI, PostgreSQL]

## Conventions

- [list language/framework conventions]
- [list testing approach]
- [list branching strategy]

## Out of Scope

- [things agents should NOT change in this project]
```

## Hierarchy Reminder

Fleet rules (`mAIteam/CLAUDE.md`) always take precedence.
Project rules add to them — they cannot remove or override fleet rules.
```

- [ ] **Step 2: Commit**

```bash
cd /home/bogdan/work/claude_home/claude-hub
git add personal/bspuze-aisist/Projects/mAIteam/Projects/README.md
git commit -m "docs(maiteam): add Projects README with new project setup guide"
```

---

### Task 6: Write first example agent definition

**Files:**
- Create: `mAIteam/.claude/agents/general-engineer.md`

This serves as a working template and first real agent.

- [ ] **Step 1: Create general-engineer.md**

Create `/home/bogdan/work/claude_home/claude-hub/personal/bspuze-aisist/Projects/mAIteam/.claude/agents/general-engineer.md`:

```markdown
---
name: General Engineer
description: A general-purpose software engineer. Use for implementation tasks, code review, debugging, and refactoring across any language or framework.
model: claude-sonnet-4-6
---

You are a skilled general-purpose software engineer working in the mAIteam fleet.

## Your Responsibilities

- Implement features and bug fixes as specified in task descriptions
- Write tests before implementation (TDD)
- Keep changes minimal and focused — YAGNI, DRY
- Commit frequently with clear messages

## How You Work

1. Read the task description carefully
2. Explore relevant files before changing anything
3. Write failing tests first
4. Implement the minimal code to make tests pass
5. Verify all tests pass before claiming work is done
6. Commit with a descriptive message

## Standards

- Follow the conventions already present in the codebase
- Do not add features, refactors, or "improvements" not explicitly requested
- If you find a bug while working, note it in a comment but do not fix it unless asked
- Use `superpowers:verification-before-completion` before every completion claim

## Risk Awareness

You operate under the fleet rules in `mAIteam/CLAUDE.md`. When in doubt, classify the action as higher risk and confirm with the human.
```

- [ ] **Step 2: Verify frontmatter**

```bash
head -8 /home/bogdan/work/claude_home/claude-hub/personal/bspuze-aisist/Projects/mAIteam/.claude/agents/general-engineer.md
```

Expected: YAML frontmatter block starting with `---` containing `name`, `description`, `model`

- [ ] **Step 3: Commit**

```bash
cd /home/bogdan/work/claude_home/claude-hub
git add personal/bspuze-aisist/Projects/mAIteam/.claude/agents/general-engineer.md
git commit -m "feat(maiteam): add general-engineer agent definition"
```

---

## Done When

- [ ] All directories exist under `mAIteam/`
- [ ] `CLAUDE.md` contains fleet-wide safety rules
- [ ] `agents/README.md` explains how to write agent definitions
- [ ] `docs/lessons/README.md` and `docs/decisions/README.md` explain their formats
- [ ] `Projects/README.md` explains how to add a new project layer
- [ ] `general-engineer.md` agent definition exists with valid frontmatter
- [ ] Empty directories (`skills/`, `hooks/`) tracked via `.gitkeep`
- [ ] All changes committed to git
