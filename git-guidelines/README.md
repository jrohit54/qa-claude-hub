# git-guidelines

Git conventions for the QA Tribe — commit messages that explain WHY, hygiene rules for branches and push, and PR descriptions that help reviewers say yes.

## Installation

```bash
/plugin install git-guidelines@qa-team
```

## Skills

### `/commit-guidelines`

Use when writing a git commit message — especially for chores, renames, deletions, dependency bumps, or documentation changes where the change is obvious but the motivation is not.

Enforces the core rule: **the diff shows WHAT changed — the message must explain WHY**.

### `/git-hygiene`

Use when creating branches, pushing code, staging files, or pulling — ensures clean branch base, linear history, and no unintended commit leakage.

Covers: branch sync before creation, `git switch -c`, branch naming (`<ticket>/<type>/<desc>`), explicit staging, pre-push verification, `pull --rebase`, fork workflow.

### `/pr-guidelines`

Use when opening a pull request or drafting a PR title/description — ensures the PR communicates WHY it should be merged, not just what changed.

Covers: title format (`<type>(<ticket>): outcome`), 4-section description (why merge, what changed, how to test, notes), and anti-patterns that drive reviewers away.

## How it works

All skills are auto-invoked by Claude based on context — no manual `/skill` calls needed:

| You ask Claude to… | Skill triggered |
|--------------------|-----------------|
| Write a commit message | `commit-guidelines` |
| Create a branch | `git-hygiene` |
| Stage files or push | `git-hygiene` |
| Pull or rebase | `git-hygiene` |
| Open a PR or write a PR description | `pr-guidelines` |

## What's in the box

```text
git-guidelines/
├── .claude-plugin/
│   └── plugin.json
├── README.md
└── skills/
    ├── commit-guidelines/
    │   └── SKILL.md
    ├── git-hygiene/
    │   └── SKILL.md
    └── pr-guidelines/
        └── SKILL.md
```
