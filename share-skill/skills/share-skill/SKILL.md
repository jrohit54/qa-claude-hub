---
name: share-skill
description: Use when you want to share a personal skill from ~/.claude/skills/ with the team by packaging it as a plugin in the claude-hub repo. Guides through picking a skill, picking or creating a plugin, copying files, updating metadata, and opening a PR.
---

# Share Skill

Interactive wizard to promote a personal skill from `~/.claude/skills/` into the team plugin repo so the whole team can install it.

## Before You Begin

Run from the root of the `claude-hub` repo (the directory containing `.claude-plugin/marketplace.json`).

## Wizard Steps

### Step 1: Find skills

List valid skills in `~/.claude/skills/` — subdirectories containing a `SKILL.md`.

If directory absent or no valid skills found, stop:
> "No skills found in `~/.claude/skills/`. Create a skill there first."

### Step 2: Pick a skill

Present numbered list. User picks one.

Read frontmatter from `~/.claude/skills/<skill-name>/SKILL.md` to extract `name` and `description`. If missing or malformed: use directory name as skill name, empty description, warn user.

### Step 3: Pick or create a plugin

List top-level directories in the repo root that contain a `.claude-plugin/plugin.json` file. These are existing plugins. Present them + "Create new plugin" option. User picks.

**If new plugin:**
- Ask for plugin name — must be lowercase kebab-case (letters, numbers, hyphens only). Reject and re-ask if invalid.
- If a directory with that name already exists at the repo root: redirect to "add to existing plugin" flow.
- Ask for short description.

### Step 4: Duplicate check

If `<plugin-name>/skills/<skill-name>/SKILL.md` already exists:
> "This skill already exists in the plugin. Overwrite? (yes/no)"

Stop if no.

### Step 5: Copy skill

Copy the entire `~/.claude/skills/<skill-name>/` directory (all files, not just SKILL.md) to `<plugin-name>/skills/<skill-name>/`. Preserve the directory structure as-is.

### Step 6: Update plugin.json

**New plugin** — create `<plugin-name>/.claude-plugin/plugin.json`:
```json
{
  "name": "<plugin-name>",
  "description": "<plugin description>",
  "version": "1.0.0",
  "author": { "name": "QA Tribe" }
}
```

**Existing plugin** — bump patch version (e.g. `1.2.3` → `1.2.4`).

### Step 7: Update marketplace.json (new plugin only)

Append to `plugins` array in `.claude-plugin/marketplace.json`:
```json
{
  "name": "<plugin-name>",
  "source": "./<plugin-name>",
  "description": "<plugin description>"
}
```

### Step 8: Generate or update README

**New plugin** — create `<plugin-name>/README.md`:

````markdown
# <plugin-name>

<plugin description>

## Installation

```bash
/plugin install <plugin-name>@qa-team
```

## Skills

### `/<skill-name>`

<description from SKILL.md frontmatter>

## What's in the box

```text
<plugin-name>/
├── .claude-plugin/
│   └── plugin.json
├── README.md
└── skills/
    └── <skill-name>/
        └── SKILL.md
```
````

Auto-generate the file tree by listing the actual files in the plugin directory.

If the skill's SKILL.md references specific integrations, tokens, or MCPs, add a **Prerequisites** section between Installation and Skills.

**Existing plugin** — append a new `### /<skill-name>` entry to the Skills section of `<plugin-name>/README.md`. Update the file tree in "What's in the box".

### Step 9: Update README.md

**New plugin** — add a row to the Available Plugins table in the root `README.md`:

```markdown
| [`<plugin-name>`](<plugin-name>/README.md) | <plugin description> | `/<skill-name>` | 1.0.0 |
```

**Existing plugin** — update the Skills column in the existing row to include the new skill's slash command.

### Step 10: Dirty git check

If uncommitted changes exist:
> "There are uncommitted changes. Proceed with commit anyway? (yes/no)"

If no: stop. Files already written remain on disk (no rollback).

### Step 11: Create branch

```bash
git checkout -b feat/share-skill-<skill-name>
```

### Step 12: Commit

```bash
git add <plugin-name>/ .claude-plugin/marketplace.json README.md
git commit -m "feat: make <skill-name> available to the whole team via <plugin-name>"
```

### Step 13: Push

```bash
git push -u origin feat/share-skill-<skill-name>
```

### Step 14: Create PR

Try `gh pr create`. If unavailable, provide the URL:
```
https://github.yourcompany.com/QA/claude-hub/pull/new/feat/share-skill-<skill-name>
```
