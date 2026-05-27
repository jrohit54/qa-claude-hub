---
name: commit-guidelines
description: Use when writing a git commit message — especially for chores, renames, deletions, dependency bumps, or documentation changes where the change is obvious but the motivation is not.
---

# Commit Guidelines

## Core Rule

**Commit messages must explain WHY, not WHAT.**

The diff already shows what changed. The message must explain the motivation — why the change was needed, what problem it solves, or what decision it reflects.

## Format

```
<type>: <why this was needed>

[optional body with more context]
```

**Types:** `feat`, `fix`, `docs`, `chore`, `refactor`, `test`, `perf`

**When your repo convention requires it**, include the Jira ticket ID:
```
feat(QAT-351): protect deploys by gating on can-i-deploy result
```

## Quick Reference

| Scenario | ❌ WHAT (wrong) | ✅ WHY (correct) |
|----------|----------------|-----------------|
| Add retry to API call | `feat: add retry param to fetchDeal` | `feat: make deal API resilient to transient network failures` |
| Rename function | `refactor: rename getUserData to fetchUserProfile` | `refactor: align function name with REST resource vocabulary for clarity` |
| Delete unused file | `chore: remove helpers/formatDate.js` | `chore: eliminate dead code reducing maintenance surface` |
| Bump dependency | `chore: update pact to 12.3.2` | `chore: upgrade pact to pick up fix for flaky pending pact resolution` |
| Add docs section | `docs: add contract testing section to README` | `docs: lower onboarding friction for devs running contract tests locally` |
| New contract test | `test: add /deals/{id}/status interaction` | `test: detect deal status changes at the contract boundary before deploy` |

## The "So What?" Test

For any message you're about to write, ask: **"So what? Why does this matter?"**

- `rename getUserData to fetchUserProfile` → So what? → **align naming with REST vocabulary**
- `remove unused import` → So what? → **eliminate dead code to reduce cognitive load**
- `add retry param` → So what? → **handle transient failures without failing the request**

If your message answers "what changed", apply the test again until it answers "why it matters".

## Hard Cases

**Mechanical changes (renames, deletes, moves):** These feel like there's "nothing else to say". There always is — ask why the rename/delete was necessary or what problem it prevents.

**Dependency bumps:** Don't write the version numbers. Write why the bump was needed (bug fix, security patch, new feature dependency, compatibility).

**Doc updates:** Write what gap they fill or what friction they reduce — not what section you added.

## Red Flags — Rewrite If You See These

- Message starts with a verb describing the code change: `add`, `remove`, `rename`, `update`, `bump`, `delete`, `move`, `fix file/import/typo`
- Message contains a file name, function name, or version number as the primary subject
- Message could be auto-generated from the diff

## Rules (Non-Negotiable)

- Use conventional commits: `feat:`, `fix:`, `docs:`, `chore:`, `refactor:`, `test:`, `perf:`
- Never add AI co-authorship (`Co-Authored-By`) to commits
- **Never commit secrets, credentials, API keys, tokens, or `.env` files.**
  Store secrets in a password manager (e.g. 1Password) and reference them at runtime via the `op` CLI or your company's secret management solution instead of hardcoding them.
- Subject line: imperative mood, under 72 characters, no period at end
