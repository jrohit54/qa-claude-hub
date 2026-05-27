---
name: git-hygiene
description: Use when creating branches, pushing code, staging files, pulling, or doing any git operation — ensures clean branch base, linear history, and no unintended commit leakage.
---

# Git Hygiene

## Before Creating a Branch

Always sync the base first:

```bash
git fetch --prune
git switch main          # or the relevant base branch
git pull --rebase
git switch -c <branch>   # never git checkout -b
```

Never create a branch from another feature branch unless explicitly requested.

## Branch Naming

```text
<ticket-id>/type-short-description
```

Examples:
- `QAT-351/feat-share-skill-commit-guidelines`
- `QAT-88/fix-pact-provider-timeout`
- `feat-git-guidelines-plugin` ← no ticket: omit ticket segment and slash

Types mirror conventional commits: `feat`, `fix`, `chore`, `docs`, `refactor`, `test`

## Before Committing

Stage by name — never with wildcards:

```bash
# ✅
git add path/to/file.ts path/to/other.ts

# ❌ — may include .env, credentials, large binaries
git add .
git add -A
```

**Verify staged content belongs to this task:**

After staging, run `git diff --staged` and inspect each change. For every modified file or hunk, ask:
*"Was this change made as part of the current task/ticket?"*

- **If Claude staged it in this session for this task** → confirm and proceed.
- **If the change is unrecognized** (made manually by the user, by another session, or for a different ticket) → **ask the user before including it**. Another Claude session may be working on the same repo under a different ticket.
- **If a single file has changes from multiple tasks** → use `git add -p` to stage only the relevant hunks:

```bash
git add -p path/to/file.ts   # interactive hunk-by-hunk staging
```

Never assume an unrecognized change belongs to the current commit.

## Before Pushing

Always fetch first to get the latest remote state, then run two checks:

```bash
git fetch --prune

# 1. Did main move ahead? → rebase if yes
git log HEAD..origin/main --oneline

# 2. Do we have unintended commits? → rebase --onto if yes
git log origin/main..HEAD --oneline
```

If check 1 returns commits, rebase before pushing:

```bash
git rebase origin/main
```

If check 2 shows unintended commits (leaked from another branch):

```bash
git rebase --onto origin/main <last-unintended-commit> HEAD
```

## Pulling

Always rebase, never merge:

```bash
git pull --rebase
```

## Never Commit to the Default Branch

All changes go through a PR. Always use a feature branch.

## Fork Workflow (when upstream exists)

Keep the fork's default branch in sync before branching:

```bash
git fetch upstream
git switch main
git rebase upstream/main
git push origin main
```

Then branch from the synced `main`.

## Undoing a Bad Commit

**Never create a "revert" commit that undoes 100% of a previous commit** if the branch is not shared.

A commit that entirely cancels the previous one adds noise without value — future readers see two commits that net to nothing.

| Situation | Correct action |
|-----------|---------------|
| Bad commit on a local or unshared branch | `git reset --hard <good-commit>` + `git push --force-with-lease` |
| Bad commit already pulled by others (shared branch) | `git revert <bad-commit>` — creates a visible undo with a reason |

Use `git revert` only when the commit is already on a branch that teammates have pulled. In that case, explain in the revert message *why* the change is being undone.
